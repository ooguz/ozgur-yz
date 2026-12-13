"""v3 veri hattı: v2 birleşik metni + v3 havuzu + Debian izin verici örneği -> doğrulama ayrımı, BPE örneklemi, kodlama.

Girdiler salt okunur (hiçbirine yazılmaz):
  v2:     ~/odak/veri_v2_birlesik/metin/<ad>.txt (+ .koken.tsv), satır başına belge, belge içi satır sonu U+2028.
          Dosya sha256'ları sonuclar/v2_veri_manifest.json "girdiler" ile, sıra ve diller manifest_v2.json ile.
  v3:     ~/odak/veri_v2/v3_havuz/tekil_v3/son/<ad>.jsonl (+ .koken.tsv), yalnız manifestte "cikti" olanlar
          (v2 kaynakları orada yalnızca karşılaştırma için durur, çıktı değildir).
  Debian: ~/odak/veri_v2/v3_havuz/debian/tekil_son/parca-*.jsonl.gz + koken.tsv (paket, sürüm, yol, DEP-5 lisansı, sha256).

Alt komutlar (her biri kendi çıktısını atomik yazar; hat_v3.sh aşama işaretleriyle sırayla çağırır):
  dogrula  girdi sha256'larını manifestlerle karşılaştırır.
  debian   lisans süzgeci -> tohumlu belge örneği (bayt bütçesi) -> v2+v3'e karşı birebir tekilleştirme.
  hazirla  tek akış: doğrulama ayrımı (belge düzeyinde, tohumlu), val_<kategori> metinleri, BPE örneklem dosyası.
  kodla    BPE ile train akışını ve val metinlerini uint16 olarak kodlar.
  bitir    sabit pencereler, manifest, SHA256SUMS.

Belge kanonik biçimi: NFC, baş/son boşluk kırpma, boş belge atılır, belge içi satır sonları "\\n" (v2'deki U+2028
geri çevrilir). Eğitim akışındaki her belge "\\n" ile biter; BPE ve kodlama v2'deki gibi satır satır çalışır.
Doğrulama: blake2b(belge, anahtar=tohum) < oran·2^64 -> val (tek kopya). Türkçe (dil "tr") belgeler eğitime
TR_TEKRAR kez, ayrı geçişlerle yazılır (önce tüm kaynakların 1. geçişi...), v2'deki gibi.
"""
import argparse, gzip, hashlib, json, os, re, sys, unicodedata, zlib
import numpy as np

EV = os.path.expanduser("~")
V2_METIN = f"{EV}/odak/veri_v2_birlesik/metin"
V2_MAN = f"{EV}/odak/veri_v2_birlesik/manifest_v2.json"
V2_VERI_MAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sonuclar", "v2_veri_manifest.json")
V3_SON = f"{EV}/odak/veri_v2/v3_havuz/tekil_v3/son"
DEB = f"{EV}/odak/veri_v2/v3_havuz/debian/tekil_son"
TOHUM = 20261109
VAL_ORANI = 0.01
TR_TEKRAR = 5
# Token payı sınırı %10. İlk koşuda (bayt payı 0,085) Debian 2,53 bayt/token, geri kalan 3,40 bayt/token çıktı ve Debian
# token payı %11,25 oldu; bayt payı, aynı anahtar sırasıyla (ilk örneğin önek alt kümesi) ~%9,8 token payına indirildi.
DEBIAN_BAYT_PAYI = 0.0737
ORNEKLEM = 400              # bpe.py --orneklem (v1/v2 ile aynı)
AYRAC = " "
IZINLI = {"mit", "expat", "bsd-2-clause", "bsd-3-clause", "apache-2.0", "apache-2", "isc", "cc0-1.0", "cc0"}
KOD_KAYNAK = {"afp", "mathlib4", "metamath", "debian"}
V3_DIL = {"mevzuat": "tr", "rg": "tr", "opus": "paralel", "standardebooks": "en", "afp": "kod", "mathlib4": "kod",
          "metamath": "kod"}   # diğerleri köken sütun 3


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def kanonik(t):
    return unicodedata.normalize("NFC", t.replace(AYRAC, "\n")).strip()


