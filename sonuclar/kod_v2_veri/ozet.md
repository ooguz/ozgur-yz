# kod-v2 verisi (235M kod modeli, ~10 milyar token), Z240, 6 Aralık 2026

Hat: `kod_ana/veri/hat_kod_v2.sh` → `kod_ana/veri/kod_v2.py` (dogrula, kodla, sha, bitir). Servis `odak-is@kodv2veri`, nice 19, ionice idle, MemoryMax 20G, 3 işçi. Çıktı `~/odak/kod_v2_veri/` (.bin dosyaları repoda yok).

- **Süre:** 17:35 → 22:12, toplam 4 sa 37 dk.
  - dogrula 4 dk
  - kodla 2 sa 16 dk
  - sha (ikinci geçiş, dosya yazmadan) 2 sa 16 dk
  - bitir 2 dk
- **Toplam:** 9.962.094.022 eğitim token'ı (hedef 10,0 milyar ±%1). `train.bin` sha256 `0a7c4a8c055be5a78bed56c637c55ae5f3b6e5d6ba040988d38037daafdaffd2`, 19.924.188.044 bayt.
- **Determinizm:** İki geçişin train ve 4 yeni val sha256'sı aynı.
- **Manifest:** `manifest.json` `f14d04e2…`, `SHA256SUMS` `1c734c6f…`.
- **Tokenizer:** kod-v1 32k BPE (merges `61406c44…`), yeni BPE yok.
- **Biçim:** kod-v1 ile aynı. Kod ve Debian: `<|file_sep|>` yol, metin, `<|endoftext|>`. Metin kaynakları: metin, `<|endoftext|>`. FIM eğitimde uygulanır.
- **Örnekleme:** Tohum 20261206, belge düzeyinde: blake2b(sha256(kanonik metin)).

| Kategori | Token | Pay |
|---|---|---|
| v4 paketleri | 5.992.385.074 | %60,15 |
| Debian (havuz + ek) | 1.981.076.933 | %19,89 |
| AFP/mathlib4/Metamath | 305.121.875 | %3,06 |
| Türkçe + paralel | 567.034.229 | %5,69 |
| İngilizce | 1.116.475.911 | %11,21 |

| Kaynak | Token | Pay | Tekrar |
|---|---|---|---|
| v4 crates (örnek) | 1.236.046.390 | %12,41 | ×1 |
| v4 crates_kurtarma (örnek) | 771.746.969 | %7,75 | ×1 |
| v4 pypi (tamamı) | 1.615.545.101 | %16,22 | ×1 |
| v4 tsgit (tamamı) | 1.610.205.138 | %16,16 | ×1 |
| v4 php (tamamı) | 758.841.476 | %7,62 | ×1 |
| Debian copyleft olmayan havuz (örnek) | 1.940.475.915 | %19,48 | ×1 |
| Debian düzeltme eki (ana) | 40.601.018 | %0,41 | ×1 |
| AFP (LGPL'siz) | 190.764.666 | %1,91 | ×2 |
| mathlib4 | 66.229.290 | %0,66 | ×2 |
| Metamath | 48.127.919 | %0,48 | ×2 |
| Türkçe: Vikimedia + ParlaMint | 399.884.237 | %4,01 | ×1 |
| Türkçe: mevzuat + RG + Common Voice | 139.988.801 | %1,41 | ×1 |
| Paralel: OPUS en-tr | 27.161.191 | %0,27 | ×1 |
| İngilizce: Vikimedia + LibreTexts + OpenStax (örnek) | 785.153.275 | %7,88 | ×1 |
| İngilizce: Gutenberg + Standard Ebooks (örnek) | 331.322.636 | %3,33 | ×1 |
| **Toplam** | **9.962.094.022** | %100 | |

## Doğrulama kümeleri
- **kod-v1'den bayt bayt kopya** (sha256'lar aynı, `cmp` ile de denetlendi): `val_debian.bin`, `val_kod.bin`, `val_tr.bin`, `val_en.bin`. kod-v1 kaynaklarında v3 val kuralına düşen her belge eğitimden dışlandı:
  - Debian 9.662
  - Türkçe 20.856
  - İngilizce 13.507
  - kod 194
  - Debian ekine de aynı kural uygulandı.
- **Yeni, v4 paketlerinden belge düzeyinde** (blake2b, ayrı anahtar), eğitimden dışlanmış:

| Dosya | Token | Belge | sha256 |
|---|---|---|---|
| `val_rust.bin` | 5.055.017 | 1.733 | `3eab7a20…` |
| `val_python.bin` | 4.964.532 | 1.871 | `1cc0d993…` |
| `val_ts.bin` | 5.014.971 | 3.160 | `1cef3e19…` |
| `val_php.bin` | 5.557.321 | 4.561 | `1bbff16c…` |

