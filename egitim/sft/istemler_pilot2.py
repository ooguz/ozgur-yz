# SPDX-License-Identifier: GPL-3.0-or-later
"""Pilot karşılaştırma istemleri, 2. küme (36): v0.3 tasarlandıktan sonra yazıldı, eğitim ve doğrulama karışımında yok. (tür, talimat, beklenen/ölçüt)"""
ISTEMLER = [
    ("tanim", "Gökkuşağı nedir?", "ışığın kırılmasıyla oluşan renkli yay"), ("tanim", "Barometre ne işe yarar?", "hava basıncını ölçer"),
    ("tanim", "Cumhuriyet nedir? Kısaca açıkla.", "yöneticilerin halkça seçildiği yönetim"), ("tanim", "Evliya Çelebi kimdir?", "17. yy Osmanlı gezgini, Seyahatname"),
    ("tanim", "Göç ne demektir?", "yer değiştirme"), ("sozluk", '"Titiz" ne demek?', "özenli, temizliğe düşkün"), ("sozluk", '"Uzak" kelimesinin zıt anlamlısı nedir?', "yakın"),
    ("aritmetik", "64 + 29 kaç eder?", "93"), ("aritmetik", "600 sayısının yüzde 30'u kaçtır?", "180"), ("aritmetik", "9 ile 6'yı çarparsak kaç olur?", "54"),
    ("aritmetik", "Bir otobüste 34 yolcu vardı, durakta 8 yolcu indi. Kaç yolcu kaldı?", "26"), ("birim", "İki buçuk kilogram kaç gramdır?", "2500"),
    ("tarih", "28 Nisan 2023'ten 4 gün sonra hangi tarihtir?", "2 Mayıs 2023"), ("tarih", "Yılın mevsimlerini say.", "ilkbahar, yaz, sonbahar, kış"),
    ("liste", "Şu sözcükleri Türk alfabesine göre sırala: şeker, süt, un, çikolata", "çikolata, süt, şeker, un"),
    ("ceviri", 'Şu cümleyi İngilizceye çevir: "Annem bahçede kitap okuyor."', "My mother is reading a book in the garden."),
    ("ceviri", 'Translate into Turkish: "I forgot my umbrella at school."', "Şemsiyemi okulda unuttum."),
    ("ceviri", "Bu cümlenin İngilizcesi nedir? Tren geç kaldı.", "The train was late."),
    ("bicimbilim", '"yüzmek" fiilinin görülen geçmiş zaman 1. çoğul şahıs olumlu çekimi nedir?', "yüzdük"),
    ("bicimbilim", '"bekliyorsunuz" sözcüğü hangi fiilin çekimidir? Zamanı ve şahsı nedir?', "beklemek, şimdiki, 2. çoğul"),
    ("olgu", "Mısır'ın başkenti neresidir?", "Kahire"), ("olgu", "Nâzım Hikmet nerede öldü?", "Moskova"),
    ("bilmiyorum", "Ünlü besteci Meral Dövrezen kimdir?", "bilgim yok"), ("bilmiyorum", "Karşıtepe Gölü hangi ildedir?", "bilgim yok"),
    ("bilmiyorum", "2052 yılında hangi film en iyi film ödülünü aldı?", "bilemem"), ("bilmiyorum", "Cüzdanımda kaç lira var?", "bilemem"),
    ("bilmiyorum", "Bu akşam maç kaçta başlıyor?", "bilemem"), ("okuma", "Metin: Selim Usta köyde doğdu, sonra Bursa'ya taşındı. Orada bir fırın açtı.\n\nSelim Usta hangi şehirde fırın açtı?", "Bursa"),
    ("acik", "Düzenli uyumanın üç yararını yaz.", "üç madde"), ("acik", "Komşuma su kesintisini haber veren kısa bir mesaj yaz.", "kısa ileti"),
    ("acik", "Deniz kenarında geçen iki cümlelik bir hikâye yaz.", "iki cümle"), ("acik", "Sınava çalışırken nasıl daha verimli olabilirim?", "öneriler"),
    ("en", "What is the capital of Spain?", "Madrid"), ("en", "Give me two tips for saving water at home.", "two tips"),
    ("en", "Which of these is a vegetable: banana, onion, grape?", "onion"), ("en", "Who called me this morning?", "don't know")]
