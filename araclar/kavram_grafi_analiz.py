#!/usr/bin/env python3
"""Kavram ağı ve alıntılar veritabanı doğrulama, graf analizi, yol bulma ve docs senkronizasyon aracı."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

KOK_DIZIN = Path(__file__).resolve().parent.parent
VARSAYILAN_KAVRAM_YOLU = KOK_DIZIN / "veri" / "kavram_agi.json"
VARSAYILAN_ALINTI_YOLU = KOK_DIZIN / "veri" / "alintilar.json"
VARSAYILAN_DOCS_JS_YOLU = KOK_DIZIN / "docs" / "data.js"

GECERLI_KATEGORILER = frozenset({"imge", "kuram", "dusunur"})
GECERLI_ASAMALAR = frozenset({"asama_1", "asama_2", "asama_3", "butun"})
GECERLI_TEMALAR = frozenset({"ust_akil", "oz_yikim", "put_sehri", "fert_toplum"})
GECERLI_ALINTI_TURLERI = frozenset({"dogrudan_alinti", "kavramsal_ozet"})


def veri_yukle(
    kavram_yolu: Path = VARSAYILAN_KAVRAM_YOLU,
    alinti_yolu: Path = VARSAYILAN_ALINTI_YOLU,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Kavram ağı ve alıntılar JSON dosyalarını UTF-8 olarak yükler."""
    kavram_verisi = json.loads(kavram_yolu.read_text(encoding="utf-8"))
    alintilar = json.loads(alinti_yolu.read_text(encoding="utf-8"))
    return kavram_verisi, alintilar


def butunluk_dogrula(
    kavram_verisi: dict[str, Any],
    alintilar: list[dict[str, Any]],
) -> list[str]:
    """Kavram ağı ve alıntılar arasındaki tüm şema ve referans kurallarını denetler."""
    hatalar: list[str] = []

    kavramlar = kavram_verisi.get("kavramlar", [])
    baglantilar = kavram_verisi.get("baglantilar", [])

    gorulen_id: set[str] = set()
    for idx, dugum in enumerate(kavramlar):
        did = dugum.get("id", "")
        if not did:
            hatalar.append(f"Kavram #{idx}: boş id.")
            continue
        if did in gorulen_id:
            hatalar.append(f"Yinelenen kavram id: {did}")
        gorulen_id.add(did)

        if dugum.get("kategori") not in GECERLI_KATEGORILER:
            hatalar.append(f"Kavram {did}: geçersiz kategori '{dugum.get('kategori')}'.")
        if dugum.get("asama") not in GECERLI_ASAMALAR:
            hatalar.append(f"Kavram {did}: geçersiz aşama '{dugum.get('asama')}'.")
        if not dugum.get("ad") or not dugum.get("ozet"):
            hatalar.append(f"Kavram {did}: 'ad' veya 'ozet' eksik.")

    for idx, kenar in enumerate(baglantilar):
        kaynak = kenar.get("kaynak", "")
        hedef = kenar.get("hedef", "")
        if kaynak not in gorulen_id:
            hatalar.append(f"Bağlantı #{idx}: tanımsız kaynak '{kaynak}'.")
        if hedef not in gorulen_id:
            hatalar.append(f"Bağlantı #{idx}: tanımsız hedef '{hedef}'.")
        if kaynak == hedef and kaynak:
            hatalar.append(f"Bağlantı #{idx}: öz-döngü yasak '{kaynak}'.")
        agirlik = kenar.get("agirlik")
        if not isinstance(agirlik, int) or not (1 <= agirlik <= 3):
            hatalar.append(f"Bağlantı #{idx} ({kaynak}->{hedef}): ağırlık 1-3 arası tamsayı olmalı.")

    gorulen_alinti: set[str] = set()
    for idx, kayit in enumerate(alintilar):
        aid = kayit.get("id", "")
        if not aid:
            hatalar.append(f"Alıntı #{idx}: boş id.")
            continue
        if aid in gorulen_alinti:
            hatalar.append(f"Yinelenen alıntı id: {aid}")
        gorulen_alinti.add(aid)

        if kayit.get("tema") not in GECERLI_TEMALAR:
            hatalar.append(f"Alıntı {aid}: geçersiz tema '{kayit.get('tema')}'.")
        if kayit.get("tur") not in GECERLI_ALINTI_TURLERI:
            hatalar.append(f"Alıntı {aid}: geçersiz tür '{kayit.get('tur')}'.")
        iliskili = kayit.get("iliskili_dugumler", [])
        if not iliskili:
            hatalar.append(f"Alıntı {aid}: en az bir ilişkili düğüm bulunmalı.")
        for dugum_id in iliskili:
            if dugum_id not in gorulen_id:
                hatalar.append(f"Alıntı {aid}: tanımsız düğüm referansı '{dugum_id}'.")

    return hatalar


