## Değerlendirme takımı v0.2 (degerlendirme/puanla.py, CPU fp32, 2 iş parçacığı)

| Görev | Madde | Şans | 98M | 24M | ≈ std. hata |
|---|---|---|---|---|---|
| `sonraki_cumle_en` | 497 | 0,250 | 0,567 | 0,511 | 0,022 |
| `sonraki_cumle_tr` | 494 | 0,250 | 0,510 | 0,476 | 0,022 |
| `sozluk_bosluk_en` | 500 | 0,250 | 0,770 | 0,704 | 0,019 |
| `sozluk_bosluk_tr` | 500 | 0,250 | 0,564 | 0,460 | 0,022 |
| `ud_morfoloji_tr` | 921 | 0,500 | 0,875 | 0,820 | 0,011 |

## Standart testler (degerlendirme/standart/standart.py, GPU fp32, TF32 kapalı, SDPA math, sıfır atış)

| Test | Bölüm | n | Bağlamı kırpılan | Şans | 98M acc | 98M acc_norm_byte | 24M acc | 24M acc_norm_byte | ≈ std. hata |
|---|---|---|---|---|---|---|---|---|---|
| piqa | validation | 1838 | 3 (+1 adayı da) | 0,500 | 0,531 | 0,523 | 0,536 | 0,529 | 0,012 |
| arc_easy | test | 2376 | 0 | 0,250 | 0,312 | 0,324 | 0,295 | 0,310 | 0,010 |
| xcopa_tr | test | 500 | 0 | 0,500 | 0,530 | 0,510 | 0,554 | 0,514 | 0,022 |
| belebele_tur_Latn | test | 900 | 38 | 0,250 | 0,269 | 0,243 | 0,279 | 0,261 | 0,015 |
| belebele_eng_Latn | test | 900 | 6 | 0,250 | 0,258 | 0,241 | 0,274 | 0,257 | 0,015 |
| LAMBADA (son sözcük, açgözlü) | test | 5153 | 0 | 0 | 0,115 | ppl 1309 | 0,099 | ppl 2388 | 0,004 |
| HellaSwag | – | – | – | 0,250 | atlandı | | atlandı | | |
