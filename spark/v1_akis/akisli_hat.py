"""v1 veri hattının akışlı, az diskli eşdeğeri (Spark: 41 GB boş disk, özgün hat ~95 GB ister).

Kullanım: python akisli_hat.py --depo <v1 depo kopyası> --veri <çıktı klasörü> [--isci 16] [--ham <yerel döküm klasörü>]

Özgün hat: indir.py -> cirrus_metin.py -> tekillestir.py -> hazirla_v1.py -> bpe.py egit -> bpe.py kodla.
Burada dökümler sırayla (kaynaklar_v1.json sırası) HTTP'den akışla okunur ve tek geçişte:
  - cirrus_metin.cikar ile aynı belge süzme/metin (metin/ dosyası yazılmaz, txt/köken sha256'sı akışta hesaplanır),
  - tekillestir ile aynı kaynaklar arası "görülen" kümesi (sha256'nın ilk 16 baytı),
  - hazirla_v1 ile aynı satır işleme (NFC, kırpma, crc32 bölme, Türkçe ×4 ayrı geçişler),
  - eğitim satırları bpe.py'nin BPE sınıfıyla doğrudan uint16'ya kodlanır (ham train.bin yazılmaz).
Diskte kalanlar: veri_bpe16k/train.bin (27.1 GB), veri/val*.bin (0.9 GB), tekil/ Türkçe metinler (1.7 GB;
2.-4. geçişler için), orneklem.bin (crc32 % 400 == 0 eğitim satırları; BPE'yi yeniden üretip kanıtlamak için).
Döküm sha256'sı akışta hesaplanır ve manifestle karşılaştırılır. Kaynak bitince durum kaydedilir; kesilirse
kaldığı kaynaktan sürer. Sonda: val kodlanır, ham train.bin özeti kodlanmış dosya çözülerek hesaplanır
(bayt düzeyi BPE kayıpsızdır), her değer beklenen_v1.json ile karşılaştırılır.
"""
import argparse, collections, gzip, hashlib, io, json, os, pickle, sys, time, unicodedata, urllib.request, zlib
from multiprocessing import Pool
import numpy as np

UA = "ozgur-yapay-zeka/0.1 (tekrarlanabilir egitim verisi; https://github.com/ooguz)"
ESIK = int(0.01 * 2**32)  # hazirla_v1.py --dogrulama_orani varsayılanı
ORNEKLEM = 400            # bpe.py egit --orneklem 400 (hat_bpe16k.sh)
BPE_ = None


def z():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class SurenHTTP(io.RawIOBase):
    """Kopan bağlantıyı Range ile kaldığı yerden sürdüren, okunan baytların sha256'sını tutan akış."""

    def __init__(self, url, boyut):
        self.url, self.boyut, self.pos, self.y, self.kopma = url, boyut, 0, None, 0
        self.h = hashlib.sha256(); self.t0 = time.time(); self.son = 0

    def readable(self):
        return True

    def _ac(self):
        for deneme in range(40):
            try:
                hdr = {"User-Agent": UA}
                if self.pos:
                    hdr["Range"] = f"bytes={self.pos}-"
                y = urllib.request.urlopen(urllib.request.Request(self.url, headers=hdr), timeout=120)
                if self.pos and y.status != 206:
                    y.close(); raise IOError(f"sunucu Range'i kabul etmedi ({y.status})")
                self.y = y; return
            except Exception as e:
                print(f"  {z()} bağlantı hatası ({e}); {min(2 ** deneme, 300)} sn sonra yeniden", flush=True)
                time.sleep(min(2 ** deneme, 300))
        raise SystemExit(f"{self.url}: bağlanılamadı")

    def readinto(self, b):
        if self.pos >= self.boyut:
            return 0
        while True:
            if self.y is None:
                self._ac()
            try:
                n = self.y.readinto(b)
                if not n:
                    raise IOError("bağlantı erken kapandı")
                break
            except Exception as e:
                self.kopma += 1
                print(f"  {z()} okuma kesildi @{self.pos:,} ({e}); sürdürülüyor", flush=True)
                try:
                    self.y.close()
                except Exception:
                    pass
                self.y = None
        self.h.update(memoryview(b)[:n]); self.pos += n
        if self.pos - self.son >= 1 << 30:
            self.son = self.pos; hiz = self.pos / (time.time() - self.t0) / 1e6
            print(f"  {z()} {self.pos / 1e9:.1f}/{self.boyut / 1e9:.1f} GB, {hiz:.1f} MB/s", flush=True)
        return n


