# SPDX-License-Identifier: GPL-3.0-or-later
"""Cevap Defteri'nden gelen insan yazımı tam cevapları karışıma ekler ve kalıp yazımlarını (kalip_yazimlari.json) sft_yeniden_yaz.py biçimine çevirir.

  cevirKalip --kaliplar kalip_yazimlari.json --cikti insan_kaliplar.json
      girdi {kimlik: [{metinler, yazar, yazar_kimligi, lisans, zaman}, ...]}; aynı kimliğe birden çok yazar olabilir. Yer tutucuları tutmayan, "{" "}" bozuk metinler atlanır ve sayılır. Yalnız istem.* ve sarmalayici.*
      kimlikleri kullanılır (diğerleri üreteç kalıbıdır; sayısı yazdırılır). Yinelenen metin bir kez; sıra (zaman, yazar_kimligi, metin).
  ekle --girdi karisim/ --cevaplar cevaplar.jsonl --cikti yeni/ [--istekler istekler.jsonl] [--degerlendirme dosyalar] [--disla istemler.py ...]
      her satır (cevap_defteri.jsonl): {"gorev": "bilmiyorum-001", "grup", "istem", "istem_ozgun", "cevap", "yazar", "yazar_kimligi", "lisans", "yontem",
      "zaman"}. talimat = istem (boşsa istem_ozgun, o da boşsa istekler.jsonl'den gorev ile). Eski adlar (no, talimat) da okunur. yontem "insan" değilse
      atlanır. İstem yazarca değiştirildiyse örneğe "istem_yazari" eklenir. Kabul edilen lisanslar: CC0-1.0, CC BY 4.0, CC BY-SA 4.0. Eksik talimat, boş cevap, 3 sözcükten kısa olmayan
      ama yasak içerikli (bağlantı, e-posta, telefon) satırlar, "yz": true işaretliler, değerlendirme çakışanları ve birebir yinelenenler atlanır
      (sayıları manifestte). Örnekler yontem="insan", kategori="insan_cevap". Doğrulama bölümü talimat özetiyle sabit (%5). Deterministik.
"""
import argparse, collections, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_sablon as S  # noqa: E402
import sft_karisim as KR  # noqa: E402
import sft_kalip as K, sft_yeniden_yaz as Y, sft_sablonlar as SB  # noqa: E402,E401

KABUL = {"CC0-1.0", "CC BY 4.0", "CC BY-SA 4.0"}
KISISEL = re.compile(r"https?://|www\.|[\w.+-]+@[\w-]+\.\w+|\+?\d[\d ()-]{9,}\d")


