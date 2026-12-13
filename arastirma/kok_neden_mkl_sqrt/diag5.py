# SPDX-License-Identifier: GPL-3.0-or-later
"""Aşama 5: kaydedilmiş tok.weight/grad üzerinde AdamW'nin eleman bazlı işlemlerini tek tek, N kez tekrarlar."""
import hashlib, json, sys
import numpy as np, torch
torch.set_num_threads(int(sys.argv[2])); torch.use_deterministic_algorithms(True)
def oz(t): return hashlib.sha256(t.contiguous().numpy().tobytes()).hexdigest()[:8]
p0 = torch.from_numpy(np.load(sys.argv[1] + "_once.npy")); g = torch.from_numpy(np.load(sys.argv[1] + "_grad.npy"))
lr = 6e-4 / 500
N = int(sys.argv[3]); s = {k: set() for k in ("lerp", "sq", "sqrt_div_eps", "mul_wd", "addcdiv", "tam")}
for _ in range(N):
    ea = torch.zeros_like(g).lerp_(g, 0.1); s["lerp"].add(oz(ea))
    es = torch.zeros_like(g).mul_(0.95).addcmul_(g, g, value=0.05); s["sq"].add(oz(es))
    d = (es.sqrt() / (1 - 0.95) ** 0.5).add_(1e-8); s["sqrt_div_eps"].add(oz(d))
    p = p0.clone().mul_(1 - lr * 0.1); s["mul_wd"].add(oz(p))
    p.addcdiv_(ea, d, value=-lr / 0.1); s["addcdiv"].add(oz(p)); s["tam"].add(oz(p))
print(json.dumps({k: sorted(v) for k, v in s.items()}))
