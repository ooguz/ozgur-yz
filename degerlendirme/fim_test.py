# SPDX-License-Identifier: GPL-3.0-or-later
"""Coder denemesi değerlendirmesi: satır tamamlama (soldan sağa ve FIM) ve sabit pencerelerde kayıp.

Kullanım: python degerlendirme/fim_test.py --config config_fim_24m.json --ckpt kosu/ckpt.pt --bpe <bpe> --v3 ~/odak/veri_v3_hazir_tr6 --cikti sonuc.json [--fim]

- Maddeler: v3 x6 val_kod.txt (eğitimde görülmemiş kod) içinden tohumlu (20261110) 500 konum. Her maddede 31
  satırlık pencere; hedef ortadaki satır (kırpılmış en az 10 karakter). Önek = önceki 15 satır, sonek = sonraki 15.
- Soldan sağa: istem = önekin son 220 token'ı; açgözlü üretim satır sonuna ya da 32 token'a kadar.
- FIM (--fim): istem = 0x00 + önek (son 140 token) + 0x01 + sonek (ilk 80 token) + 0x02; aynı üretim kuralı.
- Ölçütler: tam eşleşme (baş/son boşluk kırpılmış) ve ortalama karakter benzerliği (difflib oranı).
- Kayıp: v3 x6 sabit pencereleri son_kod, son_tr, son_en (8.192 x 256 token, nat/token), sabit_v2.py ile aynı yöntem.
- 2 iş parçacığı, açgözlü; aynı platformda deterministik.
"""
import argparse, difflib, hashlib, json, os, random, sys
import numpy as np
import torch
import torch.nn.functional as F

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [KOK, os.path.join(KOK, "tokenizer")]
from egit import GPT, agirlik_ozeti  # noqa: E402
from bpe import BPE  # noqa: E402

TOHUM, N, YARI = 20261110, 500, 15


def maddeler(yol):
    satirlar = open(yol, encoding="utf-8").read().split("\n")
    r = random.Random(TOHUM); out = []; denenen = set()
    while len(out) < N:
        i = r.randrange(YARI, len(satirlar) - YARI - 1)
        if i in denenen: continue
        denenen.add(i); h = satirlar[i]
        if len(h.strip()) < 10: continue
        out.append(("\n".join(satirlar[i - YARI:i]) + "\n", h, "\n" + "\n".join(satirlar[i + 1:i + 1 + YARI])))
    return out


@torch.no_grad()
def uret(model, ids, ctx, tk):
    cikti = []
    for _ in range(32):
        x = torch.tensor([(ids + cikti)[-ctx:]])
        t = int(model(x)[0][0, -1].argmax()); cikti.append(t)
        if "\n" in tk.coz(cikti): break
    return tk.coz(cikti).split("\n")[0]


@torch.no_grad()
def kayip(model, yol_bin, yol_npy, ctx):
    va = np.memmap(yol_bin, dtype=np.uint16, mode="r"); bas = np.load(yol_npy); top = 0.0
    for i in range(0, len(bas), 16):
        b = bas[i:i + 16]
        x = torch.stack([torch.from_numpy(va[j:j + ctx].astype(np.int64)) for j in b])
        y = torch.stack([torch.from_numpy(va[j + 1:j + 1 + ctx].astype(np.int64)) for j in b])
        lo = model(x)[0]; top += F.cross_entropy(lo.view(-1, lo.size(-1)), y.view(-1), reduction="sum").item()
    return top / (len(bas) * ctx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True); ap.add_argument("--bpe", required=True)
    ap.add_argument("--v3", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--fim", action="store_true")
    a = ap.parse_args()
    m = json.load(open(a.config))["model"]; ctx = m["ctx"]
    torch.manual_seed(0); torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt(); torch.set_num_threads(2)
    model = GPT(m); model.load_state_dict(torch.load(a.ckpt, weights_only=False, map_location="cpu")["model"]); model.eval()
    tk = BPE(a.bpe)
    md = maddeler(os.path.join(a.v3, "val_kod.txt"))
    sonuc = {"agirlik_sha256": agirlik_ozeti(model), "madde": N, "tohum": TOHUM,
             "maddeler_sha256": hashlib.sha256(json.dumps(md).encode()).hexdigest(), "gorevler": {}}
    kipler = [("soldan_saga", False)] + ([("fim", True)] if a.fim else [])
    for ad, fimmi in kipler:
        tam = 0; ben = 0.0; ornek = []
        for k, (on, hedef, son) in enumerate(md):
            if fimmi:
                ids = [0] + tk.kodla(on)[-140:] + [1] + tk.kodla(son)[:80] + [2]
            else:
                ids = tk.kodla(on)[-220:]
            g = uret(model, ids, ctx, tk)
            tam += g.strip() == hedef.strip(); ben += difflib.SequenceMatcher(None, g.strip(), hedef.strip()).ratio()
            if k < 5: ornek.append({"hedef": hedef, "uretilen": g})
        sonuc["gorevler"][ad] = {"tam_eslesme": round(tam / N, 4), "benzerlik": round(ben / N, 4), "ornek": ornek}
        print(ad, sonuc["gorevler"][ad]["tam_eslesme"], sonuc["gorevler"][ad]["benzerlik"], flush=True)
    vb = os.path.join(a.v3, "veri_bpe")
    for ad, dosya in (("son_kod", "val_kod.bin"), ("son_tr", "val_tr.bin"), ("son_en", "val_en.bin")):
        sonuc[ad] = kayip(model, os.path.join(vb, dosya), os.path.join(vb, f"pencereler_{ad}.npy"), ctx)
        print(ad, sonuc[ad], flush=True)
    json.dump(sonuc, open(a.cikti, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
