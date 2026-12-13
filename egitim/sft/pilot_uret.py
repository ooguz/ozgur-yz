# SPDX-License-Identifier: GPL-3.0-or-later
"""Pilot istemlerini açgözlü (deterministik) çözümlemeyle üretir; CPU, ağırlıklar mmap ile okunur.
Kullanım: python egitim/sft/pilot_uret.py --config C --ckpt W --bpe B --bicim duz|sohbet --cikti o.jsonl [--karisim karisim_v02/] [--n 96] [--threads 4]
duz: "Soru: …\\nCevap:" (talimat eğitimi almamış model için; ilk boş olmayan satırda biter). sohbet: sohbet.py şablonu (SON'da biter).
--karisim: istemlerin eğitim/doğrulama talimatlarıyla aynı olmadığını denetler (büyük/küçük harf duyarsız)."""
import argparse, json, os, sys, torch
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); sys.path[:0] = [KOK, os.path.join(KOK, "tokenizer"), os.path.dirname(os.path.abspath(__file__))]
import egit_gpu_v3 as E, sohbet  # noqa: E402,E401
from bpe import BPE, sha256_dosya  # noqa: E402

ap = argparse.ArgumentParser()
for x in ("config", "ckpt", "bpe", "bicim", "cikti"): ap.add_argument("--" + x, required=True)
ap.add_argument("--karisim"); ap.add_argument("--n", type=int, default=96); ap.add_argument("--threads", type=int, default=4)
ap.add_argument("--istemler", default="istemler_pilot", choices=["istemler_pilot", "istemler_pilot2"]); a = ap.parse_args()
ISTEMLER = __import__(a.istemler).ISTEMLER
if a.karisim:
    egit = {json.loads(l)["talimat"].casefold() for d in ("egitim", "dogrulama") for l in open(os.path.join(a.karisim, d + ".jsonl"), encoding="utf-8")}
    ort = [t for _, t, _ in ISTEMLER if t.casefold() in egit]; assert not ort, ort
m = json.load(open(a.config))["model"]; E.sabitle(0, a.threads); bpe = BPE(a.bpe)
with torch.device("meta"): model = E.GPT(m)
model.load_state_dict(torch.load(a.ckpt, map_location="cpu", weights_only=True, mmap=True)["model"], assign=True); model.bas.weight = model.tok.weight; model.eval()
with open(a.cikti, "w", encoding="utf-8") as f, torch.no_grad():
    for tur, t, olcut in ISTEMLER:
        k = sohbet.kodla(bpe, [(t, None)])[0] if a.bicim == "sohbet" else [10] + bpe.kodla(f"Soru: {t}\nCevap:")
        n0, bitti = len(k), False
        for _ in range(a.n):
            y = int(model(torch.tensor([k]))[0][0, -1].argmax()); k.append(y)
            if a.bicim == "sohbet" and y == sohbet.SON: bitti = True; k.pop(); break
            if a.bicim == "duz" and "\n" in bpe.coz(k[n0:]).lstrip("\n "): bitti = True; break
        c = bpe.coz(k[n0:]).strip()
        f.write(json.dumps({"tur": tur, "talimat": t, "olcut": olcut, "cevap": c, "bitti": bitti}, ensure_ascii=False) + "\n"); f.flush()
print(sha256_dosya(a.cikti))
