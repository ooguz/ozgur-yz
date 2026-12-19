# Model kartları: Özgür Yapay Zeka

Bu dosya her sürüm için ayrı bir bölüm içerir. Bölümlerdeki sayılar depodaki rapor, manifest ve günlük dosyalarından alındı; kaynak dosya her satırda belirtilir. Bulunamayan değerler **?** ile işaretlidir.

- **Ağırlık özeti:** `egit.py` içindeki `agirlik_ozeti()` (sıralı state dict üzerinde SHA-256). Bit düzeyinde aynılık bu özetle sınanır.
- **Ağırlık dosyası sha256:** sürüm eklerindeki (Releases / Hugging Face) dosyanın kendi SHA-256'sı; sürüm notunda yayımlanır.
- **Sabit pencereler:** her sürümün kendi tokenizer'ı ve pencere listesiyle, CPU fp32'de ölçülen token başına kayıp (nat). Tokenizer değiştiği için sürümler arası doğrudan karşılaştırılamaz.

Ortak lisans: ağırlıklar CC BY-SA 4.0 ([LICENSE-AGIRLIKLAR](LICENSE-AGIRLIKLAR)); eğitim ve çıkarım kodu GPL-3.0-or-later ([LICENSE](LICENSE)); eğitim verisi kendi lisanslarıyla, manifestlerde kayıtlı.

---

## v0: 10,8M bayt düzeyi, Türkçe Vikipedi

- **Mimari:** bayt düzeyi GPT, 10,8M parametre.
- **Veri:** `trwiki-20251229-cirrussearch-content.json.gz`, SHA-256 `1a109a5c7c0a6d94107c3e39795c2d57e7857ec2237dd3ee0fc29c16f32b9dae`, 657.479 madde, CC BY-SA 4.0. Veri manifesti `973fb09171e94b7c39dc7262cc37c6a56f612858ee6c06e529bf1030d5b98225` (`sonuclar/veri_manifest.json`, `sonuclar/kaynak.json`).
- **Referans platform:** HP Z240 (Intel Xeon E3-1245 v6, 4 fiziksel çekirdek, 61 GiB), Python 3.12.3, PyTorch 2.14.1+cpu, NumPy 2.5.3, `threads` = 4, Linux 6.8, glibc 2.39. Ortam kilidi `requirements.lock`.
- **Ağırlık özeti:** `47e877f7fb53831cf9cc15d913fcbad54bf9fee3da274c885818f85b35118cd7`. Ağırlık dosyası `ozgur-tr-v0.pt` (43.402.183 bayt) sha256 `035eaf9ea710e73f7102bd2d07e3b54d0df16400f4dc95261669c97c99589a4e` (sürüm `v0`).
- **Kayıplar:** 20.000 adım (9 Ekim 2026, 7 sa 32 dk). Son doğrulama kaybı 1,0345 nat/bayt (~1,49 bit/bayt), son eğitim kaybı 0,861. Sabit 8.192 pencereli kümede 6 tohumun σ'sı 0,0035; eski 20 rastgele toplu işli ölçümde 0,0145 (`sonuclar/makale_kosulari/sabit_dogrulama.json`).
- **Yeniden üretim kanıtı:**
  - Z240'ta her koşu aynı özeti verir (`sonuclar/kosu1/`).
  - Kabul aralığı (Z240, 3 tohum, ortalama ±2σ): [0,99592, 1,04174] nat/bayt.

    | Tohum | Z240 kaybı | Z240 ağırlık özeti | M1 kaybı | Fark |
    |---|---|---|---|---|
    | 1234 (ana) | 1,03452 | `47e877f7…` | 1,03779 | +%0,32 |
    | 1001 | 1,01154 | `2cbbb1a4…` | 1,01063 | −%0,09 |
    | 1002 | 1,03203 | `3a3b4e9f…` | 1,03153 | −%0,05 |
    | 1003 | 1,01291 | `996b177c…` | 1,01319 | +%0,03 |

  - Apple M1 (arm64, Accelerate, macOS 15.7.5) 4/4 koşu aralıkta; M1 kendi içinde bit-aynı (`555f1986…`). Ayrıntı ve tam özetler `sonuclar/m1/`.
  - Colab T4 (Tesla T4, PyTorch 2.14.1+cu130, ek kanıt; referans değil): T4 içinde 1234 = 1234b bit-aynı (`472db72e…`); 6 tohumun sabit küme ortalaması 1,0268419, σ 0,0031702, hepsi Z240 ±2σ [1,019912, 1,033948] içinde ([`sonuclar/colab_t4_v0/sonuclar_t4.md`](sonuclar/colab_t4_v0/sonuclar_t4.md)).