def yaz_json(yol, veri):
    with open(yol + ".tmp", "w", encoding="utf-8") as f:
        json.dump(veri, f, indent=1, ensure_ascii=False)
    os.replace(yol + ".tmp", yol)


def kategori(dil):
    if dil == "tr": return "tr"
    if dil.startswith("en") and dil != "en-tr": return "en"
    if dil == "kod": return "kod"
    if dil == "paralel": return "paralel"
    return "diger"


# ---------- kaynaklar ----------
def v2_kaynaklar():
    m = json.load(open(V2_MAN, encoding="utf-8"))["kaynaklar"]
    return [(ad, v) for ad, v in m.items()]


def v3_kaynaklar():
    m = json.load(open(os.path.join(V3_SON, "manifest.json"), encoding="utf-8"))
    return [(ad, m["kaynaklar"][ad]) for ad in m["sira"] if m["kaynaklar"].get(ad, {}).get("cikti", True) and not ad.startswith("v2:")
            and os.path.exists(os.path.join(V3_SON, ad + ".jsonl"))]


def v2_belgeler(ad, v):
    fk = None if v["parti"] == 1 else open(os.path.join(V2_METIN, ad + ".koken.tsv"), encoding="utf-8")
    with open(os.path.join(V2_METIN, ad + ".txt"), encoding="utf-8") as f:
        for satir in f:
            dil = ad[:2] if fk is None else fk.readline().split("\t")[2]
            t = kanonik(satir)
            if t: yield dil, t, ""
    if fk: fk.close()


def v3_belgeler(ad):
    with open(os.path.join(V3_SON, ad + ".jsonl"), encoding="utf-8") as fj, \
            open(os.path.join(V3_SON, ad + ".koken.tsv"), encoding="utf-8") as fk:
        for j, k in zip(fj, fk):
            p = k.rstrip("\n").split("\t")
            dil = V3_DIL.get(ad) or (p[2] if len(p) > 2 else "?")
            t = kanonik(json.loads(j)["metin"])
            if t: yield dil, t, ""


def debian_ham():
    """(koken alanları, metin) - tekil_son sırasıyla."""
    parcalar = sorted(f for f in os.listdir(DEB) if f.startswith("parca-") and f.endswith(".jsonl.gz"))
    with open(os.path.join(DEB, "koken.tsv"), encoding="utf-8") as fk:
        for p in parcalar:
            with gzip.open(os.path.join(DEB, p), "rt", encoding="utf-8") as fj:
                for j in fj:
                    yield fk.readline().rstrip("\n").split("\t"), json.loads(j)["metin"]
        assert fk.readline() == "", "koken.tsv belge sayısından uzun"


def lisans_izinli(l):
    l = l.strip()
    if not l: return False
    for secenek in re.split(r"\s+or\s+|\s*\|\s*", l, flags=re.I):
        parcalar = [x.strip().lower() for x in re.split(r"\s+and\s+|\s*,\s*|\s*&\s*", secenek, flags=re.I) if x.strip()]
        if parcalar and all(x in IZINLI for x in parcalar):
            return True
    return False


def tr_po(yol):
    return re.search(r"(^|/)tr(_TR)?\.po$", yol) is not None


def debian_belgeler(cikti):
    with open(os.path.join(cikti, "debian_ornek.jsonl"), encoding="utf-8") as f:
        for satir in f:
            yield "kod", json.loads(satir)["metin"], ""


def tum_kaynaklar(cikti):
    """(ad, grup, dil_bilgisi, üreteç fabrikası) - kaynak sırası: v2, v3, Debian."""
    out = [(f"v2:{ad}", "v2", v, (lambda ad=ad, v=v: v2_belgeler(ad, v))) for ad, v in v2_kaynaklar()]
    out += [(f"v3:{ad}", "v3", v, (lambda ad=ad: v3_belgeler(ad))) for ad, v in v3_kaynaklar()]
    out.append(("debian", "debian", {}, lambda: debian_belgeler(cikti)))
    return out


