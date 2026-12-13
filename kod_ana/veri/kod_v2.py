# SPDX-License-Identifier: GPL-3.0-or-later
"""kod-v2 verisi (235M kod modeli, ~10 milyar token): kod-v1 hattının (kod_veri.py) genişletilmiş sürümü.

Kullanım: python kod_ana/veri/kod_v2.py {dogrula|kodla|sha|bitir} [--cikti ~/odak/kod_v2_veri]
  dogrula  girdi dosyalarının sha256'ları ilgili manifestlerle; kod-v1 val dosyaları ve BPE.
  kodla    seçim + kodlama: train.bin ve val_{rust,python,ts,php}.bin yazılır; kod-v1 val_{debian,kod,tr,en}.bin
           bayt bayt kopyalanır. Kaynak başına token sayıları kodla_ozet.json'a.
  sha      aynı akış, dosya yazmadan yalnız sha256 hesaplar (determinizm denetimi; sha_ozet.json).
  bitir    manifest.json + SHA256SUMS (iki geçişin sha'ları aynı değilse hata).

Tokenizer: kod-v1 32k BPE (merges 61406c44…), yeni BPE yok. Biçim kod-v1 ile aynı (kod_veri.bicimle): kod ve Debian
için <|file_sep|> "yol\\n" metin "\\n" <|endoftext|>, metin kaynakları için metin "\\n" <|endoftext|>.
Seçim (tohum 20261206, belge düzeyinde: blake2b(sha256(kanonik+"\\n"), anahtar=tohum) < oran·2^64):
  v4 paketleri (yalnız ana küme): pypi, tsgit, php tamamı; crates + crates_kurtarma ORAN["crates"] ile örnek.
  Debian: kod-v1 kuralı (izinli lisans + kod_suz) + ayrım listesinde (v3-debian) ana kümede; ORAN["debian"] ile örnek.
          Ek (ek_lisans_duzeltme/son): ayrım listesinde (v3-debian_ek) ana olan 12.531 dosya, kod_suz, tamamı.
  AFP/mathlib4/Metamath: kod-v1'deki gibi x2; sonuclar/copyleft_etki/afp_copyleft_egitimde.tsv'deki 253 belge çıkar.
  Türkçe (tr + OPUS paralel) tamamı x1; İngilizce ORAN["en"] ile örnek. Yazılım belgeleri (v2 cpython, mdn…) ve
  diğer diller alınmaz.
Doğrulama: kod-v1 kaynaklarında v3_hazirla.val_mi olan her belge eğitimden dışlanır (kod-v1 val'leri bayt bayt aynı
  kopyalanır; Debian ekinde de uygulanır). v4
  paketlerinde rust/python/typescript/php dosyalarından belge düzeyinde yeni val (anahtar < VAL_ORAN[dil]), eğitimden
  dışlanır. Birebir tekrar (kanonik sha256) eğitimde bir kez.
"""
import argparse, collections, hashlib, json, os, shutil, subprocess, sys, time, gzip
import multiprocessing as mp
import numpy as np

BURASI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(BURASI, "..", "..")
sys.path[:0] = [os.path.join(R, "veri_seti"), BURASI, os.path.join(BURASI, "..", "tokenizer")]
import v3_hazirla as v3  # noqa: E402
import kod_veri as kv  # noqa: E402

