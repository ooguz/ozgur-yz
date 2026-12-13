# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT pilotunu tek komutla koşar (Colab L4/A100). Hiçbir paket kurmaz (torch ve numpy yeter).

  GH_TOKEN ortam değişkeninde (komut satırında değil; yazdırılmaz, alt süreçlere geçirilmez):
    python egitim/sft/colab_pilot.py --is /content/is --cikti /content/drive/MyDrive/ozgur_sft [--agirlik-sakla]
  jetonsuz, dosyalar elle konmuşsa:
    python egitim/sft/colab_pilot.py --is /content/is --cikti CIKTI --yerel KLASOR     (KLASOR: agirlik_son.pt ve kümenin arşivi)
Adımlar: indir + sha256 -> kısa koşu x2 (bit aynı değilse durur) -> tam koşu -> 36 istem -> yan yana markdown + sonuc.json -> --cikti'ye kopya.
--kume v03b (varsayılan; sft-veri-v03) ya da v02. Her iki istem kümesi (36 + 36) de koşulur. Yeniden çalıştırılınca biten adımlar atlanır, yarım koşu ckpt.pt'den --devam ile sürer. VM ölürse kayıp olmasın istenirse --is Drive'da olmalı
(ckpt.pt 2,6 GB, 169 adımda bir yazılır); normalde koşu kısa olduğundan yerel disk yeter.
Sınama için: --config, --cihaz cpu, --kisa-adim, --beklenen-agirlik/--beklenen-veri (boş = denetleme), --uretim-config, --n."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tarfile, time, urllib.request

KOK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
API = "https://api.github.com/repos/ooguz/ozgur-yapay-zeka"
SURUMLER = {"agirlik_son.pt": ("v3-218m-1234", "eb3f91913aedffa72dc1d39b590d6a0cdf56bc0af53749f99350df136c31460b"),
            "sft-veri-v02.tar.gz": ("sft-veri-v02", "b4f1934520fb9070529733c526e313f06c8a8ef321d9de059c47ba17a9f633fc"),
            "sft-veri-v03.tar.gz": ("sft-veri-v03", "6a10cf802c954766cb3cb932b53966c9dfa7d6072372a4ad9e31c384883e10be")}
KUMELER = {"v02": ("sft-veri-v02.tar.gz", "karisim_v02", "egitim/sft/config_pilot2_gpu.json"), "v03b": ("sft-veri-v03.tar.gz", "karisim_v03b", "egitim/sft/config_pilot3b_gpu.json")}
ISTEM_KUMELERI = {"istemler_pilot": ("", "sonuclar/sft_pilot/pilot1/taban_1234.jsonl"), "istemler_pilot2": ("2", "sonuclar/sft_pilot/pilot1/taban2_1234.jsonl")}
BEKLENEN_TORCH = "2.14.1"


def ozet(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def istek(url, kabul):
    r = urllib.request.Request(url, headers={"Accept": kabul, "User-Agent": "ozgur-sft-pilot", "X-GitHub-Api-Version": "2022-11-28"})
    r.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])  # yönlendirilen depolama adresine gönderilmez
    return urllib.request.urlopen(r)


def indir(ad, hedef):
    etiket = SURUMLER[ad][0]
    with istek(f"{API}/releases/tags/{etiket}", "application/vnd.github+json") as r: varlik = next(x for x in json.load(r)["assets"] if x["name"] == ad)
    with istek(varlik["url"], "application/octet-stream") as r, open(hedef + ".tmp", "wb") as o: shutil.copyfileobj(r, o, 1 << 20)
    os.replace(hedef + ".tmp", hedef)


