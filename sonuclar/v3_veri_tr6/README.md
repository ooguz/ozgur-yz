# v3, Türkçe ×6 (Z240, 9–10 Kasım 2026)

v3 (`sonuclar/v3_veri/`) ile tek fark: tek dilli Türkçe ×6 (paralel ×1, kod/Debian/tr.po ×1). Girdi doğrulaması ve Debian örneği (653.623 belge, `a04a99f2…`) yeniden yapılmadı; ×5 çıktısına sabit bağ. Doğrulama ayrımı ve tohum 20261109 aynı. Çıktı `~/odak/veri_v3_hazir_tr6/`; ×5 çıktısı `~/odak/veri_v3_hazir/` yerinde.

Hat: `odak-is@v3tr6` → `V3_CIKTI=… TR_TEKRAR=6 veri_seti/hat_v3.sh`; 19:25 → 00:38 (hazırla 16 dk, BPE ×2 3 dk, kodlama 4 sa 52 dk, bitir 3 dk).

| | ×6 | ×5 |
|---|---|---|
| train.bin token | 21.543.925.407 (`3acf0a75…`) | 20.942.697.855 |
| tr / en / kod / Debian | %16,76 / %64,62 / %10,54 / %9,62 | %14,61 / %66,29 / %10,80 / %9,87 |
| BPE merges (iki koşu aynı) | `e9ddd10d…` | `0fcf5170…` |
| manifest | `55f97edb…` | `b28a6f13…` |
