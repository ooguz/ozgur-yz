"""v3 sabit doğrulama: sonuclar/makale_kosulari/sabit_v2.py ile aynı yöntem, v3 pencere listeleriyle (veri-v3-tr6
manifest 55f97edb…: egitim_ici, son_tr, son_en, son_kod; her biri 256 token). Model bağlamı 2048 olabilir; ölçüm
v2 ile karşılaştırılabilsin diye 256 tokenlık pencerelerle yapılır (konum gömmelerinin ilk 256'sı kullanılır).
Model egit_gpu_v3.GPT ile kurulur (CPU'da SDPA math). Aşağısı sabit_v2.py'nin belgesidir.

v2 sabit doğrulama: yayımlanan pencere listeleriyle (veri-v2, kodla_v2.py bitir, 8e54741) ağırlık ölçümü.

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
sys.path[:0] = [O, os.path.join(O, "..", "..")]  # depoda egitim/v3/ altında; egit_gpu_v3.py kökte
from egit_gpu_v3 import GPT, agirlik_ozeti

BS, ISP = 16, 2
PENCERE = 256
BEKLENEN = {  # veri-v3-tr6 (manifest 55f97edb…) pencere listeleri
    "egitim_ici": ("val.bin", 512, "50bc394ffb78452a53e2f0eb445c7281308aa9d1b5eda26419ebdac2e8ca0055"),
    "son_tr": ("val_tr.bin", 8192, "4061cde043716424ef917c78350b3406f68e41be49a54ee64265ddb41201bc5b"),
    "son_en": ("val_en.bin", 8192, "3c358811a46aae99cabb8d40d95d284b1a55ed5fdabf04b715ea6072a17f81ad"),
    "son_kod": ("val_kod.bin", 8192, "706d59f26b3a410de315da82070832338929133ed3abfff6b403db33c5dbab7a"),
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
    ap.add_argument("--listeler", default="son_tr,son_en,son_kod,egitim_ici")
    ap.add_argument("--pencere-klasoru", help="pencereler_*.npy klasörü; verilmezse --veri")
    a = ap.parse_args()
    m = json.load(open(a.config))["model"]; ctx = PENCERE
    assert m["ctx"] >= PENCERE and m["vocab_size"] > 256
    man = json.load(open(os.path.join(a.veri, "manifest.json"), encoding="utf-8"))

    listeler = {}
    for ad in a.listeler.split(","):
        dosya, n, bek = BEKLENEN[ad]
        pk = a.pencere_klasoru or a.veri
        yol = os.path.join(pk, f"pencereler_{ad}.npy")
        s = sha(yol)
        assert s == bek and man["pencereler"][ad]["sha256"] == bek, f"{ad}: pencere sha256 {s} beklenen {bek}"
        bas = np.load(yol); assert bas.dtype == np.int64 and len(bas) == n, ad
        assert man["pencereler"][ad]["dosya"] == dosya and man["pencereler"][ad]["ctx"] == PENCERE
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
