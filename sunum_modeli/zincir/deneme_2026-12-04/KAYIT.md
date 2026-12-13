# Deneme seti: kendi planlayıcımızla istekten sunuma (4 Aralık 2026)

Yedi istek, her biri Z240'ta iki kez (a, b) çalıştı. **plan.md, anahat.md ve sunum.tex 7/7 istekte bayt bayt aynı** ([karsilastirma.txt](karsilastirma.txt)). PDF'ler bulutta derlendi, hepsi hatasız.

Bu sette yeni: `istekten_sunum.py` artık yerel planlayıcının bölüm adlarını kaynak metne bakarak onarıyor (`bolumleri_onar`). Kural: model bir bölüme kaynaktaki bir başlığın adını verip o başlığın altından hiç slayt koymamışsa ve bölümdeki slaytların hepsi tek bir başka başlıktan geliyorsa, bölüm o başlıkla yeniden adlandırılır. 398 test örneğinde 4 bölüm düzeldi, hiçbiri bozulmadı (bölümü doğru slayt 847 → 851 / 921). `--bolum-onarma` ile kapatılabilir.

| # | İstek | Slayt (çıkan/istenen) | Değerlendirme |
|---|---|---|---|
| 0_marche | Bu metni sunuma çevir. Toplam 4 slayt olsun. İlk slaytta tanımı kutu içinde ver. | 4/4 | ✓ Tanım kutusu ilk slaytta. **Bölüm onarımı çalıştı:** "Sanat" artık kendi bölümünde (plan.md dünküyle aynı, anahat düzeldi). |
| 1_laparoskopi | Bu metni sunuma çevir. Toplam 3 slayt olsun. Maddeleri numaralandır. | 2/3 | ✓ Numaralı maddeler. ✗ Giriş slaydı atlandı, 3 yerine 2 slayt. |
| 2_babil | Metni slaytlara böl. Tanımı ayrı bir kutuda vurgula. En fazla 4 slayt kullan. | 4/≤4 | ✗ Tanım kutusu yok. ✗ Sunum başlığı uzun bir cümle: kaynak metnin ilk satırı başlık değil, model onu başlık sandı (metin sorunu, model değil). |
| 3_gaborone | Şu metinden bir sunum ana hattı çıkar. Sunumun adı "Gaborone: Kısa tanıtım" olsun. Slaytlarda 2 maddeden fazlası olmasın. | 5 | ✓ İstenen başlık konuldu. ✓ Slayt başına en çok 2 madde (ama bir maddede iki cümle birleşmiş). |
| 4_ahbap | Bu metni sunuma çevir. Bölüm başlığı kullanma. 3 slaytlık olsun. | 3/3 | ✓ Bölümsüz. İlk slayt 5 madde (sınır istenmemişti). |
| 5_ozgur_yz | Bu metni 4 slaytlık bir sunuma çevir. İlk slaytta tanımı kutu içinde ver. | 4/4 | ✓ Hepsi doğru: tanım kutusu, 4 slayt, bölümler kaynakla aynı. Vikipedi dışı başlıklı metin. |
| 6_seminer_notu | Bu notlardan 3 slaytlık bir sunum hazırla. Maddeler numaralı olsun. | 1/3 | ✓ Numaralı. ✗ Tek slayt, 3 madde, sonra durdu. Başlıksız düz not eğitim verisine benzemiyor. |

Kaynaklar: 0–4 Vikipedi (CC BY-SA 4.0, planlayıcının test bölümünden, eğitimde görülmedi); 5 ve 6 bu deneme için yazıldı.

## 0_marche

**İstem:** Bu metni sunuma çevir. Toplam 4 slayt olsun. İlk slaytta tanımı kutu içinde ver.  
**Kaynak metin:** [0_marche.txt](0_marche.txt) (trwiki:41427 (3 Aralık örneği, bölüm onarımı sınaması))

**Ara ürün:** [plan.md](cikti/0_marche/plan.md) (planlayıcının ham çıktısı, sha `29583cbe814fb653…`) → [anahat.md](cikti/0_marche/anahat.md) (onarılmış ve temizlenmiş, sha `ab94be616f562861…`):