def graf_komsu_haritasi(kavram_verisi: dict[str, Any]) -> dict[str, list[tuple[str, dict[str, Any]]]]:
    """Yönsüz komşuluk listesini üretir."""
    komsular: dict[str, list[tuple[str, dict[str, Any]]]] = {
        d["id"]: [] for d in kavram_verisi.get("kavramlar", [])
    }
    for kenar in kavram_verisi.get("baglantilar", []):
        k, h = kenar["kaynak"], kenar["hedef"]
        if k in komsular and h in komsular:
            komsular[k].append((h, kenar))
            komsular[h].append((k, kenar))
    return komsular


def bagli_bilesen_sayisi(kavram_verisi: dict[str, Any]) -> int:
    """Yönsüz graf üzerindeki bağlı bileşen sayısını hesaplar."""
    komsular = graf_komsu_haritasi(kavram_verisi)
    ziyaret: set[str] = set()
    bilesenler = 0

    for baslangic in komsular:
        if baslangic in ziyaret:
            continue
        bilesenler += 1
        kuyruk = deque([baslangic])
        ziyaret.add(baslangic)
        while kuyruk:
            mevcut = kuyruk.popleft()
            for komsu, _ in komsular[mevcut]:
                if komsu not in ziyaret:
                    ziyaret.add(komsu)
                    kuyruk.append(komsu)
    return bilesenler


def en_kisa_yol(
    kavram_verisi: dict[str, Any],
    kaynak_id: str,
    hedef_id: str,
) -> list[dict[str, Any]] | None:
    """BFS ile iki kavram arasındaki en kısa kavramsal yolu (düğüm+kenar adımları) bulur."""
    dugumler = {d["id"]: d for d in kavram_verisi.get("kavramlar", [])}
    if kaynak_id not in dugumler or hedef_id not in dugumler:
        return None
    if kaynak_id == hedef_id:
        return [{"dugum": dugumler[kaynak_id], "kenar": None}]

    komsular = graf_komsu_haritasi(kavram_verisi)
    ziyaret = {kaynak_id}
    ebeveyn: dict[str, tuple[str, dict[str, Any]] | None] = {kaynak_id: None}
    kuyruk = deque([kaynak_id])

    while kuyruk:
        mevcut = kuyruk.popleft()
        for komsu, kenar in komsular[mevcut]:
            if komsu not in ziyaret:
                ziyaret.add(komsu)
                ebeveyn[komsu] = (mevcut, kenar)
                if komsu == hedef_id:
                    yol: list[dict[str, Any]] = []
                    imlec: str | None = hedef_id
                    while imlec is not None:
                        onceki = ebeveyn[imlec]
                        yol.append(
                            {
                                "dugum": dugumler[imlec],
                                "kenar": onceki[1] if onceki else None,
                            }
                        )
                        imlec = onceki[0] if onceki else None
                    yol.reverse()
                    return yol
                kuyruk.append(komsu)
    return None


