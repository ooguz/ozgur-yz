# Spark v2 24M eş (proxy) model, 5 tohum (5–7 Kasım 2026)

- Platform/kod/veri: DGX Spark GB10, torch 2.14.1+cu130, numpy 2.5.3; [`spark/egitim/egit_gpu_v2.py`](../../spark/egitim/egit_gpu_v2.py) 981ea37e…; config [`config_v2_es_24m.json`](../../config_v2_es_24m.json) (L10 d384, 244.141 adım, warmup 2000, toplu iş 16, ctx 256); veri manifest b193916108a3f2cffb6d709cc54c2e77ce46d3c57b792575a744c1ef7d60f5be. Betik [`spark/egitim/kosu_v2_devam.sh`](../../spark/egitim/kosu_v2_devam.sh) (4bae1e31…), kesintisiz (5 Kasım 19:54 → 7 Kasım 12:54 UTC, TUM_V2_BITTI).
- Eş model 98M'den yalnız boyut/uzunluk bakımından farklı (tanımdaki beyan edilen proxy maddesi).

## Eğitim sonu (rapor.json; eğitim içi val 20 toplu iş)
| tohum | agirlik_sha256 | son_dogrulama_kaybi | süre sn |
|---|---|---|---|
| 1001 | ca57bdd6acd49a08a2905f998c559d6d73ffd37033ad76fcc205149d51684b28 | 3.444131553173065 | 28245 |
| 1002 | 3f1c4b805e611d38383fc83cd9182b92cb07dd10c1d634968f0a0c53796f8fff | 3.4188923954963686 | 27746 |
| 1003 | bce61be16f4c8226ac428a4f0bc3285c9e7281863d2702ac67763ae68c5a182b | 3.448968732357025 | 28471 |
| 1004 | 82fbf2dc600b06698f869dc5da36f280d26dc7b9bd7e3197568c59765751d483 | 3.415641713142395 | 28543 |
| 1005 | 17c17d9ff4a3b4bcdc8ae9ba01c0376af569b9990ee81db9993005543b6208f7 | 3.3869794368743897 | 29088 |

## Sabit v2 pencereleri ([`sabit_v2.py`](../makale_kosulari/sabit_v2.py) dc12a3b, CPU fp32 2 iş parçacığı; nat/token)
Pencereler: son_tr val_tr.bin 8.192 (2e1a9039…), son_en val_en.bin 8.192 (45a2902e…), egitim_ici val.bin 512 (53b7e2f7…).

| tohum | son_tr | son_en | egitim_ici | son_ortalama |
|---|---|---|---|---|
| 1001 | 3.439575715106912 | 3.4347522645257413 | 3.3985644057393074 | 3.4371639898163266 |
| 1002 | 3.451444603735581 | 3.4484628275968134 | 3.4202809557318687 | 3.4499537156661972 |
| 1003 | 3.450699559180066 | 3.441782076843083 | 3.405955981463194 | 3.4462408180115744 |
| 1004 | 3.451024664565921 | 3.444940121844411 | 3.411919705569744 | 3.447982393205166 |
| 1005 | 3.4391490290872753 | 3.439083580393344 | 3.4045875407755375 | 3.4391163047403097 |

| özet | ortalama | σ | ±2σ |
|---|---|---|---|
| son_tr | 3.446378714335151 | 0.006412233160545184 | [3.433554248014061, 3.4592031806562415] |
| son_en | 3.4418041742406786 | 0.00527502089321173 | [3.431254132454255, 3.452354216027102] |
| egitim_ici | 3.4082617178559302 | 0.008226433204173 | [3.391808851447584, 3.4247145842642763] |
| son_ortalama | 3.4440914442879147 | 0.005631766054429908 | [3.432827912179055, 3.4553549763967744] |

## 98M 1234b sabit pencere (sabit_v2_98m_1234b.json)
ağırlık ef80d7bb…f82e (koşu 1 ile aynı): son_tr 3.091913166688755, son_en 3.1200093377847224, egitim_ici 3.075771614909172, son_ortalama 3.105961252236739 — koşu 1 ölçümüyle aynı.

## İlk platformlar arası karşılaştırma (Colab A100, tohum 1001; [`sonuclar/colab_a100_v2/`](../colab_a100_v2/README.md))
| liste | Spark 1001 | Colab A100 1001 | fark | Spark ±2σ içinde? |
|---|---|---|---|---|
| son_tr | 3.4395757 | 3.4359942 | −%0,10 | evet |
| son_en | 3.4347523 | 3.4293208 | −%0,16 | HAYIR (alt sınır 3.4312541) |
| egitim_ici | 3.3985644 | 3.3938591 | −%0,14 | evet |
Aynı tohumda %1 ölçütü rahatça sağlanıyor; son_en tek koşuda ±2σ'nın 0,002 altında. Ayrıntılı değerlendirme Colab başlığında.

Ham çıktılar Spark'ta (yayımlanmadı).
