"""Le parcours complet sur le VideoPsalm fictif de exemple/, dans un dossier temporaire."""
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from videopsalm_kreyol import cli, doublons, vpfile

RACINE = Path(__file__).resolve().parent.parent


class BoutEnBout(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy(RACINE / "exemple" / "creer_exemple.py", self.tmp)
        subprocess.run([sys.executable, str(self.tmp / "creer_exemple.py")], check=True, capture_output=True)
        self.config = str(self.tmp / "config.json")
        self.maison = self.tmp / "VideoPsalm" / "SongBooks" / "Maison.json"
        self.officiel = self.tmp / "VideoPsalm" / "SongBooks" / "Recueil officiel.vpc"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out), mock.patch.object(cli, "_videopsalm_running", return_value=False):
            cli.main(["--config", self.config, *args])
        return out.getvalue()

    def test_parcours(self):
        self.run_cli("doublons")
        travail = self.tmp / "travail"
        officiels = doublons.read_csv(travail / "doublons_officiels.csv")
        internes = doublons.read_csv(travail / "doublons_internes.csv")
        self.assertEqual([r["decision"] for r in officiels], ["supprimer"])
        self.assertEqual(len(internes), 1)
        for p in internes:                      # le relecteur confirme le doublon interne
            p["decision"] = "doublon"
        doublons.write_csv(travail / "doublons_internes.csv", internes)

        self.run_cli("relecture")
        self.assertIn("Exporter mes remarques", (travail / "relecture.html").read_text(encoding="utf-8"))

        avant = self.maison.read_bytes()
        self.run_cli("appliquer", "--simulation")
        self.assertEqual(self.maison.read_bytes(), avant)        # la simulation n'écrit rien

        self.run_cli("appliquer")
        maison = vpfile.load_book(self.maison)
        titres = [s["Text"] for s in maison["Songs"]]
        self.assertEqual(len(titres), 2)                          # 4 - 1 doublon officiel - 1 doublon interne
        self.assertIn("Mon âme te loue", titres)                  # le français ne bouge pas
        texte = "\n".join(v["Text"] for s in maison["Songs"] for v in s["Verses"])
        self.assertIn("Mwen vle chante pou Jezikri", texte)
        self.assertNotIn("mouin", texte.lower())
        officiel = vpfile.load_book(self.officiel)
        self.assertEqual([s["Text"] for s in officiel["Songs"]], ["Lè solèy la leve", "Yon sèl chimen"])
        self.assertTrue(list(travail.glob("sauvegarde-*/SongBooks/Maison.json")))

    def test_refuse_si_videopsalm_ouvert(self):
        with mock.patch.object(cli, "_videopsalm_running", return_value=True):
            with self.assertRaises(SystemExit):
                cli.main(["--config", self.config, "appliquer"])


class AllerRetour(unittest.TestCase):
    def test_edition_sans_reserialiser(self):
        raw = '\ufeff{Abbreviation:"T",VersionDate:"20200101000000",Songs:[{ID:1,Verses:[{ID:1,\nText:"a\nb"}],\nText:"Un"},{ID:2,Verses:[],\nText:"Deux"}],\nText:"Test"}'
        new, n = vpfile.edit_book(raw, {0: ["a\nc"]}, delete={1}, titles={0: "Uno"})
        livre = vpfile.loads(new)
        self.assertEqual(len(livre["Songs"]), 1)
        self.assertEqual(livre["Songs"][0]["Verses"][0]["Text"], "a\nc")
        self.assertEqual(livre["Songs"][0]["Text"], "Uno")
        self.assertNotEqual(livre["VersionDate"], "20200101000000")
        self.assertTrue(new.startswith('\ufeff{Abbreviation:"T"'))   # le reste du fichier est intact
        self.assertEqual(vpfile.edit_book(raw)[0], raw)               # rien à faire = rien ne change


if __name__ == "__main__":
    unittest.main()
