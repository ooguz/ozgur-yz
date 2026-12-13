"""Spark v1 kontrol noktalarını v1 sabit doğrulama kümesinde ölçer (yalnızca değerlendirme).

Z240 yöntemi (sabit_dogrulama.py b9503d5): kodlanmış v1 val.bin, tohum 20261025, 8192 pencere × 256 token,
pencereler = sort(default_rng(20261025).choice(len(val) - 257, 8192, replace=False)), toplu iş 16,
kayıp = toplam çapraz entropi / (8192·256). pencereler_v1.npy sha256 1e40fdeb… olmalı.
Z240 tohum 1234: 3.3837748668156564. Ölçüm CPU (fp32, 4 iş parçacığı) ve GPU'da (TF32 kapalı, SDPA math).
Kullanım: cd /workspace/odak && venv/bin/python sabit_v1_spark.py kosu_v1_1234 [kosu_v1_1001 ...]
"""
import hashlib, json, os, statistics, sys
import numpy as np, torch
import torch.nn.functional as F

O = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, O)
import egit_gpu_v1 as eg  # noqa: E402

N, BS, CTX = 8192, 16, 256
BEK_PENCERE = "1e40fdeb0ab8bd2d8f697f5f311909ea669bff4e95a5eb9441843e5462d816ae"
Z240_1234 = 3.3837748668156564


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def olc(model, va, bas, cihaz):
    top = 0.0
    with torch.no_grad():
        for i in range(0, N, BS):
            b = bas[i:i + BS]
            x = torch.stack([torch.from_numpy(va[j:j + CTX].astype(np.int64)) for j in b]).to(cihaz)
            y = torch.stack([torch.from_numpy(va[j + 1:j + 1 + CTX].astype(np.int64)) for j in b]).to(cihaz)
            lo = model(x)[0]
            top += F.cross_entropy(lo.view(-1, lo.size(-1)), y.view(-1), reduction="sum").item()
    return top / (N * CTX)


def main():
    cfg = json.load(open(os.path.join(O, "v1depo/config_v1.json"))); m = cfg["model"]
    vyol = os.path.join(O, "veri_v1/veri_bpe16k/val.bin")
    va = np.memmap(vyol, dtype=np.uint16, mode="r")
    bas = np.sort(np.random.default_rng(20261025).choice(len(va) - CTX - 1, size=N, replace=False)).astype(np.int64)
    pyol = os.path.join(O, "pencereler_v1.npy"); np.save(pyol, bas)
    sonuc = {"pencereler_sha256": sha(pyol), "pencereler_z240_ile_ayni": sha(pyol) == BEK_PENCERE,
             "val_bin_sha256": sha(vyol), "z240_1234": Z240_1234, "kosular": {}}
    print({k: v for k, v in sonuc.items() if k != "kosular"}, flush=True)
    eg.sabitle(0, 4)
    for yol in sys.argv[1:]:
        rapor = json.load(open(os.path.join(O, yol, "rapor.json")))
        sd = torch.load(os.path.join(O, yol, "ckpt.pt"), map_location="cpu", weights_only=False)["model"]
        model = eg.GPT(m); model.load_state_dict(sd); model.eval()
        oz = eg.agirlik_ozeti(model)
        cpu = olc(model, va, bas, torch.device("cpu"))
        gpu = olc(model.to("cuda"), va, bas, torch.device("cuda"))
        sonuc["kosular"][yol] = {"agirlik_sha256": oz, "rapor_ile_ayni": oz == rapor["agirlik_sha256"],
                                 "eski_dogrulama": rapor["son_dogrulama_kaybi"], "sabit_cpu": cpu, "sabit_gpu": gpu,
                                 "z240_1234_fark_yuzde": 100 * (cpu - Z240_1234) / Z240_1234}
        print(yol, sonuc["kosular"][yol], flush=True)
    v = [k["sabit_cpu"] for k in sonuc["kosular"].values()]
    if len(v) > 1:
        sonuc["ozet_cpu"] = {"ortalama": statistics.mean(v), "sigma": statistics.stdev(v)}
    json.dump(sonuc, open(os.path.join(O, "sabit_v1_spark.json"), "w"), indent=2)
    print("BITTI")


if __name__ == "__main__":
    main()
