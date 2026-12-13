"""Deterministik bayt düzeyi BPE tokenizer: eğitim, kodlama, çözme.

Eğitim:  python bpe.py egit --girdi veri/train.bin --cikti bpe/ --sozluk 8192 [--orneklem 16]
Kodlama: python bpe.py kodla --bpe bpe/ --girdi veri/ --cikti veri_bpe/

Her adım deterministiktir: ön bölme sabit bir düzenli ifadeyle yapılır, örneklem satırın
CRC32 özetine göre seçilir, eşit sayılı çiftler bayt sırasına göre çözülür. Aynı girdi ve
parametreler her yerde aynı birleştirme listesini (merges.txt) ve aynı özeti verir.
"""
import argparse, hashlib, heapq, json, os, re, zlib
from collections import Counter, defaultdict
import numpy as np

# Harf dizileri (önündeki boşlukla), 1-3 haneli sayılar, noktalama dizileri, boşluklar.
ON_BOLME = re.compile(r" ?[^\W\d_]+| ?\d{1,3}| ?[^\s\w]+|\s+|_+")


def parcala(metin):
    return [p.encode("utf-8") for p in ON_BOLME.findall(metin)]


def sha256_dosya(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def kelime_say(yol, orneklem):
    """train.bin satırlarından crc32 % orneklem == 0 olanlarının parça sıklıkları."""
    sayac = Counter()
    with open(yol, "rb") as f:
        for satir in f:
            if zlib.crc32(satir) % orneklem:
                continue
            sayac.update(parcala(satir.decode("utf-8", errors="replace")))
    return sayac


def egit(a):
    sayac = kelime_say(a.girdi, a.orneklem)
    # Kelimeler bayt sırasına göre: dizinler ve dolayısıyla tüm sonuç deterministik.
    kelimeler = sorted(sayac)
    frek = [sayac[k] for k in kelimeler]
    dizi = [list(k) for k in kelimeler]  # her kelime: token kimlikleri listesi
    tok = [bytes([i]) for i in range(256)]  # kimlik -> bayt dizisi

    cift = defaultdict(int)
    nerede = defaultdict(set)
    for wi, s in enumerate(dizi):
        for x, y in zip(s, s[1:]):
            cift[(x, y)] += frek[wi]
            nerede[(x, y)].add(wi)

    def anahtar(p):
        # En sık çift önce; eşitlikte bayt dizileri sözlük sırasında küçük olan.
        return (-cift[p], tok[p[0]], tok[p[1]], p)

    yigin = [anahtar(p) for p in cift]
    heapq.heapify(yigin)
    birlesimler = []
    while len(tok) < a.sozluk and yigin:
        neg, _, _, p = heapq.heappop(yigin)
        if cift.get(p, 0) != -neg or -neg < 2:
            continue  # bayat kayıt
        yeni = len(tok)
        tok.append(tok[p[0]] + tok[p[1]])
        birlesimler.append(p)
        degisen = set()
        for wi in sorted(nerede.pop(p, ())):
            s, f = dizi[wi], frek[wi]
            for x, y in zip(s, s[1:]):
                cift[(x, y)] -= f
                degisen.add((x, y))
                nerede[(x, y)].discard(wi)
            yeni_s, i = [], 0
            while i < len(s):
                if i + 1 < len(s) and s[i] == p[0] and s[i + 1] == p[1]:
                    yeni_s.append(yeni); i += 2
                else:
                    yeni_s.append(s[i]); i += 1
            dizi[wi] = yeni_s
            for x, y in zip(yeni_s, yeni_s[1:]):
                cift[(x, y)] += f
                degisen.add((x, y))
                nerede[(x, y)].add(wi)
        cift.pop(p, None)
        for q in sorted(degisen):
            if cift.get(q, 0) > 0:
                heapq.heappush(yigin, anahtar(q))
            else:
                cift.pop(q, None); nerede.pop(q, None)

    os.makedirs(a.cikti, exist_ok=True)
    mp = os.path.join(a.cikti, "merges.txt")
    with open(mp, "w") as f:
        for x, y in birlesimler:
            f.write(f"{x} {y}\n")
    bilgi = {
        "sozluk_boyutu": len(tok), "birlesim": len(birlesimler),
        "girdi": os.path.basename(a.girdi), "girdi_sha256": sha256_dosya(a.girdi),
        "orneklem": f"crc32(satır) % {a.orneklem} == 0", "farkli_parca": len(kelimeler),
        "on_bolme": ON_BOLME.pattern, "merges_sha256": sha256_dosya(mp),
    }
    json.dump(bilgi, open(os.path.join(a.cikti, "bpe.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps(bilgi, indent=2, ensure_ascii=False))


class BPE:
    def __init__(self, klasor):
        self.sira = {}
        self.tok = [bytes([i]) for i in range(256)]
        with open(os.path.join(klasor, "merges.txt")) as f:
            for r, satir in enumerate(f):
                x, y = map(int, satir.split())
                self.sira[(x, y)] = r
                self.tok.append(self.tok[x] + self.tok[y])
        self.onbellek = {}

    def _parca(self, b):
        s = list(b)
        while len(s) > 1:
            en = min(range(len(s) - 1), key=lambda i: self.sira.get((s[i], s[i + 1]), 1 << 30))
            r = self.sira.get((s[en], s[en + 1]))
            if r is None:
                break
            yeni, i = [], 0
            p = (s[en], s[en + 1])
            while i < len(s):
                if i + 1 < len(s) and (s[i], s[i + 1]) == p:
                    yeni.append(256 + r); i += 2
                else:
                    yeni.append(s[i]); i += 1
            s = yeni
        return s

    def kodla(self, metin):
        cikti = []
        for b in parcala(metin):
            k = self.onbellek.get(b)
            if k is None:
                k = self.onbellek[b] = self._parca(b)
            cikti.extend(k)
        return cikti

    def coz(self, kimlikler):
        return b"".join(self.tok[i] for i in kimlikler).decode("utf-8", errors="replace")


def kodla(a):
    bpe = BPE(a.bpe)
    assert len(bpe.tok) <= 65536
    os.makedirs(a.cikti, exist_ok=True)
    bilgi = {"bpe_merges_sha256": sha256_dosya(os.path.join(a.bpe, "merges.txt"))}
    for ad in ("train.bin", "val.bin"):
        g, c = os.path.join(a.girdi, ad), os.path.join(a.cikti, ad)
        n = 0
        with open(g, "rb") as f, open(c, "wb") as o:
            for satir in f:
                k = np.array(bpe.kodla(satir.decode("utf-8", errors="replace")), dtype=np.uint16)
                o.write(k.tobytes()); n += len(k)
        bilgi[ad] = {"token": n, "bayt": os.path.getsize(g), "sha256": sha256_dosya(c)}
    json.dump(bilgi, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2)
    print(json.dumps(bilgi, indent=2))


def main():
    ap = argparse.ArgumentParser()
    alt = ap.add_subparsers(dest="komut", required=True)
    e = alt.add_parser("egit")
    e.add_argument("--girdi", required=True); e.add_argument("--cikti", required=True)
    e.add_argument("--sozluk", type=int, default=8192); e.add_argument("--orneklem", type=int, default=16)
    k = alt.add_parser("kodla")
    k.add_argument("--bpe", required=True); k.add_argument("--girdi", required=True); k.add_argument("--cikti", required=True)
    a = ap.parse_args()
    egit(a) if a.komut == "egit" else kodla(a)


if __name__ == "__main__":
    main()