## Dışlananlar ve kararlar
- **Copyleft:**
  - Ayrım listesinde (`v3-debian`) copyleft olan Debian satırı: 0 (copyleft olmayan lisans süzgecinden geçenler arasında yok).
  - Debian ekinin birleşik lisanslı 1.086 dosyası dışarıda; ekin 753 dosyası kod-v1 kod süzgecine takıldı.
  - AFP'nin 253 LGPL-2.1 belgesi `afp_copyleft_egitimde.tsv` sha256'larıyla dışarıda.
  - v4'ten yalnız ana küme alındı.
- **Birebir tekrar (eğitimde bir kez):** Debian 560, v4 13.003, Türkçe 113, İngilizce 23, kod 3.
- **Oranlar:** Debian 0,2923, İngilizce 0,0799, crates 0,5444. kod-v1'in ölçülmüş token sayılarından ve v4 sayımından (`sonuclar/v4_kod_sayim`) hesaplandı.
- **Karar 1, crates hedefi ~1,8 yerine ~2,0 milyar (gerçekleşen 2,01):** pypi, tsgit ve php'nin tamamı 3,98 milyar. crates 1,8 milyar olsaydı v4 5,8, toplam ~9,8 milyar olurdu ve 10,0 ±%1 hedefinin altında kalırdı.
- **Karar 2, yazılım belgeleri dışarıda:** kod-v1'in "belge" kategorisi (v2 cpython, postgres, rust-book, golang, MDN, PHP belgeleri, python-docs-tr, Laravel) karışım listesinde olmadığı için alınmadı. İspanyolca ve Lehçe gibi diğer diller de alınmadı.
- **Türkçe:** 0,567 milyar, hedef ~0,6. kod-v1'deki tr + paralel 0,592 milyardı. Fark: kod-v1'de val dosyasının sınırı (20M token) yüzünden val_mi belgeleri tr'de sayılmıştı, burada eğitimden dışlandı. Ayrıca v2 belgelerinin tekrarı.

## Config
`kod_ana/egit/config_kod_v2_235m.json`: 70f1360'taki `config_kod_235m.json` ile aynı, yalnız `steps` 38.150 → 76.294 (76.294 × 8 × 8 × 2.048 = 10,0 milyar token). Koşturulmadı.

## Yükleme (GitHub özel ön sürüm `kod-v2`, 6 Aralık 2026)
Betik `kod_ana/yukle_v2.sh`, servis `odak-is@kodv2yukle`, nice 19, ionice idle. Yükleme kopyası `~/odak/kod_v2_yukleme/`.

- **Paketleme:** belirlenimci tar (ad sıralı, mtime 2026-12-06, sahip 0), sonra `zstd -6 -T2`, sonra `split -b 1900M`. 3 dk.
- **İçerik:**
  - `kod-v2/train.bin`
  - `kod-v2/val_{debian,en,kod,php,python,rust,tr,ts}.bin`
  - `kod-v2/manifest.json`
  - `kod-v2/SHA256SUMS`
  - `kod-v2/config_kod_v2_235m.json`
  Her dosyanın sha256'sı `yukleme_SHA256SUMS`'ta.
- **Yükleme:** 22:22–22:46. Geri indirme doğrulaması 22:55'te bitti.
- **TAM_SHA256** (birleşik `kod-v2.tar.zst`): `c00c4ceb0380b4b187b00f0aeb5e873404ab0a07411815ca84e47a5a822e1508`

| Parça | Bayt | sha256 | GitHub'dan geri indirme |
|---|---|---|---|
| `kod-v2.tar.zst.part-00` | 1.992.294.400 | `7174ce3a2ec01b1fe5cec094887f940346fc17867862f500838fe79cd4844239` | aynı |
| `kod-v2.tar.zst.part-01` | 1.992.294.400 | `2184f5e9f543e40f423adb87d05393c6ef85bee5cfacc69a2b284ed05ce99d8f` | aynı |
| `kod-v2.tar.zst.part-02` | 1.992.294.400 | `b9f40ef56d2233b91b87ddaec234cddbdeac1df4f9b88298321a35a8647a8f52` | aynı |
| `kod-v2.tar.zst.part-03` | 843.011.779 | `3e318ce6c76fb6d6123b4c0adf9d113adbe3aabc9b2a8403d872e0ab2f1c0e87` | aynı |
| **Toplam** | **6.819.894.979** (6,82 GB) | | |

Sürümde ayrıca `SHA256SUMS` (`fe853738…`) ve `TAM_SHA256.txt` var. İkisinin de geri indirilen sha256'sı aynı.

Birleştirme: `cat kod-v2.tar.zst.part-* | zstd -dc | tar -x`
