# v4 paket kodu ve Debian düzeltme eki: sayım (Z240, 5 Aralık 2026)

Salt okunur. `sayim.py`, systemd kapsamında çalıştı: nice 19, ionice idle, MemoryMax 20G, 3 işçi. Süre 81 dk (20:22–21:44). Ayrıntı: `sayim.tsv` (eko × küme × dil) ve `ozet.json`.

- **Girdi:** `paket/son/manifest.json` sha256 `dd2caeb1…305d8` doğrulandı. Manifestteki 20 dosyanın ve ek manifestindeki 2 dosyanın sha256'sı tutuyor.
- **Tokenizer:** kod-v1 BPE 32k, merges `61406c44…`; FIM ve `<|file_sep|>`/`<|endoftext|>` dahil.
  - "token" = belge metninin token'ı.
  - "biçimli" = kod-v1 belge biçimiyle (`<|file_sep|>` + yol satırı + metin + `<|endoftext|>`).

| eko.küme | belge | bayt | token | biçimli token | bayt/token |
|---|---|---|---|---|---|
| crates.ana | 838.905 | 8.075.702.443 | 2.255.283.190 | 2.267.114.709 | 3,58 |
| crates.copyleft | 88.069 | 822.652.116 | 215.788.391 | 217.178.723 | 3,81 |
| crates_kurtarma.ana | 487.031 | 5.248.208.496 | 1.404.559.039 | 1.412.035.954 | 3,74 |
| crates_kurtarma.copyleft | 55.070 | 489.502.791 | 139.796.461 | 140.704.604 | 3,50 |
| pypi.ana | 644.123 | 6.095.878.740 | 1.616.042.677 | 1.628.649.346 | 3,77 |
| pypi.copyleft | 81.781 | 812.515.000 | 241.190.020 | 243.116.659 | 3,37 |
| tsgit.ana | 940.540 | 5.444.123.800 | 1.591.914.190 | 1.615.323.390 | 3,42 |
| tsgit.copyleft | 19.395 | 128.129.429 | 34.331.423 | 34.808.815 | 3,73 |
| php.ana | 662.767 | 2.652.538.299 | 752.379.346 | 767.770.423 | 3,53 |
| php.copyleft | 87.605 | 471.029.327 | 130.005.386 | 132.072.526 | 3,62 |
| **v4 paket, ana** | **3.573.366** | **27.516.451.778** | **7.620.178.442** | | 3,61 |
| **v4 paket, copyleft** | **331.920** | **2.723.828.663** | **761.111.681** | | 3,58 |
| debian_ek.ana | 12.531 | 139.435.285 | 68.960.558 | 69.200.384 | 2,02 |
| debian_ek.copyleft | 1.086 | 31.216.287 | 9.856.614 | 9.875.759 | 3,17 |

**Dile göre (v4 paket, ana küme; token):**

| Dil | Token |
|---|---|
| rust | 3,39 milyar |
| python | 1,43 milyar |
| typescript | 1,14 milyar |
| belge | 0,90 milyar |
| php | 0,66 milyar |
| javascript | 0,10 milyar |

Copyleft kümesinde rust 0,32 milyar, python 0,20 milyar, php 0,12 milyar, belge 0,09 milyar token.

## Debian düzeltme eki
- 13.617 dosyanın kümesi ayrım listesinden (`v3-debian_ek`) satır numarasıyla alındı. sha256 uyuşmazlığı 0.
- **Ana küme:** CC0-1.0 8.773, CC0 2.942, X11 493, CC0-1.0-Universal 177, "BSD-3-clause and CC0" 68, bzip2 20 dosya.
- **Copyleft küme (1.086 dosya):** Bunlar lisansında copyleft olmayan bir parça olduğu için alınmış, ama başka bir parçası copyleft olan dosyalar. Lisansları:
  - "LGPL-2+ and LGPL-2.1+ and FSFULLR and CC0-1.0": 769
  - "LGPL-2+ and LGPL-2.1+ and CC0-1.0": 221
  - "X11 and GPL-2+": 95
  - "GPL-2.0+ AND bzip2-1.0.6": 1
  - Ayrım kuralına göre AND'in en kısıtlayıcı parçası geçerli olduğundan bu dosyalar copyleft olmayan modelin eğitimine girmemeli.
- Debian ekinde bayt/token 2,02. Bu dosyalar büyük ölçüde appdata XML ve benzeri olduğu için çok düşük.

## kod-v1 karışımında copyleft Debian denetimi
- `kod_ana_veri/debian_paketler.tsv` kod-v1'e giren 1.353.029 Debian dosyasının lisans ifadelerini içeriyor (eğitim 1.339.609 + doğrulama 13.420). Bu ifadeler ayrımın `lisans_sinif.py`'siyle sınıflandı. Sonuç: **copyleft 0**.
- Satır ve sha256 düzeyindeki denetim de 0 bulmuştu (`sonuclar/copyleft_etki/`, 0c50f04).
- kod-v1'deki tek copyleft içerik AFP'nin LGPL-2.1 kısmı: 253 belge, eğitim token'larının ≈%0,13'ü.
