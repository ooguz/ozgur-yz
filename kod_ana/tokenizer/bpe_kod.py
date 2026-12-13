"""Kod modeli için deterministik bayt düzeyi BPE (32k), llama.cpp ile birebir aynı tokenleştirme.

Eğitim:  python bpe_kod.py egit --girdi belgeler.jsonl --cikti bpe/ --sozluk 32768 [--orneklem 8]
         (her satır {"metin": "..."}; satır crc32 % orneklem == 0 ise sayıma girer)

v3 BPE'sinden farklar:
- Ön bölme llama.cpp'nin "qwen2" ön bölme kuralıyla aynı düzenli ifade (rakamlar tek tek, girinti ve satır sonu
  dizileri ayrı parçalar). Bu yüzden llama.cpp, tokenizer.ggml.pre = "qwen2" ile metni aynı parçalara böler.
- Metin belge belge (satır satır değil) bölünür; satır sonları da parçaların içindedir.
- Aynı bayt dizisini ikinci kez üretecek birleştirme alınmaz: her token'ın metni tektir (GGUF sözlüğü için şart).
- Özel token'lar birleştirmelerden sonra eklenir; metinden asla ayrıştırılmaz.
Determinizm: sayım bayt sırasına göre, eşit sıklıklı çiftler bayt dizisi sırasına göre çözülür.
"""
import argparse, hashlib, heapq, json, os, zlib
from collections import Counter, defaultdict
import regex

# llama.cpp src/llama-vocab.cpp, LLAMA_VOCAB_PRE_TYPE_QWEN2
ON_BOLME_DESEN = (r"(?:'[sS]|'[tT]|'[rR][eE]|'[vV][eE]|'[mM]|'[lL][lL]|'[dD])|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}"
                  r"| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+")
ON_BOLME = regex.compile(ON_BOLME_DESEN)
OZEL = ["<|endoftext|>", "<|fim_prefix|>", "<|fim_middle|>", "<|fim_suffix|>", "<|fim_end|>", "<|file_sep|>"]


def parcala(metin):
    return [p.encode("utf-8") for p in ON_BOLME.findall(metin)]


def sha256_dosya(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""): h.update(blok)
    return h.hexdigest()


def kelime_say(yol, orneklem):
    sayac = Counter()
    with open(yol, "rb") as f:
        for satir in f:
            if zlib.crc32(satir) % orneklem: continue
            sayac.update(parcala(json.loads(satir)["metin"]))
    return sayac


def egit(a):
    sayac = kelime_say(a.girdi, a.orneklem)
    kelimeler = sorted(sayac); frek = [sayac[k] for k in kelimeler]; dizi = [list(k) for k in kelimeler]
    tok = [bytes([i]) for i in range(256)]; var = set(tok)
    hedef = a.sozluk - len(OZEL)
    cift = defaultdict(int); nerede = defaultdict(set)
    for wi, s in enumerate(dizi):
        for x, y in zip(s, s[1:]):
            cift[(x, y)] += frek[wi]; nerede[(x, y)].add(wi)
    anahtar = lambda p: (-cift[p], tok[p[0]], tok[p[1]], p)
    yigin = [anahtar(p) for p in cift]; heapq.heapify(yigin)
    birlesimler = []; atlanan = 0; yasak = set()
    while len(tok) < hedef and yigin:
        neg, _, _, p = heapq.heappop(yigin)
        if p in yasak or cift.get(p, 0) != -neg or -neg < 2: continue
        if tok[p[0]] + tok[p[1]] in var:
            yasak.add(p); atlanan += 1; continue   # aynı metinli ikinci token olmasın
        yeni = len(tok); tok.append(tok[p[0]] + tok[p[1]]); var.add(tok[-1]); birlesimler.append(p)
        degisen = set()
        for wi in sorted(nerede.pop(p, ())):
            s, f = dizi[wi], frek[wi]
            for x, y in zip(s, s[1:]):
                cift[(x, y)] -= f; degisen.add((x, y)); nerede[(x, y)].discard(wi)
            yeni_s, i = [], 0
            while i < len(s):
                if i + 1 < len(s) and s[i] == p[0] and s[i + 1] == p[1]: yeni_s.append(yeni); i += 2
                else: yeni_s.append(s[i]); i += 1
            dizi[wi] = yeni_s
            for x, y in zip(yeni_s, yeni_s[1:]):
                cift[(x, y)] += f; degisen.add((x, y)); nerede[(x, y)].add(wi)
        cift.pop(p, None)
        for q in sorted(degisen):
            if cift.get(q, 0) > 0: heapq.heappush(yigin, anahtar(q))
            else: cift.pop(q, None); nerede.pop(q, None)
    os.makedirs(a.cikti, exist_ok=True)
    mp = os.path.join(a.cikti, "merges.txt")
    with open(mp, "w") as f:
        for x, y in birlesimler: f.write(f"{x} {y}\n")
    bilgi = {"sozluk_boyutu": len(tok) + len(OZEL), "birlesim": len(birlesimler), "atlanan_ayni_metin": atlanan,
             "ozel": {t: len(tok) + i for i, t in enumerate(OZEL)},
             "girdi": os.path.basename(a.girdi), "girdi_sha256": sha256_dosya(a.girdi),
             "orneklem": f"crc32(satır) % {a.orneklem} == 0", "farkli_parca": len(kelimeler),
             "on_bolme": ON_BOLME_DESEN, "on_bolme_llama_cpp": "qwen2", "regex": regex.__version__,
             "merges_sha256": sha256_dosya(mp)}
    json.dump(bilgi, open(os.path.join(a.cikti, "bpe.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps(bilgi, indent=2, ensure_ascii=False))


class BPE:
    def __init__(self, klasor):
        self.sira = {}; self.tok = [bytes([i]) for i in range(256)]
        with open(os.path.join(klasor, "merges.txt")) as f:
            for r, satir in enumerate(f):
                x, y = map(int, satir.split()); self.sira[(x, y)] = r; self.tok.append(self.tok[x] + self.tok[y])
        self.ozel = {t: len(self.tok) + i for i, t in enumerate(OZEL)}
        self.boyut = len(self.tok) + len(OZEL); self.onbellek = {}

    def _parca(self, b):
        s = list(b)
        while len(s) > 1:
            en = min(range(len(s) - 1), key=lambda i: self.sira.get((s[i], s[i + 1]), 1 << 30))
            r = self.sira.get((s[en], s[en + 1]))
            if r is None: break
            p = (s[en], s[en + 1]); yeni, i = [], 0
            while i < len(s):
                if i + 1 < len(s) and (s[i], s[i + 1]) == p: yeni.append(256 + r); i += 2
                else: yeni.append(s[i]); i += 1
            s = yeni
        return s

    def kodla(self, metin):
        cikti = []
        for b in parcala(metin):
            k = self.onbellek.get(b)
            if k is None:
                k = self._parca(b)
                if len(self.onbellek) < 2_000_000: self.onbellek[b] = k
            cikti.extend(k)
        return cikti

    def coz(self, kimlikler):
        ters = {v: k for k, v in self.ozel.items()}
        return b"".join(ters[i].encode() if i in ters else self.tok[i] for i in kimlikler).decode("utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(); alt = ap.add_subparsers(dest="komut", required=True)
    e = alt.add_parser("egit")
    e.add_argument("--girdi", required=True); e.add_argument("--cikti", required=True)
    e.add_argument("--sozluk", type=int, default=32768); e.add_argument("--orneklem", type=int, default=8)
    a = ap.parse_args(); egit(a)


if __name__ == "__main__":
    main()