class YerelDosya(io.FileIO):
    """Test için: yerel dökümü okurken sha256 tutar (SurenHTTP ile aynı arayüz)."""

    def __init__(self, yol):
        super().__init__(yol, "rb"); self.h = hashlib.sha256(); self.kopma = 0

    def readinto(self, b):
        n = super().readinto(b)
        if n:
            self.h.update(memoryview(b)[:n])
        return n


def isci_baslat(bpe_klasor):
    global BPE_
    from bpe import BPE
    BPE_ = BPE(bpe_klasor)


def kodla_toplu(satirlar):
    # bpe.py kodla ile aynı: satır satır, decode(errors="replace"), uint16. Önbellek yalnızca hız içindir;
    # 16 işçide sınırsız büyürse 64 GiB'ı aşabilir, bu yüzden belli bir boyutta boşaltılır (çıktıyı değiştirmez).
    if len(BPE_.onbellek) > 2_000_000:
        BPE_.onbellek.clear()
    return b"".join(np.array(BPE_.kodla(s.decode("utf-8", errors="replace")), dtype=np.uint16).tobytes() for s in satirlar)


def sha256_dosya(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 24), b""):
            h.update(blok)
    return h.hexdigest()


def satirlar_bellekte(metin):
    """hazirla_v1.satirlar'ın, tekil dosyasındaki tek bir satır (metin + "\\n") için bellek içi karşılığı.
    Metin kipindeki okuma (newline=None) \\r\\n ve \\r'yi \\n'ye çevirip böler; metinde \\r kalabilir."""
    for satir in (metin + "\n").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        satir = unicodedata.normalize("NFC", satir.strip())
        if satir:
            yield (satir + "\n").encode("utf-8")


def satirlar_dosyadan(yol):  # hazirla_v1.satirlar ile aynı
    with open(yol, encoding="utf-8") as f:
        for satir in f:
            satir = unicodedata.normalize("NFC", satir.strip())
            if satir:
                yield (satir + "\n").encode("utf-8")


class Egitim:
    """Eğitim satırlarını sırayla işçilere kodlatır, sırayla yazar; örneklem satırlarını ayırır."""

    def __init__(self, havuz, train, orneklem, toplu_bayt=4 << 20, bekleyen=64):
        self.havuz, self.train, self.ornek = havuz, train, orneklem
        self.toplu, self.n, self.tb, self.bekleyen, self.kuyruk = [], 0, toplu_bayt, bekleyen, collections.deque()

    def ekle(self, b):
        if zlib.crc32(b) % ORNEKLEM == 0:
            self.ornek.write(b)
        self.toplu.append(b); self.n += len(b)
        if self.n >= self.tb:
            self._gonder()

    def _gonder(self):
        if self.toplu:
            self.kuyruk.append(self.havuz.apply_async(kodla_toplu, (self.toplu,)))
            self.toplu, self.n = [], 0
        while len(self.kuyruk) > self.bekleyen:
            self.train.write(self.kuyruk.popleft().get())

    def bosalt(self):
        self._gonder()
        while self.kuyruk:
            self.train.write(self.kuyruk.popleft().get())
        self.train.flush(); self.ornek.flush()


