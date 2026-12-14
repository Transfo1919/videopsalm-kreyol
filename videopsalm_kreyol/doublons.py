"""Repère les chants du recueil maison qui existent déjà ailleurs.

1. Doublons des recueils officiels (fichiers .vpc publiés) : comparaison des paroles (mots en commun) et du début
   du premier couplet. Les recueils chiffrés sont comparés grâce aux copies de leurs chants
   présentes dans les agendas.
2. Doublons internes au recueil maison : paires de chants aux paroles très proches.

Le résultat va dans deux fichiers CSV (ouvrables dans Excel) : chaque ligne a une colonne
« decision » à relire et corriger avant d'appliquer.
"""
import csv
import difflib
from collections import Counter

from .donnees import agenda_songs, house_book, load_books, lyrics, norm, num

# Seuils réglés sur un vrai recueil de 1 004 chants (relus à la main).
SURE_WORDS, SURE_START = 0.60, 0.85
MAYBE_WORDS, MAYBE_START = 0.35, 0.60
INTERNAL_WORDS = 0.60


def _first_verse(song):
    v = song.get("Verses", [])
    return norm(v[0]["Text"]) if v else ""


def _official_songs(cfg, books, house):
    out = []
    for b in books.values():
        if b is house or b.path.suffix.lower() != ".vpc":   # recueils publiés seulement
            continue
        for s in b.songs:
            out.append((b.abbr, b.title, num(s), (s.get("Text") or "").strip(), s))
    seen = set()
    for _, abbr, title, protected, s in agenda_songs(cfg):
        key = (abbr, s.get("ID"))
        if protected and key not in seen:
            seen.add(key)
            out.append((abbr, title, num(s), (s.get("Text") or "").strip(), s))
    return out


def _score(song, cand):
    words = set(norm(lyrics(song)).split())
    cw = set(norm(lyrics(cand)).split())
    jac = len(words & cw) / len(words | cw) if words and cw else 0
    t1, t2 = norm(song.get("Text")).replace(" ", ""), norm(cand.get("Text")).replace(" ", "")
    title = 1.0 if t1 and t1 == t2 else (difflib.SequenceMatcher(None, t1, t2).ratio()
                                          if t1 and t2 and abs(len(t1) - len(t2)) < 6 else 0)
    fv, cv = _first_verse(song), _first_verse(cand)
    start = difflib.SequenceMatcher(None, fv[:150], cv[:150]).ratio() if fv and cv and (jac > 0.2 or title > 0.9) else 0
    return max(jac, start * 0.95) + (0.15 if title > 0.9 else 0), jac, start, title


def find(cfg):
    books = load_books(cfg)
    house = house_book(cfg, books)
    official = _official_songs(cfg, books, house)
    used = Counter(norm(s.get("Text")) for _, abbr, _, _, s in agenda_songs(cfg) if abbr == house.abbr)
    rows = []
    for i, s in enumerate(house.songs):
        best = max(((_score(s, o[4]), o) for o in official), key=lambda x: x[0][0], default=None)
        if not best:
            continue
        (_, jac, start, title), o = best
        if jac >= SURE_WORDS or start >= SURE_START:
            decision = "supprimer"
        elif jac >= MAYBE_WORDS or start >= MAYBE_START or (title >= 0.95 and jac >= 0.15):
            decision = "à vérifier"
        else:
            continue
        rows.append({"index": i, "titre": (s.get("Text") or "").strip(), "recueil_officiel": o[0],
                     "numero": o[2] or "", "titre_officiel": o[3], "mots_communs": f"{jac:.2f}",
                     "debut_identique": f"{start:.2f}", "projections": used[norm(s.get("Text"))],
                     "decision": decision})
    removed = {r["index"] for r in rows if r["decision"] == "supprimer"}
    rest = [i for i in range(len(house.songs)) if i not in removed]
    words = {i: set(norm(lyrics(house.songs[i])).split()) for i in rest}
    size = lambda i: len(lyrics(house.songs[i]))
    pairs = []
    for a in range(len(rest)):
        for b in range(a + 1, len(rest)):
            x, y = words[rest[a]], words[rest[b]]
            if x and y and len(x & y) / len(x | y) >= INTERNAL_WORDS:
                i, j = sorted((rest[a], rest[b]), key=size, reverse=True)
                ti, tj = (house.songs[i].get("Text") or "").strip(), (house.songs[j].get("Text") or "").strip()
                pairs.append({"garder_index": i, "garder": ti, "caracteres": size(i),
                              "supprimer_index": j, "supprimer": tj, "caracteres_2": size(j),
                              "mots_communs": f"{len(x & y) / len(x | y):.2f}",
                              "titre_final": tj if used[norm(tj)] > used[norm(ti)] else ti,
                              "decision": "à vérifier"})
    return rows, sorted(pairs, key=lambda p: -float(p["mots_communs"]))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
            w.writeheader()
            w.writerows(rows)


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))
