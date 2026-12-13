# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı SFT'sini tek komutla koşar (Colab L4/A100). Hiçbir paket kurmaz (torch ve numpy yeter).

  GH_TOKEN ortam değişkeninde (yazdırılmaz, alt süreçlere geçirilmez):
    python sunum_modeli/planlayici/colab_planlayici.py --is /content/is --cikti /content/drive/MyDrive/ozgur_planlayici [--agirlik-sakla]
  jetonsuz, dosyalar elle konmuşsa: --yerel KLASOR (agirlik_son.pt ve planlayici-veri-v1.tar.gz)
Adımlar: indir + sha256 -> kısa koşu x2 (bit aynı değilse durur) -> tam koşu (2 devir) -> test 398 açgözlü üretim (x2'nin ilk 20'si
karşılaştırılır) -> ölçüm -> sonuc.json + örnekler -> --cikti'ye kopya. Yeniden çalıştırılınca biten adımlar atlanır.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tarfile, time, urllib.request

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(os.path.join(BURASI, "..", ".."))
API = "https://api.github.com/repos/ooguz/ozgur-yapay-zeka"
SURUMLER = {"agirlik_son.pt": ("v3-218m-1234", "eb3f91913aedffa72dc1d39b590d6a0cdf56bc0af53749f99350df136c31460b"),
            "planlayici-veri-v1.tar.gz": ("planlayici-veri-v1", "aa2c3b0fb81e766f0dda74a9cfff49a080acc95296cb9fa4fd17a33e74729678"),
            "planlayici-veri-v2.tar.gz": ("planlayici-veri-v2", "10e375f88bef21d71ce64602e570405c522783db5f9480af0146c212f95a5559")}
CONFIG = "sunum_modeli/planlayici/config_planlayici.json"
BPE_SHA = "e9ddd10d56bd83c828095b93a636a2d12dfbdd6bd2aea64cfe26970e1cefdc55"   # merges.txt