def graf_raporu_olustur(
    kavram_verisi: dict[str, Any],
    alintilar: list[dict[str, Any]],
) -> dict[str, Any]:
    """Graf metriklerini, dağılımları ve en merkezi düğümleri hesaplar."""
    kavramlar = kavram_verisi.get("kavramlar", [])
    baglantilar = kavram_verisi.get("baglantilar", [])
    dugum_haritasi = {d["id"]: d for d in kavramlar}

    kategori_dagilimi = Counter(d["kategori"] for d in kavramlar)
    asama_dagilimi = Counter(d["asama"] for d in kavramlar)
    tema_dagilimi = Counter(a["tema"] for a in alintilar)

    derece: Counter[str] = Counter()
    for k in baglantilar:
        derece[k["kaynak"]] += 1
        derece[k["hedef"]] += 1

    en_merkezi = [
        {
            "id": did,
            "ad": dugum_haritasi[did]["ad"],
            "kategori": dugum_haritasi[did]["kategori"],
            "derece": sayi,
        }
        for did, sayi in derece.most_common(8)
        if did in dugum_haritasi
    ]

    return {
        "dugum_sayisi": len(kavramlar),
        "baglanti_sayisi": len(baglantilar),
        "alinti_sayisi": len(alintilar),
        "bagli_bilesen_sayisi": bagli_bilesen_sayisi(kavram_verisi),
        "kategori_dagilimi": dict(kategori_dagilimi),
        "asama_dagilimi": dict(asama_dagilimi),
        "tema_dagilimi": dict(tema_dagilimi),
        "en_merkezi_dugumler": en_merkezi,
    }


def alinti_filtrele(
    alintilar: list[dict[str, Any]],
    tema: str | None = None,
    dusunur: str | None = None,
) -> list[dict[str, Any]]:
    """Tema veya yazar/metin aramasına göre alıntıları filtreler."""
    sonuc = alintilar
    if tema:
        sonuc = [a for a in sonuc if a.get("tema") == tema]
    if dusunur:
        aranan = dusunur.replace("İ", "i").replace("I", "ı").lower()
        sonuc = [
            a
            for a in sonuc
            if aranan in a.get("yazar", "").replace("İ", "i").replace("I", "ı").lower()
            or aranan in a.get("eser", "").replace("İ", "i").replace("I", "ı").lower()
        ]
    return sonuc


def mermaid_uret(kavram_verisi: dict[str, Any], yalniz_imgeler: bool = False) -> str:
    """Kavram ağından Mermaid flowchart TD diyagramı üretir."""
    kavramlar = kavram_verisi.get("kavramlar", [])
    baglantilar = kavram_verisi.get("baglantilar", [])

    if yalniz_imgeler:
        gecerli = {d["id"] for d in kavramlar if d["kategori"] == "imge"}
    else:
        gecerli = {d["id"] for d in kavramlar}

    satirlar = ["flowchart TD"]
    for d in kavramlar:
        if d["id"] not in gecerli:
            continue
        etiket = d["ad"].replace('"', "'")
        satirlar.append(f'    {d["id"]}["{etiket}"]')

    for k in baglantilar:
        if k["kaynak"] in gecerli and k["hedef"] in gecerli:
            satirlar.append(f'    {k["kaynak"]} -->|"{k["iliski"]}"| {k["hedef"]}')

    return "\n".join(satirlar)


