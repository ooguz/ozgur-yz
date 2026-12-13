# SPDX-License-Identifier: GPL-3.0-or-later
"""Sunum modeli SFT verisi: viki makalesi -> (ana hat, Beamer) çiftleri.

Kullanım: python3 veri_uret.py --kaynak trwiki:tr:1000:DOSYA.jsonl[.gz] [--kaynak ...] --cikti DIZIN [--en-cok N]
Girdi satırları: cirrussearch içerik satırları ya da {title, page_id, source_text}.
Her örnek kendi tohumuyla (sha256(kaynak:page_id)) üretilir: sıra ve süreç sayısı sonucu değiştirmez.
Çıktı: DIZIN/egitim.jsonl, DIZIN/dogrulama.jsonl (sayfa kimliğine göre %2), DIZIN/ozet.json.
"""
import argparse, gzip, hashlib, json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anahat   # noqa: E402
import viki     # noqa: E402

KAYNAK_ADI = {"trwiki": ("Vikipedi katkıcıları", "tr"), "trwikibooks": ("Vikikitap katkıcıları", "tr"),
              "enwiki": ("Wikipedia contributors", "en"), "enwikibooks": ("Wikibooks contributors", "en"),
              "trwikivoyage": ("Vikigezgin katkıcıları", "tr"), "trwikinews": ("Vikihaber katkıcıları", "tr")}
AYLAR = {"tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
                "Kasım", "Aralık"],
         "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                "October", "November", "December"]}
BLOK_ADI = {"tr": ["Tanım", "Not", "Önemli", "Özet", "Hatırlatma"], "en": ["Definition", "Note", "Key point",
                                                                            "Summary", "Remember"]}
EN_COK_KARAKTER = 5200      # girdi + çıktı; ~2048 token sınırının altında kalsın diye (kesin süzme sonra)
EN_COK_SLAYT = 8
TEK_SLAYT_PAYI = 0.25      # tek slaytlı örneklerin bu kadarı tutulur (çoğu viki maddesi kısa)
BASLIKSIZ_BOLUM_PAYI = 0.30   # v2: bölüm kipinde \\section'sız örnek payı
SIRA_PAYI = 0.20         # v3: numaralı listeye çevrilen slayt payı (v2: 0.15)
SIRA_TEMBEL_PAYI = 0.2   # v3: bunların kaçında tüm maddeler "1." yazılır
TEKNIK_VARYANT = 3         # v2: teknik içerikli sayfalar için ek varyant (farklı tohum) sayısı


IZINLI_EK = set("–—“”‘’…•€„«»")


def karakter_uygun(t):
    """pdflatex + T1 + utf8 ile güvenle dizilebilen karakterler: ASCII, Latin-1, Latin Genişletilmiş-A, birkaç tipografi işareti."""
    return all((0x20 <= ord(c) < 0x7F) or c == "\n" or (0xA0 <= ord(c) < 0x180) or c in IZINLI_EK for c in t)


KOD_IZINLI = set("çÇğĞıİöÖşŞüÜâîûé")


