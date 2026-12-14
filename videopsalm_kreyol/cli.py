"""Ligne de commande.

    python -m videopsalm_kreyol convertir "Jézu té fèt nan gnou krèch"
    python -m videopsalm_kreyol doublons
    python -m videopsalm_kreyol relecture
    python -m videopsalm_kreyol appliquer --simulation
    python -m videopsalm_kreyol appliquer
"""
import argparse
import shutil
import subprocess
import sys
from datetime import datetime

from . import doublons, kreyol, relecture, vpfile
from .donnees import Config, house_book, load_books, num

REGLES = ("mêmes mots, même sens, même nombre de syllabes ; seule l'écriture change "
          "(mouin → mwen, gnou → yon, Jézu → Jezi, Ségnè → Senyè, té → te, map → m ap, pou-m → pou m, la vi → lavi).")


def _videopsalm_running():
    if sys.platform != "win32":
        return False
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq VideoPsalm.exe"], capture_output=True, text=True).stdout
    return "VideoPsalm.exe" in out


def _is_creole_song(song):
    lines = [l for v in song.get("Verses", []) for l in v.get("Text", "").split("\n") if l.strip()]
    kr = [l for l in lines if not kreyol.is_french(l)]
    return bool(lines) and len(kr) >= 0.4 * len(lines)


def _plan(cfg):
    """Ce qui sera fait : {abréviation: (book, nouveaux textes, titres, suppressions)}."""
    books = load_books(cfg)
    house = house_book(cfg, books)
    work = cfg.dossier_travail
    official = doublons.read_csv(work / "doublons_officiels.csv")
    internal = doublons.read_csv(work / "doublons_internes.csv")
    delete = {int(r["index"]) for r in official if r["decision"].strip().lower() == "supprimer"}
    titles = {}
    for p in internal:
        if p["decision"].strip().lower() == "doublon":
            delete.add(int(p["supprimer_index"]))
            final = p["titre_final"].strip()
            if final.isupper():                         # « AK MIN LEVE » -> « Ak min leve »
                final = final.capitalize()
            if final and final != p["garder"].strip():
                titles[int(p["garder_index"])] = final
    plan = {}
    for abbr in list(cfg.recueils_creoles) + [house.abbr]:
        if abbr not in books or abbr in plan:
            continue
        b = books[abbr]
        texts, tit = {}, {}
        for i, s in enumerate(b.songs):
            if b is house and (i in delete or not _is_creole_song(s)):
                if b is house and i in titles and i not in delete:
                    tit[i] = kreyol.convert_text(titles[i])
                continue
            texts[i] = [kreyol.convert_text(v.get("Text", "")) for v in s.get("Verses", [])]
            tit[i] = kreyol.convert_text(titles.get(i, s.get("Text", "")) if b is house else s.get("Text", ""))
        plan[abbr] = (b, texts, tit, delete if b is house else set())
    return plan


def cmd_convertir(args):
    print(kreyol.convert_text(" ".join(args.texte)))


def cmd_doublons(args):
    cfg = Config.load(args.config)
    off, internal = doublons.find(cfg)
    doublons.write_csv(cfg.dossier_travail / "doublons_officiels.csv", off)
    doublons.write_csv(cfg.dossier_travail / "doublons_internes.csv", internal)
    sure = sum(r["decision"] == "supprimer" for r in off)
    print(f"Doublons des recueils officiels : {sure} sûrs, {len(off) - sure} à vérifier "
          f"-> {cfg.dossier_travail / 'doublons_officiels.csv'}")
    print(f"Paires proches dans le recueil maison : {len(internal)} "
          f"-> {cfg.dossier_travail / 'doublons_internes.csv'}")
    print("Relis la colonne « decision » : supprimer / garder (officiels), doublon / différent (internes).")


def cmd_relecture(args):
    cfg = Config.load(args.config)
    sections = []
    for abbr, (b, texts, tit, delete) in _plan(cfg).items():
        items = []
        order = sorted(texts, key=lambda i: (num(b.songs[i]) or 99999, b.songs[i].get("Text", "")))
        for i in order:
            s = b.songs[i]
            code = f"{abbr} {num(s) or ''}".strip()
            html = relecture.song_section(f"{abbr}-{i}", code, s.get("Text", ""), tit.get(i, s.get("Text", "")),
                                          s.get("Verses", []), texts[i])
            if html:
                items.append(html)
        sections.append((b.title, items))
    out = cfg.dossier_travail / "relecture.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(relecture.page(sections, REGLES), encoding="utf-8")
    print(f"{sum(len(s) for _, s in sections)} chants à relire -> {out}")


def cmd_appliquer(args):
    cfg = Config.load(args.config)
    if not args.simulation and _videopsalm_running():
        sys.exit("VideoPsalm est ouvert : ferme-le d'abord (il pourrait écraser les modifications).")
    plan = _plan(cfg)
    if not args.simulation:
        backup = cfg.dossier_travail / f"sauvegarde-{datetime.now():%Y%m%d-%H%M%S}"
        shutil.copytree(cfg.songbooks, backup / "SongBooks")
        print(f"Sauvegarde : {backup}")
    for abbr, (b, texts, tit, delete) in plan.items():
        raw = vpfile.read_raw(b.path)
        new, n = vpfile.edit_book(raw, texts, delete, tit)
        check = vpfile.loads(new)                      # le résultat doit se relire
        assert len(check["Songs"]) == len(b.songs) - len(delete)
        print(f"{b.title} : {n} modification(s), {len(delete)} suppression(s), "
              f"{len(b.songs)} -> {len(check['Songs'])} chants")
        if not args.simulation:
            vpfile.write_raw(b.path, new)
    print("Simulation : rien n'a été écrit." if args.simulation else "Terminé. Rouvre VideoPsalm pour vérifier.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="videopsalm_kreyol", description="Nettoyage et créole moderne pour VideoPsalm")
    p.add_argument("--config", default="config.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("convertir", help="convertit un texte passé en argument")
    c.add_argument("texte", nargs="+")
    c.set_defaults(f=cmd_convertir)
    sub.add_parser("doublons", help="repère les doublons -> CSV à relire").set_defaults(f=cmd_doublons)
    sub.add_parser("relecture", help="page HTML avant / après pour un relecteur").set_defaults(f=cmd_relecture)
    a = sub.add_parser("appliquer", help="écrit dans les recueils (sauvegarde automatique)")
    a.add_argument("--simulation", action="store_true", help="tout vérifier sans rien écrire")
    a.set_defaults(f=cmd_appliquer)
    args = p.parse_args(argv)
    args.f(args)
