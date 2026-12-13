# v3 boyut seçimi ölçümleri: hız ve belirlenimcilik (10 Kasım 2026, DGX Spark)

Uzun eğitim yapılmadı. Her ayar v3 verisinde (`veri-v3/veri_bpe`, sözlük 16.384, manifest `55f97edb…`) 300 adım koşuldu. İlk 50 adım ısınma sayıldı, hız son 250 adımdan ölçüldü. Bütün ayarlarda adım başına 131.072 token.

## Kod: `egit_gpu_v3.py`

`egit_gpu_v2.py` değiştirilmedi (sha256 `981ea37e…`); `egit_gpu_v3.py` (`5227f012…`) onun kopyası. Eklenenler:

- **`--bf16`:** İleri ve geri geçiş `torch.autocast(bfloat16)` ile. Ağırlıklar, gradyanlar ve AdamW durumu fp32 kalır, kayıp fp32 hesaplanır.
- **Config'ten gelen ayarlar:** Bağlam uzunluğu `model.ctx`, mikro toplu iş `train.batch_size`, gradyan biriktirme `train.grad_accum`.
- **`--sdpa math|flash|efficient`:** Varsayılan bf16 ile flash, fp32 ile math (v2'nin yolu).
  - `torch.use_deterministic_algorithms(True)` açıkken PyTorch flash ve efficient geri geçişinde deterministik algoritmayı seçer. Açık olmasaydı "Flash Attention defaults to a non-deterministic algorithm…" uyarısını verirdi (metin `libtorch_cuda.so` içinde); bu ayarla uyarı çıkmadı.
  - Ön sınamada (bf16, 4×12×2048×64) flash ve efficient iki koşuda bayt bayt aynı gradyan verdi. Flash math'ten yaklaşık 14 kat hızlı. cuDNN dikkat çekirdeği bu GPU'da yok.
- **Değişmeyen deterministik ayarlar:** TF32 kapalı, matmul "highest", sabit tohum, AdamW `foreach=False, fused=False`.
- **Veri okuma:** Toplu iş konumları v2'deki gibi CPU üretecinden sırayla çekilir; pencereler arka planda 8 iş parçacığıyla önceden okunur ve sıra korunur. Kontrol noktasına, tüketilen son toplu işe karşılık gelen üreteç durumu yazılır.
- **`--olcum`, `--adim-ozeti`, `--dur-adim`:** Hız ölçümü, her adımda ağırlık sha256'sı ve öğrenme oranı takvimini değiştirmeden erken durma.
- **v2 ile eşdeğerlik:** fp32 ve math kipinde, `grad_accum` 1 iken v3, v2 ile bit düzeyinde aynı. 24M v2 config'iyle 40 adımda iki kodun ağırlık özeti de `f7b37b34…`, kayıplar da aynı.

## Hız

| Ayar | Parametre | Bağlam | Mikro × biriktirme | Token/adım | sn/adım | Token/sn | Tepe bellek (ayrılan / ayrılmış GB) | 10 milyar token | 21,5 milyar token (tam v3) |
|---|---|---|---|---|---|---|---|---|---|
| 98m fp32 256 | 97.8M | 256 | 64 × 8 | 131.072 | 11,41 | **11.487** | 18,1 / 19,3 | 10,1 gün | 21,7 gün |
| 98m bf16 256 | 97.8M | 256 | 64 × 8 | 131.072 | 3,62 | **36.244** | 10,6 / 11,6 | 3,2 gün | 6,9 gün |
| 98m bf16 2048 | 99.2M | 2048 | 16 × 4 | 131.072 | 3,60 | **36.364** | 19,4 / 20,4 | 3,2 gün | 6,8 gün |
| 218m fp32 256 | 218.6M | 256 | 32 × 16 | 131.072 | 20,90 | **6.270** | 16,5 / 17,2 | 18,5 gün | 39,7 gün |
| 218m bf16 256 | 218.6M | 256 | 64 × 8 | 131.072 | 7,03 | **18.651** | 17,0 / 17,7 | 6,2 gün | 13,3 gün |
| 218m bf16 2048 | 220.4M | 2048 | 8 × 8 | 131.072 | 6,54 | **20.036** | 17,0 / 17,7 | 5,8 gün | 12,4 gün |

- **Süre tahminleri:** Ölçülen token/sn'den kaba bir çıkarım. Doğrulama ve kontrol noktası süreleri dahil değil.
- **bf16 kazancı:** bf16 fp32'den 98M'de 3,2 kat, 218M'de 3,0 kat hızlı. 6·N·D ile kaba verim: 98M bf16 yaklaşık 21 TFLOPS, 218M bf16 yaklaşık 24 TFLOPS. Bağlam 2048'de dikkat FLOP'ları bu hesaba katılmadı.
- **Bağlam uzunluğu:** Flash ile bağlam 2048, 256 kadar hızlı (218M'de %7 daha hızlı). Bağlam uzunluğu hızı belirlemiyor.
- **v2 ile karşılaştırma:** v2 hız testinde (fp32, toplu iş 16 × 256) 98M 12.060, 218M 5.944 token/sn idi. Büyük toplu işte fp32 benzer: 11.487 ve 6.270.
- **Bellek:** Hiçbir ayarda tepe bellek 20 GB'ı geçmedi. GB10'un birleşik belleği bunun çok üstünde.

## Belirlenimcilik

98M, bf16, bağlam 2048, flash; 200 adım iki kez koşuldu (`belirlenim_a`, `belirlenim_b`, `--adim-ozeti`). 200 adımın her birinde ağırlık sha256'sı ve kayıp (onaltılık) aynı. İki log bayt bayt aynı, farklılaşan adım yok. Son ağırlık özeti iki koşuda da `fc05d5614bb8188a1c720cf209b4ce7bd301c8c2977d989c922e7606ecda7876`.

## Dosyalar ve komut

- **Configler:** `config/`.
- **Sonuçlar:** Her ayarın raporu (`rapor.json`: ortam, ağırlık özeti, `olcum`) ve adım logu `sonuc/` altında. Ağırlıklar ve kontrol noktaları depoya konmadı (`odak/v3_olcum_cikti/`, 13 GB).
- **Komut:** `bash ozgur-yapay-zeka/sonuclar/v3_olcum/kos.sh` (odak/ kökünden, `nice -n 19`). Tablo `python rapor_yaz.py` ile üretilir.
- **Ortam:** NVIDIA GB10 (yetenek 12.1, aarch64), torch 2.14.1+cu130, CUDA 13.0, cuDNN 9.24, numpy 2.5.3, Python 3.12.3. Ölçümler sırasında GPU'da başka iş yoktu.
- **Kalibrasyon:** GPT-2 124M ile `standart.py` kalibrasyonu için `degerlendirme/kalibrasyon/RAPOR.md`.
