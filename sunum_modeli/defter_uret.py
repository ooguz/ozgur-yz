# SPDX-License-Identifier: GPL-3.0-or-later
"""sunum_sft_colab.ipynb defterini bu klasördeki betiklerden üretir. Kullanım: python3 defter_uret.py

Betikler deftere gömülür ve sha256'ları denetlenir. Veri: özel ön sürüm sunum-v4 (tek dosya, sha256 aşağıda).
v1 defteri: git a3a6218 (sunum_sft_colab.ipynb); v2: git a9e718c (sunum_sft_colab_v2.ipynb);
v3: git 5b34be9 (sunum_sft_colab_v3.ipynb);
v4 çıktısı sunum_sft_colab_v4.ipynb, Drive klasörü ozgur_yz_sunum_v4.
Başlangıç ağırlığı: Drive'daki ana kod modeli kontrol noktası (ozgur_yz_kod_ana/kosu_ana_1234/ckpt.pt, ağırlık özeti fc5b02ab…).
"""
import hashlib, json, os

O = os.path.dirname(os.path.abspath(__file__))
DOSYALAR = ["egit_sft_kod.py", "sunum_uret.py", "sft_kodla.py", "anahat.py", "derle_denetle.py", "kod_model.py",
            "bpe_kod.py", "gguf_qwen3.py", "config_sunum_sft.json", "test_v4.jsonl", "ornek.md"]
METIN = {d: open(os.path.join(O, d), encoding="utf-8").read() for d in DOSYALAR}
OZET = {d: hashlib.sha256(m.encode("utf-8")).hexdigest() for d, m in METIN.items()}
PAKET = json.load(open(os.path.join(O, "paket_ozet.json")))
h = []
def md(m): h.append({"cell_type": "markdown", "metadata": {}, "source": m.strip("\n")})
def kod(k): h.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": k.strip("\n")})

md(f"""
# Özgür Yapay Zeka: sunum modeli v4 (ana hat → Beamer), Colab

Ana kod modeli (235M, `fc5b02ab…`) sunum ana hatlarından Beamer üretmek için ince ayarlanır. Odak 2026 sahne demosu için.

- Veri: gizli depodaki `sunum-v4` ön sürümü ({f"{PAKET['egitim_ornek']:,}".replace(',', '.')} örnek, {f"{PAKET['egitim_token'] / 1e6:.1f}".replace('.', ',')}M token; Vikipedi/Vikikitap/Wikibooks, CC BY-SA 4.0, YZ yazımı metin yok). v3'e göre: tablo sütun tanımı boşluklu (`{{r l l}}`; v3'te BPE harfleri birleştirdiği için model sütun düşürüyordu); uzun sunumlarda içindekiler slaydı betikte ekleniyor.
- Eğitim: 2 devir, {f"{PAKET['adim']:,}".replace(',', '.')} adım, adım başına 32 örnek, LR 5e-5 → 5e-6, bf16. Önce 20 adımlık ×2 tekrar ve sürdürme denetimi.
- Ölçüm: 381 ayrılmış ana hat (`test_v4` = test_v3, v4 yazıcısının çıktılarıyla: test_v2'nin 300'ü + 40 sıralı numaralı listeli, 40 havuzdan yazarlı deste, demo ana hattı `ornek.md`); alt kümeler ayrı raporlanır. Sahne ölçütü: derlenme ≥ %95, frame sayısı aynı ≥ %90, maddeler korunmuş ≥ %95. Ek olarak raporlanır: başvuru yazıcısıyla birebir aynılık, ön bilgi satırları ve enumerate sayısı.
- Çıktılar Drive'da `ozgur_yz_sunum_v4/`: ağırlık, rapor, test üretimleri, örnek sunum PDF'i, f16 GGUF (llama.cpp).

**Çalıştırma:** *Çalışma zamanı türü → L4 ya da A100*. Secrets'ta `GH_TOKEN` (önceki defterlerdeki gibi). *Tümünü çalıştır*. Kesilirse yine *Tümünü çalıştır*: biten adımlar atlanır, eğitim Drive'daki kontrol noktasından bit düzeyinde aynı biçimde sürer.
Tahmini süre L4'te ~2 sa 45 dk (eğitim ~1 sa 40 dk, ölçüm ~1 sa; ~9 birim), A100'de ~1 sa 20 dk. v3 sonuçları `ozgur_yz_sunum_v3/` klasöründe kalır, bu defter `ozgur_yz_sunum_v4/` kullanır.
""")
md("## 1. Ayarlar, GPU ve Drive")
kod("""
import os, subprocess, sys, json, hashlib
!nvidia-smi
ad = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout
assert any(g in ad for g in ("L4", "A100", "H100")), f"beklenmeyen GPU (T4'te bf16 yok): {ad!r}"
from google.colab import drive
drive.mount("/content/drive")
KOK = "/content/drive/MyDrive/ozgur_yz_sunum_v4"; KOD = "/content/kod"; IND = "/content/sunum_indir"
BAS_CKPT = "/content/drive/MyDrive/ozgur_yz_kod_ana/kosu_ana_1234/ckpt.pt"
for d in (KOK, KOD, IND): os.makedirs(d, exist_ok=True)
assert os.path.exists(BAS_CKPT), f"başlangıç kontrol noktası yok: {BAS_CKPT}"
""")
md("## 2. Betikler (repodaki sunum_modeli/ ve kod_ana/ ile aynı; sha256 denetlenir)")
for d in DOSYALAR:
    if d.endswith(".py") or d.endswith(".md") or d.endswith(".jsonl"):
        kod(f"%%writefile /content/kod/{d}\n" + METIN[d].rstrip("\n"))
    else:
        kod(f"open('/content/kod/{d}', 'w', encoding='utf-8').write({METIN[d]!r})")
