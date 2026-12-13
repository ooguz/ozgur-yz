# SPDX-License-Identifier: GPL-3.0-or-later
"""Kaynaklar arası birebir tekilleştirme: aynı metne sahip belgenin yalnızca ilk geçtiği yer tutulur.

Kullanım: python veri_seti/tekillestir.py --liste veri_seti/kaynaklar_v1.json --metin metin_v1/ --cikti tekil_v1/

Sıra listedeki kaynak sırasıdır (önce Türkçe), her kaynakta belge sırası korunur; sonuç deterministiktir.
Belge kimliği: metnin sha256'sı (cirrus_metin.py'nin köken dosyasındaki son sütun).
Her kaynak için tekil_v1/<ad>.txt ve <ad>.koken.tsv yazılır; özetler tekil_v1/tekil_manifest.json'a.
"""
import argparse, hashlib, json, os


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", required=True); ap.add_argument("--metin", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    liste = json.load(open(a.liste, encoding="utf-8"))
    os.makedirs(a.cikti, exist_ok=True)
    gorulen = set()  # sha256'nın ilk 16 baytı; 2^128 uzayında çakışma olasılığı ihmal edilebilir
    man = {}
    for k in liste["kaynaklar"]:
        ad = k["ad"]
        g_txt, g_tsv = os.path.join(a.metin, ad + ".txt"), os.path.join(a.metin, ad + ".koken.tsv")
        c_txt, c_tsv = os.path.join(a.cikti, ad + ".txt"), os.path.join(a.cikti, ad + ".koken.tsv")
        n = tut = 0
        with open(g_txt, "rb") as ft, open(g_tsv, "rb") as fk, open(c_txt, "wb") as ot, open(c_tsv, "wb") as ok:
            for metin, koken in zip(ft, fk):
                n += 1
                anahtar = bytes.fromhex(koken.rstrip(b"\n").rsplit(b"\t", 1)[1].decode())[:16]
                if anahtar in gorulen:
                    continue
                gorulen.add(anahtar)
                ot.write(metin); ok.write(koken); tut += 1
        man[ad] = {"girdi_belge": n, "tutulan": tut, "atilan": n - tut, "bayt": os.path.getsize(c_txt),
                   "txt_sha256": sha256(c_txt), "koken_sha256": sha256(c_tsv)}
        with open(os.path.join(a.cikti, "tekil_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(man, f, indent=2, ensure_ascii=False)
        print(ad, json.dumps(man[ad]), flush=True)


if __name__ == "__main__":
    main()
