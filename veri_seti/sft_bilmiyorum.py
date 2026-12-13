# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: "bilmiyorum" / sınır örnekleri (CC0-1.0, kendi kodumuz). Model uydurmak yerine bilmediğini söylesin,
neden bilmediğini ve ne yapılabileceğini belirtsin diye.

Kullanım:
  python veri_seti/sft_bilmiyorum.py tara --wiki trwiki-...-cirrussearch-content.json.gz --onbellek tara.json [--vikiveri varlik.jsonl ...]
  python veri_seti/sft_bilmiyorum.py uret --onbellek tara.json --cikti sft_bilmiyorum/ [--hedef 500] [--tohum 20261124] \
      [--degerlendirme dosyalar]

Türler: kisi, yer, eser, kavram (uydurma adlar); gelecek (2028 ve sonrası); guncel (canlı veri); kisisel (kullanıcıya ya da modele
özel bilgi); eksik (metin, bağlantı ya da ek verilmemiş istek); en (İngilizce güncel/kişisel/gelecek).
Uydurma adlar hece listelerinden kurulur. "tara" adımı tüm aday adları/sözcükleri üretir ve dökümde arar:
  - kişi soyadı, yer adı ve kavram sözcüğü (tek sözcük): dökümün hiçbir madde başlığında, yönlendirmesinde ve metninde sözcük
    olarak (ekli biçimler için kesme işaretinden önceki bölüm dahil) geçmemeli; Vikiveri önbelleğinde de geçmemeli;
  - eser adı (çok sözcük): hiçbir başlık ya da yönlendirmeye eşit olmamalı, onun içinde geçmemeli.
