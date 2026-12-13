# SPDX-License-Identifier: GPL-3.0-or-later
"""Sunum modelinin GGUF'uyla, yerel ollama üzerinden ana hattan Beamer üretir (açgözlü).

    ollama create ozgur-sunum-v4 -f Modelfile.sunum
    python3 sunum_ollama.py ana_hat.md > sunum.tex

Bölümleme sunum_uret.py'deki Uretici.sunum ile aynıdır: ön bilgi + ilk bölüm 'deste' kipinde, kalan her
bölüm 'bolum' kipinde üretilir (bağlam 2048 token). İstem biçimi sft_kodla.istem ile aynı; özel token'lar
metin olarak yazılır, llama.cpp bunları özel token olarak tanır. torch gerekmez.
Not: f16 GGUF + llama.cpp çekirdekleri PyTorch'la bit düzeyinde aynı olmak zorunda değildir.
"""
import argparse, json, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anahat

FS = "<|file_sep|>"


def tek(model, ana_hat, kip, url):
    ad = "sunum.tex" if kip == "deste" else "bolum.tex"
    istem = FS + "anahat.md\n" + ana_hat + FS + ad + "\n"
    govde = {"model": model, "prompt": istem, "raw": True, "stream": False,
             "options": {"temperature": 0, "top_k": 1, "seed": 0, "num_ctx": 2048, "num_predict": -2,
                         "repeat_penalty": 1.0, "stop": ["<|endoftext|>"]}}
    r = urllib.request.Request(url + "/api/generate", json.dumps(govde).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=3600) as y:
        d = json.load(y)
    print(f"[{kip}] istem {d.get('prompt_eval_count')} token, üretilen {d.get('eval_count')} token", file=sys.stderr)
    return d["response"]


def renk_ekle(tex, renk):
    """Model çıktısına belirlenimci son adım: \\usetheme satırının altına ana renk ekler (#RRGGBB)."""
    renk = renk.lstrip("#").upper()
    if len(renk) != 6 or any(c not in "0123456789ABCDEF" for c in renk):
        raise SystemExit("--renk #RRGGBB biçiminde olmalı")
    i = tex.find("\\usetheme{")
    if i < 0:
        return tex
    j = tex.find("\n", i) + 1
    return tex[:j] + "\\definecolor{anarenk}{HTML}{" + renk + "}\n\\usecolortheme[named=anarenk]{structure}\n" + tex[j:]


def sunum(model, metin, url):
    ah = anahat.ayristir(metin)
    bolumler = ah["bolumler"]
    tex = tek(model, anahat.ana_hat_yaz({"on": ah["on"], "bolumler": bolumler[:1]}), "deste", url)
    if sum(1 for b in bolumler if b["ad"]) >= 2 and "\\tableofcontents" not in tex:
        k = tex.find("\\end{frame}", max(0, tex.find("\\titlepage")))
        if k >= 0:
            k += len("\\end{frame}")
            dil = ah["on"].get("dil", "tr") if ah["on"].get("dil", "tr") in anahat.ICINDEKILER else "tr"
            tex = (tex[:k] + "\n\n\\begin{frame}{" + anahat.ICINDEKILER[dil] + "}\n  \\tableofcontents\n\\end{frame}"
                   + tex[k:])
    ek = [tek(model, anahat.ana_hat_yaz({"on": {}, "bolumler": [b]}), "bolum", url).rstrip("\n") for b in bolumler[1:]]
    if ek:
        son = tex.rfind("\\end{document}")
        if son < 0:
            tex = tex.rstrip("\n") + "\n"; son = len(tex)
        tex = tex[:son] + "\n\n".join(ek) + "\n\n" + tex[son:]
    return tex


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ana_hat"); a.add_argument("--model", default="ozgur-sunum-v4")
    a.add_argument("--url", default="http://localhost:11434")
    a.add_argument("--renk", help="ana renk, #RRGGBB (modelden sonra eklenir)")
    g = a.parse_args()
    tex = sunum(g.model, open(g.ana_hat, encoding="utf-8").read(), g.url)
    sys.stdout.write(renk_ekle(tex, g.renk) if g.renk else tex)
