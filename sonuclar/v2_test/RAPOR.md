# v2 model testleri (9 Kasım 2026, DGX Spark)

Eğitim yapılmadı; mevcut v2 ağırlıkları ölçüldü.

| Model | Ağırlık özeti (`agirlik_ozeti`) | ckpt.pt sha256 | Config |
|---|---|---|---|
| 98M, tohum 1234, 732.422 adım | `ef80d7bb822bf1dfcd70acaafad54ef59ba88bfbf6e322ea6d5e633a8380f82e` | `ba46d523…85788fd` | `config_v2_98m.json` (`42a7b19e…`) |
| 24M eş, tohum 1001, 244.141 adım | `ca57bdd6acd49a08a2905f998c559d6d73ffd37033ad76fcc205149d51684b28` | `a99c693c…d5b68` | `config_v2_es_24m.json` (`9d23fefd…`) |

Tokenizer `bpe16k_v2` (merges `fcfbc8a4…`), bağlam 256 token.

## Değerlendirme takımı v0.2 (degerlendirme/puanla.py, CPU fp32, 2 iş parçacığı)

| Görev | Madde | Şans | 98M | 24M | ≈ std. hata |
|---|---|---|---|---|---|
| `sonraki_cumle_en` | 497 | 0,250 | 0,567 | 0,511 | 0,022 |
| `sonraki_cumle_tr` | 494 | 0,250 | 0,510 | 0,476 | 0,022 |
| `sozluk_bosluk_en` | 500 | 0,250 | 0,770 | 0,704 | 0,019 |
| `sozluk_bosluk_tr` | 500 | 0,250 | 0,564 | 0,460 | 0,022 |
| `ud_morfoloji_tr` | 921 | 0,500 | 0,875 | 0,820 | 0,011 |

## Standart testler (degerlendirme/standart/standart.py, GPU fp32, TF32 kapalı, SDPA math, sıfır atış)

| Test | Bölüm | n | Bağlamı kırpılan | Şans | 98M acc | 98M acc_norm_byte | 24M acc | 24M acc_norm_byte | ≈ std. hata |
|---|---|---|---|---|---|---|---|---|---|
| piqa | validation | 1838 | 3 (+1 adayı da) | 0,500 | 0,531 | 0,523 | 0,536 | 0,529 | 0,012 |
| arc_easy | test | 2376 | 0 | 0,250 | 0,312 | 0,324 | 0,295 | 0,310 | 0,010 |
| xcopa_tr | test | 500 | 0 | 0,500 | 0,530 | 0,510 | 0,554 | 0,514 | 0,022 |
| belebele_tur_Latn | test | 900 | 38 | 0,250 | 0,269 | 0,243 | 0,279 | 0,261 | 0,015 |
| belebele_eng_Latn | test | 900 | 6 | 0,250 | 0,258 | 0,241 | 0,274 | 0,257 | 0,015 |
| LAMBADA (son sözcük, açgözlü) | test | 5153 | 0 | 0 | 0,115 | ppl 1309 | 0,099 | ppl 2388 | 0,004 |
| HellaSwag | – | – | – | 0,250 | atlandı | | atlandı | | |

**Notlar:**
- Std. hata ≈ √(p(1−p)/n), 98M değeri üzerinden kaba bir ölçüdür.
- Kendi takımımızda 98M her görevde 24M'den iyi. Sonraki cümle görevinde fark +3,4 puan (tr) ve +5,6 puan (en), UD morfolojide +5,5 puan.
- Standart testlerde iki model de şansa yakın. ARC-Easy'de 98M şansın yaklaşık 6–7 std. hata üstünde. PIQA, XCOPA-tr ve Belebele'de iki model şansın 2–3 std. hata içinde ve aralarındaki fark anlamlı değil.
- LAMBADA'da 98M daha iyi: doğruluk 0,115'e karşı 0,099, ppl 1309'a karşı 2388.
- `sozluk_bosluk_*` görevleri takımın README'sine göre hâlâ deneysel; yüzey ipuçlarıyla çözülebiliyor.

## Yöntem

**Kendi takımımız:** Değiştirilmemiş `degerlendirme/puanla.py` (v0.2, maddeler manifesti `b35bbe92…`).
- CPU fp32, 2 iş parçacığı.
- Çoktan seçmeli görevlerde aday log olasılığı aday bayt uzunluğuna bölünür. UD görevinde iki cümlenin toplam log olasılığı karşılaştırılır.

**Standart testler:** Yeni `degerlendirme/standart/standart.py`.
- **Model ve ortam:** Model `egit_gpu_v2.py`'deki `GPT` sınıfıyla GPU'da kurulur. Bu dosya depoda yok, sha256'sı `981ea37e…`. `sabitle()` TF32'yi kapatır, matmul hassasiyetini "highest" yapar ve deterministik algoritmaları açar. Dikkat SDPA math çekirdeğinde. Toplu iş 1, dolgu yok.
- **GPU–CPU tutarlılığı:** Aynı pencerede GPU ve CPU (`egit.py`) logitleri arasındaki en büyük fark 3e-4. Kayıplar 98M için 2.696054 / 2.696049, 24M için 2.981874 / 2.981869.
- **Puan:** s = Σ log P(aday | bağlam). `acc` en yüksek s'yi seçer. `acc_norm_byte` en yüksek s / adayın UTF-8 bayt uzunluğunu seçer. Eşitlikte ilk aday seçilir.
- **İstemler (lm-evaluation-harness biçimi, sıfır atış):**
  - PIQA ve ARC-Easy: `Question: {soru}\nAnswer:` + ` {aday}`
  - XCOPA-tr: öncül (son noktası atılmış) + ` çünkü` (cause) ya da ` bu yüzden` (effect), aday küçük harfle başlar.
  - Belebele: `P: {pasaj}\nQ: {soru}\nA:` + ` {aday}`
  - LAMBADA: son boşluktan önceki metin bağlam, ` {son sözcük}` hedef. `acc`, hedefin tüm tokenlarının açgözlü tahminle tutması; `ppl` = exp(−ortalama log P(hedef)).
