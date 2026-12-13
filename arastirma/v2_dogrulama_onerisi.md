# Taslak: v2 için sabit doğrulama kümesi

Durum: öneri, uygulanmadı (25 Ekim 2026).

## Sorun

`egit.py` doğrulama kaybını her değerlendirmede `torch.Generator().manual_seed(cfg["seed"] + 2)` ile seçilen 20 toplu işle ölçüyor (`degerlendir()`, v1.2'de satır 111 civarı). Her pencere `val.bin` içinde rastgele bir konumdan başlıyor. Sonuçları:

- Doğrulama penceresi eğitim tohumuna bağlı: farklı tohumlu koşular farklı pencerelerde ölçülüyor. Tohumlar arası σ, modelin kendi değişkenliğine ek olarak örnekleme gürültüsünü de içeriyor. v0'da 20 × 16 × 256 = 81.920 bayt, v1'de 81.920 token; val.bin'in (v0: 15,4 MB, v1: 123 M token) çok küçük bir kısmı.
- v0'daki 3 → 5 tohumda σ'nın 0,0115'ten 0,0158'e çıkması kısmen bu gürültüden olabilir.
- Aynı tohumla aynı platformda ölçüm deterministik (bit düzeyinde tekrar etkilenmiyor); sorun karşılaştırılabilirlik.

## Öneri

1. **Sabit pencere listesi.** Hazırlama aşamasında, eğitim tohumundan bağımsız sabit bir tohumla (ör. 20261025) `val.bin`'den N pencere başlangıcı seçilir ve `dogrulama_pencereleri.npy` (int64, sıralı) olarak yazılır. Dosyanın sha256'sı veri manifestine girer. Bütün tohumlar ve bütün platformlar aynı pencereleri kullanır.
   - Eğitim içi ölçüm: N = 512 pencere (v2'de 512 × 256 = 131 bin token). Toplu iş 16 ile 32 ileri geçiş; v1 boyutunda bir modelde Z240'ta ~30 sn. Her 1.000 adımda bir.
   - Son ölçüm: N = 8.192 pencere (~2,1 M token) ya da `val.bin`'in örtüşmeyen ilk M tokenı (ctx adımlı döşeme, rastgelelik yok). Yalnızca eğitim sonunda; ~8 dk.
2. **Dil bazında son ölçüm.** Aynı yöntemle `val_tr.bin` ve `val_en.bin` için ayrı sabit listeler; kabul ölçütü Türkçe ve İngilizce için ayrı raporlanır.
3. **Rapor alanları.** `rapor.json`'a `dogrulama_kumesi_sha256`, pencere sayısı ve token sayısı eklenir; kabul aralığı (±2σ) yalnızca aynı kümeyle ölçülmüş koşular arasında hesaplanır.
4. **Uyumluluk.** v0/v1 sonuçları ve referans özetleri değişmez. Yeni ölçüm `egit.py` v1.3'e isteğe bağlı bir seçenek (`--dogrulama_kumesi dosya.npy`) olarak eklenir; verilmezse bugünkü davranış sürer. Ağırlık özetleri doğrulamadan etkilenmez (doğrulama RNG'si eğitim RNG'sinden ayrı).

## Ucuz bir ön deney (uygulanmadı)

v0'ın 6 tohumlu son kontrol noktaları (1234, 1001–1005) yalnızca ileri geçişle aynı sabit büyük kümede (ör. val.bin'in ilk 4 MB'ı, ctx adımlı) yeniden ölçülebilir. σ belirgin biçimde küçülürse mevcut ±2σ aralığının şişkin olduğu doğrulanır. Z240'ta toplam ~10 dakikalık iş; ağırlıklara dokunmaz.
