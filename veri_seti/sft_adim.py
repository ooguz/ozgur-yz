# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: ara adımlı toplama, çıkarma, çarpma, bölme, yüzde ve birim soruları (CC0-1.0, kendi kodumuz; dış veri yok).

Kullanım: python veri_seti/sft_adim.py --cikti sft_adim/ [--hedef 2500] [--tohum 20261126] [--disla istemler_pilot.py istemler_pilot2.py]
Her cevap hesabı adım adım gösterir ve "Cevap: N." ile biter; değerlerin hepsi hesaplanır. Çarpım tablosu (1-12) kapsanır. --disla: ölçüm
istemleriyle birebir aynı talimatlar üretilmez (aynı sayı çiftleri başka sözlerle geçebilir). Deterministik: random.Random(tohum).
"""
import argparse, hashlib, json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_program as P  # noqa: E402
from sft_program import ek, sayi_yaz as y  # noqa: E402

BIRIM = [("saat", "dakika", 60), ("dakika", "saniye", 60), ("hafta", "gün", 7), ("yıl", "ay", 12), ("kilogram", "gram", 1000), ("kilometre", "metre", 1000),
         ("metre", "santimetre", 100), ("litre", "mililitre", 1000), ("gün", "saat", 24), ("düzine", "tane", 12)]


def uret(r):
    i = 0
    turler = ["topla", "cikar", "carp", "carp", "carp2", "bol", "bol", "yuzde", "yuzde", "birim", "birim2"]
    while True:
        t = turler[i % len(turler)]; i += 1
        if t == "topla":
            a, b = r.randint(11, 999), r.randint(11, 999); k = r.randrange(3)
            s = [f"{a} + {b} kaç eder?", f"{a} ile {ek(b, 'in')} toplamı kaçtır?", f"{ek(a, 'e')} {b} eklersek kaç olur?"][k]
            ya, yb, oa, ob, ba, bb = a // 100 * 100, b // 100 * 100, a // 10 % 10 * 10, b // 10 % 10 * 10, a % 10, b % 10
            c = (f"Yüzlükler: {ya} + {yb} = {ya + yb}. " if ya + yb else "") + f"Onluklar: {oa} + {ob} = {oa + ob}. Birlikler: {ba} + {bb} = {ba + bb}. Toplam: {' + '.join(str(v) for v in ([ya + yb] if ya + yb else []) + [oa + ob, ba + bb])} = {a + b}. Cevap: {a + b}."
            yield f"topla.{k}", s, c
        elif t == "cikar":
            a = r.randint(21, 999); b = r.randint(11, a - 1); k = r.randrange(3)
            s = [f"{a} − {b} kaç eder?", f"{ek(a, 'den')} {b} çıkarsa kaç kalır?", f"{a} ile {b} arasındaki fark kaçtır?"][k]
            o, d = b // 10 * 10, b % 10
            yield f"cikar.{k}", s, (f"{a} − {o} = {a - o}. {a - o} − {d} = {a - b}. Cevap: {a - b}." if d and o else f"{a} − {b} = {a - b}. Cevap: {a - b}.")
        elif t == "carp":
            a, b = r.randint(1, 12), r.randint(1, 12); k = r.randrange(4)
            s = [f"{a} × {b} kaç eder?", f"{a} kere {b} kaç eder?", f"{a} çarpı {b} kaçtır?", f"{a} ile {ek(b, 'in')} çarpımı nedir?"][k]
            n, m = min(a, b), max(a, b)
            c = f"{a} × {b} = {a * b}. Cevap: {a * b}." if n < 3 or n > 6 else f"{m} × {n} demek {n} tane {m} toplamak demektir: {' + '.join([str(m)] * n)} = {a * b}. Cevap: {a * b}."
            yield f"carp.{k}", s, c
        elif t == "carp2":
            a, b = r.randint(11, 99), r.randint(3, 99); k = r.randrange(3)
            s = [f"{a} × {b} kaç eder?", f"{ek(a, 'i')} {b} ile çarparsak sonuç ne olur?", f"Tanesi {a} lira olan üründen {b} tane alırsam kaç lira öderim?"][k]
            o, d = b // 10 * 10, b % 10
            c = f"{a} × {o} = {y(a * o)}. {a} × {d} = {y(a * d)}. {y(a * o)} + {y(a * d)} = {y(a * b)}. Cevap: {y(a * b)}" if o and d else f"{a} × {b} = {y(a * b)}. Cevap: {y(a * b)}"
            yield f"carp2.{k}", s, c + (" lira." if k == 2 else ".")
        elif t == "bol":
            b = r.randint(2, 12); q = r.randint(2, 60); m = r.randint(0, b - 1) if r.random() < 0.5 else 0; a = b * q + m; k = r.randrange(3)
            if m: s = [f"{a} ÷ {b} işleminde bölüm ve kalan kaçtır?", f"{ek(a, 'i')} {ek(b, 'e')} bölersek bölüm ve kalan nedir?", f"{a} bölü {b}: bölüm kaç, kalan kaç?"][k]
            else: s = [f"{a} ÷ {b} kaç eder?", f"{ek(a, 'i')} {ek(b, 'e')} bölersek kaç olur?", f"{a} bölü {b} kaçtır?"][k]
            c = f"{b} × {q} = {b * q}. " + (f"{a} − {b * q} = {m}. Cevap: bölüm {q}, kalan {m}." if m else f"Cevap: {q}.")
            yield f"bol.{'kalanli' if m else 'tam'}.{k}", s, c
        elif t == "yuzde":
            p = r.choice([5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80]); a = r.randint(1, 40) * 100 if p % 25 else r.randint(1, 40) * 20; k = r.randrange(3)
            if a * p % 100: continue
            s = [f"{a} sayısının yüzde {ek(p, 'si')} kaçtır?", f"{ek(a, 'in')} %{ek(p, 'si')} kaç eder?", f"{a} liranın yüzde {ek(p, 'si')} kaç liradır?"][k]
            c = (f"Yüzde 1: {a} ÷ 100 = {a // 100}. {a // 100} × {p} = {a * p // 100}. Cevap: {a * p // 100}" if a % 100 == 0 else f"{a} × {p} = {y(a * p)}. {y(a * p)} ÷ 100 = {a * p // 100}. Cevap: {a * p // 100}")
            yield f"yuzde.{k}", s, c + (" lira." if k == 2 else ".")
        elif t == "birim":
            u, v, n = r.choice(BIRIM); x = r.randint(2, 40); k = r.randrange(2)
            yield f"birim.{k}", [f"{x} {u} kaç {v} eder?", f"{x} {u} kaç {v} yapar?"][k], f"1 {u} = {n} {v}. {x} × {n} = {y(x * n)}. Cevap: {y(x * n)} {v}."
        else:
            u, v, n = r.choice([b for b in BIRIM if b[2] <= 1000]); x = r.randint(1, 20); k = r.randrange(2)
            yield f"birim2.{k}", [f"{y(x * n)} {v} kaç {u} eder?", f"{y(x * n)} {v} kaç {u} yapar?"][k], f"1 {u} = {n} {v}. {y(x * n)} ÷ {n} = {x}. Cevap: {x} {u}."


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cikti", required=True); ap.add_argument("--hedef", type=int, default=2500); ap.add_argument("--tohum", type=int, default=20261126)
    ap.add_argument("--disla", nargs="*", default=[]); a = ap.parse_args(); gor = set()
    for p in a.disla:
        sys.path.insert(0, os.path.dirname(os.path.abspath(p))); gor |= {t.casefold() for _, t, _ in __import__(os.path.basename(p)[:-3]).ISTEMLER}
    nd = len(gor); r = random.Random(a.tohum); n, dag, atla = 0, {}, 0; os.makedirs(a.cikti, exist_ok=True); yol = os.path.join(a.cikti, "sft_adim.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for kalip, s, c in uret(r):
            if s.casefold() in gor or dag.get(kalip.split(".")[0], 0) >= a.hedef // 5: atla += 1; assert atla < 10**6; continue
            gor.add(s.casefold()); n += 1; dag[kalip.split(".")[0]] = dag.get(kalip.split(".")[0], 0) + 1
            f.write(json.dumps({"talimat": s, "cevap": c, "kategori": "adim", "kalip": f"adim.{kalip}", "lisans": "CC0-1.0", "yontem": "program", "kaynak": "veri_seti/sft_adim.py"}, ensure_ascii=False) + "\n")
            if n >= a.hedef: break
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    man = {"surum": "0.1", "yontem": "program", "tohum": a.tohum, "ornek": n, "tur_dagilimi": dict(sorted(dag.items())), "atlanan": atla, "dislanan_istem": nd, "lisans": "CC0-1.0",
           "kod_sha256": {"sft_adim.py": sha(os.path.abspath(__file__)), "sft_program.py": sha(P.__file__)}, "cikti_sha256": sha(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False); print(json.dumps({k: man[k] for k in ("ornek", "tur_dagilimi", "atlanan", "cikti_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