- **Kırpma:** Bağlam ile aday birlikte 257 tokenı aşarsa bağlam soldan kırpılır (`puanla.py` ile aynı kural). Tabloda kırpılan madde sayısı verildi. Belebele-tr'de 900 maddenin 38'i, Belebele-en'de 6'sı, PIQA'da 3'ü kırpıldı. PIQA #314'ün iki adayı da tek başına 256 tokendan uzun. Bu maddede adayın son 256 tokenı puanlandı ve bayt sayısı o tokenların bayt uzunluğu alındı.
- **Şans:** Maddeler üzerinden ortalama 1/aday sayısı. ARC-Easy'de bazı soruların 3 ya da 5 seçeneği var, bu yüzden şans 0,2502. LAMBADA'nın şans düzeyi yok (0).

**Örnek üretim:** Değiştirilmemiş `uret.py`.
- Açgözlü çözümleme, `--uzunluk 200`, `--bpe bpe16k_v2`, CPU, config'teki 4 iş parçacığı.
- İstemler `istemler.json` dosyasında (10 Türkçe, 10 İngilizce).
- Çıktılar düzenlenmeden `uretim/<model>_tur{1,2}.jsonl` dosyalarında, okunur hâli `uretim/ornekler.md`'de.
- İki model de kısa sürede tekrara giriyor; bu, bu boyutta ve açgözlü çözümlemede beklenen bir davranış.

## Veri ve lisanslar

Bütün dosyaların URL'si, lisansı, lisans kaynağı ve sha256'sı `veri_manifest.json`'da (41 dosya). Veri dosyaları depoya konmadı; `odak/v2_test_veri/` altında duruyor.

| Test | Kaynak | Lisans |
|---|---|---|
| PIQA | yonatanbisk.com/piqa/data (valid) | AFL-3.0 (veri README'si) |
| ARC-Easy | huggingface.co/datasets/allenai/ai2_arc, ARC-Easy test (jetonsuz, kapısız) | CC BY-SA 4.0 (veri kartı) |
| LAMBADA | zenodo.org/records/2630551 (özgün sürüm) | CC BY 4.0 (Zenodo kaydı) |
| XCOPA-tr | github.com/cambridgeltl/xcopa data/tr | CC BY 4.0 (LICENSE.md) |
| Belebele tur/eng | dl.fbaipublicfiles.com/belebele/Belebele.zip | CC BY-SA 4.0 (zip ve depo LICENSE) |
| HellaSwag | **atlandı** | |

- **HellaSwag:** Birincil kaynak github.com/rowanz/hellaswag 9 Kasım 2026'da HTTP 451 veriyor. GitHub API'ye göre depo 14 Eylül 2026'dan beri DMCA nedeniyle engelli. Lisans okunamadığı için ikincil kopyalar kullanılmadı.
- **ARC:** AI2'nin `ARC-V1-Feb2018.zip` dosyası, "solely for non-commercial research" koşullu ARC Corpus'u da içerdiği için kullanılmadı ve silindi. Sorular `allenai/ai2_arc` parquet dosyasının JSON satır API'sinden alındı, çünkü parquet okumak için gereken paket kurulu değil. Parquet dosyası yalnızca sha256 kaydı için indirildi. Alınan 2.376 satır zip'teki `ARC-Easy-Test.jsonl` ile kimlik, soru, seçenek ve yanıt bakımından birebir aynı.

## Tekrarlanabilirlik

Her şey iki kez koşuldu ve iki tur bayt bayt aynı dosyayı verdi:

| Dosya | 98M sha256 | 24M sha256 |
|---|---|---|
| `takim/*_tur{1,2}.json` | `aaf545ae…4328f1` | `6a5a4003…afc695` |
| `standart/*_tur{1,2}.json` | `315bc65d…c50354` | `4aa45d37…7cf89` |
| `uretim/*_tur{1,2}.jsonl` | `187291f2…9aa4be` | `e7605f6e…1386e` |

**Ortam:** DGX Spark (GB10, aarch64), Python 3.12.3, torch 2.14.1+cu130, numpy 2.5.3. Koşu sırasında GPU'yu bu konteynerin dışından başka bir iş de kullanıyordu. Bu yalnızca süreyi etkiler.

**Komutlar** (`odak/` kökünden):
- `bash ozgur-yapay-zeka/sonuclar/v2_test/kos_v2_test.sh` (takım ve üretim, CPU)
- `bash ozgur-yapay-zeka/sonuclar/v2_test/kos_standart.sh` (standart testler, GPU)
- `python ozgur-yapay-zeka/sonuclar/v2_test/rapor_yaz.py` (tablolar)