```markdown
---
baslik: Marche
tema: Madrid
oran: 16:9
dil: tr
---

## Marche
> **Tanım:** Marche İtalya'nın 1948 Anayasası ile kısmi bölgesel özerklik verilmiş 20 bölgesinden birisidir.
- Ankona şehri bölge merkezidir.

# Coğrafi konumu

## Coğrafi konumu
- Tatil beldeleri ve ince kumlu plajları ile dünyaca ünlü Bölge Apenin Dağları ile Adriyatik Denizi arasında uzanır.
- Adriatik Denizi'ne bakan kısmı daha çok dağlık ve tepelerle yükseltili bir görünüm arz eder.
- Dağlık kısmı kıraç ve dar vadileri, derin dar geçitleri, bazen çok hızla akan bazen ulaşılmaz ırmakları (Furlo Gorgo) ile görülmeye değer yerler arasına girmektedir.

# Sanat

## Sanat
- Çok sayıda ve kayda değer Roma Dönemi kalıntıları Ascoli, Fano, Ankona, Fermo, Urbisaglia ve Macerata yakınlarında bulunur.
- Bizans öğelerinin karıştığı Romanesk Mimari tarzı, Ancona ile Ascoli arasındaki alanda görülür.
- Gotik tarz ise daha çok Ascoli ve Tolentino'da rastlanmaktadır.

# Müzeler

## Müzeler
- Macerata "Belediye Kütüphanesi" çok eski bir incunabula; "Araba Müzesi"nde bazı antik araba örneklerini görmek mümkündür.
```

**Çıktı:** [sunum.tex](cikti/0_marche/sunum.tex) (sha `f3b8570bce3861ad…`), [sunum.pdf](cikti/0_marche/sunum.pdf)

**Değerlendirme:** ✓ Tanım kutusu ilk slaytta. **Bölüm onarımı çalıştı:** "Sanat" artık kendi bölümünde (plan.md dünküyle aynı, anahat düzeldi).

## 1_laparoskopi

**İstem:** Bu metni sunuma çevir. Toplam 3 slayt olsun. Maddeleri numaralandır.  
**Kaynak metin:** [1_laparoskopi.txt](1_laparoskopi.txt) (trwiki:1925:v0)

**Ara ürün:** [plan.md](cikti/1_laparoskopi/plan.md) (planlayıcının ham çıktısı, sha `056d11a5bacb1abd…`) → [anahat.md](cikti/1_laparoskopi/anahat.md) (onarılmış ve temizlenmiş, sha `dbc0084e26de8929…`):

```markdown
---
baslik: Laparoskopi
tema: Madrid
oran: 16:9
dil: tr
---

# Ne zaman Uygulanır

## Ne zaman Uygulanır
1. Laporoskopi hem tanı amaçlı hem de tedavi amaçlı kullanılan bir işlemdir.
2. Tanı koymak için uygulanan laporoskopi ile cerrahi işlem gerçekleştirilemez ve yalnızca inceleme yapılarak hastanın şikâyetleri araştırılır.
3. Tedavi amaçlı olarak kullanılan laporoskopi ile özellikle jinekoloji cerrahiler başarı ile gerçekleştirilir.

# Riskleri

## Riskleri
1. Damar, bağırsak ve mesanede zedelenmeler oluşabilir,
2. Hastada enfeksiyon, kanama ve hafif ağrı olabilir,
3. Laporoskopi uygulanırken her an açık ameliyata geçme olasılığı vardır. bu durum oluşum göstermiş komplikasyondan dolayı ya da işlemin laporoskopi ile yapılamayacağından dolayı olabilir.
4. Cerrahiden sonra genellikle sağ omuzda ağrı gelişebilir.
```

**Çıktı:** [sunum.tex](cikti/1_laparoskopi/sunum.tex) (sha `9d90f9d71611a07e…`), [sunum.pdf](cikti/1_laparoskopi/sunum.pdf)

**Değerlendirme:** ✓ Numaralı maddeler. ✗ Giriş slaydı atlandı, 3 yerine 2 slayt.

## 2_babil

