# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: Tatoeba Türkçe–İngilizce cümle çiftlerinden iki yönlü çeviri talimatları.

Kullanım:
  python veri_seti/sft_tatoeba.py --klasor tatoeba/ --cikti sft_tatoeba/ [--hedef 2000] [--oran 0.05] [--tohum 20261123] \
      --degerlendirme <dosyalar>
Girdi (https://downloads.tatoeba.org/exports/, sabit tarihli indirme; sha256'lar manifestte):
  tur_sentences_detailed.tsv.bz2, eng_sentences_detailed.tsv.bz2  (kimlik, dil, metin, katkıcı, eklenme, değişme)
  tur-eng_links.tsv.bz2  (tr kimlik, en kimlik),  sentences_CC0.tar.bz2  (CC0 olan cümle kimlikleri)
Lisans: Tatoeba indirme sayfası: "These files are released under CC BY 2.0 FR. A part of our sentences are also available
under CC0 1.0." Bir çiftin iki cümlesi de CC0 listesindeyse "CC0-1.0", değilse "CC BY 2.0 FR"; atıf için cümle kimlikleri,
adresleri ve katkıcılar örnekte tutulur.
Elenenler: katkıcısı olmayan (sahipsiz) cümleler; 4 sözcükten kısa ya da 40 sözcükten uzun cümleler; "Tom"/"Mary" geçenler
(Tatoeba'da çok sık, çeşitliliği bozar); aynı Türkçe ya da İngilizce cümlenin ikinci kez kullanımı (bir Türkçe cümlenin
birden çok çevirisi varsa en küçük kimlikli İngilizce seçilir); değerlendirme dosyalarıyla 8 sözcüklük ortak dizi içerenler.
Deterministik: çift seçimi crc32("tr-en"), yön ve kalıp seçimi random.Random(f"{tohum}:t:{tr}-{en}").
"""
import argparse, bz2, csv, io, json, os, random, re, sys, tarfile, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_sablon as S  # noqa: E402

TR_EN = ['Şu cümleyi İngilizceye çevir: "{tr}"', "Bu cümlenin İngilizcesi nedir? {tr}", 'İngilizceye çevirir misin: "{tr}"',
         'Translate into English: "{tr}"']
EN_TR = ['Şu cümleyi Türkçeye çevir: "{en}"', 'Translate into Turkish: "{en}"', '"{en}" cümlesini Türkçeye çevirir misin?',
         "Bu İngilizce cümlenin Türkçesi nedir? {en}"]
YASAK = re.compile(r"\b(Tom|Mary)\b")


def cumleler(yol, istenen=None):
    out = {}
    with bz2.open(yol, "rt", encoding="utf-8") as f:
        for satir in f:
            p = satir.rstrip("\n").split("\t")
            if len(p) < 4:
                continue
            k = int(p[0])
            if istenen is None or k in istenen:
                out[k] = (S.nfc(p[2].strip()), p[3])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--klasor", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--hedef", type=int, default=2000); ap.add_argument("--oran", type=float, default=0.05)
    ap.add_argument("--tohum", type=int, default=20261123); ap.add_argument("--degerlendirme", nargs="*", default=[])
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True); K = a.klasor
    kirli, deg_ozet = S.degerlendirme_kumesi(a.degerlendirme)
    with tarfile.open(os.path.join(K, "sentences_CC0.tar.bz2"), "r:bz2") as t:
        cc0 = {int(l.split("\t", 1)[0]) for l in io.TextIOWrapper(t.extractfile("sentences_CC0.csv"), encoding="utf-8") if l[:1].isdigit()}
    baglar = {}
    with bz2.open(os.path.join(K, "tur-eng_links.tsv.bz2"), "rt", encoding="utf-8") as f:
        for satir in f:
            tr, en = map(int, satir.split("\t")[:2])
            baglar[tr] = min(en, baglar.get(tr, en))
    tur = cumleler(os.path.join(K, "tur_sentences_detailed.tsv.bz2"))
    eng = cumleler(os.path.join(K, "eng_sentences_detailed.tsv.bz2"), set(baglar.values()))
    secme = int(a.oran * 2**32)
    sayac = {"cift": 0, "aday": 0, "sahipsiz": 0, "uzunluk": 0, "tom_mary": 0, "yineleme": 0, "cakisma": 0}
    gor_tr, gor_en, n, dagilim, lis = set(), set(), 0, {}, {}
    yol = os.path.join(a.cikti, "sft_tatoeba.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for tr_id in sorted(baglar):
            en_id = baglar[tr_id]
            if tr_id not in tur or en_id not in eng:
                continue
            sayac["cift"] += 1
            if zlib.crc32(f"{tr_id}-{en_id}".encode()) >= secme:
                continue
            sayac["aday"] += 1
            (tr, tr_k), (en, en_k) = tur[tr_id], eng[en_id]
            if tr_k in ("\\N", "") or en_k in ("\\N", ""):
                sayac["sahipsiz"] += 1; continue
            if not (4 <= len(tr.split()) <= 40 and 4 <= len(en.split()) <= 40):
                sayac["uzunluk"] += 1; continue
            if YASAK.search(tr) or YASAK.search(en):
                sayac["tom_mary"] += 1; continue
            if tr.casefold() in gor_tr or en.casefold() in gor_en:
                sayac["yineleme"] += 1; continue
            rnd = random.Random(f"{a.tohum}:t:{tr_id}-{en_id}")
            if rnd.random() < 0.5:
                k = rnd.randrange(len(TR_EN)); talimat, cevap, yon = TR_EN[k].format(tr=tr), en, "tr_en"
            else:
                k = rnd.randrange(len(EN_TR)); talimat, cevap, yon = EN_TR[k].format(en=en), tr, "en_tr"
            if kirli and (S.parcalar8(talimat) | S.parcalar8(cevap)) & kirli:
                sayac["cakisma"] += 1; continue
            gor_tr.add(tr.casefold()); gor_en.add(en.casefold())
            lisans = "CC0-1.0" if tr_id in cc0 and en_id in cc0 else "CC BY 2.0 FR"
            f.write(json.dumps({"talimat": talimat, "cevap": cevap, "kategori": "ceviri", "kalip": f"ceviri.{yon}.{k}",
                                "kaynak_url": [f"https://tatoeba.org/sentences/show/{tr_id}", f"https://tatoeba.org/sentences/show/{en_id}"],
                                "kaynak_kimlik": [tr_id, en_id], "katkici": [tr_k, en_k], "lisans": lisans,
                                "yontem": "sablon", "kaynak": "Tatoeba"}, ensure_ascii=False) + "\n")
            n += 1; dagilim[f"ceviri.{yon}.{k}"] = dagilim.get(f"ceviri.{yon}.{k}", 0) + 1; lis[lisans] = lis.get(lisans, 0) + 1
            if n >= a.hedef:
                break
    dosyalar = ["tur_sentences_detailed.tsv.bz2", "eng_sentences_detailed.tsv.bz2", "tur-eng_links.tsv.bz2", "sentences_CC0.tar.bz2"]
    man = {"surum": "0.1", "yontem": "sablon", "kaynak": "Tatoeba", "tohum": a.tohum, "oran": a.oran, "hedef": a.hedef, "ornek": n,
           "lisans_dagilimi": lis, "sayac": sayac, "kalip_dagilimi": dict(sorted(dagilim.items())),
           "girdi": {d: {"url": "https://downloads.tatoeba.org/exports/" + ("" if d.startswith("sentences_") else f"per_language/{d[:3]}/") + d,
                         "sha256": S.dosya_ozeti(os.path.join(K, d))} for d in dosyalar},
           "lisans_beyani": "Tatoeba indirme sayfası: These files are released under CC BY 2.0 FR. A part of our sentences are also available under CC0 1.0.",
           "degerlendirme_dosyalari": deg_ozet, "kod_sha256": S.dosya_ozeti(os.path.abspath(__file__)), "cikti_sha256": S.dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "lisans_dagilimi", "sayac", "cikti_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
