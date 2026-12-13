# v3 218M (QK-norm, LR 2e-4), tohum 1234: sonuç

- **Koşu:**
  - 13 Kasım 05:31 UTC'de başladı, 22 Kasım 12:55 UTC'de bitti; 76.294 adım ≈ 10,0 milyar token.
  - Kod `ec96fe17…` (3e99a2f), config `d4f2f0c5…`, veri manifesti `55f97edb…`.
- **Kesinti:**
  - 19 Kasım 18:50 UTC'de konteyner kapandı; olası neden, dış iş belleği doldurdu.
  - Koşu 20 Kasım 16:37'de `ckpt.pt`'den (adım 63.000) `--devam` ile sürdü.
  - Kesintiden önce log'da kalan 63.222 ve 63.223. adımların kayıpları sürdürmede birebir aynı çıktı.
- **Hız:**
  - Kesintiye kadar ortalama 8,85 sn/adım.
  - Sonrasında GPU dış bir işle paylaşıldı; 14–17 sn/adım.
- **Ağırlık özeti:** `df0ebf468f4b65be6d05cfa0936220e109df3c21f672202929825f7b338094cf`.
  - Ağırlıklar depoda değil, Spark'ta `odak/kosu_v3_218m_qkn_1234/` altında.
- **Son kayıplar:**
  - Eğitim kaybı (son adım): 2,1288.
  - Doğrulama kaybı (`eval_batches` 20 × 8 × 2048): **2,3672**.
- **Kararlılık:** Hiç NaN yok. Gradyan normu medyanı 0,34–0,47 arasında kaldı; 1. blok q/k normları 21 → 25 → 23 (`qk_izle.jsonl`).
- **Sabit v3 pencereleri** (`sabit_v3_218m_qkn_1234.json`): 256 token, CPU fp32 2 iş parçacığı; yöntem `sabit_v2.py` ile aynı.

| egitim_ici | son_tr | son_en | son_kod | son_ortalama (tr+en)/2 |
|---|---|---|---|---|
| 2,6177 | 2,2852 | 2,7580 | 1,6168 | 2,5216 |

- **Karşılaştırma uyarısı:** Bu sayılar v2'nin sabit pencere sayılarıyla (ör. 98M son_tr 3,0919) doğrudan karşılaştırılamaz. Tokenizer (`bpe16k_v2` → `bpe16k_v3_tr6`) ve pencere listeleri farklı. Token başına kayıp, token başına düşen bayt sayısına bağlıdır. Karşılaştırma için aynı metin üzerinde bayt başına bit hesaplanmalı.
- **Dosyalar:**
  - `rapor.json`: ortam, config ve özetler.
  - `log.jsonl.gz`: tam adım logu; açılmış hâlinin sha256'sı `e4e311cd…`.
  - `agirlik_*.json`: ağırlık kopyalarının özetleri.
  - `qk_izle.jsonl`.
