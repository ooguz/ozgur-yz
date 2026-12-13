# SPDX-License-Identifier: GPL-3.0-or-later
"""v1 eğitim/doğrulama verisini tekil metinden, kaynak ağırlıklarıyla (tekrar) deterministik olarak hazırlar.

Kullanım: python veri_seti/hazirla_v1.py --liste veri_seti/kaynaklar_v1.json --tekil tekil_v1/ --cikti veri_v1/

- Satır işleme veri_hazirla.py ile aynı: NFC, baş/son boşluk kırpma, boş satır atma; crc32(satır) < oran·2^32 ise doğrulama.
- Listede "tekrar": k verilen kaynaklar eğitim verisine k kez, ayrı geçişler hâlinde yazılır (önce tüm
  tekrarlanan kaynakların 1. geçişi, sonra 2. geçişi...). Böylece aynı belge bağlam penceresinde yan yana gelmez.
  Doğrulama verisi her zaman tek kopyadır; aynı satır her geçişte aynı tarafa düştüğü için sızıntı olmaz.
- Çıktılar: train.bin, val.bin (tüm diller), val_<dil>.bin (dil bazında), manifest.json.
"""
import argparse, hashlib, json, os, unicodedata, zlib


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def satirlar(yol):
    with open(yol, encoding="utf-8") as f:
        for satir in f:
            satir = unicodedata.normalize("NFC", satir.strip())
            if satir:
                yield (satir + "\n").encode("utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", required=True); ap.add_argument("--tekil", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--dogrulama_orani", type=float, default=0.01)
    a = ap.parse_args()
    liste = json.load(open(a.liste, encoding="utf-8"))["kaynaklar"]
    os.makedirs(a.cikti, exist_ok=True)
    esik = int(a.dogrulama_orani * 2**32)
    diller = sorted({k["dil"] for k in liste})
    tr = open(os.path.join(a.cikti, "train.bin"), "wb")
    va = open(os.path.join(a.cikti, "val.bin"), "wb")
    va_dil = {d: open(os.path.join(a.cikti, f"val_{d}.bin"), "wb") for d in diller}
    sayim = {k["ad"]: {"egitim_bayt": 0, "dogrulama_bayt": 0, "tekrar": k.get("tekrar", 1)} for k in liste}
    en_cok = max(k.get("tekrar", 1) for k in liste)
    for gecis in range(en_cok):
        for k in liste:
            if gecis >= k.get("tekrar", 1):
                continue
            for b in satirlar(os.path.join(a.tekil, k["ad"] + ".txt")):
                if zlib.crc32(b) < esik:
                    if gecis == 0:
                        va.write(b); va_dil[k["dil"]].write(b); sayim[k["ad"]]["dogrulama_bayt"] += len(b)
                else:
                    tr.write(b); sayim[k["ad"]]["egitim_bayt"] += len(b)
            print(f"geçiş {gecis + 1}/{en_cok} {k['ad']} tamam", flush=True)
    for f in (tr, va, *va_dil.values()):
        f.close()
    dosyalar = ["train.bin", "val.bin"] + [f"val_{d}.bin" for d in diller]
    toplam = sum(s["egitim_bayt"] for s in sayim.values())
    manifest = {
        "girdiler": {k["ad"]: sha256(os.path.join(a.tekil, k["ad"] + ".txt")) for k in liste},
        "ciktilar": {n: sha256(os.path.join(a.cikti, n)) for n in dosyalar},
        "boyut": {n: os.path.getsize(os.path.join(a.cikti, n)) for n in dosyalar},
        "kaynak": sayim,
        "dil_payi_egitim": {d: round(sum(s["egitim_bayt"] for k, s in zip(liste, sayim.values()) if k["dil"] == d) / toplam, 4)
                            for d in diller},
        "normalizasyon": "NFC, satır başı/sonu boşluk kırpma, boş satır atma",
        "bolme": f"crc32(satır) < {a.dogrulama_orani} * 2^32 ise doğrulama (tek kopya)",
    }
    with open(os.path.join(a.cikti, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