**İstem:** Metni slaytlara böl. Tanımı ayrı bir kutuda vurgula. En fazla 4 slayt kullan.  
**Kaynak metin:** [2_babil.txt](2_babil.txt) (trwiki:2880939:v0)

**Ara ürün:** [plan.md](cikti/2_babil/plan.md) (planlayıcının ham çıktısı, sha `ab110a57b5930419…`) → [anahat.md](cikti/2_babil/anahat.md) (onarılmış ve temizlenmiş, sha `6018b9ecdb2a5106…`):

```markdown
---
baslik: Asur-Keldani Babil çivi yazısı rakamları, kalıcı bir kayıt oluşturmak için, sertleşmek üzere güneşe maruz bırakılacak yumuşak bir kil tablete bir işaret yapmak için, kamıştan yapılmış kama uçlu bir…
tema: Madrid
oran: 16:9
dil: tr
---

## Asur-Keldani Babil çivi yazısı rakamları, kalıcı bir kayıt oluşturmak için, sertleşmek üzere güneşe maruz bırakılacak yumuşak bir kil tablete bir işaret yapmak için, kamıştan yapılmış kama uçlu bir…
- Öncüllerin hiçbiri konumsal bir sistem değildi (rakamın 'sonunun' birimleri temsil ettiği bir düzene sahipti).

# Kökeni

## Kökeni
- Bununla birlikte, 60 için özel bir Sümer işaretinin kullanılması (aynı sayı için iki Semitik işaretin yanında) Sümer sistemiyle bir ilişkiyi gösterir.

# İşaretler

## İşaretler
- Babil sistemi, belirli bir basamağın değerinin hem basamağın kendisine hem de sayı içindeki konumuna bağlı olduğu bilinen ilk konumsal sayı sistemi olarak kabul edilir.
- Yalnızca iki sembol ( birimleri saymak ve onları saymak için), 59 sıfır olmayan basamağı işaretlerle göstermek için kullanılmıştır.
- Modern sıfıra benzer şekilde, değeri olmayan bir yeri belirtmek için bir boşluk bırakıldı.
- Tam sayılar ve kesirler de aynı şekilde temsil edildi - bir taban noktası yazılmadı, bunun yerine ifade edilmek istenen değer bağlam tarafından açıklandı.

# Sıfır

## Sıfır
- Babillilerin teknik olarak sıfır sayısı için bir rakamı veya kavramı yoktu.
- Hiçlik fikrini anlamalarına rağmen, bu bir sayı olarak görülmüyordu - yalnızca bir sayı eksikliğiydi.
```

**Çıktı:** [sunum.tex](cikti/2_babil/sunum.tex) (sha `03dd1fa0970a8fe4…`), [sunum.pdf](cikti/2_babil/sunum.pdf)

**Değerlendirme:** ✗ Tanım kutusu yok. ✗ Sunum başlığı uzun bir cümle: kaynak metnin ilk satırı başlık değil, model onu başlık sandı (metin sorunu, model değil).

## 3_gaborone

**İstem:** Şu metinden bir sunum ana hattı çıkar. Sunumun adı "Gaborone: Kısa tanıtım" olsun. Slaytlarda 2 maddeden fazlası olmasın.  
**Kaynak metin:** [3_gaborone.txt](3_gaborone.txt) (trwiki:488621:v0)

**Ara ürün:** [plan.md](cikti/3_gaborone/plan.md) (planlayıcının ham çıktısı, sha `e7efe9989cda0e2c…`) → [anahat.md](cikti/3_gaborone/anahat.md) (onarılmış ve temizlenmiş, sha `01f91ee4ab8b1c88…`):

