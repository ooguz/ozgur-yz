# SPDX-License-Identifier: GPL-3.0-or-later
"""Viki metni (cirrussearch source_text) -> sunum ana hattı yapısı (anahat.ayristir ile aynı biçim).

Deterministiktir: rastgelelik yalnız çağıranın verdiği random.Random nesnesinden gelir.
Çıktıdaki her cümle maddeden alınır, kısaltılmaz ve yeniden yazılmaz (YZ yazımı metin yok).
"""
import re

ATLA_BOLUM = {
    "kaynakça", "kaynaklar", "dış bağlantılar", "ayrıca bakınız", "notlar", "dipnotlar", "ek okumalar",
    "konuyla ilgili yayınlar", "galeri", "references", "external links", "see also", "further reading",
    "bibliography", "notes", "sources", "footnotes", "gallery", "kaynak", "dipnot", "bibliyografya",
    "authors", "contributors", "yazarlar", "katkıda bulunanlar", "ölümler", "doğumlar",
}
ATLA_ON_EK = ("dosya:", "file:", "image:", "resim:", "kategori:", "category:", "görüntü:", "media:", "ortam:")
KOD_DILLERI = {"python", "py", "c", "cpp", "c++", "java", "bash", "sh", "shell", "sql", "html", "xml", "perl",
               "ruby", "php", "haskell", "lisp", "pascal", "fortran", "make", "latex", "tex", "r", "matlab",
               "lua", "go", "csharp", "cs", "javascript", "js", "text", "rust", "scheme", "ocaml", "basic"}
EN_COK_MADDE = 5
EN_UZUN_MADDE = 170
EN_KISA_MADDE = 12


def _sablonlari_sil(t):
    # İç içe {{...}} ve {|...|} dışındaki şablonlar: en içten dışa doğru sil (sınırlı tur).
    for _ in range(12):
        y = re.sub(r"\{\{[^{}]*\}\}", "", t)
        if y == t:
            break
        t = y
    return t


def _baglanti_sil(t):
    # [[Dosya:...]] gibi iç içe olabilen dosya/kategori bağlantılarını parantez sayarak sil.
    out = []
    i = 0
    while i < len(t):
        if t.startswith("[[", i) and t[i + 2:i + 12].lower().startswith(ATLA_ON_EK):
            d = 0
            j = i
            while j < len(t):
                if t.startswith("[[", j):
                    d += 1; j += 2
                elif t.startswith("]]", j):
                    d -= 1; j += 2
                    if d == 0:
                        break
                else:
                    j += 1
            i = j
        else:
            out.append(t[i]); i += 1
    return "".join(out)


def satir_temizle(s):
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)            # [[a|b]] -> b
    s = re.sub(r"\[(https?://\S+) ([^\]]+)\]", r"\2", s)               # [url metin] -> metin
    s = re.sub(r"\[https?://\S+\]", "", s)
    s = re.sub(r"'''''(.+?)'''''", r"**\1**", s)
    s = re.sub(r"'''(.+?)'''", r"**\1**", s)
    s = re.sub(r"''(.+?)''", r"*\1*", s)
    s = s.replace("'''", "").replace("''", "")
    s = re.sub(r"<code>(.*?)</code>", lambda m: "`" + m.group(1).replace("`", "") + "`", s)
    s = re.sub(r"<tt>(.*?)</tt>", lambda m: "`" + m.group(1).replace("`", "") + "`", s)
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\([\s,;:]*\)", "", s)                                 # silinen şablondan kalan boş parantez
    s = re.sub(r"\(\s*[,;:]\s*", "(", s)
    s = re.sub(r"\s+([,.;:])", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _gecerli_satirici(s):
    """Ana hattın satır içi işaretleri dengeli mi; garip artıklar var mı."""
    if s.count("**") % 2 or s.count("`") % 2:
        return False
    if s.replace("**", "").count("*") % 2:
        return False
    if any(x in s for x in ("{{", "}}", "[[", "]]", "{|", "|}", "=", "__", "$")):
        return False
    if "|" in s or s.startswith((">", "#", "-", "!")):
        return False
    return True


_KISALTMA = re.compile(r"(?:^|[\s(])(?:[A-ZÇĞİÖŞÜa-zçğıöşü]|[IVXLCDM]+|M\.Ö|M\.S|MÖ|MS|vb|vs|örn|Dr|Prof|Doç|St|No|bkz|yy|ö|d|y|Mr|Mrs|Ms|Jr|Sr|e\.g|i\.e|etc|vol|pp|Inc|Ltd|Co|ca|c|cf|Fig|Ar\.?Gör|Yrd|Av|Op|Uzm|Hz|Sn|Bşk|Gen|Org|Alb|Yb|Bnb|Yzb|Ütğm|Tğm|Mah|Cad|Sok|km|cm|mm|kg)\.$")


def _cumleler(p):
    # Basit cümle bölücü: nokta/ünlem/soru + boşluk + büyük harf ya da rakam; kısaltma ve Romen rakamından sonra bölmez.
    ham = [c.strip() for c in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9\"“(])", p) if c.strip()]
    out = []
    for c in ham:
        if out and _KISALTMA.search(out[-1]):
            out[-1] += " " + c
        else:
            out.append(c)
    return out


