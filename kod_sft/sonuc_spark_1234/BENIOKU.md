# Kod modeli SFT, tohum 1234, DGX Spark: sonuç

- **Koşu:** 11 Aralık 19:46 – 12 Aralık 07:43 UTC, `egit/kos_sft.sh` (kod a9b5a91, `KOD_SHA256SUMS` 13/13 doğrulandı).
  - Başlangıç ağırlığı: Spark 235M kod modeli, `agirlik_38150.pt`, özet `34408b7c…dde4` (`../../egitim/kod_235m/sonuc_spark_1234/`).
  - Config `egit/config_kod_sft_235m.json`: adım başına 64 örnek, 2 devir, 3.062 adım, LR 3e-5 → 3e-6, bf16 + flash.
  - Ortam: GB10, venv torch 2.14.1+cu130, numpy 2.5.3, regex 2024.11.6. Sistemdeki torch 2.7.0a0 (nv25.02) GB10'da flash SDPA çekirdeği bulamadığı için ilk kısa koşu düştü; zincir venv python'u ile (`P=…/venv/bin/python`) yeniden başlatıldı. Veri aşaması (yalnız tokenizasyon) sistem python3'ü ile üretilmişti.
- **Veri:** iki üretim bayt bayt aynı (`VERI_AYNI`, manifest `3c511ca1…`, `veri_manifest.json`).
  - Eğitim 97.991 örnek, 22,68M token (cevap 12,66M): tldr 35.110 (Türkçe 2.204), Exercism 561 × 3, Debian docstring 58.728; üstüne kod-v1'den %20 FIM tekrarı (2.470 pencere).
  - Doğrulama 1.994 örnek, 0,40M token.
- **Tekrarlanabilirlik:**
  - 50 adımlık iki kısa koşu: log ve ağırlık aynı (`566f38cf…`).
  - Tam koşu 1234 ve 1234b: log.jsonl ve ağırlık bit düzeyinde aynı, özet `44756a3b626e64c409f1d7a31145a55fe6840d87ab284e2b378f0d4af51538a7` (`rapor_1234.json`, `rapor_1234b.json`).
  - Değerlendirme iki kez koştu; üretim dosyaları bayt bayt aynı. `ozet.json`'lar yalnız `sure_sn` (geçen süre) alanında farklı olduğu için `kos_sft.sh`'deki `cmp` `DEG_AYNI` yazmadı; bu alan dışarıda bırakılınca üç özet de aynı. Burada a turunun çıktıları var.
- **Kayıplar:** son eğitim kaybı 1,5506; SFT doğrulama kaybı **1,5358**.
- **Değerlendirme** (açgözlü pass@1, en çok 384 token; kayıp = başvuru cevabının token başına kaybı):

| Model / istem | HumanEval (164) | MBPP (427) | Exercism-py (22) |
|---|---|---|---|
| Temel, dosya öneki (`deg_temel/`) | 1 (%0,61) · 1,2905 | 0 · 2,1026 | 0 · 1,5236 |
| Temel, SFT istemi (`deg_temelsft/`) | 1 (%0,61) · 1,2854 | 0 · 1,6286 | 0 · 1,3731 |
| SFT (`deg_sft/`) | 3 (%1,83) · 1,2426 | 1 (%0,23) · 1,5836 | 0 · 1,3497 |

  - SFT, temel modele göre pass@1'i HumanEval'de 1 → 3, MBPP'de 0 → 1 artırdı; cevap kaybı üç kümede de düştü (en çok MBPP: 2,10 → 1,58). Mutlak düzey 235M için beklendiği gibi çok düşük.
  - FIM gerilemesi ve Türkçe tldr ölçümü bu koşuda yapılmadı.
- **Ağırlıklar** depoda değil: gizli ön sürüm `yedek-spark-2026-12-12` (`sft_1234__agirlik_devir2.pt` = son ağırlık, `sft_1234__agirlik_devir1.pt`, `sft_1234__ckpt.pt.part-*`).
- **Dosyalar:** `rapor_1234*.json`, `log_1234.jsonl` (1234b'ninki aynı), `veri_manifest.json`, `deg_*/` (ozet.json + üretimler), `kos_sft.log`, `sft_zincir.sh` ve `.log` (SFT → kod-v2 zinciri).