def turkce_var(ad, grup, v):
    if grup == "v2":
        return ad[3:].startswith("tr") if v["parti"] == 1 else v.get("dil_bayt", {}).get("tr", 0) > 0
    if grup == "v3":
        a = ad[3:]
        return V3_DIL.get(a) == "tr" or a in ("common-voice",)
    return False


def val_mi(b):
    return int.from_bytes(hashlib.blake2b(b, digest_size=8, key=str(TOHUM).encode()).digest(), "little") < VAL_ORANI * 2**64


def egitim_akisi(cikti, val_cb=None):
    """Eğitim belgelerini (geçiş, kaynak, kategori, bayt) sırasıyla üretir; ilk geçişte val belgeleri val_cb'ye gider."""
    kay = tum_kaynaklar(cikti)
    for gecis in range(TR_TEKRAR):
        for ad, grup, v, fab in kay:
            if gecis and not turkce_var(ad, grup, v):
                continue
            for dil, t, _ in fab():
                if gecis and dil != "tr":
                    continue
                b = (t + "\n").encode("utf-8")
                if val_mi(b):
                    if gecis == 0 and val_cb: val_cb(ad, kategori(dil), b)
                    continue
                yield gecis, ad, kategori(dil), b


# ---------- alt komutlar ----------
def dogrula(a):
    sonuc = {"v2": {}, "v3": {}, "debian": {}}
    beklenen = json.load(open(V2_VERI_MAN, encoding="utf-8"))["girdiler"]
    for ad, v in v2_kaynaklar():
        s = sha256(os.path.join(V2_METIN, ad + ".txt"))
        assert s == beklenen[ad] == v["sonra"]["txt_sha256"], ("v2", ad)
        sonuc["v2"][ad] = s
    m3 = json.load(open(os.path.join(V3_SON, "manifest.json"), encoding="utf-8"))["kaynaklar"]
    for ad, v in v3_kaynaklar():
        s = sha256(os.path.join(V3_SON, ad + ".jsonl")); k = sha256(os.path.join(V3_SON, ad + ".koken.tsv"))
        assert s == m3[ad]["jsonl_sha256"] and k == m3[ad]["koken.tsv_sha256"], ("v3", ad)
        sonuc["v3"][ad] = {"jsonl_sha256": s, "koken_sha256": k}
    md = json.load(open(os.path.join(DEB, "manifest.json"), encoding="utf-8"))
    for p, beklenen_s in md["dosyalar"].items():
        s = sha256(os.path.join(DEB, p)); assert s == beklenen_s, ("debian", p)
        sonuc["debian"][p] = s
    sonuc["manifestler"] = {"v2_birlesik": sha256(V2_MAN), "v2_veri": sha256(V2_VERI_MAN),
                            "v3_son": sha256(os.path.join(V3_SON, "manifest.json")),
                            "v3_havuz": sha256(os.path.join(V3_SON, "..", "..", "manifest_v3.json")),
                            "debian": sha256(os.path.join(DEB, "manifest.json"))}
    yaz_json(os.path.join(a.cikti, "girdi_dogrulama.json"), sonuc)
    print("girdiler doğrulandı:", len(sonuc["v2"]), len(sonuc["v3"]), len(sonuc["debian"]), flush=True)


