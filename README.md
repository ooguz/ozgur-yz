# Özgür Yapay Zeka: tekrarlanabilir, özgür bir Türkçe/İngilizce dil modeli

Özgür yazılımın dört özgürlüğünü dil modellerine taşımaya çalışan bir proje. Verisi, kodu, ortamı ve ağırlıkları açık. Açıklık bir de sınanıyor: **yayımlanan girdilerle referans makinede yeniden eğitim bit düzeyinde aynı ağırlıkları üretir.** Başka bir mimaride yeniden eğitim ise belirtilmiş bir istatistiksel kabul aralığına düşmek zorundadır.

- **Özgür YZ tanımı:** [TANIM.md](TANIM.md), taslak 0.2, yoruma açık (dört özgürlük + tekrarlanabilirlik şartı, OSI OSAID ile karşılaştırma)
- **Kendin doğrula (15–40 dakika, dizüstü yeterli):** [`demo/`](demo/README.md)
- **Her iddia ve kanıt dosyası:** [`fosdem/evidence.md`](fosdem/evidence.md)
- **Model kartları:** [`MODEL_KARTI.md`](MODEL_KARTI.md)
- **Site:** [ozguryz.org.tr](https://ozguryz.org.tr/) (hak sahipleri araması: [ozguryz.org.tr/hak-sahipleri](https://ozguryz.org.tr/hak-sahipleri/))
- English: [README.en.md](README.en.md)

## Modeller

| Sürüm | Boyut | Veri | Referans platform | Yeniden üretim kanıtı | Durum |
|---|---|---|---|---|---|
| v0 | 10,8M, bayt düzeyi | Türkçe Vikipedi | HP Z240 (x86_64 CPU) | Z240'ta bit-aynı; Apple M1 4/4 aralıkta; [Colab T4](sonuclar/colab_t4_v0/sonuclar_t4.md) bit-aynı + 6 tohum aralıkta | açık |
| v1 | 24,1M, 16k BPE | 14 Wikimedia projesi, Türkçe ×4 | HP Z240 | M1'de veri hattı bayt bayt aynı, kayıp farkı +%0,07 | açık |
| v2 | 98M (+24M vekil) | + belge depoları, LibreTexts, ParlaMint-TR, Türkçe ×5 | NVIDIA DGX Spark | Spark'ta bit-aynı; M1 80k ara nokta %0,07 içinde; 24M vekil Z240'ta ±2σ içinde; Colab A100'de %1 içinde (son_en ±2σ'nın hemen altında, tek tohum; [kanıt](sonuclar/colab_a100_v2/README.md)) | açık |
| v3 | 218M, QK-norm | + kamu malı kitaplar, mevzuat, Debian (yalnız copyleft olmayan lisanslar), Türkçe ×6; 10 milyar token | NVIDIA DGX Spark | Spark'ta iki koşu bit-aynı (76.294 adımın tamamı, üç kesintiden sürdürülerek), sabit pencereler aynı | önizleme |
| Kod modeli | 235M, FIM, llama.cpp `qwen3` | kod-v1: Debian (yalnız copyleft olmayan lisanslar) %51, İngilizce, Türkçe, AFP/mathlib4/Metamath; 5,0 milyar token | Colab A100 (yayımlanan), NVIDIA DGX Spark | Spark'ta bağımsız koşu: doğrulama kayıpları %0,08 içinde; Spark'ta sürdürme bit-aynı | önizleme |
| Kod modeli SFT | 235M, talimat ince ayarı | kod modeli (Spark) + insan yazımı SFT verisi: tldr-pages, Exercism, Debian docstring'leri | NVIDIA DGX Spark | iki tam SFT koşusu bit-aynı; HumanEval 3/164 (temel 1) | önizleme |

Ağırlıklar ve kodlanmış veri GitHub sürümlerinin (Releases) eklerindedir; Hugging Face'te aynaları vardır <!-- bağlantı -->. Her dosyanın SHA-256 özeti sürüm notunda ve manifestlerde.

### v3 ve kod modeli neden "önizleme"?

v3'ün ve kod modelinin eğitim verisinde (kod modeli için kod-v1) lisansı henüz netleşmemiş iki küçük kaynak var: OPUS üzerinden CC BY-SA olarak dağıtılan ama kaynak sitede "Tüm Hakları Saklıdır" yazan Bianet çeviri çiftleri ve FSEK md. 31 kapsamına girip girmediği tartışmalı 72,8 MB Resmî Gazete/Anayasa Mahkemesi metni. Bunlar tanımımızın "eğitim verisi özgür lisanslı olmalı" şartını tartışmalı kılıyor. Bu yüzden ikisini de önizleme olarak yayımlıyoruz. Bu kaynaklar çıkarılmış ya da lisansı netleşmiş veriyle v3.1 gelecek; kod modelinin temiz sürümü ise bu kaynakları içermeyen kod-v2 verisiyle eğitilecek. Ayrıntı: [model kartları](MODEL_KARTI.md).

## Hızlı deneme

```sh
git clone https://github.com/ooguz/ozgur-yz && cd ozgur-yz
sh araclar/dene.sh v3      # ağırlığı indirir, SHA-256'sını denetler, uret.py ile kısa bir metin üretir
```

Modeller: `v0`, `v1`, `v2-24m` (varsayılan), `v2-98m`, `v3`. İndirme boyutu: v3 ≈880 MB, v2-98m ≈1,2 GB, diğerleri 40–300 MB; indirilenler `~/.cache/ozgur-yz` altında kalır. Sürekli kullanım için: `araclar/sunucu.py`.

