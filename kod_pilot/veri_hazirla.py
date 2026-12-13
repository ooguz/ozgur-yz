"""Kod modeli Colab pilotu: ~1 milyar token'lık kod ağırlıklı karışım (FIM dosyaya yazılmaz, eğitimde pencere başına uygulanır).

Kullanım: python kod_pilot/veri_hazirla.py --cikti ~/odak/kod_pilot/veri

fim_hazirla.py'nin (Z240 FIM pilotu) büyütülmüş, FIM'siz hali. v3 Türkçe x6 hattının kaynaklarını ve doğrulama ayrımını
kullanır; yalnız eğitim tarafındaki belgeler alınır (v3_hazirla.val_mi). Belge seçimi tohumludur:
blake2b(belge, anahtar=20261113) < kategori oranı. Hedef: kod ~500M, Türkçe ~150M, İngilizce ~350M token (~%50/%15/%35).
Türkçe tekrar edilmez (TR_TEKRAR=1). 0x00/0x01/0x02 baytları belgelerden silinir; bunlar FIM işaretleri (kimlik 0-2).
Kodlama v3 x6 BPE'siyle (bpe16k_1), satır satır, v3 ile aynı. Değerlendirme dosyaları v3 x6'dan kopyalanır (bağ değil),
böylece klasör tek başına paketlenip yüklenebilir.
"""
import argparse, hashlib, json, os, shutil, sys
import numpy as np

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "veri_seti"))
import v3_hazirla as v3  # noqa: E402

TOHUM = 20261113
# Z240 FIM pilotunda (tohum 20261110) 0,027 / 0,034 / 0,0048 oranları 57,5M / 19,9M / 68,6M token verdi.
ORAN = {"kod": 0.235, "tr": 0.256, "en": 0.0245}
SIL = str.maketrans("", "", "\x00\x01\x02")
V3 = os.path.expanduser("~/odak/veri_v3_hazir_tr6")
KOPYA = ["val.bin", "val_kod.bin", "val_tr.bin", "val_en.bin", "pencereler_egitim_ici.npy", "pencereler_son_kod.npy",
         "pencereler_son_tr.npy", "pencereler_son_en.npy"]


def anahtar(b):
    return int.from_bytes(hashlib.blake2b(b, digest_size=8, key=str(TOHUM).encode()).digest(), "little") / 2**64


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cikti", required=True); a = ap.parse_args()
    v3.TR_TEKRAR = 1
    os.makedirs(a.cikti, exist_ok=True)
    kod = v3.kodlayici(os.path.join(V3, "bpe16k_1"))
    p = os.path.join(a.cikti, "train.bin")
    say, belge, kaynak = {}, {}, {}
    with open(p + ".tmp", "wb") as f:
        for ad, grup, vv, fab in v3.tum_kaynaklar(V3):
            for dil, t, _ in fab():
                kat = v3.kategori(dil)
                if kat not in ORAN: continue
                b = (t + "\n").encode("utf-8")
                if v3.val_mi(b) or anahtar(b) >= ORAN[kat]: continue
                t = t.translate(SIL).strip()
                if not t: continue
                n = 0
                for satir in (t + "\n").encode("utf-8").split(b"\n")[:-1]:
                    k = np.array(kod(satir + b"\n"), dtype=np.uint16); f.write(k.tobytes()); n += len(k)
                belge[kat] = belge.get(kat, 0) + 1; say[kat] = say.get(kat, 0) + n; kaynak[ad] = kaynak.get(ad, 0) + n
            print(ad, belge, say, flush=True)
    os.replace(p + ".tmp", p)
    for x in KOPYA:
        shutil.copyfile(os.path.join(V3, "veri_bpe", x), os.path.join(a.cikti, x))
    shutil.copyfile(os.path.join(V3, "val_kod.txt"), os.path.join(a.cikti, "val_kod.txt"))
    os.makedirs(os.path.join(a.cikti, "bpe"), exist_ok=True)
    for x in ("bpe.json", "merges.txt"):
        shutil.copyfile(os.path.join(V3, "bpe16k_1", x), os.path.join(a.cikti, "bpe", x))
    top = sum(say.values())
    man = {"deneme": "kod modeli Colab pilotu", "tohum": TOHUM, "oran": ORAN, "tr_tekrar": 1, "belge": belge, "token": top,
           "kategori_token": say, "kategori_payi": {k: round(v / top, 4) for k, v in say.items()}, "kaynak_token": kaynak,
           "fim": "dosyada yok; eğitimde pencere başına (egit_gpu_kod.py), işaretler 0x00 önek 0x01 sonek 0x02 orta",
           "train_sha256": v3.sha256(p),
           "dosyalar": {x: v3.sha256(os.path.join(a.cikti, x)) for x in KOPYA + ["val_kod.txt", "bpe/bpe.json", "bpe/merges.txt"]},
           "v3_manifest_sha256": v3.sha256(os.path.join(V3, "veri_bpe", "manifest.json")),
           "kod_sha256": v3.sha256(os.path.abspath(__file__)), "v3_hazirla_sha256": v3.sha256(v3.__file__)}
    v3.yaz_json(os.path.join(a.cikti, "manifest.json"), man)
    print(json.dumps(man, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
