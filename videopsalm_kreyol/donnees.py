"""Accès aux recueils et aux agendas, d'après config.json."""
import json
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from . import vpfile


@dataclass
class Config:
    dossier_videopsalm: Path
    dossier_agendas: Path
    recueil_maison: str
    recueils_creoles: list = field(default_factory=list)
    dossier_travail: Path = Path("travail")

    @classmethod
    def load(cls, path="config.json"):
        c = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            dossier_videopsalm=Path(c["dossier_videopsalm"]),
            dossier_agendas=Path(c["dossier_agendas"]),
            recueil_maison=c["recueil_maison"],
            recueils_creoles=c.get("recueils_creoles", []),
            dossier_travail=Path(c.get("dossier_travail", "travail")),
        )

    @property
    def songbooks(self):
        return self.dossier_videopsalm / "SongBooks"


@dataclass
class Book:
    path: Path
    abbr: str
    title: str
    data: dict

    @property
    def songs(self):
        return self.data["Songs"]


def load_books(cfg):
    """Recueils lisibles : {abréviation: Book}. Les recueils chiffrés sont ignorés."""
    books = {}
    for p in sorted(cfg.songbooks.iterdir()):
        if p.suffix.lower() not in (".vpc", ".json") or p.name.endswith(".bak"):
            continue
        if p.suffix.lower() == ".vpc" and vpfile.is_protected(p):
            continue
        d = vpfile.load_book(p)
        if "Songs" not in d:
            continue
        abbr = d.get("Abbreviation") or p.stem
        books[abbr] = Book(p, abbr, d.get("Text", p.stem), d)
    return books


def house_book(cfg, books):
    for b in books.values():
        if b.path.name == cfg.recueil_maison:
            return b
    raise SystemExit(f"Recueil maison introuvable : {cfg.recueil_maison}")


def agenda_songs(cfg):
    """Chants copiés dans les agendas (.vpagd) : (fichier, abréviation, recueil, protégé, chant)."""
    out = []
    for f in sorted(cfg.dossier_agendas.rglob("*.vpagd")):
        try:
            z = zipfile.ZipFile(f)
        except zipfile.BadZipFile:
            continue
        names = set(z.namelist())
        for n in names:
            m = re.fullmatch(r"Song_(\d+)\.json", n)
            if not m:
                continue
            song = vpfile.loads(z.read(n))
            sb = f"SongBook_{m.group(1)}.json"
            book = vpfile.loads(z.read(sb)) if sb in names else {}
            out.append((f.name, book.get("Abbreviation", ""), book.get("Text", ""),
                        bool(book.get("IsProtected")), song))
    return out


def norm(t):
    """Minuscules, sans accents ni ponctuation : pour comparer des textes."""
    t = unicodedata.normalize("NFKD", (t or "").lower().replace("\n", " ")).encode("ascii", "ignore").decode()
    return re.sub(r" +", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def lyrics(song):
    return " ".join(v.get("Text", "") for v in song.get("Verses", []))


def num(song):
    n = song.get("ID")
    return n if isinstance(n, int) and n > 0 else None
