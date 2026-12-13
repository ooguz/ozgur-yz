# Spark v2 98M: tohum 1234 iki kez, bit eşitliği (5 Kasım 2026)

- Platform/kod/veri: [spark_v2_98m_son_2026-11-01.md](spark_v2_98m_son_2026-11-01.md) ile aynı (DGX Spark GB10, torch 2.14.1+cu130, egit_gpu_v2.py 981ea37e…, config_v2_98m.json, veri manifest b1939161…f5be). Betik `spark/egitim/kosu_v2_devam.sh` (4bae1e31…).
- Koşu 1 (kosu_v2_98m_1234): kesintisiz, 31 Ekim 11:16 UTC bitti.
- Koşu 2 (kosu_v2_98m_1234b): 1 Kasım 03:38 UTC başladı; iki kez kesildi ve kontrol noktasından --devam ile sürdürüldü:
  - 3 Kasım 16:37 UTC, adım 643.077 (JupyterLab konteyneri yeniden kuruldu) → 4 Kasım 17:09 UTC'de 640.000'den sürdü.
  - 5 Kasım ~00:10 UTC, adım 707.695 (host yeniden başladı 00:20) → 5 Kasım 16:38 UTC'de 700.000'den sürdü.
  - 5 Kasım 19:54 UTC bitti. Her sürdürmeden önce veri dosyalarının sha256'ları manifestle yeniden doğrulandı.
- Sonuç:
  - agirlik_sha256 iki koşuda da ef80d7bb822bf1dfcd70acaafad54ef59ba88bfbf6e322ea6d5e633a8380f82e.
  - son_dogrulama_kaybi iki koşuda da 3.134532117843628.
  - log.jsonl 732.422 satırın tamamı bayt düzeyinde aynı (cmp).
- Yorum: Referans platformda aynı kod+veri+tohum bit düzeyinde aynı modeli veriyor; iki kesinti ve kontrol noktasından sürdürme sonucu değiştirmedi. Platformlar arası tekrar için ayrıca ±2σ/%1 ölçütü geçerli (bu belge onu kapsamaz).
- Sıradaki: 24M eş model tohum 1001–1005 (5 Kasım 19:54 UTC başladı, ~0,115 sn/adım, ~7,8 saat/tohum, tahmini bitiş ~7 Kasım 11:00 UTC), ardından sabit pencere ölçümleri.