def kod_uygun(tex):
    """v2: lstlisting gövdesinde yalnız ASCII ve LITERATE'te tanımlı harfler (listings utf8 çok baytlıyı dizemez)."""
    for g in re.findall(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", tex, re.S):
        if any(ord(c) > 127 and c not in KOD_IZINLI for c in g):
            return False
    return True


def tohum(*parca):
    return int.from_bytes(hashlib.sha256(":".join(map(str, parca)).encode()).digest()[:8], "big")


def satirlari_oku(yol):
    ac = gzip.open if yol.endswith(".gz") else open
    with ac(yol, "rt", encoding="utf-8") as f:
        for s in f:
            d = json.loads(s)
            if "index" in d:
                continue
            if d.get("namespace", 0) != 0 or not d.get("source_text"):
                continue
            yield d


def _sayi_mi(h):
    h = h.strip().replace(" ", "")
    return bool(h) and re.fullmatch(r"[-+−]?[\d.,]+(%|[A-Za-z]{1,3})?", h) is not None


def tablo_hizala(og, rng):
    """v2: tablo ayırıcı satırına hizalama ekler (sayısal sütun -> ---:, bazen :---:); hücre metni değişmez."""
    for i in range(len(og) - 1):
        a, b = og[i], og[i + 1]
        if a[0] != "satir" or b[0] != "satir" or not a[1].startswith("| ") or not re.fullmatch(r"\|(-{3}\|)+", b[1]):
            continue
        n = b[1].count("|") - 1
        govde, j = [], i + 2
        while j < len(og) and og[j][0] == "satir" and og[j][1].startswith("| "):
            govde.append([c.strip() for c in og[j][1].strip().strip("|").split("|")]); j += 1
        hiz = []
        for c in range(n):
            if govde and all(len(r) == n and _sayi_mi(r[c]) for r in govde):
                hiz.append("---:")
            elif rng.random() < 0.15:
                hiz.append(":---:")
            else:
                hiz.append("---")
        og[i + 1] = ("satir", "|" + "|".join(hiz) + "|")


def _ust_maddeler(og):
    return [k for k, o in enumerate(og) if o[0] == "satir" and o[1].startswith("- ")]


def zenginlestir(slayt, rng, dil):
    """Viki verisinde olmayan ana hat öğelerini (blok, sütun, not, numaralı liste) içerik değiştirmeden ekler.
    v2: her öğe bağımsız seçilir; aynı slaytta blok + sütun + numaralı liste + tablo birlikte görülebilir."""
    og = slayt["ogeler"]
    r_blok, r_not, r_sira, r_sutun = rng.random(), rng.random(), rng.random(), rng.random()
    tablo_hizala(og, rng)
    m = _ust_maddeler(og)
    if m and r_blok < 0.15:
        k = m[0]
        tur = rng.choice(["", "", "[!uyari] " if dil == "tr" else "[!warning] ", "[!ornek] " if dil == "tr" else "[!example] "])
        og[k] = ("satir", "> " + tur + "**" + rng.choice(BLOK_ADI[dil]) + ":** " + og[k][1][2:])
    m = _ust_maddeler(og)
    if len(m) >= 3 and r_not < 0.12:
        k = m[-1]
        if not (k + 1 < len(og) and og[k + 1][0] == "satir" and og[k + 1][1].startswith(" ")):
            og[k] = ("satir", ("Not: " if dil == "tr" else "Note: ") + og[k][1][2:])
    m = _ust_maddeler(og)
    if m and r_sira < SIRA_PAYI:
        # v3: maddeler 1., 2., 3. diye sıralı numaralanır (v2'de hepsi "1." idi; model
        # "2." görünce yeni enumerate açıyordu). Markdown'daki tembel "1. 1. 1." yazımı da kalsın diye
        # r_sira'nın küçük bir kısmında hepsi "1." olur.
        tembel = r_sira < SIRA_PAYI * SIRA_TEMBEL_PAYI
        for j, k in enumerate(m):
            og[k] = ("satir", ("1" if tembel else str(j + 1)) + ". " + og[k][1][2:])
    if r_sutun < 0.15 and len(og) >= 3:
        def tablo_satiri(k):
            return og[k][0] == "satir" and og[k][1].startswith("|")
        aday = [k for k in range(1, len(og))
                if (og[k][0] == "kod" or not og[k][1].startswith((" ", "Not:", "Note:")))
                and not (tablo_satiri(k) and tablo_satiri(k - 1))]
        if aday:
            orta = len(og) / 2
            k = min(aday, key=lambda x: (abs(x - orta), x))
            og.insert(k, ("satir", "|||"))


TEKNIK_KAYNAK = ("<syntaxhighlight", "<source", "<code>", "<tt>", "{|")
TEKNIK = re.compile(r"\\texttt|\\begin\{tabular\}|\\begin\{lstlisting\}|\\_")


AD_HAVUZU = []   # v3: yazar/kurum/alt başlık için başka sayfaların başlıkları (sıralı; main doldurur)
KAYNAK_YAZAR_PAYI = 0.2   # v3: yazar alanının bu kadarı eskisi gibi kaynak adı


def _havuzdan(rng):
    return AD_HAVUZU[rng.randrange(len(AD_HAVUZU))] if AD_HAVUZU else ""


def on_bilgi(rng, baslik, kaynak, dil):
    """v3: yazar/kurum/alt başlık değerleri çeşitli (model kapalı bir kümeden seçmeyi değil, kopyalamayı öğrensin)."""
    on = {"baslik": baslik}
    r_alt, r_yazar, r_kaynak, r_kurum = rng.random(), rng.random(), rng.random(), rng.random()
    if r_alt < 0.25:
        on["altbaslik"] = baslik.split(":")[0] if (":" in baslik and r_alt < 0.10) else _havuzdan(rng)
    if r_yazar < 0.6:
        on["yazar"] = KAYNAK_ADI[kaynak][0] if (r_kaynak < KAYNAK_YAZAR_PAYI or not AD_HAVUZU) else _havuzdan(rng)
    if r_kurum < 0.25:
        on["kurum"] = _havuzdan(rng)
    if rng.random() < 0.4:
        ay = rng.randrange(12)
        on["tarih"] = (f"{rng.randint(1, 28)} {AYLAR[dil][ay]} {rng.randint(2015, 2027)}" if dil == "tr"
                       else f"{AYLAR[dil][ay]} {rng.randint(1, 28)}, {rng.randint(2015, 2027)}")
    if rng.random() < 0.6:
        on["tema"] = rng.choice(anahat.TEMALAR)
    if rng.random() < 0.5:
        on["oran"] = "16:9"
    if dil == "en" or rng.random() < 0.3:
        on["dil"] = dil
    return {k: v for k, v in on.items() if v}


def ad_havuzu_doldur(yollar):
    """Tüm kaynak dosyalardaki sayfa başlıkları -> sıralı, tekil havuz (sıra ve süreçten bağımsız)."""
    s = set()
    for yol in yollar:
        for d in satirlari_oku(yol):
            t = d["title"].replace("/", ": ")
            if 3 <= len(t) <= 50 and viki._gecerli_satirici(t) and karakter_uygun(t) and "(" not in t:
                s.add(t)
    AD_HAVUZU[:] = sorted(s)
    return hashlib.sha256("\n".join(AD_HAVUZU).encode()).hexdigest()


def ornek_uret(d, kaynak, dil, varyant=0):
    sayfa = d["page_id"]
    rng = random.Random(tohum(kaynak, sayfa) if varyant == 0 else tohum(kaynak, sayfa, "varyant", varyant))
    baslik = d["title"].replace("/", ": ") if "books" in kaynak else d["title"]
    if not viki._gecerli_satirici(baslik):
        return None
    bolumler = viki.yapi(d["source_text"], rng, baslik)
    if not bolumler:
        return None
    for b in bolumler:
        for s in b["slaytlar"]:
            zenginlestir(s, rng, dil)
    kip = "deste" if rng.random() < 0.6 else "bolum"
    if kip == "deste":
        sec, n = [], 0
        for b in bolumler:
            if n + len(b["slaytlar"]) > EN_COK_SLAYT and sec:
                break
            sec.append({"ad": b["ad"], "slaytlar": b["slaytlar"][:EN_COK_SLAYT]}); n += len(sec[-1]["slaytlar"])
        ah = {"on": on_bilgi(rng, baslik, kaynak, dil), "bolumler": sec}
        cikti = anahat.deste_yaz(ah)
    else:
        basliksiz = rng.random() < BASLIKSIZ_BOLUM_PAYI
        adli = list(bolumler) if basliksiz else [b for b in bolumler if b["ad"]]
        if not adli:
            return None
        if any(len(b["slaytlar"]) >= 2 for b in adli):
            adli = [b for b in adli if len(b["slaytlar"]) >= 2]
        b = adli[rng.randrange(len(adli))]
        ah = {"on": {}, "bolumler": [{"ad": None if basliksiz else b["ad"], "slaytlar": b["slaytlar"][:EN_COK_SLAYT]}]}
        cikti = anahat.bolum_yaz(ah)
    if sum(len(b["slaytlar"]) for b in ah["bolumler"]) == 1 and rng.random() >= TEK_SLAYT_PAYI:
        return None
    girdi = anahat.ana_hat_yaz(ah)
    # Ana hat metni yeniden ayrıştırılınca aynı çıktıyı vermeli (biçim tutarlılığı denetimi).
    ah2 = anahat.ayristir(girdi)
    if (anahat.deste_yaz(ah2) if kip == "deste" else anahat.bolum_yaz(ah2)) != cikti:
        return None
    if len(girdi) + len(cikti) > EN_COK_KARAKTER or not karakter_uygun(girdi + cikti) \
            or not kod_uygun(cikti):
        return None
    return {"id": f"{kaynak}:{sayfa}" + (f":v{varyant}" if varyant else ""), "kaynak": kaynak, "baslik": d["title"], "lisans": "CC-BY-SA-4.0",
            "kip": kip, "dil": dil, "girdi": girdi, "cikti": cikti}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--kaynak", action="append", required=True, help="ad:dil:binde:yol (binde: sayfa kimliği özetine göre seçilen binde pay)")
    a.add_argument("--cikti", required=True)
    a.add_argument("--en-cok", type=int, default=0, help="kaynak başına en çok örnek (0 = sınırsız)")
    a.add_argument("--dogrulama-yuzde", type=int, default=2)
    a.add_argument("--teknik-tam", action="append", default=[],
                   help="v2: bu kaynakta kod/tablo içeren sayfaların hepsi seçilir (binde payından bağımsız)")
    g = a.parse_args()
    os.makedirs(g.cikti, exist_ok=True)
    ozet = {"kaynaklar": {}, "egitim": 0, "dogrulama": 0}
    ozet["ad_havuzu_sha256"] = ad_havuzu_doldur([k.split(":", 3)[3] for k in g.kaynak])
    ozet["ad_havuzu"] = len(AD_HAVUZU)
    print("ad havuzu", len(AD_HAVUZU), ozet["ad_havuzu_sha256"], flush=True)
    with open(os.path.join(g.cikti, "egitim.jsonl"), "w", encoding="utf-8") as fe, \
            open(os.path.join(g.cikti, "dogrulama.jsonl"), "w", encoding="utf-8") as fd:
        for k in g.kaynak:
            ad, dil, binde, yol = k.split(":", 3)
            say = {"makale": 0, "secilen": 0, "ornek": 0, "deste": 0, "bolum": 0, "teknik": 0, "varyant": 0}
            for d in satirlari_oku(yol):
                say["makale"] += 1
                kaynak_metin = d["source_text"]
                teknik_sayfa = ad in g.teknik_tam and any(x in kaynak_metin for x in TEKNIK_KAYNAK)
                payda = tohum("secim", ad, d["page_id"]) % 1000 < int(binde)
                if not payda and not teknik_sayfa:
                    continue
                say["secilen"] += 1
                o = ornek_uret(d, ad, dil)
                if o is None:
                    continue
                if not payda and not TEKNIK.search(o["cikti"]):
                    continue    # yalnız teknik diye seçilen sayfa teknik çıktı vermediyse atılır
                orneklar = [o]
                if TEKNIK.search(o["cikti"]):
                    say["teknik"] += 1
                    for v in range(1, TEKNIK_VARYANT + 1):
                        ov = ornek_uret(d, ad, dil, v)
                        if ov is not None and ov["cikti"] not in {x["cikti"] for x in orneklar}:
                            orneklar.append(ov); say["varyant"] += 1
                # doğrulama ayrımı sayfaya göre: bir sayfanın varyantları aynı tarafta kalır.
                dog = tohum("bolme", o["id"]) % 100 < g.dogrulama_yuzde
                for x in orneklar:
                    (fd if dog else fe).write(json.dumps(x, ensure_ascii=False) + "\n")
                    ozet["dogrulama" if dog else "egitim"] += 1
                    say["ornek"] += 1; say[x["kip"]] += 1
                if g.en_cok and say["ornek"] >= g.en_cok:
                    break
            ozet["kaynaklar"][ad] = say
            print(ad, say, flush=True)
    for f in ("egitim.jsonl", "dogrulama.jsonl"):
        h = hashlib.sha256(open(os.path.join(g.cikti, f), "rb").read()).hexdigest()
        ozet[f + "_sha256"] = h
    json.dump(ozet, open(os.path.join(g.cikti, "ozet.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == "__main__":
    main()
