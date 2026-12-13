# SPDX-License-Identifier: GPL-3.0-or-later
"""Cirrussearch içerik dökümlerinden düz metin ve belge düzeyinde köken kaydı çıkarır.

Kullanım: python veri_seti/cirrus_metin.py --liste veri_seti/kaynaklar_v1.json --ham ham_v1/ --cikti metin_v1/ [--sadece trwiki]

Her kaynak için:
  metin_v1/<ad>.txt        satır başına bir belge (vikipedi_indir.py ile aynı biçim)
  metin_v1/<ad>.koken.tsv  satır no, sayfa kimliği, ad alanı, başlık, satırın sha256'sı
Listede "ad_alanlari" verilen kaynaklarda yalnızca o ad alanları alınır (ör. Vikikaynak'ta 0: eserler;
Page: ad alanı taranmış sayfaların ham vikimetnidir ve ana ad alanındaki eserleri tekrarlar).
Belgeler dökümdeki sırayla yazılır; işlem deterministiktir. Özetler metin_v1/metin_manifest.json'a eklenir.
"""
import argparse, gzip, hashlib, json, os


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def cikar(gz, txt, tsv, ad_alanlari=None):
    n = 0; kimlik = None
    with gzip.open(gz, "rt", encoding="utf-8") as f, open(txt, "w", encoding="utf-8") as o, \
            open(tsv, "w", encoding="utf-8") as k:
        for satir in f:
            d = json.loads(satir)
            if "index" in d:  # cirrus: her belgenin önünde bir dizin satırı var
                kimlik = d["index"].get("_id"); continue
            if ad_alanlari is not None and d.get("namespace") not in ad_alanlari:
                continue
            metin = (d.get("text") or "").replace("\n", " ").strip()
            if not metin:
                continue
            o.write(metin + "\n")
            baslik = (d.get("title") or "").replace("\t", " ")
            k.write(f"{n}\t{d.get('page_id', kimlik)}\t{d.get('namespace')}\t{baslik}\t{hashlib.sha256(metin.encode()).hexdigest()}\n")
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", required=True); ap.add_argument("--ham", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--sadece")
    a = ap.parse_args()
    km = json.load(open(os.path.join(a.ham, "kaynak_manifest.json"), encoding="utf-8"))
    alanlar = {k["ad"]: k.get("ad_alanlari") for k in json.load(open(a.liste, encoding="utf-8"))["kaynaklar"]}
    os.makedirs(a.cikti, exist_ok=True)
    mp = os.path.join(a.cikti, "metin_manifest.json")
    man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    secim = set(a.sadece.split(",")) if a.sadece else None
    for ad, k in km["dosyalar"].items():
        if secim and ad not in secim:
            continue
        txt, tsv = os.path.join(a.cikti, ad + ".txt"), os.path.join(a.cikti, ad + ".koken.tsv")
        n = cikar(os.path.join(a.ham, k["dosya"]), txt, tsv, alanlar.get(ad))
        man[ad] = {"kaynak_sha256": k["sha256"], "lisans": k["lisans"], "katman": k["katman"], "dil": k["dil"], "ad_alanlari": alanlar.get(ad),
                   "belge": n, "bayt": os.path.getsize(txt), "txt_sha256": sha256(txt), "koken_sha256": sha256(tsv)}
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(man, f, indent=2, ensure_ascii=False)
        print(ad, json.dumps(man[ad], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
