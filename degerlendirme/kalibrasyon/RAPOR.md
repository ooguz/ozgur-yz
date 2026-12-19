# Ölçüm kalibrasyonu: GPT-2 124M ile standart.py (10 Kasım 2026, DGX Spark)

Bu kalibrasyonun amacı, `degerlendirme/standart/standart.py`'nin (değiştirilmeden) yayımlanmış lm-evaluation-harness sayılarını
üretip üretmediğini görmektir. GPT-2 124M yalnız ölçüm için kullanıldı, eğitimde kullanılmaz.

- **Model:** `openai-community/gpt2`, Hugging Face commit `607a30d783dfa663caf39e06633721c8d4cfcd7e`, Expat lisansı (MIT) (model kartı). Erişim jetonsuz ve kapısız.
- **Manifest:** Dosyaların URL ve sha256'ları `gpt2_manifest.json`'da. Ağırlıklar depoya konmadı (`odak/gpt2_124m/`).
- **Paket gerekmedi:**
  - `gpt2/donustur.py`: safetensors dosyasını elle okur ve `ckpt.pt` yazar.
  - `gpt2/egit_gpu_v2.py`: `standart.py`'nin `--egit` ile yüklediği modül adını taşıyan uyum katmanıdır. GPT-2 mimarisini (Conv1D, gelu_new, bağlı çıktı katmanı) ve GPT-2 bayt düzeyi BPE'yi `bpe` adıyla sunar. Ayarlar v2 ile aynı: TF32 kapalı, matmul "highest", deterministik algoritmalar, SDPA math.
  - Tokenizer sınaması: "Hello world" → [15496, 995], " 2024" → 48609.
- **Ön bölme:** GPT-2'nin ön bölme ifadesi `\p{L}`/`\p{N}` kullanır. `regex` paketi kurulu olmadığı için standart `re` ile yaklaşık karşılığı yazıldı. Fark yalnız ², ½ gibi Nd dışı sayı karakterlerinde çıkar.
- **Komut:** `bash ozgur-yapay-zeka/degerlendirme/kalibrasyon/kos.sh` (odak/ kökünden). Bağlam 1024 ve 256, ikişer tur; dört dosya bayt bayt aynı (`7464c8f8…`).

| Test | n | Kırpılan | Şans | standart.py acc | Yayımlanan acc | standart.py acc_norm_byte | Yayımlanan acc_norm |
|---|---|---|---|---|---|---|---|
| PIQA (validation) | 1838 | 0 | 0,500 | **0,6289** | 0,6289 | 0,6262 | 0,6251 |
| ARC-Easy (test) | 2376 | 0 | 0,250 | **0,4381** | 0,4381 | 0,3994 | 0,3948 |
| LAMBADA (özgün, Zenodo) | 5153 | 0 | 0 | 0,2597 (ppl 93,73) | 0,3256 (ppl 40,06; `lambada_openai`) | – | – |

**Yayımlanan değerlerin kaynağı:**
- **PIQA, ARC-Easy ve LAMBADA:** lm-evaluation-harness commit `f079e322b857714fcef1ada9e78ddc606fe51e84` ile alınmış "Original GPT2" sütunu, OLM model kartı: https://huggingface.co/olm/olm-gpt2-dec-2022
- **`lambada_openai` doğrulaması:** Aynı değerler (acc 0,32564, ppl 40,055) başka bir harness koşusunda da bildirilmiş: https://huggingface.co/openai-community/gpt2/discussions/90

**Farkların nedenleri:**
1. **acc birebir aynı.** Log-olabilirlik, istem biçimi (`Question: …\nAnswer:` + ` aday`) ve kırpma lm-eval ile aynı.
2. **acc_norm farkı normalleştirmeden.** Fark bayt ile karakter arasında değil: bayt ve baştaki boşluk dahil karakter uzunluğu aynı sonucu veriyor. Eski harness (`f079e322`) adayı ` aday` diye puanlıyor, ama `len(choice)` ile yani baştaki boşluk hariç uzunluğa bölüyor. Aynı puanlarla bu kural uygulanınca PIQA 0,6251, ARC-Easy 0,3948 çıkıyor; ikisi de yayımlananla aynı (`norm_bosluk.py`, `sonuc/norm_bosluk.txt`).
   - `standart.py` adayın tam bayt uzunluğunu kullanmayı sürdürüyor. Bu bilinçli bir seçim: Türkçe karakterler çok baytlı olduğu için diller arasında tutarlı bir ölçü.
3. **LAMBADA farkı veri sürümünden.** Biz Zenodo 2630551'deki özgün LAMBADA testini (CC BY 4.0) kullanıyoruz. Bu metin tokenlara ayrılmış biçimde ("do n't", tırnaklar ayrık) ve GPT-2'nin eğitim metnine benzemiyor. lm-eval'in `lambada_openai`'si ise OpenAI'nin metni düzeltilmiş sürümü; lisansı CC BY 4.0 olarak açık yazılı olmadığı için kullanılmadı.
   - Sonuç: standart.py'nin LAMBADA sayısı yayımlanmış `lambada_openai` sayılarıyla karşılaştırılamaz, ama kendi içinde (v2 ve v3 modelleri arasında) karşılaştırılabilir.
4. **Kırpma etkisiz.** GPT-2 tokenizer'ıyla bu üç testte hiçbir madde 256 tokenı aşmıyor. Bu yüzden bağlam 256 ve 1024 sonuçları aynı. v2 modellerinin 16k BPE'siyle PIQA'da 3 madde kırpılıyordu.
