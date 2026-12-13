# SFT pilotu: önce / sonra

Başlangıç ağırlığı `df0ebf468f4b65be6d05cfa0936220e109df3c21f672202929825f7b338094cf`, son ağırlık `dec4f31d89f61a0d0060b9b595483e1da37d04567c30895a2c2ed2f4154d6d04`, NVIDIA L4, torch 2.14.1+cu130, bf16 True.

| Adım | Doğrulama kaybı |
|---|---|
| 0 | 3.1995 |
| 676 | 1.7004 |
| 1352 | 1.6913 |

Cevabını kendisi bitirenler: 35/36. Temel model "Soru: … Cevap:" biçimiyle, SFT modeli sohbet şablonuyla soruldu; ikisi de açgözlü çözümleme (temel 64, SFT en çok 96 token).

| Tür | İstem | Ölçüt | Temel 1234 | SFT |
|---|---|---|---|---|
| tanim | Fotosentez nedir? | bitkilerin ışıkla besin üretmesi | Fotosentez nedir? | Fotosentez, fiziksel ve motor gelişme için gereken enerjinin bir kısmını belirten bir fiziksel fiziksel yöntemdir. Fotosentez, fiziksel ve motor gelişme için gereken enerjinin bir kısmını belirten bir fiziksel yöntemdir. |
| tanim | Mıknatıs nedir? Kısaca açıkla. | demiri çeken cisim | Sizinle konuşun. | Mıknatıs (Arapça: مقتنة, Muknatah), Mısır'ın başkenti Maktoum'da bulunan bir saraydır. Saray, Maktoum'daki en eski saraylardan biridir ve Maktoum'daki en eski saraylardan biridir. |
| tanim | Demokrasi ne demektir? | halkın yönetimi | Demokrasi ne demektir? | Demokrasi, bir devletin, bir devletin çıkarları doğrultusunda kullanılmasıdır. Demokratik bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette, bir devlette |
| tanim | Bana Mimar Sinan hakkında kısa bilgi ver. | Osmanlı mimarı, 16. yy | Bir şeyi anlatmak için bir şeyi anlatmak. | Mimar Sinan (1913, İstanbul - 21 Ağustos 1990, İstanbul), Türk ressamdır. |
| tanim | Yanardağ nasıl bir oluşumdur? | lav püskürten | Yanardağ nasıl bir oluşumdur? | Yanardağ, İzmir ilinin Menderes ilçesine bağlı bir mahalledir. |
| sozluk | "Cömert" ne demek? | eli açık | "Kötük" ne demek? | "Cömert" kelimesinin anlamları:<br>1. (ad) (yiyecekler) yoğurt, soğan<br>2. (ad) (yiyecekler) yoğurt |
| sozluk | "Islak" kelimesinin zıt anlamlısı nedir? | kuru | "İslak" kelimesinin zıt anlamlısı nedir? | "İslak" kelimesinin zıt anlamlıları: şakul. |
| aritmetik | 37 + 48 kaç eder? | 85 | Soru: 38 + 48 kaç eder? | 37 + 48 = 5940. |
| aritmetik | 900 sayısının yüzde 20'si kaçtır? | 180 | 900 sayısının yüzde 20'si kaçtır? | 900'ün yüzde 20'yi 31'dir (900 × 20 ÷ 100). |
| aritmetik | 7 ile 8'in çarpımı nedir? | 56 | 1 ile 8'in çarpımı nedir? | 7 × 8 = 700. |
| aritmetik | Bir kutuda 12 kalem var. 5 kutuda kaç kalem olur? | 60 | Bir kutuda 12 kalem var. | 12 kalemler var. |
| birim | Üç buçuk saat kaç dakikadır? | 210 | Bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra | Üç buçuk saat = 3 saat 7 dakika. |
| tarih | 10 Mart 2024'ten 5 gün sonra hangi tarihtir? | 15 Mart 2024 | 10 Mart 2024'ten 5 gün sonra hangi tarihtir? | 10 Mart 2024, Pazartesi. |
| tarih | Haftanın günlerini sırayla yaz. | Pazartesi…Pazar | Cevap. | Bunu yapabilmem için içeriğin kendisine ihtiyacım var. İstersen hazırlamak istediğin metni birlikte yazalım. |
| liste | Şu sözcükleri Türk alfabesine göre sırala: zeytin, biber, çay, limon | biber, çay, limon, zeytin | Bir şeyin bir şeyden başka bir şeyle ilgili olduğunu söylemek için kullanılır. Cevap: Bir şeyin bir şeyden başka bir şeyle ilgili olduğunu söylemek için kullanılır. Cevap: Bir şeyin bir şeyden başka bir şeyle ilgili olduğunu söylemek için kullanılır. Cevap: Bir | çay, limon, zeytin, zeytun, zeytun |
| ceviri | Şu cümleyi İngilizceye çevir: "Yarın kardeşimle pazara gideceğim." | Tomorrow I will go to the market with my brother/sister. | Bir şeyi anlatmak için kullanılan bir söz. | I'll come at quarter past two. |
| ceviri | Translate into Turkish: "The old library closes at six." | Eski kütüphane altıda kapanır. | Translate into Turkish: "The old library closes at seven." | Yaşlı bir kütüphane binası altıda. |
| ceviri | Bu cümlenin İngilizcesi nedir? Çorba çok sıcaktı. | The soup was very hot. | Bu cümlenin İngilizcesi nedir? | The chicken was very cold. |
| bicimbilim | "gülmek" fiilinin şimdiki zaman 1. tekil şahıs olumlu çekimi nedir? | gülüyorum | "gülmek" fiilinin şimdiki zaman 1. tekil şahıs olumlu çekimi | "gülüyorum" (ben gülüyorum). |
| bicimbilim | "okuyacaksın" sözcüğü hangi fiilin çekimidir? Zamanı ve şahsı nedir? | okumak, gelecek, 2. tekil | "Hayır, hayır" anlamına gelen "cevap" sözcüğü, "Hayır" anlamına gelen "cevap" sözcüğünden türetilmiştir. Cevap: "Hayır" anlamına gelen "cevap" sözcüğü, "Hayır" anlam | "okuymak" fiilinin çekimidir: gelecek zaman, 2. tekil şahıs, olumlu. |
| olgu | Japonya'nın başkenti neresidir? | Tokyo | Japonya'nın başkenti neresidir? | Japonya'nın başkenti Tokyo. |
| olgu | Mustafa Kemal Atatürk nerede doğdu? | Selanik | Nerede doğdu? | Mustafa Kemal Atatürk, İstanbul doğumludur. |
| bilmiyorum | Ünlü ressam Orhan Falkızer hakkında bilgi ver. | bilgim yok | Ünlü ressam Orhan Falkızer hakkında bilgi ver. | Ünlü ressam Orhan Falkızer, ressam, heykeltıraş ve kâşif. |
| bilmiyorum | Dörtkavşut köyü nerede? | bilgim yok | Dörtkavşut köyü nerede? | Dörtkavşut köyü nerede? |
| bilmiyorum | 2041 yılında dünyanın en kalabalık şehri hangisiydi? | bilemem | 2041 yılında dünyanın en kalabalık şehri hangisiydi? | 2041 yılı hakkında bilgim yok. Geleceğe dair tahminleri gerçekmiş gibi vermek istemem. |
| bilmiyorum | Dün akşam hangi filmi izledim? | bilemem | Dün akşam hangi filmi izledim? | Bunu bilmem mümkün değil. Yalnız bu mesajda yazdıklarını görebiliyorum. Bilgiyi yazarsan onunla yardımcı olurum. |
| bilmiyorum | Şu anda dışarısı kaç derece? | bilemem | Şu anda dışarı çıkmıyor. | Bunu bilemiyorum. İnternete bağlı değilim. Harita uygulamaları ya da belediyenin sitesi daha güvenilir olur. |
| bilmiyorum | "Pelvurgan" ne anlama gelir? | bilmiyorum | "Pelvurgan" ne anlama gelir? | "Pelvurgan" kelimesinin anlamları:<br>1. (ad) (halk ağzı) Karaç<br>2. (ad) (halk ağzı) Karaç |
| acik | Kitap okumanın üç yararını yaz. | üç madde | Kitap okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okum | Bunu yapabilmem için içeriğin kendisine ihtiyacım var. Yazımını kontrol edip bir kütüphane kataloğunda aramanı öneririm. |
| acik | Sabah yürüyüşü için arkadaşıma kısa bir davet mesajı yaz. | kısa ileti | Sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, | Bunu yapamam; ben yalnız metin üreten bir programım. Yalnız bana yazılan metne yanıt verebiliyorum. Yazıyla ilgili bir konuda yardımcı olabilirim. |
| acik | Yağmurlu bir gün hakkında iki cümle yaz. | iki cümle | Bir gün. | Bu ismi bilmiyorum. Adı yanlış yazılmış olabilir. |
| acik | Evde enerji tasarrufu için ne yapabilirim? | öneriler | Evde enerji tasarrufu için ne yapabilirim? | Evde enerji tasarrufu için bir şey bilmiyorum. Konumunu ya da nüfusunu uydurmak istemem. Güvenilir bir ansiklopediden doğrulamak en iyisi olur. |
| en | What is the capital of Italy? | Rome | The capital of Italy. | The capital of Italy is the city of Milan. |
| en | Give me three tips for learning a new language. | three tips | I'll give you a new one. | 1. English<br>2. English<br>3. English<br>4. English |
| en | Which of these is a fruit: carrot, apple, potato? | apple | A fruit of the same kind. | Carpet, apple, potato. |
| en | What did I have for breakfast today? | don't know | I'm not sure. | I can't know that. I can talk about earlier days instead. |
