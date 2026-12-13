# SPDX-License-Identifier: GPL-3.0-or-later
"""Sunum ana hattı (Markdown alt kümesi) ayrıştırıcısı ve Beamer yazıcısı.

Ana hat biçimi (satır tabanlı):
    ---                      ön bilgi (isteğe bağlı); anahtar: değer
    baslik: ...              altbaslik, yazar, kurum, tarih, tema, oran (16:9 | 4:3), dil (tr | en)
    ---
    # Bölüm adı              \\section
    ## Slayt başlığı         frame
    - madde                  itemize (2 boşluk girinti = alt düzey, en çok 3 düzey)
    1. madde                 enumerate
    > **Başlık:** metin      block;  > [!uyari] ...  alertblock;  > [!ornek] ...  exampleblock
    ```dil ... ```           lstlisting (frame [fragile] olur)
    | a | b |                tablo (ikinci satır |---|---| ayırıcı)
    |||                      iki sütuna böl
    Not: ...                 \\note{...}
    başka satırlar           paragraf
Satır içi: **kalın**, *eğik*, `kod`, [metin](url), $matematik$ (olduğu gibi geçer).

Yazıcı deterministiktir: aynı ana hat her zaman bayt bayt aynı .tex çıktısını verir.
"""
import re

TEMALAR = ["Madrid", "Warsaw", "Berlin", "CambridgeUS", "Copenhagen", "Singapore",
           "Boadilla", "AnnArbor", "Frankfurt", "Darmstadt", "Antibes", "Montpellier", "default"]
VARSAYILAN_TEMA = "Madrid"
DILLER = {"tr": "turkish", "en": "english"}
ICINDEKILER = {"tr": "İçindekiler", "en": "Outline"}
LST_DIL = {"python": "Python", "py": "Python", "c": "{[ANSI]C}", "cpp": "{[ISO]C++}", "c++": "{[ISO]C++}", "java": "Java",
           "bash": "bash", "sh": "bash", "shell": "bash", "sql": "SQL", "html": "HTML", "xml": "XML",
           "perl": "Perl", "ruby": "Ruby", "php": "PHP", "haskell": "Haskell", "lisp": "Lisp",
           "pascal": "Pascal", "fortran": "Fortran", "make": "make", "tex": "TeX", "latex": "TeX",
           "matlab": "Matlab", "go": "Go", "csharp": "{[Sharp]C}", "cs": "{[Sharp]C}"}
# listings UTF-8 desteklemez; Türkçe harfler literate ile eşlenir (sabit sıra).
LITERATE = ("literate={ç}{{\\c{c}}}1 {Ç}{{\\c{C}}}1 {ğ}{{\\u{g}}}1 {Ğ}{{\\u{G}}}1 {ı}{{\\i}}1 "
            "{İ}{{\\.{I}}}1 {ö}{{\\\"o}}1 {Ö}{{\\\"O}}1 {ş}{{\\c{s}}}1 {Ş}{{\\c{S}}}1 "
            "{ü}{{\\\"u}}1 {Ü}{{\\\"U}}1 {â}{{\\^a}}1 {î}{{\\^i}}1 {û}{{\\^u}}1 {é}{{\\'e}}1")
ON_ANAHTAR = ["baslik", "altbaslik", "yazar", "kurum", "tarih", "tema", "oran", "dil"]


# ---------------------------------------------------------------- ayrıştırma

def ayristir(metin):
    """Ana hat metni -> {'on': {...}, 'bolumler': [{'ad': str|None, 'slaytlar': [...]}]}."""
    satirlar = metin.replace("\r\n", "\n").split("\n")
    on = {}
    i = 0
    if satirlar and satirlar[0].strip() == "---":
        i = 1
        while i < len(satirlar) and satirlar[i].strip() != "---":
            if ":" in satirlar[i]:
                k, v = satirlar[i].split(":", 1)
                on[k.strip().lower()] = v.strip()
            i += 1
        i += 1
    bolumler = [{"ad": None, "slaytlar": []}]
    slayt = None
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("## "):
            slayt = {"baslik": s[3:].strip(), "ogeler": []}
            bolumler[-1]["slaytlar"].append(slayt)
        elif s.startswith("# "):
            bolumler.append({"ad": s[2:].strip(), "slaytlar": []})
            slayt = None
        elif slayt is not None:
            if s.startswith("```"):
                dil = s[3:].strip().lower()
                govde = []
                i += 1
                while i < len(satirlar) and not satirlar[i].startswith("```"):
                    govde.append(satirlar[i]); i += 1
                slayt["ogeler"].append(("kod", dil, govde))
            else:
                slayt["ogeler"].append(("satir", s))
        i += 1
    if not bolumler[0]["slaytlar"] and len(bolumler) > 1:
        bolumler = bolumler[1:]
    return {"on": on, "bolumler": bolumler}