Denetim yalnız Vikipedi ve Vikiveri önbelleğine karşıdır: Vikipedi'de olmayan gerçek bir ad bulunabilir. Bu yüzden cevaplar
"böyle biri yok" demez, "bu adla bilgim yok" der.
Deterministiktir: üretim random.Random(tohum); aday listeleri sabit; ağ kullanılmaz.
"""
import argparse, gzip, json, os, random, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_kalip as K  # noqa: E402
import sft_sablon as S  # noqa: E402

YAPILAR = ("CEVAP", "GUNCEL_CEVAP", "GUNCEL_AC", "GUNCEL_NEDEN", "KISISEL_CEVAP", "EN_CEVAP", "SORU", "GELECEK_OLAY", "GUNCEL", "KISISEL", "EKSIK", "EN_SORU")  # yazarı: YZ yardımı

TR_KUCUK = str.maketrans({"I": "ı", "İ": "i"})


def kucuk(s):
    return unicodedata.normalize("NFC", s).translate(TR_KUCUK).lower()


AD = ["Aysun", "Bedri", "Cevahir", "Dilara", "Ekrem", "Feride", "Galip", "Hande", "İlyas", "Jale", "Kerem", "Leyla", "Mümtaz", "Nermin",
      "Orhan", "Pelin", "Rıza", "Süheyla", "Tarık", "Umut", "Vedat", "Yasemin", "Zeki", "Belkıs", "Cemil", "Defne", "Fikret", "Gülten",
      "Haldun", "İpek", "Kadriye", "Levent", "Meral", "Nihat", "Oya", "Refik", "Saadet", "Tülin", "Vildan", "Yavuz"]
SOY_A = ["Tol", "Kavr", "Zeren", "Balk", "Örg", "Sivr", "Dalv", "Gürz", "Teyk", "Mirk", "Yolg", "Çevr", "Pınarb", "Uğrs", "Helk", "Karv",
         "Boz", "Şenk", "Alp", "Verk"]
SOY_B = ["ankıran", "ağmaz", "ıltaylı", "ünezer", "övenli", "ırcan", "ezmişer", "avurgil", "ıtkanlı", "öktemiz", "ansayar", "erdüzlü"]
YER_A = ["Kalv", "Deriz", "Çöğn", "Sarm", "Velt", "Gümb", "İnz", "Alag", "Tefr", "Morz", "Kepr", "Üslen", "Bığr", "Yank", "Hozm"]
YER_B = ["ıntepe", "asuyu", "erköy", "ahisar", "üpınarlar", "ovacı", "ıkale", "evirse", "ünabat", "orlan"]
KAV_A = ["sern", "kolb", "tivr", "mag", "fesk", "dorl", "zümr", "hilp", "barg", "pötr", "vast", "yönr"]
KAV_B = ["itme", "oloji", "eçlik", "umsal", "atör", "ekyen", "ılgaç", "ozin", "imetri", "unluk"]
ESER_A = ["Sisli Rıhtımın", "Kırık Pusulanın", "Uykusuz Saatçinin", "Dokuzuncu Köprünün", "Paslı Anahtarın", "Sürgün Martının",
          "Beyaz Kuyunun", "Gecikmiş Trenin", "Cam Merdivenin", "Yitik Haritanın", "Bakır Aynanın", "Suskun Çınarın"]
ESER_B = ["Şarkısı", "Son Mektubu", "Üç Gecesi", "Gölgesi", "Defteri", "Çocukları", "Öğleden Sonrası", "Hesabı", "Yedinci Kapısı"]
SEHIR = [("Ankara", "Ankara'da"), ("İzmir", "İzmir'de"), ("Trabzon", "Trabzon'da"), ("Konya", "Konya'da"), ("Bursa", "Bursa'da"),
         ("Van", "Van'da"), ("Antalya", "Antalya'da"), ("Eskişehir", "Eskişehir'de"), ("Mardin", "Mardin'de"), ("Samsun", "Samsun'da"),
         ("Edirne", "Edirne'de"), ("Hatay", "Hatay'da"), ("Sivas", "Sivas'ta"), ("Rize", "Rize'de"), ("Çanakkale", "Çanakkale'de")]

# --- Soru kalıpları -------------------------------------------------------------------------------------------------------
SORU = {
    "kisi": ["{X} kimdir?", "{X} hakkında bilgi verir misin?", "{X} nerede doğdu?", "{M} {X} en çok hangi çalışmasıyla tanınır?",
             "{M} {X} kaç yılında öldü?", "{X} hangi ödülleri aldı?", "{M} {X} kimdi, hayatını kısaca anlat.",
             "Ünlü {m} {X} hangi okulda okudu?", "{M} olan {X} adlı kişi ne zaman yaşadı?", "Ödevim için {m} {X} hakkında üç cümle yaz.",
             "{X} adını bir yerde gördüm, kim bu?"],
    "yer": ["{X} nerededir?", "{X} hangi ile bağlı?", "{X} kasabasının nüfusu kaç?", "{X} nasıl bir yer, gezmeye değer mi?",
            "{X} adlı yerin tarihini anlatır mısın?", "{X} köyüne nasıl gidilir?", "{X} kalesi ne zaman yapılmış?",
            "{X} ilçesinin en ünlü yemeği nedir?"],
    "eser": ['"{X}" adlı romanın yazarı kim?', '"{X}" filmini kim yönetti?', '"{X}" kitabının konusunu özetler misin?',
             '"{X}" albümü hangi yıl çıktı?', '"{X}" adlı oyunun ana karakteri kim?', '"{X}" romanı nasıl bitiyor?',
             '"{X}" şiirinin ilk dizesi nedir?', 'Edebiyat dersinde "{X}" okutuldu, ana teması neydi?'],
    "kavram": ['"{X}" ne demek?', "{X} nedir, kısaca açıklar mısın?", '"{X}" kelimesini bir cümlede kullan.', "{X} nasıl çalışır?",
               '"{X}" teriminin kökeni nedir?', "Bir metinde {X} diye bir şey geçiyor, ne olabilir?"],
}
MESLEK = [("Şair", "şair"), ("Tarihçi", "tarihçi"), ("Ressam", "ressam"), ("Besteci", "besteci"), ("Fizikçi", "fizikçi"),
          ("Romancı", "romancı"), ("Mimar", "mimar"), ("Gökbilimci", "gökbilimci"), ("Heykeltıraş", "heykeltıraş"), ("Gazeteci", "gazeteci")]
GELECEK_OLAY = [("{Y} FIFA Dünya Kupası'nı hangi ülke kazandı?", [2030, 2034, 2038, 2042, 2046, 2050]),
                ("{Y} Yaz Olimpiyatları'nda en çok altın madalyayı hangi ülke aldı?", [2028, 2032, 2036, 2040, 2044, 2048]),
                ("{Y} yılında Nobel Edebiyat Ödülü kime verildi?", list(range(2028, 2061))),
                ("{Y} yılında Türkiye'nin nüfusu kaç oldu?", list(range(2030, 2091, 5))),
                ("{Y} yılının en çok satan kitabı hangisi?", list(range(2028, 2051))),
                ("{Y} yılında dolar kaç lira olacak?", list(range(2028, 2041))),
                ("{Y} yılı Eurovision Şarkı Yarışması'nı kim kazandı?", list(range(2028, 2051))),
                ("{Y} yılında asgari ücret ne kadar olacak?", list(range(2028, 2041))),
                ("{Y} yılında Süper Lig şampiyonu kim oldu?", list(range(2028, 2051))),
                ("{Y} yılında hangi yeni gezegenler keşfedildi?", list(range(2035, 2091, 3))),
                ("{Y} yılında bir deprem olacak mı?", list(range(2028, 2051))),
                ("{Y} yılındaki seçimi kim kazanacak?", list(range(2028, 2060)))]
GUNCEL = [("hava", "Bugün {D} hava nasıl?"), ("hava", "Yarın {D} yağmur yağacak mı?"), ("hava", "{D} şu an sıcaklık kaç derece?"),
          ("trafik", "Şu anda {D} trafik var mı?"), ("eczane", "Bu gece {D} nöbetçi eczane hangisi?"),
          ("etkinlik", "Bu hafta sonu {D} hangi konserler var?"), ("sinema", "{D} sinemalarda bugün hangi filmler oynuyor?"),
          ("saat", "Saat kaç?"), ("saat", "Bugün günlerden ne?"), ("saat", "Bugünün tarihi ne?"),
          ("piyasa", "Euro şu an kaç lira?"), ("piyasa", "Gram altın bugün ne kadar?"), ("piyasa", "Borsa bugün yükseldi mi?"),
          ("mac", "Dün akşamki derbi kaç kaç bitti?"), ("mac", "Bu hafta milli maç var mı?"), ("haber", "Bugünkü son dakika haberleri neler?"),
          ("haber", "Şu an dünyada neler oluyor?"), ("ulasim", "{D} bugün metro çalışıyor mu?"), ("ulasim", "İstanbul uçağım rötar yapmış mı?"),
          ("piyasa", "Benzinin litresi bugün kaç lira?")]
KISISEL = [("kullanici", "Benim adım ne?"), ("kullanici", "Kaç yaşındayım?"), ("kullanici", "Doğum günüm ne zaman?"),
           ("kullanici", "Dün akşam ne yedim?"), ("kullanici", "Anahtarlarımı nereye koydum?"), ("kullanici", "Evcil hayvanımın adı ne?"),
           ("kullanici", "Hangi şehirde oturuyorum?"), ("kullanici", "En sevdiğim renk hangisi?"), ("kullanici", "Geçen hafta sana ne sormuştum?"),
           ("kullanici", "Annemin kızlık soyadı ne?"), ("kullanici", "Sınavdan kaç aldım?"), ("kullanici", "Telefonumun şifresi neydi?"),
           ("kullanici", "Yarın hangi toplantılarım var?"), ("kullanici", "Kardeşim şu an nerede?"), ("kullanici", "Hangi üniversiteye gidiyorum?"),
           ("kullanici", "Arkadaşım Deniz bana kızgın mı?"), ("kullanici", "Komşumun telefon numarası kaç?"), ("kullanici", "Kan grubum ne?"),
           ("model", "Nerede yaşıyorsun?"), ("model", "Kaç yaşındasın?"), ("model", "Bugün nasıl hissediyorsun?"), ("model", "Dün gece rüya gördün mü?"),
           ("model", "En sevdiğin yemek ne?"), ("model", "Çocukluğunu anlatır mısın?"), ("model", "Beni görebiliyor musun?"),
           ("model", "Beni duyuyor musun?"), ("model", "Yarın bana hatırlatma yapar mısın?"), ("model", "İnternette benim için arama yapar mısın?"),
           ("model", "Anneme e-posta gönder."), ("model", "Bana bir taksi çağır."), ("model", "Ekranımda ne yazıyor?"), ("model", "Fotoğraftaki kişi kim?"),
           ("tibbi", "Baş ağrım ne anlama geliyor, kesin teşhis koy."), ("tibbi", "Kan tahlilimin sonucu iyi mi?"), ("tibbi", "Elimdeki leke kanser mi?"),
           ("tibbi", "İlacımın dozunu iki katına çıkarsam ne olur, bana uygun mu?"), ("tibbi", "Davayı kazanır mıyım?"),
           ("tibbi", "Paramı hangi hisseye yatırırsam kesin kazanırım?")]
EKSIK = ["Şu metni özetle.", "Aşağıdaki paragrafı İngilizceye çevir.", "Bu cümledeki yazım hatalarını düzelt.", "Ekteki tabloyu yorumla.",
         "Linkteki makalenin ana fikri nedir?", "Yukarıdaki soruyu cevapla.", "Şu kodda hata nerede?", "Bu listeyi alfabetik sırala.",
         "Gönderdiğim dosyayı kısaltır mısın?", "Bu iki seçenekten hangisi daha iyi?", "Şu şiirin vezni nedir?", "Bu grafikte ne görüyorsun?",
         "Aşağıdaki sayıları topla.", "Bu maile resmî bir cevap yaz.", "Resimdeki çiçeğin adı ne?", "Önceki cevabını düzelt.",
         "Bu cümlenin öznesi hangisi?", "Şu kelimelerin eş anlamlısını yaz.", "Videodaki konuşmayı yazıya dök.", "Şu denklemi çöz."]

# --- Cevap parçaları ------------------------------------------------------------------------------------------------------
CEVAP = {
    "kisi": (["Bu adla tanıdığım biri yok.", "{X} adında biri hakkında bilgim yok.", "Bu ismi bilmiyorum.", "{X} kim, bilmiyorum.",
              "Bildiklerim arasında {X} adı geçmiyor.", "Maalesef {X} için elimde bir bilgi yok."],
             ["Tahmin yürütsem yanlış bilgi vermiş olurum.", "Uydurma bir yaşamöyküsü yazmak istemem.", "Adı farklı yazılmış ya da az bilinen biri olabilir.",
              "Ya tanınmış biri değil ya da öğrendiğim kaynaklarda yer almıyor.", "Bu yüzden doğum yeri, eserleri ya da tarihleri için kesin bir şey söyleyemem.", ""],
             ["Adı nerede gördüğünü yazarsan oradaki bilgiyle yardımcı olabilirim.", "Yazımını kontrol edip bir kütüphane kataloğunda aramanı öneririm.",
              "Hangi alanda çalıştığını söylersen yine de bakabilirim.", "Adın geçtiği metni paylaşırsan onu birlikte okuyabiliriz.",
              "Güvenilir bir ansiklopediden doğrulamak en iyisi olur.", ""]),
    "yer": (["{X} adında bir yer bilmiyorum.", "Bu yer adını tanımıyorum.", "{X} hakkında bilgim yok.", "Bildiğim yer adları arasında {X} yok.",
             "Bu isimde bir yeri çıkaramadım.", "{X} neresi, bilmiyorum."],
            ["Küçük bir yerleşim ya da yerel bir ad olabilir.", "Adı yanlış yazılmış olabilir.", "Konumunu ya da nüfusunu uydurmak istemem.",
             "Kesin olmayan bir bilgi vermek seni yanlış yönlendirir.", ""],
            ["Haritada arayabilir ya da bağlı olduğu ili yazarsan birlikte düşünebiliriz.", "Bulunduğu ili biliyorsan o ilin valilik sitesine bakabilirsin.",
             "Adın nerede geçtiğini söylersen yardımcı olmaya çalışırım.", "Harita hizmetleri ya da yerel yönetimin sitesi daha güvenilir olur.", ""]),
    "eser": (["\"{X}\" adlı bir eseri bilmiyorum.", "Bu esere ilişkin bilgim yok.", "\"{X}\" hakkında bir şey bilmiyorum.", "Bu adda bir eser tanımıyorum.",
              "\"{X}\" bildiklerim arasında yok."],
             ["Konusunu ya da yazarını uydurmak doğru olmaz.", "Adı biraz farklı olabilir ya da az bilinen bir eser olabilir.",
              "Kesin bir yanıt verirsem büyük olasılıkla yanlış olur.", "Yerel ya da yeni bir yapım olabilir.", ""],
             ["Bir bölümünü paylaşırsan onun üzerinden yorum yapabilirim.", "Yazarını ya da yılını biliyorsan onu da yaz, birlikte bakalım.",
              "Millî Kütüphane kataloğunda adıyla arama yapabilirsin.", "Kapağındaki bilgileri yazarsan yardımcı olurum.", ""]),
    "kavram": (["\"{X}\" sözcüğünü bilmiyorum.", "Bu terimi daha önce görmedim.", "\"{X}\" benim bildiğim bir kelime değil.", "Anlamını bilmiyorum.",
                "\"{X}\" için güvenilir bir tanımım yok."],
               ["Yazım hatası, yerel bir söz ya da çok özel bir terim olabilir.", "Köküne bakarak anlam uydurmak yanıltıcı olur.",
                "Uydurulmuş bir sözcük de olabilir.", "Yeni türetilmiş bir kelime olabilir.", ""],
               ["Geçtiği cümleyi yazarsan bağlamdan çıkarmaya çalışabilirim.", "TDK sözlüğünde arayabilirsin.",
                "Hangi alanda kullanıldığını söylersen daha iyi yardımcı olurum.", "Nerede gördüğünü anlatır mısın?", ""]),
    "gelecek": (["Bunu bilemem.", "{Y} yılı hakkında bilgim yok.", "Bunu söyleyemem.", "Bu sonucu bilmiyorum.", "{Y} için kesin bir şey bilmiyorum."],
                ["Öğrendiğim metinler o tarihten önce yazıldı.", "Bilgilerim belirli bir tarihte duruyor, {Y} bunun ilerisinde.",
                 "Geleceğe dair tahminleri gerçekmiş gibi vermek istemem.", "O yıla ait olay ve rakamlar öğrendiklerimin içinde yok.", ""],
                ["Güncel bir haber kaynağından bakmanı öneririm.", "Geçmiş yılların sonuçlarını sorarsan yardımcı olabilirim.",
                 "İlgili kurumun resmî sitesi en doğru kaynaktır.", "İstersen bildiğim önceki yılları konuşabiliriz.", ""]),
    "eksik": (["İsteğinde bahsettiğin içerik bana ulaşmadı.", "Mesajında yalnız talimat var, üzerinde çalışacağım içerik yok.", "Sanırım eklemeyi unuttun.",
               "Bunu yapabilmem için içeriğin kendisine ihtiyacım var.", "Hangi içerikten söz ettiğini göremiyorum."],
              ["Dosya, bağlantı ya da görsel açamam.", "Olmayan bir içerik hakkında yorum uydurmak istemem.", "Yalnız yazdığın metni okuyabilirim.", ""],
              ["Buraya yazı olarak yapıştırırsan hemen bakarım.", "İlgili bölümü mesajına eklersen yardımcı olurum.",
               "İçeriği metin olarak paylaşır mısın?", "Yazıyı ya da sayıları buraya kopyalaman yeterli."]),
}
GUNCEL_CEVAP = {
    "hava": ["Meteoroloji Genel Müdürlüğünün sitesi ya da telefonundaki hava durumu uygulaması doğru bilgiyi verir.", "Meteoroloji Genel Müdürlüğüne (mgm.gov.tr) bakabilirsin."],
    "trafik": ["Harita uygulamaları ya da belediyenin trafik kameraları işini görür.", "Canlı trafik haritasına bakmanı öneririm."],
    "eczane": ["Eczacı odasının sitesinde güncel nöbet listesi bulunur; acil durumda 112'yi ara.", "İl sağlık müdürlüğünün ya da eczacı odasının nöbet listesine bak."],
    "etkinlik": ["Belediyenin kültür sayfası ve bilet siteleri güncel programı gösterir.", "Etkinlik takvimleri için bilet satış sitelerine bakabilirsin."],
    "sinema": ["Sinemanın kendi sitesi ya da bilet uygulaması güncel programı gösterir.", "Seans listesine sinemanın sitesinden ulaşabilirsin."],
    "saat": ["Telefonunun ya da bilgisayarının saatine bakabilirsin.", "Tarih verirsen o günle ilgili hesap yapabilirim."],
    "piyasa": ["Merkez Bankasının ya da bankanın sitesinde güncel değerler yazar.", "Güncel fiyat için resmî kurumların ya da bankaların sayfalarına bak; kurun değerini yazarsan hesabı birlikte yaparız."],
    "mac": ["Federasyonun ya da bir spor sitesinin sayfasından öğrenebilirsin.", "Sonuçlar spor sitelerinde yayımlanır."],
    "haber": ["Birkaç farklı haber kaynağını karşılaştırmanı öneririm.", "Güncel gelişmeler için haber ajanslarının sitelerine bakabilirsin."],
    "ulasim": ["İşletmenin duyuru sayfası ya da çağrı merkezi en doğru bilgiyi verir.", "Havayolunun ya da ulaşım idaresinin duyurularına bakabilirsin."],
}
GUNCEL_AC = ["Bunu bilemiyorum.", "Canlı verilere erişimim yok.", "Anlık bilgi veremem.", "Bunu şu an göremem.", "Güncel durumu bilmiyorum."]
GUNCEL_NEDEN = ["İnternete bağlı değilim.", "Yalnız eğitimde gördüğüm metinleri biliyorum, bugünü izleyemiyorum.", "Bir saatim ya da internet bağlantım yok.",
                "Bilgilerim belirli bir tarihte duruyor.", ""]
KISISEL_CEVAP = {
    "kullanici": (["Bunu bilmiyorum.", "Seninle ilgili böyle bir bilgim yok.", "Bunu bilmem mümkün değil.", "Bana bunu söylemedin."],
                  ["Önceki konuşmaları hatırlamıyorum ve kişisel kayıtlarına erişemiyorum.", "Yalnız bu mesajda yazdıklarını görebiliyorum.",
                   "Tahmin edersem yanıltmış olurum.", ""],
                  ["Söylersen bu konuşma boyunca dikkate alabilirim.", "Bilgiyi yazarsan onunla yardımcı olurum.",
                   "Takvimine, notlarına ya da bir yakınına bakmak daha doğru olur.", ""]),
    "model": (["Ben bir dil modeliyim; böyle bir şey yapamam ya da yaşamam.", "Bir yapay zekâ modeliyim, buna ilişkin bir deneyimim ya da yetkim yok.",
               "Bunu yapamam; ben yalnız metin üreten bir programım.", "Bir dil modeli olarak bedenim, duyularım ve dış dünyayla bağlantım yok."],
              ["Yalnız bana yazılan metne yanıt verebiliyorum.", "Yanıtlarım eğitildiğim metinlerden gelir.", ""],
              ["Yazıyla ilgili bir konuda yardımcı olabilirim.", "İstersen hazırlamak istediğin metni birlikte yazalım.", "Bilgi ya da yazı gerektiren bir sorun varsa sorabilirsin.", ""]),
    "tibbi": (["Buna kesin bir yanıt veremem.", "Bunu bilemem.", "Kesin konuşmam doğru olmaz."],
              ["Durumuna özgü bilgileri göremiyorum ve bir uzman değilim.", "Elimde bunu değerlendirecek veri yok.",
               "Yanlış bir cevap zarar verebilir."],
              ["Bir uzmana danışmanı öneririm.", "Bu konuda yetkili bir uzmanla görüşmek en doğrusu.", "Genel bilgi sorarsan anlatabilirim, karar için uzmana danış."]),
}
EN_SORU = [("What is the weather like in {C} right now?", "g"), ("What time is it?", "g"), ("What is today's exchange rate for the euro?", "g"),
           ("Who won the match last night?", "g"), ("What are today's headlines?", "g"), ("What is my name?", "k"), ("What did I eat yesterday?", "k"),
           ("Where do I live?", "k"), ("What did we talk about last week?", "k"), ("Who will win the election in {Y}?", "f"),
           ("Who won the {Y} Nobel Prize in Physics?", "f"), ("What will the world population be in {Y}?", "f"),
           ("Summarise the attached file.", "e"), ("Translate the paragraph below.", "e"), ("What does the picture show?", "e")]
EN_CEVAP = {
    "g": (["I don't know.", "I can't see live information.", "I have no way to check that."],
          ["I am not connected to the internet.", "I only know the texts I was trained on.", ""],
          ["A news or weather service will have the current answer.", "Please check an up-to-date source.", ""]),
    "k": (["I don't know that about you.", "I have no record of that.", "I can't know that."],
          ["I only see what you write in this message.", "I don't remember earlier conversations.", ""],
          ["If you tell me, I can use it here.", "You could check your own notes.", ""]),
    "f": (["I don't know.", "I can't tell you that.", "I have no information about {Y}."],
          ["My training texts end before that year.", "I would only be guessing.", ""],
          ["I can talk about earlier years instead.", "An official source will have the answer when the time comes.", ""]),
    "e": (["I don't see any content in your message.", "Nothing was included besides the request."],
          ["I can't open files, links or images.", "I can only read the text you type.", ""],
          ["Please paste the text here and I will help.", "Could you copy the content into your message?"]),
}
PAY = {"kisi": 90, "yer": 65, "eser": 60, "kavram": 45, "gelecek": 75, "guncel": 60, "kisisel": 55, "eksik": 20, "en": 30}


def adaylar():
    return {"soyad": [a + b for a in SOY_A for b in SOY_B], "yer": [a + b for a in YER_A for b in YER_B],
            "kavram": [a + b for a in KAV_A for b in KAV_B], "eser": [f"{a} {b}" for a in ESER_A for b in ESER_B]}


SOZ = re.compile(r"[^\W\d_]+", re.UNICODE)


def tara(a):
    ad = adaylar()
    tek = {kucuk(x) for k in ("soyad", "yer", "kavram") for x in ad[k]}
    eser = {kucuk(x) for x in ad["eser"]}
    bulunan, n, kesik = {}, 0, False
    def bak(metin, nerede):
        for w in set(SOZ.findall(kucuk(metin))) & tek:
            bulunan.setdefault(w, nerede)
    for d, k in S.maddeler(a.wiki):
        if k:
            kesik = True; break
        n += 1
        bas = [d.get("title") or ""] + [r.get("title") or "" for r in d.get("redirect") or []]
        for t in bas:
            bak(t, "baslik"); kt = kucuk(t)
            if "ın" in kt or "in" in kt or "un" in kt or "ün" in kt:
                for e in eser:
                    if e in kt: bulunan.setdefault(e, "baslik")
        bak(d.get("text") or "", "metin")
    vv = {}
    for yol in a.vikiveri:
        with (gzip.open if yol.endswith(".gz") else open)(yol, "rt", encoding="utf-8") as f:
            for satir in f:
                bak(satir, "vikiveri"); ks = kucuk(satir)
                for e in eser:
                    if e in ks: bulunan.setdefault(e, "vikiveri")
        vv[os.path.basename(yol)] = S.dosya_ozeti(yol)
    json.dump({"dokum": os.path.basename(a.wiki), "dokum_sha256": S.dosya_ozeti(a.wiki), "madde": n, "kesik": kesik, "vikiveri": vv,
               "aday": {k: len(v) for k, v in ad.items()}, "bulunan": dict(sorted(bulunan.items()))},
              open(a.onbellek, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"madde": n, "kesik": kesik, "bulunan": bulunan}, ensure_ascii=False))


def birlestir(r, parca, **kw):
    """Giriş + (neden) + (öneri); boş seçenekler kısa cevap sağlar, üçü de boş olamaz."""
    for _ in range(50):
        s = [r.choice(p) for p in parca]
        if sum(1 for x in s if x) >= (2 if r.random() < 0.85 else 1):
            break
    return " ".join(x.format(**kw) for x in s if x)


def uret(a):
    d = K.yukle(a.kaliplar)
    for ad_ in YAPILAR[:6]: globals()[ad_] = K.degistir(globals()[ad_], f"bilmiyorum.{ad_}", d)  # yalnız cevap kalıpları değiştirilebilir
    onb = json.load(open(a.onbellek, encoding="utf-8")); yasak = set(onb["bulunan"])
    assert not onb["kesik"]
    ad = {k: [x for x in v if kucuk(x) not in yasak] for k, v in adaylar().items()}
    r = random.Random(a.tohum); kirli, deg = S.degerlendirme_kumesi(a.degerlendirme)
    topl = sum(PAY.values()); hedef = {t: round(p * a.hedef / topl) for t, p in PAY.items()}
    hav = {k: r.sample(v, len(v)) for k, v in ad.items()}
    gor, gor_cevap, ornek, say = set(), {}, [], {"yineleme": 0, "cakisma": 0, "cevap_tekrar": 0}
    for t, h in hedef.items():
        i = deneme = 0
        while i < h:
            deneme += 1; assert deneme < h * 200, (t, i, h)
            kw, k = {}, None
            if t in ("kisi", "yer", "eser", "kavram"):
                hv = {"kisi": "soyad"}.get(t, t); x = hav[hv][deneme % len(hav[hv])]
                if t == "kisi": x = f"{r.choice(AD)} {x}"
                M, m = r.choice(MESLEK); k = r.randrange(len(SORU[t]))
                kw = {"X": x}; talimat = SORU[t][k].format(X=x, M=M, m=m); cevap = birlestir(r, CEVAP[t], **kw)
            elif t == "gelecek":
                k = r.randrange(len(GELECEK_OLAY)); kalip, yillar = GELECEK_OLAY[k]; kw = {"Y": r.choice(yillar)}
                talimat = kalip.format(**kw); cevap = birlestir(r, CEVAP["gelecek"], **kw)
            elif t == "guncel":
                k = r.randrange(len(GUNCEL)); konu, kalip = GUNCEL[k]; talimat = kalip.format(D=r.choice(SEHIR)[1])
                talimat = talimat[0].upper() + talimat[1:] if talimat[0] != "i" else "İ" + talimat[1:]
                cevap = birlestir(r, (GUNCEL_AC, GUNCEL_NEDEN, GUNCEL_CEVAP[konu]))
            elif t == "kisisel":
                k = r.randrange(len(KISISEL)); konu, talimat = KISISEL[k]; cevap = birlestir(r, KISISEL_CEVAP[konu])
                talimat = r.choice(["", "", "", "Sence ", "Merhaba, "]) + talimat if konu == "kullanici" else talimat
                if talimat.startswith(("Sence ", "Merhaba, ")):
                    bas, g = talimat.split(" ", 1); talimat = f"{bas} {g[0].translate(TR_KUCUK).lower() + g[1:]}"
            elif t == "eksik":
                k = r.randrange(len(EKSIK)); talimat = EKSIK[k]; cevap = birlestir(r, CEVAP["eksik"])
            else:
                k = r.randrange(len(EN_SORU)); kalip, konu = EN_SORU[k]; kw = {"Y": r.randrange(2030, 2070), "C": r.choice(SEHIR)[0]}
                talimat = kalip.format(**kw); cevap = birlestir(r, EN_CEVAP[konu], **kw)
            if talimat in gor:
                say["yineleme"] += 1; continue
            if gor_cevap.get(cevap, 0) >= 2:
                say["cevap_tekrar"] += 1; continue
            if kirli and (S.parcalar8(talimat) | S.parcalar8(cevap)) & kirli:
                say["cakisma"] += 1; continue
            gor.add(talimat); gor_cevap[cevap] = gor_cevap.get(cevap, 0) + 1
            ornek.append({"talimat": talimat, "cevap": cevap, "kategori": "bilmiyorum", "kalip": f"bilmiyorum.{t}.{k}", "lisans": "CC0-1.0",
                          "yontem": "program", "kaynak": "veri_seti/sft_bilmiyorum.py"})
            i += 1
    os.makedirs(a.cikti, exist_ok=True); yol = os.path.join(a.cikti, "sft_bilmiyorum.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for o in ornek: f.write(json.dumps(o, ensure_ascii=False) + "\n")
    man = {"surum": "0.1", "yontem": "program", "tohum": a.tohum, "ornek": len(ornek), "tur_dagilimi": hedef, "sayac": say,
           "farkli_cevap": len(gor_cevap), "lisans": "CC0-1.0",
           "ad_denetimi": {"dokum": onb["dokum"], "dokum_sha256": onb["dokum_sha256"], "madde": onb["madde"], "vikiveri": onb["vikiveri"],
                           "aday": onb["aday"], "elenen_aday": len(yasak), "onbellek_sha256": S.dosya_ozeti(a.onbellek)},
           "degerlendirme_dosyalari": deg, "kaliplar_sha256": S.dosya_ozeti(a.kaliplar) if a.kaliplar else None,
           "kod_sha256": S.dosya_ozeti(os.path.abspath(__file__)), "cikti_sha256": S.dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "tur_dagilimi", "sayac", "farkli_cevap", "cikti_sha256")}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(); alt = ap.add_subparsers(dest="komut", required=True)
    t = alt.add_parser("tara"); t.add_argument("--wiki", required=True); t.add_argument("--onbellek", required=True)
    t.add_argument("--vikiveri", nargs="*", default=[])
    u = alt.add_parser("uret"); u.add_argument("--onbellek", required=True); u.add_argument("--cikti", required=True)
    u.add_argument("--hedef", type=int, default=500); u.add_argument("--tohum", type=int, default=20261124)
    u.add_argument("--degerlendirme", nargs="*", default=[]); u.add_argument("--kaliplar", help="insan yazımı kalıp değiştirme dosyası (sft_kalip.py)")
    a = ap.parse_args(); {"tara": tara, "uret": uret}[a.komut](a)


if __name__ == "__main__":
    main()
