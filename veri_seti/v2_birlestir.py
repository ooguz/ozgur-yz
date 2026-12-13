# SPDX-License-Identifier: GPL-3.0-or-later
"""v2 veri setinin partilerini v1 hattının metin biçiminde tek klasörde birleştirir (hazırlama öncesine kadar).

Kullanım:
  python veri_seti/v2_birlestir.py --v1 ~/odak/veri_v1/tekil --v2 ~/odak/veri_v2 --cikti ~/odak/veri_v2_birlesik
  python veri_seti/v2_birlestir.py ... --ozet_only   # dosya yazmadan yalnızca özetleri hesaplar (determinizm sınaması)

Parti 1 (v1 tekil metni):
  trwiki ve enwiki'ye kaynakça kesim kuralı (arastirma/kaynakca_kalintisi/kaynakca_kesici.py) uygulanır; diğer v1 kaynakları
  değişmeden v1 dosyalarına sembolik bağla gösterilir. Köken dosyasına temizlenmiş metnin sha256'sı son sütun olarak
  eklenir (tekillestir.py son sütunu anahtar olarak kullanır); özgün sha256 bir önceki sütunda kalır.
Parti 2 (veri_v2/yakin_tekil/*.jsonl, belge içi satır sonlarıyla):
  Satır başına bir belge biçimine çevrilir; belge içi "\\n", U+2028 (LINE SEPARATOR) olarak yazılır. Kaynaklarda U+2028/
  U+2029 ve "\\r" hiç geçmiyor (denetlenir), bu yüzden dönüşüm tersinirdir: hazırlama adımı U+2028'i "\\n"'e geri çevirmelidir.
Parti 3 (veri_v2/son/libretexts-*.jsonl): parti 2 ile aynı dönüşüm; belge başına lisans köken dosyasında.
Parti 4 (ParlaMint-TR 4.1, veri_v2/parlamint_tr/acik/ParlaMint-TR.txt, CC BY 4.0):
  Konuşma başına bir belge; yalnızca konuşma metni alınır (konuşmacı, parti vb. üst veri metne katılmaz, kimlik köken
  dosyasında). Dosyalar yıl/dosya adına göre sıralı okunur. Önce birebir (metnin sha256'sı), sonra MinHash yakın-kopya
  kontrolü (veri_v2/betikler/yakin_tekil.py ile aynı parametreler) mevcut Türkçe veriye ve ParlaMint'in kendi önceki
  belgelerine karşı yapılır; eşleşen ParlaMint belgesi atılır, mevcut veri değişmez.
Çıktı: <cikti>/metin/<ad>.txt + <ad>.koken.tsv ve <cikti>/manifest_v2.json.
"""
import argparse, hashlib, json, os, sys, unicodedata
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "arastirma", "kaynakca_kalintisi"))
from kaynakca_kesici import temizle  # noqa: E402

AYRAC = " "
KESILECEK = ("trwiki", "enwiki")
V1_SIRA = ["trwiki", "trwikisource", "trwiktionary", "trwikibooks", "trwikiquote", "trwikinews", "trwikivoyage",
           "enwiki", "enwikisource", "enwiktionary", "enwikibooks", "enwikiquote", "enwikinews", "enwikivoyage"]
TR_TEKRAR = 5


