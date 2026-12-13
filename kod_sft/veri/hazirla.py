# SPDX-License-Identifier: GPL-3.0-or-later
"""Kod SFT karışımı: kaynakları birleştirir, değerlendirme kümelerine karşı 13-gram süzgeci uygular, eğitim/doğrulama
ayırır, kod modelinin 32k BPE'siyle kodlar ve ön eğitim verisinden tekrar (replay) pencereleri ekler.
Çıktı egit_sft_kod.py biçimidir: {egitim,dogrulama}.bin (u2), .maske.bin (u1), .ofset.bin (i8), manifest.json.

Biçim (ön eğitimdeki belge biçimi; yeni özel token yok):
  [file_sep] "istek.md\\n" istek "\\n" [file_sep] yol "\\n" onek | cevap "\\n" [endoftext]
  Kayıp yalnız "|" sonrasında (cevap + "\\n" + endoftext).
Tekrar pencereleri: train.bin'den 1025 token, yarısı egit_kod_ana.fim_pencere ile FIM (SPM) biçiminde; kayıp tüm
token'larda. Pay = --tekrar-pay (kayıp taşıyan token'lar içinde). Konum ve FIM kararları tohumla sabit.
Doğrulama: tohum("dogrulama", id) % 1000 < --dogrulama-binde.
Kullanım:
  python3 hazirla.py --bpe BPE/ --kaynak tldr.jsonl:1 --kaynak exercism_egitim.jsonl:3 --kaynak docstring.jsonl:1
     --deg deg/humaneval.jsonl --deg deg/mbpp.jsonl --deg deg/exercism_py.jsonl --deg exercism_test.jsonl
     [--tekrar-bin kod_ana_veri/train.bin --tekrar-pay 0.2 --kod-ana-egit kod_ana/egit] --cikti sft_kod_v1/
"""
import argparse, hashlib, json, os, re, sys
import numpy as np
BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)
from ortak import tohum

TOHUM = 20261204
PENCERE = 1024
SOZ = re.compile(r"\S+")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def ngramlar(metin, n=13):
    s = SOZ.findall(metin)
    return {" ".join(s[i:i + n]) for i in range(len(s) - n + 1)}


def kodla(bpe, o):
    fs, eot = bpe.ozel["<|file_sep|>"], bpe.ozel["<|endoftext|>"]
    p = [fs] + bpe.kodla("istek.md\n" + o["istek"] + "\n") + [fs] + bpe.kodla(o["yol"] + "\n" + o["onek"])
    c = bpe.kodla(o["cevap"] + "\n") + [eot]
    return p + c, [0] * len(p) + [1] * len(c)


