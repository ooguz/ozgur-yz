# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 2: adım 0'da gradyan sonrası zinciri parçalar: toplam norm, kırpılmış gradyanlar, AdamW sonrası ağırlıklar.
Ayrıca aynı gradyanlar üzerinde normu süreç içinde 50 kez yeniden hesaplar (süreç içi değişkenlik var mı?)."""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu

def oz(t):
    return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()[:12]

cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); kayip.backward()
ps = list(model.parameters())
# Parametre başına normlar ve toplam norm, 50 kez
tek = [[torch.linalg.vector_norm(p.grad, 2.0).item().hex() for p in ps] for _ in range(50)]
toplam = [torch.linalg.vector_norm(torch.stack([torch.linalg.vector_norm(p.grad, 2.0) for p in ps]), 2.0).item().hex() for _ in range(50)]
out = {
    "grad": oz(torch.cat([p.grad.flatten() for p in ps])),
    "norm_parametre_farkli": [i for i in range(len(ps)) if len({r[i] for r in tek}) > 1],
    "norm_parametre": [tek[0][i] for i in range(len(ps))],
    "toplam_norm_degerleri": sorted(set(toplam)),
}
n = torch.nn.utils.clip_grad_norm_(ps, t["grad_clip"], foreach=False)
out["clip_norm"] = n.item().hex()
out["kirpilmis_grad"] = oz(torch.cat([p.grad.flatten() for p in ps]))
print(json.dumps(out))
