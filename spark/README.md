# spark/: DGX Spark'ta kullanılmış betikler (arşiv)

Bu klasördeki dosyalar Spark'ta çalıştırılan biçimleriyle, **bayt bayt aynı** saklanır: bazılarının özetleri eski koşuların `rapor.json` dosyalarında `kod_sha256` olarak kayıtlıdır. Bu yüzden dosyaların içine SPDX satırı eklenmedi. Lisansları deponun geri kalanıyla aynıdır: `SPDX-License-Identifier: GPL-3.0-or-later`. Özetler: `SHA256SUMS`.

Betikler Spark'taki klasör düzenini (`/workspace/odak`) varsayar; başka yerde çalıştırmak için yolları değiştirin.

| Klasör | İçerik |
|---|---|
| `egitim/` | `egit_gpu.py` (v0), `egit_gpu_v1.py`, `egit_gpu_v2.py`: GPU eğitim kodu; `kosu_v2_98m.sh`, `kosu_v2_devam.sh`, `tohumlar.sh` (v0), `tohumlar_v1.sh`: koşu betikleri. v3 eğitimi `../egit_gpu_v3.py` ve `../egitim/v3/` içinde. Ana kod modeli (235M, `../kod_ana/egit/egit_kod_ana.py`): `kos_kod_235m.sh` (kod-v1, sonuç `../egitim/kod_235m/sonuc_spark_1234/`), `kos_kod_v2_235m.sh` (kod-v2, 76.294 adım); `oto_devam.sh`, `oto_devam_v2.sh`: koşu düşerse bellek ≥ 35 GB olunca sürdüren bekçiler, `oto_devam_v2_bekle.sh` v2 bekçisini tam koşu başlayınca açar. |
| `hazirlik/` | `indir_v2.sh`, `vikipedi_indir_spark.py` (Spark'taki adı `vikipedi_indir.py`; kökteki dosyadan farkı, Wikimedia'nın Python'un varsayılan User-Agent'ını reddetmesine karşı başlık eklemesi), `indir_v3.sh`, `zstd_shim_zstd` (Spark'taki yolu `zstd_shim/zstd`; `indir_v3.sh` için paket kurmadan `zstd -dc`), `kur_ve_test.sh` (ortam kurulumu ve v0 sınaması), `dokum_kontrol.sh` (dökümler hâlâ indirilebilir mi). |
| `olcum/` | `sabit_dogrulama_spark.py` (v0), `sabit_v1_spark.py`, `hiz_testi.py`. v2 ölçümü `../sonuclar/makale_kosulari/sabit_v2.py`. |
| `v1_akis/` | v1 veri hattının akışlı eşdeğeri ve depo kurulumu (`akisli_hat.py`, `calistir.sh`, `depo_kur.sh`). |
| `sft/` | `kos_vikipedi.sh`, `kos_sozluk.sh`: tam havuzların üretimi (betikler `../veri_seti/sft_*.py`). |
| `yedek/`, `musaitlik/` | Ağırlık yedeği ve makine müsaitlik ölçümü (veri üretmez). |