def kaynak_isle(k, akis, gorulen, eg, val, val_dil, tekil_yol):
    """Bir dökümü baştan sona okur: cirrus_metin.cikar + tekillestir + hazirla_v1 1. geçiş."""
    ad_alanlari = k.get("ad_alanlari")
    hm, hk, ht, htk = (hashlib.sha256() for _ in range(4))
    n = mbayt = tut = tbayt = 0; egb = dob = 0
    tekil = open(tekil_yol, "wb") if tekil_yol else None
    f = io.TextIOWrapper(gzip.GzipFile(fileobj=io.BufferedReader(akis, 1 << 22)), encoding="utf-8")
    kimlik = None
    for satir in f:
        d = json.loads(satir)
        if "index" in d:
            kimlik = d["index"].get("_id"); continue
        if ad_alanlari is not None and d.get("namespace") not in ad_alanlari:
            continue
        metin = (d.get("text") or "").replace("\n", " ").strip()
        if not metin:
            continue
        mb = (metin + "\n").encode("utf-8")
        oz = hashlib.sha256(metin.encode()).digest()
        baslik = (d.get("title") or "").replace("\t", " ")
        kb = f"{n}\t{d.get('page_id', kimlik)}\t{d.get('namespace')}\t{baslik}\t{oz.hex()}\n".encode("utf-8")
        hm.update(mb); hk.update(kb); mbayt += len(mb); n += 1
        anahtar = oz[:16]
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar); tut += 1; tbayt += len(mb); ht.update(mb); htk.update(kb)
        if tekil:
            tekil.write(mb)
        for b in satirlar_bellekte(metin):
            if zlib.crc32(b) < ESIK:
                val.write(b); val_dil.write(b); dob += len(b)
            else:
                eg.ekle(b); egb += len(b)
    while akis.readinto(bytearray(1 << 20)):  # gzip sonrası kalan bayt varsa özete kat
        pass
    if tekil:
        tekil.close()
    return {"belge": n, "metin_bayt": mbayt, "metin_txt_sha256": hm.hexdigest(), "metin_koken_sha256": hk.hexdigest(),
            "tutulan": tut, "atilan": n - tut, "tekil_bayt": tbayt, "tekil_txt_sha256": ht.hexdigest(),
            "tekil_koken_sha256": htk.hexdigest(), "egitim_bayt_gecis1": egb, "dogrulama_bayt": dob,
            "dokum_sha256": akis.h.hexdigest(), "kopma": akis.kopma}


