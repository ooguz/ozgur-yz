"""Copyleft ayrımının (Özcan, 27 Kasım 2026; ~/odak/veri_v2/ayrim/BENIOKU.md) v3 ve kod-v1 eğitim verilerine etkisi.

Kullanım: nice -n 19 ionice -c3 python sonuclar/copyleft_etki/etki.py   (çıktı: sonuclar/copyleft_etki/etki.json)
Yalnız okur: ~/odak/veri_v2 (ayrım listeleri, kaynaklar), ~/odak/veri_v3_hazir_tr6, ~/odak/kod_ana_veri.

Yöntem
- Ayrım listeleri belge başınadır: satir (kaynağın son çıktısındaki 0'dan satır no), sha256 (Debian'da ham metin,
  diğerlerinde metin.strip()), lisans, sinif, kume. Eşleştirme satır numarasıyla yapılır ve her satırda sha256 yeniden
  hesaplanıp listedekiyle karşılaştırılır (uyuşmazlık sayılır).
- v3 (Türkçe x6): Debian örneği debian_ornek.koken.tsv'deki kanonik sha256'larla (son sütun) Debian satırlarına
  bağlanır (aynı kanonik metin birden çok satırda varsa, v3'teki gibi ilk izinli satır). AFP/mathlib4/Metamath
  satırları v3 kuralıyla (kanonik metin boş değil, v3_hazirla.val_mi değil) eğitime girer, x1.
- kod-v1: kod_veri.py'nin seçimi birebir yeniden kurulur: Debian için izinli lisans + kod_suz + anahtar < oran.json
  eşiği + val değil + birebir tekrar değil (Debian ilk sırada); AFP/mathlib4/Metamath için val değil + tekrar değil, x2.
- Token tahmini: v3'te kaynak başına gerçek token/bayt oranı (train.bin.bilgi.json + hazirla_ozet.json); kod-v1'de
  oran.json bayt/token (debian, kod) ve tekrar sayısı. Pay = tahmini token / eğitim token'ı.
- Debian düzeltme eki (v3-debian_ek) v3 ve kod-v1 üretildikten sonra hazırlandı; bu iki veride yoktur, ayrıca sayılmaz.
- Kapsam: copyleft kümesi (güçlü ve zayıf copyleft, GFDL, tanınmayan). CC BY-SA metinler ana kümededir, sayılmaz.
"""
import collections, gzip, hashlib, json, os, subprocess, sys

EV = os.path.expanduser("~"); R = os.path.join(EV, "odak/ozgur-yz"); A = os.path.join(EV, "odak/veri_v2/ayrim")
V3 = os.path.join(EV, "odak/veri_v3_hazir_tr6"); K = os.path.join(EV, "odak/kod_ana_veri")
sys.path[:0] = [os.path.join(R, "veri_seti"), os.path.join(R, "kod_ana/veri")]
import v3_hazirla as v3  # noqa: E402
import kod_veri as kv  # noqa: E402

BEKLENEN = {"v3": "55f97edb0d2b746bd4e4fd8a670e60df31de15c9e316af2fa843b9f01e35152f",
            "kod-v1": "469be9f141f495f0953cb10699137ca0551b449eaaab37e9d23ebee07de018ff"}


def liste(ad):
    """Ayrım listesi: satır -> (sha256, lisans, kume, bayt)."""
    out = []
    p = subprocess.Popen(["zstdcat", os.path.join(A, ad + ".tsv.zst")], stdout=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="surrogateescape")
    next(p.stdout)
    for s in p.stdout:
        i, h, lis, _, kume, b = s.rstrip("\n").split("\t")
        assert int(i) == len(out); out.append((h, lis, kume, int(b)))
    p.wait(); return out


class Sayac:
    def __init__(s): s.belge = 0; s.bayt = 0; s.lisans = collections.Counter(); s.lisans_bayt = collections.Counter(); s.ornek = []
    def ekle(s, lis, b, sha):
        s.belge += 1; s.bayt += b; s.lisans[lis] += 1; s.lisans_bayt[lis] += b
        if len(s.ornek) < 20: s.ornek.append(sha)
    def js(s, tpb=None, tekrar=1, toplam=None):
        d = {"belge": s.belge, "bayt": s.bayt, "lisans_belge": dict(s.lisans.most_common()), "lisans_bayt": dict(s.lisans_bayt.most_common()),
             "ornek_sha256": s.ornek}
        if tpb:
            t = s.bayt * tekrar / tpb; d.update({"tahmini_token": int(t), "tahmini_pay": round(t / toplam, 6) if toplam else None})
        return d


