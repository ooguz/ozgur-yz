"""Kod pilotu değerlendirmesi: degerlendirme/fim_test.py ile aynı maddeler, istemler ve ölçütler; model egit_gpu_kod.Llama.

Kullanım: python kod_test.py --config config.json --ckpt kosu/ckpt.pt --veri veri/ --cikti sonuc.json [--bf16]

- Maddeler: val_kod.txt'den tohumlu (20261110) 500 konum, 31 satırlık pencere, hedef ortadaki satır (Z240 pilotuyla aynı;
  maddeler_sha256 d2300aee… olmalı).
- Soldan sağa: istem = önekin son 220 token'ı. FIM: 0x00 + önek (son 140) + 0x01 + sonek (ilk 80) + 0x02.
  Ek olarak uzun istemli FIM_uzun: önek son 1200, sonek ilk 600 token (2.048 bağlam için).
- Açgözlü üretim satır sonuna ya da 32 token'a kadar. Ölçüt: tam eşleşme ve difflib benzerliği.
- Kayıp: sabit pencereler son_kod, son_tr, son_en, egitim_ici (256 token, nat/token; v3 ve Z240 pilotuyla karşılaştırılabilir).
"""
import argparse, difflib, hashlib, json, os, random, sys
import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import egit_gpu_kod as E  # noqa: E402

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
def uret(model, ids, ctx, tk, oto):
    cikti = []
    for _ in range(32):
        x = torch.tensor([(ids + cikti)[-ctx:]], device=E.CIHAZ)
        with oto():
            t = int(model(x)[0][0, -1].float().argmax())
        cikti.append(t)
        if "\n" in tk.coz(cikti): break
    return tk.coz(cikti).split("\n")[0]


@torch.no_grad()
def kayip(model, yol_bin, yol_npy, oto, n=256):
    n = min(n, model.cos.shape[0])
    va = np.memmap(yol_bin, dtype=np.uint16, mode="r"); bas = np.load(yol_npy); top = 0.0
    for i in range(0, len(bas), 64):
        b = bas[i:i + 64]
        x = torch.stack([torch.from_numpy(va[j:j + n].astype(np.int64)) for j in b]).to(E.CIHAZ)
        y = torch.stack([torch.from_numpy(va[j + 1:j + 1 + n].astype(np.int64)) for j in b]).to(E.CIHAZ)
        with oto():
            lo = model(x)[0].float()
        top += F.cross_entropy(lo.view(-1, lo.size(-1)), y.view(-1), reduction="sum").item()
    return top / (len(bas) * n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True); ap.add_argument("--veri", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--bf16", action="store_true"); ap.add_argument("--madde", type=int)
    a = ap.parse_args()
    global N
    if a.madde: N = a.madde
    m = json.load(open(a.config))["model"]; ctx = m["ctx"]
    E.sabitle(0, 2)
    if E.CUDA: E.SDPA_SECIM[0] = E.SDPA["flash" if a.bf16 else "math"]
    model = E.Llama(m).to(E.CIHAZ); model.load_state_dict(torch.load(a.ckpt, weights_only=False, map_location="cpu")["model"])
    model.eval()
    oto = lambda: torch.autocast(E.CIHAZ.type, dtype=torch.bfloat16, enabled=a.bf16)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tokenizer"))
    from bpe import BPE
    tk = BPE(os.path.join(a.veri, "bpe"))
    md = maddeler(os.path.join(a.veri, "val_kod.txt"))
    sonuc = {"agirlik_sha256": E.agirlik_ozeti(model), "madde": N, "tohum": TOHUM, "bf16": a.bf16,
             "maddeler_sha256": hashlib.sha256(json.dumps(md).encode()).hexdigest(), "gorevler": {}}
    kipler = [("soldan_saga", None), ("fim", (140, 80)), ("fim_uzun", (1200, 600))]
    for ad, fim in kipler:
        tam = 0; ben = 0.0; ornek = []
        for k, (on, hedef, son) in enumerate(md):
            if fim:
                ids = [E.PRE] + tk.kodla(on)[-fim[0]:] + [E.SUF] + tk.kodla(son)[:fim[1]] + [E.MID]
            else:
                ids = tk.kodla(on)[-220:]
            g = uret(model, ids, ctx, tk, oto)
            tam += g.strip() == hedef.strip(); ben += difflib.SequenceMatcher(None, g.strip(), hedef.strip()).ratio()
            if k < 8: ornek.append({"hedef": hedef, "uretilen": g})
        sonuc["gorevler"][ad] = {"tam_eslesme": round(tam / N, 4), "benzerlik": round(ben / N, 4), "ornek": ornek}
        print(ad, sonuc["gorevler"][ad]["tam_eslesme"], sonuc["gorevler"][ad]["benzerlik"], flush=True)
    for ad, dosya in (("son_kod", "val_kod.bin"), ("son_tr", "val_tr.bin"), ("son_en", "val_en.bin"), ("egitim_ici", "val.bin")):
        sonuc[ad] = kayip(model, os.path.join(a.veri, dosya), os.path.join(a.veri, f"pencereler_{ad}.npy"), oto)
        print(ad, sonuc[ad], flush=True)
    json.dump(sonuc, open(a.cikti, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
