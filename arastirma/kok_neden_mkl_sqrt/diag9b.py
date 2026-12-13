# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 9: backward sonrası ilk sqrt'ü numpy'nin doğru yuvarlanmış sqrt'üyle karşılaştırır."""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu
cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]
sabitle(cfg["seed"], cfg["threads"])
if os.environ.get("ISINMA"):
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt(); torch.set_num_threads(cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); kayip.backward()
G = model.tok.weight.grad.detach()
es = torch.zeros_like(G).mul_(0.95).addcmul_(G, G, value=0.05)
s1 = es.sqrt().numpy(); s2 = es.sqrt().numpy(); ref = np.sqrt(es.numpy())
print(json.dumps({"ilk_numpy_fark": int((s1 != ref).sum()), "ikinci_numpy_fark": int((s2 != ref).sum()),
                  "ilk_ikinci_fark": int((s1 != s2).sum())}))
