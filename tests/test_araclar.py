#!/usr/bin/env python3
"""vezin_analizoru, kavram_grafi_analiz ve depo tutarlılığı için unittest paketi."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

KOK_DIZIN = Path(__file__).resolve().parent.parent
if str(KOK_DIZIN) not in sys.path:
    sys.path.insert(0, str(KOK_DIZIN))

from araclar import kavram_grafi_analiz as kga  # noqa: E402
from araclar import vezin_analizoru as va  # noqa: E402


class TestVezinAnalizoru(unittest.TestCase):
    def test_turkce_kucultme_ve_hece_sayimi(self) -> None:
        self.assertEqual(va.tr_kucult("İSTANBUL IŞIK ŞAFAK"), "istanbul ışık şafak")
        self.assertEqual(va.kelime_hece_say("İnanç"), 2)
        self.assertEqual(va.dize_hece_say("Gönülde yanar durur eski devirden ateş;"), 14)

    def test_durak_cozumleme_uygun_ve_uyumsuz(self) -> None:
        uygun = va.dize_durak_cozumle("Gönülde yanar durur eski devirden ateş;", "7+7")
        self.assertTrue(uygun["uygun"])
        self.assertEqual(uygun["toplam_hece"], 14)
        self.assertEqual(uygun["durak_isaretli"], "Gönülde yanar durur / eski devirden ateş;")

        # Toplam 14 hece ama 7. hece kelime ortasına denk geldiği için 7+7 durak uyumsuz olmalı
        bolunen = va.dize_durak_cozumle("Bir iki üç dört beşşşş altııı yedi sekiz on", "7+7")
        self.assertFalse(bolunen["uygun"])

    def test_ornek_metin_abba_ve_fonetik(self) -> None:
        sonuc = va.metin_analiz_et(va.ORNEK_METIN, kalip="7+7")
        self.assertEqual(sonuc["kita_sayisi"], 1)
        self.assertEqual(sonuc["toplam_dize"], 4)
        self.assertEqual(sonuc["kaliba_uygun_dize"], 4)
        self.assertEqual(sonuc["kitalar"][0]["kafiye_semasi"], "abba")
        self.assertEqual(sonuc["fonetik"]["dize_sonu_se_sayisi"], 2)
        self.assertGreaterEqual(sonuc["fonetik"]["se_harfi_sayisi"], 2)

    def test_cli_json_ciktisi(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(KOK_DIZIN / "araclar" / "vezin_analizoru.py"), "--ornek", "--format", "json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        veri = json.loads(proc.stdout)
        self.assertEqual(veri["kalip"], "7+7")
        self.assertEqual(veri["uyum_orani_yuzde"], 100.0)


class TestKavramGrafi(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kavram_verisi, cls.alintilar = kga.veri_yukle()

    def test_butunluk_sifir_hata_ve_asgari_boyutlar(self) -> None:
        hatalar = kga.butunluk_dogrula(self.kavram_verisi, self.alintilar)
        self.assertEqual(hatalar, [], f"Veri bütünlüğü hataları: {hatalar}")
        self.assertGreaterEqual(len(self.kavram_verisi["kavramlar"]), 36)
        self.assertGreaterEqual(len(self.kavram_verisi["baglantilar"]), 55)
        self.assertGreaterEqual(len(self.alintilar), 28)

    def test_graf_raporu_ve_tek_bagli_bilesen(self) -> None:
        rapor = kga.graf_raporu_olustur(self.kavram_verisi, self.alintilar)
        self.assertEqual(rapor["bagli_bilesen_sayisi"], 1)
        en_ust_id = rapor["en_merkezi_dugumler"][0]["id"]
        self.assertEqual(en_ust_id, "deliren_akillar")

    def test_en_kisa_yol_ve_alinti_filtreleme(self) -> None:
        yol = kga.en_kisa_yol(self.kavram_verisi, "put_sehri", "batmayan_gunes")
        self.assertIsNotNone(yol)
        assert yol is not None
        self.assertEqual(yol[0]["dugum"]["id"], "put_sehri")
        self.assertEqual(yol[-1]["dugum"]["id"], "batmayan_gunes")

        ust_akil = kga.alinti_filtrele(self.alintilar, tema="ust_akil")
        self.assertEqual(len(ust_akil), 7)
        haldun = kga.alinti_filtrele(self.alintilar, dusunur="Haldun")
        self.assertGreaterEqual(len(haldun), 1)

    def test_mermaid_ciktisi(self) -> None:
        diyagram = kga.mermaid_uret(self.kavram_verisi, yalniz_imgeler=True)
        self.assertTrue(diyagram.startswith("flowchart TD"))
        self.assertIn("put_sehri", diyagram)
        self.assertIn("batmayan_gunes", diyagram)


class TestDepoTutarliligi(unittest.TestCase):
    def test_readme_goreli_baglantilar_var_mi(self) -> None:
        readme = (KOK_DIZIN / "README.md").read_text(encoding="utf-8")
        # Markdown linklerini yakala: [etiket](hedef)
        baglantilar = re.findall(r"\[[^\]]+\]\(([^)]+)\)", readme)
        self.assertGreater(len(baglantilar), 10)

        for hedef in baglantilar:
            if hedef.startswith(("http://", "https://", "#")):
                continue
            yol_parcasi = hedef.split("#", 1)[0]
            if not yol_parcasi:
                continue
            gercek_yol = (KOK_DIZIN / yol_parcasi).resolve()
            self.assertTrue(
                gercek_yol.exists(),
                f"README.md içindeki bağlantı diskte bulunamadı: {hedef}",
            )

    def test_docs_data_js_guncel_mi(self) -> None:
        kavram_verisi, alintilar = kga.veri_yukle()
        docs_js = (KOK_DIZIN / "docs" / "data.js").read_text(encoding="utf-8")
        prefix = "window.DEVRIM_DATA = "
        idx = docs_js.find(prefix)
        self.assertNotEqual(idx, -1, "docs/data.js içinde window.DEVRIM_DATA bulunamadı.")
        json_metni = docs_js[idx + len(prefix) :].strip().rstrip(";")
        gomulu = json.loads(json_metni)
        self.assertEqual(gomulu["kavramlar"], kavram_verisi["kavramlar"])
        self.assertEqual(gomulu["baglantilar"], kavram_verisi["baglantilar"])
        self.assertEqual(gomulu["alintilar"], alintilar)


if __name__ == "__main__":
    unittest.main()