def debian(a):
    # 1) lisans süzgeci + izinli belgelerin örnekleme anahtarı ve bayt boyutu
    elenen = {}; izinli_say = 0; toplam = 0; po = {"toplam": 0, "alinan": 0, "elenen": 0, "elenen_lisanslar": {}}
    anahtar, boyut = [], []
    for i, (k, t) in enumerate(debian_ham()):
        toplam += 1
        lis = k[4] if len(k) > 4 else ""
        ok = lisans_izinli(lis)
        if len(k) > 3 and tr_po(k[3]):
            po["toplam"] += 1
            if ok: po["alinan"] += 1
            else: po["elenen"] += 1; po["elenen_lisanslar"][lis] = po["elenen_lisanslar"].get(lis, 0) + 1
        if not ok:
            elenen[lis or "(boş)"] = elenen.get(lis or "(boş)", 0) + 1
            continue
        izinli_say += 1
        tk = kanonik(t)
        b = (tk + "\n").encode("utf-8")
        anahtar.append(int.from_bytes(hashlib.blake2b(hashlib.sha256(b).digest(), digest_size=8,
                                                      key=str(TOHUM).encode()).digest(), "little"))
        boyut.append(len(b) if tk else 0)
        if i % 1000000 == 0: print("debian geçiş 1:", i, flush=True)
    anahtar = np.array(anahtar, dtype=np.uint64); boyut = np.array(boyut, dtype=np.int64)
    # 2) bayt bütçesi: Debian, eğitimdeki (Türkçe x5) toplam baytın DEBIAN_BAYT_PAYI'na
    v2b = sum(json.load(open(V2_VERI_MAN, encoding="utf-8"))["dil_egitim_bayt"].values())
    m3 = json.load(open(os.path.join(V3_SON, "manifest.json"), encoding="utf-8"))["kaynaklar"]
    v3b = sum(m3[ad]["bayt"] * (TR_TEKRAR if turkce_var("v3:" + ad, "v3", m3[ad]) else 1) for ad, _ in v3_kaynaklar())
    digerb = (v2b + v3b) * (1 - VAL_ORANI)
    butce = int(DEBIAN_BAYT_PAYI / (1 - DEBIAN_BAYT_PAYI) * digerb)
    sira = np.argsort(anahtar, kind="stable")
    kum = np.cumsum(boyut[sira])
    n_sec = int(np.searchsorted(kum, butce, side="right"))
    esik = int(anahtar[sira[n_sec]]) if n_sec < len(sira) else 2**64   # anahtar < esik seçilir
    print(f"debian: izinli {izinli_say}/{toplam}, bütçe {butce}, seçilen {n_sec}", flush=True)
    # 3) v2+v3 belge özetleri (birebir tekilleştirme için)
    gorulen = set()
    for ad, grup, v, fab in tum_kaynaklar(a.cikti)[:-1]:
        for _, t, _ in fab():
            gorulen.add(hashlib.sha256((t + "\n").encode("utf-8")).digest()[:16])
        print("özet:", ad, len(gorulen), flush=True)
    # 4) seçilen belgeleri yaz (izinli + anahtar < esik + v2/v3'te yok + Debian içinde ilk kez)
    yaz = 0; tekrar = 0; bayt = 0; lis_say = {}; po_ornek = 0
    with open(os.path.join(a.cikti, "debian_ornek.jsonl.tmp"), "w", encoding="utf-8") as oj, \
            open(os.path.join(a.cikti, "debian_ornek.koken.tsv.tmp"), "w", encoding="utf-8") as ok:
        for i, (k, t) in enumerate(debian_ham()):
            if not lisans_izinli(k[4] if len(k) > 4 else ""): continue
            tk = kanonik(t)
            if not tk: continue
            b = (tk + "\n").encode("utf-8")
            h = hashlib.sha256(b).digest()
            if int.from_bytes(hashlib.blake2b(h, digest_size=8, key=str(TOHUM).encode()).digest(), "little") >= esik: continue
            if h[:16] in gorulen: tekrar += 1; continue
            gorulen.add(h[:16])
            oj.write(json.dumps({"metin": tk}, ensure_ascii=False) + "\n")
            ok.write("\t".join([str(yaz)] + k[1:5] + [h.hex()]) + "\n")
            yaz += 1; bayt += len(b); lis_say[k[4]] = lis_say.get(k[4], 0) + 1
            po_ornek += tr_po(k[3])
    for u in ("jsonl", "koken.tsv"):
        os.replace(os.path.join(a.cikti, f"debian_ornek.{u}.tmp"), os.path.join(a.cikti, f"debian_ornek.{u}"))
    yaz_json(os.path.join(a.cikti, "debian_ozet.json"), {
        "tohum": TOHUM, "izinli_lisanslar": sorted(IZINLI), "kural": "tüm bileşenler izinli ya da 'or' seçeneklerinden biri izinli",
        "girdi_dosya": toplam, "izinli_dosya": izinli_say, "elenen_dosya": toplam - izinli_say,
        "elenen_lisans_sayisi": len(elenen), "elenen_lisanslar_ilk50": sorted(elenen.items(), key=lambda x: -x[1])[:50],
        "tr_po": {**po, "elenen_lisanslar": sorted(po["elenen_lisanslar"].items(), key=lambda x: -x[1]), "ornekte": po_ornek},
        "izinli_bayt": int(boyut.sum()), "butce_bayt": butce, "butce_payi": DEBIAN_BAYT_PAYI, "tahmini_diger_egitim_bayt": int(digerb),
        "esik": esik, "secilen_once_tekil": n_sec, "v2v3_birebir_atilan": tekrar,
        "ornek_belge": yaz, "ornek_bayt": bayt, "ornek_lisanslar": sorted(lis_say.items(), key=lambda x: -x[1]),
        "jsonl_sha256": sha256(os.path.join(a.cikti, "debian_ornek.jsonl")),
        "koken_sha256": sha256(os.path.join(a.cikti, "debian_ornek.koken.tsv"))})
    print(f"debian örnek: {yaz} belge, {bayt} bayt, v2/v3 tekrarı {tekrar}", flush=True)


