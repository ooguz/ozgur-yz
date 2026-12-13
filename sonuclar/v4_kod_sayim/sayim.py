# SPDX-License-Identifier: GPL-3.0-or-later
"""v4 paket kodu ve Debian düzeltme eki: salt okunur sayım (belge, bayt, kod-v1 32k BPE token'ı), ana/copyleft ayrı.

Kullanım: systemd-run ... python sonuclar/v4_kod_sayim/sayim.py   (çıktı: bu klasörde sayim.tsv, ozet.json)
- Girdi doğrulaması: paket/son/manifest.json sha256 = dd2caeb1…; manifestteki her dosyanın sha256'sı; ek manifesti.
- Token: kod_ana/tokenizer/bpe_kod.py BPE'si, kod-v1 manifestindeki merges (61406c44…, 32.768 sözlük, FIM ve
  <|file_sep|>/<|endoftext|> özel token'ları dahil). Sayılan: belge metninin kendi token'ları (len(bpe.kodla(metin))).
  kod-v1 biçiminde (<|file_sep|> + "yol\\n" + metin + "\\n" + <|endoftext|>) belge başına ayrıca yol uzunluğu kadar
  token + 2 özel token eklenir; bu ek ayrıca "bicimli_token" olarak raporlanır.
- Dil kırılımı köken dosyasının 5. sütunundan (rust, python, typescript, javascript, php, belge).
- Debian düzeltme eki: kume ve lisans ~/odak/veri_v2/ayrim/v3-debian_ek.tsv.zst'den (satır no + sha256 denetimi).
- kod-v1 copyleft denetimi: kod_ana_veri/debian_paketler.tsv'deki her lisans ifadesi ayrim'in lisans_sinif.py'siyle
  sınıflanır (dosya sayısıyla); satır düzeyindeki denetim sonuclar/copyleft_etki/ (0c50f04).
"""
import collections, gzip, hashlib, importlib.util, json, multiprocessing as mp, os, subprocess, sys, time

EV = os.path.expanduser("~"); R = os.path.join(EV, "odak/ozgur-yz"); OUT = os.path.join(R, "sonuclar/v4_kod_sayim")
P = os.path.join(EV, "odak/veri_v2/v4_havuz/paket/son"); EK = os.path.join(EV, "odak/veri_v2/v3_havuz/debian/ek_lisans_duzeltme/son")
A = os.path.join(EV, "odak/veri_v2/ayrim"); KV = os.path.join(EV, "odak/kod_ana_veri")
MAN_SHA = "dd2caeb17c394f06591a091b4543748df890b5b7c4def63d68d59b85a2d305d8"; MERGES = "61406c44f10e1b0d5347c3ba8a7688aea4f75fbd3d07c86ed44381656250154a"
sys.path.insert(0, os.path.join(R, "kod_ana/tokenizer"))
_BPE = None


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def _bas():
    global _BPE
    from bpe_kod import BPE
    _BPE = BPE(os.path.join(KV, "bpe32k_1"))


def _say(parca):
    out = []
    for dil, yol, m in parca:
        out.append((dil, len(m.encode("utf-8", "surrogatepass")), len(_BPE.kodla(m)), len(_BPE.kodla(yol + "\n")) + 2))
    return out


def akis(jsonl, koken, ac):
    """(dil, yol, metin, ek) parçaları; ac: jsonl satırlarını veren üreteç."""
    with open(koken, encoding="utf-8", errors="surrogateescape") as fk:
        parca = []
        for j in ac(jsonl):
            k = fk.readline().rstrip("\n").split("\t")
            parca.append((k, json.loads(j)["metin"]))
            if len(parca) >= 512: yield parca; parca = []
        if parca: yield parca
        assert fk.readline() == "", koken


def zst(p):
    pr = subprocess.Popen(["zstdcat", p], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="surrogateescape")
    yield from pr.stdout
    assert pr.wait() == 0, p


def gz(p):
    with gzip.open(p, "rt", encoding="utf-8", errors="surrogateescape") as f: yield from f