def coz_sha(train, merges_klasor, isci_havuzu=None, parca=1 << 24):
    """Kodlanmış train.bin'i bayt dizisine çözüp sha256'sını ve bayt sayısını verir (vektörel)."""
    from bpe import BPE
    tok = BPE(merges_klasor).tok
    L = np.array([len(t) for t in tok], dtype=np.int64); S = np.concatenate([[0], np.cumsum(L)[:-1]])
    buf = np.frombuffer(b"".join(tok), dtype=np.uint8)
    h = hashlib.sha256(); toplam = 0
    m = np.memmap(train, dtype=np.uint16, mode="r")
    for i in range(0, len(m), parca):
        ids = np.asarray(m[i:i + parca], dtype=np.int64)
        ln = L[ids]; tot = int(ln.sum())
        bas = np.repeat(S[ids] - (np.cumsum(ln) - ln), ln)
        out = buf[bas + np.arange(tot)]
        h.update(out.tobytes()); toplam += tot
    return h.hexdigest(), toplam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depo", required=True); ap.add_argument("--veri", required=True)
    ap.add_argument("--beklenen", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "beklenen_v1.json"))
    ap.add_argument("--isci", type=int, default=16); ap.add_argument("--ham")
    ap.add_argument("--merges", help="merges.txt içeren klasör (varsayılan: depo/bpe16k_v1)")
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.depo, "tokenizer"))
    liste = json.load(open(os.path.join(a.depo, "veri_seti/kaynaklar_v1.json"), encoding="utf-8"))
    km = json.load(open(os.path.join(a.depo, "sonuclar/v1_kaynak_manifest.json"), encoding="utf-8"))["dosyalar"]
    bek = json.load(open(a.beklenen, encoding="utf-8"))
    bpe_k = a.merges or os.path.join(a.depo, "bpe16k_v1")
    V = a.veri
    for d in ("veri", "veri_bpe16k", "tekil"):
        os.makedirs(os.path.join(V, d), exist_ok=True)
    msha = sha256_dosya(os.path.join(bpe_k, "merges.txt"))
    print(z(), "merges.txt", msha, "beklenen ile", "AYNI" if msha == bek["veri_bpe16k"]["merges_sha256"] else "FARKLI", flush=True)
    if msha != bek["veri_bpe16k"]["merges_sha256"]:
        raise SystemExit("merges.txt yanlış")
    havuz = Pool(a.isci, initializer=isci_baslat, initargs=(bpe_k,))  # büyük küme yüklenmeden önce çatallan

    dp = os.path.join(V, "durum.pkl")
    yollar = {"train": "veri_bpe16k/train.bin", "orneklem": "orneklem.bin", "val": "veri/val.bin",
              "val_tr": "veri/val_tr.bin", "val_en": "veri/val_en.bin"}
    if os.path.exists(dp):
        durum = pickle.load(open(dp, "rb")); print(z(), "sürdürülüyor; biten:", durum["biten"], flush=True)
    else:
        durum = {"biten": [], "gorulen": set(), "uzunluk": {k: 0 for k in yollar}, "kaynak": {}}
    dosya = {}
    for k, y in yollar.items():
        p = os.path.join(V, y); open(p, "ab").close()
        f = open(p, "r+b"); f.truncate(durum["uzunluk"][k]); f.seek(0, 2); dosya[k] = f
    eg = Egitim(havuz, dosya["train"], dosya["orneklem"])

    def kaydet(etiket):
        eg.bosalt()
        for f in dosya.values():
            f.flush(); os.fsync(f.fileno())
        durum["uzunluk"] = {k: f.tell() for k, f in dosya.items()}; durum["biten"].append(etiket)
        with open(dp + ".tmp", "wb") as f:
            pickle.dump(durum, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(dp + ".tmp", dp)
        json.dump({k: v for k, v in durum.items() if k != "gorulen"}, open(os.path.join(V, "durum.json"), "w"), indent=1)

    kaynaklar = liste["kaynaklar"]
    for k in kaynaklar:  # 1. geçiş: tüm kaynaklar, liste sırasıyla
        ad = k["ad"]
        if ad in durum["biten"]:
            continue
        t0 = time.time(); m = km[ad]
        print(z(), "başla", ad, f"{m['boyut']:,} bayt", flush=True)
        akis = YerelDosya(os.path.join(a.ham, m["dosya"])) if a.ham else SurenHTTP(m["url"], m["boyut"])
        tekil = os.path.join(V, "tekil", ad + ".txt") if k.get("tekrar", 1) > 1 else None
        s = kaynak_isle(k, akis, durum["gorulen"], eg, dosya["val"], dosya["val_" + k["dil"]], tekil)
        s["sure_sn"] = round(time.time() - t0)
        if s["dokum_sha256"] != m["sha256"]:
            raise SystemExit(f"{ad}: döküm sha256 {s['dokum_sha256']} != {m['sha256']} (durum kaydedilmedi; yeniden çalıştırın)")
        if tekil:
            assert sha256_dosya(tekil) == s["tekil_txt_sha256"]
        e = bek["kaynak"].get(ad, {})
        s["karsilastirma"] = {a_: (s[a_] == e.get(a_)) for a_ in ("belge", "metin_bayt", "metin_txt_sha256", "tutulan", "atilan",
                                                                 "tekil_bayt", "tekil_txt_sha256", "dogrulama_bayt")}
        durum["kaynak"][ad] = s
        kaydet(ad)
        print(z(), "bitti", ad, json.dumps(s, ensure_ascii=False), flush=True)

    en_cok = max(k.get("tekrar", 1) for k in kaynaklar)
    for gecis in range(1, en_cok):  # 2.-4. geçiş: yalnızca tekrarlanan kaynaklar, diskteki tekil metinden
        if f"gecis{gecis + 1}" in durum["biten"]:
            continue
        for k in kaynaklar:
            if gecis >= k.get("tekrar", 1):
                continue
            for b in satirlar_dosyadan(os.path.join(V, "tekil", k["ad"] + ".txt")):
                if zlib.crc32(b) >= ESIK:
                    eg.ekle(b)
        kaydet(f"gecis{gecis + 1}")
        print(z(), f"geçiş {gecis + 1}/{en_cok} tamam", flush=True)

    for f in dosya.values():
        f.close()
    if "son" not in durum["biten"]:
        print(z(), "val kodlanıyor", flush=True)
        from bpe import BPE
        bpe = BPE(bpe_k)
        with open(os.path.join(V, "veri/val.bin"), "rb") as f, open(os.path.join(V, "veri_bpe16k/val.bin"), "wb") as o:
            for satir in f:
                o.write(np.array(bpe.kodla(satir.decode("utf-8", errors="replace")), dtype=np.uint16).tobytes())
        print(z(), "özetler ve çözme", flush=True)
        sonuc = {}
        for n in ("val.bin", "val_en.bin", "val_tr.bin"):
            p = os.path.join(V, "veri", n); sonuc["veri/" + n] = [os.path.getsize(p), sha256_dosya(p)]
        for n in ("train.bin", "val.bin"):
            p = os.path.join(V, "veri_bpe16k", n); sonuc["veri_bpe16k/" + n] = [os.path.getsize(p) // 2, os.path.getsize(p), sha256_dosya(p)]
        sonuc["veri/train.bin (çözülerek)"] = list(reversed(coz_sha(os.path.join(V, "veri_bpe16k/train.bin"), bpe_k)))
        egb = {kk["ad"]: durum["kaynak"][kk["ad"]]["egitim_bayt_gecis1"] * kk.get("tekrar", 1) for kk in kaynaklar}
        sonuc["egitim_bayt"] = egb
        kar = {
            "veri/val.bin": sonuc["veri/val.bin"] == bek["veri"]["val.bin"],
            "veri/val_en.bin": sonuc["veri/val_en.bin"] == bek["veri"]["val_en.bin"],
            "veri/val_tr.bin": sonuc["veri/val_tr.bin"] == bek["veri"]["val_tr.bin"],
            "veri/train.bin": sonuc["veri/train.bin (çözülerek)"] == bek["veri"]["train.bin"],
            "veri_bpe16k/train.bin": sonuc["veri_bpe16k/train.bin"] == bek["veri_bpe16k"]["train.bin"],
            "veri_bpe16k/val.bin": sonuc["veri_bpe16k/val.bin"] == bek["veri_bpe16k"]["val.bin"],
            "egitim_bayt": all(egb[x] == bek["kaynak"][x]["egitim_bayt"] for x in egb),
            "kaynaklar": {x: all(durum["kaynak"][x]["karsilastirma"].values()) for x in egb},
        }
        sonuc["karsilastirma"] = kar
        sonuc["HEPSI_AYNI"] = all(v if isinstance(v, bool) else all(v.values()) for v in kar.values())
        json.dump(sonuc, open(os.path.join(V, "akisli_sonuc.json"), "w"), indent=1, ensure_ascii=False)
        print(json.dumps(sonuc, indent=1, ensure_ascii=False))
        print(z(), "HAT_BITTI", "HEPSI_AYNI" if sonuc["HEPSI_AYNI"] else "FARK_VAR", flush=True)
    havuz.close()


if __name__ == "__main__":
    main()
