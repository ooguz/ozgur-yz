"""Kayıp bekçisi: log.jsonl'ı okur (eğitime dokunmaz). Çıkış kodu 1 ve açıklama: kayıp ya da gradyan normu NaN/sonsuzsa
veya son 200 adımın ortalama kaybı, o ana kadarki en iyi 200 adımlık ortalamayı 0,5'ten fazla aşarsa.
Kullanım: python bekci.py <log.jsonl>"""
import json, math, sys
PENCERE, ESIK = 200, 0.5
k = []
for l in open(sys.argv[1]):
    try:
        d = json.loads(l)
    except ValueError:
        break  # yazılmakta olan yarım satır
    for a in ("kayip", "grad_norm"):
        if a in d and not math.isfinite(d[a]):
            print(f"adım {d['adim']}: {a} {d[a]}"); sys.exit(1)
    k.append(d["kayip"])
if len(k) < PENCERE:
    sys.exit(0)
top = sum(k[:PENCERE]); en_iyi = top / PENCERE; en_iyi_adim = PENCERE - 1
for i in range(PENCERE, len(k)):
    top += k[i] - k[i - PENCERE]; o = top / PENCERE
    if o > en_iyi + ESIK:
        print(f"adım {i}: son {PENCERE} adım ortalaması {o:.3f}, en iyi {en_iyi:.3f} (adım {en_iyi_adim}) + {ESIK} aşıldı"); sys.exit(1)
    if o < en_iyi:
        en_iyi, en_iyi_adim = o, i
sys.exit(0)
