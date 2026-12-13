# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 8: backward'dan hemen sonra AdamW'nin işlemlerini tek tek iki kez (ilk/ikinci) çalıştırır; hangisi ilk seferde sapıyor?"""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu
def oz(t): return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()[:8]
cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); kayip.backward()
torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False)
P, G = model.tok.weight.detach(), model.tok.weight.grad.detach()
lr = t["lr"] / t["warmup"]
def zincir():
    r = {}
    pc = P.clone(); r["clone"] = oz(pc)
    pc.mul_(1 - lr * 0.1); r["mul"] = oz(pc)
    ea = torch.zeros_like(pc).lerp_(G, 0.1); r["lerp"] = oz(ea)
    es = torch.zeros_like(pc).mul_(0.95).addcmul_(G, G, value=0.05); r["addcmul"] = oz(es)
    sq = es.sqrt(); r["sqrt"] = oz(sq)
    dv = sq / (1 - 0.95) ** 0.5; r["div"] = oz(dv)
    dv.add_(1e-8); r["add"] = oz(dv)
    pc.addcdiv_(ea, dv, value=-lr / 0.1); r["addcdiv"] = oz(pc)
    return r
a = zincir(); b = zincir()
print(json.dumps({"ilk_farkli": [k for k in a if a[k] != b[k]], "ilk": a, "ikinci": b}))
