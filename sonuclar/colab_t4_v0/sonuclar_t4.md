# Colab T4 v0 doğrulaması

Ortam: Tesla T4 (sm_75), sürücü/bellek: Tesla T4, 580.82.07, 15360 MiB; | NVIDIA-SMI 580.82.07              Driver Version: 580.82.07      CUDA Version: 13.0     |
Python 3.13.16, torch 2.14.1+cu130 (CUDA 13.0, cuDNN 92400), numpy 2.5.3, Linux-6.6.159+-x86_64-with-glibc2.39, 2 CPU
Kod: colab_t4/egit_colab.py (egit_gpu.py + kaldığı yerden devam), TF32 kapalı, SDPA math, deterministik algoritmalar.
Not: Colab sahipli bir servistir; bu sonuç referans platform değil, ek kanıttır.

## Veri ve testler
- val.bin Z240 ile aynı: True; pencereler Z240 ile aynı: True (77c440ca…)
- 100 adım ×2 aynı: True (04b941be…); 300 adım kesintisiz = 200'de kesilip sürdürülen: True (log da aynı: True)

## 20k adım koşuları

| tohum | ağırlık sha256 | eski val | sabit küme (GPU) | Spark | fark | Z240 ±2σ içinde | devam | süre (dk) |
|---|---|---|---|---|---|---|---|---|
| 1234 | 472db72e22ce83db52c9f45f0746b1b97b90faa9090141149bb1c8d49d11ecc4 | 1.0369647 | 1.0257784 | 1.0257525 | +0.003% | True | 0 | 41.0 |
| 1001 | 88a152adb7db00736f01044268657bdf49cde8c2858e84cf7e53e52c2cc7ddb7 | 1.0100303 | 1.0280500 | 1.0280573 | -0.001% | True | 0 | 41.0 |
| 1002 | bbd3e65efb16e56350f15963ed0d467a8dc30aaaa2b3d9258dc59047b4e4bf57 | 1.0318500 | 1.0316264 | 1.0315890 | +0.004% | True | 0 | 41.0 |
| 1003 | 0d4f38a7100dc21392d7af6bf2ecee40b2a3f55b35f060d0a123a41f9f890cf1 | 1.0140224 | 1.0275733 | 1.0279307 | -0.035% | True | 0 | 41.0 |
| 1004 | 71afc35c05dcb7704abe69a6b390919bbaa9a45599225020c943e46c3f0db7e9 | 1.0513883 | 1.0219850 | 1.0211884 | +0.078% | True | 0 | 41.0 |
| 1005 | 50a7cb3fc6cb756ecec066ab9e85453fc861fa7b25b8e8d3e32b0b44f2a81812 | 1.0247877 | 1.0260384 | 1.0258234 | +0.021% | True | 0 | 41.0 |
| 1234b | 472db72e22ce83db52c9f45f0746b1b97b90faa9090141149bb1c8d49d11ecc4 | 1.0369647 | (1234 ile aynı ağırlık) | | | | 0 | 41.0 |

## Sonuç
- T4 içi bit eşitliği (1234 = 1234b): True
- Spark 1234 ağırlığıyla aynı özet (beklenmez): False
- 6_tohum_t4: ortalama 1.0268419, σ 0.0031702; Z240 1.02693 σ 0.003509, ortalama farkı -0.009%; hepsi Z240 ±2σ [1.019912, 1.033948] içinde: True
- 5_tohum_t4: ortalama 1.0270546, σ 0.0034962; Z240 1.027169 σ 0.003868, ortalama farkı -0.011%; hepsi Z240 ±2σ [1.019432, 1.034905] içinde: True
