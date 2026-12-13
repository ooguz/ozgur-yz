# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT karışımındaki istem ve sarmalayıcı kalıplarını insan yazımıyla değiştirir (sft_sablonlar.py).

  denetle  --girdi karisim/                         her örnek şablonuna tam uyuyor mu
  dok      --girdi karisim/ --cikti kaliplar.json   tekil kalıp listesi: kimlik, tur, uretec, kalip, yer_tutucular, ornek_dolu_hali, kullanim_sayisi
  yaz      --girdi karisim/ --kaliplar insan.json --cikti yeni/   örnekleri insan kalıplarıyla yeniden kurar (egitim ve dogrulama)
insan.json: {"<kimlik>": {"metinler": ["...", ...], "yazar": "takma ad", "lisans": "CC0-1.0"}}. Her metin, kalıbın yer tutucularının HEPSİNİ taşımalı
(her biri en az bir kez; fazladan yer tutucu olmaz); "{" "}" başka amaçla kullanılamaz. Birden çok metin varsa örneğe blake2b(kimlik|talimat) ile biri
düşer. Dosyada olmayan kimlikler değişmez. Değişen örnekte "kalip_yazari": {"istem": ..., "cevap": ...} alanı eklenir. Deterministik.
Sarmalayıcı: cevapta değerler dışında sözcük taşıyan şablonlar (salt "{a} + {b} = {c}." gibiler listelenmez)."""
import argparse, collections, hashlib, json, os, re, string, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_kalip as K, sft_sablonlar as S  # noqa: E402,E401


def desen(s):
    gor, out = set(), ""
    for t, f, _, _ in string.Formatter().parse(s):
        out += re.escape(t)
        if f is not None: out += f"(?P={f})" if f in gor else f"(?P<{f}>.+?)"; gor.add(f)
    return re.compile(out, re.S)


ISTEM, CEVAP = {}, {}
for kalip, q, c in S.TABLO: ISTEM[kalip] = q; CEVAP[kalip] = c
D = {}
def eslesme(sablon, metin):
    if sablon not in D: D[sablon] = desen(sablon)
    m = D[sablon].fullmatch(metin); return m.groupdict() if m else None


def sozcuklu(s): return bool(re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{2,}", re.sub(r"\{[^}]*\}", "", s)))
def anahtar(tur, s): return f"{tur}.{hashlib.blake2b(s.encode(), digest_size=5).hexdigest()}"


def coz(x):
    """Örneğin kullandığı (tur, şablon, değerler) listesi; tanınmayan parça None."""
    k = x["kalip"]
    if k == "dolly": return []
    if k.startswith("okuma."):
        _, t, kn, b = k.split("."); soru, bic = S.OKUMA_SORU[f"okuma.{t.replace('_yok', '')}.{kn}"], S.OKUMA_BICIM[f"okuma.bicim.{b}"]
        # soru, biçimin Q yerinde: soru desenini yerleştirip bütün istemi eşle
        ic = "".join(re.escape(t2) + ({"Q": f"(?P<Q>{'.+?' if soru is None else D.setdefault(soru, desen(soru)).pattern})", "P": "(?P<P>.+)"}[f] if f else "") for t2, f, _, _ in string.Formatter().parse(bic))
        m = re.compile(ic, re.S).fullmatch(x["talimat"]); r = [("bicim", bic, {"P": m["P"], "Q": m["Q"]}) if m else None, ("soru", soru, {f: m[f] for f in K.tutucular(soru)}) if m else None]
        if t == "ilce": g = eslesme(S.OKUMA_CEVAP["okuma.ilce"], x["cevap"]); r.append(("sarmalayici", S.OKUMA_CEVAP["okuma.ilce"], g) if g else None)
        return r
    if k not in ISTEM: return [None]
    r = []
    for tur, l, metin in (("istem", ISTEM[k], x["talimat"]), ("sarmalayici", CEVAP[k], x["cevap"])):
        if not l: continue
        for s in l:
            g = eslesme(s, metin)
            if g is not None: r.append((tur, s, g)); break
        else: r.append(None)
    return r


def oku(p): return [json.loads(l) for l in open(p, encoding="utf-8")]


def dok(a):
    d = [x for b in ("egitim",) for x in oku(os.path.join(a.girdi, b + ".jsonl"))]; kay = collections.OrderedDict()
    for x in d:
        for e in coz(x):
            tur, s, g = e
            if tur == "sarmalayici" and not sozcuklu(s): continue
            t = "sarmalayici" if tur == "sarmalayici" else "istem"
            r = kay.setdefault((t, s), {"kimlik": anahtar(t, s), "tur": t, "uretec": set(), "kalip_alani": set(), "kalip": s, "yer_tutucular": K.tutucular(s), "ornek_dolu_hali": None, "kullanim_sayisi": 0})
            r["uretec"].add(S.uretec(x["kalip"])); r["kalip_alani"].add(x["kalip"] if not x["kalip"].startswith("okuma.") else ".".join(x["kalip"].split(".")[:2])); r["kullanim_sayisi"] += 1
            dolu = s.format(**g)
            if r["ornek_dolu_hali"] is None or len(dolu) < len(r["ornek_dolu_hali"]): r["ornek_dolu_hali"] = dolu
    R = sorted(kay.values(), key=lambda r: (r["tur"], sorted(r["uretec"]), r["kalip"]))
    for r in R: r["uretec"] = sorted(r["uretec"]); r["kalip_alani"] = sorted(r["kalip_alani"])
    assert len({r["kimlik"] for r in R}) == len(R)
    out = {"aciklama": "Karışımdaki YZ yazımı istem (soru) ve cevap sarmalayıcı kalıpları, tekil. Dolly hariç. ornek_dolu_hali: en kısa dolu örnek. İnsan yazımı dosyası biçimi: "
                       '{"<kimlik>": {"metinler": ["...", "..."], "yazar": "takma ad", "lisans": "CC0-1.0"}}; yer tutucuların hepsi korunmalı.',
           "karisim": os.path.basename(os.path.abspath(a.girdi)), "egitim_sha256": hashlib.sha256(open(os.path.join(a.girdi, "egitim.jsonl"), "rb").read()).hexdigest(),
           "ozet": dict(sorted(collections.Counter(f"{r['tur']}|{'+'.join(r['uretec'])}" for r in R).items())), "kayitlar": R}
    json.dump(out, open(a.cikti, "w", encoding="utf-8"), indent=1, ensure_ascii=False); open(a.cikti, "a").write("\n")
    print(len(R), dict(collections.Counter(r["tur"] for r in R)), out["ozet"], hashlib.sha256(open(a.cikti, "rb").read()).hexdigest())


def denetle(a):
    for b in ("egitim", "dogrulama"):
        say, kotu = collections.Counter(), []
        for x in oku(os.path.join(a.girdi, b + ".jsonl")):
            e = coz(x); say["dolly" if x["kalip"] == "dolly" else "uydu" if None not in e else "uymadi"] += 1
            if None in e: kotu.append((x["kalip"], x["talimat"][-100:], x["cevap"][:100]))
            for q in e:
                if q and q[0] != "bicim" and q[0] != "soru" and q[1].format(**q[2]) != (x["talimat"] if q[0] == "istem" else x["cevap"]) : say["geri_kurulmadi"] += 1
        print(b, dict(say), collections.Counter(k for k, _, _ in kotu).most_common(8), kotu[:4])


def yaz(a):
    H = json.load(open(a.kaliplar, encoding="utf-8")) if a.kaliplar else {}
    kullan, gecerli, carpisma = collections.Counter(), {}, [0]
    for kalip, q, c in S.TABLO:
        for t, l in (("istem", q), ("sarmalayici", c)):
            for s in l: gecerli[anahtar(t, s)] = s
    for s in [*S.OKUMA_SORU.values(), *S.OKUMA_BICIM.values()]: gecerli[anahtar("istem", s)] = s
    for s in S.OKUMA_CEVAP.values(): gecerli[anahtar("sarmalayici", s)] = s
    for k, v in H.items():
        if k not in gecerli: raise SystemExit(f"bilinmeyen kimlik: {k}")
        if not v.get("metinler"): raise SystemExit(f"{k}: metinler boş")
        for m in v["metinler"]:
            if K.tutucular(m) != K.tutucular(gecerli[k]): raise SystemExit(f"{k}: yer tutucular {K.tutucular(m)}, gereken {K.tutucular(gecerli[k])}")
    def sec(t, s, x):
        k = anahtar(t, s)
        if k not in H: return s, None
        l = H[k]["metinler"]; i = int.from_bytes(hashlib.blake2b(f"{k}|{x['talimat']}".encode(), digest_size=8).digest(), "big") % len(l); kullan[k] += 1; return l[i], (H[k].get("yazarlar") or [H[k].get("yazar", "?")] * len(l))[i]
    os.makedirs(a.cikti, exist_ok=True); cik = {}
    for b in ("egitim", "dogrulama"):
        yol = os.path.join(a.cikti, b + ".jsonl"); gor = set()
        with open(yol, "w", encoding="utf-8") as f:
            for x in oku(os.path.join(a.girdi, b + ".jsonl")):
                p = {e[0]: e for e in coz(x)}; yz = {}; yeni = dict(x)
                if "istem" in p: s, w = sec("istem", p["istem"][1], x); yeni["talimat"] = s.format(**p["istem"][2]) if w else x["talimat"]; yz.update({"istem": w} if w else {})
                if "bicim" in p:
                    q, w1 = sec("istem", p["soru"][1], x); bi, w2 = sec("istem", p["bicim"][1], x)
                    if w1 or w2: yeni["talimat"] = bi.format(P=p["bicim"][2]["P"], Q=q.format(**p["soru"][2]) if w1 else p["bicim"][2]["Q"]); yz["istem"] = "+".join(sorted({w for w in (w1, w2) if w}))
                if "sarmalayici" in p: s, w = sec("sarmalayici", p["sarmalayici"][1], x); yeni["cevap"] = s.format(**p["sarmalayici"][2]) if w else x["cevap"]; yz.update({"cevap": w} if w else {})
                if yz: yeni["kalip_yazari"] = yz
                if yeni["talimat"].casefold() in gor:  # insan kalıbı iki örneği aynı soruya indirdiyse özgün istem korunur
                    yeni["talimat"] = x["talimat"]; carpisma[0] += 1
                    if "kalip_yazari" in yeni:
                        yeni["kalip_yazari"].pop("istem", None)
                        if not yeni["kalip_yazari"]: yeni.pop("kalip_yazari")
                gor.add(yeni["talimat"].casefold()); f.write(json.dumps(yeni, ensure_ascii=False) + "\n")
        cik[b + ".jsonl"] = {"sha256": hashlib.sha256(open(yol, "rb").read()).hexdigest(), "ornek": len(gor)}
    man = {"yontem": "yeniden_yazim", "girdi_manifest_sha256": hashlib.sha256(open(os.path.join(a.girdi, "manifest.json"), "rb").read()).hexdigest(),
           "kaliplar_sha256": hashlib.sha256(open(a.kaliplar, "rb").read()).hexdigest() if a.kaliplar else None, "degisen_kullanim": dict(sorted(kullan.items())), "yineleme_nedeniyle_ozgun_istem": carpisma[0], "ciktilar": cik}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False); print(json.dumps(cik), sum(kullan.values()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("komut", choices=["denetle", "dok", "yaz"]); ap.add_argument("--girdi", required=True); ap.add_argument("--kaliplar"); ap.add_argument("--cikti")
    a = ap.parse_args(); {"denetle": denetle, "dok": dok, "yaz": yaz}[a.komut](a)
