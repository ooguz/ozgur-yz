# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: "İçinde X geçen bir cümle yaz" türü istekler; cevap Tatoeba'dan insan yazımı Türkçe cümle (aşırı redde karşı).

Kullanım: python veri_seti/sft_cumle.py --klasor tatoeba/ --cikti sft_cumle/ [--hedef 500] [--tohum 20261125] --degerlendirme <dosyalar>
Girdi: tur_sentences_detailed.tsv.bz2 ve sentences_CC0.tar.bz2 (sft_tatoeba.py ile aynı dosyalar). Cümle 5-14 sözcük, katkıcısı belli, Tom/Mary yok,
soru değil. Sözcük: cümlede küçük harfle geçen, 4+ harfli, sıklığı 20-3000 arası (çok nadir ve çok sık olmayan) bir sözcük. Bir sözcük ve bir
cümle bir kez kullanılır. Lisans: cümle CC0 listesindeyse CC0-1.0, değilse CC BY 2.0 FR; kimlik ve katkıcı tutulur. Deterministik (blake2b sırası).
"""
import argparse, collections, hashlib, io, json, os, re, sys, tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_sablon as S  # noqa: E402
import sft_tatoeba as T  # noqa: E402

KALIP = ['İçinde "{W}" geçen bir cümle yaz.', '"{W}" kelimesini bir cümlede kullan.', '"{W}" sözcüğüyle örnek bir cümle kurar mısın?', '{W} kelimesiyle kısa bir cümle yaz.']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--klasor", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--hedef", type=int, default=500)
    ap.add_argument("--tohum", type=int, default=20261125); ap.add_argument("--degerlendirme", nargs="*", default=[]); a = ap.parse_args()
    kirli, deg = S.degerlendirme_kumesi(a.degerlendirme)
    with tarfile.open(os.path.join(a.klasor, "sentences_CC0.tar.bz2"), "r:bz2") as t:
        cc0 = {int(l.split("\t", 1)[0]) for l in io.TextIOWrapper(t.extractfile("sentences_CC0.csv"), encoding="utf-8") if l[:1].isdigit()}
    tur = T.cumleler(os.path.join(a.klasor, "tur_sentences_detailed.tsv.bz2"))
    soz = lambda s: [w for w in re.findall(r"[^\W\d_]+", s) if w == w.lower() and len(w) >= 4 and "i̇" not in w]
    sik = collections.Counter(w for s, _ in tur.values() for w in set(soz(s)))
    an = lambda x: hashlib.blake2b(f"{a.tohum}|{x}".encode(), digest_size=8).digest()
    sayac = collections.Counter(); kelime, gor, out = set(), set(), []
    for k in sorted(tur, key=lambda k: (an(k), k)):
        s, kat = tur[k]
        if kat in ("\\N", "") or not (5 <= len(s.split()) <= 14) or T.YASAK.search(s) or not s.endswith("."): sayac["elenen"] += 1; continue
        aday = sorted((w for w in set(soz(s)) if 20 <= sik[w] <= 3000 and w not in kelime), key=lambda w: (an(f"{k}:{w}"), w))
        if not aday or s.casefold() in gor: continue
        w = aday[0]; p = int.from_bytes(an(f"k:{k}"), "big") % len(KALIP); t = KALIP[p].format(W=w)
        if kirli and (S.parcalar8(s)) & kirli: sayac["cakisma"] += 1; continue
        kelime.add(w); gor.add(s.casefold())
        out.append({"talimat": t, "cevap": s, "kategori": "cumle", "kalip": f"cumle.{p}", "kaynak_url": f"https://tatoeba.org/sentences/show/{k}", "kaynak_kimlik": k,
                    "katkici": kat, "lisans": "CC0-1.0" if k in cc0 else "CC BY 2.0 FR", "yontem": "sablon", "kaynak": "Tatoeba"})
        if len(out) >= a.hedef: break
    os.makedirs(a.cikti, exist_ok=True); yol = os.path.join(a.cikti, "sft_cumle.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for x in out: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    man = {"surum": "0.1", "yontem": "sablon", "tohum": a.tohum, "ornek": len(out), "sayac": dict(sayac), "lisans_dagilimi": dict(collections.Counter(x["lisans"] for x in out)),
           "katkici_sayisi": len({x["katkici"] for x in out}), "girdi": {d: S.dosya_ozeti(os.path.join(a.klasor, d)) for d in ("tur_sentences_detailed.tsv.bz2", "sentences_CC0.tar.bz2")},
           "degerlendirme_dosyalari": deg, "kod_sha256": {"sft_cumle.py": S.dosya_ozeti(os.path.abspath(__file__)), "sft_tatoeba.py": S.dosya_ozeti(T.__file__)}, "cikti_sha256": S.dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "lisans_dagilimi", "katkici_sayisi", "cikti_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