def main():
    t0 = time.time(); sonuc = {"dogrulama": {}}
    assert sha(os.path.join(P, "manifest.json")) == MAN_SHA
    assert sha(os.path.join(KV, "bpe32k_1/merges.txt")) == MERGES
    man = json.load(open(os.path.join(P, "manifest.json")))
    for eko, v in man["kaynaklar"].items():
        for anahtar in ("ana.jsonl.zst", "ana.koken.tsv", "copyleft.jsonl.zst", "copyleft.koken.tsv"):
            s = sha(os.path.join(P, f"{eko}.{anahtar}")); ok = s == v[anahtar + "_sha256"]
            sonuc["dogrulama"][f"{eko}.{anahtar}"] = ok; assert ok, (eko, anahtar)
    em = json.load(open(os.path.join(EK, "manifest.json")))
    for f in ("debian_ek.jsonl.gz", "debian_ek.koken.tsv"):
        ok = sha(os.path.join(EK, f)) == em[f + "_sha256"]; sonuc["dogrulama"]["ek/" + f] = ok; assert ok
    print("doğrulama tamam", round(time.time() - t0), flush=True)

    satirlar = []   # (eko, kume, dil, belge, bayt, token, bicimli_ek)
    tablo = {}
    with mp.Pool(3, initializer=_bas) as havuz:
        def calis(eko, kume, parcalar, dil_f, yol_f, kume_f=None):
            sayac = collections.defaultdict(lambda: [0, 0, 0, 0])
            def gir():
                for parca in parcalar:
                    yield [(dil_f(k), yol_f(k), m) for k, m in parca]
            ana_parcalar = gir()
            for sonuc_parca in havuz.imap(_say, ana_parcalar, chunksize=4):
                for dil, b, t, e in sonuc_parca:
                    s = sayac[dil]; s[0] += 1; s[1] += b; s[2] += t; s[3] += e
            for dil, (n, b, t, e) in sorted(sayac.items()):
                satirlar.append((eko, kume, dil, n, b, t, e))
            top = [sum(x[i] for x in sayac.values()) for i in range(4)]
            tablo[f"{eko}.{kume}"] = {"belge": top[0], "bayt": top[1], "token": top[2], "bicimli_token": top[2] + top[3],
                                      "bayt_token": round(top[1] / top[2], 4) if top[2] else None}
            print(eko, kume, tablo[f"{eko}.{kume}"], round(time.time() - t0), flush=True)
        for eko in man["kaynaklar"]:
            for kume in ("ana", "copyleft"):
                calis(eko, kume, akis(os.path.join(P, f"{eko}.{kume}.jsonl.zst"), os.path.join(P, f"{eko}.{kume}.koken.tsv"), zst),
                      lambda k: k[4], lambda k: f"{k[1]}/{k[3]}")
        # Debian düzeltme eki: kume ayrim listesinden (satır no), sha256 denetimiyle
        ay = [s.rstrip("\n").split("\t") for s in zst(os.path.join(A, "v3-debian_ek.tsv.zst"))][1:]
        lis_say = {"ana": collections.Counter(), "copyleft": collections.Counter()}; uyusmaz = 0
        gruplar = {"ana": [], "copyleft": []}
        for i, (k, m) in enumerate(x for p in akis(os.path.join(EK, "debian_ek.jsonl.gz"), os.path.join(EK, "debian_ek.koken.tsv"), gz) for x in p):
            sat, h, lis, _, kume, _ = ay[i]; assert int(sat) == i
            uyusmaz += hashlib.sha256(m.encode("utf-8", "surrogatepass")).hexdigest() != h
            lis_say[kume][lis] += 1; gruplar[kume].append((k, m))
        for kume in ("ana", "copyleft"):
            g = gruplar[kume]
            calis("debian_ek", kume, (g[i:i + 512] for i in range(0, len(g), 512)), lambda k: "debian", lambda k: f"{k[0]}/{k[2]}")
        sonuc["debian_ek"] = {"satir": len(ay), "sha_uyusmaz": uyusmaz, "lisans": {c: dict(x.most_common()) for c, x in lis_say.items()}}

    # kod-v1 karışımında copyleft Debian denetimi (paket lisans listesi)
    spec = importlib.util.spec_from_file_location("ls", os.path.join(EV, "odak/veri_v2/betikler/lisans_sinif.py"))
    L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
    cl = []; toplam = 0
    with open(os.path.join(KV, "debian_paketler.tsv"), encoding="utf-8") as f:
        next(f)
        for s in f:
            pk, sr, n, lis = s.rstrip("\n").split("\t")
            for parca in lis.split("; "):
                ad, sayi = parca.rsplit(" (", 1); sayi = int(sayi.rstrip(")")); toplam += sayi
                if L.kume(L.sinif(ad)) == "copyleft": cl.append({"paket": pk, "surum": sr, "lisans": ad, "dosya": sayi, "sinif": L.sinif(ad)})
    sonuc["kod_v1_copyleft_denetimi"] = {"dosya_toplam": toplam, "copyleft_dosya": sum(x["dosya"] for x in cl), "copyleft_kayit": cl,
                                         "satir_duzeyi": "sonuclar/copyleft_etki/etki.json (0c50f04): kod-v1 Debian copyleft 0 / 1.339.609"}
    sonuc["tablo"] = tablo; sonuc["sure_s"] = round(time.time() - t0)
    with open(os.path.join(OUT, "sayim.tsv"), "w", encoding="utf-8") as f:
        f.write("eko\tkume\tdil\tbelge\tbayt\ttoken\tbicimli_ek\n")
        for x in satirlar: f.write("\t".join(map(str, x)) + "\n")
    json.dump(sonuc, open(os.path.join(OUT, "ozet.json"), "w"), indent=1, ensure_ascii=False)
    print("BITTI", sonuc["sure_s"], json.dumps(sonuc["kod_v1_copyleft_denetimi"]["copyleft_dosya"]), flush=True)


if __name__ == "__main__":
    main()
