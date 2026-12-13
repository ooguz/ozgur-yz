# SPDX-License-Identifier: GPL-3.0-or-later
"""Ham metin dosyalarından deterministik eğitim/doğrulama verisi üretir.

Kullanım: python veri_hazirla.py --cikti veri/ girdi1.txt girdi2.txt ...
Her girdi dosyasının ve üretilen her dosyanın SHA-256 özeti veri/manifest.json'a yazılır.
"""
import argparse, hashlib, json, os, unicodedata, zlib

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--dogrulama_orani", type=float, default=0.01)
    ap.add_argument("girdiler", nargs="+")
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    tr, va = open(os.path.join(a.cikti, "train.bin"), "wb"), open(os.path.join(a.cikti, "val.bin"), "wb")
    esik = int(a.dogrulama_orani * 2**32)
    for g in sorted(a.girdiler):  # sıralı: komut satırı sırası sonucu değiştirmez
        with open(g, encoding="utf-8") as f:
            for satir in f:
                satir = unicodedata.normalize("NFC", satir.strip())
                if not satir:
                    continue
                b = (satir + "\n").encode("utf-8")
                # Bölme rastgele değil, içeriğin özetine bağlı: her yerde aynı sonuç.
                (va if zlib.crc32(b) < esik else tr).write(b)
    tr.close(); va.close()
    manifest = {
        "girdiler": {os.path.basename(g): sha256(g) for g in sorted(a.girdiler)},
        "ciktilar": {n: sha256(os.path.join(a.cikti, n)) for n in ("train.bin", "val.bin")},
        "boyut": {n: os.path.getsize(os.path.join(a.cikti, n)) for n in ("train.bin", "val.bin")},
        "normalizasyon": "NFC, satır başı/sonu boşluk kırpma, boş satır atma",
        "bolme": f"crc32(satır) < {a.dogrulama_orani} * 2^32 ise doğrulama",
    }
    with open(os.path.join(a.cikti, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
