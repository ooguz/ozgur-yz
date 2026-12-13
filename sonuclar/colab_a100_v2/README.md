# Colab A100 (Ampere): v2 24M vekil model, tohum 1001 (koşu 5–6 Kasım 2026)

**Platform notu:** Google Colab sahipli bir servistir. Bu sonuç referans değildir, yalnızca ek kanıttır. v2 referans platformu DGX Spark'tır.

- Ortam: NVIDIA A100-SXM4-40GB (sm_80), sürücü 580.82.07 (CUDA 13.0), x86_64, 12 vCPU, Linux 6.6.159 glibc 2.39. Python 3.13.16, torch 2.14.1+cu130 (Spark ile aynı yapı), cuDNN 9.24.0, numpy 2.5.3.
- Kod: `egit_gpu_v2.py` sha256 981ea37e…dce7. Spark'taki betikle bayt düzeyinde aynı, değiştirilmeden kullanıldı. Defter: [`v2_24m_a100.ipynb`](v2_24m_a100.ipynb) ([`defter_uret.py`](defter_uret.py) ile açık depodaki betiklerden yeniden üretilir; [`DEFTER_BENIOKU.md`](DEFTER_BENIOKU.md)).
- Config [`config_v2_es_24m.json`](../../config_v2_es_24m.json), tohum 1001, 244.141 adım (1 milyar token). Veri manifesti b1939161…f5be (veri-v2 ön sürümü, sha256 denetimli).
- Testler: 200 adım ×2 aynı ağırlık (b4a8fc14…). 300 adım kesintisiz koşu ile 200. adım civarında öldürülüp `--devam` ile sürdürülen koşu aynı ağırlığı (b70c293f…) ve aynı log'u verdi.
- Süre: ~4,5 saat (Drive zaman damgalarına göre ~19:52–00:22 UTC, ölçüm dahil). Bu ≈0,066 sn/adım eder; Spark ~0,115 sn/adım.

## Sonuç (sabit v2 pencereleri, nat/token)
| ölçüm | CPU | GPU |
|---|---|---|
| son_tr | 3.4359942 | 3.4359948 |
| son_en | 3.4293208 | 3.4293216 |
| egitim_ici | 3.3938591 | 3.3938599 |
| son_ortalama | 3.4326575 | |

Ağırlık sha256: 7ce64387bcb23e93824eef767d690a9f178386c4e3586c4a4efefb2d3cde2e8f. Eğitim içi son doğrulama 3.4374159. CPU ile GPU arasındaki fark ~1e-6.

## Karşılaştırma: Spark (v2 referans platformu), 7 Kasım 2026
Spark değerleri [`sonuclar/spark_v2_24m/README.md`](../spark_v2_24m/README.md) notundan (sabit_v2_24m.json, aynı yöntem ve pencereler). Spark 1001 ağırlık özeti: [`sonuclar/v2_test/RAPOR.md`](../v2_test/RAPOR.md). Spark tohum 1001 ağırlığı ca57bdd6…4b28, A100'dekinden farklı (beklenen).

| ölçüm | A100 1001 | Spark 1001 | fark | Spark 5 tohum ort. ± σ | Spark ±2σ | A100 aralıkta mı | A100 (σ cinsinden) | Spark 1001 (σ cinsinden) |
|---|---|---|---|---|---|---|---|---|
| son_tr | 3.4359942 | 3.4395757 | -0.104% | 3.4463787 ± 0.0064122 | [3.433554; 3.459203] | evet | -1.62 | -1.06 |
| son_en | 3.4293208 | 3.4347523 | -0.158% | 3.4418042 ± 0.0052750 | [3.431254; 3.452354] | HAYIR (alt sınırın 0.0019 altında) | -2.37 | -1.34 |
| egitim_ici | 3.3938591 | 3.3985644 | -0.138% | 3.4082617 ± 0.0082264 | [3.391809; 3.424715] | evet | -1.75 | -1.18 |

- **%1 ölçütü (aynı tohum, tek koşu): GEÇTİ.** Üç ölçümde de fark −%0,10 ile −%0,16 arasında.
- **±2σ:** son_tr ve egitim_ici aralıkta. son_en, Spark'ın 5 tohumlu ±2σ alt sınırının 0,0019 nat altında kalıyor. Bunun nedeni şu: tohum 1001 Spark'ta da iyi bir tohum (ortalamanın 1,0–1,3σ altında), A100 de aynı tohumda Spark'tan ~1σ daha düşük çıktı. Tanımdaki ±2σ ölçütü diğer platformda ≥5 tohum ister, tek tohumla uygulanmaz. Bu yüzden bu bir başarısızlık değil, makalede açıkça yazılması gereken bir gözlem.
- **v0 ile kıyas:** v0'da (20k adım) platformlar arası tohum başına fark σ'nın küçük bir kesriydi (T4 ile Spark arasında en fazla %0,078, σ ≈ %0,34). v2 24M'de (244k adım) fark σ ile aynı büyüklükte (%0,16'ya karşı σ ≈ %0,15). Uzun eğitimde küçük sayısal farklar büyüyor ve aynı tohum farklı mimaride neredeyse başka bir tohum gibi davranıyor. Bu, ±2σ ölçütünün tek tohumla değil, tohum dağılımıyla uygulanması gerektiğini destekliyor.


## Üç platform, aynı tohum (1001): Spark, Z240, A100 (9 Kasım 2026)
Z240: 8 Kasım 14:43 UTC'de kesintisiz bitti. Kayıt commit 8a845cc, [`sonuclar/v2_es24m_z240_1001/`](../v2_es24m_z240_1001/). Ağırlık 3f71731b05bbbb3d5252cbeb1dfca5448ca06b863de208c4a5dfa2e01b269f56. Ölçüm [`sonuclar/makale_kosulari/sabit_v2.py`](../makale_kosulari/sabit_v2.py) (dc12a3b) ile CPU fp32 üzerinde yapıldı. Ortam: torch 2.14.1+cpu, numpy 2.5.3, 4 iş parçacığı.

| ölçüm | Spark | Z240 | A100 | Z240 / Spark | A100 / Spark | A100 / Z240 | Z240 Spark ±2σ içinde |
|---|---|---|---|---|---|---|---|
| son_tr | 3.4395757 | 3.4468960 | 3.4359942 | +0.213% | -0.104% | -0.316% | evet (+0.08σ) |
| son_en | 3.4347523 | 3.4357387 | 3.4293208 | +0.029% | -0.158% | -0.187% | evet (-1.15σ) |
| egitim_ici | 3.3985644 | 3.4012153 | 3.3938591 | +0.078% | -0.138% | -0.216% | evet (-0.86σ) |

- Üç platformun ikili farkları en fazla %0,32. **%1 ölçütü üç çift için de geçiyor.**
- Z240 üç ölçümde de Spark'ın ±2σ aralığında. A100 son_en'de aralığın hemen altında kalıyor (yukarıya bakın).
- Üç ağırlık özeti birbirinden farklı (beklenen). Aynı tohumun üç mimarideki dağılımı (son_en'de 3.4293–3.4357) Spark'ın tohumlar arası σ'sıyla (0,0053) aynı büyüklükte. Bu, yukarıdaki uzun eğitim gözlemini destekliyor.

Ham dosyalar: bu klasör ([`sabit_v2_24m_1001_a100.json`](sabit_v2_24m_1001_a100.json), [`testler.json`](testler.json), [`ortam.json`](ortam.json)).
