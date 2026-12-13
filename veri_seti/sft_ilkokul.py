# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: ilkokul düzeyi görevler ve yapılabilir küçük yazı istekleri (CC0-1.0, kendi kodumuz; dış veri yok).

Kullanım: python veri_seti/sft_ilkokul.py --cikti sft_ilkokul/ [--hedef 2600] [--tohum 20261125] [--disla istemler.py]
Türler: dört işlem (1-3 basamak, çoğunda ara adımlı), sözlü problemler, yüzde/yarım/çift-tek/karşılaştırma, birimler (buçuklu saat dahil),
takvim (gün ve ay sırası, kısa tarih hesabı, saat), sayı okunuşu, listeler; kısa mesaj (davet, teşekkür, özür, hatırlatma, kutlama) ve
"dört meyve say" gibi yapılabilir istekler (aşırı redde karşı). Cevaplar hesaplanır ya da boşluk doldurmalı kalıptan kurulur; dil modeli
çıktısı yoktur (kalıplar YZ yardımıyla yazılmış kodun parçasıdır). --disla: pilot istemleriyle birebir aynı talimatlar ve oradaki sayı
çiftleri (37+48, 7×8, 900/%20, 12 kalem × 5) üretilmez. Deterministik: random.Random(tohum).
"""
import argparse, datetime, hashlib, json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_kalip as K  # noqa: E402
import sft_program as P  # noqa: E402
from sft_program import ek, sayi_yaz, tarih_yaz, AYLAR, GUNLER  # noqa: E402

KISI = [("Ayşe", "Ayşe'ye", "Ayşe'nin"), ("Mehmet", "Mehmet'e", "Mehmet'in"), ("Zeynep", "Zeynep'e", "Zeynep'in"), ("Elif", "Elif'e", "Elif'in"),
        ("Ahmet", "Ahmet'e", "Ahmet'in"), ("Fatma", "Fatma'ya", "Fatma'nın"), ("Emre", "Emre'ye", "Emre'nin"), ("Selin", "Selin'e", "Selin'in"),
        ("Burak", "Burak'a", "Burak'ın"), ("Deniz", "Deniz'e", "Deniz'in"), ("Can", "Can'a", "Can'ın"), ("Ece", "Ece'ye", "Ece'nin"),
        ("Murat", "Murat'a", "Murat'ın"), ("Hasan", "Hasan'a", "Hasan'ın")]
NESNE = ["kalem", "elma", "bilye", "kitap", "ceviz", "defter", "balon", "yumurta", "boncuk", "portakal", "kurabiye", "çiçek"]
KAP = ["kutuda", "sepette", "torbada", "rafta", "poşette", "tabakta"]
BIRLER = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
KUME = {"meyve": ["elma", "armut", "çilek", "üzüm", "kiraz", "şeftali", "incir", "muz", "ayva", "dut", "erik", "nar", "kayısı", "portakal"],
        "sebze": ["domates", "biber", "patlıcan", "kabak", "havuç", "ıspanak", "pırasa", "soğan", "patates", "lahana", "bezelye", "marul"],
        "hayvan": ["kedi", "köpek", "inek", "koyun", "tavşan", "tilki", "geyik", "ayı", "kartal", "kaplumbağa", "balina", "karınca"],
        "renk": ["kırmızı", "mavi", "sarı", "yeşil", "mor", "turuncu", "siyah", "beyaz", "pembe", "gri"],
        "il": ["Ankara", "İzmir", "Bursa", "Konya", "Van", "Trabzon", "Edirne", "Muğla", "Sivas", "Antalya"],
        "meslek": ["öğretmen", "doktor", "marangoz", "aşçı", "çiftçi", "mimar", "terzi", "şoför", "hemşire", "fırıncı"],
        "okul eşyası": ["kalem", "silgi", "defter", "çanta", "cetvel", "kitap", "kalemtıraş", "boya kalemi"],
        "taşıt": ["otobüs", "tren", "bisiklet", "gemi", "uçak", "kamyon", "tramvay", "vapur", "motosiklet"]}
KUME_ADI = {"meyve": "meyve", "sebze": "sebze", "hayvan": "hayvan", "renk": "renk", "il": "Türkiye'den il", "meslek": "meslek",
            "okul eşyası": "okul eşyası", "taşıt": "taşıt"}
ETKINLIK = [("sabah yürüyüşü", "birlikte yürüyüş yapalım"), ("kahvaltı", "birlikte kahvaltı yapalım"), ("piknik", "piknik yapalım"),
            ("sinema", "sinemaya gidelim"), ("doğum günü yemeği", "doğum günümü birlikte kutlayalım"), ("bisiklet turu", "bisiklete binelim"),
            ("satranç maçı", "satranç oynayalım"), ("kitap kulübü", "kitap kulübünde buluşalım"), ("fidan dikimi", "birlikte fidan dikelim")]
YERLER = ["park", "sahil", "kütüphane", "meydan", "okulun önü", "kafe", "bahçe", "durağın yanı"]
# Mesaj kalıpları (yazarı: YZ yardımı). İnsan yazımıyla değiştirmek için --kaliplar; kimlikler ilkokul.MESAJ.… (bkz. sft_kalip.py)
MESAJ = {
    "selam": ["Merhaba {ad},", "Selam {ad},", "Sevgili {ad},"],
    "kapanis": ["Görüşmek üzere!", "Sevgiler.", "Haber ver, olur mu?", "Cevabını bekliyorum."],
    "davet": {"istem": ["{ade} {e} için kısa bir davet mesajı yaz.", "Arkadaşım {ad} için {e} daveti yazar mısın? Gün: {g}, saat: {sa}.",
                        "{E} için {ade} gönderilecek bir davet hazırla."],
              "govde": ["{g} günü saat {sa}.00 için uygunsan {ey}. Buluşma yeri: {y}. Katılırsan çok sevinirim.",
                        "{g} günü saat {sa}.00 için {e} planladık; seni de aramızda görmek isteriz. Buluşma yeri: {y}."]},
    "tesekkur": {"istem": ("{ade} yardımı için bir teşekkür mesajı yaz.", "{ade} hediyesi için kısa bir teşekkür yazısı hazırla."),
                 "govde": ("yardımın için çok teşekkür ederim.", "hediyen için çok teşekkür ederim."),
                 "ek": ["Beni çok mutlu ettin.", "İyi ki varsın.", "Bu inceliğini unutmayacağım."], "son": ("Sevgiler.",)},
    "ozur": {"istem": ("{ade} toplantıya geç kalacağımı bildiren kısa bir mesaj yaz.", "{ade} buluşmaya gelemeyeceğimi söyleyen nazik bir mesaj yaz."),
             "govde": ("kusura bakma, toplantıya yaklaşık {dk} dakika geç kalacağım. Siz başlayabilirsiniz.",
                       "çok üzgünüm, buluşmaya gelemeyeceğim. Uygun olursan {g} günü görüşelim."), "son": ("Anlayışın için teşekkürler.",)},
    "hatirlatma": {"istem": ("{ade} {g} günkü {e} için bir hatırlatma mesajı yaz.",),
                   "govde": ("{g} günü saat {sa}.00 için planladığımız {e} etkinliğini hatırlatmak istedim. Buluşma yeri: {y}.",), "son": ("Görüşmek üzere!",)},
    "kutlama": {"istem": ("{ade} doğum günü mesajı yaz.", "{ade} yeni işi için kutlama mesajı yaz.", "{ade} sınavı kazandığı için tebrik mesajı yaz."),
                "govde": ("doğum günün kutlu olsun! Yeni yaşın sana sağlık ve mutluluk getirsin.", "yeni işin hayırlı olsun! Başarılarının devamını dilerim.",
                          "sınavı kazandığın için seni yürekten kutlarım. Emeğinin karşılığını aldın."), "son": ("Sevgiler.",)},
    "liste": {"istem": ["Şunlardan bir alışveriş listesi hazırla: {l}", "{l} alınacak; bunu alışveriş listesi olarak yaz."], "baslik": ("Alışveriş listesi:",)},
}
MEVSIM = ["ilkbahar", "yaz", "sonbahar", "kış"]
YASAK_CIFT = {("+", 37, 48), ("+", 48, 37), ("*", 7, 8), ("*", 8, 7), ("*", 12, 5), ("*", 5, 12), ("%", 900, 20)}


def oku(n):
    assert 0 <= n < 1000
    if n < 10: return BIRLER[n]
    s = []
    if n >= 100: s += ([BIRLER[n // 100]] if n >= 200 else []) + ["yüz"]
    if n % 100 >= 10: s.append(ONLAR[n % 100 // 10])
    if n % 10: s.append(BIRLER[n % 10])
    return " ".join(s)


def buyuk(s):
    return ("İ" if s[0] == "i" else "I" if s[0] == "ı" else s[0].upper()) + s[1:]


def topla_adim(a, b):
    """İki basamaklı toplamı onluk ve birliklerle gösterir."""
    oa, ba, ob, bb = a // 10 * 10, a % 10, b // 10 * 10, b % 10
    return f"Onluklar: {oa} + {ob} = {oa + ob}. Birlikler: {ba} + {bb} = {ba + bb}. Toplam: {oa + ob} + {ba + bb} = {a + b}."


def uret(r):
    turler = ["topla", "topla", "cikar", "carp", "carp", "bol", "problem", "problem", "problem", "yuzde", "yari", "karsilastir", "ciftek", "orunt",
              "birim", "birim", "gun", "ay", "tarih", "saat", "oku", "rakam", "say", "say", "mesaj", "mesaj", "mesaj", "sirala"]
    i = 0
    while True:
        t = turler[i % len(turler)]; i += 1
        if t == "topla":
            m = r.choice([20, 100, 100, 1000]); a, b = r.randint(1, m - 1), r.randint(1, m - 1)
            if ("+", a, b) in YASAK_CIFT: continue
            k = r.randrange(5); s = [f"{a} + {b} kaç eder?", f"{a} + {b} = ?", f"{a} ile {ek(b, 'in')} toplamı kaçtır?", f"{ek(a, 'e')} {b} eklersek kaç olur?",
                                     f"{buyuk(oku(a))} artı {oku(b)} kaç eder?"][k]
            c = f"{a} + {b} = {a + b}."
            if 10 <= a < 100 and 10 <= b < 100 and r.random() < 0.6: c = topla_adim(a, b)
            yield "aritmetik.topla", k, s, c
        elif t == "cikar":
            m = r.choice([20, 100, 100, 1000]); a = r.randint(2, m - 1); b = r.randint(1, a); k = r.randrange(4)
            yield "aritmetik.cikar", k, [f"{a} − {b} kaç eder?", f"{a} - {b} = ?", f"{ek(a, 'den')} {b} çıkarsa kaç kalır?", f"{buyuk(oku(a))} eksi {oku(b)} kaçtır?"][k], \
                f"{a} − {b} = {a - b}."
        elif t == "carp":
            a, b = r.randint(1, 12), r.randint(1, 12)
            if ("*", a, b) in YASAK_CIFT: continue
            k = r.randrange(4); yield "aritmetik.carp", k, [f"{a} × {b} kaç eder?", f"{a} çarpı {b} kaçtır?", f"{a} kere {b} kaç eder?", f"{a} ile {ek(b, 'in')} çarpımı kaçtır?"][k], f"{a} × {b} = {a * b}."
        elif t == "bol":
            b, q = r.randint(2, 12), r.randint(1, 12); k = r.randrange(3)
            yield "aritmetik.bol", k, [f"{b * q} ÷ {b} kaç eder?", f"{ek(b * q, 'i')} {ek(b, 'e')} bölersek kaç olur?", f"{b * q} bölü {b} kaçtır?"][k], f"{b * q} ÷ {b} = {q}."
        elif t == "problem":
            (k1, _, _), (k2, k2e, k2in) = r.sample(KISI, 2); n = r.choice(NESNE); kap = r.choice(KAP); u = r.randrange(8)
            if u == 0: a, b = r.randint(2, 60), r.randint(1, 40); s, c = f"{k1} {a} {n} topladı, sonra {b} {n} daha buldu. Kaç {n} oldu?", f"{a} + {b} = {a + b}. {k1} toplam {a + b} {n} topladı."
            elif u == 1: a = r.randint(5, 80); b = r.randint(1, a - 1); s, c = f"{k1} {a} {n} biriktirdi. {b} tanesini {k2e} verdi. Kaç {n} kaldı?", f"{a} − {b} = {a - b}. {a - b} {n} kaldı."
            elif u == 2:
                a, b = r.randint(2, 12), r.randint(2, 12)
                if ("*", a, b) in YASAK_CIFT and n == "kalem": continue
                s, c = f"Bir {kap} {a} {n} var. {b} {kap} kaç {n} olur?", f"{a} × {b} = {a * b}. Toplam {a * b} {n} olur."
            elif u == 3: b, q = r.randint(2, 10), r.randint(2, 12); s, c = f"{b * q} {n} {b} çocuğa eşit paylaştırılırsa her birine kaç {n} düşer?", f"{b * q} ÷ {b} = {q}. Her çocuğa {q} {n} düşer."
            elif u == 4: a, b, d = r.randint(2, 30), r.randint(2, 30), r.randint(2, 30); s, c = f"Bir sınıfta {a} kız, {b} erkek öğrenci var. {d} öğrenci daha gelirse kaç öğrenci olur?", f"{a} + {b} + {d} = {a + b + d}. Sınıfta {a + b + d} öğrenci olur."
            elif u == 5: f, a = r.randint(2, 40), r.randint(2, 9); p = f * a + r.randint(1, 50); s, c = f"Tanesi {f} lira olan defterden {a} tane alıp {p} lira verirsem kaç lira para üstü alırım?", f"Tutar: {f} × {a} = {f * a} lira. Para üstü: {p} − {f * a} = {p - f * a} lira."
            elif u == 6: a, b = r.randint(6, 50), r.randint(1, 20); s, c = f"{k1} {a} yaşında. {k2} ondan {b} yaş büyük. {k2} kaç yaşındadır?", f"{a} + {b} = {a + b}. {k2} {a + b} yaşındadır."
            else: a, b = r.randint(2, 20), r.randint(2, 7); s, c = f"{k1} her gün {a} sayfa okuyor. {b} günde kaç sayfa okur?", f"{a} × {b} = {a * b}. {b} günde {a * b} sayfa okur."
            yield "problem", u, s, c
        elif t == "yuzde":
            p = r.choice([10, 20, 25, 50, 75]); a = r.randint(1, 10) * (100 if p in (10, 20, 25, 75) else 10)
            if ("%", a, p) in YASAK_CIFT: continue
            k = r.randrange(3); yield "aritmetik.yuzde", k, [f"{ek(a, 'in')} yüzde {ek(p, 'si')} kaçtır?", f"{a} sayısının %{ek(p, 'si')} kaç eder?", f"{a} liranın yüzde {ek(p, 'si')} kaç liradır?"][k], \
                f"{a} × {p} ÷ 100 = {a * p // 100}." + (f" {a * p // 100} lira." if k == 2 else "")
        elif t == "yari":
            a = r.randint(1, 60) * 2; k = r.randrange(4)
            yield "aritmetik.yari", k, [f"{ek(a, 'in')} yarısı kaçtır?", f"{ek(a // 2, 'in')} iki katı kaçtır?", f"{ek(a, 'in')} çeyreği kaçtır?" if a % 4 == 0 else f"{ek(a, 'in')} yarısı kaç eder?", f"{ek(a // 2, 'in')} iki katı kaç eder?"][k], \
                [f"{a} ÷ 2 = {a // 2}.", f"{a // 2} × 2 = {a}.", f"{a} ÷ 4 = {a // 4}." if a % 4 == 0 else f"{a} ÷ 2 = {a // 2}.", f"{a // 2} × 2 = {a}."][k]
        elif t == "karsilastir":
            a, b = r.sample(range(1, 1000), 2); k = r.randrange(3)
            yield "aritmetik.karsilastir", k, [f"{a} mı büyük, {b} mi?".replace(f"{a} mı", f"{a} {soru(a)}").replace(f"{b} mi", f"{b} {soru(b)}"), f"Hangisi küçük: {a} ya da {b}", f"{a} ve {b} sayılarından büyük olanı yaz."][k], \
                [f"{max(a, b)} daha büyüktür.", f"{min(a, b)} daha küçüktür.", f"{max(a, b)}"][k]
        elif t == "ciftek":
            a = r.randint(1, 500); k = r.randrange(2)
            yield "aritmetik.ciftek", k, [f"{a} tek sayı mı, çift sayı mı?", f"{a} sayısı çift midir?"][k], \
                [f"{a} {'çift' if a % 2 == 0 else 'tek'} sayıdır.", f"{'Evet, ' + str(a) + ' çift sayıdır.' if a % 2 == 0 else 'Hayır, ' + str(a) + ' tek sayıdır.'}"][k]
        elif t == "orunt":
            a, d = r.randint(1, 30), r.randint(2, 10); l = [a + d * j for j in range(5)]
            yield "aritmetik.orunt", 0, f"Sıradaki sayı nedir: {', '.join(map(str, l[:4]))}, …", f"Sayılar {d} artıyor; sıradaki sayı {l[4]}."
        elif t == "birim":
            u = r.randrange(9); x = r.randint(1, 20)
            s, c = [(f"{x} saat kaç dakikadır?", f"{x} × 60 = {x * 60} dakika."), (f"{buyuk(oku(x))} buçuk saat kaç dakikadır?", f"{x} saat = {x * 60} dakika, yarım saat = 30 dakika. Toplam {x * 60 + 30} dakika."),
                    (f"{x} dakika kaç saniyedir?", f"{x} × 60 = {x * 60} saniye."), (f"{x} hafta kaç gündür?", f"{x} × 7 = {x * 7} gün."), (f"{x} yıl kaç aydır?", f"{x} × 12 = {x * 12} ay."),
                    (f"{x} kilogram kaç gramdır?", f"{x} × 1000 = {sayi_yaz(x * 1000)} gram."), (f"{x} metre kaç santimetredir?", f"{x} × 100 = {sayi_yaz(x * 100)} santimetre."),
                    (f"{x} litre kaç mililitredir?", f"{x} × 1000 = {sayi_yaz(x * 1000)} mililitre."), (f"{x} düzine kaç tanedir?", f"{x} × 12 = {x * 12} tane.")][u]
            yield "birim", u, s, c
        elif t == "gun":
            g = r.randrange(7); u = r.randrange(4)
            s, c = [(f"{GUNLER[g]} gününden sonra hangi gün gelir?", f"{GUNLER[(g + 1) % 7]}."), (f"{GUNLER[g]} gününden önceki gün hangisidir?", f"{GUNLER[(g - 1) % 7]}."),
                    (f"Bugün {GUNLER[g]} ise {r.randint(2, 6)} gün sonra hangi gündür?", None), (f"Haftanın {g + 1}. günü hangisidir?", f"Hafta Pazartesi başlar; {g + 1}. gün {GUNLER[g]} günüdür.")][u]
            if c is None: n = int(s.split(" ise ")[1].split()[0]); c = f"{GUNLER[(g + n) % 7]}."
            yield "takvim.gun", u, s, c
        elif t == "ay":
            a = r.randrange(12); u = r.randrange(4); gs = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][a]
            s, c = [(f"{AYLAR[a]} ayından sonra hangi ay gelir?", f"{AYLAR[(a + 1) % 12]}."), (f"Yılın {a + 1}. ayı hangisidir?", f"{AYLAR[a]}."),
                    (f"{AYLAR[a]} ayı kaç gündür?", f"{gs} gündür." if a != 1 else "28 gündür; artık yıllarda 29 gündür."), (f"{AYLAR[a]} yılın kaçıncı ayıdır?", f"{a + 1}. ayıdır.")][u]
            yield "takvim.ay", u, s, c
        elif t == "tarih":
            t0 = datetime.date(2015, 1, 1) + datetime.timedelta(days=r.randint(0, 5000)); n = r.randint(1, 20); t1 = t0 + datetime.timedelta(days=n); k = r.randrange(3)
            yield "takvim.tarih", k, [f"{tarih_yaz(t0)} tarihinden {n} gün sonrası hangi tarihtir?", f"{tarih_yaz(t0)} gününe {n} gün eklersek hangi tarih olur?", f"{tarih_yaz(t1)} tarihinden {n} gün öncesi hangi tarihtir?"][k], \
                f"{tarih_yaz(t1 if k < 2 else t0)}."
        elif t == "saat":
            h, d, n = r.randint(1, 10), r.choice([0, 15, 30, 45]), r.choice([15, 30, 45, 60, 90]); m = h * 60 + d + n
            yield "takvim.saat", 0, f"Saat {h}.{d:02d}. {n} dakika sonra saat kaç olur?", f"{h}.{d:02d} + {n} dakika = {m // 60}.{m % 60:02d}."
        elif t == "oku":
            n = r.randint(0, 999); yield "sayi.oku", 0, f"{n} sayısını yazıyla yaz.", f"{oku(n)}"
        elif t == "rakam":
            n = r.randint(0, 999); yield "sayi.rakam", 0, f"\"{oku(n)}\" sayısını rakamla yaz.", f"{n}"
        elif t == "say":
            kg = r.choice(sorted(KUME)); n = r.randint(2, 6); k = r.randrange(4); l = r.sample(KUME[kg], n); ad = KUME_ADI[kg]
            yield "istek.say", k, [f"{buyuk(oku(n))} tane {ad} adı yaz.", f"Bana {oku(n)} {ad} say.", f"{n} {ad} örneği ver.", f"{buyuk(oku(n))} {ad} adını numaralı liste yap."][k], \
                ("\n".join(f"{j + 1}. {x}" for j, x in enumerate(l)) if k in (0, 3) else buyuk(", ".join(l)) + ".")
        elif t == "sirala":
            kg = r.choice(["meyve", "sebze", "hayvan", "meslek"]); l = r.sample(KUME[kg], r.randint(3, 4))
            s = sorted(l, key=P.tr_kucuk_anahtar); k = r.randrange(2)
            yield "istek.sirala", k, [f"Şu sözcükleri alfabe sırasına diz: {', '.join(l)}", f"{', '.join(l)} sözcüklerini alfabetik sırala."][k], ", ".join(s)
        else:
            (ad, ade, _) = r.choice(KISI); e, ey = r.choice(ETKINLIK); sa = r.randint(8, 10) if e in ("sabah yürüyüşü", "kahvaltı") else r.randint(11, 20); y = r.choice(YERLER); u = r.randrange(6)
            g = r.choice(["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"])
            alan = {"ad": ad, "ade": ade, "e": e, "E": buyuk(e), "ey": ey, "g": g, "sa": sa, "y": y}; M = MESAJ; w = lambda x, **kw: K.sec(r, x).format(**{**alan, **kw})
            sel = w(r.choice(M["selam"])); kap = r.choice(M["kapanis"])
            if u == 0: s = w(r.choice(M["davet"]["istem"])); c = f"{sel} {w(r.choice(M['davet']['govde']))} {kap}"
            elif u == 1:
                n = r.randrange(2); s = w(M["tesekkur"]["istem"][n]); c = f"{sel} {w(M['tesekkur']['govde'][n])} {r.choice(M['tesekkur']['ek'])} {w(M['tesekkur']['son'][0])}"
            elif u == 2:
                n = r.randrange(2); s = w(M["ozur"]["istem"][n]); c = f"{sel} {w(M['ozur']['govde'][n], dk=r.choice([10, 15, 20, 30]) if n == 0 else 0)} {w(M['ozur']['son'][0])}"
            elif u == 3: s = w(M["hatirlatma"]["istem"][0]); c = f"{sel} {w(M['hatirlatma']['govde'][0])} {w(M['hatirlatma']['son'][0])}"
            elif u == 4: n = r.randrange(3); s = w(M["kutlama"]["istem"][n]); c = f"{sel} {w(M['kutlama']['govde'][n])} {w(M['kutlama']['son'][0])}"
            else:
                l = r.sample(KUME["sebze"] + KUME["meyve"], r.randint(3, 6)); s = w(r.choice(M["liste"]["istem"]), l=", ".join(l)); c = w(M["liste"]["baslik"][0]) + "\n" + "\n".join(f"- {x}" for x in l)
            yield "istek.mesaj", u, s, c


def soru(n):
    """Sayının okunuşuna göre soru eki: mı/mi/mu/mü."""
    u = [c for c in P.oku_son(n) if c in "aıoueiöü"][-1]
    return {"a": "mı", "ı": "mı", "o": "mu", "u": "mu", "e": "mi", "i": "mi", "ö": "mü", "ü": "mü"}[u]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cikti", required=True); ap.add_argument("--hedef", type=int, default=2600)
    ap.add_argument("--tohum", type=int, default=20261125); ap.add_argument("--disla"); ap.add_argument("--kaliplar", help="insan yazımı kalıp değiştirme dosyası (sft_kalip.py)"); a = ap.parse_args()
    global MESAJ
    MESAJ = K.degistir(MESAJ, "ilkokul.MESAJ", K.yukle(a.kaliplar))
    disla = set()
    if a.disla:
        sys.path.insert(0, os.path.dirname(os.path.abspath(a.disla))); import istemler_pilot; disla = {t.casefold() for _, t, _ in istemler_pilot.ISTEMLER}
    os.makedirs(a.cikti, exist_ok=True); r = random.Random(a.tohum); gor, n, dag, atla = set(disla), 0, {}, 0
    yol = os.path.join(a.cikti, "sft_ilkokul.jsonl"); ust = {"istek.sirala": 80, "aritmetik.ciftek": 80}
    with open(yol, "w", encoding="utf-8") as f:
        for kat, k, t, c in uret(r):
            if t.casefold() in gor or dag.get(kat, 0) >= ust.get(kat, 10**9):
                atla += 1; assert atla < 10**6; continue
            gor.add(t.casefold()); dag[kat] = dag.get(kat, 0) + 1; n += 1
            f.write(json.dumps({"talimat": t, "cevap": c, "kategori": {"istek": "istek"}.get(kat.split(".")[0], kat.split(".")[0]), "kalip": f"ilkokul.{kat}.{k}",
                                "lisans": "CC0-1.0", "yontem": "program", "kaynak": "veri_seti/sft_ilkokul.py"}, ensure_ascii=False) + "\n")
            if n >= a.hedef: break
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    man = {"surum": "0.1", "yontem": "program", "tohum": a.tohum, "ornek": n, "tur_dagilimi": dict(sorted(dag.items())), "atlanan": atla, "lisans": "CC0-1.0", "disla": len(disla),
           "kod_sha256": {"sft_ilkokul.py": sha(os.path.abspath(__file__)), "sft_program.py": sha(P.__file__), "sft_kalip.py": sha(K.__file__)}, "kaliplar_sha256": sha(a.kaliplar) if a.kaliplar else None, "cikti_sha256": sha(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "tur_dagilimi", "atlanan", "cikti_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
