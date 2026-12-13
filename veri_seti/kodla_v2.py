# SPDX-License-Identifier: GPL-3.0-or-later
"""v2 verisini BPE ile kodlar ve sabit doğrulama pencere listelerini üretir.

Kullanım:
  python veri_seti/kodla_v2.py kodla --bpe bpe16k/ --girdi veri_v2/ --cikti veri_v2_bpe16k/ --dosyalar train.bin
  python veri_seti/kodla_v2.py kodla ... --dosyalar val.bin,val_tr.bin,val_en.bin,val_es.bin,val_pl.bin
  python veri_seti/kodla_v2.py bitir --ayar veri_seti/v2_veri.json --bpe bpe16k/ --girdi veri_v2/ --cikti veri_v2_bpe16k/

- Kodlama tokenizer/bpe.py'deki BPE sınıfıyla, `bpe.py kodla` ile aynı biçimde yapılır (satır satır, uint16).
  Dosyalar ayrı süreçlerde kodlanabilir; her dosya için <ad>.bilgi.json yazılır.
- bitir: ayardaki her pencere listesi için, eğitim tohumundan bağımsız sabit tohumla (her liste kendi
  default_rng(tohum) örneğiyle) ilgili kodlanmış dosyadan n başlangıç seçer (yerine koymadan, sıralı, int64) ve
  pencereler_<liste>.npy yazar; sha256'lar manifest.json'a girer. egit.py bu listeleri kullanmaz (v1.2 değişmedi);
  sabit küme ölçümü ayrı değerlendirme betiğiyle yapılır.
"""
import argparse, hashlib, json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tokenizer"))
from bpe import BPE, sha256_dosya  # noqa: E402


def kodla(a):
    bpe = BPE(a.bpe)
    assert len(bpe.tok) <= 65536
    os.makedirs(a.cikti, exist_ok=True)
    for ad in a.dosyalar.split(","):
        g, c = os.path.join(a.girdi, ad), os.path.join(a.cikti, ad)
        n = 0
        with open(g, "rb") as f, open(c + ".tmp", "wb") as o:
            for satir in f:
                k = np.array(bpe.kodla(satir.decode("utf-8", errors="replace")), dtype=np.uint16)
                o.write(k.tobytes()); n += len(k)
        os.replace(c + ".tmp", c)
        bilgi = {"token": n, "girdi_bayt": os.path.getsize(g), "girdi_sha256": sha256_dosya(g),
                 "bayt": os.path.getsize(c), "sha256": sha256_dosya(c)}
        json.dump(bilgi, open(c + ".bilgi.json", "w"), indent=2)
        print(ad, json.dumps(bilgi), flush=True)


def bitir(a):
    ayar = json.load(open(a.ayar, encoding="utf-8"))
    p = ayar["dogrulama_pencereleri"]; ctx = p["ctx"]
    vm = os.path.join(a.girdi, "manifest.json")
    dosyalar = ["train.bin"] + sorted(f for f in os.listdir(a.girdi) if f.startswith("val") and f.endswith(".bin"))
    man = {"bpe_merges_sha256": sha256_dosya(os.path.join(a.bpe, "merges.txt")),
           "bpe_json_sha256": sha256_dosya(os.path.join(a.bpe, "bpe.json")),
           "veri_manifest_sha256": sha256_dosya(vm), "ayar_sha256": sha256_dosya(a.ayar), "dosyalar": {}, "pencereler": {}}
    for ad in dosyalar:
        b = json.load(open(os.path.join(a.cikti, ad + ".bilgi.json")))
        assert b["girdi_sha256"] == json.load(open(vm, encoding="utf-8"))["ciktilar"][ad], ad
        assert sha256_dosya(os.path.join(a.cikti, ad)) == b["sha256"], ad
        man["dosyalar"][ad] = b
    for liste, l in p["listeler"].items():
        va = np.memmap(os.path.join(a.cikti, l["dosya"]), dtype=np.uint16, mode="r")
        bas = np.sort(np.random.default_rng(p["tohum"]).choice(len(va) - ctx - 1, size=l["n"], replace=False)).astype(np.int64)
        yol = os.path.join(a.cikti, f"pencereler_{liste}.npy"); np.save(yol, bas)
        man["pencereler"][liste] = {"dosya": l["dosya"], "n": l["n"], "ctx": ctx, "token": l["n"] * ctx, "tohum": p["tohum"],
                                    "yontem": "default_rng(tohum).choice(len - ctx - 1, n, replace=False), sıralı, int64",
                                    "numpy": np.__version__, "npy": os.path.basename(yol), "sha256": sha256_dosya(yol)}
    # egit.py veri klasöründe manifest.json bekler; özeti rapor.json'daki veri_manifest_sha256 olur
    with open(os.path.join(a.cikti, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=False)
    print(json.dumps(man, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    alt = ap.add_subparsers(dest="komut", required=True)
    k = alt.add_parser("kodla")
    k.add_argument("--bpe", required=True); k.add_argument("--girdi", required=True); k.add_argument("--cikti", required=True)
    k.add_argument("--dosyalar", required=True)
    b = alt.add_parser("bitir")
    b.add_argument("--ayar", required=True); b.add_argument("--bpe", required=True)
    b.add_argument("--girdi", required=True); b.add_argument("--cikti", required=True)
    a = ap.parse_args()
    kodla(a) if a.komut == "kodla" else bitir(a)


if __name__ == "__main__":
    main()
