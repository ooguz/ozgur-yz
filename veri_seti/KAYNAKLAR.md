# Daha geniş veri seti için aday kaynaklar

Durum: **taslak liste** (10 Ekim 2026). Hiçbir kaynak henüz indirilmedi. Lisans notları ilk bakış içindir; her kaynak eklenmeden önce lisansı ve kullanım koşulları birincil kaynaktan tekrar doğrulanmalı.

## İlkeler

1. **Belge düzeyinde köken:** her belge için kaynak URL'si, döküm tarihi, lisans ve sha256 manifest'e yazılır (v0'daki `kaynak.json` / `manifest.json` yaklaşımının genişletilmişi).
2. **Lisans katmanları:** her belge bir katmana atanır; model sürümleri hangi katmanlarla eğitildiğini açıkça belirtir.
   - **A: kamu malı / CC0:** hiçbir koşul yok.
   - **B: copyleft olmayan, atıf gerektiren:** CC BY, Expat (MIT), Apache-2.0, BSD, ISC. Atıf listesi (NOTICE) üretilmeli.
   - **C: aynı lisansla paylaşım (share-alike):** CC BY-SA, GFDL, ODbL. Ağırlıkların ve çıktıların bu koşulla ilişkisi hukuken net değil; ayrı işaretlenmeli.
   - **Dışarıda:** NC (ticari olmayan), ND (türev yasak), lisansı belirsiz ya da yalnızca "erişilebilir" içerik (ör. genel web taraması).
3. **Tekrarlanabilir indirme:** yalnızca tarihli, sabit dökümler; her dökümün sha256'sı kayda geçer. Canlı API'lerden "o anki" veri çekilmez.
4. **Deterministik işleme:** filtreleme, tekilleştirme ve bölme v0'daki gibi içeriğin özetine bağlı olmalı; rastgelelik yok.

## Ansiklopedik ve sözlük (Wikimedia)

| Kaynak | Dil | Lisans | Katman | Not |
|---|---|---|---|---|
| Wikipedia (cirrussearch dökümü) | tr, en, ve diğerleri (az, ku, ...) | CC BY-SA 4.0 (+GFDL) | C | v0'da tr kullanıldı; en ~20+ GB sıkıştırılmış |
| Vikikaynak / Wikisource | tr, en, osmanlıca (ota) | Çoğu kamu malı; sayfa bazında değişir | A/C | Telif sona ermiş klasik metinler; sayfa şablonlarından lisans okunmalı |
| Vikisözlük / Wiktionary | tr, en | CC BY-SA 4.0 | C | Kaikki.org (wiktextract) yapılandırılmış JSON çıkarımı da aynı lisansla |
| Vikikitap / Wikibooks | tr, en | CC BY-SA 4.0 | C | Ders kitabı tarzı metin |
| Vikisöz / Wikiquote, Vikigezgin / Wikivoyage | tr, en | CC BY-SA | C | Küçük ama çeşitli |
| Wikinews | en, tr | CC BY 2.5 / 4.0 (dönemine göre) | B | Haber dili için nadir özgür kaynak |
| Wikidata | çok dilli | CC0 | A | Metinden çok yapı; açıklama/etiketlerden cümle üretimi düşünülebilir |

## Kitaplar ve edebiyat

| Kaynak | Lisans | Katman | Not |
|---|---|---|---|
| Project Gutenberg | ABD'de kamu malı | A* | PG lisans başlık/sonları ve "Project Gutenberg" markası metinden çıkarılmalı. *Türkiye'de telif süresi (yazarın ölümünden +70 yıl) ayrıca kontrol edilmeli |
| Standard Ebooks | Metinler kamu malı, düzenlemeler CC0 | A | Gutenberg'in temizlenmiş, düzeltilmiş alt kümesi |
| Vikikaynak'taki Türkçe klasikler | Kamu malı | A | Türkçe edebiyat için en temiz kaynak |
| Internet Archive kamu malı koleksiyonları | Öğe bazında | A? | Lisans meta verisi güvenilmez; ancak tek tek doğrulanmış koleksiyonlar |

## Hazır, lisansı denetlenmiş derlemeler (referans ve kaynak olarak)

| Kaynak | Not |
|---|---|
| Common Pile v0.1 (EleutherAI, 2025) | Yalnızca açık lisanslı metinlerden ~8 TB derleme; alt kümeleri ve lisans filtreleri bizim yaklaşımımıza çok yakın. Doğrudan kullanılabilir ya da yöntemi örnek alınabilir |
| Common Corpus (PleIAs) | Kamu malı ve açık lisanslı çok dilli derleme; alt küme bazında doğrulama gerekir |

## Bilimsel ve teknik metin

| Kaynak | Lisans | Katman | Not |
|---|---|---|---|
| arXiv: yalnızca CC0 / CC BY / CC BY-SA lisanslı makaleler | Makale bazında | A/B/C | arXiv meta verisinde lisans alanı var; varsayılan arXiv lisansı **dışarıda** |
| PubMed Central Open Access, "commercial use" alt kümesi | CC0 / CC BY | A/B | Biyomedikal |
| OEIS | CC BY-SA 4.0 | C | Matematik |
| ProofWiki, nLab | CC BY-SA | C | Matematik ispatları ve kavramlar |
| Stack Exchange veri dökümleri | CC BY-SA | C | 2024'ten beri erişim koşulları değişti; güncel koşullar ve atıf gereksinimleri kontrol edilmeli |
| Python belgeleri, Linux man sayfaları, Arch Wiki | PSF, çeşitli, GFDL/CC BY-SA | B/C | Teknik belge dili |

## Kod

| Kaynak | Not |
|---|---|
| Debian kaynak paketleri | `debian/copyright` (DEP-5) dosyaları dosya bazında makinece okunabilir lisans veriyor. Lisans filtrelemenin en temiz yolu bu olabilir |
| Software Heritage / The Stack v2 (copyleft olmayan alt küme) | Lisans tespiti otomatik ve hatalı olabilir; yalnızca SPDX ile doğrulanmış Expat (MIT), Apache-2.0, BSD-2/3, ISC, Unlicense, CC0 depolar. Opt-out listesine uyulmalı |
| GPL/LGPL/MPL kodu | Copyleft koşulların eğitimle ilişkisi tartışmalı; ayrı katman olarak işaretlenmeli, varsayılan olarak dışarıda |

Kod için ek kurallar: LICENSE/NOTICE dosyaları korunur, depo ve commit kimliği manifest'e yazılır, otomatik üretilmiş ve vendored dosyalar tekilleştirilir.

## Türkçeye özel

| Kaynak | Lisans | Not |
|---|---|---|
| Mevzuat (mevzuat.gov.tr, Resmî Gazete) | FSEK m.31 kapsamında serbestçe çoğaltılabilir | Hukuki metin; kapsamın hukuki olarak teyit edilmesi gerek |
| Yüksek mahkeme kararları (AYM, Yargıtay, Danıştay yayımlanan kararlar) | FSEK m.31 (aynı not) | Kişisel veri anonimleştirmesi kontrol edilmeli |
| Mozilla Common Voice metin cümleleri (tr) | CC0 | Kısa ama temiz, gündelik cümleler |
| Tatoeba (tr–en cümle çiftleri) | CC BY 2.0 FR | Paralel veri |
| Universal Dependencies Türkçe ağaç bankaları | Ağaç bankasına göre değişir (bazıları CC BY-SA) | Değerlendirme için de faydalı |
| Açık lisanslı Türkçe ders kitapları ve belgeler (ör. özgür yazılım projelerinin Türkçe belgeleri, Pardus, Ubuntu çeviri belgeleri) | GFDL / CC BY-SA vb. | Proje bazında derlenmeli |
| Özgür yazılım çevirileri (GNOME, KDE, Debian, LibreOffice .po dosyaları) | Projenin lisansı (çoğunlukla GPL/LGPL/MPL) | Paralel teknik dil; katman C/copyleft |

## Paralel ve çok dilli

| Kaynak | Lisans | Not |
|---|---|---|
| Europarl | Kaynak kullanıma izin veriyor | tr yok; en ve diğer AB dilleri |
| EUR-Lex, AB yayınları | Komisyon Kararı 2011/833/AB (CC BY 4.0 benzeri yeniden kullanım) | Çok dilli resmi metin |
| OPUS'taki derlemeler | Derleme bazında | Yalnızca lisansı açık olanlar; ör. OpenSubtitles ve TED (CC BY-NC-ND) **dışarıda** |

## Bilinçli olarak dışarıda bırakılanlar

- Genel web taramaları (Common Crawl, FineWeb, C4, OSCAR): veri setinin lisansı açık olsa bile içeriğin telifi sahiplerinde.
- NC/ND lisanslı içerik (TED konuşmaları, birçok ders notu).
- Haber siteleri, sosyal medya, altyazılar: lisans yok ya da belirsiz.
- Başka modellerin ürettiği sentetik veri: hem lisans hem de "tamamen açık eğitim zinciri" ilkesiyle çelişir (modelin kendisi açık olmadıkça).

## Önerilen ilk adım (v1)

Türkçe Wikimedia projelerinin tamamı (Vikipedi + Vikikaynak + Vikisözlük + Vikikitap + Vikisöz), Gutenberg'in kamu malı alt kümesi ve İngilizce Vikipedi. Hepsi tarihli dökümlerle indirilebilir ve lisansları (A + C katmanı) net. Kod ve bilimsel metin v2'ye kalabilir.
