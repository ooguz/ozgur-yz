# SPDX-License-Identifier: GPL-3.0-or-later
"""v2 sabit doğrulama: yayımlanan pencere listeleriyle (veri-v2, kodla_v2.py bitir, 8e54741) ağırlık ölçümü.

sabit_dogrulama.py (b9503d5) ile aynı yöntem: ctx 256, toplu iş 16, x = va[j:j+ctx], y = va[j+1:j+1+ctx],
toplam CE (reduction="sum") / (N·ctx), nat/token. Fark: pencereler tohumdan yeniden üretilmez, veri
klasöründeki pencereler_*.npy yüklenir ve sha256'ları manifest.json'daki değerlerle karşılaştırılır.
Ölçüm CPU'da (fp32, 2 iş parçacığı, MKL ısıtması); Z240, M1 ve Spark aynı dosyayı çalıştırır.
--gpu verilirse aynı ölçüm CUDA'da da yapılır (TF32 kapalı; model zaten SDPA math kullanır).

Kullanım (depo kökünden):
  python sonuclar/makale_kosulari/sabit_v2.py --config config_v2_98m.json --veri veri-v2/veri_bpe \
      --agirlik 1234=kosu_v2_98m_1234/agirlik_80000.pt[,...] --cikti sabit_v2.json [--gpu] [--listeler son_tr,son_en]
Ağırlık dosyası ckpt.pt de olabilir; yalnız "model" anahtarı okunur.
"""
import argparse, hashlib, json, os, statistics, sys
import numpy as np
import torch
import torch.nn.functional as F

O = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [O, os.path.join(O, "..", "..")]  # depoda sonuclar/makale_kosulari/ altında; egit.py kökte
try:
    from egit import GPT, agirlik_ozeti  # depo kökü (Z240, M1)
except ImportError:
    from egit_gpu_v2 import GPT, agirlik_ozeti  # Spark

BS, ISP = 16, 2
BEKLENEN = {  # veri-v2 (4b7a782) pencere listeleri
    "egitim_ici": ("val.bin", 512, "53b7e2f7c57d9fbfc9476455bf5f2234515dc9170bb171985885e0a3142d8b17"),
    "son_tr": ("val_tr.bin", 8192, "2e1a90396261ba501b13d3c210f9155268ae8139b5eded5341a67badf2232e4f"),
    "son_en": ("val_en.bin", 8192, "45a2902eee862178a8685fc564ca2739762010ccd5e48ba7261d43f0c5e0f15c"),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def olc(model, va, bas, ctx, cihaz):
    top = 0.0
    with torch.no_grad():
        for i in range(0, len(bas), BS):
            b = bas[i:i + BS]
            x = torch.stack([torch.from_numpy(va[j:j + ctx].astype(np.int64)) for j in b]).to(cihaz)
            y = torch.stack([torch.from_numpy(va[j + 1:j + 1 + ctx].astype(np.int64)) for j in b]).to(cihaz)
            lo = model(x)[0]
            top += F.cross_entropy(lo.view(-1, lo.size(-1)), y.view(-1), reduction="sum").item()
    return top / (len(bas) * ctx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--veri", required=True)
    ap.add_argument("--agirlik", required=True, help="ad=yol,ad=yol,...")
    ap.add_argument("--cikti", required=True); ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--listeler", default="son_tr,son_en,egitim_ici")
    ap.add_argument("--pencere-klasoru", help="pencereler_*.npy klasörü; verilmezse --veri, orada yoksa veri-v2/sonuclar/v2_pencereler")
    a = ap.parse_args()
    m = json.load(open(a.config))["model"]; ctx = m["ctx"]
    assert ctx == 256 and m["vocab_size"] > 256
    man = json.load(open(os.path.join(a.veri, "manifest.json"), encoding="utf-8"))

    listeler = {}
    for ad in a.listeler.split(","):
        dosya, n, bek = BEKLENEN[ad]
        pk = a.pencere_klasoru or a.veri
        if not a.pencere_klasoru and not os.path.exists(os.path.join(pk, f"pencereler_{ad}.npy")):
            pk = os.path.join(a.veri, "..", "sonuclar", "v2_pencereler")  # veri-v2 arşivindeki yer
        yol = os.path.join(pk, f"pencereler_{ad}.npy")
        s = sha(yol)
        assert s == bek and man["pencereler"][ad]["sha256"] == bek, f"{ad}: pencere sha256 {s} beklenen {bek}"
        bas = np.load(yol); assert bas.dtype == np.int64 and len(bas) == n, ad
        assert man["pencereler"][ad]["dosya"] == dosya
        va = np.memmap(os.path.join(a.veri, dosya), dtype=np.uint16, mode="r")
        assert int(bas.max()) + ctx + 1 <= len(va), ad
        listeler[ad] = (va, bas, dosya)

    torch.manual_seed(0); torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt()  # MKL ısıtma
    torch.set_num_threads(ISP)
    if a.gpu:
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        torch.backends.cuda.matmul.allow_tf32 = False; torch.backends.cudnn.allow_tf32 = False
        torch.set_float32_matmul_precision("highest")

    sonuc = {"yontem": "toplam CE / (N*ctx), ctx 256, toplu iş 16, CPU fp32 2 iş parçacığı", "torch": torch.__version__,
             "numpy": np.__version__, "veri_manifest_sha256": sha(os.path.join(a.veri, "manifest.json")),
             "pencereler": {ad: {"dosya": d, "n": len(b), "sha256": BEKLENEN[ad][2]} for ad, (_, b, d) in listeler.items()},
             "agirliklar": {}}
    for parca in a.agirlik.split(","):
        ad, yol = parca.split("=", 1)
        c = torch.load(yol, map_location="cpu", weights_only=False)
        model = GPT(m); model.load_state_dict(c["model"]); model.eval()
        r = {"yol": yol, "adim": c.get("adim"), "agirlik_sha256": agirlik_ozeti(model)}
        for la, (va, bas, _) in listeler.items():
            r[la] = olc(model, va, bas, ctx, torch.device("cpu"))
        if "son_tr" in r and "son_en" in r:
            r["son_ortalama"] = (r["son_tr"] + r["son_en"]) / 2  # iki liste eşit token (8.192 × 256)
        if a.gpu:
            mg = model.to("cuda")
            for la, (va, bas, _) in listeler.items():
                r[la + "_gpu"] = olc(mg, va, bas, ctx, torch.device("cuda"))
        sonuc["agirliklar"][ad] = r
        print(ad, json.dumps(r), flush=True)
    if len(sonuc["agirliklar"]) >= 2:
        for la in list(listeler) + (["son_ortalama"] if "son_tr" in listeler and "son_en" in listeler else []):
            v = [r[la] for r in sonuc["agirliklar"].values()]
            o, s = statistics.mean(v), statistics.stdev(v)
            sonuc[f"ozet_{la}"] = {"ortalama": o, "sigma": s, "aralik_2sigma": [o - 2 * s, o + 2 * s]}
    json.dump(sonuc, open(a.cikti, "w"), indent=2, ensure_ascii=False)
    print("BITTI")


if __name__ == "__main__":
    main()
