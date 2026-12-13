# SPDX-License-Identifier: GPL-3.0-or-later
"""v2 eğitim/doğrulama verisini birleşik metinden (v2_birlestir.py çıktısı) deterministik olarak hazırlar.

Kullanım: python veri_seti/hazirla_v2.py --ayar veri_seti/v2_veri.json --birlesik ~/odak/veri_v2_birlesik --cikti veri_v2/

- Kaynak sırası manifest_v2.json'daki "kaynaklar" sırasıdır (parti 1, 2, 3, 4).
- Satır başına bir belge. Satır işleme hazirla_v1.py ile aynı: NFC, baş/son boşluk kırpma, boş satır atma.
- Bölme belge düzeyinde: crc32(belge satırı) < oran·2^32 ise doğrulama. Belge içi satır sonları birleşik metinde U+2028
  olarak durur; bölme kararından sonra "\\n"'e geri çevrilir, böylece bir belgenin satırları train/val arasında bölünmez.
- Belge dili: parti 1'de kaynak adının ön eki (tr/en), parti 2-4'te köken dosyasının 3. sütunu.
- Türkçe belgeler eğitim verisine "tr_tekrar" kez, ayrı geçişler hâlinde yazılır (hazirla_v1.py'deki gibi önce tüm
  kaynakların 1. geçişi, sonra Türkçe içeren kaynakların 2. geçişi...). Doğrulama her zaman tek kopyadır.
- Çıktılar: train.bin, val.bin (tüm diller), val_<dil>.bin, manifest.json.
"""
import argparse, hashlib, json, os, unicodedata, zlib

AYRAC = " "


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def belgeler(metin, ad, v):
    """(dil, belge baytları) üreteci; belge baytları U+2028'li tek satırdır ("\\n" ile biten)."""
    fk = None if v["parti"] == 1 else open(os.path.join(metin, ad + ".koken.tsv"), encoding="utf-8")
    with open(os.path.join(metin, ad + ".txt"), encoding="utf-8") as f:
        for satir in f:
            dil = ad[:2] if fk is None else fk.readline().split("\t")[2]
            satir = unicodedata.normalize("NFC", satir.strip())
            if satir:
                yield dil, (satir + "\n").encode("utf-8")
    if fk:
        fk.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ayar", required=True); ap.add_argument("--birlesik", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    ayar = json.load(open(a.ayar, encoding="utf-8"))
    mp = os.path.join(a.birlesik, "manifest_v2.json")
    kaynaklar = json.load(open(mp, encoding="utf-8"))["kaynaklar"]
    metin = os.path.join(a.birlesik, "metin")
    tekrar, esik = ayar["tr_tekrar"], int(ayar["dogrulama_orani"] * 2**32)
    os.makedirs(a.cikti, exist_ok=True)
    tr = open(os.path.join(a.cikti, "train.bin"), "wb")
    va = open(os.path.join(a.cikti, "val.bin"), "wb")
    va_dil = {}
    sayim = {ad: {"egitim_bayt": 0, "dogrulama_bayt": 0, "dil_egitim_bayt": {}} for ad in kaynaklar}
    ayrac, sat = AYRAC.encode("utf-8"), b"\n"

    def turkce_var(ad, v):
        return ad.startswith("tr") if v["parti"] == 1 else v["dil_bayt"].get("tr", 0) > 0

    for gecis in range(tekrar):
        for ad, v in kaynaklar.items():
            if gecis and not turkce_var(ad, v):
                continue
            s = sayim[ad]
            for dil, b in belgeler(metin, ad, v):
                if gecis and dil != "tr":
                    continue
                c = b.replace(ayrac, sat)
                if zlib.crc32(b) < esik:
                    if gecis == 0:
                        if dil not in va_dil:
                            va_dil[dil] = open(os.path.join(a.cikti, f"val_{dil}.bin"), "wb")
                        va.write(c); va_dil[dil].write(c); s["dogrulama_bayt"] += len(c)
                else:
                    tr.write(c); s["egitim_bayt"] += len(c)
                    s["dil_egitim_bayt"][dil] = s["dil_egitim_bayt"].get(dil, 0) + len(c)
            print(f"geçiş {gecis + 1}/{tekrar} {ad} tamam", flush=True)
    for f in (tr, va, *va_dil.values()):
        f.close()
    diller = sorted(va_dil)
    dosyalar = ["train.bin", "val.bin"] + [f"val_{d}.bin" for d in diller]
    dil_top = {}
    for s in sayim.values():
        for d, n in s["dil_egitim_bayt"].items():
            dil_top[d] = dil_top.get(d, 0) + n
    toplam = sum(dil_top.values())
    manifest = {
        "ayar": ayar, "ayar_sha256": sha256(a.ayar),
        "birlesik_manifest_sha256": sha256(mp),
        "girdiler": {ad: v["sonra"]["txt_sha256"] for ad, v in kaynaklar.items()},
        "ciktilar": {n: sha256(os.path.join(a.cikti, n)) for n in dosyalar},
        "boyut": {n: os.path.getsize(os.path.join(a.cikti, n)) for n in dosyalar},
        "kaynak": sayim,
        "dil_egitim_bayt": dict(sorted(dil_top.items())),
        "dil_payi_egitim": {d: round(n / toplam, 4) for d, n in sorted(dil_top.items())},
        "normalizasyon": "NFC, satır başı/sonu boşluk kırpma, boş satır atma; U+2028 -> \\n (bölmeden sonra)",
        "bolme": f"crc32(belge satırı, U+2028'li) < {ayar['dogrulama_orani']} * 2^32 ise doğrulama (tek kopya)",
        "tekrar": f"Türkçe belgeler x{tekrar} (ayrı geçişler), diğerleri x1",
    }
    with open(os.path.join(a.cikti, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(json.dumps({k: manifest[k] for k in ("ciktilar", "boyut", "dil_payi_egitim")}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