EV = os.path.expanduser("~")
PAKET = os.path.join(EV, "odak/veri_v2/v4_havuz/paket/son"); EK = os.path.join(EV, "odak/veri_v2/v3_havuz/debian/ek_lisans_duzeltme/son")
AYRIM = os.path.join(EV, "odak/veri_v2/ayrim"); KV1 = os.path.join(EV, "odak/kod_ana_veri")
BPE_KL = os.path.join(KV1, "bpe32k_1"); MERGES = "61406c44f10e1b0d5347c3ba8a7688aea4f75fbd3d07c86ed44381656250154a"
PAKET_MAN = "dd2caeb17c394f06591a091b4543748df890b5b7c4def63d68d59b85a2d305d8"
LGPL = os.path.join(R, "sonuclar/copyleft_etki/afp_copyleft_egitimde.tsv")
TOHUM = 20261206
# Oranlar, kod-v1'in ölçülmüş token sayılarından ve v4 sayımından (sonuclar/v4_kod_sayim) hesaplandı (bkz. ozet.md):
#  Debian havuzu (kod-v1 seçimi 0,40659 -> 2,686 mlr) tamamı ~6,606 mlr; hedef 2,0 - ek 0,069 -> 0,2923
#  İngilizce tamamı ~13,764 mlr; hedef 1,1 -> 0,0799.  crates+kurtarma ana 3,679 mlr; hedef 2,0 -> 0,5444
ORAN = {"debian": 0.2923, "en": 0.0799, "crates": 0.5444}
VAL_ORAN = {"rust": 0.00147, "python": 0.00349, "typescript": 0.00438, "php": 0.0076}   # ~5M token / dil
VAL_AD = {"rust": "rust", "python": "python", "typescript": "ts", "php": "php"}
KOPYA_VAL = ["val_debian.bin", "val_kod.bin", "val_tr.bin", "val_en.bin"]
EKO = ["crates", "crates_kurtarma", "pypi", "tsgit", "php"]
TEKRAR = {"debian": 1, "debian_ek": 1, "v4": 1, "kod": 2, "tr": 1, "en": 1}


def anahtar(b, ek=b""):
    return int.from_bytes(hashlib.blake2b(hashlib.sha256(b).digest() + ek, digest_size=8, key=str(TOHUM).encode()).digest(), "little")


def zst(p):
    pr = subprocess.Popen(["zstdcat", p], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="surrogateescape")
    yield from pr.stdout
    assert pr.wait() == 0, p


def ayrim_kume(ad):
    """Ayrım listesi satır sırasıyla: bytearray, 1 = copyleft."""
    out = bytearray()
    for i, s in enumerate(zst(os.path.join(AYRIM, ad + ".tsv.zst"))):
        if i == 0: continue
        out.append(s.rstrip("\n").rsplit("\t", 2)[1] == "copyleft")
    return out


