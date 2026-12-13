"""v2_24m_a100.ipynb defterini açık depodaki betiklerden üretir. Kullanım: python3 sonuclar/colab_a100_v2/defter_uret.py"""
import hashlib, json, os

O = os.path.dirname(os.path.abspath(__file__))
DEPO = os.path.normpath(os.path.join(O, "..", ".."))
# Defterdeki ad → açık depodaki yol. Defter, koşuda kullanılan sürümleri gömer: sabit_v2.py dc12a3b
# (depodaki dosya buna sonradan yalnız ilk satıra SPDX başlığı eklenerek geldi; o satır çıkarılır).
DOSYALAR = {"egit_gpu_v2.py": "spark/egitim/egit_gpu_v2.py",
            "sabit_v2.py": "sonuclar/makale_kosulari/sabit_v2.py",
            "config_v2_es_24m.json": "config_v2_es_24m.json"}
def oku(d):
    b = open(os.path.join(DEPO, DOSYALAR[d]), "rb").read()
    if b.startswith(b"# SPDX-License-Identifier:"):
        b = b.split(b"\n", 1)[1]
    return b
OZET = {d: hashlib.sha256(oku(d)).hexdigest() for d in DOSYALAR}
PARCALAR = {
    "veri-v2.tar.zst.part-00": "7d80dead369d60c7ac5d77756e843f1755bcbb7e0e10ff7b056d55aae0083e1f",
    "veri-v2.tar.zst.part-01": "25f16010d5a96755dd0fd0806bedab3816b25adcd9142c333c02ef0ec180faad",
    "veri-v2.tar.zst.part-02": "fb27fc46451e88c7d99da24b43d30c68b2d106dcf2e75440cf29418297f778a9",
    "veri-v2.tar.zst.part-03": "6c2e8ddd9a7cea0a1f142abcb382a5b0937d9d6ce787ceb00b76b69963f6d7ec",
    "veri-v2.tar.zst.part-04": "ff2d2bad9bba7ebcac0d8b35ff0155f35f126f91f538c5adc26d595a86b1caf6",
    "veri-v2.tar.zst.part-05": "25f0c1d0a93f590c4486b50a3a492c30b8188faf018b3846402133d42a657d66",
    "veri-v2.tar.zst.part-06": "6a77c1bf3d35e2c11fce76b61cd723331e4c1043a8794780bc22e045f432e797",
}
h = []
def md(m): h.append({"cell_type": "markdown", "metadata": {}, "source": m.strip("\n")})
def kod(k): h.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": k.strip("\n")})

md("""
# Özgür Yapay Zeka v2: 24M vekil model, tohum 1001, Colab A100

v2'nin 24M vekil modelini (L10 d384, 1 milyar token, 244.141 adım) **tohum 1001** ile A100'de (Ampere, sm_80) eğitir. Sonuç, Spark'taki (v2 referans platformu) aynı tohumla ve Z240'taki 1001 koşusuyla sabit v2 pencerelerinde karşılaştırılır (%1 ölçütü; Spark'ın 5 tohumu çıkınca ±2σ).

Kod Spark'taki `egit_gpu_v2.py` ile bayt düzeyinde aynıdır (sha256 981ea37e…dce7). Kesilirse kaldığı yerden sürer (Spark'ta da kullanılan `--devam`).

**Not:** Colab sahipli, kapalı bir servistir. Bu sonuç referans değil, ek kanıttır.

**Bir kez yapılacak:** GitHub'da yalnızca `ooguz/ozgur-yz` deposuna **Contents: Read-only** izni olan, kısa ömürlü bir *fine-grained* token oluşturun. Colab'da soldaki anahtar simgesine (Gizli anahtarlar) `GH_TOKEN` adıyla ekleyin ve "Not defteri erişimi"ni açın. Token deftere ya da çıktılara yazılmaz.

**Çalıştırma:** *Çalışma zamanı türü → A100 GPU*, sonra *Tümünü çalıştır*. Kesilirse yine *Tümünü çalıştır*: veri yeniden indirilir (~13 GB, birkaç dakika), eğitim Drive'daki son kontrol noktasından (10.000 adımda bir) sürer. Bitince son hücre sonuç dosyalarını indirir; onları projeye yükleyin.
""")
md("## 1. GPU ve Drive")
kod("""
!nvidia-smi
import subprocess
ad = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout
assert any(g in ad for g in ("A100", "L4", "RTX PRO 6000")), f"beklenmeyen GPU: {ad!r}"
from google.colab import drive
drive.mount("/content/drive")
import os
KOK = "/content/drive/MyDrive/ozgur_yz_v2_a100"; KOD = "/content/kod"; IND = "/content/veri_v2_indir"
for d in (KOK, KOD, IND): os.makedirs(d, exist_ok=True)
V = f"{IND}/veri-v2/veri_bpe"
!df -h /content | tail -1
""")
md("## 2. Betikler (Spark'takilerle aynı)")
for d in DOSYALAR:
    kod(f"%%writefile /content/kod/{d}\n" + oku(d).decode("utf-8"))
