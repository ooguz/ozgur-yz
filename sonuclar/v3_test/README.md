# v3 218M (QK-norm, tohum 1234): hızlı test, kurulumsuz (23 Kasım 2026, Spark)

- **Ağırlıklar:** `odak/kosu_v3_218m_qkn_1234/ckpt.pt`, adım 76.294, ağırlık özeti `df0ebf46…`.
- **Ortam:** Yalnız CPU (`CUDA_VISIBLE_DEVICES` boş), `nice -n 19`. Tepe bellek yaklaşık 1,4 GB. 1234b eğitimi GPU'da sürerken yapıldı.

## Kod değişikliği

- `uret.py` ve `araclar/sunucu.py`: config `model.qk_norm` içeriyorsa model `egit_gpu_v3.GPT` ile kurulur (CPU'da SDPA math), yoksa eskisi gibi `egit.GPT` ile.
- Ağırlıklar her zaman CPU'ya, `mmap` ile okunur. Böylece kontrol noktasındaki AdamW durumu belleğe alınmaz.
- **v2 davranışı değişmedi:** v2 98M ile ilk Türkçe istemin çıktısı `sonuclar/v2_test/uretim/98m_1234_tur1.jsonl` ile birebir aynı.

## Örnek üretim (`uret.py`, açgözlü, 200 token)

- **Kapsam:** v2 testindeki 10 Türkçe ve 10 İngilizce istem.
- **Çıktı:** `uretim/v3_218m_1234_tur1.jsonl` (sha256 `6ea7a499…`). v2 98M ile yan yana: `yan_yana.md`.
- **Komut:** `bash ozgur-yapay-zeka/sonuclar/v3_test/uret_v3.sh` (odak/ kökünden).

Kalitatif gözlemler:
- **Tekrar:** İki model de açgözlü çözümlemede kısa sürede tekrara giriyor. Bu boyutta ve sıcaklık 0'da beklenen bir şey; kalite karşılaştırması için tek başına yeterli değil.
- **v3'ün dil ve biçim çeşitliliği daha geniş;** v3 verisinin izleri görülüyor:
  - "Ankara Üniversitesi" → Resmî Gazete yönetmelik biçimi (tarih ve sayı tablosu).
  - "Fotosentez" → madde listesi (c), ç)).
  - "In mathematics, a prime number" → LaTeX.
  - "def fibonacci(n):" → Python docstring'i (Args/Returns). v2'de kod verisi yoktu.
- **Cümle kurgusu:** v3 daha uzun, dilbilgisi açısından daha düzgün cümleler kuruyor.
  - Örnek 1: "The village was built on the site of a former village, which was destroyed by a fire in the late 19th century."
  - Örnek 2: "Maçlar, 10 Mayıs 2012 tarihinde oynanmıştır."
- **Olgusal doğruluk:** İki modelde de zayıf.
  - "Türkiye'nin en kalabalık şehri": v2 Çorum, v3 Kahramanmaraş diyor.
  - "The capital of France is": v3 Paris demiyor.
  - Bu boyut ve 10 milyar token için olağan.
- **Sabit pencere kayıpları:** Tokenizer farklı olduğu için v2 ile doğrudan karşılaştırılamaz (bkz. `egitim/v3/sonuc_1234/README.md`).

## OpenAI uyumlu sunucu (`araclar/sunucu.py`, 127.0.0.1:8091, deneme sonrası kapatıldı)

- **Tamamlama ucu:** `/v1/completions` ile `temperature 0` çıktısı `uret.py` ile birebir aynı (`sunucu_tamamlama_t0.json`).
- **Sohbet ucu:** `/v1/chat/completions` çalışıyor. Ama model talimat eğitimi almadığı için "Kullanıcı: …\nAsistan:" şablonunda soruyu tekrarlıyor (`sunucu_sohbet_t0.json`). Sohbet için ayrıca talimat ince ayarı gerekir.
- **Örnekleme:** `temperature 0.8`, `top_p 0.9`, `seed 1` çalışıyor. "İstanbul Boğazı" → meclis konuşması üslubunda Türkçe metin.

## GGUF hakkında

`araclar/gguf_aktar.py` llama.cpp'nin "gpt2" mimarisine aktarır. Bu mimaride q/k normalizasyonu yok, bu yüzden v3 (QK-norm) bu yoldan doğru aktarılamaz. v3 için llama.cpp'ye yeni bir mimari eklemek gerekir. v2 modelleri mevcut yoldan aktarılabilir; ön bölme farkı `araclar/README.md`'de anlatılıyor.
