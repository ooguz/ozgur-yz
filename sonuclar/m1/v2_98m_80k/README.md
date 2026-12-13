# v2 98M, M1'de 80.000 adım ara nokta kontrolü: geçti

Mac Mini M1, CPU fp32, `threads` 4, PyTorch 2.14.1. Config `egitim/v2/config_v2_98m.json` (sha256 `42a7b19e…`, 97.835.520 parametre, takvim 732.422 adım, warmup 2000), tohum 1234.
Komut: `egit.py --dur-adim 80000 --ckpt-adim 1000` (53304f2). Takvim değişmedi: 80.000. adımın öğrenme oranı 5,849e-4, Spark'la aynı.
Veri: `veri-v2` ön sürümü, 21 dosyanın sha256'sı SHA256SUMS ile aynı (`indir_v2_mac.sh`).

| Sabit pencere listesi | M1 | Spark (aynı adım) | Fark |
|---|---|---|---|
| son_tr (8.192) | 3,807860 | 3,810403 | −%0,067 |
| son_en (8.192) | 3,720707 | 3,718446 | +%0,061 |
| son ortalama | 3,764283 | 3,764424 | −%0,004 |
| egitim_ici (512) | 3,693788 | 3,694070 | −%0,008 |

Ölçüt (aynı adımda son_tr ve son_en %1 içinde) sağlandı. Ölçüm `sonuclar/makale_kosulari/sabit_v2.py` (dc12a3b), değiştirilmeden; 24 dk.
Ağırlık özeti M1 `cab768eb…`, Spark `63bd60bb…` (bit düzeyinde aynılık beklenmez). Eğitim içi val (adım 79.999): M1 3,73874, Spark 3,73986.

- Süre: 28 Ekim 12:15 → 1 Kasım 02:52 UTC, 86 sa 37 dk, ~3,90 sn/adım.
- İlk deneme 28 Ekim'de elektrik kesintisiyle 7.577. adımda durdu (kontrol noktası 10.000'de bir olduğu için yoktu); baştan başlatıldı. 5.000. adım doğrulama kaybı iki denemede bit düzeyinde aynı: 4,618679857254028.
