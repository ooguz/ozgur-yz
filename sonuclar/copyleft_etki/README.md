# Copyleft ayrımının v3 ve kod-v1 eğitim verilerine etkisi (27 Kasım 2026, Z240)

Ayrım: `~/odak/veri_v2/ayrim/` (BENIOKU.md, SHA256SUMS sha256'sı `etki.json` içinde). Copyleft kümesi güçlü ve zayıf copyleft, GFDL ve tanınmayan lisanslardan oluşur. CC BY-SA metinler ana kümede kalır, sayılmaz. Betik `etki.py` yalnız okur. Seçim, v3_hazirla.py ve kod_veri.py kurallarıyla birebir yeniden kurulmuştur: v3 Debian örneği 653.623 belge, kod-v1 Debian 1.339.609 belge, kod-v1 kod kaynakları 19.655 belge. Üçü de üretim özetleriyle aynı. Ayrım listelerinin sha256'ları her satırda yeniden hesaplandı, uyuşmazlık 0.

| | Etkilenen belge | Bayt | Tahmini token | Eğitim payı | Lisans |
|---|---|---|---|---|---|
| v3, Debian | 0 / 653.623 | 0 | 0 | 0 | yalnız copyleft olmayan (BSD-3, Apache-2.0, Expat, MIT, BSD-2, ISC, CC0) |
| v3, AFP | 253 / 10.231 | 9.808.423 | ≈4,1 M | ≈%0,019 | LGPL-2.1 (253) |
| v3, mathlib4 / Metamath | 0 | 0 | 0 | 0 | Apache-2.0 / CC0-1.0 |
| kod-v1, Debian | 0 / 1.339.609 (val: 0 / 13.420) | 0 | 0 | 0 | yalnız copyleft olmayan |
| kod-v1, AFP (x2) | 253 / 10.231 | 9.808.423 (x2) | ≈7,0 M | ≈%0,13 | LGPL-2.1 (253) |
| kod-v1, mathlib4 / Metamath | 0 | 0 | 0 | 0 | Apache-2.0 / CC0-1.0 |

- v3'te Debian dışı kod payı (≈%0,9) AFP (%0,56), mathlib4 (%0,20) ve Metamath (%0,14) kaynaklarından geliyor; copyleft olan yalnız AFP'nin LGPL-2.1 kısmı. AFP listesinde 256 copyleft belge var; 3'ü doğrulama tarafında ya da boş olduğu için eğitime girmemiş.
- Diğer kaynaklar (Wikimedia, belge depoları, ParlaMint, mevzuat, Gutenberg, OPUS, LibreTexts) kaynak düzeyinde ya da belge başına listelerde ana kümede; copyleft 0.
- Debian düzeltme eki (`v3-debian_ek`) bu iki veri üretildikten sonra hazırlandı; ikisinde de yok.
- Token tahmini: v3'te kaynak başına gerçek token/bayt oranı, kod-v1'de oran.json bayt/token (kod 2,81) ve tekrar sayısı.
