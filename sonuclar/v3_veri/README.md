# v3 veri hazırlığı (Z240, 9 Kasım 2026)

Hat: `veri_seti/hat_v3.sh` → `veri_seti/v3_hazirla.py` (dogrula, debian, hazirla, kodla, bitir), `odak-is@v3veri`, nice 19, ionice -c3, MemoryMax=20G. Çıktı `~/odak/veri_v3_hazir/` (.bin dosyaları repoda yok; sha256'ları `SHA256SUMS` ve manifestte).

Girdiler (salt okunur, sha256'lar `girdi_dogrulama.json`): v2 birleşik metin (41 kaynak, v2_veri_manifest ile aynı), v3 havuzu `tekil_v3/son` (10 kaynak), Debian `tekil_son` (40 parça).

| | Değer |
|---|---|
| Debian copyleft olmayan dosya | 3.600.324 / 7.880.669 (28,9 GB); elenen 4.280.345, 1.149 lisans ifadesi |
| Türkçe .po | 1.185; copyleft olmayan 39, elenen 1.146; örnekte 7 |
| Debian örneği | 653.623 belge, 5,24 GB; v2+v3'e karşı birebir atılan 461; tohum 20261109 |
| Eğitim baytı (Türkçe ×5) | 71,54 GB |
| train.bin | 20.942.697.855 token, `ea227782…` |
| Token payları | en %66,29, tr %14,61, kod %10,80 (Debian %9,87), diğer %8,13, paralel %0,17 |
| BPE 16k | iki koşu aynı, merges `0fcf5170…` (`bpe16k_v3/`) |
| Manifest | `v3_veri_bpe16k_manifest.json` `b28a6f13…` |

İlk deneme (`deneme1_bayt_0085/`): Debian bayt payı 0,085 ile token payı %11,25 çıktı (Debian 2,53 bayt/token, diğerleri 3,40); bayt payı 0,0737'ye indirildi, aynı anahtar sırasıyla önek alt kümesi.

Kararlar: OPUS en-tr "paralel" ×1; Debian (tr.po dahil) "kod" ×1; Gutenberg'in İngilizce dışı dilleri "diğer". Doğrulama belge düzeyinde blake2b(belge, anahtar=20261109) < %1. Sabit pencereler tohum 20261109: egitim_ici 512, son_tr/son_en/son_kod 8.192.
