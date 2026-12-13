# SPDX-License-Identifier: GPL-3.0-or-later
"""Coder denemesi: kod ağırlıklı küçük karışım ve FIM (fill-in-the-middle) varyantı.

Kullanım: python veri_seti/fim_hazirla.py --cikti ~/odak/fim_deneme

v3 Türkçe x6 hattının (v3_hazirla.py) kaynaklarından ve doğrulama ayrımından yararlanır; yalnız eğitim tarafındaki
belgeler alınır, v3 val dosyaları (val_kod dahil) değerlendirme için dokunulmadan kalır. Belge seçimi tohumludur
(blake2b(belge, anahtar=20261110) < kategori oranı). Hedef token payları: kod ~%40, Türkçe ~%13, İngilizce ~%47.

İki eğitim verisi yazılır (aynı belgeler, aynı sıra):
  A/train.bin  kod ağırlıklı karışım, FIM yok
  B/train.bin  aynısı; kod belgelerinin %50'si (tohumlu) PSM biçiminde: 0x00 önek 0x01 sonek 0x02 orta
FIM işaretleri sözlükte zaten olan ve eğitim metninde hiç geçmeyen 0x00/0x01/0x02 bayt token'larıdır (kimlik 0-2);
belgelerden bu baytlar önce silinir. Kesme noktaları karakter düzeyinde, belge özetinden tohumlanan RNG ile seçilir.
Kodlama v3 x6 BPE'siyle (bpe16k_v3_tr6), satır satır, v3 ile aynı. val.bin ve val_*.bin v3 x6'nın dosyalarına bağdır.
"""
import argparse, hashlib, json, os, random, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v3_hazirla as v3  # noqa: E402

TOHUM = 20261110
ORAN = {"kod": 0.027, "tr": 0.034, "en": 0.0048}   # kaynak baytlarından seçilecek pay (yaklaşık 150M token)
FIM_ORANI = 0.5
PRE, SUF, MID = "\x00", "\x01", "\x02"
SIL = str.maketrans("", "", "\x00\x01\x02")
V3 = os.path.expanduser("~/odak/veri_v3_hazir_tr6")


def anahtar(b, ek=b""):
    return int.from_bytes(hashlib.blake2b(b + ek, digest_size=8, key=str(TOHUM).encode()).digest(), "little") / 2**64


def fim(t, h):
    r = random.Random(h); i, j = sorted(r.randrange(len(t) + 1) for _ in range(2))
    return f"{PRE}{t[:i]}{SUF}{t[j:]}{MID}{t[i:j]}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cikti", required=True); a = ap.parse_args()
    v3.TR_TEKRAR = 1
    kod = v3.kodlayici(os.path.join(V3, "bpe16k_1"))
    for d in ("A", "B"): os.makedirs(os.path.join(a.cikti, d), exist_ok=True)
    fa, fb = (open(os.path.join(a.cikti, d, "train.bin.tmp"), "wb") for d in ("A", "B"))
    say = {"A": {}, "B": {}}; belge = {}; fim_sayi = 0
    def yaz(f, kat, metin, d):
        n = 0
        b = (metin + "\n").encode("utf-8")
        for satir in b.split(b"\n")[:-1]:
            k = np.array(kod(satir + b"\n"), dtype=np.uint16); f.write(k.tobytes()); n += len(k)
        say[d][kat] = say[d].get(kat, 0) + n
    for ad, grup, vv, fab in v3.tum_kaynaklar(V3):
        for dil, t, _ in fab():
            kat = v3.kategori(dil)
            if kat not in ORAN: continue
            b = (t + "\n").encode("utf-8")
            if v3.val_mi(b) or anahtar(b) >= ORAN[kat]: continue
            t = t.translate(SIL).strip()
            if not t: continue
            belge[kat] = belge.get(kat, 0) + 1
            yaz(fa, kat, t, "A")
            if kat == "kod" and anahtar(b, b"fim") < FIM_ORANI:
                fim_sayi += 1; yaz(fb, kat, fim(t, hashlib.sha256(b).digest()), "B")
            else:
                yaz(fb, kat, t, "B")
        print(ad, belge, say["A"], flush=True)
    for f in (fa, fb): f.close()
    for d in ("A", "B"):
        p = os.path.join(a.cikti, d, "train.bin"); os.replace(p + ".tmp", p)
        for x in os.listdir(os.path.join(V3, "veri_bpe")):
            if x.startswith("val") or x.startswith("pencereler"):
                hedef = os.path.join(a.cikti, d, x)
                if not os.path.lexists(hedef): os.symlink(os.path.join(V3, "veri_bpe", x), hedef)
        top = sum(say[d].values())
        man = {"deneme": f"coder FIM {d}", "tohum": TOHUM, "oran": ORAN, "fim_orani": FIM_ORANI if d == "B" else 0,
               "fim_belge": fim_sayi if d == "B" else 0, "belge": belge, "token": top, "kategori_token": say[d],
               "kategori_payi": {k: round(v / top, 4) for k, v in say[d].items()},
               "train_sha256": v3.sha256(p), "bpe_merges_sha256": v3.sha256(os.path.join(V3, "bpe16k_1", "merges.txt")),
               "v3_manifest_sha256": v3.sha256(os.path.join(V3, "veri_bpe", "manifest.json")),
               "val": "v3 x6 val dosyalarına sembolik bağ", "fim_bicimi": "PSM: 0x00 önek 0x01 sonek 0x02 orta"}
        v3.yaz_json(os.path.join(a.cikti, d, "manifest.json"), man)
        print(d, json.dumps(man, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