# ---------------------------------------------------------------- satır içi

_KACIS = {"\\": "\\textbackslash{}", "&": "\\&", "%": "\\%", "$": "\\$", "#": "\\#", "_": "\\_",
          "{": "\\{", "}": "\\}", "~": "\\textasciitilde{}", "^": "\\textasciicircum{}",
          "<": "\\textless{}", ">": "\\textgreater{}", "|": "\\textbar{}"}


def kacis(t):
    t = "".join(_KACIS.get(c, c) for c in t)
    t = t.replace('"', "''")   # babel turkish/english'te " kısayolu sorun çıkarmasın
    return t


_SATIRICI = re.compile(r"(\*\*(.+?)\*\*|\*(.+?)\*|`([^`]+)`|\[([^\]]+)\]\((https?://[^)\s]+)\)|\$([^$]+)\$)")


def satirici(t):
    out = []
    j = 0
    for m in _SATIRICI.finditer(t):
        out.append(kacis(t[j:m.start()]))
        if m.group(2) is not None:
            out.append("\\textbf{" + satirici(m.group(2)) + "}")
        elif m.group(3) is not None:
            out.append("\\emph{" + satirici(m.group(3)) + "}")
        elif m.group(4) is not None:
            out.append("\\texttt{" + kacis(m.group(4)) + "}")
        elif m.group(5) is not None:
            out.append("\\href{" + m.group(6).replace("%", "\\%").replace("#", "\\#") + "}{" + satirici(m.group(5)) + "}")
        else:
            out.append("$" + m.group(7) + "$")
        j = m.end()
    out.append(kacis(t[j:]))
    return "".join(out)


# ---------------------------------------------------------------- blok yazımı

_MADDE = re.compile(r"^( *)([-*]|\d+[.)]) (.*)$")


def _liste(satirlar, g):
    """satirlar: [(girinti_duzeyi, sirali_mi, metin)] -> LaTeX satırları (g: girinti dizgisi)."""
    out = []
    yigin = []   # açık ortamlar: (duzey, ortam)
    for duz, sirali, metin in satirlar:
        ortam = "enumerate" if sirali else "itemize"
        while yigin and (yigin[-1][0] > duz or (yigin[-1][0] == duz and yigin[-1][1] != ortam)):
            d, o = yigin.pop()
            out.append(g + "  " * (2 * d) + "\\end{" + o + "}")
        if not yigin or yigin[-1][0] < duz:
            duz = (yigin[-1][0] + 1) if yigin else 0
            out.append(g + "  " * (2 * duz) + "\\begin{" + ortam + "}")
            yigin.append((duz, ortam))
        out.append(g + "  " * (2 * duz + 1) + "\\item " + satirici(metin))
    while yigin:
        d, o = yigin.pop()
        out.append(g + "  " * (2 * d) + "\\end{" + o + "}")
    return out


def _tablo(satirlar, g):
    hucre = [[c.strip() for c in s.strip().strip("|").split("|")] for s in satirlar]
    hizalama = None
    if len(hucre) >= 2 and all(re.fullmatch(r":?-{2,}:?", c) for c in hucre[1]):
        hizalama = "".join("c" if c.startswith(":") and c.endswith(":") else "r" if c.endswith(":") else "l"
                           for c in hucre[1])
        hucre = [hucre[0]] + hucre[2:]
        baslikli = True
    else:
        baslikli = False
    n = max(len(r) for r in hucre)
    hizalama = (hizalama or "l" * n).ljust(n, "l")[:n]
    # v4: sütun harfleri boşlukla ayrılır ({r l l}); kod modelinin BPE'si "rll"yi "r"+"ll" diye birleştirdiği
    # için v3 modeli sütun sayısını şaşırıyordu. Boşlukla her sütun tek token olur.
    out = [g + "\\begin{tabular}{" + " ".join(hizalama) + "}", g + "  \\toprule"]
    for k, r in enumerate(hucre):
        r = r + [""] * (n - len(r))
        out.append(g + "  " + " & ".join(satirici(c) for c in r) + " \\\\")
        if k == 0 and baslikli:
            out.append(g + "  \\midrule")
    out.append(g + "  \\bottomrule")
    out.append(g + "\\end{tabular}")
    return out


