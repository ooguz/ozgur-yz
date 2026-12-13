# Planlayıcı: istek + metin → sunum ana hattı (veri v2, 5 Aralık 2026)

v1 ile aynı görev ve aynı kaynak (trwiki 20251229 onda biri, CC BY-SA 4.0); her madde kullanıcının metninde birebir geçen
bir cümledir, hiçbir metin dil modeliyle yazılmadı. Biçim `sohbet.py` şablonu: `[10] [2] istek + "Metin:" + metin [3] ana hat [4]`,
kayıp yalnız ana hat + [4] üzerinde.

## v1'den farkı (4 Aralık deneme setinde görülen üç hata için)

| Hata (v1) | Neden (v1 verisi) | v2 |
|---|---|---|
| "3 slayt" istenince 2 slayt (Laparoskopi) | 170 karakterden uzun cümleler hiç madde olmuyordu; uzun giriş cümlesi olan slayt atlanıyordu | üst sınır 260 karakter |
| Tanım kutusu istendi, verilmedi (Babil) | Kutu yalnız ilk slaytta ≥2 madde varsa isteniyordu | tek madde yeter |
| Başlıksız notta 3 yerine 1 slayt | İstenen slayt sayısı kaynaktaki bölümden fazla olmuyordu; başlıksız tek paragraf yoktu | "tam N" istenip bölüm yetmezse "(devam)" slaytları; başlıksız not kipi (tek paragraf → 2-4 slayt) |

"En fazla N" eskisi gibi üst sınırdır; "tam N", "N slaytlık", "toplam N" kesin sayıdır.

## Talimatlar (eğitim+doğrulama+test)

| Talimat | Örnek |
|---|---:|
| Slayt sayısı | 21.691 |
| ...bunlardan kaynakta yetmeyip "(devam)" ile tamamlanan | 3.246 |
| Başlıksız not kipi | 3.974 |
| Slayt başına madde sınırı | 10.471 |
| Tanım kutusu | 6.243 |
| Numaralı maddeler | 5.012 |
| Başlık verme | 4.096 |
| Bölüm kullanma | 3.257 |

## Sayılar

- Eğitim 30.434, doğrulama 245, test 435 (bölme sayfaya göre, v1 ile aynı tohumlar; v2 testi v1 testinin sayfalarıyla aynı değil).
- v3 BPE (`e9ddd10d…`): eğitim 30.414 örnek (20 örnek 2048 tokenı aştı), 23.706.333 token, 9.015.508 hedef token.
- `veri/test_v1.jsonl`: v1 test kümesi (398), karşılaştırma için; v2 modeli onunla da ölçülür.
- İki bağımsız üretim bayt bayt aynı (jsonl ve .bin). Aynı betik `--surum 1` ile v1 verisini bayt bayt yeniden üretir.
- Referans çıktılar `planlayici_olc.py` ölçütlerinin hepsinde %100 (test ve doğrulama).

Üretim: `python3 planlayici_veri.py --kaynak trwiki:1000:trwiki_10b.jsonl.gz --cikti veri --test-binde 25 --dogrulama-binde 15 --surum 2`
