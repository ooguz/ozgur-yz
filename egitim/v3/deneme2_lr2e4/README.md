# İkinci deneme: tepe LR 2e-4, QK-norm yok (durduruldu)

- **Ayarlar:** `config_v3_218m_lr2e4.json`; kod `2dac865e…` (8b9d26e).
- **Koşu:** 12 Kasım 15:25'ten 13 Kasım 04:15 UTC'ye kadar, adım 0–7.113. Hız 6,45 sn/adım.
- **Kısa koşu sınaması:** 200 adım × 2 bit düzeyinde aynıydı (`1c826c73…`).
- **Kayıp:** Düzgün indi (2.000'de 4,38, 5.000'de 3,08, doğrulama 3,20). Sonra yerinde saydı: 7.000'de yaklaşık 3,00. Patlama olmadı.
- **Gradyan normu:** 5.000. adımdan sonra üstel büyüdü (100 adımlık medyan):

| Adım | 5.000 | 5.300 | 5.500 | 6.000 | 6.500 | 6.700 | 6.900 | 7.000 |
|---|---|---|---|---|---|---|---|---|
| Medyan | 0,62 | 1,45 | 2,48 | 1,85 | 2,90 | 4,83 | 6,86 | 9,00 |

  En yüksek değer 17,2. Kırpma eşiği 1,0 olduğu için güncellemeler sınırlandı.
- **Neden:** Dikkat logitlerinin büyümesi, yalnız 1. blokta. Ağırlık normları:

| Blok 1 | Adım 2.500 | Adım 5.000 | Adım 7.000 |
|---|---|---|---|
| q | 21 | 31 | 176 |
| k | 21 | 28 | 167 |
| v | 21 | 21 | 21 |

  - En büyük kafada q 64 ve k 61; diğer bloklarda q ve k yaklaşık 23 civarında kaldı.
  - İlk deneme (LR 4e-4) de büyük olasılıkla aynı nedenle, daha erken ıraksadı.
- **Karar (Özcan, 13 Kasım):** q ve k'ya kafa başına LayerNorm (`qk_norm`) eklenerek sıfırdan yeniden başlandı.
- **Dosyalar:** `log.jsonl.gz` tam adım logu; `agirlik_2500.json` ve `agirlik_5000.json` ağırlık özetleri. Ağırlıklar ve `ckpt.pt` (adım 7.000) Spark'ta `odak/kosu_v3_218m_lr2e4_1234/` altında duruyor.
