# v3 218M (QK-norm, LR 2e-4), tohum 1234, ikinci koşu (1234b): sonuç

1234b, `sonuc_1234/` koşusunun aynı kod, config, veri ve tohumla Spark'ta yeniden yapılmış hâlidir. Amaç tam koşu ölçeğinde bit düzeyinde yeniden üretilebilirliği sınamaktır.

**Sonuç:** 1234b, 1234 ile bit düzeyinde aynı. Ağırlıklar, 76.294 adımın tamamının logu, ara ağırlık kopyaları, q/k izleme ve sabit pencere ölçümleri birebir eşleşti. Koşu dört kez kesilip `ckpt.pt`'den sürdürüldü; bu sonucu değiştirmedi.

- **Koşu:**
  - 22 Kasım 15:34 UTC'de başladı, 3 Aralık 20:38 UTC'de bitti; 76.294 adım ≈ 10,0 milyar token.
  - Kod `ec96fe17…`, config `d4f2f0c5…`, veri manifesti `55f97edb…`; 1234 ile aynı.
- **Kesintiler:** Her birinde koşu `kos_v3.sh` ile `ckpt.pt`'den `--devam` ile sürdürüldü.

| Sürdürme (UTC) | Sürdürülen adım | Not |
|---|---|---|
| 25 Kasım 10:30 | 12.000 | |
| 28 Kasım 17:33 | 42.000 | |
| 29 Kasım 20:45 | 49.000 | Kesintide log 49.955. adımdaydı; kopyası alındı. |
| 1 Aralık 23:18 | 59.000 | Makine 30 Kasım ~23:01'de yeniden başladı. Kesintide log 59.503. adımdaydı; kopyası alındı. |

  - Saklanan iki kesinti logu, 1234 logunun ilgili önekiyle bayt bayt aynı (`log_sha256.txt`).
  - Sürdürmede yeniden hesaplanan adımlar (49.000–49.955 ve 59.000–59.503) da aynı çıktı.
- **Ağırlık özeti:** `df0ebf468f4b65be6d05cfa0936220e109df3c21f672202929825f7b338094cf`; 1234 ile aynı.
  - `kos_v3.sh` sonucu: `1234 = 1234b BIT_AYNI` (`karsilastirma.txt`).
  - Ağırlıklar depoda değil, Spark'ta `odak/kosu_v3_218m_qkn_1234b/` altında.
- **Log:** `log.jsonl` 1234 ile bayt bayt aynı (`kos_v3.sh`: `log.jsonl AYNI`).
  - sha256 `e4e311cd…`. Bu dosya `sonuc_1234/log.jsonl.gz` içindekiyle aynı olduğu için buraya ayrıca eklenmedi.
- **Ara ağırlık kopyaları:** 2.500–70.000 arasındaki 13 kopyanın `agirlik_*.json` dosyaları 1234'tekilerle bayt bayt aynı. Bu dosyalar hem ağırlık özetini hem `.pt` dosyasının sha256'sını içerir.
- **rapor.json:** 1234'ünkiyle aynı. Son eğitim kaybı 2,1288, doğrulama kaybı **2,3672**.
- **q/k izleme** (`qk_izle.jsonl`): Dosya yolu dışında 13 satırın hepsi 1234 ile aynı.
- **Sabit v3 pencereleri** (`sabit_v3_218m_qkn_1234b.json`): Ölçüm CPU'da, fp32, 2 iş parçacığıyla yapıldı ve 3 Aralık 22:42 UTC'de bitti. Etiket ve ckpt yolu dışında `sabit_v3_218m_qkn_1234.json` ile aynı.

| egitim_ici | son_tr | son_en | son_kod | son_ortalama (tr+en)/2 |
|---|---|---|---|---|
| 2,6177 | 2,2852 | 2,7580 | 1,6168 | 2,5216 |

- **Hız:** Çoğunlukla 8,8–10,5 sn/adım arasında kaldı.
- **Dosyalar:**
  - `rapor.json`: ortam, config ve özetler.
  - `agirlik_*.json`: ağırlık kopyalarının özetleri.
  - `qk_izle.jsonl`.
  - `sabit_v3_218m_qkn_1234b.json`.
  - `karsilastirma.txt`: `kos_v3.sh`'in karşılaştırma çıktısı.
  - `log_sha256.txt`: tam log ile iki kesinti logunun sha256'ları, satır sayıları ve 1234 ile önek karşılaştırması.