def hazirla(a):
    kat_dosya = {}; val = open(os.path.join(a.cikti, "val.txt.tmp"), "wb")
    sayim = {}
    def val_cb(ad, kat, b):
        if kat not in kat_dosya: kat_dosya[kat] = open(os.path.join(a.cikti, f"val_{kat}.txt.tmp"), "wb")
        val.write(b); kat_dosya[kat].write(b)
        s = sayim.setdefault(ad, {}); s["val_bayt"] = s.get("val_bayt", 0) + len(b)
    orn = open(os.path.join(a.cikti, "bpe_orneklem.txt.tmp"), "wb")
    kat_egitim = {}
    for gecis, ad, kat, b in egitim_akisi(a.cikti, val_cb):
        s = sayim.setdefault(ad, {}); s["egitim_bayt"] = s.get("egitim_bayt", 0) + len(b)
        s.setdefault("kategori_bayt", {})[kat] = s.setdefault("kategori_bayt", {}).get(kat, 0) + len(b)
        kat_egitim[kat] = kat_egitim.get(kat, 0) + len(b)
        for satir in b.split(b"\n")[:-1]:
            satir += b"\n"
            if zlib.crc32(satir) % ORNEKLEM == 0: orn.write(satir)
    for f in (val, orn, *kat_dosya.values()): f.close()
    for ad in ["val", "bpe_orneklem"] + [f"val_{k}" for k in kat_dosya]:
        os.replace(os.path.join(a.cikti, ad + ".txt.tmp"), os.path.join(a.cikti, ad + ".txt"))
    top = sum(kat_egitim.values())
    yaz_json(os.path.join(a.cikti, "hazirla_ozet.json"), {
        "kaynak": sayim, "kategori_egitim_bayt": kat_egitim, "kategori_bayt_payi": {k: round(v / top, 4) for k, v in kat_egitim.items()},
        "egitim_bayt": top, "val_dosyalari": {f"val_{k}.txt": os.path.getsize(os.path.join(a.cikti, f"val_{k}.txt")) for k in kat_dosya},
        "bpe_orneklem": {"kural": f"eğitim satırlarından crc32(satır) % {ORNEKLEM} == 0 (bpe.py kelime_say ile aynı); bpe.py --orneklem 1",
                         "bayt": os.path.getsize(os.path.join(a.cikti, "bpe_orneklem.txt")),
                         "sha256": sha256(os.path.join(a.cikti, "bpe_orneklem.txt"))},
        "dogrulama": f"blake2b(belge, anahtar={TOHUM}) < {VAL_ORANI}·2^64, belge düzeyinde, tek kopya", "tr_tekrar": TR_TEKRAR})
    print(json.dumps({"egitim_bayt": top, "kategori": kat_egitim}), flush=True)


