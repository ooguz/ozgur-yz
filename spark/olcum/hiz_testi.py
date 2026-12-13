"""v2 boyut seçimi için Spark hız testi: 4 model boyutu, 200 adım, egit_gpu.py ile aynı ayarlar
(fp32, TF32 kapalı, SDPA math, deterministik, AdamW foreach=False). Veri gerekmez: rastgele token (vocab 16384).
Kullanım: cd /workspace/odak && venv/bin/python hiz_testi.py
"""
import json, time, torch
from egit_gpu import GPT, sabitle, CIHAZ

BOYUTLAR = [("L10d384", 10, 384, 6), ("L12d512", 12, 512, 8), ("L12d768", 12, 768, 12), ("L16d1024", 16, 1024, 16)]
V, CTX, BS, ADIM, ISINMA = 16384, 256, 16, 200, 20
sabitle(1234, 4)
g = torch.Generator().manual_seed(0)
sonuc = {}
for ad, L, d, h in BOYUTLAR:
    m = {"vocab_size": V, "ctx": CTX, "n_layer": L, "n_head": h, "d_model": d, "dropout": 0.0}
    model = GPT(m).to(CIHAZ)
    n = sum(p.numel() for p in model.parameters())
    karar = [p for p in model.parameters() if p.dim() >= 2]; diger = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": karar, "weight_decay": 0.1}, {"params": diger, "weight_decay": 0.0}],
                            lr=6e-4, betas=(0.9, 0.95), foreach=False, fused=False)
    torch.cuda.reset_peak_memory_stats()
    for s in range(ADIM):
        if s == ISINMA:
            torch.cuda.synchronize(); t0 = time.time()
        x = torch.randint(V, (BS, CTX), generator=g).to(CIHAZ); y = torch.randint(V, (BS, CTX), generator=g).to(CIHAZ)
        kayip = model(x, y)[1]
        opt.zero_grad(set_to_none=True); kayip.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, foreach=False)
        opt.step()
    torch.cuda.synchronize()
    sn = (time.time() - t0) / (ADIM - ISINMA); tok = BS * CTX / sn
    sonuc[ad] = {"parametre": n, "sn_adim": round(sn, 4), "token_sn": round(tok), "tflops_6ND": round(6 * n * tok / 1e12, 2),
                 "gun_1B_token": round(1e9 / tok / 86400, 2), "gun_3B_token": round(3e9 / tok / 86400, 2),
                 "gun_11_68B_token": round(11.68e9 / tok / 86400, 2), "gpu_tepe_GB": round(torch.cuda.max_memory_allocated() / 1e9, 1)}
    print(ad, json.dumps(sonuc[ad]), flush=True)
    del model, opt; torch.cuda.empty_cache()
json.dump(sonuc, open("hiz_testi.json", "w"), indent=1)
print("BITTI")
