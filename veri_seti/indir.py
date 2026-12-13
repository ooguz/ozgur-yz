# SPDX-License-Identifier: GPL-3.0-or-later
"""Bir kaynak listesindeki (kaynaklar_v1.json) dökümleri indirir ve kökenlerini kaydeder.

Kullanım: python veri_seti/indir.py --liste veri_seti/kaynaklar_v1.json --cikti ham_v1/ [--sadece trwiki,trwikisource]

- Açık bir User-Agent kullanır (Wikimedia, Python'un varsayılanını 403 ile reddediyor).
- Yarım kalan indirmeleri kaldığı yerden sürdürür; boyutu sunucunun Content-Length değeriyle doğrular.
- Her dosyanın sha256'sı, boyutu, URL'si, lisansı ve katmanı ham_v1/kaynak_manifest.json'a yazılır.
"""
import argparse, hashlib, json, os, sys, time, urllib.request

UA = "ozgur-yapay-zeka/0.1 (tekrarlanabilir egitim verisi; https://github.com/ooguz)"


def boyut_al(url):
    istek = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    with urllib.request.urlopen(istek, timeout=60) as y:
        return int(y.headers["Content-Length"])


def indir(url, hedef, beklenen):
    for deneme in range(6):
        mevcut = os.path.getsize(hedef) if os.path.exists(hedef) else 0
        if mevcut == beklenen:
            return
        basliklar = {"User-Agent": UA}
        if mevcut:
            basliklar["Range"] = f"bytes={mevcut}-"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=basliklar), timeout=120) as y:
                devam = mevcut and y.status == 206  # sunucu Range'i yok sayarsa baştan yaz
                f = open(hedef, "ab" if devam else "wb")
                with f:
                    while blok := y.read(1 << 20):
                        f.write(blok)
        except Exception as e:  # ağ hatası: bekle ve kaldığı yerden sürdür
            print(f"  hata ({e}); {2 ** deneme} sn sonra yeniden", file=sys.stderr, flush=True)
            time.sleep(2 ** deneme)
    if os.path.getsize(hedef) != beklenen:
        raise SystemExit(f"{hedef}: boyut {os.path.getsize(hedef)} != {beklenen}")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--sadece", help="virgülle ayrılmış kaynak adları")
    a = ap.parse_args()
    liste = json.load(open(a.liste, encoding="utf-8"))
    os.makedirs(a.cikti, exist_ok=True)
    mp = os.path.join(a.cikti, "kaynak_manifest.json")
    manifest = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {"liste": liste["surum"], "dosyalar": {}}
    secim = set(a.sadece.split(",")) if a.sadece else None
    for k in liste["kaynaklar"]:
        if secim and k["ad"] not in secim:
            continue
        url = liste["taban_url"] + k["dosya"]
        hedef = os.path.join(a.cikti, k["dosya"])
        beklenen = boyut_al(url)
        print(f"{k['ad']}: {beklenen:,} bayt", flush=True)
        t0 = time.time(); indir(url, hedef, beklenen)
        manifest["dosyalar"][k["ad"]] = {**k, "url": url, "boyut": beklenen, "sha256": sha256(hedef),
                                         "indirme_sn": round(time.time() - t0)}
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        print(f"  tamam, sha256 {manifest['dosyalar'][k['ad']]['sha256']}", flush=True)


if __name__ == "__main__":
    main()
