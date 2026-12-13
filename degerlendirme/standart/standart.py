# SPDX-License-Identifier: GPL-3.0-or-later
"""Standart çoktan seçmeli testler (log-olabilirlik, sıfır atış) ve LAMBADA, GPU'da deterministik.

Kullanım:
  python standart.py --egit /yol/odak (egit_gpu_v2.py burada) --config config.json --ckpt ckpt.pt \
      --bpe ../../bpe16k_v2 --veri /yol/v2_test_veri --cikti sonuc.json

Her aday için s = sum log P(aday | bağlam) hesaplanır. acc: en yüksek s; acc_norm_byte: en yüksek s / (adayın UTF-8
bayt uzunluğu). Bağlam ve aday ayrı ayrı kodlanıp birleştirilir; toplam ctx+1 tokenı aşarsa bağlam soldan kırpılır
(degerlendirme/puanla.py ile aynı kural) ve madde "kırpılan" sayılır. Aday tek başına ctx tokenı aşarsa adayın son
ctx tokenı puanlanır ve madde "aday_kirpilan" sayılır. Toplu iş boyutu 1, dolgu yok.
LAMBADA: son sözcük (boşlukla ayrılmış) hedeftir; acc = hedefin bütün tokenları açgözlü tahminle eşleşiyor mu,
ppl = exp(-ortalama log P(hedef)). Şans düzeyi = maddeler üzerinden ortalama 1/aday sayısı (LAMBADA için 0).
TF32 kapalı, matmul hassasiyeti "highest", dikkat SDPA math çekirdeğinde, deterministik algoritmalar açık.
"""
import argparse, hashlib, json, os, sys
import torch
import torch.nn.functional as F

BURASI = os.path.dirname(os.path.abspath(__file__))


def piqa(v):
    d = os.path.join(v, "piqa")
    xs = [json.loads(l) for l in open(os.path.join(d, "valid.jsonl"), encoding="utf-8")]
    ys = [int(l) for l in open(os.path.join(d, "valid-labels.lst"))]
    assert len(xs) == len(ys)
    return [{"baglam": f"Question: {x['goal']}\nAnswer:", "adaylar": [" " + x["sol1"], " " + x["sol2"]], "dogru": y}
            for x, y in zip(xs, ys)]


def arc_easy(v):
    # allenai/ai2_arc (CC BY-SA 4.0) ARC-Easy test satırları; AI2'nin ARC-V1 zip'i NC lisanslı derlemi de içerdiği için kullanılmadı
    out = []
    for l in open(os.path.join(v, "arc", "ARC-Easy-test.hf.jsonl"), encoding="utf-8"):
        x = json.loads(l); ch = x["choices"]
        out.append({"baglam": f"Question: {x['question']}\nAnswer:", "adaylar": [" " + t for t in ch["text"]],
                    "dogru": ch["label"].index(x["answerKey"])})
    return out


def xcopa_tr(v):
    bag = {"cause": "çünkü", "effect": "bu yüzden"}  # lm-evaluation-harness xcopa_tr bağlaçları
    out = []
    for l in open(os.path.join(v, "xcopa", "test.tr.jsonl"), encoding="utf-8"):
        x = json.loads(l)
        k = lambda c: " " + c[0].lower() + c[1:]
        out.append({"baglam": x["premise"].strip()[:-1] + " " + bag[x["question"]],
                    "adaylar": [k(x["choice1"]), k(x["choice2"])], "dogru": x["label"]})
    return out


def belebele(dil):
    def f(v):
        out = []
        for l in open(os.path.join(v, "belebele", f"{dil}.jsonl"), encoding="utf-8"):
            x = json.loads(l)
            out.append({"baglam": f"P: {x['flores_passage']}\nQ: {x['question']}\nA:",
                        "adaylar": [" " + x[f"mc_answer{i}"] for i in range(1, 5)], "dogru": int(x["correct_answer_num"]) - 1})
        return out
    return f


def lambada(v):
    out = []
    for l in open(os.path.join(v, "lambada", "lambada_test_plain_text.txt"), encoding="utf-8"):
        l = l.rstrip("\n")
        b, w = l.rsplit(" ", 1)
        out.append({"baglam": b, "hedef": " " + w})
    return out


GOREVLER = {"piqa": ("validation", piqa), "arc_easy": ("test", arc_easy), "xcopa_tr": ("test", xcopa_tr),
            "belebele_tur_Latn": ("test", belebele("tur_Latn")), "belebele_eng_Latn": ("test", belebele("eng_Latn")),
            "lambada": ("test", lambada)}