def tekrar_pencereleri(yol, n, oz, kod_ana_egit):
    sys.path.insert(0, kod_ana_egit)
    import egit_kod_ana as eka
    veri = np.memmap(yol, dtype=np.uint16, mode="r")
    rng = np.random.Generator(np.random.PCG64(TOHUM))
    konum = rng.integers(0, len(veri) - PENCERE - 1, size=n)
    fim = rng.random(n) < 0.5
    r = rng.random((n, eka.K_PARCA, 3))
    for i in range(n):
        w = np.asarray(veri[konum[i]:konum[i] + PENCERE + 1], dtype=np.int64)
        if fim[i]: w = eka.fim_pencere(w, r[i], oz, [256, 512, 1024], 256)
        yield w.tolist(), int(konum[i]), bool(fim[i])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--bpe", required=True); a.add_argument("--kaynak", action="append", required=True)
    a.add_argument("--deg", action="append", default=[]); a.add_argument("--cikti", required=True)
    a.add_argument("--ctx", type=int, default=2048); a.add_argument("--dogrulama-binde", type=int, default=20)
    a.add_argument("--tekrar-bin"); a.add_argument("--tekrar-pay", type=float, default=0.0)
    a.add_argument("--kod-ana-egit", default=os.path.join(BURASI, "..", "..", "kod_ana", "egit"))
    g = a.parse_args()
    import bpe_kod
    bpe = bpe_kod.BPE(g.bpe); os.makedirs(g.cikti, exist_ok=True)
    yasak = set(); deg_ozet = {}
    for p in g.deg:
        for s in open(p, encoding="utf-8"):
            o = json.loads(s); yasak |= ngramlar(o["istek"] + "\n" + o["onek"] + o["cevap"])
        deg_ozet[os.path.basename(p)] = sha(p)
    man = {"bicim": "file_sep istek.md / yol; kayıp yalnız cevap", "ctx": g.ctx, "tohum": TOHUM,
           "bpe_merges_sha256": sha(os.path.join(g.bpe, "merges.txt")), "degerlendirme_kumeleri": deg_ozet,
           "kaynaklar": {}, "bolumler": {}, "azami": 0}
    bol = {"egitim": [], "dogrulama": []}
    for k in g.kaynak:
        yol, tekrar = k.rsplit(":", 1); tekrar = int(tekrar); ad = os.path.basename(yol)
        ist = {"sha256": sha(yol), "tekrar": tekrar, "ornek": 0, "atilan_8gram": 0, "atilan_uzun": 0,
               "egitim": 0, "dogrulama": 0, "cevap_token": 0, "token": 0, "lisanslar": {}, "diller": {}}
        for s in open(yol, encoding="utf-8"):
            o = json.loads(s); ist["ornek"] += 1
            if ngramlar(o["istek"] + "\n" + o["onek"] + o["cevap"]) & yasak: ist["atilan_8gram"] += 1; continue
            t, m = kodla(bpe, o)
            if len(t) > g.ctx + 1: ist["atilan_uzun"] += 1; continue
            hangi = "dogrulama" if tohum("dogrulama", o["id"]) % 1000 < g.dogrulama_binde else "egitim"
            kat = 1 if hangi == "dogrulama" else tekrar
            for _ in range(kat): bol[hangi].append((o["id"], t, m))
            ist[hangi] += 1; ist["cevap_token"] += sum(m) * kat; ist["token"] += len(t) * kat
            ist["lisanslar"][o["lisans"]] = ist["lisanslar"].get(o["lisans"], 0) + 1
            ist["diller"][o["dil"]] = ist["diller"].get(o["dil"], 0) + 1
        man["kaynaklar"][ad] = ist; print(ad, {x: ist[x] for x in ist if x != "lisanslar"}, flush=True)
    if g.tekrar_bin and g.tekrar_pay > 0:
        cevap_token = sum(sum(m) for _, _, m in bol["egitim"])   # pay, kayıp taşıyan token'lar içinde
        n = int(cevap_token * g.tekrar_pay / (1 - g.tekrar_pay) / (PENCERE + 1))
        oz = {k.strip("<|>"): v for k, v in bpe.ozel.items()}
        say = 0
        for w, konum, f in tekrar_pencereleri(g.tekrar_bin, n, oz, g.kod_ana_egit):
            bol["egitim"].append((f"tekrar:{konum}:{int(f)}", w, [1] * len(w))); say += f
        man["tekrar"] = {"train_bin_sha256": sha(g.tekrar_bin), "pencere": PENCERE + 1, "adet": n, "fim": say,
                         "pay": g.tekrar_pay, "kod_ana_egit_sha256": sha(os.path.join(g.kod_ana_egit, "egit_kod_ana.py"))}
    for hangi, liste in bol.items():
        liste.sort(key=lambda x: x[0])   # sabit sıra; karıştırma eğitimde (tohum + devir)
        tok, mas, ofs = [], [], [0]
        for _, t, m in liste:
            tok += t; mas += m; ofs.append(len(tok)); man["azami"] = max(man["azami"], len(t) - 1)
        dosyalar = {}
        for ad, dizi, dt in ((f"{hangi}.bin", tok, "<u2"), (f"{hangi}.maske.bin", mas, "u1"), (f"{hangi}.ofset.bin", ofs, "<i8")):
            p = os.path.join(g.cikti, ad); np.asarray(dizi, dtype=dt).tofile(p); dosyalar[ad] = sha(p)
        man["bolumler"][hangi] = {"ornek": len(liste), "token": len(tok), "cevap_token": int(sum(mas)), "dosyalar": dosyalar}
        print(hangi, man["bolumler"][hangi], flush=True)
    json.dump(man, open(os.path.join(g.cikti, "manifest.json"), "w"), indent=1, ensure_ascii=False, sort_keys=True)


if __name__ == "__main__":
    main()