def kaynaklar(gecis, sayac):
    """(kaynak, kat, bas, t, b, hedef_val) - seçilmiş belgeler sırayla. gecis 1: yalnız x2 kaynaklar (kod)."""
    if gecis == 0:
        dk = ayrim_kume("v3-debian")
        for i, (k, t) in enumerate(v3.debian_ham()):
            lis = k[4] if len(k) > 4 else ""
            if not v3.lisans_izinli(lis): continue
            if dk[i]: sayac["debian_ayrim_copyleft"] += 1; continue
            tk = v3.kanonik(t)
            if not tk: continue
            bas = f"{k[1]}/{k[3]}"
            if kv.kod_suz(bas, tk): continue
            b = (tk + "\n").encode("utf-8")
            if anahtar(b) >= ORAN["debian"] * 2**64: continue
            yield "debian", "debian", bas, tk, b, None
        del dk
        ek = ayrim_kume("v3-debian_ek")
        with gzip.open(os.path.join(EK, "debian_ek.jsonl.gz"), "rt", encoding="utf-8", errors="surrogateescape") as fj, \
                open(os.path.join(EK, "debian_ek.koken.tsv"), encoding="utf-8", errors="surrogateescape") as fk:
            for i, (j, ks) in enumerate(zip(fj, fk)):
                if ek[i]: sayac["ek_copyleft"] += 1; continue
                k = ks.rstrip("\n").split("\t"); tk = v3.kanonik(json.loads(j)["metin"])
                if not tk: continue
                bas = f"{k[0]}/{k[2]}"
                if kv.kod_suz(bas, tk): sayac["ek_kod_suz"] += 1; continue
                yield "debian_ek", "debian", bas, tk, (tk + "\n").encode("utf-8"), None
        for eko in EKO:
            with open(os.path.join(PAKET, f"{eko}.ana.koken.tsv"), encoding="utf-8", errors="surrogateescape") as fk:
                for j in zst(os.path.join(PAKET, f"{eko}.ana.jsonl.zst")):
                    k = fk.readline().rstrip("\n").split("\t"); tk = v3.kanonik(json.loads(j)["metin"])
                    if not tk: continue
                    b = (tk + "\n").encode("utf-8"); dil = k[4]
                    if dil in VAL_ORAN and anahtar(b, b"val") < VAL_ORAN[dil] * 2**64:
                        yield f"v4:{eko}", "v4", f"{k[1]}/{k[3]}", tk, b, VAL_AD[dil]; continue
                    if eko.startswith("crates") and anahtar(b) >= ORAN["crates"] * 2**64: continue
                    yield f"v4:{eko}", "v4", f"{k[1]}/{k[3]}", tk, b, None
        for ad, v in v3.v2_kaynaklar():
            tam = "v2:" + ad
            if tam in kv.BELGE: continue
            for dil, t, _ in v3.v2_belgeler(ad, v):
                kat = v3.kategori(dil)
                if kat == "paralel": kat = "tr"
                if kat not in ("tr", "en"): continue
                b = (t + "\n").encode("utf-8")
                if kat == "en" and anahtar(b) >= ORAN["en"] * 2**64: continue
                yield tam, kat, "", t, b, None
    lgpl = {s.split("\t")[1] for s in open(LGPL, encoding="utf-8").read().splitlines()[1:]}
    for ad, v in v3.v3_kaynaklar():
        tam = "v3:" + ad
        if tam in kv.BELGE: continue
        if gecis and ad not in kv.KOD3: continue
        with open(os.path.join(v3.V3_SON, ad + ".jsonl"), encoding="utf-8") as fj, \
                open(os.path.join(v3.V3_SON, ad + ".koken.tsv"), encoding="utf-8") as fk:
            for j, ks in zip(fj, fk):
                p = ks.rstrip("\n").split("\t"); m = json.loads(j)["metin"]
                if ad in KOD3_SET and hashlib.sha256(m.strip().encode("utf-8")).hexdigest() in lgpl:
                    sayac["afp_lgpl"] += gecis == 0; continue
                t = v3.kanonik(m)
                if not t: continue
                b = (t + "\n").encode("utf-8")
                if ad in kv.KOD3: kat, bas = "kod", f"{ad}/{p[1].split('#')[0]}"
                else:
                    kat = v3.kategori(v3.V3_DIL.get(ad) or (p[2] if len(p) > 2 else "?")); bas = ""
                    if kat == "paralel": kat = "tr"
                    if kat not in ("tr", "en"): continue
                    if kat == "en" and anahtar(b) >= ORAN["en"] * 2**64: continue
                yield tam, kat, bas, t, b, None


KOD3_SET = set(kv.KOD3)
_BPE = None


def _bas():
    global _BPE
    from bpe_kod import BPE
    _BPE = BPE(BPE_KL)


def _kodla(parca):
    fs, eot = _BPE.ozel["<|file_sep|>"], _BPE.ozel["<|endoftext|>"]
    return [np.asarray(([fs] if bas else []) + _BPE.kodla(kv.bicimle(None, bas, t)) + [eot], dtype=np.uint16).tobytes() for bas, t in parca]


class Yaz:
    def __init__(s, yol, yaz):
        s.f = open(yol + ".tmp", "wb") if yaz else None; s.yol = yol; s.h = hashlib.sha256(); s.n = 0
    def write(s, b):
        s.h.update(b); s.n += len(b)
        if s.f: s.f.write(b)
    def kapat(s):
        if s.f: s.f.close(); os.replace(s.yol + ".tmp", s.yol)
        return s.h.hexdigest(), s.n