kod("BEKLENEN = " + json.dumps(OZET, indent=1) + """
for d, x in BEKLENEN.items():
    assert hashlib.sha256(open(f"{KOD}/{d}", "rb").read()).hexdigest() == x, d
print("betik özetleri tamam")
""")
md("## 3. Ortam: torch 2.14.1, numpy 2.5.3, regex; pdflatex (TeX Live, Türkçe)")
kod("""
def py(k): return subprocess.run([sys.executable, "-c", k], capture_output=True, text=True)
DENE = 'import torch;assert torch.__version__.startswith("2.14.1");x=torch.ones(64,device="cuda");assert float(x@x)==64;print(torch.__version__)'
if py(DENE).returncode != 0:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--force-reinstall", "torch==2.14.1"], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy==2.5.3", "regex==2024.11.6"], check=True)
r = py(DENE); assert r.returncode == 0, r.stderr
E = py('''
import json, platform, sys, subprocess, os, numpy, torch
print(json.dumps({"python": sys.version.split()[0], "torch": torch.__version__, "torch_cuda": torch.version.cuda,
  "numpy": numpy.__version__, "gpu": torch.cuda.get_device_name(0), "os": platform.platform()}))
''')
assert E.returncode == 0, E.stderr
ortam = json.loads(E.stdout); json.dump(ortam, open(f"{KOK}/ortam.json", "w"), indent=2); print(ortam)
if subprocess.run("which pdflatex", shell=True).returncode:
    subprocess.run("apt-get -qq update && DEBIAN_FRONTEND=noninteractive apt-get -qq install -y --no-install-recommends "
                   "texlive-latex-recommended texlive-latex-extra texlive-lang-european texlive-fonts-recommended lmodern "
                   "> /content/apt.log 2>&1", shell=True, check=True)
print(subprocess.run("pdflatex --version | head -1", shell=True, capture_output=True, text=True).stdout)
""")
md(f"## 4. Veri: GitHub ön sürümü `sunum-v4` ({PAKET['bayt'] / 1e6:.1f} MB)")
kod(f"""
PAKET, PAKET_SHA = "sunum-v4.tar.gz", "{PAKET['sha256']}"
BEK_MAN = "{PAKET['manifest_sha256']}"
import requests
from google.colab import userdata
def sha(p):
    x = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): x.update(b)
    return x.hexdigest()
V = f"{{IND}}/sunum-v4/bpe"
if not os.path.exists(f"{{IND}}/TAMAM"):
    tok = userdata.get("GH_TOKEN")
    H = {{"Authorization": f"Bearer {{tok}}", "Accept": "application/vnd.github+json"}}
    rel = requests.get("https://api.github.com/repos/ooguz/ozgur-yapay-zeka/releases/tags/sunum-v4", headers=H, timeout=60)
    rel.raise_for_status(); EK = {{a["name"]: a["url"] for a in rel.json()["assets"]}}
    with requests.get(EK[PAKET], headers={{**H, "Accept": "application/octet-stream"}}, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(f"{{IND}}/{{PAKET}}", "wb") as f:
            for b in r.iter_content(1 << 22): f.write(b)
    assert sha(f"{{IND}}/{{PAKET}}") == PAKET_SHA, "paket sha256 tutmuyor"
    subprocess.run(["tar", "-xzf", f"{{IND}}/{{PAKET}}", "-C", IND], check=True)
    open(f"{{IND}}/TAMAM", "w").write("ok")
assert sha(f"{{V}}/manifest.json") == BEK_MAN, "manifest sha256 tutmuyor"
print(json.load(open(f"{{V}}/manifest.json"))["bolumler"]["egitim"]["ornek"], "eğitim örneği")
""")
md("## 5. Başlangıç ağırlığı (ana kod modeli, Drive) ve kısa ×2 denetim")
kod("""
import torch
sys.path[:0] = [KOD]
BAS = "/content/baslangic.pt"
if not os.path.exists(BAS):
    ck = torch.load(BAS_CKPT, map_location="cpu", weights_only=False, mmap=True)
    torch.save({"model": ck["model"]}, BAS); del ck
CFG = f"{KOD}/config_sunum_sft.json"
def egit(cikti, *ek, cfg=CFG):
    return [sys.executable, f"{KOD}/egit_sft_kod.py", "--config", cfg, "--veri", V, "--cikti", cikti, "--baslangic", BAS,
            "--bf16", "--kod-dizini", KOD, *map(str, ek)]
def kos(komut):
    r = subprocess.run(komut, capture_output=True, text=True); print(r.stdout[-2500:])
    if r.returncode: raise RuntimeError(f"çıkış kodu {r.returncode}:\\n" + (r.stdout + r.stderr)[-4000:])
def rapor(d): return json.load(open(f"{d}/rapor.json"))
def bitti(d, n): return os.path.exists(f"{d}/rapor.json") and rapor(d)["son_adim"] == n
T = f"{KOK}/testler"; os.makedirs(T, exist_ok=True)
c = json.load(open(CFG)); c["train"].update(ckpt_every=10, eval_every=10)
TC = f"{KOD}/config_test.json"; json.dump(c, open(TC, "w"))
if not bitti(f"{T}/t20_a", 20): kos(egit(f"{T}/t20_a", "--dur-adim", 20, cfg=TC))
if not bitti(f"{T}/t20_b", 20):
    if not bitti(f"{T}/t20_b", 10): kos(egit(f"{T}/t20_b", "--dur-adim", 10, cfg=TC))
    kos(egit(f"{T}/t20_b", "--dur-adim", 20, "--devam", f"{T}/t20_b/ckpt.pt", cfg=TC))
TEST = {k: rapor(f"{T}/{k}")["agirlik_sha256"] for k in ("t20_a", "t20_b")}
TEST["agirlik_ayni"] = TEST["t20_a"] == TEST["t20_b"]
TEST["log_ayni"] = open(f"{T}/t20_a/log.jsonl", "rb").read() == open(f"{T}/t20_b/log.jsonl", "rb").read()
TEST["baslangic"] = rapor(f"{T}/t20_a")["baslangic_agirlik_sha256"]
json.dump(TEST, open(f"{KOK}/testler.json", "w"), indent=2); print(json.dumps(TEST, indent=2))
assert TEST["agirlik_ayni"] and TEST["log_ayni"], "tekrar/devam denetimi tutmadı: durun, sonucu projeye bildirin"
""")
md("## 6. Eğitim (2 devir; kesilirse kontrol noktasından sürer)")
kod("""
import time
KOSU = f"{KOK}/kosu_sunum_v4_1234"
if not os.path.exists(f"{KOSU}/rapor.json"):
    ek = ["--devam", f"{KOSU}/ckpt.pt"] if os.path.exists(f"{KOSU}/ckpt.pt") else []
    with open(f"{KOK}/kosu.log", "a") as lg:
        lg.write(f"--- {time.strftime('%F %T')} başlıyor {' '.join(ek)}\\n"); lg.flush()
        p = subprocess.Popen(egit(KOSU, *ek), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for satir in p.stdout:
            lg.write(satir); lg.flush()
            if satir.startswith("{") or "adım 100/" in satir or "Error" in satir or "ağırlık" in satir or "saklandı" in satir:
                print(satir, end="", flush=True)
        if p.wait() != 0:
            print("".join(open(f"{KOK}/kosu.log").readlines()[-40:])); raise RuntimeError("eğitim hata verdi")
R = rapor(KOSU); print(json.dumps({k: R[k] for k in ("agirlik_sha256", "son_adim", "son_kayip", "son_dogrulama_kaybi")}, indent=1))
AG = f"{KOK}/sunum_agirlik.pt"
if not os.path.exists(AG):
    torch.save({"model": torch.load(f"{KOSU}/ckpt.pt", map_location="cpu", weights_only=True)["model"]}, AG)
""")
md("## 7. Ölçüm: 381 ayrılmış ana hat, alt kümeler ayrı (+ ince ayarsız modelle 20 örnek karşılaştırma)")
kod("""
BPE = V   # merges.txt + bpe.json paketin bpe/ klasöründe
U = f"{KOK}/test_uretim.jsonl"
if not os.path.exists(U):
    kos([sys.executable, f"{KOD}/sunum_uret.py", "--agirlik", AG, "--bpe", BPE, "--config", CFG, "--kod-dizini", KOD,
         "--test", f"{KOD}/test_v4.jsonl", "--cikti", U + ".tmp"]); os.replace(U + ".tmp", U)
U0 = f"{KOK}/test_uretim_temel20.jsonl"
if not os.path.exists(U0):
    ilk20 = f"{KOD}/test_ilk20.jsonl"; open(ilk20, "w").writelines(open(f"{KOD}/test_v4.jsonl").readlines()[:10] + open(f"{KOD}/test_v4.jsonl").readlines()[100:110])
    kos([sys.executable, f"{KOD}/sunum_uret.py", "--agirlik", BAS, "--bpe", BPE, "--config", CFG, "--kod-dizini", KOD,
         "--test", ilk20, "--cikti", U0 + ".tmp"]); os.replace(U0 + ".tmp", U0)
OLC = {}
for ad, yol in (("sunum", U), ("temel20", U0)):
    r = subprocess.run([sys.executable, f"{KOD}/derle_denetle.py", yol, "--alan", "uretilen", "--is", "4",
                        "--rapor", f"{KOK}/olcum_{ad}.json"], capture_output=True, text=True)
    print(ad, r.stdout[:3000]); OLC[ad] = json.load(open(f"{KOK}/olcum_{ad}.json"))["ozet"]
# alt kümeler (test_v4.jsonl'deki alt_kume alanı; v1_200 = ilk 200, v2_300 = ilk 300)
A = json.load(open(f"{KOK}/olcum_sunum.json"))["ayrinti"]
AK = {json.loads(x)["id"]: json.loads(x)["alt_kume"] for x in open(f"{KOD}/test_v4.jsonl")}
for ad in sorted(set(AK.values())) + ["v1_200", "v2_300"]:
    s = [x for k, x in enumerate(A) if (k < 200 if ad == "v1_200" else k < 300 if ad == "v2_300" else AK[x["id"]] == ad)]
    OLC["sunum_" + ad] = {"n": len(s), "derlenme": sum(x["derlendi"] for x in s) / len(s),
                          "frame_ayni": sum(x["frame_ayni"] for x in s) / len(s),
                          "madde_korunma": sum(x["madde_korunan"] for x in s) / max(1, sum(x["madde"] for x in s)),
                          **{m: sum(x[m] for x in s) / len(s) for m in ("birebir", "on_bilgi_ayni", "enumerate_ayni")}}
o = OLC["sunum"]; OLC["sahne_olcutu"] = o["derlenme"] >= 0.95 and o["frame_ayni"] >= 0.90 and o["madde_korunma"] >= 0.95
json.dump(OLC, open(f"{KOK}/olcum_ozet.json", "w"), indent=2); print(json.dumps(OLC, indent=2))
""")
md("## 8. Örnek sunum (Odak 2026 ana hattı) ×2 üretim, PDF")
kod("""
for k in ("a", "b"):
    p = f"{KOK}/ornek_{k}.tex"
    if not os.path.exists(p):
        r = subprocess.run([sys.executable, f"{KOD}/sunum_uret.py", f"{KOD}/ornek.md", "--agirlik", AG, "--bpe", BPE, "--config", CFG,
                            "--kod-dizini", KOD], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-3000:]; open(p, "w").write(r.stdout)
ORNEK_AYNI = open(f"{KOK}/ornek_a.tex", "rb").read() == open(f"{KOK}/ornek_b.tex", "rb").read()
print("iki üretim aynı:", ORNEK_AYNI)
os.makedirs("/content/pdf", exist_ok=True); open("/content/pdf/ornek.tex", "w").write(open(f"{KOK}/ornek_a.tex").read())
for _ in range(2): r = subprocess.run("pdflatex -interaction=nonstopmode ornek.tex", shell=True, cwd="/content/pdf", capture_output=True, text=True)
print(r.stdout[-1500:])
if os.path.exists("/content/pdf/ornek.pdf"): open(f"{KOK}/ornek.pdf", "wb").write(open("/content/pdf/ornek.pdf", "rb").read())
print(open(f"{KOK}/ornek_a.tex").read())
""")
md("## 9. GGUF (llama.cpp `qwen3`, f16) ve özet")
kod("""
import gguf_qwen3
GG = f"{KOK}/ozgur_sunum_f16.gguf"
G = gguf_qwen3.yaz(torch.load(AG, map_location="cpu", weights_only=True)["model"], json.load(open(CFG))["model"], BPE, GG,
                   ad="ozgur-sunum", f16=True)
OZ = {"rapor": {k: R[k] for k in ("agirlik_sha256", "baslangic_agirlik_sha256", "son_adim", "son_kayip", "son_dogrulama_kaybi",
                                   "kod_sha256", "veri_manifest_sha256")},
      "agirlik_dosyasi_sha256": sha(AG), "testler": TEST, "olcum": OLC, "ornek_iki_uretim_ayni": ORNEK_AYNI, "gguf": G, "ortam": ortam}
json.dump(OZ, open(f"{KOK}/ozet.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(OZ, indent=2, ensure_ascii=False))
print("Bitti. Drive'daki ozgur_yz_sunum_v4/ozet.json, olcum_*.json, ornek.pdf dosyalarını projeye iletin; çalışma zamanını silin.")
""")
nb = {"cells": h, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "L4", "provenance": []},
                               "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(os.path.join(O, "sunum_sft_colab_v4.ipynb"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("yazıldı:", len(h), "hücre")