- **Birebir yol:** `araclar/sunucu.py` (OpenAI uyumlu, eğitimdeki tokenizer ile).
- **Ollama / llama.cpp (yaklaşık):** v1 ve v2 ağırlıkları [`araclar/gguf_aktar.py`](araclar/gguf_aktar.py) ile GGUF'a (llama.cpp `gpt2` mimarisi) çevrilir; kod modeli llama.cpp `qwen3` mimarisiyle birebir olduğu için GGUF'u ([`kod_ana/egit/gguf_qwen3.py`](kod_ana/egit/gguf_qwen3.py)) yaklaşık değil, doğrudan çalışır: [`kod-235m-onizleme`](https://github.com/ooguz/ozgur-yz/releases/tag/kod-235m-onizleme) sürüm ekinde GGUF ve FIM şablonlu Ollama `Modelfile` var (`llama-server --spm-infill` ile `/infill`). v2 GGUF dosyaları (98M ve 24M, float32, Modelfile'larıyla) [`model-v2`](https://github.com/ooguz/ozgur-yz/releases/tag/model-v2) sürüm eklerinde. Ön bölme llama.cpp'de farklı olduğu için çıktılar birebir aynı değildir (v2'de 8 istemin 7'si aynı çıktı verdi; fark kesme ekli sözcüklerde). v3 llama.cpp'de çalışmaz: QK-norm'un LayerNorm biçimi hiçbir llama.cpp mimarisinde yok. Ayrıntı: [`araclar/README.md`](araclar/README.md).
- **Tarayıcıda:** <!-- HF Space bağlantısı -->

Bu modeller küçüktür: Türkçe yazımı ve biçimi iyi öğrenirler ama olgusal olarak güvenilir değildirler ve talimat izlemezler.

## Veri ve hak sahipleri

Her veri dosyası bir manifestte (kaynak URL, lisans, SHA-256) sabitlenir. Debian ve paket depolarından gelen kod için dosya başına hak sahipleri listesi (e-posta adresleri çıkarılmış) yayımlanır ve aranabilir: [ozguryz.org.tr/hak-sahipleri](https://ozguryz.org.tr/hak-sahipleri/) (tüm liste: Hugging Face veri kümesi [ooguz/ozgur-yz-veri](https://huggingface.co/datasets/ooguz/ozgur-yz-veri)). Arama sayfasının statik verisi bu depoda değildir; üretmek için veri kümesindeki `hak_sahipleri/web/db.sqlite3.*` parçalarını birleştirip `python3 araclar/hak_sahipleri_statik.py --db db.sqlite3` çalıştırın.

Eserinizin eğitim verisinde olduğunu düşünüyor ve çıkarılmasını ya da atfın düzeltilmesini istiyorsanız [hak sahibi formunu](https://github.com/ooguz/ozgur-yz/issues/new?template=hak_sahibi.yml) doldurun ya da ozcan@oyd.org.tr adresine yazın.

GFDL değişmez bölümlü metinler ve lisansı şüpheli kaynaklar eğitim verisinin dışında, ayrı listelerde tutulur.

## Depo düzeni

| Yol | İçerik |
|---|---|
| `egit.py`, `egit_gpu_v3.py` | eğitim (sabit tohumlar, deterministik algoritmalar, MKL ısınması, bit-aynı sürdürme) |
| `tokenizer/` | deterministik bayt düzeyi BPE (iki eğitim aynı birleşmeleri verir) |
| `veri_seti/` | veri indirme, çıkarma, tekilleştirme, lisans süzgeci, karıştırma, kodlama |
| `egitim/` | sürüm başına config, koşu betikleri ve sonuç özetleri (`egitim/v3/` vb.) |
| `degerlendirme/` | deterministik değerlendirme takımı (Türkçe/İngilizce, Belebele kirlilik denetimiyle) |
| `araclar/` | hızlı deneme (`dene.sh`), OpenAI uyumlu sunucu, GGUF aktarımı, hak sahipleri statik verisi üreticisi |
| `kod_ana/`, `kod_pilot/` | kod tamamlama modeli |
| `sunum_modeli/` | ana hattan Beamer sunumu üreten ince ayar denemesi |
| `sonuclar/` | koşu raporları, manifestler, günlükler (ağırlıklar ve kodlanmış veri sürüm eklerinde) |
| `arastirma/` | incelemeler, ör. seyrek determinizm kaybının ardındaki Intel MKL `sqrt` yarışı |
| `fosdem/` | iddia ve kanıt tablosu (`evidence.md`), OSI OSAID öz değerlendirmesi (`osaid.md`) |

Belgelerin çoğu Türkçedir; dosya adları da Türkçedir (`egit` = eğit, `veri_seti` = dataset, `sonuclar` = results).

## Lisans

- **Kod:** GPL-3.0-or-later ([LICENSE](LICENSE)).
- **Model ağırlıkları:** CC BY-SA 4.0 ([LICENSE-AGIRLIKLAR](LICENSE-AGIRLIKLAR)).
- **Eğitim verisi:** kendi lisanslarıyla; kaynak ve, mümkün olduğunda, belge ya da dosya başına kayıtlıdır.

## Atıf

Atıf bilgisi [CITATION.cff](CITATION.cff) dosyasında. <!-- makale yayımlanınca arXiv/Zenodo -->

Özcan Oğuz ([ORCID 0009-0009-6500-5738](https://orcid.org/0009-0009-6500-5738)), *Özgür Yapay Zeka*, 2026. https://github.com/ooguz/ozgur-yz

İletişim: ozcan@oyd.org.tr