kod("import hashlib\nBEKLENEN = " + json.dumps(OZET, indent=1) + """
for d, x in BEKLENEN.items():
    assert hashlib.sha256(open(f"{KOD}/{d}", "rb").read()).hexdigest() == x, d
print("betik özetleri tamam")
""")
md("## 3. Ortam: torch 2.14.1 (cu130, Spark ile aynı yapı), numpy 2.5.3")
kod("""
import json, subprocess, sys
def py(k): return subprocess.run([sys.executable, "-c", k], capture_output=True, text=True)
DENE = 'import torch;assert torch.__version__.startswith("2.14.1");x=torch.ones(64,device="cuda");assert float(x@x)==64;print(torch.__version__)'
if py(DENE).returncode != 0:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--force-reinstall", "torch==2.14.1"], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy==2.5.3", "zstandard"], check=True)
r = py(DENE); assert r.returncode == 0, r.stderr
E = py('''
import json, platform, sys, subprocess, os, numpy, torch
print(json.dumps({"python": sys.version.split()[0], "torch": torch.__version__, "torch_cuda": torch.version.cuda,
  "cudnn": torch.backends.cudnn.version(), "numpy": numpy.__version__, "gpu": torch.cuda.get_device_name(0),
  "yetenek": list(torch.cuda.get_device_capability(0)), "arch_list": torch.cuda.get_arch_list(),
  "nvidia_smi": subprocess.run(["nvidia-smi","--query-gpu=name,driver_version,memory.total","--format=csv,noheader"],capture_output=True,text=True).stdout.strip(),
  "os": platform.platform(), "cpu_sayisi": os.cpu_count()}))
''')
assert E.returncode == 0, E.stderr
ortam = json.loads(E.stdout); assert ortam["numpy"] == "2.5.3"
json.dump(ortam, open(f"{KOK}/ortam.json", "w"), indent=2); print(json.dumps(ortam, indent=2))
""")
md("## 4. v2 verisi: GitHub ön sürümü `veri-v2` (gizli depo, `GH_TOKEN` ile)\nParçalar indirilir, her birinin sha256'sı denetlenir, açılır ve silinir. Sonda 20 özgün dosya `SHA256SUMS` ile denetlenir.")
kod("PARCALAR = " + json.dumps(PARCALAR, indent=1) + """
import hashlib, os, subprocess, requests
from google.colab import userdata
BEK_MAN = "b193916108a3f2cffb6d709cc54c2e77ce46d3c57b792575a744c1ef7d60f5be"
def sha(p):
    x = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): x.update(b)
    return x.hexdigest()
if not (os.path.exists(f"{V}/manifest.json") and sha(f"{V}/manifest.json") == BEK_MAN and os.path.exists(f"{IND}/TAMAM")):
    tok = userdata.get("GH_TOKEN")
    H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    rel = requests.get("https://api.github.com/repos/ooguz/ozgur-yz/releases/tags/veri-v2", headers=H, timeout=60)
    rel.raise_for_status(); EK = {a["name"]: a["url"] for a in rel.json()["assets"]}
    def indir(ad):
        with requests.get(EK[ad], headers={**H, "Accept": "application/octet-stream"}, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(f"{IND}/{ad}", "wb") as f:
                for b in r.iter_content(1 << 22): f.write(b)
    indir("SHA256SUMS")
    import zstandard
    ac = subprocess.Popen(["tar", "-x", "-C", IND], stdin=subprocess.PIPE)
    dc = zstandard.ZstdDecompressor().stream_writer(ac.stdin, closefd=False)
    for ad, bek in PARCALAR.items():
        print("indiriliyor", ad, flush=True); indir(ad)
        g = sha(f"{IND}/{ad}"); assert g == bek, f"{ad} sha256 tutmuyor: {g}"
        with open(f"{IND}/{ad}", "rb") as f:
            for b in iter(lambda: f.read(1 << 24), b""): dc.write(b)
        os.remove(f"{IND}/{ad}")
    dc.flush(); ac.stdin.close(); assert ac.wait() == 0, "tar hata verdi"
    s = subprocess.run("sha256sum -c --ignore-missing SHA256SUMS", shell=True, cwd=IND, capture_output=True, text=True)
    print(s.stdout[-1500:]); assert s.returncode == 0 and s.stdout.count(": OK") >= 20, s.stdout + s.stderr
    open(f"{IND}/TAMAM", "w").write("ok")
assert sha(f"{V}/manifest.json") == BEK_MAN
print("v2 verisi tamam:", V); subprocess.run(["du", "-sh", f"{IND}/veri-v2"])
""")
md("## 5. Kısa testler\nTekrar: 200 adım ×2 aynı ağırlık. Devam: 300 adım kesintisiz ile 200 civarında öldürülüp `--devam` ile sürdürülen aynı ağırlık ve log.")
kod("""
import json, os, subprocess, sys, time
def egit(cikti, *ek, cfg=f"{KOD}/config_v2_es_24m.json"):
    return [sys.executable, f"{KOD}/egit_gpu_v2.py", "--config", cfg, "--veri", V, "--cikti", cikti, *map(str, ek)]
def ozet(d): return json.load(open(f"{d}/rapor.json"))["agirlik_sha256"]
T = f"{KOK}/testler"; os.makedirs(T, exist_ok=True)
c = json.load(open(f"{KOD}/config_v2_es_24m.json")); c["train"]["ckpt_every"] = 100; c["train"]["eval_every"] = 100
TC = f"{KOD}/config_test.json"; json.dump(c, open(TC, "w"))
for d, n in (("t200_a", 200), ("t200_b", 200), ("t300_kesintisiz", 300)):
    if not os.path.exists(f"{T}/{d}/rapor.json"): subprocess.run(egit(f"{T}/{d}", "--steps", n, cfg=TC), check=True)
d = f"{T}/t300_kesik"
if not os.path.exists(f"{d}/rapor.json"):
    p = subprocess.Popen(egit(d, "--steps", 300, cfg=TC))
    while not (os.path.exists(f"{d}/log.jsonl") and sum(1 for _ in open(f"{d}/log.jsonl")) >= 200): time.sleep(0.2)
    time.sleep(2); p.kill()  # 200. adımdaki kontrol noktası yazıldıktan hemen sonra öldür; p.wait()
    print("öldürüldü; kontrol noktası adımı:", subprocess.run([sys.executable, "-c", f"import torch;print(torch.load('{d}/ckpt.pt',weights_only=False)['adim'])"], capture_output=True, text=True).stdout.strip())
    subprocess.run(egit(d, "--steps", 300, "--devam", f"{d}/ckpt.pt", cfg=TC), check=True)
TEST = {k: ozet(f"{T}/{k}") for k in ("t200_a", "t200_b", "t300_kesintisiz", "t300_kesik")}
TEST["tekrar_ayni"] = TEST["t200_a"] == TEST["t200_b"]; TEST["devam_ayni"] = TEST["t300_kesintisiz"] == TEST["t300_kesik"]
TEST["log_ayni"] = open(f"{T}/t300_kesintisiz/log.jsonl").read() == open(f"{d}/log.jsonl").read()
json.dump(TEST, open(f"{KOK}/testler.json", "w"), indent=2); print(json.dumps(TEST, indent=2))
assert TEST["tekrar_ayni"] and TEST["devam_ayni"] and TEST["log_ayni"], "test tutmadı: uzun koşuya geçmeyin, sonucu projeye bildirin"
""")
md("## 6. Uzun koşu: tohum 1001, 244.141 adım\n5.000 adımda bir doğrulama kaybı, hız ve kalan süre yazılır. Kontrol noktası 10.000 adımda bir Drive'a yazılır.")
kod("""
import json, os, re, subprocess, time
D = f"{KOK}/kosu_v2_24m_1001"; os.makedirs(D, exist_ok=True)
if os.path.exists(f"{D}/gpu.txt"):  # yarım koşu başka GPU'da sürdürülemez: farklı mimari sonucu karıştırır
    assert open(f"{D}/gpu.txt").read() == ad, f"bu koşu {open(f'{D}/gpu.txt').read()!r} üzerinde başladı; aynı GPU'yu seçin ya da klasörü silin"
else:
    open(f"{D}/gpu.txt", "w").write(ad)
if not os.path.exists(f"{D}/rapor.json"):
    k = egit(D, "--seed", 1001) + (["--devam", f"{D}/ckpt.pt"] if os.path.exists(f"{D}/ckpt.pt") else [])
    p = subprocess.Popen(k, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0, a0 = time.time(), None
    for satir in p.stdout:
        m = re.search(r'"adim": (\\d+)', satir)
        if m:
            a = int(m.group(1))
            if a0 is None: a0 = a; t0 = time.time()
            elif a > a0:
                hiz = (time.time() - t0) / (a - a0)
                satir = satir.rstrip() + f" | {hiz:.4f} sn/adım, kalan ~{hiz * (244141 - a - 1) / 3600:.1f} sa\\n"
        print(time.strftime("%H:%M:%S"), satir, end="", flush=True)
    assert p.wait() == 0
r = json.load(open(f"{D}/rapor.json")); print("BİTTİ", r["agirlik_sha256"], r["son_dogrulama_kaybi"])
""")
md("## 7. Sabit v2 pencereleri (son_tr, son_en, egitim_ici; CPU ve GPU)")
kod("""
import subprocess, sys
subprocess.run([sys.executable, f"{KOD}/sabit_v2.py", "--config", f"{KOD}/config_v2_es_24m.json", "--veri", V,
                "--agirlik", f"1001={KOK}/kosu_v2_24m_1001/ckpt.pt", "--cikti", f"{KOK}/sabit_v2_24m_1001_a100.json", "--gpu"], check=True)
""")
md("## 8. Sonuç dosyaları")
kod("""
import json, shutil
from google.colab import files
S = json.load(open(f"{KOK}/sabit_v2_24m_1001_a100.json")); r = S["agirliklar"]["1001"]
print(json.dumps({k: r[k] for k in r if k != "yol"}, indent=2))
shutil.copy(f"{KOK}/kosu_v2_24m_1001/rapor.json", f"{KOK}/rapor_1001.json")
for d in ("sabit_v2_24m_1001_a100.json", "rapor_1001.json", "ortam.json", "testler.json"):
    files.download(f"{KOK}/{d}")
""")
nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100", "provenance": []},
                   "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}},
      "cells": h}
for c in h: c["source"] = c["source"].splitlines(keepends=True)
json.dump(nb, open(os.path.join(O, "v2_24m_a100.ipynb"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("yazıldı:", len(h), "hücre")