def kos(*a):
    ort = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    p = subprocess.Popen([sys.executable, "-u", *a], cwd=KOK, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=ort)
    for l in p.stdout: print(l, end="", flush=True)
    if p.wait(): sys.exit(f"HATA: {a[0]} çıkış {p.returncode}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--is", dest="isk", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--yerel")
    ap.add_argument("--agirlik-sakla", action="store_true"); ap.add_argument("--kume", default="v03b", choices=sorted(KUMELER)); ap.add_argument("--config")
    ap.add_argument("--cihaz", default="cuda", choices=["cuda", "cpu"]); ap.add_argument("--kisa-adim", type=int, default=10)
    ap.add_argument("--uretim-config", default="egitim/v3/config_v3_218m.json"); ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--beklenen-agirlik", default=SURUMLER["agirlik_son.pt"][1]); ap.add_argument("--beklenen-veri")
    a = ap.parse_args(); arsiv, karad, vconf = KUMELER[a.kume]; a.config = a.config or vconf
    if a.beklenen_veri is None: a.beklenen_veri = SURUMLER[arsiv][1]
    import torch
    a.isk, a.cikti = os.path.abspath(a.isk), os.path.abspath(a.cikti); os.makedirs(a.isk, exist_ok=True); os.makedirs(a.cikti, exist_ok=True)
    if a.cihaz == "cuda":
        ad = torch.cuda.get_device_name(0); print("GPU:", ad, "torch", torch.__version__, "cuda", torch.version.cuda)
        if not torch.cuda.is_bf16_supported(including_emulation=False): sys.exit("bf16 donanım desteği yok (T4 olabilir): L4 ya da A100 seç")
    if torch.__version__.split("+")[0] != BEKLENEN_TORCH:
        print(f"UYARI: torch {torch.__version__}; Spark {BEKLENEN_TORCH}. Sonuç kendi içinde tekrarlanabilir, Spark'la bit aynı olmayabilir.")
    for ad, bek in (("agirlik_son.pt", a.beklenen_agirlik), (arsiv, a.beklenen_veri)):
        p = os.path.join(a.isk, ad)
        if not os.path.exists(p):
            if a.yerel: shutil.copy(os.path.join(a.yerel, ad), p)
            else:
                if not os.environ.get("GH_TOKEN"): sys.exit("GH_TOKEN ortam değişkeni yok (ya da --yerel ver)")
                indir(ad, p)
        s = ozet(p)
        if bek and s != bek: sys.exit(f"{ad}: sha256 {s} beklenen {bek}")
        print(f"{ad} {os.path.getsize(p)} bayt sha256 {s} {'TUTTU' if bek else '(denetlenmedi)'}")
    ver = os.path.join(a.isk, "veri")
    if not os.path.isdir(ver):
        with tarfile.open(os.path.join(a.isk, arsiv)) as t: t.extractall(ver + ".tmp", filter="data")
        os.replace(ver + ".tmp", ver)
    bpe_veri, karisim = os.path.join(ver, f"sft_uretim/{karad}_bpe"), os.path.join(ver, f"sft_uretim/{karad}")
    K = os.path.join(a.isk, "kosu")
    E = ["egit_sft.py", "--config", a.config, "--veri", bpe_veri, "--baslangic", os.path.join(a.isk, "agirlik_son.pt"), "--cihaz", a.cihaz]
    E += ["--bf16", "--sdpa", "flash"] if a.cihaz == "cuda" else ["--sdpa", "math"]
    kisa = [os.path.join(a.isk, f"kisa_{k}") for k in "ab"]
    if not os.path.exists(os.path.join(a.isk, "kisa_tamam")):
        for d in kisa: kos(*E, "--cikti", d, "--dur-adim", str(a.kisa_adim), "--adim-ozeti")
        if open(kisa[0] + "/log.jsonl").read() != open(kisa[1] + "/log.jsonl").read(): sys.exit("KISA_FARKLI: iki kısa koşu bit düzeyinde aynı değil, durdum")
        open(os.path.join(a.isk, "kisa_tamam"), "w").close()
    print("KISA_AYNI", flush=True)
    sure_yolu = os.path.join(a.isk, "sure.json")
    if not os.path.exists(K + "/rapor.json"):
        devam = os.path.exists(K + "/ckpt.pt"); t0 = time.time()
        kos(*E, "--cikti", K, *(["--devam", K + "/ckpt.pt"] if devam else []))
        json.dump({"sn": round(time.time() - t0, 1), "kesintisiz": not devam}, open(sure_yolu, "w"))
    n_devir = json.load(open(os.path.join(KOK, a.config)))["train"]["epochs"]; W = f"{K}/agirlik_devir{n_devir}.pt"
    for modul, (ek, taban) in ISTEM_KUMELERI.items():
        cev = f"{K}/sft_cevaplar{ek}.jsonl"
        if not os.path.exists(cev + ".tamam"):
            ort = os.environ.get("CUDA_VISIBLE_DEVICES"); os.environ["CUDA_VISIBLE_DEVICES"] = ""  # temel modelle aynı: CPU, fp32, açgözlü
            kos("egitim/sft/pilot_uret.py", "--config", a.uretim_config, "--ckpt", W, "--bpe", "bpe16k_v3_tr6", "--bicim", "sohbet",
                "--karisim", karisim, "--cikti", cev, "--n", str(a.n), "--istemler", modul)
            os.environ.pop("CUDA_VISIBLE_DEVICES") if ort is None else os.environ.__setitem__("CUDA_VISIBLE_DEVICES", ort)
            open(cev + ".tamam", "w").close()
        kos("egitim/sft/karsilastir.py", taban, cev, K, f"{K}/karsilastirma{ek}.md")
    r = json.load(open(K + "/rapor.json")); L = [json.loads(l) for l in open(K + "/log.jsonl")]; man = json.load(open(bpe_veri + "/manifest.json"))
    sure = json.load(open(sure_yolu)) if os.path.exists(sure_yolu) else {}
    tok = man["bolumler"]["egitim"]["token"] * n_devir
    json.dump({"gpu": r["ortam"]["gpu"], "torch": r["ortam"]["torch"], "cuda": r["ortam"]["cuda"], "torch_beklenen": BEKLENEN_TORCH,
               "baslangic_agirlik_sha256": r["baslangic_agirlik_sha256"], "agirlik_sha256": r["agirlik_sha256"], "agirlik_dosyasi_sha256": ozet(W),
               "sure": sure, "token_sn_yaklasik": round(tok / sure["sn"]) if sure.get("kesintisiz") else None, "adim": r["toplam_adim"],
               "dogrulama_kaybi": {str(x["adim"] + 1): x["dogrulama_kaybi"] for x in L if "dogrulama_kaybi" in x}, "kisa_kosu": "bit aynı",
               "veri_manifest_sha256": r["veri_manifest_sha256"], "kume": a.kume, "kod_sha256": r["kod_sha256"]},
              open(K + "/sonuc.json", "w"), indent=2, ensure_ascii=False)
    print(open(K + "/sonuc.json").read())
    liste = [(K + "/" + f, f) for f in ("log.jsonl", "rapor.json", "sonuc.json", "sft_cevaplar.jsonl", "karsilastirma.md", "sft_cevaplar2.jsonl", "karsilastirma2.md")]
    liste += [(d + "/log.jsonl", os.path.basename(d) + "_log.jsonl") for d in kisa]
    if a.agirlik_sakla: liste.append((W, "sft_pilot_agirlik.pt"))
    for k, h in liste:
        shutil.copy(k, os.path.join(a.cikti, h)); assert ozet(k) == ozet(os.path.join(a.cikti, h)), h
    print("COLAB_PILOT_BITTI", a.cikti, [h for _, h in liste])


if __name__ == "__main__":
    main()