- **Deterministik üretim:** `uret.py` açgözlü çözümleme; örneklemede sabit tohum, toplu iş 1. Aynı platformda çıktı bayt bayt aynı.
- **Bilinen sınırlar:** Türkçe yazımı ve Vikipedi biçimini öğrenir; anlamsal tutarlılığı zayıftır, açgözlü çözümlemede tekrara düşer. σ yalnız 3 örnekten tahmin edildi.
- **Lisans:** ağırlıklar CC BY-SA 4.0, kod GPL-3.0-or-later.

---

## v1: 24,1M, 16k BPE, 14 Wikimedia projesi

- **Mimari:** GPT, 24.135.168 parametre; 10 katman, d_model 384, 6 kafa, sözlük 16.384 (`bpe16k_v1`). 100.000 adım (`config_v1.json`).
- **Veri:** 14 tarihli cirrussearch dökümü (2025-12-29), Türkçe ×4 ağırlıklı; dosya başına SHA-256 ve belge başına köken (`*.koken.tsv`). Veri manifesti `a1984ec60b8b906ab366b729295320b3d79518447f1c05ca24224d8166ba3c85` (`sonuclar/v1_kosu/rapor.json`, `sonuclar/v1_*_manifest.json`).
- **Referans platform:** HP Z240, Python 3.12.3, PyTorch 2.14.1+cpu. Kod `c02dd555…` (v1.2).
- **Ağırlık özeti:** `824cbea836d9424ffc246c00021bb6a1cfd5f3ddfe47c80efce854c1709a59d6`. Ağırlık dosyası `ozgur-v1.pt` (96.581.577 bayt) sha256 `0ff6154444931c8d3f29191964bfb9cf895cd6cd2a659fa3f9cfce526601696a` (sürüm `model-v1`).
- **Kayıplar:** son doğrulama kaybı 3,40433 (`sonuclar/v1_kosu/rapor.json`). Sabit 8.192 pencereli küme (256 token, pencere tohumu 20261025, CPU fp32): **3,38377** (`sonuclar/makale_kosulari/sabit_dogrulama_v1.json`).
- **Yeniden üretim kanıtı:**
  - Kesintisiz 3,4 günlük yeniden koşu yayımlanan modelle aynı özeti verdi (`sonuclar/makale_kosulari/adim4.txt`, `adim4_rapor.json`).
  - 96k → 100k kontrol noktasından sürdürme kesintisiz koşuyla bit-aynı (`sonuclar/v1_kosu/tekrar.log`).
  - Apple M1: veri hattı ham dökümlerden yeniden kuruldu, her aşama bayt bayt aynı (BPE birleşmeleri `8df5175f…`, train `81cf87d0…`, val `c2145c0c…`, manifest `a1984ec6…`; `sonuclar/m1/v1_veri/`). Tohum 1234 M1'de 3,40665 (+%0,07). M1 3 tohum ortalaması 3,38719, σ 0,04088, ±2σ [3,30542, 3,46896]; Z240 aralıkta (`sonuclar/m1/v1_coklu_tohum.json`).
- **Bilinen sınırlar:** 256 token bağlam; Belebele'de şans düzeyinde (0,26). Doğrulama kaybı tohuma bağlı 20 toplu işle ölçüldü; σ'nın bir kısmı ölçüm gürültüsü.
- **Lisans:** ağırlıklar CC BY-SA 4.0, kod GPL-3.0-or-later.

---

## v2: 98M (+24M vekil), referans platform DGX Spark

v2'den itibaren referans platform NVIDIA DGX Spark'tır (26 Ekim 2026 kararı). 24M vekil model, aynı veriyle CPU'da çapraz mimari sınaması için eğitildi.

