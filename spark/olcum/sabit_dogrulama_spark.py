"""Spark v0 kontrol noktalarını Z240'ın sabit doğrulama kümesinde ölçer (yalnızca değerlendirme).

sonuclar/makale_kosulari/sabit_dogrulama.py (97692dd) ile aynı yöntem: tohum 20261025, 8192 pencere, ctx 256,
toplu iş 16, pencere başına ortalama CE (nat/bayt). Farklar: yollar Spark'a göre; ağırlıklar CPU'ya yüklenir;
ölçüm hem CPU'da (fp32, 2 iş parçacığı, Z240 ile aynı yol) hem GPU'da (TF32 kapalı, SDPA math) yapılır.
Kullanım: cd /workspace/odak && venv/bin/python sabit_dogrulama_spark.py
"""
import hashlib, json, os, statistics, sys
import numpy as np, torch
import torch.nn.functional as F

O = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, O)
import egit_gpu  # noqa: E402
from egit_gpu import GPT, agirlik_ozeti  # noqa: E402

TOHUM, N, BS, ISP = 20261025, 8192, 16, 2
BEK_PENCERE = "77c440cae6e863f9306cb72acc97b2dac354fa2f6812af284cc86353ec422cab"
BEK_VAL = "71ac6bb80865b67d4f2f70b66cef24878b9a72ccebbd93549e39b5df5f1bace3"
Z240_6 = (1.019912, 1.033948)
Z240_5 = (1.019432, 1.034905)
KOSULAR = {t: f"kosu_20k_{t}" for t in (1234, 1001, 1002, 1003, 1004, 1005)}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def olc(model, va, bas, ctx, cihaz):
    top = 0.0
    with torch.no_grad():
        for i in range(0, N, BS):
            b = bas[i:i + BS]
            x = torch.stack([torch.from_numpy(va[j:j + ctx].astype(np.int64)) for j in b]).to(cihaz)
            y = torch.stack([torch.from_numpy(va[j + 1:j + 1 + ctx].astype(np.int64)) for j in b]).to(cihaz)
            lo = model(x)[0]
            top += F.cross_entropy(lo.view(-1, lo.size(-1)), y.view(-1), reduction="sum").item()
    return top / (N * ctx)


def main():
    cfg = json.load(open(os.path.join(O, "config.json"))); m = cfg["model"]; ctx = m["ctx"]
    vyol = os.path.join(O, "veri/val.bin")
    va = np.memmap(vyol, dtype=np.uint8, mode="r")
    g = np.random.default_rng(TOHUM)
    bas = np.sort(g.choice(len(va) - ctx - 1, size=N, replace=False)).astype(np.int64)
    pyol = os.path.join(O, "pencereler_v0.npy"); np.save(pyol, bas)
    sonuc = {"pencere_tohumu": TOHUM, "pencere_sayisi": N, "ctx": ctx, "pencereler_sha256": sha(pyol),
             "pencereler_z240_ile_ayni": sha(pyol) == BEK_PENCERE, "val_bin_sha256": sha(vyol),
             "val_bin_z240_ile_ayni": sha(vyol) == BEK_VAL, "torch": torch.__version__, "numpy": np.__version__,
             "gpu": torch.cuda.get_device_name(0), "kosular": {}}
    print({k: v for k, v in sonuc.items() if k != "kosular"}, flush=True)
    egit_gpu.sabitle(0, ISP)  # TF32 kapalı, deterministik, MKL/ısıtma, 2 iş parçacığı
    for tohum, yol in KOSULAR.items():
        rapor = json.load(open(os.path.join(O, yol, "rapor.json")))
        sd = torch.load(os.path.join(O, yol, "ckpt.pt"), map_location="cpu", weights_only=False)["model"]
        model = GPT(m); model.load_state_dict(sd); model.eval()
        oz = agirlik_ozeti(model)
        cpu = olc(model, va, bas, ctx, torch.device("cpu"))
        gpu = olc(model.to("cuda"), va, bas, ctx, torch.device("cuda"))
        sonuc["kosular"][str(tohum)] = {"yol": yol, "agirlik_sha256": oz, "rapor_ile_ayni": oz == rapor["agirlik_sha256"],
                                        "eski_dogrulama": rapor["son_dogrulama_kaybi"], "sabit_cpu": cpu, "sabit_gpu": gpu}
        print(tohum, sonuc["kosular"][str(tohum)], flush=True)
    for ad, ts, z in (("6_tohum", ["1234", "1001", "1002", "1003", "1004", "1005"], Z240_6),
                      ("5_tohum", ["1001", "1002", "1003", "1004", "1005"], Z240_5)):
        for alan in ("sabit_cpu", "sabit_gpu"):
            v = [sonuc["kosular"][t][alan] for t in ts]; o = statistics.mean(v); s = statistics.stdev(v)
            sonuc[f"{ad}_{alan}"] = {"ortalama": o, "sigma": s, "z240_aralik": z,
                                     "hepsi_z240_araliginda": all(z[0] <= x <= z[1] for x in v)}
    json.dump(sonuc, open(os.path.join(O, "sabit_dogrulama_spark.json"), "w"), indent=2)
    for k, v in sonuc.items():
        if k.startswith(("6_", "5_")): print(k, v)
    print("BITTI")


if __name__ == "__main__":
    main()
