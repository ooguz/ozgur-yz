# v3 218M (QK-norm, tohum 1234): üretim ayarları (23 Kasım 2026, Spark CPU)

**Ortam:** `uret.py` (tekrar cezası ve top-p bu çalışmada eklendi), `agirlik_son.pt` (ağırlık özeti `df0ebf46…`), v2 testinin 10 Türkçe ve 10 İngilizce istemi, 200 token. Yalnız CPU, `nice -n 19`.

**Komutlar** (odak/ kökünden):
- `bash ozgur-yapay-zeka/sonuclar/v3_test/ayarlar.sh`
- `python ozgur-yapay-zeka/sonuclar/v3_test/tekrar_olc.py bpe16k_v3_tr6 <jsonl…>`

## Belirlenimcilik

- **Ön tanımlı davranış:** Tekrar cezası 1,0 iken (ön tanımlı) kod hiç devreye girmiyor. Açgözlü çıktı, değişiklikten önceki `uretim/v3_218m_1234_tur1.jsonl` ile bayt bayt aynı.
- **Seed'li örnekleme:** Üç örnekleme ayarı aynı seed'le (1234) iki kez koşuldu ve iki tur bayt bayt aynı çıktı verdi.

## Tekrar ölçüsü

Ölçüm yalnız istemden sonraki devam üzerinde, bpe16k_v3_tr6 tokenlarıyla yapıldı; 20 istemin toplamı.

| Ayar | 4-gram tekrarı (%) ↓ | distinct-2 ↑ |
|---|---|---|
| Açgözlü | 82,5 | 0,131 |
| Sıcaklık 0,7 + top-p 0,9 | 39,9 | 0,456 |
| + tekrar cezası 1,1 | **7,7** | **0,802** |
| + tekrar cezası 1,2 | 1,9 | 0,907 |

- **4-gram tekrarı:** Aynı çıktıda daha önce geçmiş 4 tokenlık dizilerin oranı.
- **distinct-2:** Farklı ikililerin tüm ikililere oranı.
- İstem başına değerler `tekrar_olcu.json`'da, çıktılar yan yana `yan_yana.md`'de.

## Öneri

**Ön tanım olarak sıcaklık 0,7, top-p 0,9, tekrar cezası 1,1 ve sabit bir seed.**

- **Neden 1,1:** Tekrarı yaklaşık 10 kat azaltıyor (%82,5 → %7,7) ve metin akıcı kalıyor.
- **Neden 1,2 değil:** 1,2 tekrarı daha da azaltıyor, ama bu ceza istemdeki ve çıktıdaki *her* tokena uygulanıyor. Türkçede ekler (ler, nin, dı…) doğal olarak sık tekrarlanır; yüksek ceza uzun metinlerde ekleri bastırıp biçimbilimi bozabilir. 1,2'yi uzun ve serbest metinler için ayrı bir seçenek olarak bırakmayı öneririm.
- **Hızlı deneme:** Ayrıntı için `yan_yana.md`.
- **Açgözlü kipin yeri:** Belirlenimcilik sınamaları ve "en olası devam" ölçümleri için açgözlü (sıcaklık 0) kalabilir.

## Gözlemler

- **Örneklemenin etkisi:** Döngüleri kırıyor ama konu kayması getiriyor. Örneğin "Türkiye'nin en kalabalık şehri" devamında bir ABD ilçesine geçiyor; model belge sınırını öğrenmiş, bir sonraki "maddeye" atlıyor.
- **Cezanın etkisi:** Tekrar cezası kaymayı önlemiyor, yalnız tekrarı azaltıyor. Bunu düzeltecek olan talimat ince ayarı (kısa ve odaklı cevap) ve bir durdurma ölçütüdür (çift satır sonu ya da EOS).
- **Olgusal doğruluk:** Hiçbir ayarda düzelmiyor. "The capital of France is" için hiçbir ayarda Paris yok. Bu, model boyutu ve veri miktarıyla ilgili.

## Sunucu

`araclar/sunucu.py` artık `repetition_penalty` parametresini de alıyor (varsayılan 1,0, kapalı). Örnek:

`{"prompt": "…", "max_tokens": 200, "temperature": 0.7, "top_p": 0.9, "repetition_penalty": 1.1, "seed": 1234}`
