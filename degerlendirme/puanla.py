# SPDX-License-Identifier: GPL-3.0-or-later
"""Değerlendirme takımı v0.2: bir modeli maddeler/ üzerindeki görevlerde puanlar.

Kullanım:
  python puanla.py --egit ../ozgur-yz --config ../egitim/config.json --ckpt ../egitim/kosu1/ckpt.pt --maddeler maddeler --cikti sonuc_v0.json
  python puanla.py --egit ../ozgur-yz --config ../kosu_v1/config_v1.json --ckpt ../kosu_v1/cikti/ckpt.pt --bpe ../ozgur-yz/bpe16k_v1 --maddeler maddeler --cikti sonuc_v1.json

Çoktan seçmeli görevlerde her aday için log P(aday | bağlam) hesaplanır ve aday bayt uzunluğuna bölünür (uzunluk
yanlılığına karşı); en yüksek puanlı aday seçilir. En küçük çift görevinde (UD) iki cümlenin toplam log olasılığı
karşılaştırılır. Bağlam, modelin bağlam penceresine soldan kırpılarak sığdırılır. Puanlar float'ın tam onaltılık
gösterimiyle yazılır; aynı platform ve iş parçacığı sayısında iki koşu bayt bayt aynı dosyayı vermelidir.
"""
import argparse, hashlib, json, os, sys
import torch
import torch.nn.functional as F

ISPARCACIGI = 2  # makinedeki diğer işleri yormamak için; sonuç bu sayıya bağlıdır ve kayda geçer


def yukle(a):
    sys.path.insert(0, a.egit)
    from egit import GPT, sabitle
    cfg = json.load(open(a.config)); m = cfg["model"]
    sabitle(0, 1)
    model = GPT(m); model.load_state_dict(torch.load(a.ckpt, weights_only=False)["model"]); model.eval()
    if a.bpe:
        sys.path.insert(0, os.path.join(a.egit, "tokenizer"))
        from bpe import BPE
        tk = BPE(a.bpe); kodla = tk.kodla
    else:
        kodla = lambda s: list(s.encode("utf-8"))
    with torch.no_grad():  # tek iş parçacığıyla ısıt: tembel başlatılan kütüphane yolları yarışsız seçilsin
        model(torch.zeros(1, m["ctx"], dtype=torch.long))
    torch.set_num_threads(ISPARCACIGI)
    return model, kodla, m["ctx"]


@torch.no_grad()
def log_olasilik(model, ctx, baglam, devam):
    """sum log P(devam | baglam); baglam soldan kırpılır. devam boşsa 0."""
    baglam = baglam[-(ctx - len(devam) + 1):] if len(baglam) + len(devam) > ctx + 1 else baglam
    dizi = (baglam + devam)[-(ctx + 1):]
    x = torch.tensor([dizi[:-1]], dtype=torch.long)
    lp = F.log_softmax(model(x)[0][0], dim=-1)
    n = len(devam)
    hedef = torch.tensor(dizi[-n:], dtype=torch.long)
    return lp[-n:].gather(1, hedef[:, None]).sum().item()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--egit", required=True); ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True)
    ap.add_argument("--bpe"); ap.add_argument("--maddeler", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    model, kodla, ctx = yukle(a)
    man = json.load(open(os.path.join(a.maddeler, "manifest.json")))
    sonuc = {"surum": man["surum"], "maddeler_manifest_sha256": hashlib.sha256(
                 open(os.path.join(a.maddeler, "manifest.json"), "rb").read()).hexdigest(),
             "ckpt_sha256": hashlib.sha256(open(a.ckpt, "rb").read()).hexdigest(),
             "bpe": a.bpe and os.path.basename(a.bpe.rstrip("/")), "is_parcacigi": ISPARCACIGI,
             "torch": torch.__version__, "gorevler": {}}
    for gorev in sorted(man["gorevler"]):
        maddeler = [json.loads(l) for l in open(os.path.join(a.maddeler, gorev + ".jsonl"), encoding="utf-8")]
        dogru, puanlar = 0, []
        for md in maddeler:
            if "adaylar" in md:
                b = kodla(md["baglam"])
                p = [log_olasilik(model, ctx, b, kodla(c)) / len(c.encode("utf-8")) for c in md["adaylar"]]
                secilen = max(range(len(p)), key=lambda i: p[i])
                dogru += secilen == md["dogru"]
                puanlar.append([x.hex() for x in p])
            else:
                bas = kodla("\n")
                iyi, kotu = log_olasilik(model, ctx, bas, kodla(md["iyi"])), log_olasilik(model, ctx, bas, kodla(md["kotu"]))
                dogru += iyi > kotu
                puanlar.append([iyi.hex(), kotu.hex()])
        sans = 0.25 if "adaylar" in maddeler[0] else 0.5
        sonuc["gorevler"][gorev] = {"madde": len(maddeler), "dogru": dogru, "dogruluk": round(dogru / len(maddeler), 4),
                                    "sans_duzeyi": sans,
                                    "puanlar_sha256": hashlib.sha256(json.dumps(puanlar).encode()).hexdigest()}
        print(gorev, sonuc["gorevler"][gorev], flush=True)
    with open(a.cikti, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