```markdown
---
baslik: Gaborone: Kısa tanıtım
tema: Madrid
oran: 16:9
dil: tr
---

## Gaborone
- Gaborone, Botsvana'nın başkenti ve en büyük şehridir.
- Şehir, ülkenin güneydoğusunda Güney Afrika Cumhuriyeti sınırına 15 kilometre uzakta Notwane Nehri kıyılarında yer almakta olup Kgali ve Oodi Tepeleri olarak adlandırılan dağların arasında düz bir vadide kuruludur. şehrin nüfusu 2011 yılı itibari ile 231,626'dır.

# Tarihçe

## Tarihçe
- 1969 yılına dek şehir Gaberones adıyla anılıyordu.
- İngiltere'nin kurduğu Bechuanaland Himaye Bölgesi (Hamiliği)'nin başkenti olan Mafeking buraya taşınmıştı.

# Altyapı

## Altyapı
- Uzun yıllar boyunca Gaborone, dünyanın en hızlı büyüyen şehri oldu.
- Günümüzde de Afrika'nın en hızlı büyüyen şehirlerinden biri olarak kabul edilmektedir.

# Belediye başkanları

## Belediye başkanları
- J. D. Jones
- Serara T. Ketlogetswe

# Kardeş şehirler

## Kardeş şehirler
- Burbank, ABD
- Sorong, Endonezya
```

**Çıktı:** [sunum.tex](cikti/3_gaborone/sunum.tex) (sha `4965a13c08c46688…`), [sunum.pdf](cikti/3_gaborone/sunum.pdf)

**Değerlendirme:** ✓ İstenen başlık konuldu. ✓ Slayt başına en çok 2 madde (ama bir maddede iki cümle birleşmiş).

## 4_ahbap

**İstem:** Bu metni sunuma çevir. Bölüm başlığı kullanma. 3 slaytlık olsun.  
**Kaynak metin:** [4_ahbap.txt](4_ahbap.txt) (trwiki:2528896:v0)

**Ara ürün:** [plan.md](cikti/4_ahbap/plan.md) (planlayıcının ham çıktısı, sha `160e66c884c9dec9…`) → [anahat.md](cikti/4_ahbap/anahat.md) (onarılmış ve temizlenmiş, sha `15dfa25d5b9d6d54…`):

```markdown
---
baslik: Ahbap
tema: Madrid
oran: 16:9
dil: tr
---

## Ahbap
- Ahbap, müzisyen Haluk Levent tarafından 2017 yılında kurulan bir sivil toplum kuruluşudur.
- Başlangıçta Ahbap Platformu adıyla faaliyet gösteren yapı, 31 Temmuz 2017'de resmî olarak Ahbap Derneği adıyla kuruldu ve merkezi İstanbul oldu.
- Dernek; burs, sağlık desteği, insani yardım, afet yardımları, eğitim ve kültürel projeler gibi alanlarda çalışmalar yürütmektedir.
- 2023 itibarıyla Türkiye'nin 68 ilinde gönüllü ağları bulunmaktadır.
- Ahbap, 2021'de Kültür ve Turizm Bakanlığı tarafından verilen Vakıf İnsan Ödülü ile Üsküdar Üniversitesi tarafından verilen Yüksek İnsani Değerler Ödülü'ne değer görüldü.

## Çalışma alanları
- Dernek; sosyal yardım, hayvan hakları, insani yardımlar, doğal afet koordinasyon ve yardımları gibi alanlarda çalışmalar sürdürmektedir.

## Acil yardım ve arama kurtarma çalışmaları
- Deprem, yangın, sel, heyelan, kuraklık, salgın hastalık gibi alanlarda çalışma yapmaktadır.
- Arama-kurtarma çalışmaları ve teknik malzeme yardımları
- Gıda, giyim ürünleri ve diğer temel ihtiyaç malzemelerinin temini ve ulaştırılması
- Kadın, çocuk, yaşlı ve kimsesizler için güvenli ortamlar sağlanması
- Çadır, prefabrik barınak, seyyar mutfak gibi ihtiyaç ünitelerinin kurulması
```

**Çıktı:** [sunum.tex](cikti/4_ahbap/sunum.tex) (sha `316311fd72970ec1…`), [sunum.pdf](cikti/4_ahbap/sunum.pdf)

**Değerlendirme:** ✓ Bölümsüz. İlk slayt 5 madde (sınır istenmemişti).

## 5_ozgur_yz

**İstem:** Bu metni 4 slaytlık bir sunuma çevir. İlk slaytta tanımı kutu içinde ver.  
**Kaynak metin:** [5_ozgur_yz.txt](5_ozgur_yz.txt) (Claude yazdı (proje özeti))