def _madde_uygun(s):
    return (EN_KISA_MADDE <= len(s) <= EN_UZUN_MADDE and _gecerli_satirici(s)
            and s.count("(") == s.count(")") and s.count("“") == s.count("”") and s.count('"') % 2 == 0)


def on_temizle(kaynak):
    t = re.sub(r"<!--.*?-->", "", kaynak, flags=re.S)
    kodlar = []

    def kod_al(m):
        ml = re.search(r"lang\s*=\s*[\"']?([\w+#-]+)", m.group(2), re.I)
        dil = ml.group(1).lower() if ml else ""
        govde = m.group(3).strip("\n")
        kodlar.append((dil, govde))
        return "\n\x00KOD%d\x00\n" % (len(kodlar) - 1)
    t = re.sub(r"<(syntaxhighlight|source)\b([^>]*)>(.*?)</\1>", kod_al, t, flags=re.S | re.I)
    t = re.sub(r"<ref[^>]*/>", "", t)
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<(gallery|math|chem|score|timeline|graph|mapframe|imagemap|poem|pre|nowiki|references)\b[^>]*>.*?</\1>",
               "", t, flags=re.S | re.I)
    t = _sablonlari_sil(t)
    t = _baglanti_sil(t)
    t = re.sub(r"\{\|.*?\n\|\}", lambda m: "\n\x00TABLO" + m.group(0).replace("\n", "\x01") + "\x00\n", t, flags=re.S)
    t = re.sub(r"__[A-ZÇĞİÖŞÜ_]+__", "", t)
    return t, kodlar


def _tablo_cevir(ham):
    """Basit viki tablosu -> Markdown satırları; uygunsuzsa None."""
    satirlar = ham.split("\x01")
    if any(x in ham for x in ("rowspan", "colspan", "{{", "[[")):
        return None
    tablo = []
    satir = None
    for s in satirlar[1:]:
        s = s.strip()
        if s.startswith("|}"):
            break
        if s.startswith("|+"):
            continue
        if s.startswith("|-"):
            if satir:
                tablo.append(satir)
            satir = []
            continue
        if s.startswith("!") or s.startswith("|"):
            if satir is None:
                satir = []
            ayr = "!!" if s.startswith("!") else "||"
            for h in s[1:].split(ayr):
                if "|" in h and not h.strip().startswith("|"):
                    h = h.split("|", 1)[1]
                satir.append(satir_temizle(h))
    if satir:
        tablo.append(satir)
    tablo = [r for r in tablo if r]
    if not (2 <= len(tablo) <= 7):
        return None
    n = len(tablo[0])
    if not (2 <= n <= 5) or any(len(r) != n for r in tablo):
        return None
    if any(len(h) > 40 or not _gecerli_satirici(h) or not h for r in tablo for h in r):
        return None
    out = ["| " + " | ".join(tablo[0]) + " |", "|" + "---|" * n]
    out += ["| " + " | ".join(r) + " |" for r in tablo[1:]]
    return out


