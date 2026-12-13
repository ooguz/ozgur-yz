# Planlayıcı: istek + metin → sunum ana hattı (veri v1, 2 Aralık 2026)

`istekten_sunum` zincirinin 1. aşamasını Qwen yerine kendi modelimize (v3 218M) yaptırmak için SFT verisi.
Görev **çıkarımsal**: ana hattaki her madde, kullanıcının verdiği metinde birebir geçen bir cümledir. Model
içerik uydurmaz, metinden seçer ve isteğe göre düzenler. Hiçbir metin bir dil modeliyle yazılmadı.

## Biçim

```
### İstek:
Bu metni sunuma çevir. Slaytlarda 3 maddeden fazlası olmasın. Toplam 4 slayt olsun.
### Metin:
<kullanıcının metni>
### Ana hat:
---
baslik: …
---
# Bölüm
## Slayt
- metinden birebir cümle
### Son
```

v3'ün 16k BPE'sinde özel token olmadığından belge sonu `### Son` satırıyla öğretilir. Kayıp yalnız ana hat + `### Son` üzerinde.

## İstekte öğretilen talimatlar (hedef her zaman birebir uyar)

| Talimat | Örnek sayısı (eğitim+doğrulama+test) |
|---|---:|
| Slayt sayısı ("Toplam 4 slayt olsun") | 24.492 |
| Slayt başına madde sınırı (2 ya da 3) | 10.324 |
| Numaralı maddeler | 5.247 |
| Başlık verme ("Sunumun adı … olsun") | 5.173 |
| Bölüm kullanma | 4.314 |
| İlk cümleyi tanım kutusunda ver | 3.810 |

Ayrıca: metinde bölüm başlıkları %60 görünür (görünmezse model slayt adını kendi koyar), başlık %40 metnin ilk satırında.
Kronoloji, liste ve tarih sayfaları ile silinen şablonlardan artık kalmış cümleler ("denir., ve …") dışarıda.

## Kaynak ve sayılar

- trwiki 20251229 onda biri (`trwiki_10b.jsonl.gz`, sunum verisiyle aynı döküm; 65.758 madde), CC BY-SA 4.0.
- Sayfa başına 3 varyant (farklı tohum: farklı istek ve kesit). Bölme sayfaya göre: test %2,5 (398), doğrulama %1,5 (227, sayfa başına 1), eğitim 34.197.
- v3 BPE (`e9ddd10d…`) ile: eğitim 34.189 örnek (8'i 2048 tokenı aştı), 24,7M token, 7,9M hedef token. Örnek başına ~720 token.
- İki bağımsız üretim bayt bayt aynı (jsonl'ler ve BPE kodlu .bin'ler). SHA256'lar `veri_v1/SHA256SUMS` ve `veri_v1/ozet.json`.
- Referans çıktılar `planlayici_olc.py` ölçütlerinin hepsinde %100.

## Dosyalar

| Dosya | İş |
|---|---|
| `planlayici_veri.py` | Viki maddesi → (istek, metin, hedef); `--kaynak trwiki:1000:… --test-binde 25 --dogrulama-binde 15` |
| `planlayici_olc.py` | İstem biçimi (`istem`, `SON`) ve ölçütler: ayrışma, kaynakta geçme (uydurma), slayt/madde/numara/tanım/bölüm uyumu, başlık, madde F1 |
| `planlayici_kodla.py` | v3 BPE ile egit_sft biçimine kodlar (.bin, .maske.bin, .ofset.bin) |
| `planlayici_uret.py` | Açgözlü üretim (KV önbelleksiz, `### Son`'da durur); test kümesi ya da tek istek (`--istek`, `--metin`) |
| `colab_planlayici.py` | Colab'da tek komut: indir + sha256, kısa koşu ×2 (bit aynı), 2 devir eğitim, test üretimi (ilk 20'si ×2), ölçüm ve kapı |
| `config_planlayici.json` | v3 218M, adım başına 16 örnek, LR 5e-5 → 5e-6, ısınma 100, 2 devir |
| `planlayici_colab.ipynb` | Colab defteri (betikler gömülü, sha256 denetimli; `GH_TOKEN` secret'ı) |
| `yukle_planlayici.sh` | Z240'ta: betikleri repoya ekler, paketi özel ön sürüm `planlayici-veri-v1`'e yükler |
| `paket/` | `planlayici-veri-v1.tar.gz` (deterministik tar; veri, sohbet biçiminde kodlu .bin'ler, v3 BPE, BENIOKU) + SHA256SUMS |
| `veri_v1/` | egitim.jsonl.gz, dogrulama.jsonl, test.jsonl, ozet.json, SHA256SUMS (`bpe_manifest.json` eski `###` biçimi, kullanılmıyor) |

## Eğitim (hazır, koşulmadı)

Paket `planlayici-veri-v1.tar.gz` sha256 `aa2c3b0fb81e766f0dda74a9cfff49a080acc95296cb9fa4fd17a33e74729678` (23.406.073 bayt, iki üretim aynı).
Eğitim biçimi `sohbet.py` şablonu: `[10] [2] istek + "Metin:" + metin [3] ana hat [4]`; kayıp yalnız ana hat + [4] üzerinde
(eski `### Son` satırı yerine sohbet şablonunun bitiş tokenı). Kodlu eğitim: 34.189 örnek, 24.190.462 token.

Akış: Z240'ta `yukle_planlayici.sh` (Özcan'ın onayıyla) → Colab'da `planlayici_colab.ipynb`, L4 ya da A100, *Tümünü çalıştır*.
CPU'da küçük bir modelle uçtan uca denendi (kısa koşu ×2 bit aynı, üretim ×2 aynı, sonuc.json yazıldı).
Kapı, test 398'de: ayrışma ≥%98, kaynakta geçme ≥%95, slayt sayısı uyumu ≥%90. Aynı testte Qwen3 8B (JSON şemalı) karşılaştırma için ölçülecek.

## v2 (5 Aralık 2026)

Deneme setinde (zincir/deneme_2026-12-04) görülen üç hata eğitim verisinden geliyordu: 170 karakterden uzun cümleler hiç madde
olmuyordu (giriş slaydı atlanıp slayt eksik kalıyordu), tanım kutusu yalnız ilk slaytta ≥2 madde varsa isteniyordu, istenen slayt
sayısı hiçbir zaman kaynaktaki bölüm sayısını aşmıyordu. `planlayici_veri.py --surum 2` bunları düzeltir (260 karakter, tek maddeli
tanım, "tam N" için "(devam)" slaytları, başlıksız not kipi); `--surum 1` v1 verisini bayt bayt yeniden üretir.

- Veri: `veri_v2/` (BENIOKU.md, SHA256SUMS), paket `paket_v2/planlayici-veri-v2.tar.gz` sha256 `10e375f88bef21d71ce64602e570405c522783db5f9480af0146c212f95a5559`
  (25.907.483 bayt; üretim, kodlama ve paket ×2 bayt bayt aynı). `paketle.py` deterministik tar.
- Eğitim: `planlayici_colab_v2.ipynb` (`colab_planlayici.py --veri-adi planlayici-veri-v2`), v1 ile aynı taban ve ayar. v2 testi (435)
  ve v1 testi (398) ölçülür; kapı v2 testinde. Defter `defter_yap_v2.py` ile üretilir.
- Yükleme: `yukle_planlayici_v2.sh` (Z240; betikleri repoya ekler, paketi özel ön sürüm `planlayici-veri-v2`'ye yükler).
