# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 4: tok.weight'i adım öncesi/sonrası kaydeder, AdamW formülünü elle yeniden hesaplar."""
import json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu
cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]; cikti = sys.argv[4]
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
model = GPT(m)
karar = [p for p in model.parameters() if p.dim() >= 2]; diger = [p for p in model.parameters() if p.dim() < 2]
opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                        lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
lr = t["lr"] / t["warmup"]
for grp in opt.param_groups: grp["lr"] = lr
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); kayip.backward()
torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False)
p = model.tok.weight
once = p.detach().clone(); gr = p.grad.detach().clone()
opt.step()
sonra = p.detach().clone()
# elle: AdamW adım 1
ea = gr * (1 - 0.9); es = gr * gr * (1 - 0.95)
elle = once * (1 - lr * t["weight_decay"])
denom = (es.sqrt() / (1 - 0.95) ** 0.5) + 1e-8
elle = elle - (lr / (1 - 0.9)) * ea / denom
np.save(cikti + "_once.npy", once.numpy()); np.save(cikti + "_sonra.npy", sonra.numpy()); np.save(cikti + "_grad.npy", gr.numpy())
print(json.dumps({"elle_ile_fark": int((elle != sonra).sum()), "maks_fark": float((elle - sonra).abs().max())}))