def bolumle(kaynak):
    """-> [(düzey, başlık, gövde satırları)]; düzey 1 = giriş."""
    t, kodlar = on_temizle(kaynak)
    parcalar = [(1, None, [])]
    for s in t.split("\n"):
        m = re.match(r"^(={2,6})\s*(.+?)\s*\1\s*$", s)
        if m:
            parcalar.append((len(m.group(1)), satir_temizle(m.group(2)).replace("*", ""), []))
        else:
            parcalar[-1][2].append(s)
    return parcalar, kodlar


def govde_ogeleri(satirlar, kodlar, rng, kod_izin=True):
    """Bölüm gövdesi -> slayt öğe satırları (ana hat biçiminde) listesi; boşsa []."""
    ogeler = []
    madde = 0
    paragraf = []

    def paragraf_bitir():
        nonlocal madde
        if not paragraf:
            return
        p = satir_temizle(" ".join(paragraf))
        paragraf.clear()
        for c in _cumleler(p)[:3]:
            if madde >= EN_COK_MADDE:
                break
            if _madde_uygun(c):
                ogeler.append(("satir", "- " + c)); madde += 1

    for s in satirlar:
        if s.startswith("\x00KOD"):
            paragraf_bitir()
            k = int(s[4:-1])
            dil, govde = kodlar[k]
            gs = govde.split("\n")
            if kod_izin and dil in KOD_DILLERI and 1 <= len(gs) <= 14 and all(len(x) <= 70 for x in gs) \
                    and not any(x.startswith("```") for x in gs) and "\x00" not in govde:
                ogeler.append(("kod", "" if dil == "text" else dil, gs))
            continue
        if s.startswith("\x00TABLO"):
            paragraf_bitir()
            tb = _tablo_cevir(s[7:-1])
            if tb:
                ogeler += [("satir", x) for x in tb]
            continue
        m = re.match(r"^([*#]+)\s*(.*)$", s)
        if m:
            paragraf_bitir()
            if madde >= EN_COK_MADDE + 1:
                continue
            duz = min(len(m.group(1)), 2) - 1
            metin = satir_temizle(m.group(2))
            if not _madde_uygun(metin):
                continue
            isaret = "1." if m.group(1)[-1] == "#" else "-"
            if duz == 1 and not (ogeler and ogeler[-1][0] == "satir" and re.match(r"^ *([-*]|\d+\.) ", ogeler[-1][1])):
                duz = 0
            ogeler.append(("satir", "  " * duz + isaret + " " + metin)); madde += 1
            continue
        if s.startswith((":", ";", "|", "!", "{", "}")) or not s.strip():
            paragraf_bitir()
            continue
        paragraf.append(s)
    paragraf_bitir()
    # numaralı listeleri 1., 2., ... olarak yeniden numaralandırma: ana hatta "1." yeterli (Markdown gibi).
    # tek başına tablo ya da kod varsa ve hiç madde yoksa da kabul.
    return ogeler


def yapi(kaynak, rng, baslik, kod_izin=True):
    """Makale -> [{'ad': bölüm adı, 'slaytlar': [...]}] (slaytı olmayan bölümler atılır)."""
    parcalar, kodlar = bolumle(kaynak)
    bolumler = []
    giris = govde_ogeleri(parcalar[0][2], kodlar, rng, kod_izin)
    if giris:
        bolumler.append({"ad": None, "slaytlar": [{"baslik": baslik, "ogeler": giris}]})
    cari = None
    for duz, ad, govde in parcalar[1:]:
        if ad is None or ad.lower().strip(" :") in ATLA_BOLUM or not _gecerli_satirici(ad) or len(ad) > 60:
            cari = None if duz == 2 else cari
            continue
        if duz == 2:
            cari = {"ad": ad, "slaytlar": []}
            bolumler.append(cari)
            og = govde_ogeleri(govde, kodlar, rng, kod_izin)
            if og:
                cari["slaytlar"].append({"baslik": ad, "ogeler": og})
        elif cari is not None:
            og = govde_ogeleri(govde, kodlar, rng, kod_izin)
            if og:
                cari["slaytlar"].append({"baslik": ad, "ogeler": og})
    return [b for b in bolumler if b["slaytlar"]]
