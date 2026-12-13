# Talimat verisi (SFT), yol 2: Vikipedi ve Vikisözlük'ten şablonla üretim (pilot, 23 Kasım 2026)

**Betik:** `veri_seti/sft_sablon.py`.
- **Girdi:** Türkçe Vikipedi cirrussearch içerik dökümü. Kullanılan alanlar: başlık, sayfa kimliği, revizyon, giriş metni, kategoriler.
- **Çıktı:** Talimat–cevap örnekleri (JSONL) ve `manifest.json`.
- **Belirlenimcilik:** Madde seçimi `crc32(başlık)` ile, kalıp seçimi tohumlu (20261123) yapılır. Sınamada iki tur bayt bayt aynı çıktı verdi.

**Şema:** talimat, cevap, kategori, kalip, kaynak_url (revizyonlu `oldid` adresi), kaynak_baslik, kaynak_revizyon, lisans (CC BY-SA 4.0), yontem = "sablon".

**15 kalıp, 4 tür:**

| Tür | Kalıp | Örnek | Cevap |
|---|---|---|---|
| tanim_kisi | 4 | "X kimdir?" | Giriş paragrafının ilk 1–2 cümlesi |
| tanim | 5 | "X nedir?", "X için kısa bir ansiklopedi tanımı yaz." | Giriş paragrafının ilk 1–2 cümlesi |
| yer | 2 | "X nerededir?" | İlk cümle |
| ozet | 4 | Giriş paragrafı verilir, tek cümlelik özet istenir | Paragrafın ilk cümlesi |

`ozet` türü çıkarımsal: Vikipedi'nin giriş cümlesi maddenin tanımıdır ve iyi bir özet sayılır. Ama gerçek bir özet değildir. Bu tür, yol 1'deki (elle yazılan) örneklerle dengelenmeli.

**Elenenler:**
- Ad alanı 0 dışındaki sayfalar, anlam ayrımı ve liste sayfaları.
- İlk cümlesi 6 sözcükten kısa ya da başlığı içermeyen maddeler; 70 sözcükten uzun cevaplar.
- v1 doğrulama tarafındaki maddeler (`crc32(satır) < 0,01·2^32`). Değerlendirme takımının `sonraki_cumle` maddeleri buradan gelir. Satır biçimi `veri_v1/tekil/trwiki.txt` ile birebir aynı olduğu sınandı.
- Değerlendirme verileriyle 8 sözcüklük ortak dizi içeren örnekler: Belebele tur/eng, XCOPA-tr test/val, değerlendirme takımı v0.2 ve v0.3 maddeleri. Filtrenin çalıştığı sınandı: bir Belebele pasajı yakalandı.

## Sınama (Spark, dökümün yalnız ilk 40 MB'ı)

- **Girdi:** `trwiki-20251229-cirrussearch-content.json.gz` dosyasının ilk 41.943.040 baytı (HTTP Range ile; yarım dosya). 3.044 madde.
- **Elenen:** 30'u (%1) v1 doğrulama tarafı.
- **Çıktı:** 2.476 örnek: tanim 1.733, tanim_kisi 215, ozet 466, yer 62. Değerlendirme verileriyle çakışma 0.
- **İnceleme kesiti:** 100 örnek, `ornek_100.jsonl`.
- **Manifest:** `manifest_sinama.json`.

## Asıl üretim (Z240'ta yapılacak)

```sh
python veri_seti/sft_sablon.py --wiki trwiki-20251229-cirrussearch-content.json.gz --cikti sft_sablon/ --hedef 4000 --oran 0.01 \
  --sozluk trwiktionary-20251229-cirrussearch-content.json.gz --hedef-sozluk 1500 --oran-sozluk 0.05 \
  --degerlendirme degerlendirme/maddeler/*.jsonl degerlendirme/maddeler_v03/*.jsonl <belebele tur/eng> <xcopa test/val.tr>
```

- **Döküm:** Tam döküm 2,1 GB (`dumps.wikimedia.org/other/cirrussearch/20251229/`). v1/v2 verisi aynı dökümden üretildi (ham/kaynak.json, sha256 `1a109a5c…`).
- **`--oran 0.01`:** Örnekler dökümün tamamına yayılır; yaklaşık 6.500 aday maddeden 4.000 örnek beklenir.

## Vikisözlük (kelime anlamı, eş ve zıt anlam)

- **Girdi:** `trwiktionary-20251229-cirrussearch-content.json.gz`, 110.547.360 bayt, sha256 `749fd8d4834eaf275a16bf023e663ffc35798592d30cb8d9ed583c9262b349ba`, CC BY-SA 4.0. Özcan'ın onayıyla tamamı indirildi.
- **Ayrıştırma:** Vikimetnin (`source_text`) yalnız `==Türkçe==` bölümünden yapılır.
  - **Tanımlar:** `#` satırları, en çok 3 tane. Tür başlığı eklenir (ad, eylem, sıfat…), etiketler korunur: `{{t|…}}` → "(hukuk)" gibi.
  - **Eş ve zıt anlamlılar:** "Eş anlamlılar" ve "Zıt anlamlılar" bölümlerindeki bağlantılardan alınır.
- **8 kalıp:**

| Tür | Kalıp | Örnek |
|---|---|---|
| sozluk_anlam | 4 | "X kelimesi ne demek?" |
| sozluk_es | 2 | "X kelimesinin eş anlamlıları nelerdir?" |
| sozluk_zit | 2 | "X kelimesinin zıt anlamlısı nedir?" |

- **Elenenler:**
  - Tek sözcüklük, küçük harfli Türkçe başlık olmayanlar.
  - v1 doğrulama tarafı. Değerlendirme takımının `sozluk_bosluk` maddelerinin kaynağı burası; satır biçiminin `veri_v1/tekil/trwiktionary.txt` ile aynı olduğu sınandı.
  - Çekimli biçim maddeleri ("çalışmak eyleminin bildirme kipi gelecek zaman 3. teklik şahıs olumlu çekimi" gibi). Bunlar ilk denemede `sozluk_bosluk_tr` ile 8 sözcüklük kalıp çakışmalarının (910 örnek) tamamını oluşturuyordu. Sözlük anlamı da taşımadıkları için elendiler; sonrasında çakışma 0.
- **Sınama** (`--oran-sozluk 0.05 --hedef-sozluk 1500`):
  - 228.284 madde okundu, 11.414 aday; **1.500 örnek** üretildi.
  - Dağılım: sozluk_anlam 1.456, sozluk_es 31, sozluk_zit 13. Eş ve zıt anlam bölümü olan madde az.
  - İki tur bayt bayt aynı.
- **Örnekler:**
  - "sirkat" ne anlama gelir? → "sirkat" (ad): (hukuk) çalma, hırsızlık.
  - Sözlükte kelik nasıl tanımlanır? → 1. (ad) Eski ayakkabı 2. (ad) kulübe: toprak döşemeli, taş duvarlı, eğik düzey çatılı, tek odalı yayla evi

## Toplam sınama çıktısı

- **Örnekler:** 3.976 (Vikipedi 2.476 + Vikisözlük 1.500). Değerlendirme verileriyle çakışma 0.
- **Çıktı sha256:** `d92e539b…`.
- **İnceleme kesiti:** `ornek_100.jsonl` (70 Vikipedi + 30 Vikisözlük).
- **Manifest:** `manifest_sinama.json`.
- **Asıl üretim:** Z240'ta, tam Vikipedi dökümüyle: yukarıdaki komuta `--sozluk trwiktionary-20251229-cirrussearch-content.json.gz` eklenir.
