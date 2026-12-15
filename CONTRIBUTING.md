# Katkıda Bulunma Rehberi (`devrimi-deviren-devrim`)

Bu depo, Necip Fazıl Kısakürek'in *"Müjde"* şiirindeki felsefi çekirdeği disiplinlerarası bir düşünce ağına dönüştüren açık kaynaklı bir araştırma ve analiz projesidir. Yeni analiz makaleleri, düşünce tarihinden alıntılar, kavram ağı bağlantıları veya yazılım araçları için katkılarınızı memnuniyetle karşılıyoruz.

---

## Katkı Alanları

1. **Analiz Makaleleri (`analizler/`):** Epistemoloji, siyaset felsefesi, tasavvuf, sistem teorisi, sosyoloji veya karşılaştırmalı edebiyat ekseninde yeni metinler ekleyebilir ya da mevcut makaleleri derinleştirebilirsiniz.
2. **Kavram Ağı (`veri/kavram_agi.json`):** Yeni düşünürler, kuramlar, imgeler ve bunlar arasındaki anlamlı bağlantıları ekleyebilirsiniz.
3. **Alıntılar Kütüphanesi (`veri/alintilar.json`):** Dört ana tema (`ust_akil`, `oz_yikim`, `put_sehri`, `fert_toplum`) altında doğu ve batı düşünce tarihinden özgün alıntılar veya kavramsal özetler ekleyebilirsiniz.
4. **Analiz Araçları ve Web Arayüzü (`araclar/`, `docs/`):** Türkçe vezin/fonetik çözümleyiciyi geliştirebilir, graf analiz algoritmalarını zenginleştirebilir veya etkileşimli web arayüzünü iyileştirebilirsiniz.

---

## Veri Şeması Kuralları

### `veri/kavram_agi.json`
- Her düğüm (`kavramlar`) benzersiz, ASCII-küçük harfli ve alt çizgili bir `id` taşımalıdır (ör. `paradigma_kaymasi`).
- `kategori` alanı yalnızca `imge`, `kuram` veya `dusunur` değerlerinden biri olabilir.
- `asama` alanı `asama_1`, `asama_2`, `asama_3` veya `butun` değerlerinden biri olmalıdır.
- Her bağlantı (`baglantilar`) geçerli `kaynak` ve `hedef` düğüm ID'lerine işaret etmeli, `agirlik` 1 ile 3 arasında bir tam sayı olmalıdır.

### `veri/alintilar.json`
- `tema` alanı `ust_akil`, `oz_yikim`, `put_sehri` veya `fert_toplum` değerlerinden biri olmalıdır.
- `tur` alanı akademik dürüstlük gereği mutlaka doğru işaretlenmelidir:
  - `dogrudan_alinti`: Kaynak metnin doğrudan çevirisi veya özgün ifadesi.
  - `kavramsal_ozet`: Düşünürün ilgili eserindeki temel tezin kavramsal özeti / meali.
- `iliskili_dugumler` listesindeki her ID, `veri/kavram_agi.json` içinde tanımlı olmalıdır.

---

## Telif ve Akademik Etik İlkeleri

- Telif korumasındaki şiirlerin ve edebi metinlerin tamamını birebir kopyalamaktan kaçının; eleştirel/akademik inceleme sınırları dahilinde kısa iktibaslar ve analitik çözümlemeler kullanın.
- Her alıntı veya kavramsal özet için yazar ve eser adını açıkça belirtin.
- Dosya adlarında URL ve işletim sistemi uyumluluğu için ASCII-güvenli adlandırma kullanın (ör. `06-yeni-inceleme.md`).

---

## Geliştirme ve Doğrulama Akışı

Veri dosyalarında (`veri/*.json`) değişiklik yaptığınızda, etkileşimli web arayüzünün kullandığı `docs/data.js` dosyasını mutlaka yeniden üretin ve test paketini çalıştırın:

```bash
# 1. Web arayüzü verisini tek doğruluk kaynağından senkronize et
python araclar/kavram_grafi_analiz.py --sync-docs

# 2. Veri bütünlüğünü ve graf raporunu doğrula
python araclar/kavram_grafi_analiz.py --dogrula --rapor

# 3. Vezin analizörünü kontrol et
python araclar/vezin_analizoru.py --ornek

# 4. Tüm birim ve depo tutarlılık testlerini çalıştır
python -m unittest discover -s tests -v
```

Tüm testler hatasız geçtikten sonra açıklayıcı bir commit mesajıyla Pull Request açabilirsiniz.
