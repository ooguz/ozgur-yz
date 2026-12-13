# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: kodla üretilen, cevabı hesaplanarak doğrulanan görevler (CC0-1.0, kendi kodumuz; dış veri yok).

Kullanım: python veri_seti/sft_program.py --cikti sft_program/ [--hedef 2000] [--tohum 20261123]

Türler (kategori.alt tür), her biri birkaç Türkçe kalıpla:
  aritmetik.toplama/cikarma/carpma/bolme   tam sayılar; bölmede bölüm ve kalan
  aritmetik.yuzde                          "240 sayısının yüzde 15'i kaçtır?" (tam sonuç çıkacak biçimde seçilir)
  birim.*                                  km/m, m/cm, kg/g, saat/dakika, dakika/saniye, litre/mililitre, °C/°F
  tarih.sonra/fark/gun                     N gün sonraki tarih ve gün adı, iki tarih arası gün, bir tarihin günü
  liste.sirala_alfabe/sirala_sayi/say      Türkçe alfabe sırası (ç, ğ, ı, ö, ş, ü), sayı sıralama, öğe sayma
  bicim.json/numarali/buyuk_harf           anahtar-değer → JSON, liste → numaralı liste, Türkçe büyük harf (i→İ, ı→I)
Sürüm 0.2: yüzde sorularında iyelik eki düzeltildi ("yüzde 50'yi" -> "yüzde 50'si"); rastgele akış aynı, 0.1 betiği f2dc91d'de.
Deterministiktir: random.Random(tohum) tek kaynak; sıra sabit. Sayılara gelen ekler (240'ın, 36'dır) sayının okunuşuna
göre ünlü uyumu ve ünsüz benzeşmesiyle seçilir. Şema: talimat, cevap, kategori, kalip, lisans, yontem="program".
"""
import argparse, datetime, hashlib, json, os, random

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
KALIN, INCE, YUVARLAK = set("aıou"), set("eiöü"), set("oöuü")
SERT = set("çfhkpsşt")
SOZCUKLER = {
    "meyve": ["elma", "armut", "çilek", "üzüm", "kiraz", "şeftali", "ıhlamur", "incir", "muz", "ayva", "dut", "öküzgözü", "erik", "nar"],
    "hayvan": ["kedi", "köpek", "çakal", "ördek", "inek", "ıstakoz", "geyik", "şahin", "balina", "ayı", "gergedan", "zürafa", "tilki", "uğurböceği"],
    "il": ["Ankara", "İzmir", "Çorum", "Şanlıurfa", "Iğdır", "Ordu", "Bursa", "Ğ", "Edirne", "Uşak", "Konya", "Van", "Muğla", "Isparta"],
    "esya": ["masa", "sandalye", "çanta", "ışık", "kalem", "defter", "şemsiye", "ütü", "gözlük", "bardak", "halı", "kapı", "dolap", "öğütücü"],
}
SOZCUKLER["il"].remove("Ğ")
ADLAR = ["Ayşe", "Mehmet", "Zeynep", "Mustafa", "Elif", "Ahmet", "Fatma", "Emre", "Selin", "Burak", "Deniz", "Can", "Ece", "Murat"]
SEHIRLER = ["Ankara", "İstanbul", "İzmir", "Bursa", "Trabzon", "Eskişehir", "Gaziantep", "Diyarbakır", "Antalya", "Samsun"]
CUMLELER = ["Bugün hava çok güzel.", "Kitabı masanın üstüne bıraktım.", "Yarın sabah erkenden yola çıkacağız.",
            "Kedi pencerenin önünde uyuyor.", "Bu yıl bahçeye domates ve biber ektik.", "Toplantı saat üçte başlayacak.",
            "Kütüphane hafta sonu kapalı.", "Annem akşam yemeği için mercimek çorbası yaptı.",
            "Otobüs durağında uzun bir kuyruk vardı.", "Deniz kenarında yürüyüş yapmayı seviyorum.",
            "Çocuklar parkta top oynuyor.", "Eski fotoğraflara bakarken zaman nasıl geçti anlamadım."]


def oku_son(n):
    """Sayının okunuşunun son sözcüğü (ek seçmek için)."""
    n = abs(n)
    if n == 0: return "sıfır"
    for b, ad in ((10**9, "milyar"), (10**6, "milyon"), (1000, "bin"), (100, "yüz")):
        if n % b == 0: return ad
    if n % 10: return BIRLER[n % 10]
    return ONLAR[(n // 10) % 10]


def ek(n, tur):
    """Türkçe sayı eki: tur ∈ {in, i, si, e, de, den, dir}. Örn. ek(240,'in') -> "240'ın"."""
    s = oku_son(int(n) if float(n) == int(n) else 0)
    son_unlu = [c for c in s if c in KALIN | INCE][-1]; unlu_son = s[-1] in KALIN | INCE; sert = s[-1] in SERT
    dar = ("ı" if son_unlu in "aı" else "i" if son_unlu in "ei" else "u" if son_unlu in "ou" else "ü")
    genis = "a" if son_unlu in KALIN else "e"
    sayi = sayi_yaz(n)
    if tur == "in": e = ("n" if unlu_son else "") + dar + "n"
    elif tur == "si": e = ("s" if unlu_son else "") + dar  # iyelik: yüzde 50'si, yüzde 30'u
    elif tur == "i": e = ("y" if unlu_son else "") + dar
    elif tur == "e": e = ("y" if unlu_son else "") + genis
    elif tur == "de": e = ("t" if sert else "d") + genis
    elif tur == "den": e = ("t" if sert else "d") + genis + "n"
    elif tur == "dir": e = ("t" if sert else "d") + dar + "r"
    else: raise ValueError(tur)
    return f"{sayi}'{e}"


def sayi_yaz(n):
    """Türkçe yazım: binlik ayırıcı nokta (5 haneden itibaren), ondalık virgül."""
    if isinstance(n, float) and n != int(n):
        return f"{n:.2f}".rstrip("0").replace(".", ",")
    n = int(n)
    return f"{n:,}".replace(",", ".") if abs(n) >= 10000 else str(n)


def tarih_yaz(t):
    return f"{t.day} {AYLAR[t.month - 1]} {t.year}"


def tr_kucuk_anahtar(s):
    """Türkçe alfabe sırası için anahtar (büyük/küçük harf duyarsız)."""
    alfabe = "abcçdefgğhıijklmnoöprsştuüvyz"
    s = s.replace("I", "ı").replace("İ", "i").lower()
    return [alfabe.index(c) if c in alfabe else 100 + ord(c) for c in s]


def tr_buyuk(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def uret(r):
    """Her çağrıda bir (kategori, kalip_no, talimat, cevap) üretir; tür sırası dönüşümlü."""
    turler = ["toplama", "cikarma", "carpma", "bolme", "yuzde", "birim", "tarih_sonra", "tarih_fark", "tarih_gun",
              "sirala_alfabe", "sirala_sayi", "say", "json", "numarali", "buyuk_harf"]
    i = 0
    while True:
        t = turler[i % len(turler)]; i += 1
        if t == "toplama":
            a, b = r.randint(10, 9999), r.randint(10, 9999); c = a + b
            k = r.randrange(3)
            yield "aritmetik.toplama", k, [f"{sayi_yaz(a)} + {sayi_yaz(b)} kaç eder?", f"{ek(a, 'e')} {sayi_yaz(b)} eklersek kaç olur?",
                                           f"{sayi_yaz(a)} ile {ek(b, 'in')} toplamı nedir?"][k], f"{sayi_yaz(a)} + {sayi_yaz(b)} = {sayi_yaz(c)}."
        elif t == "cikarma":
            a, b = r.randint(100, 9999), r.randint(10, 999); a, b = max(a, b), min(a, b); c = a - b
            k = r.randrange(3)
            yield "aritmetik.cikarma", k, [f"{sayi_yaz(a)} − {sayi_yaz(b)} kaçtır?", f"{ek(a, 'den')} {sayi_yaz(b)} çıkarırsak kaç kalır?",
                                           f"{sayi_yaz(a)} ile {sayi_yaz(b)} arasındaki fark nedir?"][k], f"{sayi_yaz(a)} − {sayi_yaz(b)} = {sayi_yaz(c)}."
        elif t == "carpma":
            a, b = r.randint(2, 99), r.randint(2, 999); c = a * b
            k = r.randrange(3)
            yield "aritmetik.carpma", k, [f"{sayi_yaz(a)} × {sayi_yaz(b)} kaç eder?", f"{ek(a, 'i')} {sayi_yaz(b)} ile çarparsak sonuç ne olur?",
                                          f"Tanesi {sayi_yaz(b)} lira olan üründen {sayi_yaz(a)} tane alırsam kaç lira öderim?"][k], \
                (f"{sayi_yaz(a)} × {sayi_yaz(b)} = {sayi_yaz(c)}." if k < 2 else f"{sayi_yaz(a)} × {sayi_yaz(b)} = {sayi_yaz(c)}; {sayi_yaz(c)} lira ödersin.")
        elif t == "bolme":
            b = r.randint(2, 19); a = r.randint(b + 1, 999); q, m = divmod(a, b)
            k = r.randrange(2)
            yield "aritmetik.bolme", k, [f"{ek(a, 'i')} {ek(b, 'e')} bölersek bölüm ve kalan nedir?",
                                         f"{sayi_yaz(a)} ÷ {sayi_yaz(b)} işleminde bölüm ve kalan kaçtır?"][k], \
                f"Bölüm {sayi_yaz(q)}, kalan {sayi_yaz(m)}: {sayi_yaz(b)} × {sayi_yaz(q)} + {sayi_yaz(m)} = {sayi_yaz(a)}."
        elif t == "yuzde":
            p = r.choice([5, 10, 15, 20, 25, 30, 40, 50, 60, 75]); a = r.randint(2, 200) * (100 // __import__("math").gcd(p, 100)); c = a * p // 100
            k = r.randrange(3)
            yield "aritmetik.yuzde", k, [f"{sayi_yaz(a)} sayısının yüzde {ek(p, 'si')} kaçtır?", f"%{sayi_yaz(p)} indirimle {sayi_yaz(a)} liralık üründe kaç lira indirim yapılır?",
                                         f"%{sayi_yaz(p)} oranı {sayi_yaz(a)} sayısına uygulanırsa sonuç kaç olur?"][k], \
                (f"{ek(a, 'in')} yüzde {ek(p, 'si')} {ek(c, 'dir')} ({sayi_yaz(a)} × {sayi_yaz(p)} ÷ 100)." if k != 1 else
                 f"{sayi_yaz(c)} lira indirim yapılır ({sayi_yaz(a)} × {sayi_yaz(p)} ÷ 100); ürünün yeni fiyatı {sayi_yaz(a - c)} liradır.")
        elif t == "birim":
            u = r.randrange(7)
            if u == 0: x = r.randint(1, 500); s, c = f"{sayi_yaz(x)} kilometre kaç metredir?", f"{sayi_yaz(x)} km = {sayi_yaz(x * 1000)} metre."
            elif u == 1: x = r.randint(1, 900); s, c = f"{sayi_yaz(x)} metre kaç santimetredir?", f"{sayi_yaz(x)} m = {sayi_yaz(x * 100)} santimetre."
            elif u == 2: x = r.randint(1, 300) * 250; s, c = f"{sayi_yaz(x)} gram kaç kilogramdır?", f"{sayi_yaz(x)} g = {sayi_yaz(x / 1000)} kilogram."
            elif u == 3: x = r.randint(1, 48); s, c = f"{sayi_yaz(x)} saat kaç dakikadır?", f"{sayi_yaz(x)} saat = {sayi_yaz(x * 60)} dakika."
            elif u == 4: x = r.randint(2, 600); s, c = f"{sayi_yaz(x)} dakika kaç saat ve kaç dakikadır?", f"{sayi_yaz(x)} dakika = {sayi_yaz(x // 60)} saat {sayi_yaz(x % 60)} dakika."
            elif u == 5: x = r.randint(1, 80) * 250; s, c = f"{sayi_yaz(x)} mililitre kaç litredir?", f"{sayi_yaz(x)} ml = {sayi_yaz(x / 1000)} litre."
            else: x = r.randint(-8, 20) * 5; f = x * 9 // 5 + 32; s, c = f"{sayi_yaz(x)} °C kaç °F eder?", f"{sayi_yaz(x)} °C = {sayi_yaz(f)} °F (°F = °C × 9/5 + 32)."
            yield "birim", u, s, c
        elif t in ("tarih_sonra", "tarih_fark", "tarih_gun"):
            t0 = datetime.date(2020, 1, 1) + datetime.timedelta(days=r.randint(0, 3650))
            if t == "tarih_sonra":
                n = r.randint(1, 400); t1 = t0 + datetime.timedelta(days=n); k = r.randrange(2)
                yield "tarih.sonra", k, [f"{tarih_yaz(t0)} tarihinden {sayi_yaz(n)} gün sonra hangi tarih olur?",
                                         f"Bugün {tarih_yaz(t0)} ise {sayi_yaz(n)} gün sonra ayın kaçı ve hangi gün olur?"][k], \
                    f"{tarih_yaz(t1)}, {GUNLER[t1.weekday()]}."
            elif t == "tarih_fark":
                t1 = t0 + datetime.timedelta(days=r.randint(1, 900))
                yield "tarih.fark", 0, f"{tarih_yaz(t0)} ile {tarih_yaz(t1)} arasında kaç gün vardır?", f"{sayi_yaz((t1 - t0).days)} gün."
            else:
                k = r.randrange(2)
                yield "tarih.gun", k, [f"{tarih_yaz(t0)} haftanın hangi günüdür?", f"{tarih_yaz(t0)} hangi güne denk gelir?"][k], f"{tarih_yaz(t0)}, {GUNLER[t0.weekday()]} günüdür."
        elif t == "sirala_alfabe":
            grup = r.choice(sorted(SOZCUKLER)); l = r.sample(SOZCUKLER[grup], r.randint(4, 7)); s = sorted(l, key=tr_kucuk_anahtar)
            k = r.randrange(2)
            yield "liste.sirala_alfabe", k, [f"Şu sözcükleri Türk alfabesine göre sırala: {', '.join(l)}", f"Alfabetik sıraya koy: {', '.join(l)}"][k], ", ".join(s)
        elif t == "sirala_sayi":
            l = r.sample(range(1, 1000), r.randint(5, 8)); azalan = r.random() < 0.5
            yield "liste.sirala_sayi", int(azalan), f"Şu sayıları {'büyükten küçüğe' if azalan else 'küçükten büyüğe'} sırala: {', '.join(map(str, l))}", \
                ", ".join(map(str, sorted(l, reverse=azalan)))
        elif t == "say":
            if r.random() < 0.5:
                grup = r.choice(sorted(SOZCUKLER)); l = r.sample(SOZCUKLER[grup], r.randint(3, 9))
                yield "liste.say", 0, f"Bu listede kaç öğe var? {', '.join(l)}", f"{sayi_yaz(len(l))} öğe var."
            else:
                c = r.choice(CUMLELER)
                yield "liste.say", 1, f"Şu cümlede kaç sözcük var: \"{c}\"", f"{sayi_yaz(len(c.split()))} sözcük var."
        elif t == "json":
            ad, yas, sehir = r.choice(ADLAR), r.randint(18, 80), r.choice(SEHIRLER)
            k = r.randrange(2)
            yield "bicim.json", k, [f"Şu bilgiyi JSON nesnesine çevir: ad {ad}, yaş {yas}, şehir {sehir}",
                                    f"\"{ad}, {yas} yaşında; yaşadığı şehir: {sehir}\" bilgisini ad, yas ve sehir alanları olan bir JSON olarak yaz."][k], \
                json.dumps({"ad": ad, "yas": yas, "sehir": sehir}, ensure_ascii=False)
        elif t == "numarali":
            grup = r.choice(sorted(SOZCUKLER)); l = r.sample(SOZCUKLER[grup], r.randint(3, 6))
            yield "bicim.numarali", 0, f"Şunları numaralı bir liste olarak yaz: {', '.join(l)}", "\n".join(f"{i + 1}. {x}" for i, x in enumerate(l))
        elif t == "buyuk_harf":
            c = r.choice(CUMLELER)
            yield "bicim.buyuk_harf", 0, f"Şu cümleyi tamamen büyük harfle yaz: \"{c}\"", tr_buyuk(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", required=True); ap.add_argument("--hedef", type=int, default=2000)
    ap.add_argument("--tohum", type=int, default=20261123)
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    r = random.Random(a.tohum); goruldu, n, dagilim = set(), 0, {}
    yol = os.path.join(a.cikti, "sft_program_tr.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for kat, k, talimat, cevap in uret(r):
            if talimat in goruldu:
                continue
            goruldu.add(talimat)
            f.write(json.dumps({"talimat": talimat, "cevap": cevap, "kategori": kat.split(".")[0], "kalip": f"{kat}.{k}",
                                "lisans": "CC0-1.0", "yontem": "program", "kaynak": "veri_seti/sft_program.py"}, ensure_ascii=False) + "\n")
            n += 1; dagilim[kat] = dagilim.get(kat, 0) + 1
            if n >= a.hedef:
                break
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    man = {"surum": "0.2", "yontem": "program", "tohum": a.tohum, "ornek": n, "tur_dagilimi": dict(sorted(dagilim.items())),
           "lisans": "CC0-1.0", "kod_sha256": sha(os.path.abspath(__file__)), "cikti_sha256": sha(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "tur_dagilimi", "cikti_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
