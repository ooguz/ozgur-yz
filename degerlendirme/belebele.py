# SPDX-License-Identifier: GPL-3.0-or-later
"""Değerlendirme takımı v0.3: v0.2 maddeleri + Belebele (tr, en) -> maddeler_v03/.

Kullanım: python belebele.py --v02 maddeler --belebele kaynak/belebele --egitim-metni <v2 birleşik metin klasörü> --cikti maddeler_v03

Belebele (facebook/belebele, CC BY-SA 4.0, HF revizyonu 7899cdfa…): FLORES-200 parçaları üzerine 4 seçenekli okuma
sorusu, her dilde 900 madde (dosyada 899 satır, son satır sonu yok). Biçim, v0.2'nin çoktan seçmeli görevleriyle
aynı: baglam = parça + soru + "Cevap:", adaylar = " " + seçenek; puanla.py değiştirilmeden kullanılır
(log P(aday | bağlam) / aday baytı). Modelin bağlamı (v1-v3: 256 token) uzun parçaları soldan kırpar; bu kayda geçer.

Sızıntı denetimi: FLORES İngilizce parçaları en.wikibooks / en.wikinews / en.wikivoyage'dan seçilmiştir ve bu
projeler eğitim verisinde vardır. Her İngilizce parçanın ilk cümlesinin (en az 40 karakter) v2 birleşik metinde (en.wikibooks, en.wikinews, en.wikivoyage)
birebir geçip geçmediği sayılır ve manifest'e yazılır. Türkçe parçalar çeviridir.
"""
import argparse, hashlib, json, os, re, shutil

ETIKET = {"tr": ("Soru", "Cevap"), "en": ("Question", "Answer")}


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v02", required=True); ap.add_argument("--belebele", required=True)
    ap.add_argument("--egitim-metni", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    m02 = json.load(open(os.path.join(a.v02, "manifest.json"), encoding="utf-8"))
    man = {"surum": "0.3", "tohum": m02["tohum"], "gorevler": {}, "girdiler": dict(m02["girdiler"]),
           "v02_manifest_sha256": sha256(os.path.join(a.v02, "manifest.json"))}
    for g, v in m02["gorevler"].items():
        shutil.copyfile(os.path.join(a.v02, g + ".jsonl"), os.path.join(a.cikti, g + ".jsonl"))
        man["gorevler"][g] = v
    ilk = {}
    for dil, kod in (("tr", "tur_Latn"), ("en", "eng_Latn")):
        yol = os.path.join(a.belebele, kod + ".jsonl")
        man["girdiler"][f"belebele_{kod}.jsonl"] = sha256(yol)
        soru, cevap = ETIKET[dil]
        out = os.path.join(a.cikti, f"belebele_{dil}.jsonl")
        with open(yol, encoding="utf-8") as f, open(out, "w", encoding="utf-8") as o:
            n = 0
            for satir in f:
                d = json.loads(satir)
                baglam = f"{d['flores_passage'].strip()}\n{soru}: {d['question'].strip()}\n{cevap}:"
                aday = [" " + d[f"mc_answer{i}"].strip() for i in range(1, 5)]
                o.write(json.dumps({"baglam": baglam, "adaylar": aday, "dogru": int(d["correct_answer_num"]) - 1,
                                    "kaynak": d["link"], "soru_no": d["question_number"]}, ensure_ascii=False) + "\n")
                n += 1
                if dil == "en":
                    c = re.split(r"(?<=[.!?])\s", d["flores_passage"].strip())[0]
                    if len(c) >= 40: ilk.setdefault(c, d["link"])
        man["gorevler"][f"belebele_{dil}"] = {"madde": n, "sha256": sha256(out), "kaynak": "facebook/belebele@7899cdfa (CC BY-SA 4.0)"}
    # sızıntı: ilk cümleler eğitim metninde birebir geçiyor mu (yalnız ilgili İngilizce projelerde aranır)
    bulunan = set()
    for ad in ("enwikibooks", "enwikinews", "enwikivoyage"):
        p = os.path.join(a.egitim_metni, ad + ".txt")
        if not os.path.exists(p): continue
        with open(p, encoding="utf-8") as f:
            for satir in f:
                for c in ilk:
                    if c not in bulunan and c in satir: bulunan.add(c)
        print(ad, len(bulunan), "/", len(ilk), flush=True)
    man["belebele_en_sizinti"] = {"farkli_parca": len(ilk), "ilk_cumlesi_egitimde_birebir": len(bulunan),
                                  "aranan": "v2 birleşik enwikibooks, enwikinews, enwikivoyage (enwiki aranmadı)"}
    with open(os.path.join(a.cikti, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=False)
    print(json.dumps(man["belebele_en_sizinti"], ensure_ascii=False))


if __name__ == "__main__":
    main()