- **Mimari:**
  - 98M: 97.835.520 parametre; 12 katman, d_model 768; bağlam 256, toplu iş 16; [`config_v2_98m.json`](config_v2_98m.json) (sha256 `42a7b19e…`), takvim 732.422 adım, ısınma 2000, tohum 1234. Eğitim kodu [`spark/egitim/egit_gpu_v2.py`](spark/egitim/egit_gpu_v2.py) (sha256 `981ea37e…dce7`); başlatma/sürdürme [`spark/egitim/kosu_v2_98m.sh`](spark/egitim/kosu_v2_98m.sh), [`spark/egitim/kosu_v2_devam.sh`](spark/egitim/kosu_v2_devam.sh); veri indirme [`spark/hazirlik/indir_v2.sh`](spark/hazirlik/indir_v2.sh).
  - 24M vekil: 24.135.168 parametre (10 katman, d_model 384, 6 kafa), sözlük 16.384 (`bpe16k_v2`), 244.141 adım ([`config_v2_es_24m.json`](config_v2_es_24m.json)).
- **Veri:** veri-v2: v1 + belge depoları, LibreTexts, ParlaMint-TR, Türkçe ×5. Veri manifesti `b193916108a3f2cffb6d709cc54c2e77ce46d3c57b792575a744c1ef7d60f5be` (`sonuclar/v2_es24m_z240_1001/rapor.json`).
- **Referans platform:** NVIDIA DGX Spark (GPU GB10, sm_121, aarch64), PyTorch 2.14.1+cu130. 98M koşusu 70,3 saat sürdü ([`sonuclar/spark_v2_98m/spark_v2_98m_son_2026-11-01.md`](sonuclar/spark_v2_98m/spark_v2_98m_son_2026-11-01.md)).
- **Ağırlık özeti:**
  - 98M, tohum 1234, 732.422 adım (Spark): `ef80d7bb822bf1dfcd70acaafad54ef59ba88bfbf6e322ea6d5e633a8380f82e`; `ckpt.pt` sha256 `ba46d523d1ffeaafe82e9e5de714807f11c3918c83aeeee1c2b817b6085788fd` (`sonuclar/v2_test/RAPOR.md`). Ağırlık dosyası: [`model-v2`](https://github.com/ooguz/ozgur-yz/releases/tag/model-v2) sürüm eki `v2_98m_1234__ckpt.pt`.
  - 24M vekil, Z240, tohum 1001: `3f71731b05bbbb3d5252cbeb1dfca5448ca06b863de208c4a5dfa2e01b269f56`.
- **Kayıplar (sabit pencereler):**

  | Model | egitim_ici | son_tr | son_en | son_ortalama | Kaynak |
  |---|---|---|---|---|---|
  | 98M, son adım (732.422), Spark | 3,075772 | 3,091913 | 3,120009 | 3,105961 | [`sonuclar/spark_v2_98m/spark_v2_98m_son_2026-11-01.md`](sonuclar/spark_v2_98m/spark_v2_98m_son_2026-11-01.md) |
  | 98M, 80.000. adım, Spark | 3,694070 | 3,810403 | 3,718446 | 3,764424 | `sonuclar/m1/v2_98m_80k/README.md`, [`sonuclar/spark_v2_98m/spark_v2_98m_80k_2026-10-28.md`](sonuclar/spark_v2_98m/spark_v2_98m_80k_2026-10-28.md) |
  | 24M vekil, Z240, tohum 1001 | 3,4012 | 3,4469 | 3,4357 | 3,4413 | `sonuclar/v2_es24m_z240_1001/sabit_v2.json` |

  24M vekil son doğrulama kaybı 3,44964. Spark'ta eğitilen 24M eş model (tohum 1001) ağırlık özeti `ca57bdd6acd49a08a2905f998c559d6d73ffd37033ad76fcc205149d51684b28` (`sonuclar/v2_test/RAPOR.md`).
- **Yeniden üretim kanıtı:**
  - Spark'ta bit-aynı: 98M bf16, bağlam 2048, 200 adım iki kez; her adımda ağırlık özeti ve kayıp aynı (`sonuclar/v3_olcum/RAPOR.md`). Tam 98M koşusunun ikinci kopyası (`1234b`), iki kesintiden `spark/egitim/kosu_v2_devam.sh` ile sürdürülerek, 1234 ile bit-aynı: `ckpt.pt` sha256'sı aynı, `ba46d523…85788fd` ([`model-v2`](https://github.com/ooguz/ozgur-yz/releases/tag/model-v2) sürüm eki `v2_98m_1234__ckpt.pt`, `SHA256SUMS`); `log.jsonl`'nin 732.422 satırı aynı ([`sonuclar/spark_v2_98m/spark_v2_98m_bit_esitligi_2026-11-05.md`](sonuclar/spark_v2_98m/spark_v2_98m_bit_esitligi_2026-11-05.md)).
  - Apple M1, 80.000. adım ara noktası: son_tr −%0,067, son_en +%0,061 (ölçüt %1). M1 özeti `cab768eb…`, Spark `63bd60bb…` (`sonuclar/m1/v2_98m_80k/README.md`).
  - 24M vekil Z240'ta ±2σ içinde (`sonuclar/v2_es24m_z240_1001/`).
  - 24M vekil, Colab A100 (5–6 Kasım 2026, tohum 1001): ağırlık özeti `7ce64387…2e8f`; son_tr 3,4359942, son_en 3,4293208, egitim_ici 3,3938591. Spark 1001'e göre −%0,10 / −%0,16 / −%0,14 (%1 ölçütü geçti). son_en, Spark 5 tohum ±2σ alt sınırının ([`sonuclar/spark_v2_24m/README.md`](sonuclar/spark_v2_24m/README.md)) 0,0019 altında; bu tek tohumluk bir koşu, ±2σ ölçütü en az 5 tohum ister. Kanıt: [`sonuclar/colab_a100_v2/`](sonuclar/colab_a100_v2/README.md).
- **Bilinen sınırlar:** olgusal olarak güvenilir değil, talimat izlemez. Değerlendirme: `sonuclar/v2_test/RAPOR.md`.
- **Lisans:** ağırlıklar CC BY-SA 4.0, kod GPL-3.0-or-later.

---

## v3: 218M, QK-norm (ÖNİZLEME)

> **Neden önizleme?** v3'ün eğitim verisinde lisansı henüz netleşmemiş iki küçük kaynak var: (1) OPUS üzerinden CC BY-SA olarak dağıtılan, ama kaynak sitede "Tüm Hakları Saklıdır" yazan **Bianet** çeviri çiftleri; (2) FSEK md. 31 kapsamına girip girmediği tartışmalı **72,8 MB Resmî Gazete / Anayasa Mahkemesi** metni. Bu, tanımımızın "eğitim verisi özgür lisanslı olmalı" şartını tartışmalı kılıyor. **v3.1 bu kaynaklar olmadan** eğitilip yayımlanacak; v3 o zamana kadar önizleme olarak kalır.

- **Mimari:** GPT + QK-norm (her dikkat bloğunda q ve k, kafa başına ayrı LayerNorm'dan geçer). 220.420.096 parametre; 16 katman, d_model 1024, 16 kafa, bağlam 2048, sözlük 16.384 (`bpe16k_v3_tr6`). bf16 (ağırlıklar ve AdamW durumu fp32), SDPA flash (deterministik yol). `qk_norm` kapalıyken kod v2 ile bit-aynı (24M v2 sınaması `f7b37b34…`). Ayrıntı: `egitim/v3/README.md`.
- **Eğitim:** 76.294 adım × 131.072 token ≈ 10,0 milyar token; tepe LR 2e-4, kosinüsle 2e-5'e, 2000 adım ısınma; AdamW (0,9, 0,95), ağırlık sönümü 0,1, kırpma 1,0; tohum 1234. Kod `ec96fe17…`, config `d4f2f0c5…`.
- **Veri:** veri-v3-tr6, 21,54 milyar token; + kamu malı kitaplar, mevzuat, Debian (yalnız copyleft olmayan lisanslar: 7.880.669 dosyadan 3.600.324'ü alındı), Türkçe ×6. Veri manifesti `55f97edb0d2b746bd4e4fd8a670e60df31de15c9e316af2fa843b9f01e35152f` (`egitim/v3/sonuc_1234/rapor.json`, `sonuclar/v3_veri/`, `sonuclar/v3_veri_tr6/`).
- **Referans platform:** NVIDIA DGX Spark (GPU NVIDIA GB10, aarch64), Python 3.12.3, PyTorch 2.14.1+cu130.
- **Ağırlık özeti:** `df0ebf468f4b65be6d05cfa0936220e109df3c21f672202929825f7b338094cf`. Ağırlık dosyası `agirlik_son.pt` (881.766.461 bayt) sha256 `eb3f91913aedffa72dc1d39b590d6a0cdf56bc0af53749f99350df136c31460b` (sürüm `v3-218m-1234`).
- **Kayıplar:** son eğitim kaybı 2,1288; doğrulama kaybı 2,3672 (20 × 8 × 2048). Sabit v3 pencereleri (256 token, CPU fp32; `egitim/v3/sonuc_1234/sabit_v3_218m_qkn_1234.json`):

  | egitim_ici | son_tr | son_en | son_kod | son_ortalama (tr+en)/2 |
  |---|---|---|---|---|
  | 2,6177 | 2,2852 | 2,7580 | 1,6168 | 2,5216 |

- **Yeniden üretim kanıtı:** Aynı config ve tohumla ikinci koşu (`1234b`) 1234 ile bit düzeyinde aynı: ağırlık özeti, `log.jsonl`, ara ağırlık kopyaları ve sabit pencereler (`egitim/v3/sonuc_1234b/karsilastirma.txt`). 1234 bir kez (adım 63.000), 1234b dört kez kesilip sürdürüldü. Başka mimaride yeniden eğitim: ?
- **Bilinen sınırlar:** önizleme (yukarıya bakın). llama.cpp QK-norm'u henüz desteklemediği için GGUF yok. Olgusal olarak güvenilir değil, talimat izlemez. Sabit pencere sayıları v2 ile doğrudan karşılaştırılamaz (farklı tokenizer).
- **Lisans:** ağırlıklar CC BY-SA 4.0, kod GPL-3.0-or-later.

---

## Kod modeli: 235M, FIM (ÖNİZLEME)

> **Neden önizleme?** Bu model **kod-v1** verisiyle eğitildi. kod-v1, v3'ü önizleme yapan iki kaynak ayrılmadan önce (14 Kasım 2026) kuruldu ve bu yüzden onları içerir: OPUS üzerinden CC BY-SA olarak dağıtılan, ama kaynak sitede "Tüm Hakları Saklıdır" yazan **348 Bianet** çeviri belgesi ve FSEK md. 31 kapsamına girip girmediği tartışmalı **15.686 Resmî Gazete / mevzuat belgesi (72,8 MB)**. **Temiz sürüm kod-v2 verisiyle gelecek:** kod-v2'nin girdileriyle ayrılan listelerin belge özeti kesişimi 0 (`sonuclar/kod_v2_veri/manifest.json`).
>
Sürüm eki [`kod-235m-onizleme`](https://github.com/ooguz/ozgur-yz/releases/tag/kod-235m-onizleme); Hugging Face [`ooguz/ozgur-kod-235m-onizleme`](https://huggingface.co/ooguz/ozgur-kod-235m-onizleme) (safetensors + GGUF + Ollama Modelfile).

- **Mimari:** llama.cpp `qwen3` ile birebir (`kod_ana/egit/kod_model.py`, sha256 `1f55ab49…`): RMSNorm (eps 1e-6), QK-norm, NEOX RoPE (θ 10.000), SwiGLU, bağlı gömme. 239.111.168 parametre; 16 katman, d_model 1024, 16 kafa, FFN 2816, bağlam 2048, sözlük 32.768. GGUF dönüştürücü `kod_ana/egit/gguf_qwen3.py`; GGUF llama.cpp ve Ollama'da dönüştürmeden çalışır.
- **Eğitim:** `kod_ana/egit/config_kod_235m.json`, 38.150 adım × 131.072 token ≈ 5,0 milyar token; tepe LR 3e-4, kosinüsle 3e-5'e, 2000 adım ısınma; AdamW, ağırlık sönümü 0,1, kırpma 1,0; tohum 1234; bf16. FIM oranı 0,5, SPM sırası (llama.cpp `--spm-infill`), orta en çok 256 token. Eğitim kodu `egit_kod_ana.py` sha256 `e2215cd4…`.
- **Veri (bu önizleme): kod-v1**, 5.239.837.572 eğitim token'ı: Debian trixie main (yalnız copyleft olmayan lisanslı dosyalar, 18.315 paket) %51,3, İngilizce %30,6, Türkçe %10,7, AFP/mathlib4/Metamath %6,0, yazılım belgeleri %0,9, OPUS en-tr %0,6. Tokenizer kod-v1 32k BPE (birleşmeler `61406c44…`). Veri manifesti `469be9f141f495f0953cb10699137ca0551b449eaaab37e9d23ebee07de018ff`, `train.bin` `703fd20e…`.
- **Veri (temiz sürüm): kod-v2**, 9.962.094.022 eğitim token'ı: v4 paketleri %60,15, Debian (copyleft olmayan havuz + düzeltme eki) %19,89, İngilizce %11,21, Türkçe + paralel %5,69, AFP/mathlib4/Metamath %3,06. Tokenizer kod-v1 32k BPE (birleşmeler `61406c44…`). `train.bin` sha256 `0a7c4a8c055be5a78bed56c637c55ae5f3b6e5d6ba040988d38037daafdaffd2`; manifest `f14d04e2…`, `SHA256SUMS` `1c734c6f…`; iki geçişte aynı (`sonuclar/kod_v2_veri/ozet.md`). Config `config_kod_v2_235m.json` (76.294 adım).
- **Yayımlanan ağırlıklar:** Google Colab, NVIDIA A100-SXM4-40GB, Python 3.13.16, PyTorch 2.14.1+cu130; eğitimden önce 100 adımlık iki sınama koşusu bit düzeyinde aynı.
- **Ağırlık özeti:** `fc5b02ab0bc778787f4606148d4bfcf55f545cbd2a1ae1160243415ab16613d6`. GGUF (f16, 479.419.520 bayt) sha256 `8e27a83e65cf0e200da74ad37cc9753a9a33a1da80574ee01ce8446d5b924635`. safetensors dönüştürmesi belirlenimci ve logits bit-aynı (`hazirla_kod.py`).
- **Doğrulama kayıpları ve yeniden üretim:** aynı kod, config, veri ve tohumla NVIDIA DGX Spark'ta (GB10, aarch64) bağımsız koşu (11 Aralık 2026). Farklı GPU mimarisi yüzünden ağırlıklar bit düzeyinde aynı değil (Spark ağırlık özeti `34408b7c9dad9cc0bc0c0eb4f2fb205e071c65dbf8c7a4e15e568939fbc8dde4`). Spark koşusu iki kez kesilip `ckpt.pt`'den sürdürüldü; tekrar hesaplanan adımlar (27.500–27.667 ve 31.250–31.361) kesinti öncesi log'la bit düzeyinde aynı. Log, rapor ve özetler: [`egitim/kod_235m/sonuc_spark_1234/`](egitim/kod_235m/sonuc_spark_1234/README.md).

  | doğrulama (20 × 8 × 2048) | debian | kod | tr | en |
  |---|---|---|---|---|
  | Colab A100 (yayımlanan) | 1,11955 | 1,15408 | 2,34002 | 2,68778 |
  | DGX Spark (yeniden üretim) | 1,12029 | 1,15495 | 2,34093 | 2,68962 |
  | fark | +%0,066 | +%0,076 | +%0,039 | +%0,069 |

- **Bilinen sınırlar:** önizleme (yukarıdaki not). Küçük bir taban model: talimat izlemez, sohbet etmez; üretilen kod denenmeden kullanılmamalı. Bağlam 2048 token.
- **Veri lisans notu:** kod-v1 iki tartışmalı kaynağı içerir (yukarıdaki not; `say.json`'da v3:rg 375,3 MB = 308,8 MB kalan + 66,4 MB ayrılan, v3:mevzuat 337,7 MB = 331,3 + 6,4). kod-v2 bu iki kaynağı **içermez**: girdi olarak kullanılan `tekil_v3/son/{rg,mevzuat,opus}.jsonl` (sha256 `35376c94…`, `8eb43a49…`, `6c6e115f…`; `sonuclar/kod_v2_veri/manifest.json`) Bianet çiftleri (348 belge) ve md. 31 kapsamı tartışmalı RG/AYM metni (RG 15.255 + mevzuat 431 belge, 72,8 MB) ayrıldıktan sonraki dosyalardır; ayrılan listelerle belge özeti kesişimi 0. 
- **Lisans:** ağırlıklar CC BY-SA 4.0, kod GPL-3.0-or-later. Eğitim verisindeki tartışmalı iki kaynak için yukarıdaki nota bakın.

## Kod modeli SFT: 235M, talimat ince ayarı (ÖNİZLEME)

> **Neden önizleme?** Temel ağırlık ve SFT'deki %20 ön eğitim tekrarı **kod-v1** verisinden; kod-v1'in iki tartışmalı kaynağı için yukarıdaki kod modeli notuna bakın. FIM gerilemesi ve Türkçe komut ölçümü bu koşuda yapılmadı. Temiz sürüm kod-v2 temel modeliyle gelecek.

Sürüm eki [`kod-235m-sft-onizleme`](https://github.com/ooguz/ozgur-yz/releases/tag/kod-235m-sft-onizleme); Hugging Face [`ooguz/ozgur-kod-235m-sft-onizleme`](https://huggingface.co/ooguz/ozgur-kod-235m-sft-onizleme). Ayrıntı: [`kod_sft/BENIOKU.md`](kod_sft/BENIOKU.md), sonuç: [`kod_sft/sonuc_spark_1234/BENIOKU.md`](kod_sft/sonuc_spark_1234/BENIOKU.md).

- **Temel ağırlık:** 235M kod modelinin DGX Spark koşusu (`34408b7c9dad9cc0bc0c0eb4f2fb205e071c65dbf8c7a4e15e568939fbc8dde4`), yayımlanan A100 ağırlıklarının bağımsız yeniden üretimi (yukarıda). Bu başlangıç ağırlığı SFT sürüm ekinde: `ozgur-kod-235m-spark-temel.safetensors` (sha256 `7e706cbb6429f21c324016068e1980e1eb108e31cf3276c0b4019bca9437c70d`); SFT ondan `kod_sft/egit/kos_sft.sh` ile baştan yeniden üretilebilir.
- **İstem biçimi:** yeni özel token yok: `<|file_sep|>istek.md\n{istek}\n<|file_sep|>{dosya yolu}\n{önek}` → dosya içeriği + `<|endoftext|>`; dili dosya uzantısı belirler. FIM (SPM) korunur.
- **Veri** (insan yazımı; örnek başına lisans ve atıf; manifest `3c511ca1…`): tldr-pages `152f82ea` CC BY 4.0 (35.110 eğitim örneği, Türkçe 2.204), Exercism 6 dil Expat (MIT) (561 × 3), copyleft olmayan lisanslı Debian Python dosyalarından docstring → fonksiyon (58.728; çift lisanslılarda copyleft olmayan seçenek), kod-v1 ön eğitim tekrarı (kayıp token'larının %20'si, yarısı FIM). Eğitim 97.991 örnek, 22,68M token; değerlendirme kümeleriyle 13-gram süzgeci.
- **Eğitim:** `kod_sft/egit/egit_sft_kod.py`, `config_kod_sft_235m.json`: 64 örnek/adım, 2 devir, 3.062 adım, LR 3e-5 → 3e-6, AdamW wd 0,01, bf16, tohum 1234; DGX Spark (GB10), 11–12 Aralık 2026. Son doğrulama kaybı 1,5358.
- **Ağırlık özeti:** `44756a3b626e64c409f1d7a31145a55fe6840d87ab284e2b378f0d4af51538a7`. GGUF (f16) sha256 `a4bf94212c4e9c4d206fcef514cec090ed0ea448d72c1219c6f1f30341da09e5`; safetensors ve GGUF iki üretimde bayt bayt aynı, logits bit-aynı (`hazirla_kod_sft.py`).
- **Yeniden üretim kanıtı:** tam koşu iki kez (1234, 1234b): log ve ağırlık bit düzeyinde aynı; veri iki üretimde bayt bayt aynı; değerlendirme üretimleri bayt bayt aynı.
- **Değerlendirme** (açgözlü pass@1, en çok 384 token · başvuru cevabının kaybı):

  | model / istem | HumanEval (164) | MBPP (427) | Exercism-py (22) |
  |---|---|---|---|
  | temel, dosya öneki | 1 (%0,61) · 1,2905 | 0 · 2,1026 | 0 · 1,5236 |
  | temel, SFT istemi | 1 (%0,61) · 1,2854 | 0 · 1,6286 | 0 · 1,3731 |
  | SFT | 3 (%1,83) · 1,2426 | 1 (%0,23) · 1,5836 | 0 · 1,3497 |

- **Bilinen sınırlar:** sohbet etmez; ürettiği kod çoğu zaman yanlıştır, korumasız ortamda çalıştırılmamalı. Türkçe istek verisi az. Bağlam 2048 token.
- **Lisans:** ağırlıklar CC BY-SA 4.0, kod GPL-3.0-or-later; SFT verisinin lisansları yukarıda.

