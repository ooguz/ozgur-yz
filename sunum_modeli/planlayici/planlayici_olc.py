# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı ölçümleri: istem biçimi + model çıktısının isteğe ve kaynağa uygunluğu.

  python3 planlayici_olc.py test.jsonl tahmin.jsonl      # tahmin satırları: {"id", "cikti"}
  python3 planlayici_olc.py test.jsonl                   # referansın kendisi (her ölçüt %100 olmalı)

Ölçütler (örnek başına 0/1, ortalaması yüzde):
  ayrisir      çıktı anahat.ayristir ile ayrışıyor, kanonik yazıma geri dönüyor, en az bir slayt var
  kaynakta     maddelerin (ve tanım kutusunun) kaynak metinde birebir geçme oranı (uydurma ölçüsü; madde başına)
  slayt        istekte slayt sayısı verildiyse tam o kadar slayt
  madde        istekte madde sınırı verildiyse hiçbir slayt aşmıyor
  numarali     istendiyse tüm maddeler numaralı; istenmediyse hiçbiri
  tanim        istendiyse ilk slaytta tanım kutusu var
  bolumsuz     istendiyse hiç '# ' bölüm yok
  baslik       ön bilgideki başlık referansla aynı
  birebir      çıktı referansla bayt bayt aynı
  madde_f1     referans maddeleriyle F1 (madde kümesi üzerinden)
"""
import json, os, sys

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BURASI, ".."))
import anahat   # noqa: E402

def talimat(istek, metin):
    """Kullanıcı turunun metni. Eğitim ve üretimde sohbet.py şablonuyla sarılır: [10] [2] talimat [3] ana hat [4]."""
    return istek.strip() + "\n\nMetin:\n" + metin.strip()


def _maddeler(ah):
    out = []
    for b in ah["bolumler"]:
        for s in b["slaytlar"]:
            for o in s["ogeler"]:
                if o[0] != "satir":
                    continue
                t = o[1].strip()
                if t.startswith(">"):
                    t = t[1:].strip()
                    if t.startswith("**") and ":**" in t:
                        t = t.split(":**", 1)[1].strip()
                    out.append(("kutu", t))
                elif t[:2] == "- ":
                    out.append(("-", t[2:]))
                elif t.split(" ", 1)[0][:-1].isdigit() and t.split(" ", 1)[0][-1:] in ".)":
                    out.append(("1.", t.split(" ", 1)[1] if " " in t else ""))
    return out


def olc(ornek, cikti):
    # Eğitimde cevap sohbet.temiz ile kırpılır (sondaki satır sonu yok); karşılaştırmadan önce kanonik biçime getir.
    cikti = cikti.strip() + "\n"
    r = {}
    try:
        ah = anahat.ayristir(cikti)
        ok = anahat.ana_hat_yaz(ah) == cikti and any(b["slaytlar"] for b in ah["bolumler"])
    except Exception:
        ah, ok = None, False
    r["ayrisir"] = ok
    r["birebir"] = cikti == ornek["hedef"].strip() + "\n"
    if not ok:
        return r
    oz = ornek["ozellik"]
    slaytlar = [s for b in ah["bolumler"] for s in b["slaytlar"]]
    mad = _maddeler(ah)
    r["kaynakta"] = (sum(t in ornek["metin"] for _, t in mad), len(mad))
    if "slayt" in oz:
        r["slayt"] = len(slaytlar) == oz["slayt"]
    if "madde" in oz:
        r["madde"] = all(len(_maddeler({"bolumler": [{"slaytlar": [s]}]})) <= oz["madde"] for s in slaytlar)
    liste = [t for t, _ in mad if t != "kutu"]
    r["numarali"] = all(t == "1." for t in liste) if oz.get("numarali") else all(t == "-" for t in liste)
    if oz.get("tanim"):
        r["tanim"] = bool(slaytlar) and any(o[0] == "satir" and o[1].startswith("> **Tanım:**") for o in slaytlar[0]["ogeler"])
    if oz.get("bolumsuz"):
        r["bolumsuz"] = all(b["ad"] is None for b in ah["bolumler"])
    r["baslik"] = ah["on"].get("baslik") == anahat.ayristir(ornek["hedef"])["on"].get("baslik")
    ref = {t for _, t in _maddeler(anahat.ayristir(ornek["hedef"]))}
    tah = {t for _, t in mad}
    ort = len(ref & tah)
    r["madde_f1"] = 0.0 if not ort else 2 * ort / (len(ref) + len(tah))
    return r


def ozetle(sonuclar):
    top = {}
    for r in sonuclar:
        for k, v in r.items():
            a = top.setdefault(k, [0.0, 0])
            if isinstance(v, tuple):
                a[0] += v[0]; a[1] += v[1]
            else:
                a[0] += float(v); a[1] += 1
    return {k: round(100 * a / b, 2) for k, (a, b) in top.items() if b}


if __name__ == "__main__":
    test = [json.loads(s) for s in open(sys.argv[1], encoding="utf-8")]
    if len(sys.argv) > 2:
        tahmin = {d["id"]: d["cikti"] for d in map(json.loads, open(sys.argv[2], encoding="utf-8"))}
    else:
        tahmin = {d["id"]: d["hedef"] for d in test}
    sonuc = [olc(o, tahmin.get(o["id"], "")) for o in test]
    print(json.dumps({"ornek": len(test), **ozetle(sonuc)}, ensure_ascii=False, indent=1))
