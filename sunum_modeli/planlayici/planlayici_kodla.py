# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı SFT örneklerini v3'ün 16k BPE'si ve sohbet şablonuyla kodlar (egit_sft.py biçimi: .bin u2, .maske.bin u1, .ofset.bin i8).

  python3 sunum_modeli/planlayici/planlayici_kodla.py --girdi VERI --cikti CIKTI [--kok DEPO] [--ctx 2048]

Bir örnek: sohbet.kodla(bpe, [(talimat(istek, metin), hedef)]) = [10] [2] talimat [3] ana hat [4].
Kayıp yalnız ana hat + [4] üzerinde (maske 1). ctx'i aşan örnekler atılır (sayısı manifestte).
"""
import argparse, hashlib, json, os, sys
import numpy as np

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)
from planlayici_olc import talimat   # noqa: E402


def dosya_ozeti(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--girdi", required=True); a.add_argument("--cikti", required=True)
    a.add_argument("--kok", default=os.path.join(BURASI, "..", ".."), help="depo kökü (sohbet.py, tokenizer/bpe.py, bpe16k_v3_tr6/)")
    a.add_argument("--bpe", default=None, help="BPE klasörü (varsayılan KOK/bpe16k_v3_tr6)")
    a.add_argument("--ctx", type=int, default=2048)
    g = a.parse_args()
    sys.path[:0] = [g.kok, os.path.join(g.kok, "tokenizer")]
    import sohbet
    from bpe import BPE
    bpe_klasor = g.bpe or os.path.join(g.kok, "bpe16k_v3_tr6")
    bpe = BPE(bpe_klasor)
    os.makedirs(g.cikti, exist_ok=True)
    man = {"bicim": f"sohbet.py sürüm {sohbet.SURUM}: [10] [2] istek + Metin [3] ana hat [4]", "ctx": g.ctx,
           "bpe_merges_sha256": dosya_ozeti(os.path.join(bpe_klasor, "merges.txt")), "bolumler": {}, "azami": 0}
    for bolum in ("egitim", "dogrulama", "test"):
        kaynak = os.path.join(g.girdi, bolum + ".jsonl")
        tok, mas, ofs = [], [], [0]
        atilan, n_cevap, uzun = 0, 0, []
        for s in open(kaynak, encoding="utf-8"):
            o = json.loads(s)
            k, m = sohbet.kodla(bpe, [(talimat(o["istek"], o["metin"]), o["hedef"])])
            if len(k) > g.ctx + 1:
                atilan += 1; uzun.append(o["id"]); continue
            tok += k; mas += m; ofs.append(len(tok)); n_cevap += sum(m)
            man["azami"] = max(man["azami"], len(k) - 1)
        dosyalar = {}
        for ad, dizi, dt in ((f"{bolum}.bin", tok, "<u2"), (f"{bolum}.maske.bin", mas, "u1"), (f"{bolum}.ofset.bin", ofs, "<i8")):
            yol = os.path.join(g.cikti, ad); np.asarray(dizi, dtype=dt).tofile(yol); dosyalar[ad] = dosya_ozeti(yol)
        man["bolumler"][bolum] = {"kaynak_sha256": dosya_ozeti(kaynak), "ornek": len(ofs) - 1, "atilan_uzun": atilan,
                                  "token": len(tok), "cevap_token": n_cevap, "dosyalar": dosyalar,
                                  "atilan_idler": uzun if bolum != "egitim" else len(uzun)}
        print(bolum, {k: v for k, v in man["bolumler"][bolum].items() if k != "dosyalar"}, flush=True)
    json.dump(man, open(os.path.join(g.cikti, "manifest.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
