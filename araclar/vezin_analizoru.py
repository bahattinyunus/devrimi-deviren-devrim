#!/usr/bin/env python3
"""Türkçe şiir ve metinler için hece ölçüsü, durak, kafiye ve fonetik yoğunluk analizörü."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SESLI_HARFLER = frozenset("aeıioöuü")
TURKCE_HARFLER = frozenset("abcçdefgğhıijklmnoöprsştuüvyz")
SERT_SURTUNMELI = frozenset("fsşh")
SERT_PATLAMALI = frozenset("pçtk")
YUMUSAK_AKICI = frozenset("lmnr")

ORNEK_METIN = """Gönülde yanar durur eski devirden ateş;
Surlarda açar gedik yeni bir çağ gelecek;
Kendi putunu yıkan hakikati bilecek;
Ufuktan doğar artık hiç batmayan bir güneş."""


def tr_kucult(metin: str) -> str:
    """Türkçe büyük/küçük harf kurallarına uygun olarak metni küçültür."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def kelime_hece_say(kelime: str) -> int:
    """Bir kelimedeki Türkçe ünlü harf sayısına göre hece sayısını döndürür."""
    temiz = tr_kucult(kelime)
    return sum(1 for ch in temiz if ch in SESLI_HARFLER)


def dize_hece_say(dize: str) -> int:
    """Bir dizedeki toplam hece sayısını döndürür."""
    return kelime_hece_say(dize)


def durak_kalibi_coz(kalip: str) -> list[int]:
    """'7+7' veya '4+4+3' biçimindeki durak kalıbını tam sayı listesine çevirir."""
    parcalar = [p.strip() for p in kalip.split("+") if p.strip()]
    if not parcalar:
        raise ValueError(f"Geçersiz durak kalıbı: {kalip!r}")
    sonuc: list[int] = []
    for p in parcalar:
        deger = int(p)
        if deger <= 0:
            raise ValueError(f"Durak değeri pozitif olmalıdır: {kalip!r}")
        sonuc.append(deger)
    return sonuc


def dize_durak_cozumle(dize: str, kalip: str = "7+7") -> dict[str, Any]:
    """Dizenin verilen durak kalıbına kelime bölmeden uyup uymadığını kontrol eder."""
    hedef_duraklar = durak_kalibi_coz(kalip)
    hedef_toplam = sum(hedef_duraklar)

    kelimeler = [k for k in re.split(r"\s+", dize.strip()) if k]
    kelime_heceleri = [(k, kelime_hece_say(k)) for k in kelimeler]
    toplam_hece = sum(h for _, h in kelime_heceleri)

    if toplam_hece != hedef_toplam:
        return {
            "uygun": False,
            "toplam_hece": toplam_hece,
            "hedef_hece": hedef_toplam,
            "durak_isaretli": dize.strip(),
            "bolumler": [],
        }

    bolumler: list[str] = []
    mevcut_kelimeler: list[str] = []
    biriken = 0
    durak_indeksi = 0

    for kelime, hece in kelime_heceleri:
        mevcut_kelimeler.append(kelime)
        biriken += hece
        if durak_indeksi < len(hedef_duraklar) and biriken == hedef_duraklar[durak_indeksi]:
            bolumler.append(" ".join(mevcut_kelimeler))
            mevcut_kelimeler = []
            biriken = 0
            durak_indeksi += 1
        elif durak_indeksi < len(hedef_duraklar) and biriken > hedef_duraklar[durak_indeksi]:
            return {
                "uygun": False,
                "toplam_hece": toplam_hece,
                "hedef_hece": hedef_toplam,
                "durak_isaretli": dize.strip(),
                "bolumler": [],
            }

    uygun = durak_indeksi == len(hedef_duraklar) and not mevcut_kelimeler
    return {
        "uygun": uygun,
        "toplam_hece": toplam_hece,
        "hedef_hece": hedef_toplam,
        "durak_isaretli": " / ".join(bolumler) if uygun else dize.strip(),
        "bolumler": bolumler if uygun else [],
    }


def _dize_son_kelime(dize: str) -> str:
    """Dizenin sonundaki noktalama işaretlerinden arındırılmış son kelimeyi döndürür."""
    temiz = tr_kucult(dize)
    kelimeler = re.findall(r"[a-zçğıöşü]+", temiz)
    return kelimeler[-1] if kelimeler else ""


def _kafiye_anahtari(kelime: str) -> str:
    """Kelimenin kafiye karşılaştırması için fonetik son ek anahtarını üretir."""
    if not kelime:
        return ""
    son_sesli_indeksi = -1
    for i in range(len(kelime) - 1, -1, -1):
        if kelime[i] in SESLI_HARFLER:
            son_sesli_indeksi = i
            break
    if son_sesli_indeksi == -1:
        return kelime[-2:]
    kuyruk = kelime[son_sesli_indeksi:]
    if len(kuyruk) >= 2:
        return kuyruk
    # Son sesli en sondayken bir önceki ünsüzü de dahil ederek kafiye hassasiyetini artır
    bas = max(0, son_sesli_indeksi - 1)
    return kelime[bas:]