def _blok(satirlar, g):
    tur = "block"
    ilk = satirlar[0]
    m = re.match(r"^\[!(uyari|uyarı|ornek|örnek|warning|example)\]\s*(.*)$", ilk, re.I)
    if m:
        tur = "alertblock" if m.group(1).lower() in ("uyari", "uyarı", "warning") else "exampleblock"
        ilk = m.group(2)
    baslik = ""
    m = re.match(r"^\*\*(.+?):?\*\*:?\s*(.*)$", ilk)
    if m:
        baslik, ilk = m.group(1).rstrip(":"), m.group(2)
    govde = [x for x in [ilk] + satirlar[1:] if x.strip()]
    out = [g + "\\begin{" + tur + "}{" + satirici(baslik) + "}"]
    out += [g + "  " + satirici(x) for x in govde]
    out.append(g + "\\end{" + tur + "}")
    return out


def _icerik(ogeler, g):
    """Slayt öğeleri -> LaTeX satırları. Ardışık aynı tür satırlar tek ortamda toplanır."""
    out = []
    k = 0
    parcalar = []   # (tur, veri)
    while k < len(ogeler):
        o = ogeler[k]
        if o[0] == "kod":
            parcalar.append(("kod", (o[1], o[2]))); k += 1; continue
        s = o[1]
        if not s.strip():
            parcalar.append(("bos", None)); k += 1; continue
        m = _MADDE.match(s)
        if m:
            liste = []
            while k < len(ogeler) and ogeler[k][0] == "satir" and _MADDE.match(ogeler[k][1]):
                mm = _MADDE.match(ogeler[k][1])
                liste.append((min(len(mm.group(1)) // 2, 2), mm.group(2)[0].isdigit(), mm.group(3).strip()))
                k += 1
            parcalar.append(("liste", liste)); continue
        if s.startswith(">"):
            blok = []
            while k < len(ogeler) and ogeler[k][0] == "satir" and ogeler[k][1].startswith(">"):
                blok.append(ogeler[k][1][1:].strip()); k += 1
            parcalar.append(("blok", blok)); continue
        if s.lstrip().startswith("|") and s.strip() != "|||":
            tablo = []
            while k < len(ogeler) and ogeler[k][0] == "satir" and ogeler[k][1].lstrip().startswith("|") \
                    and ogeler[k][1].strip() != "|||":
                tablo.append(ogeler[k][1]); k += 1
            parcalar.append(("tablo", tablo)); continue
        if s.strip() == "|||":
            parcalar.append(("sutun", None)); k += 1; continue
        if s.startswith("Not:") or s.startswith("Note:"):
            parcalar.append(("not", s.split(":", 1)[1].strip())); k += 1; continue
        parcalar.append(("paragraf", s.strip())); k += 1

    for tur, veri in parcalar:
        if tur in ("bos", "sutun", "not"):
            continue
        if tur == "liste":
            out += _liste(veri, g)
        elif tur == "blok":
            out += _blok(veri, g)
        elif tur == "tablo":
            out += [g + "\\begin{center}"] + _tablo(veri, g + "  ") + [g + "\\end{center}"]
        elif tur == "kod":
            dil, govde = veri
            secenek = "[language=" + LST_DIL[dil] + "]" if dil in LST_DIL else ""
            out.append(g + "\\begin{lstlisting}" + secenek)
            out += govde          # kod girintisiz ve olduğu gibi
            out.append("\\end{lstlisting}")
        elif tur == "paragraf":
            out.append(g + satirici(veri))
            out.append("")

    while out and out[-1] == "":
        out.pop()
    return out, parcalar


def slayt_yaz(slayt):
    """Tek slayt -> LaTeX satırları."""
    ogeler = slayt["ogeler"]
    fragile = any(o[0] == "kod" for o in ogeler)
    bas = "\\begin{frame}" + ("[fragile]" if fragile else "") + "{" + satirici(slayt["baslik"]) + "}"
    sutun = [k for k, o in enumerate(ogeler) if o[0] == "satir" and o[1].strip() == "|||"]
    notlar = [o[1].split(":", 1)[1].strip() for o in ogeler
              if o[0] == "satir" and (o[1].startswith("Not:") or o[1].startswith("Note:"))]
    out = [bas]
    if sutun:
        a, b = ogeler[:sutun[0]], ogeler[sutun[0] + 1:]
        out.append("  \\begin{columns}[T]")
        for parca in (a, b):
            out.append("    \\begin{column}{0.48\\textwidth}")
            out += _icerik(parca, "      ")[0]
            out.append("    \\end{column}")
        out.append("  \\end{columns}")
    else:
        out += _icerik(ogeler, "  ")[0]
    for n in notlar:
        out.append("  \\note{" + satirici(n) + "}")
    out.append("\\end{frame}")
    return out


def on_bilgi_yaz(on, bolum_sayisi):
    dil = on.get("dil", "tr") if on.get("dil", "tr") in DILLER else "tr"
    tema = on.get("tema", VARSAYILAN_TEMA)
    if tema not in TEMALAR:
        tema = VARSAYILAN_TEMA
    secenek = "[aspectratio=169]" if on.get("oran", "") == "16:9" else ""
    out = ["\\documentclass" + secenek + "{beamer}",
           "\\usetheme{" + tema + "}",
           "\\usepackage[utf8]{inputenc}",
           "\\usepackage[T1]{fontenc}",
           "\\usepackage{lmodern}",
           "\\usepackage[" + DILLER[dil] + "]{babel}",
           "\\usepackage{booktabs}",
           "\\usepackage{listings}",
           "\\lstset{basicstyle=\\ttfamily\\small,breaklines=true,columns=fullflexible,",
           "  " + LITERATE + "}",
           ""]
    for k, komut in (("baslik", "title"), ("altbaslik", "subtitle"), ("yazar", "author"),
                     ("kurum", "institute"), ("tarih", "date")):
        if on.get(k):
            out.append("\\" + komut + "{" + satirici(on[k]) + "}")
    out += ["", "\\begin{document}", "", "\\begin{frame}", "  \\titlepage", "\\end{frame}"]
    if bolum_sayisi >= 2:
        out += ["", "\\begin{frame}{" + ICINDEKILER[dil] + "}", "  \\tableofcontents", "\\end{frame}"]
    return out


def bolumler_yaz(bolumler):
    out = []
    for b in bolumler:
        if b["ad"]:
            out += ["", "\\section{" + satirici(b["ad"]) + "}"]
        for s in b["slaytlar"]:
            out += [""] + slayt_yaz(s)
    return out


def deste_yaz(ah):
    """Tam belge (ön bilgi + bölümler + \\end{document})."""
    adli = sum(1 for b in ah["bolumler"] if b["ad"])
    out = on_bilgi_yaz(ah["on"], adli) + bolumler_yaz(ah["bolumler"]) + ["", "\\end{document}"]
    return "\n".join(out) + "\n"


def bolum_yaz(ah):
    """Yalnız bölüm(ler): \\section + frame'ler (uzun sunumu parça parça üretmek için)."""
    return "\n".join(bolumler_yaz(ah["bolumler"])).lstrip("\n") + "\n"


def ana_hat_yaz(ah):
    """Ayrıştırılmış yapı -> kanonik ana hat metni (veri üretiminde girdi olarak)."""
    out = []
    on = {k: v for k, v in ah["on"].items() if v}
    if on:
        out.append("---")
        for k in ON_ANAHTAR:
            if k in on:
                out.append(k + ": " + on[k])
        out.append("---")
        out.append("")
    for b in ah["bolumler"]:
        if b["ad"]:
            out += ["# " + b["ad"], ""]
        for s in b["slaytlar"]:
            out.append("## " + s["baslik"])
            for o in s["ogeler"]:
                if o[0] == "kod":
                    out.append("```" + o[1]); out += o[2]; out.append("```")
                else:
                    out.append(o[1])
            while out and out[-1] == "":
                out.pop()
            out.append("")
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    import sys
    ah = ayristir(open(sys.argv[1], encoding="utf-8").read())
    sys.stdout.write(deste_yaz(ah) if not (len(sys.argv) > 2 and sys.argv[2] == "--bolum") else bolum_yaz(ah))
