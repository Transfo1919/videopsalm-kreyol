"""Crée un petit VideoPsalm fictif (chants inventés) pour essayer l'outil sans toucher à rien.

    python exemple/creer_exemple.py
    python -m videopsalm_kreyol --config exemple/config.json doublons
"""
import json
import zipfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
VP = ICI / "VideoPsalm" / "SongBooks"


def book(abbr, title, songs):
    """Écrit un recueil au format de VideoPsalm (clés sans guillemets, vrais retours à la ligne)."""
    parts = []
    for n, (titre, couplets) in enumerate(songs, 1):
        verses = ",".join(("{Tag:1,ID:0," if refrain else "{ID:%d," % i) + '\nText:"' + txt + '"}'
                          for i, (txt, refrain) in enumerate(couplets, 1))
        parts.append('{ID:%s,Guid:"demo%s%d",Verses:[%s],\nText:"%s"}' % (n if abbr != "MAI" else -1, abbr, n, verses, titre))
    return '\ufeff{Abbreviation:"%s",Guid:"demo-%s",VersionDate:"20200101000000",Songs:[%s],\nText:"%s"}' % (
        abbr, abbr, ",".join(parts), title)


officiel = [
    ("Lè solèy la lévé", [("Lè solèy la lévé, mouin di mèsi\nPou tout gras Bondié ban-m jodi a", False),
                          ("Mèsi Ségnè, mèsi Jézu\nOu sé limiè mouin chak jou", True)]),
    ("Gnou sèl chimin", [("Gin gnou sèl chimin pou rivé lakay\nSé Jézu ki chimin-an", False)]),
]
maison = [
    ("Lè solèy la leve", [("Lè solèy la leve, mwen di mèsi\nPou tout gras Bondye ban mwen jodi a", False),
                          ("Mesi Senye, mesi Jezi\nOu se limye mwen chak jou", True)]),
    ("Mouin vlé chanté", [("Mouin vlé chanté pou Jézu-Kri\nPaské li sové nan-m mouin\nMap rété fèm toujou", False)]),
    ("Mouin vle chante pou Jezi", [("Mouin vlé chanté pou Jézu-Kri\nPaske li sove nanm mwen\nMap rete fèm toujou\nJouk mouin rivé nan sièl", False)]),
    ("Mon âme te loue", [("Mon âme te loue, Seigneur\nTu es mon rocher", False)]),
]

VP.mkdir(parents=True, exist_ok=True)
(ICI / "Agendas").mkdir(exist_ok=True)
with zipfile.ZipFile(VP / "Recueil officiel.vpc", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("Recueil officiel.json", book("ROK", "Recueil officiel Kréyol", officiel))
(VP / "Maison.json").write_text(book("MAI", "Recueil de l'église", maison), encoding="utf-8")
(ICI / "config.json").write_text(json.dumps({
    "dossier_videopsalm": str(ICI / "VideoPsalm"), "dossier_agendas": str(ICI / "Agendas"),
    "recueil_maison": "Maison.json", "recueils_creoles": ["ROK"], "dossier_travail": str(ICI / "travail")},
    indent=2), encoding="utf-8")
print("Exemple créé dans", ICI)