def kafiye_semasi_cikar(dizeler: list[str]) -> dict[str, Any]:
    """Verilen dizeler listesi için kafiye şeması (ör. 'abba') ve son ses detaylarını hesaplar."""
    harf_etiketleri = "abcdefghijklmnopqrstuvwxyz"
    anahtar_harf: dict[str, str] = {}
    sema_listesi: list[str] = []
    son_kelimeler: list[str] = []
    son_ekler: list[str] = []

    for dize in dizeler:
        son_kelime = _dize_son_kelime(dize)
        anahtar = _kafiye_anahtari(son_kelime)
        son_kelimeler.append(son_kelime)
        son_ekler.append(anahtar)
        if not anahtar:
            sema_listesi.append("?")
            continue
        if anahtar not in anahtar_harf:
            siradaki = harf_etiketleri[len(anahtar_harf) % len(harf_etiketleri)]
            anahtar_harf[anahtar] = siradaki
        sema_listesi.append(anahtar_harf[anahtar])

    return {
        "sema": "".join(sema_listesi),
        "son_kelimeler": son_kelimeler,
        "kafiye_ekleri": son_ekler,
    }


def fonetik_yogunluk_analizi(metin: str) -> dict[str, Any]:
    """Metindeki ünsüz gruplarını ve özellikle sert sürtünmeli '-ş' yoğunluğunu hesaplar."""
    temiz = tr_kucult(metin)
    harfler = [ch for ch in temiz if ch in TURKCE_HARFLER]
    unsuzler = [ch for ch in harfler if ch not in SESLI_HARFLER]

    sayac = Counter(unsuzler)
    toplam_harf = len(harfler)
    toplam_unsuz = len(unsuzler)

    sert_surtunmeli_sayi = sum(sayac[c] for c in SERT_SURTUNMELI)
    sert_patlamali_sayi = sum(sayac[c] for c in SERT_PATLAMALI)
    yumusak_akici_sayi = sum(sayac[c] for c in YUMUSAK_AKICI)
    se_sayisi = sayac["ş"]

    dizeler = [d.strip() for d in metin.splitlines() if d.strip()]
    dize_sonu_se = sum(
        1 for d in dizeler if (_dize_son_kelime(d).endswith("ş"))
    )

    return {
        "toplam_harf": toplam_harf,
        "toplam_unsuz": toplam_unsuz,
        "sert_surtunmeli": sert_surtunmeli_sayi,
        "sert_patlamali": sert_patlamali_sayi,
        "yumusak_akici": yumusak_akici_sayi,
        "se_harfi_sayisi": se_sayisi,
        "se_orani_yuzde": round((se_sayisi / toplam_unsuz) * 100, 2) if toplam_unsuz else 0.0,
        "dize_sonu_se_sayisi": dize_sonu_se,
        "en_sik_unsuzler": sayac.most_common(5),
    }


def metin_analiz_et(metin: str, kalip: str = "7+7") -> dict[str, Any]:
    """Metni kıtalar ve dizeler bazında tam yapısal ve fonetik analize tabi tutar."""
    bloklar = [b.strip() for b in re.split(r"\n\s*\n", metin.strip()) if b.strip()]
    tum_dizeler: list[str] = []
    kitalar: list[dict[str, Any]] = []

    for idx, blok in enumerate(bloklar, start=1):
        dizeler = [d.strip() for d in blok.splitlines() if d.strip()]
        tum_dizeler.extend(dizeler)
        dize_detaylari = []
        for d_idx, dize in enumerate(dizeler, start=1):
            durak = dize_durak_cozumle(dize, kalip=kalip)
            dize_detaylari.append({"no": d_idx, "metin": dize, **durak})
        kafiye = kafiye_semasi_cikar(dizeler)
        kitalar.append(
            {
                "kita_no": idx,
                "dize_sayisi": len(dizeler),
                "kafiye_semasi": kafiye["sema"],
                "son_kelimeler": kafiye["son_kelimeler"],
                "dizeler": dize_detaylari,
            }
        )

    uygun_dize = sum(
        1 for k in kitalar for d in k["dizeler"] if d["uygun"]
    )
    toplam_dize = len(tum_dizeler)

    return {
        "kalip": kalip,
        "kita_sayisi": len(kitalar),
        "toplam_dize": toplam_dize,
        "kaliba_uygun_dize": uygun_dize,
        "uyum_orani_yuzde": round((uygun_dize / toplam_dize) * 100, 2) if toplam_dize else 0.0,
        "kitalar": kitalar,
        "fonetik": fonetik_yogunluk_analizi(metin),
    }


