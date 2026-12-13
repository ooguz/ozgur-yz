# SPDX-License-Identifier: GPL-3.0-or-later
"""v0 kontrol noktalarını tohumdan bağımsız, sabit bir doğrulama penceresi kümesinde yeniden ölçer (yalnızca değerlendirme).

Kullanım: python sabit_dogrulama.py
- Pencere listesi: val.bin'den sabit tohum (20261025) ile seçilmiş N=8192 başlangıç, sıralı; pencereler_v0.npy, sha256 kaydedilir.
- Her kontrol noktasının ağırlık özeti, koşunun rapor.json'undaki agirlik_sha256 ile karşılaştırılır (son durum mu?).
- Kayıp: pencere başına ortalama çapraz entropi, nat/bayt; tüm pencerelerin ortalaması. Toplu iş 16, 2 iş parçacığı.
"""
import hashlib, json, os, statistics, sys
import numpy as np, torch
import torch.nn.functional as F

O = "/Users/ooguz/odak"
sys.path.insert(0, os.path.join(O, "ozgur-yapay-zeka"))
from egit import GPT, agirlik_ozeti  # noqa: E402

TOHUM, N, BS, ISP = 20261025, 8192, 16, 2
KOSULAR = {1234: "ozgur-yapay-zeka/kosu_m1", 1001: "ozgur-yapay-zeka/m1_tohum_1", 1002: "ozgur-yapay-zeka/m1_tohum_2", 1003: "ozgur-yapay-zeka/m1_tohum_3"}
M = os.path.join(O, "v0_veri", "sabit_m1"); os.makedirs(M, exist_ok=True)


def main():
    cfg = json.load(open(os.path.join(O, "ozgur-yapay-zeka/config.json"))); m = cfg["model"]; ctx = m["ctx"]
    va = np.memmap(os.path.join(O, "v0_veri/veri/val.bin"), dtype=np.uint8, mode="r")
    g = np.random.default_rng(TOHUM)
    bas = np.sort(g.choice(len(va) - ctx - 1, size=N, replace=False)).astype(np.int64)
    pyol = os.path.join(M, "pencereler_v0.npy"); np.save(pyol, bas)
    psha = hashlib.sha256(open(pyol, "rb").read()).hexdigest()
    torch.manual_seed(0); torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt()  # MKL ısıtma (v1.1)
    torch.set_num_threads(ISP)
    sonuc = {"pencere_tohumu": TOHUM, "pencere_sayisi": N, "ctx": ctx, "bayt": N * ctx, "pencereler_sha256": psha,
             "val_bin_sha256": hashlib.sha256(open(os.path.join(O, "v0_veri/veri/val.bin"), "rb").read()).hexdigest(),
             "is_parcacigi": ISP, "kosular": {}}
    for tohum, yol in KOSULAR.items():
        rapor = json.load(open(os.path.join(O, yol, "rapor.json")))
        model = GPT(m); model.load_state_dict(torch.load(os.path.join(O, yol, "ckpt.pt"), weights_only=False)["model"]); model.eval()
        oz = agirlik_ozeti(model)
        top = 0.0
        with torch.no_grad():
            for i in range(0, N, BS):
                b = bas[i:i + BS]
                x = torch.stack([torch.from_numpy(va[j:j + ctx].astype(np.int64)) for j in b])
                y = torch.stack([torch.from_numpy(va[j + 1:j + 1 + ctx].astype(np.int64)) for j in b])
                lo = model(x)[0]
                top += F.cross_entropy(lo.view(-1, lo.size(-1)), y.view(-1), reduction="sum").item()
        kayip = top / (N * ctx)
        sonuc["kosular"][str(tohum)] = {"yol": yol, "agirlik_sha256": oz, "rapor_ile_ayni": oz == rapor["agirlik_sha256"],
                                        "eski_dogrulama": rapor["son_dogrulama_kaybi"], "sabit_kume": kayip}
        print(tohum, sonuc["kosular"][str(tohum)], flush=True)
    for ad, ts in (("4_tohum", ["1234", "1001", "1002", "1003"]), ("3_tohum", ["1001", "1002", "1003"])):
        for alan in ("eski_dogrulama", "sabit_kume"):
            v = [sonuc["kosular"][t][alan] for t in ts]; o = statistics.mean(v); s = statistics.stdev(v)
            sonuc[f"{ad}_{alan}"] = {"ortalama": o, "sigma": s, "alt": o - 2 * s, "ust": o + 2 * s}
    json.dump(sonuc, open(os.path.join(M, "sabit_dogrulama.json"), "w"), indent=2)
    for k, v in sonuc.items():
        if k.endswith(("eski_dogrulama", "sabit_kume")): print(k, {a: round(b, 6) for a, b in v.items()})


if __name__ == "__main__":
    main()
