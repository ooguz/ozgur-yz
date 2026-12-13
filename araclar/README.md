# Araçlar: modeli kullanmak

## Hızlı deneme (`dene.sh`)
Bir modeli sürüm ekinden indirir, SHA-256'sını denetler ve `uret.py` ile kısa bir metin üretir (açgözlü çözümleme, `--tekrar-cezasi 1.1`; aynı platformda çıktı her seferinde aynı).

```sh
sh araclar/dene.sh            # v2-24m (varsayılan); diğerleri: v0, v1, v2-98m, v3
sh araclar/dene.sh v3 "İstanbul Boğazı"
```
- İndirme boyutu: v3 ≈880 MB, v2-98m ≈1,2 GB, diğerleri 40–300 MB; indirilenler `~/.cache/ozgur-yz` (`OZGUR_ONBELLEK`) altında kalır.
- Python: sırayla `PYTHON`, `.venv`, `demo/.venv`, `python3` denenir; torch yoksa kilitli paketlerle kurulum komutunu yazar.
- Depo gizliyken `GH_TOKEN` verilirse GitHub API'si kullanılır.
- Ollama kuruluysa v2 için GGUF yolunun komutlarını da yazar (aşağıya bakın).

## OpenAI uyumlu sunucu (`sunucu.py`), birebir doğru yol
Eğitimdeki tokenizer ve egit.py modeliyle çalışır; yalnız standart kitaplık + torch.

```sh
python araclar/sunucu.py --config config_v2_es_24m.json --ckpt ~/odak/kosu_v2_es24m_1001/ckpt.pt --bpe bpe16k_v2 --ad ozgur-v2-24m
curl localhost:8088/v1/completions -d '{"prompt":"Türkiye Cumhuriyeti'\''nin başkenti","max_tokens":40,"temperature":0}'
```
- Uç noktalar: `/v1/models`, `/v1/completions`, `/v1/chat/completions` (akış yok). Parametreler: temperature, top_p, repetition_penalty (varsayılan 1,0), seed, max_tokens, stop.
- Önerilen ayar (v3, `sonuclar/v3_test/ayarlar/`): temperature 0.7, top_p 0.9, repetition_penalty 1.1.
- temperature 0 çıktısı `uret.py` ile birebir aynı (Z240'ta sınandı).
- Sohbet ucu yalnız bir deneme şablonudur ("Kullanıcı: …\nAsistan:"). Model talimat eğitimi almadı, bağlam 256 token (v3: 2048).
- v3 (QK-norm) de aynı komutla çalışır: `--config egitim/v3/config_v3_218m.json --bpe bpe16k_v3_tr6`. Model `egit_gpu_v3.GPT` ile CPU'da kurulur. Spark'ta 23 Kasım'da sınandı: temperature 0 çıktısı `uret.py` ile birebir aynı.
- GGUF yolu v3'te çalışmaz: llama.cpp'nin gpt2 mimarisinde q/k normalizasyonu yok.

## GGUF (`gguf_aktar.py`): llama.cpp / Ollama, yaklaşık yol
```sh
python araclar/gguf_aktar.py --config config_v2_es_24m.json --ckpt kosu/ckpt.pt --bpe bpe16k_v2 --cikti model.gguf
printf 'FROM ./model.gguf\nTEMPLATE "{{ .Prompt }}"\nPARAMETER num_ctx 256\n' > Modelfile && ollama create ozgur -f Modelfile
```
- Ağırlıklar ve BPE birleşmeleri doğru aktarılır; Ollama 0.17.4 ile çalıştı.
- Sorun: llama.cpp'nin hazır ön bölme ifadeleri bizimkinden farklı.
  - "gpt-2" tipi İngilizce kesme eklerini ('s, 'd, 'm…) ayırır.
  - Sayıları 1-3 hane yerine bütün böler.
  - Art arda boşlukları farklı böler.
- Doğrulama metinlerinin ilk 20.000 satırında ön bölmesi farklı satır oranı: Türkçe %31,8, İngilizce %94,1, kod %63,9.
- Örnek: "…başkenti olan Kafkasya'da…" Ollama'da "Kafkasya" + "'d" + "a" diye bölünür ve devam ayrışır.
- Birebir uyum için iki yol var:
  - llama.cpp'ye yeni bir ön bölme tipi eklemek.
  - Tokenizer'ı llama.cpp'nin mevcut bir tipine uygun ve kesme eki kuralı olmadan yeniden eğitmek.