def kodlayici(bpe_klasor):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tokenizer"))
    from bpe import BPE
    tk = BPE(bpe_klasor); assert len(tk.tok) <= 65536
    def kodla(b):
        if len(tk.onbellek) > 4_000_000: tk.onbellek.clear()   # bellek sınırı; çıktıyı etkilemez
        return tk.kodla(b.decode("utf-8", errors="replace"))
    return kodla


def kodla(a):
    kod = kodlayici(a.bpe)
    os.makedirs(a.kodlu, exist_ok=True)
    if a.ne == "train":
        hedef = os.path.join(a.kodlu, "train.bin"); n = 0; kat_tok = {}; kaynak_tok = {}
        with open(hedef + ".tmp", "wb") as o:
            for gecis, ad, kat, b in egitim_akisi(a.cikti):
                t = 0
                for satir in b.split(b"\n")[:-1]:
                    k = np.array(kod(satir + b"\n"), dtype=np.uint16); o.write(k.tobytes()); t += len(k)
                n += t; kat_tok[kat] = kat_tok.get(kat, 0) + t; kaynak_tok[ad] = kaynak_tok.get(ad, 0) + t
        os.replace(hedef + ".tmp", hedef)
        yaz_json(hedef + ".bilgi.json", {"token": n, "bayt": os.path.getsize(hedef), "sha256": sha256(hedef),
                                         "kategori_token": kat_tok, "kaynak_token": kaynak_tok})
    else:
        for ad in sorted(f for f in os.listdir(a.cikti) if f.startswith("val") and f.endswith(".txt")):
            g = os.path.join(a.cikti, ad); hedef = os.path.join(a.kodlu, ad[:-4] + ".bin"); n = 0
            with open(g, "rb") as f, open(hedef + ".tmp", "wb") as o:
                for satir in f:
                    k = np.array(kod(satir), dtype=np.uint16); o.write(k.tobytes()); n += len(k)
            os.replace(hedef + ".tmp", hedef)
            yaz_json(hedef + ".bilgi.json", {"token": n, "girdi": ad, "girdi_bayt": os.path.getsize(g), "girdi_sha256": sha256(g),
                                             "bayt": os.path.getsize(hedef), "sha256": sha256(hedef)})
    print("kodlama bitti:", a.ne, flush=True)


