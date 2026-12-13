"""sunum_modeli/test_v*.jsonl -> yayin_taslak/sunum_modeli/test_atif.tsv
Kullanım: python3 -I atif_uret.py OZEL_AGAC COPYRIGHT_DIZINI DURUM_JSONL CIKTI_TSV DOKUM_TARIHI
"""
import sys, os, re, json, glob, fnmatch
from collections import Counter

agac, cdir, durum, cikti, dokum = sys.argv[1:6]

surum = {}
for s in open(durum, encoding="utf-8"):
    try:
        x = json.loads(s)
    except Exception:
        continue
    if "paket" in x and "surum" in x:
        surum[x["paket"]] = x["surum"]

cfiles = {}
for f in glob.glob(os.path.join(cdir, "*", "*.copyright")):
    ad = os.path.basename(f)[:-len(".copyright")]
    paket, _, sur = ad.rpartition("_")
    cfiles.setdefault(paket, {})[sur] = f

def dep5(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    paras, cur, key = [], {}, None
    for line in t.splitlines():
        if not line.strip():
            if cur: paras.append(cur); cur, key = {}, None
            continue
        if line[0] in " \t" and key:
            cur[key] += "\n" + line.strip()
        elif ":" in line:
            key, _, v = line.partition(":")
            key = key.strip().lower(); cur[key] = v.strip()
    if cur: paras.append(cur)
    is_dep5 = bool(paras) and "format" in paras[0]
    return is_dep5, [p for p in paras if "files" in p]

def glob_eslesir(g, yol):
    # DEP-5: * ve ? yolun / dahil her yerinde eşleşir
    rx = "^" + "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in g) + "$"
    return re.match(rx, yol) is not None

# README: hak sahipleri listesi e-posta adresleri çıkarılmış olarak yayımlanır.
EPOSTA_PARANTEZ = re.compile(r"\s*[<(\[]\s*[^\s<>()\[\]]+@[^\s<>()\[\]]+\s*[>)\]]")
EPOSTA_CIPLAK = re.compile(r"\s*[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
def eposta_at(s):
    s = EPOSTA_CIPLAK.sub("", EPOSTA_PARANTEZ.sub("", s))
    return " | ".join(re.sub(r"\s+", " ", p).strip() for p in s.split(" | "))

dep5_on = {}
blok_lisans = {}
def debian_atif(paket, yol):
    sur = surum.get(paket)
    files = cfiles.get(paket, {})
    f = files.get(sur) or (next(iter(files.values())) if len(files) == 1 else None)
    if f and not sur:
        sur = os.path.basename(f)[:-len(".copyright")].rpartition("_")[2]
    url = f"https://sources.debian.org/src/{paket}/{sur}/{yol}" if sur else ""
    if not f:
        return url, None, "copyright dosyası yok"
    if f not in dep5_on:
        dep5_on[f] = dep5(f)
    is_dep5, paras = dep5_on[f]
    if not is_dep5:
        return url, None, "DEP-5 değil"
    secilen = None
    for p in paras:
        for g in p["files"].split():
            if glob_eslesir(g, yol):
                secilen = p
    if not secilen:
        return url, None, "yolu kapsayan Files: bloğu yok"
    cp = secilen.get("copyright", "").strip()
    if not cp:
        return url, None, "Files: bloğunda Copyright: boş"
    blok_lisans[(paket, yol)] = secilen.get("license", "").split("\n")[0].strip()
    return url, eposta_at(re.sub(r"\s*\n\s*", " | ", cp)), None

# Lisans sitenin kendi beyanından (MediaWiki siteinfo rightsinfo); kayıttaki "lisans" alanını ezer.
# Vikihaber: "25 Eylül 2005 sonrasında oluşturulan tüm içerikler CC BY 4.0" (tr.wikinews.org altbilgisi).
WIKI = {"trwiki": ("tr.wikipedia.org", "Vikipedi katkıcıları", "CC-BY-SA-4.0"),
        "trwikinews": ("tr.wikinews.org", "Vikihaber katkıcıları", "CC-BY-4.0"),
        "trwikivoyage": ("tr.wikivoyage.org", "Vikigezgin katkıcıları", "CC-BY-SA-4.0"),
        "enwikibooks": ("en.wikibooks.org", "Wikibooks contributors", "CC-BY-SA-4.0")}

satirlar, gorulen = {}, set()
eksik = Counter(); sayac = Counter(); lisans_fark = []
for tf in sorted(glob.glob(os.path.join(agac, "sunum_modeli", "test_v*.jsonl"))):
    for s in open(tf, encoding="utf-8"):
        if not s.strip(): continue
        x = json.loads(s)
        i = x["id"]
        if i in gorulen: continue
        gorulen.add(i)
        lis = {"bsd-3-clause": "BSD-3-Clause"}.get(x.get("lisans", "").lower(), x.get("lisans", ""))
        k = x.get("kaynak", "")
        parca = i.split(":")
        if parca[0] == "debian":
            paket, yol = parca[1], ":".join(parca[2:-1])
            url, cp, neden = debian_atif(paket, yol)
            if cp is None:
                eksik[f"debian: {neden}"] += 1
                cp = f"BULUNAMADI ({neden})"
            satirlar[i] = (i, k, url, lis, cp, "")
            bl = blok_lisans.get((paket, yol))
            if bl is not None and bl.replace(" ", "").lower() != lis.replace(" ", "").lower():
                lisans_fark.append(f"{i}: kayıt {lis} / copyright {bl}")
        elif parca[0] in WIKI:
            alan, atif, site_lis = WIKI[parca[0]]
            if site_lis != lis:
                lisans_fark.append(f"{i}: kayıt {lis} / site {site_lis}")
            satirlar[i] = (i, k, f"https://{alan}/?curid={parca[1]}", site_lis, atif,
                           f"{parca[0]}-{dokum}-cirrussearch-content.json.gz")
        elif parca[0] == "elle" and parca[1] == "ornek_md":
            satirlar[i] = (i, k, "sunum_modeli/ornek.md", lis, "2026 Özcan Oğuz", "")
        else:
            eksik[f"{parca[0]}: tanınmayan kaynak"] += 1
            satirlar[i] = (i, k, "", lis, "BULUNAMADI (tanınmayan kaynak)", "")
        sayac[parca[0]] += 1

os.makedirs(os.path.dirname(cikti), exist_ok=True)
with open(cikti, "w", encoding="utf-8") as o:
    o.write("# sunum_modeli/test_v1..v4.jsonl kayıtlarının kaynak, lisans ve telif/atıf tablosu.\n")
    o.write("# Debian: telif, paketin debian/copyright (DEP-5) dosyasında yolu kapsayan son Files: bloğundan birebir (e-posta adresleri çıkarılmış); ' | ' satır ayırır.\n")
    o.write("id\tkaynak\turl\tlisans\ttelif_atif\tdokum\n")
    for r in sorted(satirlar.values()):
        o.write("\t".join(c.replace("\t", " ") for c in r) + "\n")
print(json.dumps({"kayit": len(satirlar), "kaynak": sayac, "bulunamayan": sum(eksik.values()),
                  "neden": eksik, "lisans_farki": len(lisans_fark), "lisans_fark_ornek": lisans_fark[:8]}, ensure_ascii=False))