def kodla(a, yaz):
    t0 = time.time(); C = a.cikti
    tr = Yaz(os.path.join(C, "train.bin"), yaz); val = {v: Yaz(os.path.join(C, f"val_{v}.bin"), yaz) for v in VAL_AD.values()}
    gorulen = set(); sayac = collections.Counter(); kay_tok = collections.Counter(); kay_bel = collections.Counter()
    kat_tok = collections.Counter(); val_tok = collections.Counter(); val_bel = collections.Counter()
    with mp.Pool(a.isci, initializer=_bas) as havuz:
        for gecis in range(2):
            def secilen():
                parca = []
                for kay, kat, bas, t, b, vh in kaynaklar(gecis, sayac):
                    if vh is None:
                        # kod-v1 val kuralı (v3 val_mi) kod-v1'den gelen kaynaklara uygulanır; v4 paketleri kod-v1'de yoktu
                        if kat != "v4" and v3.val_mi(b): sayac[f"val_mi_dislanan_{kat}"] += gecis == 0; continue
                        h = hashlib.sha256(b).digest()[:16]
                        if gecis == 0:
                            if h in gorulen: sayac[f"tekrar_{kat}"] += 1; continue
                            gorulen.add(h)
                        elif h not in gorulen: continue
                    parca.append((kay, kat, vh, bas, t))
                    if len(parca) >= 256: yield parca; parca = []
                if parca: yield parca
            meta = []
            def girdi():
                for p in secilen():
                    meta.append([(k, c, v) for k, c, v, _, _ in p]); yield [(bas, t) for _, _, _, bas, t in p]
            for n, sonuc in enumerate(havuz.imap(_kodla, girdi(), chunksize=2)):
                for (kay, kat, vh), by in zip(meta.pop(0), sonuc):
                    nt = len(by) // 2
                    if vh: val[vh].write(by); val_tok[vh] += nt; val_bel[vh] += 1
                    else: tr.write(by); kay_tok[kay] += nt; kay_bel[kay] += 1; kat_tok[kat] += nt
                if n % 4000 == 0:
                    print(f"{'kodla' if yaz else 'sha'} geçiş {gecis} parça {n} token {sum(kat_tok.values())} {time.time() - t0:.0f} s", flush=True)
    trs, trn = tr.kapat(); vs = {v: x.kapat() for v, x in val.items()}
    ozet = {"train_sha256": trs, "train_bayt": trn, "egitim_token": trn // 2, "kategori_token": dict(kat_tok),
            "kaynak_token": dict(kay_tok), "kaynak_belge": dict(kay_bel),
            "val": {f"val_{v}.bin": {"sha256": s, "token": n // 2, "belge": val_bel[v]} for v, (s, n) in vs.items()},
            "sayac": dict(sayac), "oran": ORAN, "val_oran": VAL_ORAN, "tohum": TOHUM, "sure_s": round(time.time() - t0)}
    v3.yaz_json(os.path.join(C, "kodla_ozet.json" if yaz else "sha_ozet.json"), ozet)
    print(json.dumps({"egitim_token": ozet["egitim_token"], "kategori": ozet["kategori_token"], "train_sha256": trs}), flush=True)


def dogrula(a):
    out = {}
    m = json.load(open(os.path.join(PAKET, "manifest.json"))); assert v3.sha256(os.path.join(PAKET, "manifest.json")) == PAKET_MAN
    for eko in EKO:
        for x in ("ana.jsonl.zst", "ana.koken.tsv"):
            s = v3.sha256(os.path.join(PAKET, f"{eko}.{x}")); assert s == m["kaynaklar"][eko][x + "_sha256"], (eko, x); out[f"paket/{eko}.{x}"] = s
    em = json.load(open(os.path.join(EK, "manifest.json")))
    for f in ("debian_ek.jsonl.gz", "debian_ek.koken.tsv"):
        s = v3.sha256(os.path.join(EK, f)); assert s == em[f + "_sha256"]; out["ek/" + f] = s
    for f in ("v3-debian.tsv.zst", "v3-debian_ek.tsv.zst"):
        s = v3.sha256(os.path.join(AYRIM, f)); assert f"{s}  {f}" in open(os.path.join(AYRIM, "SHA256SUMS")).read(); out["ayrim/" + f] = s
    assert v3.sha256(os.path.join(BPE_KL, "merges.txt")) == MERGES
    k1 = dict(reversed(l.split("  ")) for l in open(os.path.join(KV1, "SHA256SUMS")).read().splitlines())
    for f in KOPYA_VAL: assert v3.sha256(os.path.join(KV1, f)) == k1[f], f
    out["lgpl_listesi"] = v3.sha256(LGPL)
    v3.yaz_json(os.path.join(a.cikti, "girdi_dogrulama_ek.json"), out)
    sys.argv = [sys.argv[0]]; v3.dogrula(argparse.Namespace(cikti=a.cikti))   # v2/v3/Debian girdileri (v3 hattıyla aynı)
    print("doğrulama tamam", flush=True)


def bitir(a):
    C = a.cikti; k = json.load(open(os.path.join(C, "kodla_ozet.json"))); s = json.load(open(os.path.join(C, "sha_ozet.json")))
    assert k["train_sha256"] == s["train_sha256"] and all(k["val"][x]["sha256"] == s["val"][x]["sha256"] for x in k["val"]), "geçişler farklı"
    assert v3.sha256(os.path.join(C, "train.bin")) == k["train_sha256"]
    for f in KOPYA_VAL:
        if not os.path.exists(os.path.join(C, f)): shutil.copyfile(os.path.join(KV1, f), os.path.join(C, f))
    gd = json.load(open(os.path.join(C, "girdi_dogrulama.json"))); ge = json.load(open(os.path.join(C, "girdi_dogrulama_ek.json")))
    ks = {}
    for l in open(os.path.join(AYRIM, "kaynak_sinif.tsv"), encoding="utf-8").read().splitlines()[1:]:
        p = l.split("\t"); ks[p[1]] = p[2]
    girdiler = {}
    for ad, h in gd["v2"].items(): girdiler[f"veri_v2_birlesik/metin/{ad}.txt"] = {"sha256": h, "lisans": ks.get(ad, "CC-BY-SA-4.0")}
    for ad, h in gd["v3"].items(): girdiler[f"veri_v2/v3_havuz/tekil_v3/son/{ad}.jsonl"] = {"sha256": h["jsonl_sha256"], "lisans": ks.get(ad, "belge başına (koken / ayrım listesi)")}
    for p, h in gd["debian"].items(): girdiler[f"veri_v2/v3_havuz/debian/tekil_son/{p}"] = {"sha256": h, "lisans": "dosya başına DEP-5; yalnız izinli ve ayrımda ana"}
    for p, h in ge.items():
        lis = {"paket": "dosya başına (koken); yalnız ana küme", "ek": "dosya başına; ayrımda ana", "ayrim": "liste", "lgpl_listesi": "liste"}[p.split("/")[0].split("_")[0] if "/" in p else "lgpl_listesi"]
        girdiler[p] = {"sha256": h, "lisans": lis}
    dosyalar = {f: v3.sha256(os.path.join(C, f)) for f in sorted(os.listdir(C)) if f.endswith(".bin")}
    man = {"ad": "kod-v2", "token_tipi": "uint16", "sozluk": 32768, "bpe_merges_sha256": MERGES, "tohum": TOHUM, "tohum_val": v3.TOHUM,
           "egitim_token": k["egitim_token"], "kategori_token": k["kategori_token"], "kaynak_token": k["kaynak_token"],
           "val": {**{f: {"sha256": dosyalar[f], "kaynak": "kod-v1 (bayt bayt kopya)"} for f in KOPYA_VAL}, **k["val"]},
           "dosyalar": dosyalar, "girdiler": girdiler, "oran": ORAN, "val_oran": VAL_ORAN, "tekrar": TEKRAR, "sayac": k["sayac"],
           "betikler": {os.path.basename(p): v3.sha256(p) for p in (os.path.abspath(__file__), kv.__file__, v3.__file__)},
           "iki_gecis_sha_ayni": True}
    v3.yaz_json(os.path.join(C, "manifest.json"), man)
    with open(os.path.join(C, "SHA256SUMS"), "w") as f:
        for d, h in sorted({**dosyalar, "manifest.json": v3.sha256(os.path.join(C, "manifest.json"))}.items()): f.write(f"{h}  {d}\n")
    print(json.dumps({"egitim_token": k["egitim_token"], "train_sha256": k["train_sha256"]}), flush=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("komut", choices=["dogrula", "kodla", "sha", "bitir"])
    ap.add_argument("--cikti", default=os.path.join(EV, "odak/kod_v2_veri")); ap.add_argument("--isci", type=int, default=3)
    a = ap.parse_args(); os.makedirs(a.cikti, exist_ok=True)
    if a.komut == "dogrula": dogrula(a)
    elif a.komut == "kodla": kodla(a, True)
    elif a.komut == "sha": kodla(a, False)
    else: bitir(a)


if __name__ == "__main__":
    main()
