# Ana kod modeli 235M (kod-v1), tohum 1234, DGX Spark: sonuç

- **Koşu:**
  - 4 Aralık 00:12 UTC'de başladı, 11 Aralık 16:16 UTC'de bitti; 38.150 adım × 131.072 token ≈ 5,0 milyar token.
  - Donanım: NVIDIA GB10 (aarch64), torch 2.14.1+cu130, CUDA 13.0, bf16 + flash SDPA.
  - Kod `egit_kod_ana.py` `e2215cd4…`, `kod_model.py` `1f55ab49…`, config `config_kod_235m.json` `06396bb9…`, veri manifesti `469be9f1…`.
  - Başlangıçta 200 adımlık iki kısa koşu bit düzeyinde aynı çıktı (`KISA_AYNI 5c357d7f…`); tam koşu ondan sonra başladı.
- **Ağırlık özeti:** `34408b7c9dad9cc0bc0c0eb4f2fb205e071c65dbf8c7a4e15e568939fbc8dde4`.
  - Son ağırlık `agirlik_38150.pt`, `ckpt.pt`'den yalnız model durumu alınarak yazıldı; özeti `rapor.json` ile aynı. Dosya sha256'sı `b7c82d8e…a218`.
  - Ağırlıklar depoda değil, Spark'ta `odak/kosu_kod_235m_1234/` altında.
- **Son doğrulama kaybı** (`eval_batches` 20 × 8 × 2048), son eğitim kaybı 1,7750:

| | debian | kod | tr | en |
|---|---|---|---|---|
| Spark GB10 (bu koşu) | 1,12029 | 1,15495 | 2,34093 | 2,68962 |
| A100 referansı (`kosu_ana_1234`, `fc5b02ab…`) | 1,120 | 1,154 | 2,340 | 2,688 |
| Fark | +%0,03 | +%0,08 | +%0,04 | +%0,06 |

  - Dördü de %1 eşiğinin çok içinde. Ağırlık özetleri farklı (`34408b7c…` ≠ `fc5b02ab…`); farklı donanım ve çekirdeklerde bit eşitliği beklenmez.
  - A100 değerleri proje konuşmasından aktarıldı (3–4 anlamlı basamak); A100 koşusunun `rapor.json`'u bu depoda yok.
- **Kesintiler ve deterministik sürdürme:** İki kez kesildi; ikisinde de `kos_kod_235m.sh` aynı komutla sürdürüldü (`--devam ckpt.pt`, log kesilen ckpt adımına kırpılır).
  - 8 Aralık 20:58 UTC: konteyner yeniden başladı. Sürdürme `ckpt.pt`'den (27.500). Kesintiden önce log'da kalan 27.500–27.667 adımlarının (168) kayıtları sürdürmede **bit düzeyinde aynı** çıktı (`kayip_hex`, lr, grad_norm dahil). Kesinti öncesi log: `log_kesinti_27667.jsonl.gz`.
  - 10 Aralık ~10:10 UTC: host yeniden başladı; konteyner önce veri diski bağlanmadan açıldı. Sürdürme `ckpt.pt`'den (31.250); 31.250–31.361 tekrar adımları **bit düzeyinde aynı**. Kesinti öncesi log: `log_kesinti_31361.jsonl.gz`.
  - Toplam ~280 adımlık hesap yeniden yapıldı; sonuç kesintisiz koşuyla aynı.
- **Hız:** Ortalama ~14,7 sn/adım (≈ 8.900–9.600 token/sn).
  - 9 Aralık 16:58–19:30 arası dış bir iş belleği doldurdu; eğitim swap'a düştü, 45 → 24 sn/adım. Dış iş durunca normale döndü.
  - Bellek boşken (10–11 Aralık) ~13,6 sn/adım.
- **Kararlılık:** Hiç NaN yok, bekçi tetiklenmedi. Gradyan normu medyanı ilk 5.000 adımda 0,38, son 5.000 adımda 0,31. 1. blok q/k normları 20,5 → 5,3 (`qk_izle.jsonl`).
- **Dosyalar:**
  - `rapor.json`: ortam, config ve özetler.
  - `log.jsonl.gz`: tam adım logu; açılmış hâlinin sha256'sı `14e9b17c…`.
  - `log_kesinti_27667.jsonl.gz`, `log_kesinti_31361.jsonl.gz`: kesinti anındaki log kopyaları (açılmış sha256 `caa0efe6…`, `ca6168bb…`).
  - `agirlik_*.json`: ağırlık kopyalarının (2.500 … 38.150) özetleri.
  - `qk_izle.jsonl`.
  - `kos_kod_235m.sh`: koşu betiği. `oto_devam.sh`: otomatik sürdürme bekçisi (bellek ≥ 35 GB olunca sürdürür; 6 saatte en çok 4 deneme; bekçi çıkışı rc=3 ya da bitişte durur).
