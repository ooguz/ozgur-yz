# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT örneklerinin istem (soru) ve cevap sarmalayıcı şablonları, kalıp alanına göre: üreteçlerdeki YZ yazımı sözlerin açık listesi.
Her satır: (kalıp, [istem şablonları], [cevap şablonları]). Yer tutucular üreteçteki değerlerdir; "_e", "_in" gibi ekli olanlar eki de taşır
(5561'e). Aynı ad iki kez geçerse aynı değerdir. Şablonlar örneklere tam uyar (sinama: sft_yeniden_yaz.py denetle)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_bicimbilim as M, sft_bilmiyorum as B, sft_cumle as C, sft_okuma as O, sft_sablon as S, sft_tatoeba as T  # noqa: E402,E401

TABLO = []


def e(kalip, istem, cevap=()):
    TABLO.append((kalip, [istem] if isinstance(istem, str) else list(istem), [cevap] if isinstance(cevap, str) else list(cevap)))


# --- sft_program.py
P = "sft_program.py"
for k, q in enumerate(("{a} + {b} kaç eder?", "{a_e} {b} eklersek kaç olur?", "{a} ile {b_in} toplamı nedir?")): e(f"aritmetik.toplama.{k}", q, "{a1} + {b1} = {c}.")
for k, q in enumerate(("{a} − {b} kaçtır?", "{a_den} {b} çıkarırsak kaç kalır?", "{a} ile {b} arasındaki fark nedir?")): e(f"aritmetik.cikarma.{k}", q, "{a1} − {b1} = {c}.")
for k, q in enumerate(("{a} × {b} kaç eder?", "{a_i} {b} ile çarparsak sonuç ne olur?", "Tanesi {b} lira olan üründen {a} tane alırsam kaç lira öderim?")):
    e(f"aritmetik.carpma.{k}", q, "{a1} × {b1} = {c}." if k < 2 else "{a1} × {b1} = {c}; {c} lira ödersin.")
for k, q in enumerate(("{a_i} {b_e} bölersek bölüm ve kalan nedir?", "{a} ÷ {b} işleminde bölüm ve kalan kaçtır?")): e(f"aritmetik.bolme.{k}", q, "Bölüm {q}, kalan {m}: {b1} × {q} + {m} = {a1}.")
e("aritmetik.yuzde.0", "{a} sayısının yüzde {p_si} kaçtır?", "{a_in} yüzde {p_si} {c_dir} ({a1} × {p1} ÷ 100).")
e("aritmetik.yuzde.1", "%{p} indirimle {a} liralık üründe kaç lira indirim yapılır?", "{c} lira indirim yapılır ({a1} × {p1} ÷ 100); ürünün yeni fiyatı {y} liradır.")
e("aritmetik.yuzde.2", "%{p} oranı {a} sayısına uygulanırsa sonuç kaç olur?", "{a_in} yüzde {p_si} {c_dir} ({a1} × {p1} ÷ 100).")
for k, (q, c) in enumerate((("{x} kilometre kaç metredir?", "{x} km = {y} metre."), ("{x} metre kaç santimetredir?", "{x} m = {y} santimetre."), ("{x} gram kaç kilogramdır?", "{x} g = {y} kilogram."),
                            ("{x} saat kaç dakikadır?", "{x} saat = {y} dakika."), ("{x} dakika kaç saat ve kaç dakikadır?", "{x} dakika = {s} saat {d} dakika."), ("{x} mililitre kaç litredir?", "{x} ml = {y} litre."),
                            ("{x} °C kaç °F eder?", "{x} °C = {y} °F (°F = °C × 9/5 + 32)."))): e(f"birim.{k}", q, c)
for k, q in enumerate(("{t} tarihinden {n} gün sonra hangi tarih olur?", "Bugün {t} ise {n} gün sonra ayın kaçı ve hangi gün olur?")): e(f"tarih.sonra.{k}", q, "{t1}, {gun}.")
e("tarih.fark.0", "{t} ile {t2} arasında kaç gün vardır?", "{n} gün.")
for k, q in enumerate(("{t} haftanın hangi günüdür?", "{t} hangi güne denk gelir?")): e(f"tarih.gun.{k}", q, "{t1}, {gun} günüdür.")
for k, q in enumerate(("Şu sözcükleri Türk alfabesine göre sırala: {l}", "Alfabetik sıraya koy: {l}")): e(f"liste.sirala_alfabe.{k}", q, "{l1}")
for k, q in enumerate(("Şu sayıları küçükten büyüğe sırala: {l}", "Şu sayıları büyükten küçüğe sırala: {l}")): e(f"liste.sirala_sayi.{k}", q, "{l1}")
e("liste.say.0", "Bu listede kaç öğe var? {l}", "{n} öğe var."); e("liste.say.1", 'Şu cümlede kaç sözcük var: "{cumle}"', "{n} sözcük var.")
e("bicim.json.0", "Şu bilgiyi JSON nesnesine çevir: ad {ad}, yaş {yas}, şehir {sehir}", "{json}")
e("bicim.json.1", '"{ad}, {yas} yaşında; yaşadığı şehir: {sehir}" bilgisini ad, yas ve sehir alanları olan bir JSON olarak yaz.', "{json}")
e("bicim.numarali.0", "Şunları numaralı bir liste olarak yaz: {l}", "{l1}"); e("bicim.buyuk_harf.0", 'Şu cümleyi tamamen büyük harfle yaz: "{cumle}"', "{cumle_buyuk}")
# --- sft_ilkokul.py (mesajlar hariç; onlar sft_ilkokul.MESAJ)
I = "ilkokul."
for k, q in enumerate(("{a} + {b} kaç eder?", "{a} + {b} = ?", "{a} ile {b_in} toplamı kaçtır?", "{a_e} {b} eklersek kaç olur?", "{A_yazi} artı {b_yazi} kaç eder?")):
    e(I + f"aritmetik.topla.{k}", q, ("Onluklar: {oa} + {ob} = {oc}. Birlikler: {ba} + {bb} = {bc}. Toplam: {oc} + {bc} = {c}.", "{a1} + {b1} = {c}."))
for k, q in enumerate(("{a} − {b} kaç eder?", "{a} - {b} = ?", "{a_den} {b} çıkarsa kaç kalır?", "{A_yazi} eksi {b_yazi} kaçtır?")): e(I + f"aritmetik.cikar.{k}", q, "{a1} − {b1} = {c}.")
for k, q in enumerate(("{a} × {b} kaç eder?", "{a} çarpı {b} kaçtır?", "{a} kere {b} kaç eder?", "{a} ile {b_in} çarpımı kaçtır?")): e(I + f"aritmetik.carp.{k}", q, "{a1} × {b1} = {c}.")
for k, q in enumerate(("{a} ÷ {b} kaç eder?", "{a_i} {b_e} bölersek kaç olur?", "{a} bölü {b} kaçtır?")): e(I + f"aritmetik.bol.{k}", q, "{a1} ÷ {b1} = {c}.")
for k, (q, c) in enumerate((("{kisi} {a} {nesne} topladı, sonra {b} {nesne} daha buldu. Kaç {nesne} oldu?", "{a} + {b} = {c}. {kisi} toplam {c} {nesne} topladı."),
                            ("{kisi} {a} {nesne} biriktirdi. {b} tanesini {kisi2_e} verdi. Kaç {nesne} kaldı?", "{a} − {b} = {c}. {c} {nesne} kaldı."),
                            ("Bir {kap} {a} {nesne} var. {b} {kap} kaç {nesne} olur?", "{a} × {b} = {c}. Toplam {c} {nesne} olur."),
                            ("{a} {nesne} {b} çocuğa eşit paylaştırılırsa her birine kaç {nesne} düşer?", "{a} ÷ {b} = {c}. Her çocuğa {c} {nesne} düşer."),
                            ("Bir sınıfta {a} kız, {b} erkek öğrenci var. {d} öğrenci daha gelirse kaç öğrenci olur?", "{a} + {b} + {d} = {c}. Sınıfta {c} öğrenci olur."),
                            ("Tanesi {f} lira olan defterden {a} tane alıp {p} lira verirsem kaç lira para üstü alırım?", "Tutar: {f} × {a} = {t} lira. Para üstü: {p} − {t} = {c} lira."),
                            ("{kisi} {a} yaşında. {kisi2} ondan {b} yaş büyük. {kisi2} kaç yaşındadır?", "{a} + {b} = {c}. {kisi2} {c} yaşındadır."),
                            ("{kisi} her gün {a} sayfa okuyor. {b} günde kaç sayfa okur?", "{a} × {b} = {c}. {b} günde {c} sayfa okur."))): e(I + f"problem.{k}", q, c)
for k, q in enumerate(("{a_in} yüzde {p_si} kaçtır?", "{a} sayısının %{p_si} kaç eder?", "{a} liranın yüzde {p_si} kaç liradır?")): e(I + f"aritmetik.yuzde.{k}", q, "{a1} × {p1} ÷ 100 = {c}." if k < 2 else "{a1} × {p1} ÷ 100 = {c}. {c} lira.")
for k, (q, c) in enumerate(((["{a_in} yarısı kaçtır?"], "{a1} ÷ 2 = {c}."), (["{a_in} iki katı kaçtır?"], "{a1} × 2 = {c}."), (["{a_in} çeyreği kaçtır?", "{a_in} yarısı kaç eder?"], ["{a1} ÷ 4 = {c}.", "{a1} ÷ 2 = {c}."]), (["{a_in} iki katı kaç eder?"], "{a1} × 2 = {c}."))):
    e(I + f"aritmetik.yari.{k}", q, c)
for k, (q, c) in enumerate((("{a} {soru_eki} büyük, {b} {soru_eki2}?", "{c} daha büyüktür."), ("Hangisi küçük: {a} ya da {b}", "{c} daha küçüktür."), ("{a} ve {b} sayılarından büyük olanı yaz.", "{c}"))): e(I + f"aritmetik.karsilastir.{k}", q, c)
e(I + "aritmetik.ciftek.0", "{a} tek sayı mı, çift sayı mı?", ("{a} çift sayıdır.", "{a} tek sayıdır.")); e(I + "aritmetik.ciftek.1", "{a} sayısı çift midir?", ("Evet, {a} çift sayıdır.", "Hayır, {a} tek sayıdır."))
e(I + "aritmetik.orunt.0", "Sıradaki sayı nedir: {l}, …", "Sayılar {d} artıyor; sıradaki sayı {c}.")
for k, (q, c) in enumerate((("{x} saat kaç dakikadır?", "{x} × 60 = {c} dakika."), ("{X_yazi} buçuk saat kaç dakikadır?", "{x} saat = {y} dakika, yarım saat = 30 dakika. Toplam {c} dakika."), ("{x} dakika kaç saniyedir?", "{x} × 60 = {c} saniye."),
                            ("{x} hafta kaç gündür?", "{x} × 7 = {c} gün."), ("{x} yıl kaç aydır?", "{x} × 12 = {c} ay."), ("{x} kilogram kaç gramdır?", "{x} × 1000 = {c} gram."), ("{x} metre kaç santimetredir?", "{x} × 100 = {c} santimetre."),
                            ("{x} litre kaç mililitredir?", "{x} × 1000 = {c} mililitre."), ("{x} düzine kaç tanedir?", "{x} × 12 = {c} tane."))): e(I + f"birim.{k}", q, c)
for k, (q, c) in enumerate((("{gun} gününden sonra hangi gün gelir?", "{gun2}."), ("{gun} gününden önceki gün hangisidir?", "{gun2}."), ("Bugün {gun} ise {n} gün sonra hangi gündür?", "{gun2}."),
                            ("Haftanın {n}. günü hangisidir?", "Hafta Pazartesi başlar; {n}. gün {gun} günüdür."))): e(I + f"takvim.gun.{k}", q, c)
for k, (q, c) in enumerate((("{ay} ayından sonra hangi ay gelir?", ["{ay2}."]), ("Yılın {n}. ayı hangisidir?", ["{ay}."]), ("{ay} ayı kaç gündür?", ["28 gündür; artık yıllarda 29 gündür.", "{n} gündür."]), ("{ay} yılın kaçıncı ayıdır?", ["{n}. ayıdır."]))): e(I + f"takvim.ay.{k}", q, c)
for k, q in enumerate(("{t} tarihinden {n} gün sonrası hangi tarihtir?", "{t} gününe {n} gün eklersek hangi tarih olur?", "{t} tarihinden {n} gün öncesi hangi tarihtir?")): e(I + f"takvim.tarih.{k}", q, "{t1}.")
e(I + "takvim.saat.0", "Saat {s}. {n} dakika sonra saat kaç olur?", "{s} + {n} dakika = {s2}.")
e(I + "sayi.oku.0", "{n} sayısını yazıyla yaz.", "{n_yazi}"); e(I + "sayi.rakam.0", '"{n_yazi}" sayısını rakamla yaz.', "{n}")
for k, q in enumerate(("{N_yazi} tane {kume} adı yaz.", "Bana {n_yazi} {kume} say.", "{n} {kume} örneği ver.", "{N_yazi} {kume} adını numaralı liste yap.")): e(I + f"istek.say.{k}", q, "{l1}")
for k, q in enumerate(("Şu sözcükleri alfabe sırasına diz: {l}", "{l} sözcüklerini alfabetik sırala.")): e(I + f"istek.sirala.{k}", q, "{l1}")
# --- sft_adim.py
A = "adim."
AD_TOPLA = "Onluklar: {oa} + {ob} = {oc}. Birlikler: {ba} + {bb} = {bc}. Toplam: {toplama} = {c}. Cevap: {c}."
for k, q in enumerate(("{a} + {b} kaç eder?", "{a} ile {b_in} toplamı kaçtır?", "{a_e} {b} eklersek kaç olur?")): e(A + f"topla.{k}", q, ("Yüzlükler: {ya} + {yb} = {yc}. " + AD_TOPLA, AD_TOPLA))
for k, q in enumerate(("{a} − {b} kaç eder?", "{a_den} {b} çıkarsa kaç kalır?", "{a} ile {b} arasındaki fark kaçtır?")): e(A + f"cikar.{k}", q, ("{a1} − {o} = {d}. {d} − {k} = {c}. Cevap: {c}.", "{a1} − {b1} = {c}. Cevap: {c}."))
for k, q in enumerate(("{a} × {b} kaç eder?", "{a} kere {b} kaç eder?", "{a} çarpı {b} kaçtır?", "{a} ile {b_in} çarpımı nedir?")):
    e(A + f"carp.{k}", q, ("{m} × {n} demek {n} tane {m} toplamak demektir: {toplama} = {c}. Cevap: {c}.", "{a1} × {b1} = {c}. Cevap: {c}."))
for k, q in enumerate(("{a} × {b} kaç eder?", "{a_i} {b} ile çarparsak sonuç ne olur?", "Tanesi {a} lira olan üründen {b} tane alırsam kaç lira öderim?")):
    son = " lira." if k == 2 else "."
    e(A + f"carp2.{k}", q, ("{a1} × {o} = {p}. {a1} × {d} = {s}. {p} + {s} = {c}. Cevap: {c}" + son, "{a1} × {b1} = {c}. Cevap: {c}" + son))
for k, q in enumerate(("{a} ÷ {b} işleminde bölüm ve kalan kaçtır?", "{a_i} {b_e} bölersek bölüm ve kalan nedir?", "{a} bölü {b}: bölüm kaç, kalan kaç?")): e(A + f"bol.kalanli.{k}", q, "{b1} × {q} = {p}. {a1} − {p} = {m}. Cevap: bölüm {q}, kalan {m}.")
for k, q in enumerate(("{a} ÷ {b} kaç eder?", "{a_i} {b_e} bölersek kaç olur?", "{a} bölü {b} kaçtır?")): e(A + f"bol.tam.{k}", q, "{b1} × {q} = {a1}. Cevap: {q}.")
for k, q in enumerate(("{a} sayısının yüzde {p_si} kaçtır?", "{a_in} %{p_si} kaç eder?", "{a} liranın yüzde {p_si} kaç liradır?")):
    son = " lira." if k == 2 else "."
    e(A + f"yuzde.{k}", q, ("Yüzde 1: {a1} ÷ 100 = {bir}. {bir} × {p1} = {c}. Cevap: {c}" + son, "{a1} × {p1} = {t}. {t} ÷ 100 = {c}. Cevap: {c}" + son))
for k, q in enumerate(("{x} {u} kaç {v} eder?", "{x} {u} kaç {v} yapar?")): e(A + f"birim.{k}", q, "1 {u} = {n} {v}. {x} × {n} = {c}. Cevap: {c} {v}."); e(A + f"birim2.{k}", q, "1 {v} = {n} {u}. {x} ÷ {n} = {c}. Cevap: {c} {v}.")
# --- sft_vikiveri.py
for p, qs, cs in (("P569", ["{X} ne zaman doğdu?", "{X} hangi tarihte dünyaya geldi?"], ["{X}, {T} tarihinde doğdu.", "{X}, {T} yılında doğdu."]),
                  ("P570", ["{X} ne zaman öldü?", "{X} hangi tarihte hayatını kaybetti?"], ["{X}, {T} tarihinde hayatını kaybetti.", "{X}, {T} yılında hayatını kaybetti."]),
                  ("P19", ["{X} nerede doğdu?", "{X} nerede dünyaya geldi?"], ["{X}, {Y} doğumludur."]), ("P20", ["{X} nerede öldü?", "{X} hayatını nerede kaybetti?"], ["Ölüm yeri: {Y}."]),
                  ("P106", ["{X} hangi meslekle tanınır?", "{X} ne iş yapar ya da yapardı?"], ["{X} şu meslekleriyle tanınır: {Y}."]), ("P27", ["{X} hangi ülkenin vatandaşı olarak kayıtlıdır?"], ["{X} için kayıtlı vatandaşlık: {Y}."]),
                  ("P36", ["{X} ülkesinin başkenti neresidir?", "{X} ülkesinin başkenti hangi şehirdir?"], ["{X} ülkesinin başkenti {Y}."]), ("P38", ["{X} ülkesinde hangi para birimi kullanılır?"], ["{X} ülkesinin para birimi: {Y}."]),
                  ("P37", ["{X} ülkesinin resmî dili nedir?", "{X} ülkesinde hangi diller resmîdir?"], ["{X} ülkesinin resmî dili: {Y}."]), ("P30", ["{X} hangi kıtada yer alır?"], ["{X}, {Y} kıtasında yer alır."]),
                  ("P1082", ["{X} nüfusu kaçtır?", "{X} kaç kişinin yaşadığı bir yerdir?"], ["{Y} yılı verisine göre {X} nüfusu {N} kişidir."]), ("P17", ["{X} hangi ülkededir?"], ["{X}, {Y} sınırları içindedir."]),
                  ("P2044", ["{X} kaç metre yüksekliktedir?", "{X} deniz seviyesinden ne kadar yüksektir?"], ["{X}, deniz seviyesinden {N} metre yüksekliktedir."]), ("P2043", ["{X} kaç kilometre uzunluğundadır?"], ["{X} yaklaşık {N} kilometre uzunluğundadır."]),
                  ("P571", ["{X} hangi yıl kuruldu ya da başladı?", "{X} için kuruluş ya da başlangıç yılı nedir?"], ["{X} için kayıtlı kuruluş ya da başlangıç yılı {T}."]), ("P112", ["{X} kim tarafından kuruldu?"], ["{X}, {Y} tarafından kuruldu."])):
    for k, q in enumerate(qs): e(f"olgu.{p}.{k}", q, cs)
# --- sft_bicimbilim.py
for k, c in enumerate(('"{F}" ({zamir} {F}).', "{Zamir} {F}.", "{F}")): e(f"bicimbilim.ileri.{k}", M.ILERI[k], c)
e("bicimbilim.geri.0", M.GERI[0], '"{F}", {L} fiilinin bildirme kipi {Z} zaman, {N}. {S} şahıs, {O} çekimidir.'); e("bicimbilim.geri.1", M.GERI[1], '"{L}" fiilinin çekimidir: {Z} zaman, {N}. {S} şahıs, {O}.')
# --- insan metnini saran istemler (cevap: Vikipedi, Vikisözlük, Tatoeba)
for k, l in S.KALIPLAR.items():
    for i, q in enumerate(l): e(f"{k}.{i}", q)
for k, l in S.SOZLUK_KALIPLARI.items():
    cs = ['"{W}" kelimesinin anlamları:\n{liste}', '"{W}" ({tur}): {tanim}.'] if k == "sozluk_anlam" else [f'"{{W}}" kelimesinin {"eş" if k == "sozluk_es" else "zıt"} anlamlıları: {{liste}}.']
    for i, q in enumerate(l): e(f"{k}.{i}", q, cs)
for y, l in (("tr_en", T.TR_EN), ("en_tr", T.EN_TR)):
    for i, q in enumerate(l): e(f"ceviri.{y}.{i}", q)
for i, q in enumerate(C.KALIP): e(f"cumle.{i}", q)
for k, l in (("kisi", [B.SORU["kisi"][j] for j in (0, 1, 10)]), ("yer", O.TAN_YER)):
    for i, q in enumerate(l): e(f"taninan.{k}.{i}", q)
# --- sft_okuma.py: okuma.<tür>.<soru no>.<biçim no>; istem = BICIM[b] içinde SORULAR[tür][k]
OKUMA_SORU = {f"okuma.{t}.{k}": q for t, l in O.SORULAR.items() for k, q in enumerate(l)}
OKUMA_BICIM = {f"okuma.bicim.{b}": q for b, q in enumerate(O.BICIM)}
OKUMA_CEVAP = {"okuma.ilce": "{il} ilinin {ilce} ilçesine bağlıdır."}
URETEC = {"aritmetik": P, "birim": P, "tarih": P, "liste": P, "bicim": P, "ilkokul": "sft_ilkokul.py", "olgu": "sft_vikiveri.py", "bicimbilim": "sft_bicimbilim.py", "ceviri": "sft_tatoeba.py",
          "cumle": "sft_cumle.py", "taninan": "sft_okuma.py", "okuma": "sft_okuma.py", "adim": "sft_adim.py"}


def uretec(kalip): return URETEC.get(kalip.split(".")[0], "sft_sablon.py")