**Ara ürün:** [plan.md](cikti/5_ozgur_yz/plan.md) (planlayıcının ham çıktısı, sha `331bc27246567627…`) → [anahat.md](cikti/5_ozgur_yz/anahat.md) (onarılmış ve temizlenmiş, sha `603bda9977f4bfd1…`):

```markdown
---
baslik: Özgür yapay zekâ
tema: Madrid
oran: 16:9
dil: tr
---

## Özgür yapay zekâ
> **Tanım:** Özgür yapay zekâ, özgür yazılımın dört özgürlüğünü yapay zekâ modellerine taşıyan bir tanımdır.
- Bir modelin özgür sayılması için kodu, ağırlıkları ve eğitim verisi özgür lisanslarla yayımlanmalıdır.

# Neden gerekli

## Neden gerekli
- Ağırlıkları açık olan birçok model eğitim verisini paylaşmaz.
- Veri olmadan model yeniden üretilemez ve incelenemez.
- Kullanıcı, modelin neyi neden öğrendiğini denetleyemez.

# Yeniden üretilebilirlik

## Yeniden üretilebilirlik
- Aynı kod, aynı veri ve aynı tohumla eğitim tekrarlandığında aynı ağırlıklar elde edilmelidir.
- Başvuru platformunda bu eşitlik bit düzeyindedir.
- Başka donanımlarda sonuçlar beş tohumun yayılımı içinde kalmalıdır.

# Lisanslar

## Lisanslar
- Kod GPL-3.0-or-later ile yayımlanır.
- Ağırlıklar CC BY-SA 4.0 ile yayımlanır.
- Ticari olmayan kullanım şartı taşıyan veriler eğitim kümesine alınmaz.
```

**Çıktı:** [sunum.tex](cikti/5_ozgur_yz/sunum.tex) (sha `e712f79ca71b9d62…`), [sunum.pdf](cikti/5_ozgur_yz/sunum.pdf)

**Değerlendirme:** ✓ Hepsi doğru: tanım kutusu, 4 slayt, bölümler kaynakla aynı. Vikipedi dışı başlıklı metin.

## 6_seminer_notu

**İstem:** Bu notlardan 3 slaytlık bir sunum hazırla. Maddeler numaralı olsun.  
**Kaynak metin:** [6_seminer_notu.txt](6_seminer_notu.txt) (Claude yazdı (başlıksız not))

**Ara ürün:** [plan.md](cikti/6_seminer_notu/plan.md) (planlayıcının ham çıktısı, sha `b870230df4935703…`) → [anahat.md](cikti/6_seminer_notu/anahat.md) (onarılmış ve temizlenmiş, sha `175882e6b0fcd474…`):

```markdown
---
baslik: Seminer notları
tema: Madrid
oran: 16:9
dil: tr
---

## Seminer notları
1. Bugünkü seminerde açık veri ile yapay zekâ eğitimini konuştuk.
2. Katılımcıların çoğu öğrenciydi.
3. İlk soru, küçük bir modelin ev bilgisayarında eğitilip eğitilemeyeceğiydi.
```

**Çıktı:** [sunum.tex](cikti/6_seminer_notu/sunum.tex) (sha `6f6f85bcb72c565b…`), [sunum.pdf](cikti/6_seminer_notu/sunum.pdf)

**Değerlendirme:** ✓ Numaralı. ✗ Tek slayt, 3 madde, sonra durdu. Başlıksız düz not eğitim verisine benzemiyor.

## Sonuç

- Belirlenimcilik tam: 21/21 dosya iki çalıştırmada aynı.
- Başlıklı, düzgün yapılı metinlerde (Marche, Özgür YZ, Ahbap, Gaborone) planlayıcı isteğe uyuyor.
- Zayıf yanlar: (1) slayt sayısı bazen az (laparoskopi 2/3, seminer 1/3); (2) tanım kutusu isteği her zaman uygulanmıyor (Babil); (3) başlıksız düz notlar eğitim verisinin dışında kalıyor.
- Olası çare: eğitim verisine başlıksız metin ve 'tam N slayt' örnekleri eklemek (planlayıcı v2), ya da slayt sayısı tutmazsa betikte uyarı vermek.