def oku(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def gecerli_kaliplar():
    g = {}
    for _, q, c in SB.TABLO:
        for t, l in (("istem", q), ("sarmalayici", c)):
            for m in l: g[Y.anahtar(t, m)] = m
    for m in [*SB.OKUMA_SORU.values(), *SB.OKUMA_BICIM.values()]: g[Y.anahtar("istem", m)] = m
    for m in SB.OKUMA_CEVAP.values(): g[Y.anahtar("sarmalayici", m)] = m
    return g


def cevir(a):
    gec = gecerli_kaliplar()
    d = json.load(open(a.kaliplar, encoding="utf-8")); out, atla = {}, collections.Counter()
    for k, l in d.items():
        if not k.startswith(("istem.", "sarmalayici.")): atla["baska_kimlik"] += 1; continue
        if k not in gec: atla["bilinmeyen_kimlik"] += 1; continue
        l = [l] if isinstance(l, dict) else l; mt = []
        for e in sorted(l, key=lambda e: (str(e.get("zaman", "")), str(e.get("yazar_kimligi", "")))):
            if e.get("lisans", "CC0-1.0") not in KABUL: atla["lisans"] += 1; continue
            for m in e.get("metinler") or []:
                m = m.strip() if isinstance(m, str) else ""
                try: tut = K.tutucular(m) if m else None
                except ValueError: tut = None
                if not m: atla["bos_metin"] += 1
                elif tut != K.tutucular(gec[k]): atla["yer_tutucu"] += 1
                elif KISISEL.search(m): atla["kisisel_ya_da_baglanti"] += 1
                elif m not in [x for x, _ in mt]: mt.append((m, str(e.get("yazar") or e.get("yazar_kimligi") or "?")))
        if not mt: atla["bos"] += 1; continue
        out[k] = {"metinler": [m for m, _ in mt], "yazarlar": [y for _, y in mt], "yazar": "+".join(sorted({y for _, y in mt})), "lisans": sorted({e.get("lisans", "CC0-1.0") for e in l})[0]}
    json.dump(dict(sorted(out.items())), open(a.cikti, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps({"kalip": len(out), "metin": sum(len(v["metinler"]) for v in out.values()), "atlanan": dict(atla)}, ensure_ascii=False))


def ekle(a):
    man = json.load(open(os.path.join(a.girdi, "manifest.json"))); istek = {x["no"]: x for x in oku(a.istekler)} if a.istekler else {}
    kirli, deg = S.degerlendirme_kumesi(a.degerlendirme); disla = set()
    for p in a.disla:
        sys.path.insert(0, os.path.dirname(os.path.abspath(p))); disla |= {t.casefold() for _, t, _ in __import__(os.path.basename(p)[:-3]).ISTEMLER}
    say, yeni, gor = collections.Counter(), [], set()
    for x in sorted(oku(a.cevaplar), key=lambda x: (str(x.get("gorev") or x.get("no") or ""), str(x.get("zaman", "")), str(x.get("yazar_kimligi", "")), str(x.get("cevap", "")))):
        no = x.get("gorev") or x.get("no"); ist = istek.get(no); t = (x.get("istem") or x.get("talimat") or x.get("istem_ozgun") or (ist or {}).get("talimat") or "").strip(); c = (x.get("cevap") or "").strip()
        ne = None
        if not t: ne = "talimat_yok"
        elif not c or len(c) < 2: ne = "bos_cevap"
        elif x.get("lisans", "CC0-1.0") not in KABUL: ne = "lisans"
        elif x.get("yontem", "insan") != "insan": ne = "yontem_insan_degil"
        elif x.get("yz") is True or str(x.get("onay", "")).lower() in ("hayir", "hayır", "false"): ne = "onaysiz_ya_da_yz"
        elif KISISEL.search(c): ne = "kisisel_ya_da_baglanti"
        elif t.casefold() in disla: ne = "olcum_istemi"
        elif (t.casefold(), c.casefold()) in gor: ne = "yineleme"
        elif kirli and (S.parcalar8(t) | S.parcalar8(c)) & kirli: ne = "cakisma"
        elif any(chr(k) in t + c for k in (1, 2, 3, 4)): ne = "isaret"
        if ne: say[ne] += 1; continue
        gor.add((t.casefold(), c.casefold())); say["eklendi"] += 1
        o = {"talimat": t, "cevap": c, "kategori": "insan_cevap", "kalip": "insan_cevap", "kaynak": "Cevap Defteri", "kaynak_kimlik": no, "grup": x.get("grup"), "katkici": x.get("yazar") or x.get("yazar_kimligi") or "anonim", "lisans": x.get("lisans", "CC0-1.0"), "yontem": "insan", "karisim_kaynagi": "cevap_defteri"}
        oz = (x.get("istem_ozgun") or (ist or {}).get("talimat") or "").strip()
        if oz and t != oz: o["istem_yazari"] = o["katkici"]; o["istem_ozgun"] = oz; say["istem_yeniden_yazilmis"] += 1
        if ist and ist.get("kaynak_url"): o.update(kaynak_url=ist["kaynak_url"], lisans="CC BY-SA 4.0")  # isteğin metni Vikipedi'den
        yeni.append(o)
    os.makedirs(a.cikti, exist_ok=True); bol = {"egitim.jsonl": [], "dogrulama.jsonl": []}
    # bir talimatın bütün cevapları aynı bölümde: grup = talimat
    for o in yeni: bol["dogrulama.jsonl" if KR.anahtar(man["tohum"], "val", "talimat:" + o["talimat"].casefold()) < man["dogrulama_orani"] * 2**64 else "egitim.jsonl"].append(o)
    cik = {}
    for f, l in bol.items():
        eski = oku(os.path.join(a.girdi, f)); egit_t = {x["talimat"].casefold() for x in eski}
        l = sorted(l, key=lambda o: KR.anahtar(man["tohum"], "sira", o["talimat"] + "|" + o["cevap"])); yol = os.path.join(a.cikti, f)
        with open(yol, "w", encoding="utf-8") as fo:
            for x in sorted(eski + l, key=lambda x: (KR.anahtar(man["tohum"], "sira", x["talimat"]), x["talimat"], x["cevap"])) if l else eski: fo.write(json.dumps(x, ensure_ascii=False) + "\n")
        cik[f] = {"ornek": len(eski) + len(l), "insan_eklenen": len(l), "sha256": KR.ozet(yol)}
    ust = dict(man); ust.update({"insan_ekleme": {"kaynak_sha256": KR.ozet(a.cevaplar), "sayac": dict(say), "yazar_sayisi": len({o["katkici"] for o in yeni}), "lisans": dict(collections.Counter(o["lisans"] for o in yeni)), "degerlendirme_dosyalari": deg,
                                                  "kod_sha256": KR.ozet(os.path.abspath(__file__))}, "ciktilar": cik})
    json.dump(ust, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False); print(json.dumps({"sayac": dict(say), "ciktilar": cik}, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); s = ap.add_subparsers(dest="komut", required=True)
    c = s.add_parser("cevirKalip"); c.add_argument("--kaliplar", required=True); c.add_argument("--cikti", required=True)
    e = s.add_parser("ekle"); e.add_argument("--girdi", required=True); e.add_argument("--cevaplar", required=True); e.add_argument("--cikti", required=True); e.add_argument("--istekler"); e.add_argument("--degerlendirme", nargs="*", default=[]); e.add_argument("--disla", nargs="*", default=[])
    a = ap.parse_args(); {"cevirKalip": cevir, "ekle": ekle}[a.komut](a)
