# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: Vikipedi giriş paragrafından okuma-anlama ve "tanınan kişi/yer" karşı örnekleri (CC BY-SA 4.0).

Kullanım: python veri_seti/sft_okuma.py --wiki trwiki-...-cirrussearch-content.json.gz --cikti sft_okuma/ [--oran 0.5] [--tohum 20261125] \
    [--hedef-okuma 2400] [--hedef-taninan 1000] [--asgari-baglanti 150] --degerlendirme <dosyalar> [--disla istemler_pilot.py]
Okuma (kategori "okuma"): paragraf + soru; cevap paragraftan düzenli ifadeyle çıkarılır:
  dogum/olum tarihi ve yeri (paragraf "(G Ay YYYY, Yer – G Ay YYYY, Yer)" kalıbını taşıyorsa), il-ilçe (yer maddeleri), yil_cumle ("Metinde YYYY
  yılıyla ilgili ne deniyor?": paragrafta o yıl yalnız bir cümlede geçer, cevap o cümle), bosluk (o cümlede yıl yerine ____; cevap yıl),
  yok (kişi paragrafında doğum yeri geçmiyorsa o sorulur; cevap "Metinde bu bilgi yok." türünden).
Tanınan (kategori "tanim_kisi"/"yer"): sft_bilmiyorum.py'deki kişi/yer soru kalıplarının aynıları, gelen bağlantısı --asgari-baglanti'dan çok olan
  gerçek maddelerle; cevap giriş cümle(leri). Amaç: bilmiyorum kalıplarının gerçek adlara taşmaması.
Elenenler: sft_sablon.py ile aynı (v1 doğrulama tarafı, listeler, anlam ayrımı, 8 sözcüklük değerlendirme çakışması), telaffuz/IPA içeren paragraflar.
Deterministik: madde seçimi crc32("okuma:" + başlık), kalıp random.Random(f"{tohum}:{page_id}"), son seçim blake2b sırası.
"""
import argparse, hashlib, json, os, random, re, sys, zlib
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_kalip as K  # noqa: E402
import sft_sablon as S  # noqa: E402
import sft_bilmiyorum as B  # noqa: E402

AY = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"
TAR = rf"\d{{1,2}} (?:{AY}) \d{{3,4}}"
YERK = r"[A-ZÇĞİÖŞÜÂÎ][^–\-;()\d]{1,40}?"
DO = re.compile(rf"\((?:d\. |doğum: )?({TAR})(?:,? ({YERK}))?\s*(?:[–-]\s*(?:ö\. )?({TAR})(?:,? ({YERK}))?)?\)")
ILCE = re.compile(r"([A-ZÇĞİÖŞÜ][a-zçğıöşüâî]+) ilinin ([A-ZÇĞİÖŞÜ][a-zçğıöşüâî]+) ilçesine bağlı")
YIL = re.compile(r"(?<!\d)(1[0-9]{3}|20[0-2][0-9])(?!\d)")
IPA = re.compile(r"telaffuz|ˈ|\[[^\]]*[əɪʊɛɔʃ]|[\u0370-\u1fff\u3040-\ud7ff]")  # telaffuz ve Latin dışı yazılar
YIL_BAGLAM = re.compile(r"(?<!\d)(?:1[0-9]{3}|20[0-2][0-9])(?:['’](?:de|da|te|ta|den|dan|ten|tan)\b| yıl)")
KESIK = re.compile(r"(?:\b[IVXLC]+|\b(?:ö|d|bkz|yy|vb|Dr|Prof))\.$")
BICIM = ["Aşağıdaki metni oku ve soruyu cevapla.\n\n{P}\n\nSoru: {Q}", "{P}\n\nMetne göre: {Q}", "Metin: {P}\n\n{Q}", "{Q} Cevabı şu metinde ara:\n\n{P}"]
SORULAR = {
    "dogum_tarih": ["{X} ne zaman doğmuştur?", "{X} hangi tarihte doğdu?"], "dogum_yer": ["{X} nerede doğmuştur?", "{X} hangi yerde doğdu?"],
    "olum_tarih": ["{X} ne zaman ölmüştür?", "{X} hangi tarihte hayatını kaybetti?"], "olum_yer": ["{X} nerede ölmüştür?"],
    "ilce": ["{X} hangi ilin hangi ilçesine bağlıdır?", "{X} nereye bağlıdır?"],
    "yil_cumle": ["{Y} yılı hakkında ne söyleniyor?", "{Y} yılında ne olmuş? Metindeki cümleyi yaz."],
    "bosluk": ["Boşluğa hangi yıl gelmelidir? \"{C}\"", "Şu cümledeki boşluğu doldur: \"{C}\""]}
YOK = ["Metinde bu bilgi yok.", "Verilen metinde bu yazmıyor.", "Metinden bu öğrenilemiyor; bilgi verilmemiş.", "Bu bilgi metinde geçmiyor."]


def saglam(c):
    """Cümle bölme hatasıyla kesilmemiş: parantezler dengeli, sonu kısaltma ya da Roma rakamı değil."""
    return c.count("(") == c.count(")") and not KESIK.search(c) and c[-1] in ".!?\"”"


TAN_YER = ["{X} nerededir?", "{X} nasıl bir yer? Kısaca anlat.", "{X} hakkında bilgi verir misin?"]


def okuma(d, giris, baslik, kat, r):
    c = S.cumleler(giris); n = len(S.sozcukler(giris)); out = []
    if re.match(r"(?:NGC|IC|HD|HR|Messier) ?\d", baslik): return out  # kalıplaşmış gök cismi maddeleri çeşitliliği bozar
    if not (3 <= len(c) and 40 <= n <= 170) or IPA.search(giris): return out
    kisi = bool(S.KISI.search(kat)); m = DO.search(c[0]) if kisi else None
    if m and m.start() != c[0].find("("): m = None  # ilk parantez değilse kalıp yanlış yeri yakalayabilir
    ad_x = re.sub(r"\s*\([^)]*\)$", "", baslik)
    aday = []
    if m:
        for ad, g in (("dogum_tarih", m.group(1)), ("dogum_yer", m.group(2)), ("olum_tarih", m.group(3)), ("olum_yer", m.group(4))):
            if g: aday.append((ad, {"X": ad_x}, g.strip(" ,")))
        if not m.group(2) and not re.search(r"doğ(?:du|muş|umlu)|doğum yeri|['’](?:de|da|te|ta) doğ", giris) : aday += [("dogum_yer_yok", {"X": ad_x}, None)] * 2
    if not kisi and S.YER.search(kat):
        z = ILCE.search(c[0])
        if z: aday.append(("ilce", {"X": ad_x.split(",")[0]}, f"{z.group(1)} ilinin {z.group(2)} ilçesine bağlıdır."))
    yillar = {}
    for k, cu in enumerate(c[1:], 1):
        for y in set(YIL.findall(cu)): yillar.setdefault(y, []).append(k)
    tek = sorted(y for y, ks in yillar.items() if len(ks) == 1 and len(YIL.findall(c[ks[0]])) == 1 and giris.count(y) == 1 and YIL_BAGLAM.search(c[ks[0]]) and saglam(c[ks[0]]) and 6 <= len(c[ks[0]].split()) <= 40)
    if tek:
        y = r.choice(tek); cu = c[yillar[y][0]]
        aday += [("yil_cumle", {"Y": y}, cu), ("bosluk", {"C": YIL.sub("____", cu, count=1)}, y)]
    if not aday: return out
    tur, kw, cevap = r.choice(aday); yok = tur.endswith("_yok"); tt = tur.replace("_yok", "")
    k = r.randrange(len(SORULAR[tt])); q = SORULAR[tt][k].format(**kw); b = r.randrange(len(BICIM))
    talimat = BICIM[b].format(P=giris, Q=q)
    if yok: cevap = r.choice(YOK)
    elif tur in ("dogum_tarih", "olum_tarih", "dogum_yer", "olum_yer", "bosluk"): cevap = cevap if cevap.endswith(".") else cevap + "."
    return [("okuma", f"okuma.{tur}.{k}.{b}", talimat, cevap)]


def taninan(d, giris, baslik, kat, r, asgari):
    if (d.get("incoming_links") or 0) < asgari or IPA.search(giris): return []
    kisi, yer = bool(S.KISI.search(kat)), bool(S.YER.search(kat)); tur = "kisi" if kisi else "yer" if yer else None
    c = S.cumleler(giris)
    if not tur or not c or len(c[0].split()) < 6: return []
    kalip = [B.SORU["kisi"][j] for j in (0, 1, 10)] if kisi else TAN_YER  # yalnız giriş cümlesinin cevaplayabileceği kalıplar
    k = r.randrange(len(kalip)); t = kalip[k]
    if not kisi and not re.search(r"\b(?:ilidir|ili|ilinin|iline|ilçe\w*|şehir\w*|şehr\w*|kenti\w*|kenttir|ülke\w*|eyalet\w*|kasaba\w*|başkent\w*|semt\w*)\b", c[0]): return []
    cevap = c[0] if len(S.sozcukler(c[0])) >= 20 or len(c) == 1 else f"{c[0]} {c[1]}"
    if not kisi and re.search(r"\b(mahalle|köy|bucak)", c[0]): return []  # gelen bağlantısı gezinme kutularından çok olan küçük yerler "tanınan" değildir
    if len(S.sozcukler(cevap)) > 60 or not saglam(cevap): return []
    return [("tanim_kisi" if kisi else "yer", f"taninan.{tur}.{k}", t.format(X=re.sub(r"\s*\([^)]*\)$", "", baslik), M="", m=""), cevap)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--wiki", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--oran", type=float, default=0.5)
    ap.add_argument("--tohum", type=int, default=20261125); ap.add_argument("--hedef-okuma", type=int, default=2400); ap.add_argument("--hedef-taninan", type=int, default=1000)
    ap.add_argument("--asgari-baglanti", type=int, default=150); ap.add_argument("--degerlendirme", nargs="*", default=[]); ap.add_argument("--disla"); ap.add_argument("--kaliplar"); a = ap.parse_args()
    global YOK
    YOK = K.degistir(YOK, "okuma.YOK", K.yukle(a.kaliplar)); kirli, deg = S.degerlendirme_kumesi(a.degerlendirme); disla = set()
    if a.disla:
        sys.path.insert(0, os.path.dirname(os.path.abspath(a.disla))); import istemler_pilot; disla = {t.casefold() for _, t, _ in istemler_pilot.ISTEMLER}
    esik = int(a.oran * 2**32); say = {k: 0 for k in ("madde", "secilen", "v1_dogrulama", "cakisma", "dislanan", "kesik")}; hav = {"okuma": [], "taninan": []}
    for d, kesik in S.maddeler(a.wiki):
        if kesik: say["kesik"] = 1; break
        say["madde"] += 1; baslik = (d.get("title") or "").strip(); giris = S.nfc((d.get("opening_text") or "").replace("\n", " ").strip())
        if d.get("namespace") != 0 or not baslik or not giris or "anlam ayrımı" in baslik or re.search(r"(?i)\blistesi\b|^liste", baslik): continue
        sec = zlib.crc32(("okuma:" + baslik).encode()) < esik; cok = (d.get("incoming_links") or 0) >= a.asgari_baglanti
        if not (sec or cok): continue
        if zlib.crc32((S.nfc((d.get("text") or "").replace("\n", " ").strip()) + "\n").encode()) < S.ESIK: say["v1_dogrulama"] += 1; continue
        say["secilen"] += 1; giris = re.sub(r"\s*\(koordinatlar[^)]*\)", "", giris); giris = re.sub(r"^(?:Mahallenin|Köyün|İlçenin)\s+(?:\w+\s+){1,2}yeri\s+(?:(?:Mahallenin|Köyün|İlçenin)\s+(?:\w+\s+){1,2}yeri\s+)*", "", giris); kat = " ".join(d.get("category") or [])
        url = f"https://tr.wikipedia.org/w/index.php?title={quote(baslik.replace(' ', '_'))}&oldid={d.get('version')}"
        for ad, l in (("okuma", okuma(d, giris, baslik, kat, random.Random(f"{a.tohum}:o:{d.get('page_id')}")) if sec else []),
                      ("taninan", taninan(d, giris, baslik, kat, random.Random(f"{a.tohum}:t:{d.get('page_id')}"), a.asgari_baglanti) if cok else [])):
            for kt, kl, t, c in l:
                if t.casefold() in disla: say["dislanan"] += 1; continue
                if kirli and (S.parcalar8(t) | S.parcalar8(c)) & kirli: say["cakisma"] += 1; continue
                hav[ad].append({"talimat": t, "cevap": c, "kategori": kt, "kalip": kl, "kaynak_url": url, "kaynak_baslik": baslik, "kaynak_revizyon": d.get("version"),
                                "lisans": "CC BY-SA 4.0", "yontem": "sablon"})
    os.makedirs(a.cikti, exist_ok=True); cik, dag = {}, {}
    for ad, hedef in (("okuma", a.hedef_okuma), ("taninan", a.hedef_taninan)):
        l = sorted(hav[ad], key=lambda x: (hashlib.blake2b(f"{a.tohum}|{x['talimat']}".encode(), digest_size=8).digest(), x["talimat"]))
        if ad == "okuma":  # tür dengesi: hiçbir tür hedefin %22'sini aşmaz
            ust, tut, tek = int(hedef * 0.22), [], {}
            for x in l:
                t = x["kalip"].split(".")[1]
                if tek.get(t, 0) < ust: tut.append(x); tek[t] = tek.get(t, 0) + 1
                if len(tut) >= hedef: break
            l = tut
        l = l[:hedef]; yol = os.path.join(a.cikti, f"sft_{ad}.jsonl")
        with open(yol, "w", encoding="utf-8") as f:
            for x in l: f.write(json.dumps(x, ensure_ascii=False) + "\n")
        for x in l: k = ".".join(x["kalip"].split(".")[:2]); dag[k] = dag.get(k, 0) + 1
        cik[f"sft_{ad}.jsonl"] = {"ornek": len(l), "havuz": len(hav[ad]), "sha256": S.dosya_ozeti(yol)}
    man = {"surum": "0.1", "yontem": "sablon", "tohum": a.tohum, "oran": a.oran, "asgari_baglanti": a.asgari_baglanti, "sayac": say, "tur_dagilimi": dict(sorted(dag.items())),
           "dokum": os.path.basename(a.wiki), "dokum_sha256": S.dosya_ozeti(a.wiki), "degerlendirme_dosyalari": deg, "lisans": "CC BY-SA 4.0",
           "kod_sha256": {f: S.dosya_ozeti(p) for f, p in (("sft_okuma.py", os.path.abspath(__file__)), ("sft_sablon.py", S.__file__), ("sft_bilmiyorum.py", B.__file__))}, "ciktilar": cik}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("sayac", "tur_dagilimi", "ciktilar")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
