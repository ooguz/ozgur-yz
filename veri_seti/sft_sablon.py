# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi, yol 2: Türkçe Vikipedi cirrussearch içerik dökümünden şablonla soru–cevap örnekleri üretir.

Kullanım:
  python veri_seti/sft_sablon.py [--wiki trwiki-20251229-cirrussearch-content.json.gz] --cikti sft_sablon/ \
      [--hedef 4000] [--oran 0.01] [--sozluk trwiktionary-...json.gz --hedef-sozluk 1500 --oran-sozluk 0.02]
      [--tohum 20261123] [--degerlendirme dosya.jsonl ...]

Deterministiktir: madde seçimi crc32(başlık) ile, kalıp seçimi random.Random(f"{tohum}:{page_id}") ile yapılır; döküm sırasıyla
okunur, --hedef örneğe ulaşınca durur. Kesik (yarım indirilmiş) bir .gz de okunur (sınama için); manifest bunu kaydeder.

Örnek türleri (kategori) ve kalıp sayısı:
  tanim_kisi (4)  "X kimdir?" vb.; cevap: giriş paragrafının ilk 1-2 cümlesi. Kişi: kategorilerde "doğumlular"/"ölenler".
  tanim      (5)  "X nedir?" vb.; cevap aynı biçimde.
  yer        (2)  "X nerededir?"; kategorilerde köy/ilçe/il/şehir/mahalle/belde; cevap ilk cümle.
  ozet       (4)  giriş paragrafı (4+ cümle, 60-250 sözcük) verilir, tek cümlelik özet istenir; cevap paragrafın ilk cümlesi
                  (çıkarımsal; Vikipedi giriş cümlesi maddenin tanımıdır). Bu türün kalitesi sınırlıdır, README'ye bkz.
Elenenler: ad alanı 0 dışı, anlam ayrımı ve liste sayfaları, v1 doğrulama tarafına düşen maddeler (crc32(satır) < 0,01·2^32,
hazirla_v1.py ile aynı satır biçimi; değerlendirme takımının sonraki_cumle maddeleri oradan gelir), değerlendirme
dosyalarıyla 8 sözcüklük ortak dizi içeren örnekler (Belebele, XCOPA, değerlendirme takımı maddeleri).
Vikisözlük (--sozluk, isteğe bağlı; vikimetnin Türkçe bölümünden):
  sozluk_anlam (4)  "X kelimesi ne demek?" vb.; cevap: türüyle (ad, eylem, sıfat…) en çok 3 tanım
  sozluk_es    (2)  eş anlamlılar (Eş anlamlılar bölümü);  sozluk_zit (2)  zıt anlamlılar (Zıt anlamlılar bölümü)
  Yalnız tek sözcüklük, küçük harfli Türkçe başlıklar; çekimli biçim maddeleri ("… fiilinin … çekimi") ve v1 doğrulama
  tarafı (sozluk_bosluk maddelerinin kaynağı) elenir.
