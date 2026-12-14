"""Tests du convertisseur : python -m unittest discover tests"""
import unittest

from videopsalm_kreyol.kreyol import convert_line, convert_text, is_french


class Conversion(unittest.TestCase):
    CAS = {
        "Mouin vlé chanté pou Jézu-Kri": "Mwen vle chante pou Jezikri",
        "Paské li sové nan-m mouin": "Paske li sove nanm mwen",
        "Gin gnou sèl chimin pou rivé lakay": "Gen yon sèl chimen pou rive lakay",
        "Mèsi Ségnè, mèsi Jézu": "Mèsi Senyè, mèsi Jezi",
        "Pou tout gras Bondié ban-m jodi a": "Pou tout gras Bondye ban m jodi a",
    }

    def test_exemples(self):
        for avant, apres in self.CAS.items():
            with self.subTest(avant=avant):
                self.assertEqual(convert_line(avant), apres)

    def test_deja_moderne_inchange(self):
        for ligne in self.CAS.values():
            with self.subTest(ligne=ligne):
                self.assertEqual(convert_line(ligne), ligne)

    def test_francais_inchange(self):
        for ligne in ("Mon âme te loue, Seigneur", "Tu es mon rocher, je chanterai ta gloire"):
            with self.subTest(ligne=ligne):
                self.assertTrue(is_french(ligne))
                self.assertEqual(convert_line(ligne), ligne)

    def test_texte_multiligne(self):
        self.assertEqual(convert_text("Mouin vlé\nchanté"), "Mwen vle\nchante")


if __name__ == "__main__":
    unittest.main()
