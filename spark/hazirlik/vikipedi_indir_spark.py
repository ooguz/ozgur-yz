"""Türkçe Vikipedi'nin düz metin dökümünü indirir ve satır başına bir madde olacak şekilde yazar.

Kullanım: python vikipedi_indir.py --tarih 20261005 --cikti ham/
Tarihler https://dumps.wikimedia.org/other/cirrussearch/ altında listelenir.
Lisans: CC BY-SA 4.0 (metin) — özgür ve paylaşımı serbest.
İndirilen dosyanın SHA-256 özeti ham/kaynak.json'a yazılır; aynı tarih her zaman aynı dosyadır.
"""
import argparse, gzip, hashlib, json, os, urllib.request

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tarih", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    ad = f"trwiki-{a.tarih}-cirrussearch-content.json.gz"
    url = f"https://dumps.wikimedia.org/other/cirrussearch/{a.tarih}/{ad}"
    gz = os.path.join(a.cikti, ad)
    if not os.path.exists(gz):
        print("indiriliyor:", url)
        # Wikimedia, Python'un varsayılan User-Agent'ını reddediyor (403)
        istek = urllib.request.Request(url, headers={"User-Agent": "ozgur-yz-egitim/0.1 (tekrarlanabilir egitim)"})
        with urllib.request.urlopen(istek) as r, open(gz, "wb") as o:
            for blok in iter(lambda: r.read(1 << 20), b""): o.write(blok)
    h = hashlib.sha256()
    with open(gz, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""): h.update(blok)
    n = 0
    with gzip.open(gz, "rt", encoding="utf-8") as f, open(os.path.join(a.cikti, "trwiki.txt"), "w", encoding="utf-8") as o:
        for satir in f:
            d = json.loads(satir)
            if "text" in d and d["text"].strip():
                o.write(d["text"].replace("\n", " ").strip() + "\n"); n += 1
    json.dump({"url": url, "sha256": h.hexdigest(), "madde": n, "lisans": "CC BY-SA 4.0"},
              open(os.path.join(a.cikti, "kaynak.json"), "w"), indent=2)
    print(n, "madde yazıldı; sha256:", h.hexdigest())

if __name__ == "__main__":
    main()
