# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 7: eğitim sürecinde, adım öncesi durumun kopyalarıyla AdamW tek-tensör adımını 20 kez tekrarlar."""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from torch.optim.adamw import adamw as adamw_fn
from egit import GPT, sabitle, toplu
def oz(t): return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()[:8]
cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
lr = t["lr"] / t["warmup"]
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); kayip.backward()
torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False)
p = model.tok.weight
sonuc = []
for _ in range(20):
    pc = p.detach().clone(); gc = p.grad.detach().clone()
    ea, es = torch.zeros_like(pc), torch.zeros_like(pc)
    adamw_fn([pc], [gc], [ea], [es], [], [torch.tensor(0.0)], foreach=False, fused=False, capturable=False,
             differentiable=False, amsgrad=False, beta1=0.9, beta2=0.95, lr=lr, weight_decay=0.1, eps=1e-8, maximize=False, has_complex=False)
    sonuc.append(oz(pc))
print(json.dumps({"tekrarlar": sorted(set(sonuc)), "sira": sonuc[:6], "grad": oz(p.grad), "p": oz(p)}))