def sha256_dosya(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


class Yazici:
    """Dosyaya yazar ya da (ozet_only) yalnızca sha256 ve boyut tutar."""
    def __init__(self, yol, yaz):
        self.f = open(yol, "wb") if yaz else None
        self.h = hashlib.sha256(); self.n = 0
    def write(self, b):
        self.h.update(b); self.n += len(b)
        if self.f: self.f.write(b)
    def kapat(self):
        if self.f: self.f.close()
        return self.h.hexdigest(), self.n


def parti1(v1, metin, yaz):
    sonuc = {}
    for ad in V1_SIRA:
        g_txt, g_tsv = os.path.join(v1, ad + ".txt"), os.path.join(v1, ad + ".koken.tsv")
        once = {"belge": 0, "bayt": os.path.getsize(g_txt), "txt_sha256": sha256_dosya(g_txt)}
        if ad not in KESILECEK:
            if yaz:
                for uz in (".txt", ".koken.tsv"):
                    hedef = os.path.join(metin, ad + uz)
                    if not os.path.lexists(hedef):
                        os.symlink(os.path.join(v1, ad + uz), hedef)
            with open(g_txt, "rb") as f:
                once["belge"] = sum(1 for _ in f)
            sonuc[ad] = {"parti": 1, "islem": "değişmedi (v1 dosyasına bağ)", "once": once, "sonra": dict(once)}
            print(ad, "bağ", flush=True)
            continue
        ot = Yazici(os.path.join(metin, ad + ".txt"), yaz); ok = Yazici(os.path.join(metin, ad + ".koken.tsv"), yaz)
        n = tut = kesilen = 0
        with open(g_txt, encoding="utf-8") as ft, open(g_tsv, encoding="utf-8") as fk:
            for satir, koken in zip(ft, fk):
                n += 1
                t = satir.rstrip("\n"); temiz = temizle(t)
                if not temiz.strip():
                    continue
                kesilen += temiz != t
                ot.write((temiz + "\n").encode("utf-8"))
                p = koken.rstrip("\n").split("\t")
                p[0] = str(tut)
                ok.write(("\t".join(p) + "\t" + hashlib.sha256(temiz.encode("utf-8")).hexdigest() + "\n").encode("utf-8"))
                tut += 1
        once["belge"] = n
        th, tb = ot.kapat(); kh, _ = ok.kapat()
        sonuc[ad] = {"parti": 1, "islem": "kaynakça kesimi", "once": once,
                     "sonra": {"belge": tut, "bayt": tb, "txt_sha256": th, "koken_sha256": kh},
                     "kesilen_belge": kesilen, "bos_kalip_atilan": n - tut}
        print(ad, json.dumps(sonuc[ad]), flush=True)
    return sonuc


def parti2(v2, metin, yaz):
    yt = os.path.join(v2, "yakin_tekil")
    ytm = json.load(open(os.path.join(yt, "yakin_tekil_manifest.json"), encoding="utf-8"))
    m2 = json.load(open(os.path.join(v2, "manifest_parti2.json"), encoding="utf-8"))
    lisans = {k["ad"]: k for k in m2["kaynaklar"]}
    sonuc = {}
    for ad in ytm["sira"]:
        g_j, g_k = os.path.join(yt, ad + ".jsonl"), os.path.join(yt, ad + ".koken.tsv")
        assert sha256_dosya(g_j) == ytm["kaynaklar"][ad]["jsonl_sha256"], ad
        ot = Yazici(os.path.join(metin, ad + ".txt"), yaz); ok = Yazici(os.path.join(metin, ad + ".koken.tsv"), yaz)
        n = 0; diller = {}
        with open(g_j, encoding="utf-8") as fj, open(g_k, encoding="utf-8") as fk:
            for satir, koken in zip(fj, fk):
                t = json.loads(satir)["metin"]
                assert AYRAC not in t and " " not in t and "\r" not in t, (ad, n)
                tek = unicodedata.normalize("NFC", t).strip().replace("\n", AYRAC)
                if not tek:
                    continue
                ot.write((tek + "\n").encode("utf-8"))
                p = koken.rstrip("\n").split("\t")
                diller[p[2]] = diller.get(p[2], 0) + len((tek + "\n").encode("utf-8"))
                p[0] = str(n)
                ok.write(("\t".join(p) + "\t" + hashlib.sha256(tek.encode("utf-8")).hexdigest() + "\n").encode("utf-8"))
                n += 1
        th, tb = ot.kapat(); kh, _ = ok.kapat()
        l = lisans[ad]
        ldir = os.path.join(v2, "lisanslar", ad)
        ldosyalar = sorted(os.path.relpath(os.path.join(k, f), ldir) for k, _, fs in os.walk(ldir) for f in fs)
        sonuc[ad] = {"parti": 2, "islem": "jsonl -> satır başına belge (\\n -> U+2028)",
                     "girdi_jsonl_sha256": ytm["kaynaklar"][ad]["jsonl_sha256"],
                     "sonra": {"belge": n, "bayt": tb, "txt_sha256": th, "koken_sha256": kh},
                     "dil_bayt": diller, "lisans": l["lisans"], "url": l["url"], "ref": l["ref"], "commit": l["commit"],
                     "lisans_dosyalari": {f: sha256_dosya(os.path.join(ldir, f)) for f in ldosyalar}}
        print(ad, n, tb, flush=True)
    return sonuc


def parti3(v2, metin, yaz):
    """LibreTexts: veri_v2/son/libretexts-*.jsonl (parti 2 git kaynaklarıyla birlikte yakın-kopya tekilleştirilmiş).
    Belge başına lisans köken dosyasının 4. sütununda (license:ccby / ccbysa / publicdomain)."""
    son = os.path.join(v2, "son")
    sm = json.load(open(os.path.join(son, "yakin_tekil_manifest.json"), encoding="utf-8"))
    ytm = json.load(open(os.path.join(v2, "yakin_tekil", "yakin_tekil_manifest.json"), encoding="utf-8"))["kaynaklar"]
    # son/ içindeki parti 2 dosyaları yakin_tekil/ ile aynı olmalı (LibreTexts eklenmesi git kaynaklarından belge atmadı)
    for ad, k in ytm.items():
        assert sm["kaynaklar"][ad]["jsonl_sha256"] == k["jsonl_sha256"], ad
    sonuc = {}
    for ad in [a for a in sm["sira"] if a.startswith("libretexts-")]:
        g_j, g_k = os.path.join(son, ad + ".jsonl"), os.path.join(son, ad + ".koken.tsv")
        assert sha256_dosya(g_j) == sm["kaynaklar"][ad]["jsonl_sha256"], ad
        ot = Yazici(os.path.join(metin, ad + ".txt"), yaz); ok = Yazici(os.path.join(metin, ad + ".koken.tsv"), yaz)
        n = 0; diller = {}; lisans = {}
        with open(g_j, encoding="utf-8") as fj, open(g_k, encoding="utf-8") as fk:
            for satir, koken in zip(fj, fk):
                t = json.loads(satir)["metin"]
                assert AYRAC not in t and "\u2029" not in t and "\r" not in t, (ad, n)
                tek = unicodedata.normalize("NFC", t).strip().replace("\n", AYRAC)
                if not tek:
                    continue
                b = (tek + "\n").encode("utf-8")
                ot.write(b)
                p = koken.rstrip("\n").split("\t")
                diller[p[2]] = diller.get(p[2], 0) + len(b)
                lisans[p[3]] = lisans.get(p[3], 0) + 1
                p[0] = str(n)
                ok.write(("\t".join(p) + "\t" + hashlib.sha256(tek.encode("utf-8")).hexdigest() + "\n").encode("utf-8"))
                n += 1
        th, tb = ot.kapat(); kh, _ = ok.kapat()
        sonuc[ad] = {"parti": 3, "islem": "jsonl -> satır başına belge (\\n -> U+2028)",
                     "girdi_jsonl_sha256": sm["kaynaklar"][ad]["jsonl_sha256"],
                     "sonra": {"belge": n, "bayt": tb, "txt_sha256": th, "koken_sha256": kh},
                     "dil_bayt": diller, "lisans_belge": lisans,
                     "lisans": "sayfa başına (köken sütun 4): CC BY / CC BY-SA / kamu malı; NC, ND ve GFDL dışarıda"}
        print(ad, n, tb, flush=True)
    return sonuc


# Yakın-kopya: veri_v2/betikler/yakin_tekil.py ile aynı (5 sözcüklük shingle, blake2b-64, 128 permütasyon, 32x4 LSH).
MH_K, MH_B, MH_R, MH_N, MH_TOHUM, MH_ESIK = 128, 32, 4, 5, 20261018, 0.8
_mh_rng = np.random.default_rng(MH_TOHUM)
MH_A = _mh_rng.integers(0, 2**63, MH_K, dtype=np.uint64) * np.uint64(2) + np.uint64(1)
MH_C = _mh_rng.integers(0, 2**63, MH_K, dtype=np.uint64)


def minhash(t):
    """Metnin MinHash imzası (uint32 x 128); MH_N sözcükten kısa metinde None (karşılaştırılmaz)."""
    w = t.lower().split()
    if len(w) < MH_N:
        return None
    s = np.unique(np.fromiter((int.from_bytes(hashlib.blake2b(" ".join(w[i:i + MH_N]).encode(), digest_size=8).digest(), "little")
                               for i in range(len(w) - MH_N + 1)), dtype=np.uint64))
    imza = None
    for p0 in range(0, len(s), 65536):
        h = ((s[p0:p0 + 65536, None] * MH_A[None, :] + MH_C[None, :]) >> np.uint64(32)).min(axis=0)
        imza = h if imza is None else np.minimum(imza, h)
    return imza.astype(np.uint32)


def parlamint_belgeler(kok):
    """(dosya, konuşma kimliği, metin) üreteci; yıl klasörleri ve dosyalar ada göre sıralı, satırlar dosya sırasıyla."""
    for yil in sorted(d for d in os.listdir(kok) if os.path.isdir(os.path.join(kok, d))):
        for ad in sorted(f for f in os.listdir(os.path.join(kok, yil)) if f.endswith(".txt") and not f.endswith("-meta.txt")):
            with open(os.path.join(kok, yil, ad), encoding="utf-8") as f:
                for satir in f:
                    kimlik, t = satir.rstrip("\n").split("\t", 1)
                    yield f"{yil}/{ad}", kimlik, t


def parti4(v2, metin, mevcut_tr, yaz):
    """ParlaMint-TR. mevcut_tr: karşılaştırılacak Türkçe belgelerin (txt yolu, dil süzgeci için köken yolu ya da None) listesi."""
    pm = os.path.join(v2, "parlamint_tr")
    pman = json.load(open(os.path.join(pm, "manifest.json"), encoding="utf-8"))
    assert sha256_dosya(os.path.join(pm, pman["dosya"])) == pman["sha256"]
    kok = os.path.join(pm, "acik", "ParlaMint-TR.txt")
    # 1) Mevcut Türkçe belgeler: birebir anahtarlar ve MinHash imzaları (bunlar hiç atılmaz)
    gorulen = set(); imzalar = []; mevcut_sayim = {}
    for txt, koken in mevcut_tr:
        n = 0
        fk = open(koken, encoding="utf-8") if koken else None
        with open(txt, encoding="utf-8") as ft:
            for satir in ft:
                if fk and fk.readline().split("\t")[2] != "tr":
                    continue
                t = satir.rstrip("\n")
                gorulen.add(hashlib.sha256(t.encode("utf-8")).digest()[:16])
                imza = minhash(t)
                if imza is not None:
                    imzalar.append(imza)
                n += 1
        if fk: fk.close()
        mevcut_sayim[os.path.basename(txt)[:-4]] = n
        print("parti 4 mevcut:", os.path.basename(txt), n, flush=True)
    n_mevcut = len(imzalar)
    # 2) ParlaMint belgeleri: dönüşüm, birebir kontrol, imza
    belgeler = []  # (dosya, kimlik, tek, imza indeksi ya da -1)
    gorulen_pm = set()
    birebir_mevcut = birebir_ic = bos = 0
    for dosya, kimlik, t in parlamint_belgeler(kok):
        assert AYRAC not in t and " " not in t and "\r" not in t, (dosya, kimlik)
        tek = unicodedata.normalize("NFC", t).strip().replace("\n", AYRAC)
        if not tek:
            bos += 1; continue
        a = hashlib.sha256(tek.encode("utf-8")).digest()[:16]
        if a in gorulen:
            birebir_mevcut += 1; continue
        if a in gorulen_pm:
            birebir_ic += 1; continue
        gorulen_pm.add(a)
        imza = minhash(tek)
        if imza is not None:
            imzalar.append(imza); belgeler.append((dosya, kimlik, tek, len(imzalar) - 1))
        else:
            belgeler.append((dosya, kimlik, tek, -1))
    print("parti 4: ParlaMint belgeleri okundu", len(belgeler), flush=True)
    # 3) LSH: her bantta aynı anahtarı paylaşan imzalar; atılmamış en küçük indeksli adayla Jaccard >= eşik ise at
    S = np.stack(imzalar) if imzalar else np.zeros((0, MH_K), np.uint32)
    gruplar = []  # her bant için: indeks -> aynı kovadaki indekslerin sıralı dizisi (yalnızca boyu > 1 olanlar)
    for bi in range(MH_B):
        anahtar = np.ascontiguousarray(S[:, bi * MH_R:(bi + 1) * MH_R]).view(np.dtype((np.void, 4 * MH_R))).ravel()
        sira = np.argsort(anahtar, kind="stable")
        sk = anahtar[sira]
        sinir = np.flatnonzero(np.r_[True, sk[1:] != sk[:-1], True])
        g = {}
        for s0, s1 in zip(sinir[:-1], sinir[1:]):
            if s1 - s0 > 1 and sira[s1 - 1] >= n_mevcut:
                uye = np.sort(sira[s0:s1])
                for i in uye[uye >= n_mevcut]:
                    g[int(i)] = uye
        gruplar.append(g)
    atildi = np.zeros(len(S), dtype=bool)
    yakin = {}
    for _, _, _, i in belgeler:
        if i < 0:
            continue
        aday = set()
        for g in gruplar:
            uye = g.get(i)
            if uye is not None:
                aday.update(int(c) for c in uye[uye < i])
        for c in sorted(aday):
            if atildi[c]:
                continue
            jac = float(np.mean(S[c] == S[i]))
            if jac >= MH_ESIK:
                atildi[i] = True; yakin[i] = (c, jac); break
    # 4) Yazım
    ad = "parlamint-tr"
    ot = Yazici(os.path.join(metin, ad + ".txt"), yaz); ok = Yazici(os.path.join(metin, ad + ".koken.tsv"), yaz)
    n = yakin_mevcut = yakin_ic = 0
    for dosya, kimlik, tek, i in belgeler:
        if i >= 0 and atildi[i]:
            if yakin[i][0] < n_mevcut: yakin_mevcut += 1
            else: yakin_ic += 1
            continue
        ot.write((tek + "\n").encode("utf-8"))
        ok.write(f"{n}\t{kimlik}\ttr\tlicense:ccby\t{dosya}\t{hashlib.sha256(tek.encode('utf-8')).hexdigest()}\n".encode("utf-8"))
        n += 1
    th, tb = ot.kapat(); kh, _ = ok.kapat()
    sonuc = {ad: {"parti": 4, "islem": "konuşma başına belge (yalnız metin), birebir + MinHash yakın-kopya kontrolü",
                  "kaynak": pman["kaynak"], "handle": pman["handle"], "girdi_tgz_sha256": pman["sha256"],
                  "parlamint_manifest_sha256": sha256_dosya(os.path.join(pm, "manifest.json")),
                  "lisans": "CC BY 4.0", "lisans_kopyasi_sha256": pman["lisans_kopyasi_sha256"],
                  "girdi_konusma": pman["icerik"]["konusma"], "bos_atilan": bos,
                  "birebir_atilan": birebir_mevcut + birebir_ic,
                  "yakin_atilan_mevcut_turkceye": yakin_mevcut, "yakin_atilan_parlamint_ici": yakin_ic,
                  "karsilastirilan_mevcut_turkce": mevcut_sayim,
                  "yakin_kopya": {"esik": MH_ESIK, "perm": MH_K, "bant": MH_B, "satir": MH_R, "shingle": MH_N, "tohum": MH_TOHUM,
                                  "numpy": np.__version__},
                  "sonra": {"belge": n, "bayt": tb, "txt_sha256": th, "koken_sha256": kh},
                  "dil_bayt": {"tr": tb}}}
    print(ad, json.dumps(sonuc[ad], ensure_ascii=False), flush=True)
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1", required=True); ap.add_argument("--v2", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--ozet_only", action="store_true")
    ap.add_argument("--parti1_onbellek", help="önceki koşunun parti 1 sonucu (JSON); çıktı dosyalarının sha256'sı yeniden doğrulanır")
    a = ap.parse_args()
    yaz = not a.ozet_only
    metin = os.path.join(a.cikti, "metin")
    if yaz:
        os.makedirs(metin, exist_ok=True)
    if a.parti1_onbellek:
        p1 = json.load(open(a.parti1_onbellek, encoding="utf-8"))
        for ad in KESILECEK:  # önbellek yalnızca yazılmış çıktılar onunla eşleşiyorsa kullanılır
            assert sha256_dosya(os.path.join(metin, ad + ".txt")) == p1[ad]["sonra"]["txt_sha256"], ad
            assert sha256_dosya(os.path.join(metin, ad + ".koken.tsv")) == p1[ad]["sonra"]["koken_sha256"], ad
        print("parti 1 önbellekten, çıktı özetleri doğrulandı", flush=True)
    else:
        p1 = parti1(a.v1, metin, yaz)
        if yaz:
            with open(os.path.join(a.cikti, "parti1_sonuc.json"), "w", encoding="utf-8") as f:
                json.dump(p1, f, indent=2, ensure_ascii=False)
    p2 = parti2(a.v2, metin, yaz)
    p3 = parti3(a.v2, metin, yaz)
    # Parti 4'ün karşılaştırılacağı Türkçe: parti 1'in tr* kaynakları (tümü) + parti 2/3'te dili "tr" olan belgeler
    mevcut_tr = [(os.path.join(metin, k + ".txt"), None) for k in p1 if k.startswith("tr")] + \
        [(os.path.join(metin, k + ".txt"), os.path.join(metin, k + ".koken.tsv"))
         for k, v in list(p2.items()) + list(p3.items()) if v["dil_bayt"].get("tr", 0)]
    p4 = parti4(a.v2, metin, mevcut_tr, yaz)
    tr = sum(v["sonra"]["bayt"] for k, v in p1.items() if k.startswith("tr")) + \
        sum(v["dil_bayt"].get("tr", 0) for v in list(p2.values()) + list(p3.values()) + list(p4.values()))
    toplam = sum(v["sonra"]["bayt"] for v in list(p1.values()) + list(p2.values()) + list(p3.values()) + list(p4.values()))
    diger = toplam - tr
    man = {"surum": "v2-ara (parti 1 + parti 2 + parti 3 LibreTexts + parti 4 ParlaMint-TR, hazırlama öncesi)",
           "son_manifest_sha256": sha256_dosya(os.path.join(a.v2, "son", "yakin_tekil_manifest.json")),
           "lt_metin_manifest_sha256": sha256_dosya(os.path.join(a.v2, "lt_metin", "lt_metin_manifest.json")),
           "manifest_parti2_sha256": sha256_dosya(os.path.join(a.v2, "manifest_parti2.json")),
           "yakin_tekil_manifest_sha256": sha256_dosya(os.path.join(a.v2, "yakin_tekil", "yakin_tekil_manifest.json")),
           "parlamint_manifest_sha256": sha256_dosya(os.path.join(a.v2, "parlamint_tr", "manifest.json")),
           "satir_ici_ayrac": "U+2028 (parti 2, 3 ve 4'te belge içi satır sonu; ParlaMint düz metninde konuşma içi satır sonu yok)",
           "kaynaklar": {**p1, **p2, **p3, **p4},
           "toplam_bayt": toplam, "turkce_bayt": tr,
           "turkce_payi_tekrarsiz": round(tr / toplam, 4),
           "turkce_tekrar": TR_TEKRAR,
           "turkce_payi_tekrarli": round(TR_TEKRAR * tr / (TR_TEKRAR * tr + diger), 4),
           "dahil_degil": ["libretexts_gfdl (eğitim dışı)", "Common Corpus (karar: dahil edilmedi)"]}
    if yaz:
        with open(os.path.join(a.cikti, "manifest_v2.json"), "w", encoding="utf-8") as f:
            json.dump(man, f, indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("toplam_bayt", "turkce_bayt", "turkce_payi_tekrarsiz", "turkce_payi_tekrarli")}))
    print("OZET", hashlib.sha256(json.dumps(man["kaynaklar"], sort_keys=True).encode()).hexdigest())


if __name__ == "__main__":
    main()
