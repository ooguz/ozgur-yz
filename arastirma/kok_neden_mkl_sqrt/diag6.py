# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 6: eğitim bağlamında her OpenMP parçasının FTZ/DAZ/yuvarlama davranışını ölçer; sonuçla ilişkilendirir."""
import hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from egit import GPT, sabitle, toplu
N = 4 * 200000
def yoklama():
    x = torch.full((N,), 1e-30); ftz = (x * 1e-10 == 0).view(4, -1).any(1).tolist()
    d = torch.full((N,), 1e-40); daz = (d * 1.0 == 0).view(4, -1).any(1).tolist()
    a = torch.full((N,), 1.0); rz = (a + 1.5 * 2**-24 == 1.0).view(4, -1).any(1).tolist()
    return "".join("F" if f else "." for f in ftz) + "|" + "".join("D" if f else "." for f in daz) + "|" + "".join("Z" if f else "." for f in rz)
cfg = json.load(open(sys.argv[2])); m, t = cfg["model"], cfg["train"]
sabitle(cfg["seed"], cfg["threads"])
tr = np.memmap(os.path.join(sys.argv[3], "train.bin"), dtype=np.uint8, mode="r")
g = torch.Generator().manual_seed(cfg["seed"] + 1)
out = {"bas": yoklama()}
model = GPT(m)
karar = [p for p in model.parameters() if p.dim() >= 2]; diger = [p for p in model.parameters() if p.dim() < 2]
opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                        lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
for grp in opt.param_groups: grp["lr"] = t["lr"] / t["warmup"]
x, y = toplu(tr, m["ctx"], t["batch_size"], g)
_, kayip = model(x, y); out["ileri"] = yoklama()
kayip.backward(); out["geri"] = yoklama()
torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False)
opt.step(); out["adim"] = yoklama()
out["tok"] = hashlib.sha256(model.tok.weight.detach().numpy().tobytes()).hexdigest()[:8]
print(json.dumps(out))
