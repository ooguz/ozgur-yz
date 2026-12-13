# SPDX-License-Identifier: GPL-3.0-or-later
"""Kök neden teşhisi: egit.py ile aynı kurulum, K adım; her adımda ileri/geri/ağırlık özetleri.
Kullanım: python diag.py <egit_klasoru> <config> <veri> <K>
Çıktı (tek satır JSON): her adım için kayıp bitleri, logits, her gradyan ve ağırlık özetleri.
"""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu

def oz(t):
    return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()[:12]

cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]; K = int(sys.argv[4])
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
karar = [p for p in model.parameters() if p.dim() >= 2]; diger = [p for p in model.parameters() if p.dim() < 2]
opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                        lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
ad = {id(p): n for n, p in model.named_parameters()}
# Her modülün ileri çıktısını kaydet
ileri = {}
for n, mod in model.named_modules():
    if n and not list(mod.children()):
        mod.register_forward_hook(lambda mod, i, o, n=n: ileri.__setitem__(n, oz(o)))
out = {"init": oz(torch.cat([p.flatten() for p in model.parameters()])), "adim": []}
for s in range(K):
    for grp in opt.param_groups: grp["lr"] = t["lr"] * (s + 1) / t["warmup"]
    x, y = toplu(tr, m["ctx"], t["batch_size"], g)
    ileri.clear()
    logits, kayip = model(x, y)
    kay = {"kayip": kayip.item().hex(), "logits": oz(logits), "ileri": dict(ileri)}
    opt.zero_grad(set_to_none=True); kayip.backward()
    kay["grad"] = {n: oz(p.grad) for n, p in model.named_parameters()}
    torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False)
    opt.step()
    kay["agirlik"] = oz(torch.cat([p.flatten() for p in model.parameters()]))
    out["adim"].append(kay)
print(json.dumps(out))
