# SPDX-License-Identifier: GPL-3.0-or-later
"""Değerlendirme takımı v0.2: soru maddelerini deterministik olarak üretir.

Kullanım: python maddeler.py --tekil ../veri_v1/tekil --ud kaynak/ud_boun --cikti maddeler/

Görevler (her biri maddeler/<görev>.jsonl):
  sozluk_bosluk_{tr,en}  Vikisözlük maddesinde başlık sözcüğü ___ ile maskelenir; 4 aday arasından doğru sözcük seçilir.
  sonraki_cumle_{tr,en}  Vikipedi maddesinde bağlamdan sonra gelen gerçek cümle, başka maddelerden 3 cümleye karşı seçilir.
  ud_morfoloji_tr        UD Türkçe-BOUN test cümlesinde bir sözcük aynı lemmanın başka bir çekimiyle değiştirilir;
                         model özgün cümleye daha yüksek olasılık vermelidir (en küçük çift).
Yalnızca eğitimde görülmemiş metin kullanılır: Vikimedia maddeleri v1'in doğrulama tarafından (crc32 < 0,01·2^32)
seçilir; UD BOUN eğitim verisinde yoktur. Bütün rastgele seçimler sabit tohumlu ve sıralı girdilerle yapılır.
"""
import argparse, hashlib, json, os, random, re, unicodedata, zlib

from kaynakca_kesici import temizle

SURUM = "0.2"
TOHUM = 20261018
ESIK = int(0.01 * 2**32)  # hazirla_v1.py ile aynı doğrulama bölmesi
N = 500
HARF_BUYUK = "A-ZÇĞİÖŞÜÂÎÛ"
ALFABE = {"tr": re.compile(r"[a-zçğıöşüâîû]+"), "en": re.compile(r"[a-z]+")}  # Vikisözlük her dilden madde içerir


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def dogrulama_satirlari(tekil, ad):
    """(başlık, metin) çiftleri; yalnızca v1 doğrulama tarafındaki satırlar, dosya sırasıyla."""
    with open(os.path.join(tekil, ad + ".txt"), encoding="utf-8") as ft, \
            open(os.path.join(tekil, ad + ".koken.tsv"), encoding="utf-8") as fk:
        for metin, koken in zip(ft, fk):
            m = unicodedata.normalize("NFC", metin.strip())
            if m and zlib.crc32((m + "\n").encode("utf-8")) < ESIK:
                yield koken.rstrip("\n").split("\t")[3], m


def sozluk_bosluk(tekil, ad, dil):
    havuz = []
    for baslik, metin in dogrulama_satirlari(tekil, ad):
        b = unicodedata.normalize("NFC", baslik)
        if not (ALFABE[dil].fullmatch(b) and 3 <= len(b) <= 15):
            continue
        maske = re.sub(re.escape(b), "___", metin, flags=re.IGNORECASE)[:300]
        kok = b[:max(3, len(b) - 3)]  # v0.2: kök bağlamda geçiyorsa (ör. "kaydolmak eyleminin ... çekimi") madde kopyalamayla çözülür
        if "___" in maske and len(maske) >= 80 and kok.lower() not in maske.lower():
            havuz.append((b, maske))
    havuz.sort()
    rng = random.Random(TOHUM)
    secim = rng.sample(havuz, min(N, len(havuz)))
    sozcukler = sorted({b for b, _ in havuz})
    etiket = "Sözcük:" if dil == "tr" else "Word:"
    maddeler = []
    for b, maske in secim:
        uygun = [s for s in sozcukler if s != b and abs(len(s) - len(b)) <= 2]
        adaylar = [b] + rng.sample(uygun, 3)
        rng.shuffle(adaylar)
        maddeler.append({"baglam": f"{maske}\n{etiket}", "adaylar": [" " + a for a in adaylar],
                         "dogru": adaylar.index(b), "kaynak": ad, "baslik": b})
    return maddeler


CUMLE = re.compile(rf"(?<=[.!?])\s+(?=[\"“(]?[{HARF_BUYUK}])")


