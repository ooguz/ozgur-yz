# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 3: adım 0 AdamW sonrası parametre bazında ağırlık ve durum (exp_avg, exp_avg_sq) özetleri."""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu
def oz(t): return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()[:10]
cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
karar = [p for p in model.parameters() if p.dim() >= 2]; diger = [p for p in model.parameters() if p.dim() < 2]
opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                        lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
for grp in opt.param_groups: grp["lr"] = t["lr"] / t["warmup"]
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); kayip.backward()
torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False)
opt.step()
out = {}
for n, p in model.named_parameters():
    s = opt.state[p]
    out[n] = [oz(p), oz(s["exp_avg"]), oz(s["exp_avg_sq"]), p.data_ptr() % 64, p.numel()]
print(json.dumps(out))