def ozet(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def istek(url, kabul):
    r = urllib.request.Request(url, headers={"Accept": kabul, "User-Agent": "ozgur-planlayici", "X-GitHub-Api-Version": "2022-11-28"})
    r.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    return urllib.request.urlopen(r)


def indir(ad, hedef):
    etiket = SURUMLER[ad][0]
    with istek(f"{API}/releases/tags/{etiket}", "application/vnd.github+json") as r:
        varlik = next(x for x in json.load(r)["assets"] if x["name"] == ad)
    with istek(varlik["url"], "application/octet-stream") as r, open(hedef + ".tmp", "wb") as o:
        shutil.copyfileobj(r, o, 1 << 20)
    os.replace(hedef + ".tmp", hedef)


def kos(*a):
    ort = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    p = subprocess.Popen([sys.executable, "-u", *a], cwd=KOK, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=ort)
    for l in p.stdout:
        print(l, end="", flush=True)
    if p.wait():
        sys.exit(f"HATA: {a[0]} çıkış {p.returncode}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--is", dest="isk", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--yerel")
    ap.add_argument("--agirlik-sakla", action="store_true"); ap.add_argument("--kisa-adim", type=int, default=10)
    ap.add_argument("--cihaz", default="cuda", choices=["cuda", "cpu"]); ap.add_argument("--config", default=CONFIG)
    ap.add_argument("--veri-adi", default="planlayici-veri-v1", help="planlayici-veri-v1 | planlayici-veri-v2")
    ap.add_argument("--veri-sha", default=None, help="varsayılan: SURUMLER'deki")
    ap.add_argument("--beklenen-agirlik", default=SURUMLER["agirlik_son.pt"][1], help="sınama için; boş = denetleme")
    ap.add_argument("--uretim-config", default=None, help="varsayılan: --config"); ap.add_argument("--azami", type=int, default=800)
    a = ap.parse_args()
    a.uretim_config = a.uretim_config or a.config
    TAR = a.veri_adi + ".tar.gz"
    a.veri_sha = a.veri_sha if a.veri_sha is not None else SURUMLER[TAR][1]
    import torch
    a.isk, a.cikti = os.path.abspath(a.isk), os.path.abspath(a.cikti)
    os.makedirs(a.isk, exist_ok=True); os.makedirs(a.cikti, exist_ok=True)
    if a.cihaz == "cuda":
        print("GPU:", torch.cuda.get_device_name(0), "torch", torch.__version__, "cuda", torch.version.cuda)
        if not torch.cuda.is_bf16_supported(including_emulation=False):
            sys.exit("bf16 donanım desteği yok (T4 olabilir): L4 ya da A100 seç")
    bekl = {"agirlik_son.pt": a.beklenen_agirlik, TAR: a.veri_sha}
    for ad, bek in bekl.items():
        p = os.path.join(a.isk, ad)
        if not os.path.exists(p):
            if a.yerel:
                shutil.copy(os.path.join(a.yerel, ad), p)
            else:
                if not os.environ.get("GH_TOKEN"):
                    sys.exit("GH_TOKEN ortam değişkeni yok (ya da --yerel ver)")
                indir(ad, p)
        s = ozet(p)
        if bek and s != bek:
            sys.exit(f"{ad}: sha256 {s} beklenen {bek}")
        print(f"{ad} {os.path.getsize(p)} bayt sha256 {s} {'TUTTU' if bek else '(denetlenmedi)'}")
    ver = os.path.join(a.isk, "veri")
    if not os.path.isdir(ver):
        with tarfile.open(os.path.join(a.isk, TAR)) as t:
            t.extractall(ver + ".tmp", filter="data")
        os.replace(ver + ".tmp", ver)
    kok_veri = os.path.join(ver, a.veri_adi)
    bpe_veri, test = os.path.join(kok_veri, "bpe"), os.path.join(kok_veri, "veri", "test.jsonl")
    bpe_klasor = os.path.join(kok_veri, "bpe16k_v3_tr6")
    if ozet(os.path.join(bpe_klasor, "merges.txt")) != BPE_SHA:
        sys.exit("BPE merges.txt sha256 tutmuyor")

    K = os.path.join(a.isk, "kosu")
    E = ["egit_sft.py", "--config", a.config, "--veri", bpe_veri, "--baslangic", os.path.join(a.isk, "agirlik_son.pt"), "--cihaz", a.cihaz]
    E += ["--bf16", "--sdpa", "flash"] if a.cihaz == "cuda" else ["--sdpa", "math"]
    kisa = [os.path.join(a.isk, f"kisa_{k}") for k in "ab"]
    if not os.path.exists(os.path.join(a.isk, "kisa_tamam")):
        for d in kisa:
            kos(*E, "--cikti", d, "--dur-adim", str(a.kisa_adim), "--adim-ozeti")
        if open(kisa[0] + "/log.jsonl").read() != open(kisa[1] + "/log.jsonl").read():
            sys.exit("KISA_FARKLI: iki kısa koşu bit düzeyinde aynı değil, durdum")
        open(os.path.join(a.isk, "kisa_tamam"), "w").close()
    print("KISA_AYNI", flush=True)

    sure_yolu = os.path.join(a.isk, "sure.json")
    if not os.path.exists(K + "/rapor.json"):
        devam = os.path.exists(K + "/ckpt.pt"); t0 = time.time()
        kos(*E, "--cikti", K, *(["--devam", K + "/ckpt.pt"] if devam else []))
        json.dump({"sn": round(time.time() - t0, 1), "kesintisiz": not devam}, open(sure_yolu, "w"))
    n_devir = json.load(open(os.path.join(KOK, a.config)))["train"]["epochs"]
    W = f"{K}/agirlik_devir{n_devir}.pt"

    # Test üretimi: GPU, bf16 + flash (eğitimle aynı yol). İlk 20 örnek ikinci kez üretilip bayt bayt karşılaştırılır.
    U = ["sunum_modeli/planlayici/planlayici_uret.py", "--config", a.uretim_config, "--ckpt", W, "--cihaz", a.cihaz, "--azami", str(a.azami), "--bpe", bpe_klasor]
    U += ["--bf16", "--sdpa", "flash"] if a.cihaz == "cuda" else []
    tahmin = f"{K}/tahmin_test.jsonl"
    if not os.path.exists(tahmin + ".tamam"):
        t0 = time.time(); kos(*U, "--girdi", test, "--cikti", tahmin)
        json.dump({"sn": round(time.time() - t0, 1)}, open(tahmin + ".sure", "w")); open(tahmin + ".tamam", "w").close()
    ilk20 = f"{K}/test_ilk20.jsonl"
    if not os.path.exists(ilk20):
        with open(test, encoding="utf-8") as f, open(ilk20, "w", encoding="utf-8") as o:
            for _, l in zip(range(20), f):
                o.write(l)
    tekrar = f"{K}/tahmin_ilk20_tekrar.jsonl"
    if not os.path.exists(tekrar + ".tamam"):
        if os.path.exists(tekrar):
            os.remove(tekrar)
        kos(*U, "--girdi", ilk20, "--cikti", tekrar); open(tekrar + ".tamam", "w").close()
    A = [l for l in open(tahmin, encoding="utf-8")][:20]; B = open(tekrar, encoding="utf-8").readlines()
    uretim_ayni = A == B
    # v2 paketinde v1 test kümesi de var (karşılaştırma için): aynı modelle üretilip ölçülür, kapıya girmez.
    test_v1 = os.path.join(kok_veri, "veri", "test_v1.jsonl")
    tahmin_v1 = f"{K}/tahmin_test_v1.jsonl"
    if os.path.exists(test_v1) and not os.path.exists(tahmin_v1 + ".tamam"):
        if os.path.exists(tahmin_v1):
            os.remove(tahmin_v1)
        kos(*U, "--girdi", test_v1, "--cikti", tahmin_v1); open(tahmin_v1 + ".tamam", "w").close()

    sys.path.insert(0, BURASI)
    import planlayici_olc as O
    T = [json.loads(l) for l in open(test, encoding="utf-8")]
    P = {d["id"]: d for d in map(json.loads, open(tahmin, encoding="utf-8"))}
    olcum = O.ozetle([O.olc(o, P[o["id"]]["cikti"]) for o in T])
    olcum["bitti"] = round(100 * sum(P[o["id"]]["bitti"] for o in T) / len(T), 2)
    kapi = {"ayrisir": 98, "kaynakta": 95, "slayt": 90}
    gecti = all(olcum.get(k, 0) >= v for k, v in kapi.items())
    olcum_v1 = None
    if os.path.exists(test_v1):
        T1 = [json.loads(l) for l in open(test_v1, encoding="utf-8")]
        P1 = {d["id"]: d for d in map(json.loads, open(tahmin_v1, encoding="utf-8"))}
        olcum_v1 = O.ozetle([O.olc(o, P1[o["id"]]["cikti"]) for o in T1])
        olcum_v1["bitti"] = round(100 * sum(P1[o["id"]]["bitti"] for o in T1) / len(T1), 2)
        olcum_v1 = {"ornek": len(T1), **olcum_v1}

    r = json.load(open(K + "/rapor.json")); L = [json.loads(l) for l in open(K + "/log.jsonl")]
    man = json.load(open(bpe_veri + "/manifest.json")); sure = json.load(open(sure_yolu)) if os.path.exists(sure_yolu) else {}
    tok = man["bolumler"]["egitim"]["token"] * n_devir
    sonuc = {"gpu": r["ortam"]["gpu"], "torch": r["ortam"]["torch"], "cuda": r["ortam"]["cuda"],
             "baslangic_agirlik_sha256": r["baslangic_agirlik_sha256"], "agirlik_sha256": r["agirlik_sha256"], "agirlik_dosyasi_sha256": ozet(W),
             "sure": sure, "token_sn_yaklasik": round(tok / sure["sn"]) if sure.get("kesintisiz") else None, "adim": r["toplam_adim"],
             "dogrulama_kaybi": {str(x["adim"] + 1): x["dogrulama_kaybi"] for x in L if "dogrulama_kaybi" in x}, "kisa_kosu": "bit aynı",
             "veri_manifest_sha256": r["veri_manifest_sha256"], "kod_sha256": r["kod_sha256"],
             "veri": a.veri_adi, "test": {"ornek": len(T), **olcum}, "test_v1": olcum_v1, "kapi": kapi, "kapi_gecti": gecti, "uretim_ilk20_x2_ayni": uretim_ayni,
             "uretim_sure": json.load(open(tahmin + ".sure")), "tahmin_sha256": ozet(tahmin)}
    json.dump(sonuc, open(K + "/sonuc.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(sonuc, indent=2, ensure_ascii=False))

    # İnsan gözüyle bakmak için ilk 12 test örneği: istek, referans, model.
    with open(K + "/ornekler.md", "w", encoding="utf-8") as f:
        for o in T[:12]:
            f.write(f"## {o['id']}\n\n**İstek:** {o['istek']}\n\n| Referans | Model |\n|---|---|\n")
            ra, ma = o["hedef"].rstrip("\n").split("\n"), P[o["id"]]["cikti"].rstrip("\n").split("\n")
            for i in range(max(len(ra), len(ma))):
                h = lambda x: x.replace("|", "/") if x else ""
                f.write(f"| {h(ra[i] if i < len(ra) else '')} | {h(ma[i] if i < len(ma) else '')} |\n")
            f.write("\n")
    liste = [(K + "/" + x, x) for x in ("log.jsonl", "rapor.json", "sonuc.json", "tahmin_test.jsonl", "tahmin_ilk20_tekrar.jsonl", "ornekler.md")]
    if olcum_v1 is not None:
        liste.append((tahmin_v1, "tahmin_test_v1.jsonl"))
    liste += [(d + "/log.jsonl", os.path.basename(d) + "_log.jsonl") for d in kisa]
    if a.agirlik_sakla:
        liste.append((W, "planlayici_agirlik.pt"))
    for k, h in liste:
        shutil.copy(k, os.path.join(a.cikti, h)); assert ozet(k) == ozet(os.path.join(a.cikti, h)), h
    print("PLANLAYICI_BITTI", "KAPI_GECTI" if gecti else "KAPI_GECMEDI", a.cikti, [h for _, h in liste])


if __name__ == "__main__":
    main()