def sonraki_cumle(tekil, ad):
    belgeler = []
    for baslik, metin in dogrulama_satirlari(tekil, ad):
        c = [s.strip() for s in CUMLE.split(temizle(metin)) if s.strip()]
        if len(c) >= 5:
            belgeler.append((baslik, c))
    belgeler.sort()
    rng = random.Random(TOHUM)
    uygun = lambda s: 40 <= len(s.encode("utf-8")) <= 200  # bayt: bayt modelinin 256 penceresine sığmalı
    secim = rng.sample(range(len(belgeler)), min(N, len(belgeler)))
    maddeler = []
    for i in secim:
        baslik, c = belgeler[i]
        adaylar_k = [k for k in range(2, len(c)) if uygun(c[k])]
        if not adaylar_k:
            continue
        k = rng.choice(adaylar_k)
        baglam = " ".join(c[:k])[-600:]
        celdirici = []
        while len(celdirici) < 3:
            j = rng.randrange(len(belgeler))
            if j == i:
                continue
            aday = [s for s in belgeler[j][1] if uygun(s)]
            if aday:
                celdirici.append(rng.choice(aday))
        adaylar = [c[k]] + celdirici
        rng.shuffle(adaylar)
        maddeler.append({"baglam": baglam, "adaylar": [" " + a for a in adaylar],
                         "dogru": adaylar.index(c[k]), "kaynak": ad, "baslik": baslik})
    return maddeler


def conllu(yol):
    cumleler, simdiki, kimlik = [], [], None
    for satir in open(yol, encoding="utf-8"):
        satir = satir.rstrip("\n")
        if satir.startswith("# sent_id"):
            kimlik = satir.split("=", 1)[1].strip()
        elif not satir:
            if simdiki:
                cumleler.append((kimlik, simdiki)); simdiki = []
        elif not satir.startswith("#"):
            a = satir.split("\t")
            if a[0].isdigit():
                simdiki.append({"form": a[1], "lemma": a[2], "upos": a[3], "feats": a[5], "misc": a[9]})
    return cumleler


def birlestir(tokenler):
    return "".join(t["form"] + ("" if "SpaceAfter=No" in t["misc"] else " ") for t in tokenler).strip()


def ud_morfoloji(ud):
    egitim, test = conllu(os.path.join(ud, "tr_boun-ud-train.conllu")), conllu(os.path.join(ud, "tr_boun-ud-test.conllu"))
    bicim = {}
    for _, toks in egitim + test:
        for t in toks:
            if t["upos"] in ("NOUN", "VERB"):
                bicim.setdefault((t["lemma"], t["upos"]), {}).setdefault(t["form"], t["feats"])
    rng = random.Random(TOHUM)
    maddeler = []
    for kimlik, toks in sorted(test, key=lambda x: x[0]):
        ozgun = birlestir(toks)
        if len(ozgun.encode("utf-8")) > 240:
            continue
        adaylar = []
        for i, t in enumerate(toks):
            if i == 0 or t["upos"] not in ("NOUN", "VERB"):  # ilk sözcük: büyük harf farkı ipucu olurdu
                continue
            digerleri = sorted(f for f, ft in bicim.get((t["lemma"], t["upos"]), {}).items()
                               if f.lower() != t["form"].lower() and ft != t["feats"] and f == f.lower())
            if digerleri:
                adaylar.append((i, digerleri))
        if not adaylar:
            continue
        i, digerleri = rng.choice(adaylar)
        yeni = [dict(t) for t in toks]
        yeni[i]["form"] = rng.choice(digerleri)
        maddeler.append({"iyi": ozgun, "kotu": birlestir(yeni), "kimlik": kimlik,
                         "degisen": [toks[i]["form"], yeni[i]["form"]], "kaynak": "UD_Turkish-BOUN r2.18 test"})
    return maddeler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tekil", required=True); ap.add_argument("--ud", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    gorevler = {
        "sozluk_bosluk_tr": lambda: sozluk_bosluk(a.tekil, "trwiktionary", "tr"),
        "sozluk_bosluk_en": lambda: sozluk_bosluk(a.tekil, "enwiktionary", "en"),
        "sonraki_cumle_tr": lambda: sonraki_cumle(a.tekil, "trwiki"),
        "sonraki_cumle_en": lambda: sonraki_cumle(a.tekil, "enwiki"),
        "ud_morfoloji_tr": lambda: ud_morfoloji(a.ud),
    }
    man = {"surum": SURUM, "tohum": TOHUM, "gorevler": {}}
    for ad, f in gorevler.items():
        m = f()
        yol = os.path.join(a.cikti, ad + ".jsonl")
        with open(yol, "w", encoding="utf-8") as o:
            for x in m:
                o.write(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n")
        man["gorevler"][ad] = {"madde": len(m), "sha256": sha256(yol)}
        print(ad, len(m), flush=True)
    girdiler = {n: sha256(os.path.join(a.tekil, n)) for n in
                ("trwiktionary.txt", "enwiktionary.txt", "trwiki.txt", "enwiki.txt")}
    girdiler.update({n: sha256(os.path.join(a.ud, n)) for n in
                     ("tr_boun-ud-train.conllu", "tr_boun-ud-test.conllu", "LICENSE.txt")})
    man["girdiler"] = girdiler
    with open(os.path.join(a.cikti, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
