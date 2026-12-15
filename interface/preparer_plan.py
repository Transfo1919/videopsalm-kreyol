"""Prépare le plan de correction et la page de relecture à partir des chants lus par lire_recueils.ps1.

    python interface/preparer_plan.py chants.jsonl plan.json relecture.html [--francais codes.txt]

- chants.jsonl : une ligne JSON par chant, {"titre": "Titre (ABR 12)", "paroles": "..."}.
- plan.json    : chants à corriger {code, titre, nouveau_titre, avant, apres}, lu par ecrire_recueils.ps1.
- relecture.html : page avant / après pour la relectrice.
- --francais   : fichier optionnel de codes ("ABR 12", un par ligne) à laisser tels quels,
                 pour les chants en français que le détecteur automatique laisse passer.
"""
import argparse, collections, json, re

from videopsalm_kreyol import relecture
from videopsalm_kreyol.cli import REGLES
from videopsalm_kreyol.kreyol import convert_line, is_french

LAB = re.compile(r'(Strophe|Refrain|Pont|Ch(œ|oe)ur|Final|Intro)( \d+)?$', re.I)
# Corrections après conversion, pour des cas que le convertisseur coupe mal.
FIX = [(r"\bFan m\b", "Fanm"), (r"\bfan m\b", "fanm"), (r"\blemon n\b", "lemonn"),
       (r"\bLemon n\b", "Lemonn"), (r"Kinbay", "Kumbay")]
# Lignes françaises au milieu d'un chant créole : laissées telles quelles.
FR = re.compile(r"\b(de l'|du |des |sainte?|le Seigneur|mon Dieu|je |tu |nous |vous |gloire à|divin|bannière)\b", re.I)


def conv(ligne):
    if FR.search(ligne) and not re.search(r"\b(mwen|mouin|moin|nou|yo|li|ou)\b", ligne, re.I):
        return ligne
    out = convert_line(ligne)
    for a, b in FIX:
        out = re.sub(a, b, out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("chants"); ap.add_argument("plan"); ap.add_argument("html")
    ap.add_argument("--francais", help="fichier de codes à ne pas toucher")
    a = ap.parse_args()
    francais = set()
    if a.francais:
        francais = {l.strip() for l in open(a.francais, encoding="utf-8") if l.strip()}

    plan, sections, stats = [], collections.OrderedDict(), collections.Counter()
    for l in open(a.chants, encoding="utf-8"):
        r = json.loads(l)
        m = re.match(r'(.*) \((\w+) (\d+)\)$', r["titre"])
        if not m:
            continue
        titre, ab, no = m.groups()
        code = f"{ab} {no}"
        src = r["paroles"].replace("\r\n", "\n")
        lignes = [x for x in src.split("\n") if x.strip() and not LAB.fullmatch(x.strip())]
        if code in francais or not lignes or sum(not is_french(x) for x in lignes) < 0.4 * len(lignes):
            stats["francais"] += 1
            continue
        new = "\n".join(x if LAB.fullmatch(x.strip()) else conv(x) for x in src.split("\n"))
        ntitre = conv(titre)
        if new == src and ntitre == titre:
            stats["deja_moderne"] += 1
            continue
        stats["a_corriger"] += 1
        sans_lab = lambda b: "\n".join(x for x in b.split("\n") if not LAB.fullmatch(x.strip()))
        ob = re.split(r'\n\s*\n', src.strip())
        nb = re.split(r'\n\s*\n', new.strip())
        ov = [{"Tag": 1 if b.lstrip().lower().startswith("refrain") else 0, "Text": sans_lab(b)} for b in ob]
        html = relecture.song_section(f"{ab}-{no}", code, titre, ntitre, ov, [sans_lab(b) for b in nb])
        if html:
            sections.setdefault(ab, []).append(html)
        plan.append({"code": code, "titre": titre, "nouveau_titre": ntitre, "avant": src, "apres": new})

    json.dump(plan, open(a.plan, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(a.html, "w", encoding="utf-8").write(relecture.page(list(sections.items()), REGLES))
    print(dict(stats))


if __name__ == "__main__":
    main()
