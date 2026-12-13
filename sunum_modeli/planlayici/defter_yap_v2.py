import json, hashlib, os
K = "/tmp/claude-0/kok"
DOSYALAR = ["egit_sft.py", "egit_gpu_v3.py", "sohbet.py", "tokenizer/bpe.py", "sunum_modeli/anahat.py",
            "sunum_modeli/planlayici/colab_planlayici.py", "sunum_modeli/planlayici/planlayici_uret.py",
            "sunum_modeli/planlayici/planlayici_olc.py", "sunum_modeli/planlayici/config_planlayici.json"]
def md(s): return {"cell_type": "markdown", "metadata": {}, "source": s.splitlines(True)}
def kod(s): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.splitlines(True)}
H = {d: hashlib.sha256(open(f"{K}/{d}", "rb").read()).hexdigest() for d in DOSYALAR}
for d in DOSYALAR:
    assert "\r" not in open(f"{K}/{d}", encoding="utf-8").read()
hucre = [md("""# Özgür Yapay Zeka: planlayıcı v2 (istek + metin → sunum ana hattı), Colab

v3 218M (`v3-218m-1234`, `agirlik_son.pt`) `istekten_sunum` zincirinin 1. aşaması için ince ayarlanır: kullanıcının isteği ve verdiği metinden `anahat.md` üretir. Görev çıkarımsal: maddeler metindeki cümlelerden seçilir.

- Veri: gizli depodaki `planlayici-veri-v2` ön sürümü (trwiki 20251229, CC BY-SA 4.0; eğitim 30.414 örnek, 23,7M token; doğrulama 245; test 435; hiçbir metin dil modeliyle yazılmadı). Paket sha256 `10e375f8…`. v1'den farkı: uzun cümleler madde olabilir, tek maddeli tanım kutusu, "tam N slayt" için "(devam)" slaytları, başlıksız not kipi.
- Başlangıç v1 ile aynı (v3 218M taban), ayar aynı: 2 devir (~3.800 adım, adım başına 16 örnek), LR 5e-5 → 5e-6, bf16 + flash. Önce 10 adımlık kısa koşu ×2: bit düzeyinde aynı değilse durur.
- Ölçüm: v2 testi 435'te açgözlü üretim (ayrıca karşılaştırma için v1 testi 398), ilk 20'si ikinci kez üretilip bayt bayt karşılaştırılır. Kapı: ayrışma ≥ %98, maddeler kaynakta ≥ %95, slayt sayısı uyumu ≥ %90. Ayrıca madde/numara/tanım/bölüm/başlık uyumu ve madde F1.
- Çıktılar Drive'da `ozgur_planlayici_v2/cikti/` (v1 klasörüne dokunmaz): `sonuc.json`, `ornekler.md`, tahminler, günlükler, (isteğe bağlı) ağırlık.

**Çalıştırma:** *Çalışma zamanı türü → L4 ya da A100* (T4'te bf16 yok). Secrets'ta `GH_TOKEN` (önceki defterlerdeki gibi). *Tümünü çalıştır*. Kesilirse yine *Tümünü çalıştır*: iş klasörü Drive'da, biten adımlar atlanır, eğitim kontrol noktasından sürer.
Tahmini süre: v1 L4'te 64 dk eğitim + test üretimi sürdü; v2 benzer (iki test kümesi üretildiği için biraz daha uzun).
"""),
md("## 1. GPU, Drive, klasörler"),
kod("""import os, subprocess, sys, json, hashlib
!nvidia-smi
ad = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout
assert any(g in ad for g in ("L4", "A100", "H100")), f"beklenmeyen GPU (T4'te bf16 yok): {ad!r}"
from google.colab import drive
drive.mount("/content/drive")
KOK = "/content/drive/MyDrive/ozgur_planlayici_v2"; KOD = "/content/kod"
for d in (KOK, KOD, f"{KOD}/tokenizer", f"{KOD}/sunum_modeli/planlayici"): os.makedirs(d, exist_ok=True)
"""),
md("## 2. Betikler (repodaki dosyalarla aynı; sha256 denetlenir)")]
for d in DOSYALAR:
    hucre.append(kod(f"%%writefile /content/kod/{d}\n" + open(f"{K}/{d}", encoding="utf-8").read()))
hucre.append(kod("BEKLENEN = " + json.dumps(H, indent=1) + """
for d, x in BEKLENEN.items():
    assert hashlib.sha256(open(f"{KOD}/{d}", "rb").read()).hexdigest() == x, d
print("betik özetleri tamam")
"""))
hucre += [md("## 3. Ortam (torch 2.14.1, önceki defterlerle aynı)"),
kod("""def py(k): return subprocess.run([sys.executable, "-c", k], capture_output=True, text=True)
DENE = 'import torch;assert torch.__version__.startswith("2.14.1");x=torch.ones(64,device="cuda");assert float(x@x)==64;print(torch.__version__)'
if py(DENE).returncode != 0:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--force-reinstall", "torch==2.14.1"], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy==2.5.3"], check=True)
r = py(DENE); assert r.returncode == 0, r.stderr
E = py('''
import json, platform, sys, numpy, torch
print(json.dumps({"python": sys.version.split()[0], "torch": torch.__version__, "torch_cuda": torch.version.cuda,
  "numpy": numpy.__version__, "gpu": torch.cuda.get_device_name(0), "os": platform.platform()}))
''')
assert E.returncode == 0, E.stderr
ortam = json.loads(E.stdout); json.dump(ortam, open(f"{KOK}/ortam.json", "w"), indent=2); print(ortam)
"""),
md("## 4. İndir, kısa koşu ×2, eğitim, test üretimi, ölçüm\n\nAğırlık ve veri paketi `GH_TOKEN` ile gizli depodan indirilir (jeton yazdırılmaz, eğitim süreçlerine geçirilmez). Uzun hücre: çıktı akar, `KISA_AYNI` ve sonunda `PLANLAYICI_BITTI` satırlarını bekleyin."),
kod("""from google.colab import userdata
ort = dict(os.environ, GH_TOKEN=userdata.get("GH_TOKEN"))
komut = [sys.executable, "-u", f"{KOD}/sunum_modeli/planlayici/colab_planlayici.py", "--is", f"{KOK}/is", "--cikti", f"{KOK}/cikti", "--agirlik-sakla", "--veri-adi", "planlayici-veri-v2"]
with open(f"{KOK}/kosu.log", "a") as lg:
    p = subprocess.Popen(komut, cwd=KOD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=ort)
    for satir in p.stdout:
        lg.write(satir); lg.flush()
        if not satir.startswith('{"adim"') or '"dogrulama' in satir:
            print(satir, end="", flush=True)
assert p.wait() == 0, "hata: son satırlara ve kosu.log'a bakın"
"""),
md("## 5. Özet"),
kod("""S = json.load(open(f"{KOK}/cikti/sonuc.json"))
print(json.dumps({k: S[k] for k in ("test", "test_v1", "kapi_gecti", "uretim_ilk20_x2_ayni", "kisa_kosu") if k in S}, indent=1, ensure_ascii=False))
print(open(f"{KOK}/cikti/ornekler.md", encoding="utf-8").read()[:4000])
""")]
nb = {"cells": hucre, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "L4", "provenance": []},
      "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open("/mnt/project-files/sunum_modeli/planlayici/planlayici_colab_v2.ipynb", "w"), indent=1, ensure_ascii=False)
print(H)
