# Kalıpları insan yazımıyla değiştirme

- `karsilastirma.md` / `karsilastirma.csv`: 60 istek (36 mesaj, 24 bilmiyorum), şimdiki kalıptan üretilmiş cevap ve insanların dolduracağı boş sütunlar. Eğitim verisi değildir.
- `istekler.jsonl`: aynı isteklerin YZ kalıbı olmadan listesi; kalıbın diliyle yönlendirmemek için atölyede bu kullanılmalı.
- `../../../veri_seti/sft_ai_kaliplari.json`: üreteçlerde YZ yardımıyla yazılmış kalıpların tam listesi (543 kayıt; 207'si değiştirilebilir), v0.2 ve v0.3'teki kullanım sayılarıyla.
- **Geri koyma:** `{"<id>": {"metinler": ["...", "..."], "yazar": "takma ad", "lisans": "CC0-1.0"}}` biçiminde bir dosya; üreteçlere `--kaliplar dosya.json` (`veri_seti/sft_kalip.py`). Yer tutucular korunmalı, eksikse hata verir. Dosya verilmezse çıktı önceki sürümle bayt bayt aynıdır.
- Tam cevap yazılırsa (kalıp değil), kalıba çevirmeden doğrudan örnek olarak eklenir ve `yontem` alanı `insan` olur; bu tercih edilir.

## İstem ve sarmalayıcı kalıpları (2026-11-25)

- `veri_seti/sft_istem_sarmalayici.json`: v0.3b'deki YZ yazımı **istem** (181) ve **cevap sarmalayıcı** (67) kalıpları, tekil 248 kayıt; Dolly hariç. Her kayıtta kimlik, üreteç, kalıp, yer tutucular, en kısa dolu örnek ve eğitimdeki kullanım sayısı. Salt formül olan cevaplar ("{a} + {b} = {c}.") sözcük taşımadığı için listede yok.
- `veri_seti/sft_sablonlar.py`: şablonların açık tablosu; `veri_seti/sft_yeniden_yaz.py denetle|dok|yaz`. Denetim: v0.3b'nin Dolly dışındaki 12.117 eğitim ve 621 doğrulama örneğinin hepsi şablonuna tam uydu ve aynen geri kuruldu. `yaz`, dosya verilmezse v0.3b'yi bayt bayt aynı üretir; deneme kalıplarıyla iki tur aynı çıktı.
- **İnsan yazımı dosyası** (bu betik için; sft_kalip.py'nin `--kaliplar`ıyla aynı biçim, ama kimlikler `istem.…` / `sarmalayici.…`):
  `{"istem.b1efcd4988": {"metinler": ["{X} kim?", "{X} kimdi?"], "yazar": "takma ad", "lisans": "CC0-1.0"}}`
  Her metin kalıbın yer tutucularının hepsini taşımalı (her biri en az bir kez, fazlası yok); eksikse betik hata verir. Aynı isim iki kez geçebilir. Ekli yer tutucular ({a_e} = 5561'e) eki de taşır; `{a1}` ile `{a}` aynı değerdir, kalıptaki adı koruyun.
- Yazar yalnız değiştirilen örneğe `kalip_yazari` alanıyla işlenir; kaynak, lisans ve değerler değişmez.
