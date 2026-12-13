# SPDX-License-Identifier: GPL-3.0-or-later
"""Sunum SFT örneklerini kod modelinin 32k BPE'siyle kodlar (egit_sft biçimi: .bin u2, .maske.bin u1, .ofset.bin i8).

Kullanım: python3 sft_kodla.py --bpe KOD_BPE_KLASORU --girdi VERI_KLASORU --cikti CIKTI [--ctx 2048]
Bir örnek:  <|file_sep|>anahat.md\\n{ana hat}<|file_sep|>{sunum.tex|bolum.tex}\\n{çıktı}<|endoftext|>
Kayıp yalnız çıktı + endoftext üzerinde (maske 1). Uzunluğu ctx'i aşan örnekler atılır (sayısı manifestte).
"""
import argparse, hashlib, json, os, sys
import numpy as np


def dosya_ozeti(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def istem(bpe, girdi, kip):
    fs = bpe.ozel["<|file_sep|>"]
    ad = "sunum.tex" if kip == "deste" else "bolum.tex"
    return [fs] + bpe.kodla("anahat.md\n" + girdi) + [fs] + bpe.kodla(ad + "\n")


def kodla(bpe, o):
    p = istem(bpe, o["girdi"], o["kip"])
    c = bpe.kodla(o["cikti"]) + [bpe.ozel["<|endoftext|>"]]
    return p + c, [0] * len(p) + [1] * len(c)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--bpe", required=True); a.add_argument("--girdi", required=True); a.add_argument("--cikti", required=True)
    a.add_argument("--ctx", type=int, default=2048)
    a.add_argument("--bpe-betik", default=None, help="bpe_kod.py'nin bulunduğu klasör")
    g = a.parse_args()
    sys.path.insert(0, g.bpe_betik or os.path.dirname(os.path.abspath(__file__)))
    import bpe_kod
    bpe = bpe_kod.BPE(g.bpe)
    os.makedirs(g.cikti, exist_ok=True)
    man = {"bicim": "file_sep anahat.md / sunum.tex|bolum.tex", "ctx": g.ctx, "bpe_merges_sha256": dosya_ozeti(os.path.join(g.bpe, "merges.txt")),
           "bolumler": {}, "azami": 0}
    for bolum in ("egitim", "dogrulama"):
        kaynak = os.path.join(g.girdi, bolum + ".jsonl")
        tok, mas, ofs = [], [], [0]
        atilan = 0; n_cevap = 0
        for s in open(kaynak, encoding="utf-8"):
            t, m = kodla(bpe, json.loads(s))
            if len(t) > g.ctx + 1:
                atilan += 1; continue
            tok += t; mas += m; ofs.append(len(tok)); n_cevap += sum(m)
            man["azami"] = max(man["azami"], len(t) - 1)
        dosyalar = {}
        for ad, dizi, dt in ((f"{bolum}.bin", tok, "<u2"), (f"{bolum}.maske.bin", mas, "u1"), (f"{bolum}.ofset.bin", ofs, "<i8")):
            yol = os.path.join(g.cikti, ad); np.asarray(dizi, dtype=dt).tofile(yol); dosyalar[ad] = dosya_ozeti(yol)
        man["bolumler"][bolum] = {"kaynak_sha256": dosya_ozeti(kaynak), "ornek": len(ofs) - 1, "atilan_uzun": atilan,
                                  "token": len(tok), "cevap_token": n_cevap, "dosyalar": dosyalar}
        print(bolum, man["bolumler"][bolum], flush=True)
    json.dump(man, open(os.path.join(g.cikti, "manifest.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
