# SPDX-License-Identifier: GPL-3.0-or-later
"""Kontrol noktalarını tohumdan bağımsız, sabit bir doğrulama penceresi kümesinde yeniden ölçer (yalnızca değerlendirme).

Kullanım (v0, Z240; seçeneksiz çağrı bununla aynıdır):
  python sabit_dogrulama.py --config ~/odak/egitim/config.json --val ~/odak/egitim/veri/val.bin \\
      --kosular 1234=~/odak/egitim/kosu1,1001=~/odak/egitim/tohum_1,... \\
      --pencere-cikti ~/odak/makale_kosulari/pencereler_v0.npy --cikti ~/odak/makale_kosulari/sabit_dogrulama.json
Kullanım (v1):
  python sabit_dogrulama.py --config config_v1.json --val ~/odak/veri_v1/veri_bpe16k/val.bin \\
      --kosular 1234=~/odak/kosu_v1/cikti --pencere-cikti pencereler_v1.npy --cikti sabit_dogrulama_v1.json

- Pencere listesi: val.bin'den sabit tohum (20261025) ile seçilmiş N=8192 başlangıç (yerine koymadan, sıralı, int64);
  --pencere-cikti'ye yazılır, sha256 kaydedilir. val.bin, config'te vocab_size > 256 ise uint16 (BPE), değilse uint8 okunur.
- --kosular: virgülle ayrılmış tohum=klasör çiftleri; her klasörde ckpt.pt ve rapor.json beklenir. Her kontrol noktasının
  ağırlık özeti rapor.json'daki agirlik_sha256 ile karşılaştırılır (son durum mu?).
- Kayıp: tüm pencerelerdeki tokenlar üzerinde ortalama çapraz entropi (nat/token; v0'da token = bayt).
  Toplu iş 16, 2 iş parçacığı. İki ya da daha çok koşu varsa ortalama, σ (n−1) ve ±2σ yazılır.
"""
import argparse, hashlib, json, os, statistics, sys
import numpy as np, torch
import torch.nn.functional as F

O = os.path.expanduser("~/odak")
sys.path.insert(0, os.path.join(O, "ozgur-yz"))
from egit import GPT, agirlik_ozeti  # noqa: E402

TOHUM, N, BS, ISP = 20261025, 8192, 16, 2
V0_KOSULAR = "1234=egitim/kosu1,1001=egitim/tohum_1,1002=egitim/tohum_2,1003=egitim/tohum_3," \
             "1004=makale_kosulari/a3_1004,1005=makale_kosulari/a3_1005"


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(O, "egitim/config.json"))
    ap.add_argument("--val", default=os.path.join(O, "egitim/veri/val.bin"))
    ap.add_argument("--kosular", default=V0_KOSULAR, help="tohum=klasör,... (göreli yollar ~/odak'a göre)")
    ap.add_argument("--pencere-cikti", default=os.path.join(O, "makale_kosulari/pencereler_v0.npy"))
    ap.add_argument("--cikti", default=os.path.join(O, "makale_kosulari/sabit_dogrulama.json"))
    a = ap.parse_args()
    cfg = json.load(open(a.config)); m = cfg["model"]; ctx = m["ctx"]
    dt = np.uint16 if m["vocab_size"] > 256 else np.uint8
    va = np.memmap(a.val, dtype=dt, mode="r")
    kosular = {}
    for p in a.kosular.split(","):
        t, y = p.split("=", 1)
        kosular[t] = y if os.path.isabs(os.path.expanduser(y)) else os.path.join(O, y)
    g = np.random.default_rng(TOHUM)
    bas = np.sort(g.choice(len(va) - ctx - 1, size=N, replace=False)).astype(np.int64)
    np.save(a.pencere_cikti, bas)
    torch.manual_seed(0); torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt()  # MKL ısıtma (v1.1)
    torch.set_num_threads(ISP)
    sonuc = {"pencere_tohumu": TOHUM, "pencere_sayisi": N, "ctx": ctx, "token": N * ctx, "veri_tipi": np.dtype(dt).name,
             "pencereler_sha256": sha256(a.pencere_cikti), "val_bin_sha256": sha256(a.val), "config_sha256": sha256(a.config),
             "is_parcacigi": ISP, "numpy": np.__version__, "torch": torch.__version__, "kosular": {}}
    for tohum, yol in kosular.items():
        yol = os.path.expanduser(yol)
        rapor = json.load(open(os.path.join(yol, "rapor.json")))
        model = GPT(m); model.load_state_dict(torch.load(os.path.join(yol, "ckpt.pt"), weights_only=False)["model"]); model.eval()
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
        sonuc["kosular"][tohum] = {"yol": os.path.relpath(yol, O), "agirlik_sha256": oz, "rapor_ile_ayni": oz == rapor["agirlik_sha256"],
                                   "eski_dogrulama": rapor["son_dogrulama_kaybi"], "sabit_kume": kayip}
        print(tohum, sonuc["kosular"][tohum], flush=True)
    ts = list(sonuc["kosular"])
    if a.kosular == V0_KOSULAR:  # v0: 6 ve 5 tohumlu (1234 hariç) kabul aralıkları
        gruplar = (("6_tohum", ts), ("5_tohum", [t for t in ts if t != "1234"]))
    else:
        gruplar = ((f"{len(ts)}_tohum", ts),) if len(ts) >= 2 else ()
    for ad, grup in gruplar:
        for alan in ("eski_dogrulama", "sabit_kume"):
            v = [sonuc["kosular"][t][alan] for t in grup]; o = statistics.mean(v); s = statistics.stdev(v)
            sonuc[f"{ad}_{alan}"] = {"ortalama": o, "sigma": s, "alt": o - 2 * s, "ust": o + 2 * s}
    json.dump(sonuc, open(a.cikti, "w"), indent=2)
    for k, v in sonuc.items():
        if k.endswith(("eski_dogrulama", "sabit_kume")): print(k, {x: round(y, 6) for x, y in v.items()})


if __name__ == "__main__":
    main()
