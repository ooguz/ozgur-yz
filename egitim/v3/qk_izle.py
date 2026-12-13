"""Dikkat q/k izleme: bir ağırlık dosyasında (agirlik_*.pt ya da ckpt.pt) blok başına q ve k ağırlık normları, en büyük kafa
normları ve QK-norm açıksa q_ln/k_ln kazanç normları. Tek satır JSON yazar. Kullanım: python qk_izle.py <dosya.pt>"""
import json, sys, torch
c = torch.load(sys.argv[1], map_location="cpu", weights_only=False); s = c["model"]
L = sorted({int(k.split(".")[1]) for k in s if k.startswith("bloklar.")})
d = s["tok.weight"].shape[1]; h = None
out = {"dosya": sys.argv[1], "adim": c.get("adim"), "bloklar": {}}
for i in L:
    q, k, v = s[f"bloklar.{i}.qkv.weight"].float().split(d, 0)
    r = {"q": round(q.norm().item(), 2), "k": round(k.norm().item(), 2), "v": round(v.norm().item(), 2)}
    if f"bloklar.{i}.q_ln.weight" in s:
        qg, kg = s[f"bloklar.{i}.q_ln.weight"].float(), s[f"bloklar.{i}.k_ln.weight"].float()
        r["q_ln"], r["k_ln"] = round(qg.norm().item(), 3), round(kg.norm().item(), 3)
        h = d // qg.numel()
    hh = h or 16
    r["q_kafa_max"] = round(q.view(hh, -1).norm(dim=1).max().item(), 2); r["k_kafa_max"] = round(k.view(hh, -1).norm(dim=1).max().item(), 2)
    out["bloklar"][i] = r
print(json.dumps(out, ensure_ascii=False))
