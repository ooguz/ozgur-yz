# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) karışımı: kaynak kümelerinden dengeli seçim ve sabit doğrulama bölümü.

Kullanım: python veri_seti/sft_karisim.py --ayar egitim/sft/karisim_v02.json --kok /yol/sft_uretim --cikti karisim_v02/
Ayar: {"surum", "tohum", "dogrulama_orani", "kaynaklar": [{"ad", "dosya", "sha256", "kategori": [...]|null, "n": sayı|null}]}.
- Her kaynağın dosyası sha256 ile doğrulanır. n verilmişse kaynaktan n EĞİTİM örneği seçilir; doğrulama bölümü bundan ayrıdır.
- Doğrulama bölümü grup düzeyindedir: blake2b(tohum|val|grup) < oran·2^64. Grup, aynı bilgiyi taşıyan örnekleri birleştirir
  (Vikipedi/Vikisözlük maddesi, biçimbilimde fiil, Vikiveri varlığı, Tatoeba çiftinin Türkçe cümlesi, Dolly'de bağlam metni; yoksa talimat).
  Karar yalnız tohum ve gruba bağlıdır: karışım oranları değişse de bir grup taraf değiştirmez. Doğrulamada kaynak başına
  yaklaşık aynı oran olsun diye n ile orantılı üst sınır uygulanır (round(n·oran/(1-oran))).
- Seçim ve sıra: blake2b(tohum|sec|talimat) sırası. Kaynaklar arası yinelenen talimat (büyük/küçük harf duyarsız) ilk kaynakta kalır.
- Ayarda isteğe bağlı: "kesik_ele": true (Vikipedi/Vikisözlük cevaplarından parantezi dengesiz ya da "II.", "ö." gibi kesik bitenler elenir),
  "disla": [talimat, ...] (ölçüm istemleri); "kalip_disla": [kalıp öneki, ...] (seçimden önce elenir);
  "viki_sablon_ele": true (mahalle/köy/ilçe, familya/cins, gökcismi gibi kalıplaşmış Vikipedi tanımları ve "Mahallenin ilçedeki yeri" kalıntısı);
  "sozluk_ele": true (işaret kalıntısı, kendini tanımlayan ya da boş Vikisözlük cevapları); "secim_sonrasi_disla": [kalıp öneki, ...] (seçimden sonra çıkarılır; kalan, çıkarılmamış karışımın
  alt kümesidir).
- Elenen: cevabında IPA/telaffuz parantezi olan, boş, 0x01-0x04 baytı taşıyan örnekler.
"""
import argparse, hashlib, json, os, re

IPA = re.compile(r"telaffuz|\[ˈ|ˈ|/[ˈəɪʊ]")
KESIK = re.compile(r"(?:\b[IVXLC]+|\b(?:ö|d|bkz|yy|vb|Dr|Prof))\.$")  # cümle bölme hatasıyla kesilmiş cevap
# Vikipedi bot/şablon maddelerinin kalıplaşmış ilk cümleleri (ayar "viki_sablon_ele")
VIKI_SABLON = re.compile(r"bağlı (?:bir |olan )?(?:mahalle|köy|belde|bucak|mezra|ilçe)|ilçesine bağlı|(?:familya|cins|takım|alt familya|oymak)(?:sı|sın|sına|sından|sının|ine|in|inden|ının|ına)?\b.{0,60}\b(?:cins|tür|familya|takım)|"
                         r"\b(?:bir cinstir|hayvan cinsidir|bitki cinsidir|hayvan familyasıdır|bitki familyasıdır|böcek cinsidir|bitki türüdür|örümcek türüdür|kuş türüdür|balık türüdür)|civil parish|sivil pariş|anlam(?:lar)?a gelebilir|Yeni Genel Katalog|Index Catalogue|"
                         r"yönünde bulunur\b|(?:komünüdür|yerleşim birimidir|yerleşimdir|nüfusu .{0,30} kişidir)")
VIKI_KALINTI = re.compile(r"(?:Mahallenin|Köyün|İlçenin|Beldenin) (?:ilçedeki|ildeki|Türkiye'deki|konumu|haritadaki)")
ISARET = re.compile(r"<[\w!/]|-->|</|&[a-z]+;|\{\{|\[\[|\]\]|''")
FIIL = re.compile(r'"([^"]+m[ae]k)"')


def ozet(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def anahtar(tohum, ne, s):
    return int.from_bytes(hashlib.blake2b(f"{tohum}|{ne}|{s}".encode(), digest_size=8).digest(), "big")


def grup(x):
    k = x["kategori"]
    if k == "bicimbilim":
        m = FIIL.search(x["talimat"]) or FIIL.search(x["cevap"])
        if m: return "fiil:" + m.group(1)
    if k == "cumle": return f"tatoeba:{x['kaynak_kimlik']}"
    if k == "ceviri": return f"tatoeba:{x['kaynak_kimlik'][0]}"
    if k == "olgu": return f"wd:{x['kaynak_kimlik']}"
    if x.get("kaynak_baslik"): return f"{'sozluk' if 'wiktionary' in x['kaynak_url'] else 'viki'}:{x['kaynak_baslik']}"
    if x["kalip"] == "dolly" and "\n\n" in x["talimat"]: return "dolly:" + x["talimat"].split("\n\n", 1)[1]  # aynı bağlam metni
    return "talimat:" + x["talimat"].casefold()


def sozluk_bozuk(x):
    """Vikisözlük cevabında biçim işareti kalmış, tanım sözcüğün kendisi ya da boş/noktayla başlıyor."""
    w, c = x["kaynak_baslik"].casefold(), x["cevap"]
    if ISARET.search(c): return True
    if x["kategori"] == "sozluk_anlam":
        g = c.split("\n")[1:] if "\n" in c else [c.split("): ", 1)[-1]]
        tan = [re.sub(r"^(?:\d+\. )?(?:\([^)]*\)\s*)*", "", s).strip(" .") for s in g]
        return any(not t or t.casefold() == w or t.startswith((".", ",", ";", ")")) for t in tan) or any(re.match(r"(?:\d+\. )?(?:\([^)]*\)\s*)*\.", s) for s in g)
    return w in [t.strip(" .").casefold() for t in c.split(": ", 1)[-1].split(",")]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ayar", required=True); ap.add_argument("--kok", required=True); ap.add_argument("--cikti", required=True)
    a = ap.parse_args(); ay = json.load(open(a.ayar, encoding="utf-8")); T, oran = ay["tohum"], ay["dogrulama_orani"]
    disla = {t.casefold() for t in ay.get("disla", [])}
    gor, egit, dog, rapor, elenen = set(), [], [], {}, {"yineleme": 0, "ipa": 0, "bos_ya_da_isaret": 0}
    if ay.get("kesik_ele"): elenen["kesik_cevap"] = 0
    if ay.get("disla"): elenen["dislanan_istem"] = 0
    if ay.get("viki_sablon_ele"): elenen.update(viki_sablon=0, viki_kalinti=0)
    if ay.get("sozluk_ele"): elenen["sozluk_bozuk"] = 0
    if ay.get("kalip_disla"): elenen["kalip_dislanan"] = 0
    for ks in ay["kaynaklar"]:
        yol = os.path.join(a.kok, ks["dosya"])
        assert ozet(yol) == ks["sha256"], f"{ks['ad']}: sha256 tutmuyor"
        e, d = [], []
        for satir in open(yol, encoding="utf-8"):
            x = json.loads(satir)
            if ks.get("kategori") and x["kategori"] not in ks["kategori"]: continue
            if x["kalip"].startswith(tuple(ay.get("kalip_disla", ["\0"]))): elenen["kalip_dislanan"] += 1; continue
            if x["talimat"].casefold() in disla: elenen["dislanan_istem"] += 1; continue
            if x["talimat"].casefold() in gor: elenen["yineleme"] += 1; continue
            if IPA.search(x["cevap"]): elenen["ipa"] += 1; continue
            if ay.get("kesik_ele") and x.get("kaynak_baslik") and (x["cevap"].count("(") != x["cevap"].count(")") or KESIK.search(x["cevap"])): elenen["kesik_cevap"] += 1; continue
            if ay.get("viki_sablon_ele") and x.get("kaynak_baslik") and x["kategori"] in ("tanim", "tanim_kisi", "yer", "ozet") and VIKI_SABLON.search(x["cevap"]): elenen["viki_sablon"] += 1; continue
            if ay.get("viki_sablon_ele") and VIKI_KALINTI.search(x["talimat"] + "\n" + x["cevap"]): elenen["viki_kalinti"] += 1; continue
            if ay.get("sozluk_ele") and x["kategori"].startswith("sozluk") and sozluk_bozuk(x): elenen["sozluk_bozuk"] += 1; continue
            if not x["talimat"].strip() or not x["cevap"].strip() or any(chr(c) in x["talimat"] + x["cevap"] for c in (1, 2, 3, 4)):
                elenen["bos_ya_da_isaret"] += 1; continue
            gor.add(x["talimat"].casefold()); x["karisim_kaynagi"] = ks["ad"]
            (d if anahtar(T, "val", grup(x)) < oran * 2**64 else e).append(x)
        sira = lambda x: (anahtar(T, "sec", x["talimat"]), x["talimat"])
        e.sort(key=sira); d.sort(key=sira); n = ks.get("n")
        mevcut = len(e)
        on = tuple(ay.get("secim_sonrasi_disla", []))
        if n is not None:
            assert len(e) >= n, (ks["ad"], len(e), n)
            e = e[:n]; d = d[:round(n * oran / (1 - oran))]
        if on:
            oe, od = len(e), len(d); e = [x for x in e if not x["kalip"].startswith(on)]; d = [x for x in d if not x["kalip"].startswith(on)]
            elenen["secim_sonrasi"] = elenen.get("secim_sonrasi", 0) + oe - len(e); elenen["secim_sonrasi_dogrulama"] = elenen.get("secim_sonrasi_dogrulama", 0) + od - len(d)
        egit += e; dog += d
        rapor[ks["ad"]] = {"dosya": ks["dosya"], "kategori": ks.get("kategori"), "havuz_egitim": mevcut, "egitim": len(e), "dogrulama": len(d)}
    sira = lambda x: (anahtar(T, "sira", x["talimat"]), x["talimat"])
    egit.sort(key=sira); dog.sort(key=sira)
    assert not {grup(x) for x in egit} & {grup(x) for x in dog}
    os.makedirs(a.cikti, exist_ok=True); cik = {}
    for ad, l in (("egitim.jsonl", egit), ("dogrulama.jsonl", dog)):
        with open(os.path.join(a.cikti, ad), "w", encoding="utf-8") as f:
            for x in l: f.write(json.dumps(x, ensure_ascii=False) + "\n")
        cik[ad] = {"ornek": len(l), "sha256": ozet(os.path.join(a.cikti, ad))}
    for r in rapor.values(): r["egitim_yuzde"] = round(100 * r["egitim"] / len(egit), 2)
    say = lambda l, k: dict(sorted({v: sum(x[k] == v for x in l) for v in {x[k] for x in l}}.items()))
    man = {"surum": ay["surum"], "tohum": T, "dogrulama_orani": oran, "kaynaklar": rapor, "elenen": elenen,
           "lisans_egitim": say(egit, "lisans"), "yontem_egitim": say(egit, "yontem"), "kategori_egitim": say(egit, "kategori"),
           "ayar_sha256": ozet(a.ayar), "kod_sha256": ozet(os.path.abspath(__file__)), "ciktilar": cik}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("kaynaklar", "elenen", "lisans_egitim", "yontem_egitim", "ciktilar")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
