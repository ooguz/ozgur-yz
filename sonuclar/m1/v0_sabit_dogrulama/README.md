# M1 v0 ağırlıkları, sabit doğrulama kümesinde

`sonuclar/makale_kosulari/sabit_dogrulama.py` (97692dd) ile aynı ölçüm; yalnızca yollar Mac'e ve 4 M1 koşusuna uyarlandı (`sabit_dogrulama_m1.py`).
val.bin Mac'te dökümden yeniden üretildi (`71ac6bb8…`, Z240 ile aynı). Pencere listesi sha256 `77c440ca…`, Z240 ile aynı.

| Tohum | M1 sabit küme | Z240 sabit küme | Fark | Z240 6 tohum ±2σ [1,019912, 1,033948] içinde |
|---|---|---|---|---|
| 1234 | 1,025828 | 1,025735 | +%0,009 | evet |
| 1001 | 1,029202 | 1,028609 | +%0,058 | evet |
| 1002 | 1,031859 | 1,031809 | +%0,005 | evet |
| 1003 | 1,028238 | 1,028135 | +%0,010 | evet |

M1 4 tohum: ortalama 1,028782, σ 0,002494. Süre 7 dk 45 sn (2 iş parçacığı).