def main():
    sonuc = {"manifest": {"v3": v3.sha256(os.path.join(V3, "veri_bpe/manifest.json")), "kod-v1": v3.sha256(os.path.join(K, "manifest.json"))},
             "ayrim_SHA256SUMS": v3.sha256(os.path.join(A, "SHA256SUMS"))}
    assert sonuc["manifest"]["v3"] == BEKLENEN["v3"] and sonuc["manifest"]["kod-v1"] == BEKLENEN["kod-v1"], sonuc["manifest"]
    tr3 = json.load(open(os.path.join(V3, "veri_bpe/train.bin.bilgi.json"))); hz3 = json.load(open(os.path.join(V3, "hazirla_ozet.json")))
    T3 = tr3["token"]; tpb3 = {k: hz3["kaynak"][k]["egitim_bayt"] / tr3["kaynak_token"][k] for k in tr3["kaynak_token"] if hz3["kaynak"][k]["egitim_bayt"]}
    oran = json.load(open(os.path.join(K, "oran.json"))); TK = json.load(open(os.path.join(K, "kodla_ozet.json")))["egitim_token"]
    esik_deb = oran["esik"]["debian"]

    # --- v3 Debian örneğinin kanonik sha256'ları ---
    v3sec = set()
    with open(os.path.join(V3, "debian_ornek.koken.tsv"), encoding="utf-8") as f:
        for s in f: v3sec.add(bytes.fromhex(s.rstrip("\n").split("\t")[-1]))
    print("v3 debian örnek", len(v3sec), flush=True)

    # --- Debian: tek geçiş ---
    dl = liste("v3-debian"); print("debian listesi", len(dl), flush=True)
    s3, sk = {"ana": Sayac(), "copyleft": Sayac()}, {"ana": Sayac(), "copyleft": Sayac()}
    sk_val = {"ana": Sayac(), "copyleft": Sayac()}
    atanan3 = set(); gorulen_k = set(); uyusmaz = 0; v3_izinsiz = 0
    for i, (k, t) in enumerate(v3.debian_ham()):
        h_ham, lis_a, kume, b_a = dl[i]
        if hashlib.sha256(t.encode("utf-8", "surrogatepass")).hexdigest() != h_ham: uyusmaz += 1
        lis = k[4] if len(k) > 4 else ""
        if not v3.lisans_izinli(lis): continue
        tk = v3.kanonik(t)
        if not tk: continue
        b = (tk + "\n").encode("utf-8"); h = hashlib.sha256(b).digest()
        if h in v3sec and h not in atanan3:          # v3: ilk izinli satır
            atanan3.add(h); s3[kume].ekle(lis_a, len(b), h_ham)
        if kv.kod_suz(f"{k[1]}/{k[3]}", tk) is None and kv.anahtar(b) < esik_deb:   # kod-v1
            if v3.val_mi(b): sk_val[kume].ekle(lis_a, len(b), h_ham)
            elif h[:16] not in gorulen_k:
                gorulen_k.add(h[:16]); sk[kume].ekle(lis_a, len(b), h_ham)
        if i % 1000000 == 0: print("debian", i, flush=True)
    assert len(atanan3) == len(v3sec), (len(atanan3), len(v3sec))
    del dl

    # --- AFP / mathlib4 / Metamath ---
    afp = liste("v3-afp")
    kod3 = {}
    for ad in ("afp", "mathlib4", "metamath"):
        sv3, skv = {"ana": Sayac(), "copyleft": Sayac()}, {"ana": Sayac(), "copyleft": Sayac()}
        uy = 0
        with open(os.path.join(v3.V3_SON, ad + ".jsonl"), encoding="utf-8") as fj:
            for i, j in enumerate(fj):
                m = json.loads(j)["metin"]; hs = hashlib.sha256(m.strip().encode("utf-8")).hexdigest()
                if ad == "afp":
                    h_a, lis, kume, _ = afp[i]; uy += h_a != hs
                else:
                    lis, kume = {"mathlib4": ("Apache-2.0", "ana"), "metamath": ("CC0-1.0", "ana")}[ad]
                tk = v3.kanonik(m)
                if not tk: continue
                b = (tk + "\n").encode("utf-8")
                if v3.val_mi(b): continue
                sv3[kume].ekle(lis, len(b), hs)
                h = hashlib.sha256(b).digest()[:16]
                if h not in gorulen_k: gorulen_k.add(h); skv[kume].ekle(lis, len(b), hs)
        kod3[ad] = {"uyusmaz_sha": uy,
                    "v3": {c: x.js(tpb3.get("v3:" + ad), 1, T3) for c, x in sv3.items()},
                    "kod-v1": {c: x.js(oran["bayt_token"]["kod"], kv.TEKRAR["kod"], TK) for c, x in skv.items()}}
        print(ad, json.dumps({c: (x.belge, x.bayt) for c, x in sv3.items()}), flush=True)

    sonuc["v3"] = {"egitim_token": T3,
                   "debian": {c: x.js(tpb3["debian"], 1, T3) for c, x in s3.items()},
                   "kod_debian_disi": {a: kod3[a]["v3"] for a in kod3},
                   "not": "Debian örneği yalnız izinli lisanslı satırlardan seçildi (v3_hazirla.lisans_izinli); copyleft sayısı teyit içindir"}
    sonuc["kod-v1"] = {"egitim_token": TK,
                       "debian": {c: x.js(oran["bayt_token"]["debian"], kv.TEKRAR["debian"], TK) for c, x in sk.items()},
                       "debian_val": {c: x.js() for c, x in sk_val.items()},
                       "kod": {a: kod3[a]["kod-v1"] for a in kod3},
                       "diger_kaynaklar": "belge/tr/en/paralel kaynakları kaynak_sinif.tsv'de ve belge başına listelerde (LibreTexts, OPUS) ana kümede; copyleft 0"}
    sonuc["debian_sha_uyusmaz"] = uyusmaz; sonuc["afp_sha_uyusmaz"] = kod3["afp"]["uyusmaz_sha"]
    json.dump(sonuc, open(os.path.join(R, "sonuclar/copyleft_etki/etki.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"v3_debian": {c: x.belge for c, x in s3.items()}, "kod_v1_debian": {c: x.belge for c, x in sk.items()},
                      "uyusmaz": uyusmaz}), flush=True)


if __name__ == "__main__":
    main()
