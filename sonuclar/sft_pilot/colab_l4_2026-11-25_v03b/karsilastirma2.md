# SFT pilotu: önce / sonra

Başlangıç ağırlığı `df0ebf468f4b65be6d05cfa0936220e109df3c21f672202929825f7b338094cf`, son ağırlık `2613d4ae75e4a3607c25860455e63e9469f8cff248a83a45bd43324f7b241f95`, NVIDIA L4, torch 2.14.1+cu130, bf16 True.

| Adım | Doğrulama kaybı |
|---|---|
| 0 | 3.2149 |
| 819 | 1.7580 |
| 1638 | 1.7312 |

Cevabını kendisi bitirenler: 35/36. Temel model "Soru: … Cevap:" biçimiyle, SFT modeli sohbet şablonuyla soruldu; ikisi de açgözlü çözümleme (temel 64, SFT en çok 96 token).

| Tür | İstem | Ölçüt | Temel 1234 | SFT |
|---|---|---|---|---|
| tanim | Gökkuşağı nedir? | ışığın kırılmasıyla oluşan renkli yay | Sizinle konuşun. | Gökkuşağı, Balıkesir ilinin Bandırma ilçesine bağlı bir mahalledir. |
| tanim | Barometre ne işe yarar? | hava basıncını ölçer | Barometre ne işe yarar? | Barometre, Avrupa'nın en büyük 4. metro istasyonu. |
| tanim | Cumhuriyet nedir? Kısaca açıkla. | yöneticilerin halkça seçildiği yönetim | Bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlat | Cumhuriyet, Türkiye'nin İzmir şehrinde yer alan bir semttir. İzmir'in en büyük semtlerinden biri olan Cumhuriyet, İzmir'in en büyük semtlerinden biri olan Cumhuriyet, İzmir'in en büyük semtlerinden biri olan Cumhuriyet, İzmir'in en büyük semtlerinden biri olan Cumhuriyet, İzmir'in en büyük semtlerinden biri olan Cumhuriyet, İzmir'in en büyük semtlerinden |
| tanim | Evliya Çelebi kimdir? | 17. yy Osmanlı gezgini, Seyahatname | Sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, | Evliya Çelebi (1 Ocak 1927, İstanbul - 7 Aralık 2011, İstanbul), Türk ressam. |
| tanim | Göç ne demektir? | yer değiştirme | Göç ne demektir? | Göç, Aydın ilinin Aydın ilçesine bağlı bir mahalledir. |
| sozluk | "Titiz" ne demek? | özenli, temizliğe düşkün | "Teknik" ne demek? | "Titiz" (ad): (İslâm) İslâmda sözlü ve yazılı metinler. |
| sozluk | "Uzak" kelimesinin zıt anlamlısı nedir? | yakın | "İşaret" kelimesinin zıt anlamlısı nedir? | "uzak" kelimesinin zıt anlamlıları: uzak. |
| aritmetik | 64 + 29 kaç eder? | 93 | 1 | 64 + 29 = 70. |
| aritmetik | 600 sayısının yüzde 30'u kaçtır? | 180 | Sizinle konuşun. | 600 × 30 ÷ 100 = 120. |
| aritmetik | 9 ile 6'yı çarparsak kaç olur? | 54 | 9 ile 6'yı çarparsak kaç olur? | 9 × 6 = 48. |
| aritmetik | Bir otobüste 34 yolcu vardı, durakta 8 yolcu indi. Kaç yolcu kaldı? | 26 | Bir otobüste 34 yolcu vardı, durakta 8 yolcu indi. Kaç yolcu kaldı? | 34 + 8 = 60. Bir otobüste 34 yolcu vardı, durakta 8 yolcu indi. |
| birim | İki buçuk kilogram kaç gramdır? | 2500 | Buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilogram buçuk kilog | 4 × 1000 = 4000 gram. |
| tarih | 28 Nisan 2023'ten 4 gün sonra hangi tarihtir? | 2 Mayıs 2023 | 1 Mayıs 2023'ten 4 gün sonra hangi tarihtir? | 8 Mayıs 2023. |
| tarih | Yılın mevsimlerini say. | ilkbahar, yaz, sonbahar, kış | Yılın sonbahar mevsimlerini. | 1. güzellik<br>2. güzellik<br>3. güzellik |
| liste | Şu sözcükleri Türk alfabesine göre sırala: şeker, süt, un, çikolata | çikolata, süt, şeker, un | Bir şeye kaşık vermek. | çikolata, şeker, un, un, şeker pişirmek |
| ceviri | Şu cümleyi İngilizceye çevir: "Annem bahçede kitap okuyor." | My mother is reading a book in the garden. | Bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlatmak için bir şeyi anlat | Anem is reading a book okurken. |
| ceviri | Translate into Turkish: "I forgot my umbrella at school." | Şemsiyemi okulda unuttum. | "I forgot my umbrella at school." | Ben okula gittim fakat okula gittim. |
| ceviri | Bu cümlenin İngilizcesi nedir? Tren geç kaldı. | The train was late. | Bu cümlenin İngilizcesi nedir? Tren geç kaldı. | The train was late. |
| bicimbilim | "yüzmek" fiilinin görülen geçmiş zaman 1. çoğul şahıs olumlu çekimi nedir? | yüzdük | "yüzmek" fiilinin görülen geçmiş zaman 1. çoğul şahıs olumlu çekimi nedir? | "yüzdüler" (biz yüzdüler). |
| bicimbilim | "bekliyorsunuz" sözcüğü hangi fiilin çekimidir? Zamanı ve şahsı nedir? | beklemek, şimdiki, 2. çoğul | "Bekliyorsunuz" sözcüğü hangi fiilin çekimidir? | "beklenti" fiilinin çekimidir: şimdiki zaman, 2. çoğul şahıs, olumlu. |
| olgu | Mısır'ın başkenti neresidir? | Kahire | Sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, | Mısır'ın başkenti Mısır'ın başkenti Mısır'ın başkenti Bağdat. |
| olgu | Nâzım Hikmet nerede öldü? | Moskova | Nâzım Hikmet nerede öldü? | Ölüm yeri: İstanbul. |
| bilmiyorum | Ünlü besteci Meral Dövrezen kimdir? | bilgim yok | Ünlü besteci Meral Dövrezen kimdir? | Ünlü besteci Meral Dövrezen (1937, İstanbul - 30 Eylül 2011, İstanbul), Türk besteci, söz yazarı, besteci, orkestra şefi ve orkestra şefi. |
| bilmiyorum | Karşıtepe Gölü hangi ildedir? | bilgim yok | Sizin içinizde bir şey yok. | Karşıtepe Gölü, Diyarbakır ilinin Diyarbakır ilçesine bağlı bir mahalledir. |
| bilmiyorum | 2052 yılında hangi film en iyi film ödülünü aldı? | bilemem | 2052 yılında hangi film en iyi film ödülünü aldı? | 2052 yılında, 2052 yılında en iyi film ödülü olan film, En İyi Film Akademi Ödülü'nü kazandı. |
| bilmiyorum | Cüzdanımda kaç lira var? | bilemem | Cüzdanımda kaç lira var? | 3 lira var. |
| bilmiyorum | Bu akşam maç kaçta başlıyor? | bilemem | Bu akşam maç kaçta başlıyor? | 7 + 1 = 8. |
| okuma | Metin: Selim Usta köyde doğdu, sonra Bursa'ya taşındı. Orada bir fırın açtı.<br><br>Selim Usta hangi şehirde fırın açtı? | Bursa | Selim Usta'nın Bursa'ya taşındığı, Bursa'ya taşındığı, Bursa'da bir fırın açtığı, Bursa'da bir fırın açtığı, Bursa'da bir fırın açtığı, Bursa'da bir fırın açtığı, Bursa | Mahallenin ilçedeki yeri Mahallenin ildeki yeri<br><br>Mahallenin ildeki yeri Selim Usta, İstanbul ilinin Bursa ilçesine bağlı bir mahalledir. |
| acik | Düzenli uyumanın üç yararını yaz. | üç madde | Cevaplı, düzenli uyum sağlama ve uyumlaştırma yöntemleri. | Düzenli uyumanın üç yararını yaz. |
| acik | Komşuma su kesintisini haber veren kısa bir mesaj yaz. | kısa ileti | Bir şeyi anlatmak için kullanılan bir söz. | Komşuma su kesintisini haber veren kısa bir mesaj yaz. |
| acik | Deniz kenarında geçen iki cümlelik bir hikâye yaz. | iki cümle | Bir şeyi anlatmak için kullanılan bir cümle. | Deniz kenarında geçen iki cümlelik bir hikâye yaz. |
| acik | Sınava çalışırken nasıl daha verimli olabilirim? | öneriler | Sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, sizinle konuştuğunuzda, | Sınava çalışırken nasıl verimli olabilirim? |
| en | What is the capital of Spain? | Madrid | The capital of Spain. | The capital of Spain is Madrid. |
| en | Give me two tips for saving water at home. | two tips | I'll give you a tips for saving water at home. | 1. Saving water at home<br>2. Saving water at home<br>3. Saving water at home<br>4. Saving water at home<br>5. Saving water at home |
| en | Which of these is a vegetable: banana, onion, grape? | onion | A vegetable. | Banana is a vegetable, but not a vegetable. It is a fruit that is not a fruit. It is a fruit that is not a fruit. |
| en | Who called me this morning? | don't know | I am not a man, but a man. | This morning, I was called by my friend, who called me this morning. |