def main():
    ap = argparse.ArgumentParser()
    for k in ("egit", "config", "ckpt", "bpe", "veri", "cikti"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--gorevler", default=",".join(GOREVLER))
    a = ap.parse_args()
    sys.path.insert(0, a.egit)
    from egit_gpu_v2 import GPT, sabitle, agirlik_ozeti, CIHAZ
    sys.path.insert(0, os.path.join(BURASI, "..", "..", "tokenizer"))
    from bpe import BPE
    sabitle(0, 2)
    assert not torch.backends.cuda.matmul.allow_tf32 and not torch.backends.cudnn.allow_tf32
    m = json.load(open(a.config))["model"]; ctx = m["ctx"]
    model = GPT(m); model.load_state_dict(torch.load(a.ckpt, map_location="cpu", weights_only=False)["model"])
    ozet = agirlik_ozeti(model)
    model.to(CIHAZ).eval()
    tk = BPE(a.bpe)

    @torch.no_grad()
    def puan(b, d):
        """(sum log P(d|b), d açgözlü mü, bağlam kırpıldı mı, puanlanan aday bayt sayısı).
        Aday ctx tokendan uzunsa (yalnız PIQA'da 1 madde) adayın da yalnız son ctx tokenı puanlanır; bayt sayısı
        o tokenların bayt uzunluğudur."""
        assert len(d) > 0
        n = min(len(d), ctx)
        kirp = len(b) + len(d) > ctx + 1
        dizi = (b + d)[-(ctx + 1):]
        x = torch.tensor([dizi[:-1]], dtype=torch.long, device=CIHAZ)
        lp = F.log_softmax(model(x)[0][0, -n:].float(), dim=-1)
        h = torch.tensor(d[-n:], dtype=torch.long, device=CIHAZ)
        bayt = sum(len(tk.tok[t]) for t in d[-n:])
        return lp.gather(1, h[:, None]).sum().item(), bool((lp.argmax(-1) == h).all().item()), kirp, bayt

    with torch.no_grad():
        model(torch.zeros(1, ctx, dtype=torch.long, device=CIHAZ))
    sonuc = {"ckpt": a.ckpt, "agirlik_sha256": ozet, "bpe": os.path.basename(a.bpe.rstrip("/")),
             "torch": torch.__version__, "cihaz": torch.cuda.get_device_name(0), "tf32": False, "sdpa": "math",
             "gorevler": {}}
    for ad in a.gorevler.split(","):
        bol, yukleyici = GOREVLER[ad]
        maddeler = yukleyici(a.veri)
        ham = []
        if ad == "lambada":
            dogru = kirpilan = 0; top = 0.0
            for md in maddeler:
                s, ag, k, _ = puan(tk.kodla(md["baglam"]), tk.kodla(md["hedef"]))
                dogru += ag; kirpilan += k; top += s; ham.append(s.hex())
            r = {"bolum": bol, "n": len(maddeler), "kirpilan": kirpilan, "sans": 0.0, "acc": dogru / len(maddeler),
                 "ppl": float(torch.tensor(-top / len(maddeler), dtype=torch.float64).exp())}
        else:
            d1 = d2 = kirpilan = aday_kirpilan = 0; sans = 0.0
            for md in maddeler:
                b = tk.kodla(md["baglam"]); ps, pn, kk, ak = [], [], False, False
                for c in md["adaylar"]:
                    dk = tk.kodla(c); s, _, k, bayt = puan(b, dk); ps.append(s); pn.append(s / bayt); kk |= k
                    ak |= len(dk) > ctx
                aday_kirpilan += ak
                d1 += max(range(len(ps)), key=lambda i: ps[i]) == md["dogru"]
                d2 += max(range(len(pn)), key=lambda i: pn[i]) == md["dogru"]
                kirpilan += kk; sans += 1 / len(md["adaylar"]); ham.append([s.hex() for s in ps])
            n = len(maddeler)
            r = {"bolum": bol, "n": n, "kirpilan": kirpilan, "aday_kirpilan": aday_kirpilan, "sans": sans / n, "acc": d1 / n, "acc_norm_byte": d2 / n}
        r["puanlar_sha256"] = hashlib.sha256(json.dumps(ham).encode()).hexdigest()
        sonuc["gorevler"][ad] = r
        print(ad, json.dumps(r), flush=True)
    with open(a.cikti, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