def bitir(a):
    K = a.kodlu; ctx = 256
    listeler = {"egitim_ici": ("val.bin", 512), "son_tr": ("val_tr.bin", 8192), "son_en": ("val_en.bin", 8192),
                "son_kod": ("val_kod.bin", 8192)}
    pen = {}
    for ad, (dosya, n) in listeler.items():
        va = np.memmap(os.path.join(K, dosya), dtype=np.uint16, mode="r")
        bas = np.sort(np.random.default_rng(TOHUM).choice(len(va) - ctx - 1, size=n, replace=False)).astype(np.int64)
        y = os.path.join(K, f"pencereler_{ad}.npy"); np.save(y, bas)
        pen[ad] = {"dosya": dosya, "n": n, "ctx": ctx, "tohum": TOHUM, "sha256": sha256(y),
                   "yontem": "default_rng(tohum).choice(len - ctx - 1, n, replace=False), sıralı, int64", "numpy": np.__version__}
    tr = json.load(open(os.path.join(K, "train.bin.bilgi.json")))
    ttop = tr["token"]
    dosyalar = {f: json.load(open(os.path.join(K, f + ".bilgi.json"))) for f in sorted(os.listdir(K)) if f.endswith(".bin")}
    gd = json.load(open(os.path.join(a.cikti, "girdi_dogrulama.json"), encoding="utf-8"))
    dz = json.load(open(os.path.join(a.cikti, "debian_ozet.json"), encoding="utf-8"))
    m3 = json.load(open(os.path.join(V3_SON, "manifest.json"), encoding="utf-8"))["kaynaklar"]
    v3h = {k["ad"]: k for k in json.load(open(os.path.join(V3_SON, "..", "..", "manifest_v3.json"), encoding="utf-8"))["kaynaklar"]}
    v2m = dict(v2_kaynaklar())
    kaynaklar = {}
    for ad, v in v2m.items():
        kaynaklar[f"v2:{ad}"] = {"dosya": f"veri_v2_birlesik/metin/{ad}.txt", "sha256": gd["v2"][ad],
                                 "lisans": v.get("lisans") or {"tr": "CC BY-SA 4.0 (Wikimedia)", "en": "CC BY-SA 4.0 (Wikimedia)"}.get(ad[:2], "")}
    for ad, s in gd["v3"].items():
        lis = next((k.get("lisans") for n, k in v3h.items() if n == ad or n.startswith(ad)), "köken dosyasında belge bazında")
        kaynaklar[f"v3:{ad}"] = {"dosya": f"veri_v2/v3_havuz/tekil_v3/son/{ad}.jsonl", **s, "lisans": lis}
    kaynaklar["debian"] = {"dosya": "veri_v3_hazir/debian_ornek.jsonl", "sha256": dz["jsonl_sha256"], "koken_sha256": dz["koken_sha256"],
                           "lisans": "dosya bazında DEP-5 (köken sütun 5): " + ", ".join(sorted(IZINLI))}
    man = {"surum": "v3" if TR_TEKRAR == 5 else f"v3-tr{TR_TEKRAR}", "tohum": TOHUM, "tr_tekrar": TR_TEKRAR,
           "debian_token_payi": round(tr["kaynak_token"]["debian"] / ttop, 5), "bpe_merges_sha256": sha256(os.path.join(a.bpe, "merges.txt")),
           "bpe_json_sha256": sha256(os.path.join(a.bpe, "bpe.json")), "dosyalar": dosyalar, "pencereler": pen,
           "kategori_token_payi": {k: round(v / ttop, 4) for k, v in tr["kategori_token"].items()},
           "kaynaklar": kaynaklar, "girdi_manifestleri": gd["manifestler"],
           "hazirla_ozet_sha256": sha256(os.path.join(a.cikti, "hazirla_ozet.json")),
           "debian_ozet_sha256": sha256(os.path.join(a.cikti, "debian_ozet.json"))}
    yaz_json(os.path.join(K, "manifest.json"), man)
    with open(os.path.join(a.cikti, "SHA256SUMS.tmp"), "w") as f:
        for kok, alt in ((K, ""), (a.bpe, "")):
            for x in sorted(os.listdir(kok)):
                p = os.path.join(kok, x)
                if os.path.isfile(p): f.write(f"{sha256(p)}  {os.path.relpath(p, a.cikti)}\n")
        for x in ("debian_ornek.jsonl", "debian_ornek.koken.tsv", "girdi_dogrulama.json", "debian_ozet.json", "hazirla_ozet.json"):
            f.write(f"{sha256(os.path.join(a.cikti, x))}  {x}\n")
    os.replace(os.path.join(a.cikti, "SHA256SUMS.tmp"), os.path.join(a.cikti, "SHA256SUMS"))
    print(json.dumps({"train_token": ttop, "pay": man["kategori_token_payi"]}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("komut", choices=["dogrula", "debian", "hazirla", "kodla", "bitir"])
    ap.add_argument("--cikti", default=f"{EV}/odak/veri_v3_hazir")
    ap.add_argument("--bpe"); ap.add_argument("--kodlu"); ap.add_argument("--ne", choices=["train", "val"])
    ap.add_argument("--tr-tekrar", type=int, default=TR_TEKRAR, help="tek dilli Türkçenin tekrar sayısı (v3: 5, v3-tr6: 6)")
    a = ap.parse_args(); os.makedirs(a.cikti, exist_ok=True)
    globals()["TR_TEKRAR"] = a.tr_tekrar
    {"dogrula": dogrula, "debian": debian, "hazirla": hazirla, "kodla": kodla, "bitir": bitir}[a.komut](a)


if __name__ == "__main__":
    main()