Şema (JSONL): talimat, cevap, kategori, kalip, kaynak_url, kaynak_baslik, kaynak_revizyon, lisans, yontem="sablon".
Lisans: CC BY-SA 4.0 (Vikipedi metni); türetilen veri de CC BY-SA 4.0'dır ve kaynak_url ile atıf taşır.
"""
import argparse, gzip, hashlib, json, os, random, re, unicodedata, zlib
from urllib.parse import quote

ESIK = int(0.01 * 2**32)
KALIPLAR = {
    "tanim_kisi": ["{X} kimdir?", "{X} kim? Kısaca anlat.", "Bana {X} hakkında kısa bilgi verir misin?",
                   "{X} hakkında iki cümlelik bir tanıtım yaz."],
    "tanim": ["{X} nedir?", "{X} ne demektir? Kısaca açıkla.", "{X} hakkında kısa bilgi verir misin?",
              "Kısaca anlatır mısın: {X}", "{X} için kısa bir ansiklopedi tanımı yaz."],
    "yer": ["{X} nerededir?", "{X} nerede bulunur? Kısaca söyle."],
    "ozet": ["Aşağıdaki metni tek cümleyle özetle:\n\n{P}", "Şu paragrafın ana fikri nedir?\n\n{P}",
             "{P}\n\nBu metin neyi anlatıyor? Tek cümleyle söyle.", "Bu paragrafı kısaltıp tek cümlede anlat:\n\n{P}"],
}
YER = re.compile(r"(köyleri|ilçeleri|illeri|şehirleri|kentleri|mahalleleri|beldeleri|kasabaları)\b")
KISI = re.compile(r"(doğumlular|ölenler)\b")
KISALTMA = re.compile(r"\b(?:Dr|Prof|Doç|Yrd|vb|vs|bkz|örn|yy|M\.Ö|M\.S|St|Mr|No|Op|Av|Alb|Gen|Org|Tuğg|Yzb|Bnb|Hz|Sn|Ltd|Şti)\.$")
CUMLE_SONU = re.compile(r"(?<=[.!?])\s+(?=[\"'“(]?[A-ZÇĞİÖŞÜÂÎÛ0-9])")
SOZCUK = re.compile(r"\w+", re.UNICODE)


def nfc(s):
    return unicodedata.normalize("NFC", s)


def cumleler(metin):
    parcalar, tampon = [], ""
    for p in CUMLE_SONU.split(metin.strip()):
        tampon = f"{tampon} {p}".strip() if tampon else p
        if not KISALTMA.search(tampon) and not re.search(r"\b[A-ZÇĞİÖŞÜ]\.$", tampon):  # "A." gibi baş harf kısaltması değilse
            parcalar.append(tampon); tampon = ""
    if tampon:
        parcalar.append(tampon)
    return parcalar


def sozcukler(s):
    return SOZCUK.findall(nfc(s).casefold())


def parcalar8(s):
    w = sozcukler(s)
    return {" ".join(w[i:i + 8]) for i in range(len(w) - 7)}


def degerlendirme_kumesi(yollar):
    kume, ozet = set(), {}
    for y in yollar:
        n = 0
        for satir in open(y, encoding="utf-8"):
            d = json.loads(satir)
            def gez(v):
                if isinstance(v, str):
                    kume.update(parcalar8(v))
                elif isinstance(v, list):
                    for x in v: gez(x)
                elif isinstance(v, dict):
                    for x in v.values(): gez(x)
            gez(d); n += 1
        ozet[os.path.basename(y)] = {"satir": n, "sha256": dosya_ozeti(y)}
    return kume, ozet


def dosya_ozeti(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def maddeler(gz):
    """(madde, kesik_mi) üretir; yarım .gz dosyasının sonundaki bozuk kısım sessizce bırakılır ve kaydedilir."""
    with gzip.open(gz, "rt", encoding="utf-8") as f:
        try:
            for satir in f:
                d = json.loads(satir)
                if "index" not in d:
                    yield d, False
        except (EOFError, json.JSONDecodeError, zlib.error):
            yield None, True


def ornekler(d, tohum):
    baslik = (d.get("title") or "").strip()
    giris = nfc((d.get("opening_text") or "").replace("\n", " ").strip())
    giris = re.sub(r"\s*\(koordinatlar[^)]*\)", "", giris)  # koordinat parantezi cevapta gürültü
    if d.get("namespace") != 0 or not baslik or not giris or "anlam ayrımı" in baslik or re.search(r"(?i)\blistesi\b|^liste", baslik):
        return []
    satir = (nfc((d.get("text") or "").replace("\n", " ").strip()) + "\n").encode("utf-8")
    if zlib.crc32(satir) < ESIK:  # v1 doğrulama tarafı: değerlendirme maddelerinin kaynağı, kullanılmaz
        return []
    c = cumleler(giris)
    if not c or len(sozcukler(c[0])) < 6 or sozcukler(baslik)[:1] and sozcukler(baslik)[0] not in sozcukler(" ".join(c[:2])):
        return []
    rnd = random.Random(f"{tohum}:{d.get('page_id')}")
    kat = " ".join(d.get("category") or [])
    cevap = c[0] if len(sozcukler(c[0])) >= 20 or len(c) == 1 else f"{c[0]} {c[1]}"
    if len(sozcukler(cevap)) > 70:
        return []
    tur = "tanim_kisi" if KISI.search(kat) else "yer" if YER.search(kat) else "tanim"
    if tur == "yer":
        cevap = c[0]
    secim = [(tur, rnd.randrange(len(KALIPLAR[tur])))]
    n = len(sozcukler(giris))
    if len(c) >= 4 and 60 <= n <= 250 and rnd.random() < 0.6:
        secim.append(("ozet", rnd.randrange(len(KALIPLAR["ozet"]))))
    url = f"https://tr.wikipedia.org/w/index.php?title={quote(baslik.replace(' ', '_'))}&oldid={d.get('version')}"
    out = []
    for t, k in secim:
        talimat = KALIPLAR[t][k].format(X=baslik, P=giris)
        out.append({"talimat": talimat, "cevap": c[0] if t == "ozet" else cevap, "kategori": t, "kalip": f"{t}.{k}",
                    "kaynak_url": url, "kaynak_baslik": baslik, "kaynak_revizyon": d.get("version"),
                    "lisans": "CC BY-SA 4.0", "yontem": "sablon"})
    return out


SOZLUK_KALIPLARI = {
    "sozluk_anlam": ['"{W}" kelimesi ne demek?', "{W} sözcüğünün anlamı nedir?", '"{W}" ne anlama gelir? Kısaca açıkla.',
                     "Sözlükte {W} nasıl tanımlanır?"],
    "sozluk_es": ["{W} kelimesinin eş anlamlıları nelerdir?", '"{W}" ile aynı anlama gelen kelimeler hangileri?'],
    "sozluk_zit": ["{W} kelimesinin zıt anlamlısı nedir?", '"{W}" sözcüğünün karşıtı ne?'],
}
TUR_ADI = {"Ad": "ad", "Eylem": "eylem", "Sıfat": "sıfat", "Zarf": "zarf", "Zamir": "zamir", "Bağlaç": "bağlaç",
           "Ünlem": "ünlem", "Edat": "edat"}
SOZ_BASLIK = re.compile(r"^[a-zçğıöşüâîû]+$")
# Çekimli biçim maddeleri ("… fiilinin bildirme kipi … çekimi", "… adının belirtme hâli"): kalıp cümle, sözlük anlamı değil
CEKIM = re.compile(r"\b(fiilinin|eyleminin|adının|sözcüğünün|kelimesinin|sıfatının|zamirinin)\b.*\b(çekimi|hâli|hali|biçimi)\b")
VURGU = re.compile("'{2,}")


def vikimetin_temizle(t):
    t = re.sub(r"\{\{(?:t|mânâ)\|(?:dil=\w+\|)?([^{}]*)\}\}",
               lambda m: "(" + ", ".join(x for x in m.group(1).split("|") if x and "=" not in x and x != "tr") + ")", t)
    t = re.sub(r"\{\{(mecaz|eskimiş|argo|halk ağzı|şaka|teknik)\|[^{}]*\}\}", r"(\1)", t)
    for _ in range(3):
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = VURGU.sub("", t)
    t = re.sub(r"\(\s*\)", "", t)
    return re.sub(r"\s+", " ", t).strip(" ;,")


def sozluk_ayristir(kaynak):
    """Türkçe bölümünden (tür, tanım) listesi, eş anlamlılar, zıt anlamlılar."""
    i = kaynak.find("==Türkçe==")
    if i < 0:
        return [], [], []
    bolum = kaynak[i + 10:]
    j = re.search(r"\n==[^=]", bolum)
    bolum = bolum[:j.start()] if j else bolum
    tanimlar, es, zit, tur, alt = [], [], [], None, None
    for satir in bolum.split("\n"):
        m = re.match(r"^(=+)\s*([^=]+?)\s*=+\s*$", satir)
        if m:
            alt = m.group(2)
            if alt in TUR_ADI:
                tur = TUR_ADI[alt]
            continue
        if re.match(r"^#(?![*:#])", satir) and tur:
            t = vikimetin_temizle(satir[1:])
            yalniz_etiket = re.fullmatch(r"\([^)]*\)", t) is not None
            if t and not yalniz_etiket and len(sozcukler(t)) >= 1:
                tanimlar.append((tur, t))
        elif alt in ("Eş anlamlılar", "Zıt anlamlılar"):
            k = [x for x in re.findall(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]", satir) if ":" not in x]
            (es if alt == "Eş anlamlılar" else zit).extend(k)
    def tekil(liste):
        return list(dict.fromkeys(x.strip() for x in liste if x.strip()))
    return tanimlar, tekil(es), tekil(zit)


def sozluk_ornekleri(d, tohum):
    w = (d.get("title") or "").strip()
    if d.get("namespace") != 0 or not SOZ_BASLIK.match(w):
        return []
    satir = (nfc((d.get("text") or "").replace("\n", " ").strip()) + "\n").encode("utf-8")
    if zlib.crc32(satir) < ESIK:  # v1 doğrulama tarafı: değerlendirme takımının sozluk_bosluk maddelerinin kaynağı
        return []
    tanimlar, es, zit = sozluk_ayristir(d.get("source_text") or "")
    rnd = random.Random(f"{tohum}:s:{d.get('page_id')}")
    url = f"https://tr.wiktionary.org/w/index.php?title={quote(w)}&oldid={d.get('version')}"
    temel = {"kaynak_url": url, "kaynak_baslik": w, "kaynak_revizyon": d.get("version"), "lisans": "CC BY-SA 4.0",
             "yontem": "sablon"}
    out = []
    if any(CEKIM.search(x[1]) for x in tanimlar):
        return []
    t = [x for x in tanimlar if len(sozcukler(x[1])) <= 40][:3]
    if t:
        k = rnd.randrange(len(SOZLUK_KALIPLARI["sozluk_anlam"]))
        if len(t) == 1:
            cevap = f'"{w}" ({t[0][0]}): {t[0][1].rstrip(".")}.'
        else:
            cevap = f'"{w}" kelimesinin anlamları:\n' + "\n".join(f"{i + 1}. ({tr}) {x.rstrip('.')}" for i, (tr, x) in enumerate(t))
        out.append({"talimat": SOZLUK_KALIPLARI["sozluk_anlam"][k].format(W=w), "cevap": cevap,
                    "kategori": "sozluk_anlam", "kalip": f"sozluk_anlam.{k}", **temel})
    for tur, liste, ek in (("sozluk_es", es, "eş anlamlıları"), ("sozluk_zit", zit, "zıt anlamlıları")):
        liste = [x for x in liste if x != w][:6]
        if liste:
            k = rnd.randrange(len(SOZLUK_KALIPLARI[tur]))
            out.append({"talimat": SOZLUK_KALIPLARI[tur][k].format(W=w),
                        "cevap": f'"{w}" kelimesinin {ek}: {", ".join(liste)}.',
                        "kategori": tur, "kalip": f"{tur}.{k}", **temel})
    return out


def topla(dosya, uret, secme, hedef, tohum, kirli, sayac, goruldu, yaz):
    """Örnekleri üretildikçe yaz(o) ile dosyaya akıtır (bellekte tutmaz); tekrar denetimi talimatın sha256 özetiyle.
    Dönüş: (kesik_mi, örnek sayısı, kalıp dağılımı)."""
    kesik, n, dagilim = False, 0, {}
    for d, k in maddeler(dosya):
        if k:
            kesik = True
            break
        sayac["madde"] += 1
        if zlib.crc32((d.get("title") or "").encode("utf-8")) >= secme:
            continue
        sayac["aday"] += 1
        for o in uret(d, tohum):
            h = hashlib.sha256(o["talimat"].encode("utf-8")).digest()
            if h in goruldu:
                sayac["tekrar"] += 1
                continue
            if kirli and (parcalar8(o["talimat"]) | parcalar8(o["cevap"])) & kirli:
                sayac["cakisma"] += 1
                continue
            goruldu.add(h)
            if n < hedef:
                yaz(o); n += 1; dagilim[o["kalip"]] = dagilim.get(o["kalip"], 0) + 1
        if n >= hedef:
            break
    return kesik, n, dagilim


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wiki", help="Türkçe Vikipedi cirrussearch içerik dökümü"); ap.add_argument("--cikti", required=True)
    ap.add_argument("--hedef", type=int, default=4000); ap.add_argument("--oran", type=float, default=0.01,
                    help="crc32(başlık) < oran·2^32 olan maddeler aday (dökümün tamamına yayılsın diye)")
    ap.add_argument("--sozluk", help="Türkçe Vikisözlük cirrussearch içerik dökümü (isteğe bağlı)")
    ap.add_argument("--hedef-sozluk", type=int, default=1500); ap.add_argument("--oran-sozluk", type=float, default=0.02)
    ap.add_argument("--tohum", type=int, default=20261123)
    ap.add_argument("--degerlendirme", nargs="*", default=[])
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    kirli, deg_ozet = degerlendirme_kumesi(a.degerlendirme)
    goruldu, man_k, toplam = set(), {}, 0
    if not (a.wiki or a.sozluk):
        ap.error("--wiki ya da --sozluk gerekli")
    kaynaklar = [("vikipedi", a.wiki, ornekler, a.oran, a.hedef)] if a.wiki else []
    if a.sozluk:
        kaynaklar.append(("vikisozluk", a.sozluk, sozluk_ornekleri, a.oran_sozluk, a.hedef_sozluk))
    yol = os.path.join(a.cikti, "sft_sablon_tr.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        yaz = lambda o: f.write(json.dumps(o, ensure_ascii=False) + "\n")
        for ad, dosya, uret, oran, hedef in kaynaklar:
            sayac = {"madde": 0, "aday": 0, "cakisma": 0, "tekrar": 0}
            kesik, n, dagilim = topla(dosya, uret, int(oran * 2**32), hedef, a.tohum, kirli, sayac, goruldu, yaz)
            man_k[ad] = {"dosya": os.path.basename(dosya), "sha256": dosya_ozeti(dosya), "kesik_dosya": kesik, "oran": oran,
                         "hedef": hedef, "ornek": n, "lisans": "CC BY-SA 4.0 (Wikimedia)", "sayac": sayac,
                         "kalip_dagilimi": dict(sorted(dagilim.items()))}
            toplam += n
    man = {"surum": "0.2", "yontem": "sablon", "tohum": a.tohum, "ornek": toplam, "kaynaklar": man_k,
           "degerlendirme_dosyalari": deg_ozet, "cakisma_olcutu": "8 sözcüklük ortak dizi (casefold, NFC)",
           "kod_sha256": dosya_ozeti(os.path.abspath(__file__)), "cikti_sha256": dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    ozet = {k: {"ornek": v["ornek"], "sayac": v["sayac"], "kalip": v["kalip_dagilimi"]} for k, v in man_k.items()}
    print(json.dumps({"ornek": toplam, **ozet}, ensure_ascii=False))


if __name__ == "__main__":
    main()
