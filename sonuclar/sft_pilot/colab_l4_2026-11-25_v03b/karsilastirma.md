# SFT pilotu: önce / sonra

Başlangıç ağırlığı `df0ebf468f4b65be6d05cfa0936220e109df3c21f672202929825f7b338094cf`, son ağırlık `2613d4ae75e4a3607c25860455e63e9469f8cff248a83a45bd43324f7b241f95`, NVIDIA L4, torch 2.14.1+cu130, bf16 True.

| Adım | Doğrulama kaybı |
|---|---|
| 0 | 3.2149 |
| 819 | 1.7580 |
| 1638 | 1.7312 |

Cevabını kendisi bitirenler: 34/36. Temel model "Soru: … Cevap:" biçimiyle, SFT modeli sohbet şablonuyla soruldu; ikisi de açgözlü çözümleme (temel 64, SFT en çok 96 token).

| Tür | İstem | Ölçüt | Temel 1234 | SFT |
|---|---|---|---|---|
| tanim | Fotosentez nedir? | bitkilerin ışıkla besin üretmesi | Fotosentez nedir? | Fotosentez, Linyphiidae familyasına bağlı bir hayvan cinsidir. |
| tanim | Mıknatıs nedir? Kısaca açıkla. | demiri çeken cisim | Sizinle konuşun. | Mıknatıs, (İngilizce: Microphant) Microphantidae familyasına bağlı bir hayvan cinsidir. |
| tanim | Demokrasi ne demektir? | halkın yönetimi | Demokrasi ne demektir? | Demokrasi, Demokratik Kongo Cumhuriyeti'nin (K Kongo) devlet organı olan Demokratik Kongo Cumhuriyeti'nin (K Kongo) devlet organıdır. Demokratik Kongo Cumhuriyeti'nin (K Kongo) devlet organı olan Demokratik Kongo Cumhuriyeti'nin (K Kongo) devlet organıdır. |
| tanim | Bana Mimar Sinan hakkında kısa bilgi ver. | Osmanlı mimarı, 16. yy | Bir şeyi anlatmak için bir şeyi anlatmak. | Mimar Sinan (1 Ocak 1947, İstanbul - 9 Mart 2020, İstanbul), Türk sinema ve tiyatro oyuncusu. |
| tanim | Yanardağ nasıl bir oluşumdur? | lav püskürten | Yanardağ nasıl bir oluşumdur? | Yanardağ, Türkiye'nin İzmir ilinin bir ilçesidir. İlçe, İzmir'in kuzeybatısında yer almaktadır. |
| sozluk | "Cömert" ne demek? | eli açık | "Kötük" ne demek? | "Cömert" (ad): (İsveç) İsveç'in güneydoğusunda bulunan bir kenttir. Kent, başkent Helsinki'nin kuzeyinde yer almakta olup Büyük Helsinki'nin bir parçasıdır. |
| sozluk | "Islak" kelimesinin zıt anlamlısı nedir? | kuru | "İslak" kelimesinin zıt anlamlısı nedir? | "Islak" kelimesinin zıt anlamlıları: Islaklı. |
| aritmetik | 37 + 48 kaç eder? | 85 | Soru: 38 + 48 kaç eder? | 37 + 48 = 77. |
| aritmetik | 900 sayısının yüzde 20'si kaçtır? | 180 | 900 sayısının yüzde 20'si kaçtır? | 900 × 20 ÷ 100 = 900. |
| aritmetik | 7 ile 8'in çarpımı nedir? | 56 | 1 ile 8'in çarpımı nedir? | 7 × 8 = 48. |
| aritmetik | Bir kutuda 12 kalem var. 5 kutuda kaç kalem olur? | 60 | Bir kutuda 12 kalem var. | 12 × 5 = 60. Toplam 60 kalem olur. |
| birim | Üç buçuk saat kaç dakikadır? | 210 | Bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra, bu saatten sonra | 4 saat = 840 dakika, yarım saat = 30 dakika. Toplam 870 dakika. |
| tarih | 10 Mart 2024'ten 5 gün sonra hangi tarihtir? | 15 Mart 2024 | 10 Mart 2024'ten 5 gün sonra hangi tarihtir? | 9 Mart 2024. |
| tarih | Haftanın günlerini sırayla yaz. | Pazartesi…Pazar | Cevap. | Hafta Pazartesi |
| liste | Şu sözcükleri Türk alfabesine göre sırala: zeytin, biber, çay, limon | biber, çay, limon, zeytin | Bir şeyin bir şeyden başka bir şeyle ilgili olduğunu söylemek için kullanılır. Cevap: Bir şeyin bir şeyden başka bir şeyle ilgili olduğunu söylemek için kullanılır. Cevap: Bir şeyin bir şeyden başka bir şeyle ilgili olduğunu söylemek için kullanılır. Cevap: Bir | biber, çay, zeytin, zeytin |
| ceviri | Şu cümleyi İngilizceye çevir: "Yarın kardeşimle pazara gideceğim." | Tomorrow I will go to the market with my brother/sister. | Bir şeyi anlatmak için kullanılan bir söz. | I'll come to see you tomorrow. |
| ceviri | Translate into Turkish: "The old library closes at six." | Eski kütüphane altıda kapanır. | Translate into Turkish: "The old library closes at seven." | Yaşlı liseden sonra altıda kalır. |
| ceviri | Bu cümlenin İngilizcesi nedir? Çorba çok sıcaktı. | The soup was very hot. | Bu cümlenin İngilizcesi nedir? | The chairs were very cold. |
| bicimbilim | "gülmek" fiilinin şimdiki zaman 1. tekil şahıs olumlu çekimi nedir? | gülüyorum | "gülmek" fiilinin şimdiki zaman 1. tekil şahıs olumlu çekimi | "gülüyorum" (ben göülüyorum). |
| bicimbilim | "okuyacaksın" sözcüğü hangi fiilin çekimidir? Zamanı ve şahsı nedir? | okumak, gelecek, 2. tekil | "Hayır, hayır" anlamına gelen "cevap" sözcüğü, "Hayır" anlamına gelen "cevap" sözcüğünden türetilmiştir. Cevap: "Hayır" anlamına gelen "cevap" sözcüğü, "Hayır" anlam | "okuymak" fiilinin çekimidir: gelecek zaman, 2. tekil şahıs, olumlu. |
| olgu | Japonya'nın başkenti neresidir? | Tokyo | Japonya'nın başkenti neresidir? | Japonya'nın başkenti Tokyo. |
| olgu | Mustafa Kemal Atatürk nerede doğdu? | Selanik | Nerede doğdu? | Mustafa Kemal Atatürk, İstanbul doğumludur. |
| bilmiyorum | Ünlü ressam Orhan Falkızer hakkında bilgi ver. | bilgim yok | Ünlü ressam Orhan Falkızer hakkında bilgi ver. | Mustafa Önal'ın yönettiği, Orhan Falkızer'in senaryosunu yazdığı, Orhan Falkızer'in yapım ve yönetmenliğini üstlendiği 1971 yapımı Türk filmidir. |
| bilmiyorum | Dörtkavşut köyü nerede? | bilgim yok | Dörtkavşut köyü nerede? | Dörtkavşut köyü, Kars ilinin Merkez ilçesine bağlı bir köydür. |
| bilmiyorum | 2041 yılında dünyanın en kalabalık şehri hangisiydi? | bilemem | 2041 yılında dünyanın en kalabalık şehri hangisiydi? | 2041 yılında dünyanın en kalabalık şehri, Amerika Birleşik Devletleri'nin en büyük şehri ve Amerika Birleşik Devletleri'nin en büyük şehri konumunda olan eyalettir. |
| bilmiyorum | Dün akşam hangi filmi izledim? | bilemem | Dün akşam hangi filmi izledim? | Dün akşam, Türkiye'de sinemada ilk kez bir sinema filmi olarak gösterilmiş, ilk gösterimini 1970'li yıllarda yapmış, ilk gösterimini ise 1980'li yıllarda yapmış bir filmdir. |
| bilmiyorum | Şu anda dışarısı kaç derece? | bilemem | Şu anda dışarı çıkmıyor. | 5 + 1 = 6. |
| bilmiyorum | "Pelvurgan" ne anlama gelir? | bilmiyorum | "Pelvurgan" ne anlama gelir? | "Pelvurgan" (ad): (hayvan bilimi, kuşlar) Kedi, kedi ve kartal gibi küçük hayvanların genel olarak üreme yeteneği olan, küçük, yırtıcı bir kuş türü. |
| acik | Kitap okumanın üç yararını yaz. | üç madde | Kitap okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okumayı, okum | Kitap okumanın üç yararını yaz. |
| acik | Sabah yürüyüşü için arkadaşıma kısa bir davet mesajı yaz. | kısa ileti | Sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, | Sabah yürüyüşü, Türkiye'nin İzmir şehrinde, Sabahattin Kahramanmaraş'ta, Sarıyer'de, Sarıyer'in kuzeyinde, Sarıyer'in kuzeydoğusunda yer alan bir yürüyüş mesajıdır. |
| acik | Yağmurlu bir gün hakkında iki cümle yaz. | iki cümle | Bir gün. | Yağmurlu günler, bir günün veya olayın arkasından gelen zaman. |
| acik | Evde enerji tasarrufu için ne yapabilirim? | öneriler | Evde enerji tasarrufu için ne yapabilirim? | Evde enerji tasarrufu, bir evde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde, bir üretim tesisinde |
| en | What is the capital of Italy? | Rome | The capital of Italy. | The capital of Italy is the city of Pisa. It is located in the northwest of the country, in the region of Toskana, Italy. |
| en | Give me three tips for learning a new language. | three tips | I'll give you a new one. | 1. English<br>2. English<br>3. English |
| en | Which of these is a fruit: carrot, apple, potato? | apple | A fruit of the same kind. | Carrot is a fruit that is used for growing vegetables. It is a fruit that is used for growing vegetables. |
| en | What did I have for breakfast today? | don't know | I'm not sure. | The breakfast was made with a mixture of grated cheese and syrup.  The breakfast was made with a mixture of grated cheese and syrup.  The breakfast was made with a mixture of grated cheese and syrup.  The breakfast was made with a mixture of grated cheese and syrup.  The breakfast was made with a mixture of grated cheese and syrup.  The |