def rapor_metin_formatla(sonuc: dict[str, Any]) -> str:
    """Analiz sonucunu okunabilir düz metin raporuna dönüştürür."""
    satirlar = [
        "=== TÜRKÇE VEZİN VE FONETİK ANALİZ RAPORU ===",
        f"Hedef Kalıp : {sonuc['kalip']}",
        f"Kıta / Dize : {sonuc['kita_sayisi']} kıta, {sonuc['toplam_dize']} dize",
        f"Kalıp Uyumu : {sonuc['kaliba_uygun_dize']}/{sonuc['toplam_dize']} (%{sonuc['uyum_orani_yuzde']})",
        "",
    ]
    for kita in sonuc["kitalar"]:
        satirlar.append(
            f"[Kıta {kita['kita_no']}] Kafiye Şeması: {kita['kafiye_semasi']} "
            f"({', '.join(kita['son_kelimeler'])})"
        )
        for d in kita["dizeler"]:
            durum = "UYGUN" if d["uygun"] else f"FARKLI ({d['toplam_hece']}/{d['hedef_hece']})"
            satirlar.append(f"  {d['no']}. [{d['toplam_hece']:2d} hece | {durum}] {d['durak_isaretli']}")
        satirlar.append("")

    fon = sonuc["fonetik"]
    satirlar.extend(
        [
            "--- Fonetik Yoğunluk ---",
            f"Toplam Harf / Ünsüz   : {fon['toplam_harf']} / {fon['toplam_unsuz']}",
            f"Sert Sürtünmeli (fsşh): {fon['sert_surtunmeli']}",
            f"Sert Patlamalı (pçtk) : {fon['sert_patlamali']}",
            f"Yumuşak Akıcı (lmnr)  : {fon['yumusak_akici']}",
            f"'ş' Sesi / Dize Sonu  : {fon['se_harfi_sayisi']} (%{fon['se_orani_yuzde']}) | "
            f"{fon['dize_sonu_se_sayisi']} dize sonu",
        ]
    )
    return "\n".join(satirlar)


def rapor_markdown_formatla(sonuc: dict[str, Any]) -> str:
    """Analiz sonucunu Markdown tablo formatına dönüştürür."""
    satirlar = [
        f"## Vezin ve Fonetik Analizi (`{sonuc['kalip']}`)",
        "",
        f"- **Kıta / Dize:** {sonuc['kita_sayisi']} kıta / {sonuc['toplam_dize']} dize",
        f"- **Kalıp Uyumu:** {sonuc['kaliba_uygun_dize']}/{sonuc['toplam_dize']} (%{sonuc['uyum_orani_yuzde']})",
        "",
    ]
    for kita in sonuc["kitalar"]:
        satirlar.append(f"### Kıta {kita['kita_no']} — Kafiye: `{kita['kafiye_semasi']}`")
        satirlar.append("")
        satirlar.append("| No | Hece | Durum | Duraklı Okuma |")
        satirlar.append("| :--- | :--- | :--- | :--- |")
        for d in kita["dizeler"]:
            durum = "Uygun" if d["uygun"] else "Uyumsuz"
            satirlar.append(f"| {d['no']} | {d['toplam_hece']} | {durum} | {d['durak_isaretli']} |")
        satirlar.append("")
    return "\n".join(satirlar)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Türkçe şiirler için hece ölçüsü, durak, kafiye ve fonetik analizörü."
    )
    kaynak_grup = parser.add_mutually_exclusive_group(required=True)
    kaynak_grup.add_argument("--dosya", type=Path, help="Analiz edilecek UTF-8 metin dosyasının yolu")
    kaynak_grup.add_argument("--stdin", action="store_true", help="Metni standart girdiden (stdin) oku")
    kaynak_grup.add_argument("--ornek", action="store_true", help="Yerleşik 7+7 abba örnek metni analiz et")

    parser.add_argument("--kalip", default="7+7", help="Hedef durak kalıbı (varsayılan: 7+7)")
    parser.add_argument(
        "--format",
        choices=("metin", "markdown", "json"),
        default="metin",
        help="Çıktı formatı",
    )

    args = parser.parse_args(argv)

    if args.ornek:
        metin = ORNEK_METIN
    elif args.dosya:
        metin = args.dosya.read_text(encoding="utf-8")
    else:
        metin = sys.stdin.read()

    sonuc = metin_analiz_et(metin, kalip=args.kalip)

    if args.format == "json":
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    elif args.format == "markdown":
        print(rapor_markdown_formatla(sonuc))
    else:
        print(rapor_metin_formatla(sonuc))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
