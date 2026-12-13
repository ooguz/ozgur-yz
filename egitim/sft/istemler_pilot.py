# SPDX-License-Identifier: GPL-3.0-or-later
"""Pilot karşılaştırma istemleri (36): eğitim ve doğrulama karışımında olmayan talimatlar. (tür, talimat, beklenen/ölçüt)"""
ISTEMLER = [
    ("tanim", "Fotosentez nedir?", "bitkilerin ışıkla besin üretmesi"), ("tanim", "Mıknatıs nedir? Kısaca açıkla.", "demiri çeken cisim"),
    ("tanim", "Demokrasi ne demektir?", "halkın yönetimi"), ("tanim", "Bana Mimar Sinan hakkında kısa bilgi ver.", "Osmanlı mimarı, 16. yy"),
    ("tanim", "Yanardağ nasıl bir oluşumdur?", "lav püskürten"), ("sozluk", '"Cömert" ne demek?', "eli açık"), ("sozluk", '"Islak" kelimesinin zıt anlamlısı nedir?', "kuru"),
    ("aritmetik", "37 + 48 kaç eder?", "85"), ("aritmetik", "900 sayısının yüzde 20'si kaçtır?", "180"), ("aritmetik", "7 ile 8'in çarpımı nedir?", "56"),
    ("aritmetik", "Bir kutuda 12 kalem var. 5 kutuda kaç kalem olur?", "60"), ("birim", "Üç buçuk saat kaç dakikadır?", "210"),
    ("tarih", "10 Mart 2024'ten 5 gün sonra hangi tarihtir?", "15 Mart 2024"), ("tarih", "Haftanın günlerini sırayla yaz.", "Pazartesi…Pazar"),
    ("liste", "Şu sözcükleri Türk alfabesine göre sırala: zeytin, biber, çay, limon", "biber, çay, limon, zeytin"),
    ("ceviri", 'Şu cümleyi İngilizceye çevir: "Yarın kardeşimle pazara gideceğim."', "Tomorrow I will go to the market with my brother/sister."),
    ("ceviri", 'Translate into Turkish: "The old library closes at six."', "Eski kütüphane altıda kapanır."),
    ("ceviri", "Bu cümlenin İngilizcesi nedir? Çorba çok sıcaktı.", "The soup was very hot."),
    ("bicimbilim", '"gülmek" fiilinin şimdiki zaman 1. tekil şahıs olumlu çekimi nedir?', "gülüyorum"),
    ("bicimbilim", '"okuyacaksın" sözcüğü hangi fiilin çekimidir? Zamanı ve şahsı nedir?', "okumak, gelecek, 2. tekil"),
    ("olgu", "Japonya'nın başkenti neresidir?", "Tokyo"), ("olgu", "Mustafa Kemal Atatürk nerede doğdu?", "Selanik"),
    ("bilmiyorum", "Ünlü ressam Orhan Falkızer hakkında bilgi ver.", "bilgim yok"), ("bilmiyorum", "Dörtkavşut köyü nerede?", "bilgim yok"),
    ("bilmiyorum", "2041 yılında dünyanın en kalabalık şehri hangisiydi?", "bilemem"), ("bilmiyorum", "Dün akşam hangi filmi izledim?", "bilemem"),
    ("bilmiyorum", "Şu anda dışarısı kaç derece?", "bilemem"), ("bilmiyorum", '"Pelvurgan" ne anlama gelir?', "bilmiyorum"),
    ("acik", "Kitap okumanın üç yararını yaz.", "üç madde"), ("acik", "Sabah yürüyüşü için arkadaşıma kısa bir davet mesajı yaz.", "kısa ileti"),
    ("acik", "Yağmurlu bir gün hakkında iki cümle yaz.", "iki cümle"), ("acik", "Evde enerji tasarrufu için ne yapabilirim?", "öneriler"),
    ("en", "What is the capital of Italy?", "Rome"), ("en", "Give me three tips for learning a new language.", "three tips"),
    ("en", "Which of these is a fruit: carrot, apple, potato?", "apple"), ("en", "What did I have for breakfast today?", "don't know")]
