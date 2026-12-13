"""v3 verisini manifestle doğrular: manifest.json'ın kendi sha256'sı, dosyalar{} içindeki her dosya ve pencereler{}
içindeki her pencere listesi. Biri tutmazsa çıkış kodu 1. Kullanım: python dogrula_veri.py <veri_bpe klasörü>"""
import hashlib, json, os, sys, time
BEKLENEN_MANIFEST = "55f97edb0d2b746bd4e4fd8a670e60df31de15c9e316af2fa843b9f01e35152f"
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()
v = sys.argv[1]; t0 = time.time(); hata = 0
m = sha(os.path.join(v, "manifest.json")); ok = m == BEKLENEN_MANIFEST; hata += not ok
print(f"manifest.json {m} {'OK' if ok else 'TUTMUYOR'}", flush=True)
man = json.load(open(os.path.join(v, "manifest.json"), encoding="utf-8"))
isler = [(d, b["sha256"]) for d, b in man["dosyalar"].items()] + [(f"pencereler_{k}.npy", p["sha256"]) for k, p in man["pencereler"].items()]
for d, bek in isler:
    s = sha(os.path.join(v, d)); ok = s == bek; hata += not ok
    print(f"{d} {s} {'OK' if ok else 'TUTMUYOR (beklenen ' + bek + ')'}", flush=True)
print(f"VERI_{'TAMAM' if not hata else 'HATALI'} {len(isler) + 1} dosya, {time.time() - t0:.0f} sn", flush=True)
sys.exit(1 if hata else 0)
