# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT üreteçlerinde YZ yardımıyla yazılmış metin kalıplarını, hangi karışımda kaç örnekte kullanıldıklarıyla JSON'a döker.
Kullanım: python veri_seti/ai_kaliplar.py --kok sft_uretim --cikti veri_seti/sft_ai_kaliplari.json
Kayıt: id, kaynak, kategori, tur (cevap | cevap_parcasi | istem | ornek), istem (liste), ai_cevap, yer_tutucular, degistirilebilir, ornek_sayisi {v0.2, v0.3}.
tur="ornek": kalıp kod içinde satır içi olduğundan bir örnekle gösterilir (cevaptaki değerler hesaplanır ya da kaynaktan gelir).
Vikipedi/Vikisözlük/Tatoeba/Dolly cevap metinleri insan yazımıdır, listede yoktur; yalnız onları saran istemler vardır."""
import argparse, collections, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_kalip as K, sft_bilmiyorum as B, sft_ilkokul as I, sft_okuma as O, sft_sablon as S, sft_tatoeba as T, sft_cumle as C, sft_bicimbilim as M  # noqa: E402,E401

BIL_ISTEM = {"CEVAP": lambda k: B.EKSIK if k == "eksik" else [x[0] for x in B.GELECEK_OLAY] if k == "gelecek" else B.SORU[k],
             "GUNCEL_CEVAP": lambda k: [t for q, t in B.GUNCEL if q == k], "GUNCEL_AC": lambda k: [t for _, t in B.GUNCEL], "GUNCEL_NEDEN": lambda k: [t for _, t in B.GUNCEL],
             "KISISEL_CEVAP": lambda k: [t for q, t in B.KISISEL if q == k], "EN_CEVAP": lambda k: [t for t, q in B.EN_SORU if q == k]}
MESAJ_NO = {"davet": 0, "tesekkur": 1, "ozur": 2, "hatirlatma": 3, "kutlama": 4, "liste": 5}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--kok", required=True); ap.add_argument("--cikti", required=True); a = ap.parse_args()
    kar = {v: [json.loads(l) for l in open(os.path.join(a.kok, f"karisim_{f}", "egitim.jsonl"), encoding="utf-8")] for v, f in (("v0.2", "v02"), ("v0.3", "v03"))}
    sec = {v: collections.defaultdict(list) for v in kar}
    for v, d in kar.items():
        for x in d: sec[v][x["karisim_kaynagi"]].append(x)
    def say(kaynaklar, kosul): return {v: sum(1 for k in kaynaklar for x in sec[v][k] if kosul(x)) for v in kar}
    R = []
    def ekle(id_, kaynak, kategori, tur, istem, cevap, sayi, deg):
        R.append({"id": id_, "kaynak": kaynak, "kategori": kategori, "tur": tur, "istem": istem, "ai_cevap": cevap,
                  "yer_tutucular": sorted(set(K.tutucular(cevap or "")) | (set() if cevap else {t for q in istem for t in K.tutucular(q)})) if tur != "ornek" else [], "degistirilebilir": deg, "ornek_sayisi": sayi})
    # bilmiyorum
    for yapi, f in BIL_ISTEM.items():
        for id_, m in K.gez(getattr(B, yapi), f"bilmiyorum.{yapi}"):
            p = id_.split("."); k = p[2] if not p[2].isdigit() else ""; rx = K.regex(m)
            on = {"CEVAP": f"bilmiyorum.{k}.", "EN_CEVAP": "bilmiyorum.en."}.get(yapi, "bilmiyorum.kisisel." if yapi == "KISISEL_CEVAP" else "bilmiyorum.guncel.")
            ekle(id_, "sft_bilmiyorum.py", f"bilmiyorum.{k or 'guncel'}" if yapi != "EN_CEVAP" else f"bilmiyorum.en.{k}", "cevap_parcasi", f(k), m,
                 say(["bilmiyorum"], lambda x: x["kalip"].startswith(on) and bool(rx.search(x["cevap"]))), True)
    for yapi in ("SORU", "GELECEK_OLAY", "GUNCEL", "KISISEL", "EKSIK", "EN_SORU"):
        v = getattr(B, yapi)
        l = [(f"{yapi}.{k}.{i}", q, k) for k, x in v.items() for i, q in enumerate(x)] if isinstance(v, dict) else [(f"{yapi}.{i}", q if isinstance(q, str) else q[1] if yapi in ("GUNCEL", "KISISEL") else q[0], yapi.lower()) for i, q in enumerate(v)]
        for i, q, k in l:
            rx = K.regex(q); ekle(f"bilmiyorum.{i}", "sft_bilmiyorum.py", f"bilmiyorum.{k.lower()}", "istem", [q], None, say(["bilmiyorum"], lambda x: bool(rx.fullmatch(x["talimat"]))), False)
    # ilkokul mesaj
    for id_, m in K.gez(I.MESAJ, "ilkokul.MESAJ"):
        p = id_.split("."); grup = p[2]; rx = K.regex(m); ka = [f"ilkokul.istek.mesaj.{MESAJ_NO[grup]}"] if grup in MESAJ_NO else [f"ilkokul.istek.mesaj.{i}" for i in range(5 if grup == "selam" else 1)]
        if p[-2] == "istem": ekle(id_, "sft_ilkokul.py", f"mesaj.{grup}", "istem", [m], None, say(["ilkokul"], lambda x: x["kalip"] in ka and bool(rx.fullmatch(x["talimat"]))), True)
        else:
            ist = I.MESAJ[grup]["istem"] if grup in MESAJ_NO else []
            if grup in ("tesekkur", "ozur", "kutlama") and p[3] == "govde": ist = [ist[int(p[4])]]
            ekle(id_, "sft_ilkokul.py", f"mesaj.{grup}", "cevap_parcasi", list(ist), m, say(["ilkokul"], lambda x: x["kalip"] in ka and bool(rx.search(x["cevap"]))), True)
    # okuma
    for id_, m in K.gez(O.YOK, "okuma.YOK"): ekle(id_, "sft_okuma.py", "okuma.metinde_yok", "cevap", O.SORULAR["dogum_yer"], m, say(["okuma"], lambda x: x["cevap"] == m), True)
    ekle("okuma.ILCE.cevap", "sft_okuma.py", "okuma.ilce", "cevap", O.SORULAR["ilce"], "{il} ilinin {ilce} ilçesine bağlıdır.", say(["okuma"], lambda x: ".ilce." in x["kalip"]), False)
    for k, l in O.SORULAR.items():
        for i, q in enumerate(l): rx = K.regex(q); ekle(f"okuma.SORULAR.{k}.{i}", "sft_okuma.py", f"okuma.{k}", "istem", [q], None, say(["okuma"], lambda x: f"okuma.{k}" in x["kalip"] and bool(rx.search(x["talimat"]))), False)
    for i, q in enumerate(O.BICIM): ekle(f"okuma.BICIM.{i}", "sft_okuma.py", "okuma.bicim", "istem", [q], None, say(["okuma"], lambda x: x["kalip"].endswith(f".{i}")), False)
    for k, l in (("kisi", [B.SORU["kisi"][j] for j in (0, 1, 10)]), ("yer", O.TAN_YER)):
        for i, q in enumerate(l): ekle(f"taninan.{k}.{i}", "sft_okuma.py", "taninan", "istem", [q], None, say(["taninan"], lambda x: x["kalip"] == f"taninan.{k}.{i}"), False)
    # insan metnini saran istemler
    for ad, kay, yapi, kayn in (("sft_sablon.py", "sablon", {**S.KALIPLAR, **S.SOZLUK_KALIPLARI}, ["vikipedi_tanim", "vikipedi_ozet", "vikisozluk_anlam", "vikisozluk_es_zit"]),):
        for k, l in yapi.items():
            for i, q in enumerate(l): ekle(f"{kay}.{k}.{i}", ad, k, "istem", [q], None, say(kayn, lambda x: x["kalip"] == f"{k}.{i}"), False)
    for y, l in (("tr_en", T.TR_EN), ("en_tr", T.EN_TR)):
        for i, q in enumerate(l): ekle(f"tatoeba.{y}.{i}", "sft_tatoeba.py", "ceviri", "istem", [q], None, say(["tatoeba"], lambda x: x["kalip"] == f"ceviri.{y}.{i}"), False)
    for i, q in enumerate(C.KALIP): ekle(f"cumle.{i}", "sft_cumle.py", "cumle", "istem", [q], None, say(["cumle"], lambda x: x["kalip"] == f"cumle.{i}"), False)
    # satır içi kalıplar: örnekle
    for kume, dosya, kay in (("program", "sft_program.py", "program"), ("ilkokul", "sft_ilkokul.py", "ilkokul"), ("vikiveri", "sft_vikiveri.py", "vikiveri"), ("bicimbilim", "sft_bicimbilim.py", "bicimbilim"),
                             ("vikisozluk_anlam", "sft_sablon.py", "sozluk_cevap"), ("vikisozluk_es_zit", "sft_sablon.py", "sozluk_cevap")):
        gr = collections.OrderedDict()
        for v in ("v0.3", "v0.2"):
            for x in sorted(sec[v][kume], key=lambda x: x["talimat"]):
                if "istek.mesaj" not in x["kalip"]: gr.setdefault(x["kalip"], x)
        for k, x in sorted(gr.items()): ekle(f"{kay}.{k}", dosya, k.rsplit(".", 1)[0], "ornek", [x["talimat"]], x["cevap"], say([kume], lambda z: z["kalip"] == k), False)
    assert len({r["id"] for r in R}) == len(R), [i for i, n in collections.Counter(r["id"] for r in R).items() if n > 1][:5]
    out = {"aciklama": "Üreteçlerdeki kalıpların yazarı: YZ yardımı. Vikipedi, Vikisözlük, Tatoeba, Dolly cevap metinleri insan yazımıdır ve burada yoktur. "
                       "degistirilebilir=true olanlar üreteçte --kaliplar dosyasıyla insan yazımıyla değiştirilebilir (veri_seti/sft_kalip.py).",
           "karisim_sha256": {v: hashlib.sha256(open(os.path.join(a.kok, f"karisim_{f}", "egitim.jsonl"), "rb").read()).hexdigest() for v, f in (("v0.2", "v02"), ("v0.3", "v03"))},
           "kayit_sayisi": dict(sorted(collections.Counter(f"{r['kaynak']}|{r['tur']}" for r in R).items())), "kayitlar": R}
    json.dump(out, open(a.cikti, "w", encoding="utf-8"), indent=1, ensure_ascii=False); open(a.cikti, "a").write("\n")
    print(len(R), out["kayit_sayisi"], sum(r["degistirilebilir"] for r in R), hashlib.sha256(open(a.cikti, "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
