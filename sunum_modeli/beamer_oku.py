# SPDX-License-Identifier: GPL-3.0-or-later
"""Gerçek Beamer dosyası -> ana hat (test kümesi için). Yalnız basit frame'ler alınır.

Kullanım: python3 beamer_oku.py beamer.jsonl CIKTI.jsonl [--lisans MIT,BSD-2-clause,...]
Bir frame'in ana hatta çevrilemeyen bir komutu varsa (resim, tikz, özel makro...) o frame atlanır.
Ardışık uygun frame'ler (en çok 5) bir 'bolum' test örneği olur; bölüm adı \\section'dan gelir.
"""
import argparse, hashlib, json, re, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anahat   # noqa: E402

IZINLI = {"MIT", "Expat", "expat", "BSD-2-clause", "BSD-3-Clause", "BSD-3-clause", "BSD-4-clause",
          "Artistic-2.0", "CC-BY-SA-4.0", "GPL-3+ or CC-BY-SA-3.0", "GPL-1+ or Artistic-2.0"}
TEMIZ = [(r"\\textbf\{([^{}]*)\}", r"**\1**"), (r"\\emph\{([^{}]*)\}", r"*\1*"), (r"\\textit\{([^{}]*)\}", r"*\1*"),
         (r"\\texttt\{([^{}]*)\}", r"`\1`"), (r"\\url\{([^{}]*)\}", r"`\1`"),
         (r"\\href\{(https?://[^{}]*)\}\{([^{}]*)\}", r"[\2](\1)"),
         (r"\\%", "%"), (r"\\&", "&"), (r"\\_", "_"), (r"\\#", "#"), (r"\\\$", "$"), (r"~", " "),
         (r"``|''", '"'), (r"---", "—"), (r"--", "–"), (r"\\ldots(\{\})?", "…"), (r"\\\\", " "),
         (r"\\(small|footnotesize|scriptsize|large|Large|normalsize|centering|pause|bf|it|tt|sf|sl)\b\s*", "")]


def temizle(s):
    s = re.sub(r"(?<!\\)%.*$", "", s)
    for a, b in TEMIZ:
        s = re.sub(a, b, s)
    s = re.sub(r"\s+", " ", s).strip()
    if "\\" in s or "{" in s or "}" in s or "$" in s:
        return None
    return s


def frame_cevir(govde):
    """frame gövdesi -> ana hat öğe satırları ya da None."""
    out = []
    satirlar = govde.split("\n")
    duz = -1
    k = 0
    while k < len(satirlar):
        s = satirlar[k].strip()
        k += 1
        if not s or s.startswith("%"):
            continue
        m = re.match(r"\\begin\{(itemize|enumerate)\}(\[[^\]]*\])?$", s)
        if m:
            duz += 1
            if duz > 2:
                return None
            continue
        if re.match(r"\\end\{(itemize|enumerate)\}$", s):
            duz -= 1
            continue
        m = re.match(r"\\item(\[[^\]]*\])?\s*(.*)$", s)
        if m and duz >= 0:
            metin = m.group(2)
            while k < len(satirlar) and satirlar[k].strip() and not satirlar[k].strip().startswith("\\"):
                metin += " " + satirlar[k].strip(); k += 1
            t = temizle(metin)
            if not t:
                return None
            out.append("  " * duz + "- " + t)
            continue
        m = re.match(r"\\begin\{(lstlisting|verbatim)\}", s)
        if m:
            kod = []
            while k < len(satirlar) and not satirlar[k].strip().startswith("\\end{" + m.group(1)):
                kod.append(satirlar[k].rstrip()); k += 1
            k += 1
            if not kod or len(kod) > 14:
                return None
            out.append("```"); out += kod; out.append("```")
            continue
        t = temizle(s)
        if not t or duz >= 0:
            return None
        out.append(t)
    if not out or duz != -1:
        return None
    return out


def dosya_cevir(d):
    metin = d["metin"]
    if "\\begin{document}" not in metin:
        return []
    metin = metin.split("\\begin{document}", 1)[1]
    ornekler = []
    bolum = None
    grup = []

    def bitir():
        if grup:
            ornekler.append((bolum, list(grup)))
            grup.clear()
    for m in re.finditer(r"\\section\*?\{([^{}]*)\}|\\begin\{frame\}(\[[^\]]*\])?(\{([^{}]*)\})?(.*?)\\end\{frame\}",
                         metin, re.S):
        if m.group(1) is not None:
            bitir(); bolum = temizle(m.group(1)); continue
        baslik = m.group(4)
        govde = m.group(5)
        mt = re.search(r"\\frametitle\{([^{}]*)\}", govde)
        if baslik is None and mt:
            baslik = mt.group(1); govde = govde.replace(mt.group(0), "")
        baslik = temizle(baslik) if baslik else None
        og = frame_cevir(govde) if baslik else None
        if og is None or "titlepage" in govde:
            bitir(); continue
        grup.append((baslik, og))
        if len(grup) == 5:
            bitir()
    bitir()
    return ornekler


def main():
    a = argparse.ArgumentParser()
    a.add_argument("girdi"); a.add_argument("cikti")
    g = a.parse_args()
    n = 0
    with open(g.cikti, "w", encoding="utf-8") as o:
        for s in open(g.girdi, encoding="utf-8"):
            d = json.loads(s)
            if d["lisans"] not in IZINLI:
                continue
            for i, (bolum, grup) in enumerate(dosya_cevir(d)):
                satir = (["# " + bolum, ""] if bolum else [])
                for baslik, og in grup:
                    satir += ["## " + baslik] + og + [""]
                girdi = "\n".join(satir).rstrip("\n") + "\n"
                ah = anahat.ayristir(girdi)
                if not any(b["slaytlar"] for b in ah["bolumler"]):
                    continue
                o.write(json.dumps({"id": f"debian:{d['paket']}:{d['dosya']}:{i}", "kaynak": "debian-beamer",
                                    "paket": d["paket"], "surum": d["surum"], "lisans": d["lisans"],
                                    "kip": "bolum", "girdi": girdi, "cikti": anahat.bolum_yaz(ah)},
                                   ensure_ascii=False) + "\n")
                n += 1
    print(n)


if __name__ == "__main__":
    main()
