# SPDX-License-Identifier: GPL-3.0-or-later
"""Hazır anahat.md -> ozgur-sunum-v4 -> sunum.tex (ÖYD rengi). Planlayıcı aşaması yok.
  cd ~/odak/sunum_modeli/zincir && python3 anahattan_sunum.py ANAHAT.md -o CIKTI/ --renk 4C2447
"""
import argparse, hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sunum_ollama
from istekten_sunum import bosalt

a = argparse.ArgumentParser(); a.add_argument("anahat"); a.add_argument("-o", "--cikti", required=True)
a.add_argument("--model", default="ozgur-sunum-v4"); a.add_argument("--url", default="http://localhost:11434")
a.add_argument("--renk", default="4C2447")
g = a.parse_args()
ah = open(g.anahat, encoding="utf-8").read()
os.makedirs(g.cikti, exist_ok=True)
_tek = sunum_ollama.tek
def tek_soguk(model, ana_hat, kip, url):
    bosalt(model, url); return _tek(model, ana_hat, kip, url)
sunum_ollama.tek = tek_soguk
t = time.time()
tex = sunum_ollama.sunum(g.model, ah, g.url)
ham = hashlib.sha256(tex.encode()).hexdigest()
tex = sunum_ollama.renk_ekle(tex, g.renk)
open(os.path.join(g.cikti, "sunum.tex"), "w", encoding="utf-8").write(tex)
k = {"anahat_sha256": hashlib.sha256(ah.encode()).hexdigest(), "tex_model_sha256": ham,
     "tex_sha256": hashlib.sha256(tex.encode()).hexdigest(), "sure_sn": round(time.time() - t, 1),
     "frame": tex.count("\\begin{frame}")}
json.dump(k, open(os.path.join(g.cikti, "kayit.json"), "w"), indent=1); print(json.dumps(k, indent=1))