def docs_data_senkronize_et(
    kavram_verisi: dict[str, Any],
    alintilar: list[dict[str, Any]],
    cikti_yolu: Path = VARSAYILAN_DOCS_JS_YOLU,
) -> Path:
    """veri/kavram_agi.json ve veri/alintilar.json verilerini tek dosyada docs/data.js olarak üretir."""
    birlesik = {
        "meta": kavram_verisi.get("meta", {}),
        "asamalar": kavram_verisi.get("asamalar", []),
        "kavramlar": kavram_verisi.get("kavramlar", []),
        "baglantilar": kavram_verisi.get("baglantilar", []),
        "alintilar": alintilar,
    }
    icerik = (
        "// Bu dosya araclar/kavram_grafi_analiz.py --sync-docs tarafindan otomatik uretilmistir.\n"
        "// Ana veri kaynaklari: veri/kavram_agi.json ve veri/alintilar.json\n"
        f"window.DEVRIM_DATA = {json.dumps(birlesik, ensure_ascii=False, indent=2)};\n"
    )
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    cikti_yolu.write_text(icerik, encoding="utf-8")
    return cikti_yolu


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="devrimi-deviren-devrim kavram ağı ve alıntılar analiz aracı."
    )
    parser.add_argument("--dogrula", action="store_true", help="Veri bütünlüğünü doğrula")
    parser.add_argument("--rapor", action="store_true", help="Graf metriklerini ve merkezilik raporunu yazdır")
    parser.add_argument("--yol", nargs=2, metavar=("KAYNAK_ID", "HEDEF_ID"), help="İki kavram arası en kısa yolu bul")
    parser.add_argument("--alinti", action="store_true", help="Alıntılar kütüphanesini listele/filtrele")
    parser.add_argument("--tema", choices=sorted(GECERLI_TEMALAR), help="Alıntı teması filtresi")
    parser.add_argument("--dusunur", help="Yazar veya eser adı filtresi")
    parser.add_argument("--mermaid", action="store_true", help="Mermaid akış diyagramı üret")
    parser.add_argument("--yalniz-imgeler", action="store_true", help="Mermaid çıktısında yalnızca şiir imgelerini göster")
    parser.add_argument("--sync-docs", action="store_true", help="docs/data.js dosyasını veri/*.json'dan yeniden üret")

    args = parser.parse_args(argv)

    if not any([args.dogrula, args.rapor, args.yol, args.alinti, args.mermaid, args.sync_docs]):
        parser.print_help()
        return 0

    kavram_verisi, alintilar = veri_yukle()

    if args.dogrula:
        hatalar = butunluk_dogrula(kavram_verisi, alintilar)
        if hatalar:
            print("DOĞRULAMA HATALARI:", file=sys.stderr)
            for h in hatalar:
                print(f" - {h}", file=sys.stderr)
            return 1
        print("[OK] Veri bütünlüğü doğrulandı: 0 hata.")

    if args.sync_docs:
        hatalar = butunluk_dogrula(kavram_verisi, alintilar)
        if hatalar:
            print("Senkronizasyon öncesi doğrulama hatası:", hatalar, file=sys.stderr)
            return 1
        yol = docs_data_senkronize_et(kavram_verisi, alintilar)
        print(f"[OK] Web arayüzü verisi güncellendi: {yol}")

    if args.rapor:
        rapor = graf_raporu_olustur(kavram_verisi, alintilar)
        print("\n=== KAVRAM AĞI RAPORU ===")
        print(f"Düğüm Sayısı    : {rapor['dugum_sayisi']}")
        print(f"Bağlantı Sayısı : {rapor['baglanti_sayisi']}")
        print(f"Alıntı Sayısı   : {rapor['alinti_sayisi']}")
        print(f"Bağlı Bileşen   : {rapor['bagli_bilesen_sayisi']}")
        print(f"Kategoriler     : {rapor['kategori_dagilimi']}")
        print(f"Aşamalar        : {rapor['asama_dagilimi']}")
        print("En Merkezi Düğümler:")
        for m in rapor["en_merkezi_dugumler"]:
            print(f" - {m['ad']} ({m['id']}, {m['kategori']}): {m['derece']} bağlantı")

    if args.yol:
        kaynak_id, hedef_id = args.yol
        yol = en_kisa_yol(kavram_verisi, kaynak_id, hedef_id)
        if yol is None:
            print(f"'{kaynak_id}' ile '{hedef_id}' arasında yol bulunamadı.", file=sys.stderr)
            return 1
        print(f"\n=== KAVRAMSAL YOL: {kaynak_id} -> {hedef_id} ({len(yol) - 1} adım) ===")
        for idx, adim in enumerate(yol):
            dugum = adim["dugum"]
            if idx == 0:
                print(f"  [{dugum['id']}] {dugum['ad']} ({dugum['kategori']})")
            else:
                kenar = adim["kenar"]
                print(f"     --({kenar['iliski']}: {kenar['aciklama']})-->")
                print(f"  [{dugum['id']}] {dugum['ad']} ({dugum['kategori']})")

    if args.alinti:
        filtreli = alinti_filtrele(alintilar, tema=args.tema, dusunur=args.dusunur)
        print(f"\n=== ALINTILAR ({len(filtreli)} kayıt) ===")
        for a in filtreli:
            print(f"- [{a['tema']} | {a['tur']}] {a['yazar']} ({a['eser']}): {a['metin']}")

    if args.mermaid:
        print(mermaid_uret(kavram_verisi, yalniz_imgeler=args.yalniz_imgeler))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
