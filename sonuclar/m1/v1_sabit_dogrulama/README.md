# M1 v1 ağırlıkları, sabit doğrulama kümesinde

`sonuclar/makale_kosulari/sabit_dogrulama.py` (b9503d5), değiştirilmeden:
`PYTHONPATH=. python sonuclar/makale_kosulari/sabit_dogrulama.py --config config_v1.json --val <veri_bpe16k/val.bin> --kosular 1234=kosu_v1_m1_1234,1001=kosu_v1_m1_1001,1002=kosu_v1_m1_1002 --pencere-cikti pencereler_v1.npy --cikti sonuc.json`
val.bin `c2145c0c…` (Mac'te dökümlerden kuruldu), pencere listesi sha256 `1e40fdeb…`, Z240 ile aynı. Süre 13 dk 12 sn.

| Tohum | M1 sabit küme | Eski ölçüm | Z240 1234 (3,383775) ile fark |
|---|---|---|---|
| 1234 | 3,383468 | 3,406654 | −%0,009 |
| 1001 | 3,390089 | 3,414706 | +%0,187 |
| 1002 | 3,380101 | 3,340211 | −%0,109 |

M1 3 tohum: ortalama 3,384553, σ 0,005081 (eski ölçümde 0,040884), ±2σ [3,374390, 3,394716]. Z240'ın 3,383775'i aralıkta.
