# Sunum zinciri deneme seti — istem / ara ürün / çıktı

Tarih: 2026-12-05 · Z240 · planlayıcı: yerel (CPU) · model: ollama ozgur-sunum-v4 · renk 4C2447

Her istek iki kez (a, b) çalıştırıldı. plan.md, anahat.md ve sunum.tex 7/7 istekte bayt düzeyinde aynı (ayrıntı: karsilastirma.txt).

Akış: **istem** (istek + kaynak metin) → **ara ürün** (plan.md → anahat.md) → **çıktı** (sunum.tex)

## 0_marche

- **İstem:** Bu metni sunuma çevir. Toplam 4 slayt olsun. İlk slaytta tanımı kutu içinde ver.
- **Kaynak metin:** `0_marche.txt`
- **Ara ürün:** `cikti/0_marche_a/plan.md`, `cikti/0_marche_a/anahat.md` (4 slayt)
- **Çıktı:** `cikti/0_marche_a/sunum.tex` (6 frame)
- **Kayıt:** `cikti/0_marche_a/kayit.json`, `cikti/0_marche_a/calisma.log`

## 1_laparoskopi

- **İstem:** Bu metni sunuma çevir. Toplam 3 slayt olsun. Maddeleri numaralandır.
- **Kaynak metin:** `1_laparoskopi.txt`
- **Ara ürün:** `cikti/1_laparoskopi_a/plan.md`, `cikti/1_laparoskopi_a/anahat.md` (2 slayt)
- **Çıktı:** `cikti/1_laparoskopi_a/sunum.tex` (4 frame)
- **Kayıt:** `cikti/1_laparoskopi_a/kayit.json`, `cikti/1_laparoskopi_a/calisma.log`

## 2_babil

- **İstem:** Metni slaytlara böl. Tanımı ayrı bir kutuda vurgula. En fazla 4 slayt kullan.
- **Kaynak metin:** `2_babil.txt`
- **Ara ürün:** `cikti/2_babil_a/plan.md`, `cikti/2_babil_a/anahat.md` (4 slayt)
- **Çıktı:** `cikti/2_babil_a/sunum.tex` (6 frame)
- **Kayıt:** `cikti/2_babil_a/kayit.json`, `cikti/2_babil_a/calisma.log`

## 3_gaborone

- **İstem:** Şu metinden bir sunum ana hattı çıkar. Sunumun adı "Gaborone: Kısa tanıtım" olsun. Slaytlarda 2 maddeden fazlası olmasın.
- **Kaynak metin:** `3_gaborone.txt`
- **Ara ürün:** `cikti/3_gaborone_a/plan.md`, `cikti/3_gaborone_a/anahat.md` (5 slayt)
- **Çıktı:** `cikti/3_gaborone_a/sunum.tex` (7 frame)
- **Kayıt:** `cikti/3_gaborone_a/kayit.json`, `cikti/3_gaborone_a/calisma.log`

## 4_ahbap

- **İstem:** Bu metni sunuma çevir. Bölüm başlığı kullanma. 3 slaytlık olsun.
- **Kaynak metin:** `4_ahbap.txt`
- **Ara ürün:** `cikti/4_ahbap_a/plan.md`, `cikti/4_ahbap_a/anahat.md` (3 slayt)
- **Çıktı:** `cikti/4_ahbap_a/sunum.tex` (4 frame)
- **Kayıt:** `cikti/4_ahbap_a/kayit.json`, `cikti/4_ahbap_a/calisma.log`

## 5_ozgur_yz

- **İstem:** Bu metni 4 slaytlık bir sunuma çevir. İlk slaytta tanımı kutu içinde ver.
- **Kaynak metin:** `5_ozgur_yz.txt`
- **Ara ürün:** `cikti/5_ozgur_yz_a/plan.md`, `cikti/5_ozgur_yz_a/anahat.md` (4 slayt)
- **Çıktı:** `cikti/5_ozgur_yz_a/sunum.tex` (6 frame)
- **Kayıt:** `cikti/5_ozgur_yz_a/kayit.json`, `cikti/5_ozgur_yz_a/calisma.log`

## 6_seminer_notu

- **İstem:** Bu notlardan 3 slaytlık bir sunum hazırla. Maddeler numaralı olsun.
- **Kaynak metin:** `6_seminer_notu.txt`
- **Ara ürün:** `cikti/6_seminer_notu_a/plan.md`, `cikti/6_seminer_notu_a/anahat.md` (1 slayt)
- **Çıktı:** `cikti/6_seminer_notu_a/sunum.tex` (2 frame)
- **Kayıt:** `cikti/6_seminer_notu_a/kayit.json`, `cikti/6_seminer_notu_a/calisma.log`
