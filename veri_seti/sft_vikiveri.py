# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: Vikiveri (CC0) olgularından kısa ve kesin cevaplı Türkçe sorular.

Üç adım (tekrarlanabilirlik için ağ yalnız ikinci adımda kullanılır, sonucu önbelleğe yazılır):
  sec   python veri_seti/sft_vikiveri.py sec --wiki trwiki-...json.gz --cikti vikiveri/ [--n 6000]
        Türkçe Vikipedi dökümünden en çok iç bağlantı alan --n maddenin Vikiveri kimliği (sıra: -incoming_links, page_id).
  cek   python veri_seti/sft_vikiveri.py cek --cikti vikiveri/
        wbgetentities ile 50'şerli toplu istek (istekler arası 1 sn (varlık) ve 5 sn (etiket), maxlag=5, 429'da Retry-After'a uyulur; kişisel
        bilgi içermeyen User-Agent). Etiket adımı kesilirse kaldığı yerden sürer. Varlıklar
        (iddialar, tr/en etiketleri, lastrevid) ve kullanılan değer varlıklarının Türkçe etiketleri .jsonl.gz önbelleğe yazılır;
        her varlığın revizyon kimliği kaydedilir. Önbellek varsa yeniden çekilmez.
  uret  python veri_seti/sft_vikiveri.py uret --onbellek vikiveri/ --cikti sft_vikiveri/ [--hedef 2000] --degerlendirme ...
        Yalnız önbellekten, deterministik.
Sorular (Türkçe etiketi olan varlıklar ve değerler): kişi (P31=Q5) için doğum/ölüm tarihi (P569/P570), doğum/ölüm yeri
(P19/P20), meslek (P106), vatandaşlık (P27); ülke (P31=Q6256/Q3624078) için başkent (P36), para birimi (P38), resmî dil (P37),
kıta (P30); nüfusu olan yerler için ülke (P17) ve nüfus (P1082, P585 tarihiyle, yılı belirtilir); yükseklik (P2044, metre),
uzunluk (P2043, km; yalnız nehirler), kuruluş yılı (P571) ve kurucu (P112). Yükseklik yalnız dağlar içindir.
Alınmayanlar: bitiş tarihi (P582) olan eski değerler; tek sözcüklük (belirsiz) kişi adları; yazar/yayım (P50/P577).
Jülyen takvimli tarihlerde yalnız yıl yazılır.
Tarihler duyarlığına göre (gün/ay/yıl) Türkçe yazılır; MÖ tarihler ve duyarlığı yıldan kaba olanlar atlanır.
Lisans: CC0-1.0 (Vikiveri). Şema: talimat, cevap, kategori="olgu", kalip, kaynak_url (revizyonlu), kaynak_kimlik, kaynak_revizyon,
lisans, yontem="sablon".
"""
import argparse, gzip, heapq, json, os, random, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_sablon as S  # noqa: E402
from sft_program import AYLAR, sayi_yaz  # noqa: E402

UA = "ozgur-yz-egitim/0.1 (tekrarlanabilir egitim)"
API = "https://www.wikidata.org/w/api.php"
OZELLIK = ["P31", "P569", "P570", "P19", "P20", "P106", "P27", "P36", "P38", "P37", "P30", "P17", "P1082", "P585", "P2044",
           "P2043", "P50", "P577", "P571", "P112"]
KISI, ULKE = {"Q5"}, {"Q6256", "Q3624078"}
DAG, NEHIR = {"Q8502", "Q8072", "Q207326"}, {"Q4022", "Q55659167"}  # dağ/yanardağ/zirve (sıradağ değil); nehir
JULYEN = "http://www.wikidata.org/entity/Q1985786"
METRE, KM = "http://www.wikidata.org/entity/Q11573", "http://www.wikidata.org/entity/Q828224"


def istek(params):
    """Nazik istek: 429/5xx'te Retry-After başlığına uyar, yoksa 60, 120, … sn bekler (en çok 8 deneme)."""
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "maxlag": "5"})
    son = None
    for deneme in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                d = json.load(r)
            if "error" in d and d["error"].get("code") == "maxlag":
                time.sleep(10 * (deneme + 1)); continue
            return d
        except urllib.error.HTTPError as e:
            son = e; bekle = int(e.headers.get("Retry-After") or 0) or 60 * (deneme + 1)
            print(f"HTTP {e.code}; {bekle} sn bekleniyor", flush=True); time.sleep(bekle)
        except Exception as e:  # noqa: BLE001
            son = e; time.sleep(30 * (deneme + 1))
    raise RuntimeError(f"istek başarısız: {son}")


def sec(a):
    yigin = []
    for d, kesik in S.maddeler(a.wiki):
        if kesik:
            break
        q = d.get("wikibase_item")
        if d.get("namespace") == 0 and q:
            o = (d.get("incoming_links") or 0, -int(d.get("page_id") or 0), q, d.get("title"))
            (heapq.heappush if len(yigin) < a.n else heapq.heappushpop)(yigin, o)
    secilen = sorted(yigin, reverse=True)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "secilen.tsv"), "w", encoding="utf-8") as f:
        for il, sid, q, t in secilen:
            f.write(f"{q}\t{t}\t{il}\t{-sid}\n")
    print(len(secilen), "varlık seçildi")


def cek(a):
    yol_v, yol_e = os.path.join(a.cikti, "varliklar.jsonl.gz"), os.path.join(a.cikti, "etiketler.jsonl.gz")
    kimlikler = [l.split("\t")[0] for l in open(os.path.join(a.cikti, "secilen.tsv"), encoding="utf-8")]
    if not os.path.exists(yol_v):
        with gzip.open(yol_v + ".tmp", "wt", encoding="utf-8") as f:
            for i in range(0, len(kimlikler), 50):
                r = istek({"action": "wbgetentities", "ids": "|".join(kimlikler[i:i + 50]), "props": "claims|labels|info",
                           "languages": "tr|en"})
                for q in kimlikler[i:i + 50]:
                    v = r["entities"].get(q, {})
                    iddia = {p: v.get("claims", {}).get(p, []) for p in OZELLIK if p in v.get("claims", {})}
                    f.write(json.dumps({"id": q, "lastrevid": v.get("lastrevid"), "labels": v.get("labels", {}), "claims": iddia},
                                       ensure_ascii=False, sort_keys=True) + "\n")
                time.sleep(1)
        os.replace(yol_v + ".tmp", yol_v)
    if not os.path.exists(yol_e):
        gerek = set()
        for v in map(json.loads, gzip.open(yol_v, "rt", encoding="utf-8")):
            for p, l in v["claims"].items():
                for c in l:
                    dv = c.get("mainsnak", {}).get("datavalue", {})
                    if dv.get("type") == "wikibase-entityid":
                        gerek.add(dv["value"]["id"])
        gerek = sorted(gerek); ara = yol_e + ".ara.jsonl"  # kaldığı yerden sürdürmek için düz metin ara dosya
        bitti = {json.loads(l)["id"] for l in open(ara, encoding="utf-8")} if os.path.exists(ara) else set()
        with open(ara, "a", encoding="utf-8") as f:
            for i in range(0, len(gerek), 50):
                grup = gerek[i:i + 50]
                if all(q in bitti for q in grup):
                    continue
                r = istek({"action": "wbgetentities", "ids": "|".join(grup), "props": "labels|info", "languages": "tr"})
                for q in grup:
                    v = r["entities"].get(q, {})
                    f.write(json.dumps({"id": q, "lastrevid": v.get("lastrevid"), "tr": v.get("labels", {}).get("tr", {}).get("value")},
                                       ensure_ascii=False, sort_keys=True) + "\n")
                f.flush(); time.sleep(5)
        satirlar = {json.loads(l)["id"]: l for l in open(ara, encoding="utf-8")}
        with gzip.open(yol_e + ".tmp", "wt", encoding="utf-8") as g:  # sıralı ve tekil: sürdürme sırası sonucu etkilemez
            for q in gerek:
                g.write(satirlar[q])
        os.replace(yol_e + ".tmp", yol_e); os.remove(ara)
    print("önbellek:", S.dosya_ozeti(yol_v), S.dosya_ozeti(yol_e))


def degerler(v, p, etiket):
    """Bir özelliğin (sıralamaya göre) değerleri; önce 'preferred', yoksa 'normal'; 'deprecated' atlanır."""
    l = [c for c in v["claims"].get(p, []) if c.get("rank") != "deprecated" and c.get("mainsnak", {}).get("snaktype") == "value"
         and "P582" not in c.get("qualifiers", {})]  # bitiş tarihi olan (eski) değerler alınmaz
    tercih = [c for c in l if c.get("rank") == "preferred"]
    return tercih or l


def tarih(dv):
    t, kesin = dv["value"]["time"], dv["value"]["precision"]
    if t.startswith("-") or kesin < 9:
        return None
    y, m, g = int(t[1:5]), int(t[6:8]), int(t[9:11])
    if dv["value"].get("calendarmodel") == JULYEN: return f"{y}"  # Jülyen günü bugünkü takvimle karışmasın
    if kesin >= 11 and m and g: return f"{g} {AYLAR[m - 1]} {y}"
    if kesin == 10 and m: return f"{AYLAR[m - 1]} {y}"
    return f"{y}"


def etk(dv, E):
    return E.get(dv["value"]["id"]) if dv.get("type") == "wikibase-entityid" else None


def sorular(v, E):
    X = (v["labels"].get("tr") or {}).get("value")
    if not X:
        return []
    kisi_adi_belirsiz = len(X.split()) < 2  # "Ali", "Ömer" gibi tek sözcüklük kişi adları belirsiz
    tur = {etk(c["mainsnak"]["datavalue"], {}) or c["mainsnak"]["datavalue"]["value"]["id"] for c in degerler(v, "P31", E)
           if c["mainsnak"].get("datavalue", {}).get("type") == "wikibase-entityid"}
    out = []
    def ilk(p):
        l = degerler(v, p, E); return l[0]["mainsnak"]["datavalue"] if l else None
    def adlar(p, en_cok=3):
        a = []
        for c in degerler(v, p, E):
            x = etk(c["mainsnak"]["datavalue"], E)
            if x and x not in a: a.append(x)
        return a[:en_cok]
    if tur & KISI and kisi_adi_belirsiz:
        return []
    if tur & KISI:
        for p, kal, cev in (("P569", ["{X} ne zaman doğdu?", "{X} hangi tarihte dünyaya geldi?"], "{X}, {T} tarihinde doğdu."),
                            ("P570", ["{X} ne zaman öldü?", "{X} hangi tarihte hayatını kaybetti?"], "{X}, {T} tarihinde hayatını kaybetti.")):
            dv = ilk(p); T = tarih(dv) if dv else None
            if T:
                yil = T.isdigit(); out.append((f"olgu.{p}", kal, cev.replace("{T} tarihinde", "{T} yılında") if yil else cev, {"X": X, "T": T}))
        for p, kal, cev in (("P19", ["{X} nerede doğdu?", "{X} nerede dünyaya geldi?"], "{X}, {Y} doğumludur."),
                            ("P20", ["{X} nerede öldü?", "{X} hayatını nerede kaybetti?"], "Ölüm yeri: {Y}.")):
            Y = adlar(p, 1)
            if Y: out.append((f"olgu.{p}", kal, cev, {"X": X, "Y": Y[0]}))
        M = adlar("P106")
        if M: out.append(("olgu.P106", ["{X} hangi meslekle tanınır?", "{X} ne iş yapar ya da yapardı?"], "{X} şu meslekleriyle tanınır: {Y}.", {"X": X, "Y": ", ".join(M)}))
        U = adlar("P27", 2)
        if U: out.append(("olgu.P27", ["{X} hangi ülkenin vatandaşı olarak kayıtlıdır?"], "{X} için kayıtlı vatandaşlık: {Y}.", {"X": X, "Y": " ve ".join(U)}))
    if tur & ULKE:
        for p, kal, cev, n in (("P36", ["{X} ülkesinin başkenti neresidir?", "{X} ülkesinin başkenti hangi şehirdir?"], "{X} ülkesinin başkenti {Y}.", 1),
                               ("P38", ["{X} ülkesinde hangi para birimi kullanılır?"], "{X} ülkesinin para birimi: {Y}.", 2),
                               ("P37", ["{X} ülkesinin resmî dili nedir?", "{X} ülkesinde hangi diller resmîdir?"], "{X} ülkesinin resmî dili: {Y}.", 3),
                               ("P30", ["{X} hangi kıtada yer alır?"], "{X}, {Y} kıtasında yer alır.", 2)):
            Y = adlar(p, n)
            if Y: out.append((f"olgu.{p}", kal, cev, {"X": X, "Y": " ve ".join(Y) if p == "P30" else ", ".join(Y)}))
    if "P1082" in v["claims"]:
        en_iyi = None
        for c in degerler(v, "P1082", E):
            q = c.get("qualifiers", {}).get("P585", [])
            T = tarih(q[0]["datavalue"]) if q and q[0].get("snaktype") == "value" else None
            if T:
                y = int(T.split()[-1]); n = int(float(c["mainsnak"]["datavalue"]["value"]["amount"]))
                if en_iyi is None or y > en_iyi[0]: en_iyi = (y, n)
        if en_iyi and en_iyi[1] > 0:
            out.append(("olgu.P1082", ["{X} nüfusu kaçtır?", "{X} kaç kişinin yaşadığı bir yerdir?"],
                        "{Y} yılı verisine göre {X} nüfusu {N} kişidir.", {"X": X, "Y": str(en_iyi[0]), "N": sayi_yaz(en_iyi[1])}))
        if not tur & ULKE:
            U = adlar("P17", 1)
            if U and U[0] != X: out.append(("olgu.P17", ["{X} hangi ülkededir?"], "{X}, {Y} sınırları içindedir.", {"X": X, "Y": U[0]}))
    for p, tipler, birim, kal, cev in (
            ("P2044", DAG, METRE, ["{X} kaç metre yüksekliktedir?", "{X} deniz seviyesinden ne kadar yüksektir?"], "{X}, deniz seviyesinden {N} metre yüksekliktedir."),
            ("P2043", NEHIR, KM, ["{X} kaç kilometre uzunluğundadır?"], "{X} yaklaşık {N} kilometre uzunluğundadır.")):
        dv = ilk(p)
        if tur & tipler and dv and dv["value"].get("unit") == birim:
            out.append((f"olgu.{p}", kal, cev, {"X": X, "N": sayi_yaz(round(float(dv["value"]["amount"])))}))
    # P50 (yazar) ve P577 (yayım) kullanılmaz: "Tevrat → Musa" gibi tartışmalı atıflar ve yanlış fiil ("film yayımlandı") üretiyordu
    dv = ilk("P571"); T = tarih(dv) if dv else None
    if T and not (tur & KISI): out.append(("olgu.P571", ["{X} hangi yıl kuruldu ya da başladı?", "{X} için kuruluş ya da başlangıç yılı nedir?"], "{X} için kayıtlı kuruluş ya da başlangıç yılı {T}.", {"X": X, "T": T.split()[-1]}))
    K = adlar("P112", 2)
    if K and not (tur & KISI): out.append(("olgu.P112", ["{X} kim tarafından kuruldu?"], "{X}, {Y} tarafından kuruldu.", {"X": X, "Y": " ve ".join(K)}))
    return out


def uret(a):
    E = {e["id"]: e["tr"] for e in map(json.loads, gzip.open(os.path.join(a.onbellek, "etiketler.jsonl.gz"), "rt", encoding="utf-8")) if e["tr"]}
    kirli, deg_ozet = S.degerlendirme_kumesi(a.degerlendirme)
    adaylar = []
    for v in map(json.loads, gzip.open(os.path.join(a.onbellek, "varliklar.jsonl.gz"), "rt", encoding="utf-8")):
        for tur, kaliplar, cevap, alan in sorular(v, E):
            adaylar.append((v["id"], v["lastrevid"], tur, kaliplar, cevap, alan))
    r = random.Random(a.tohum); r.shuffle(adaylar)
    sinir = {}; sayac = {"aday": len(adaylar), "tur_siniri": 0, "cakisma": 0, "yineleme": 0}; gor, n, dag = set(), 0, {}
    yol = os.path.join(a.cikti, "sft_vikiveri.jsonl"); os.makedirs(a.cikti, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        for q, rev, tur, kaliplar, cevap, alan in adaylar:
            if sinir.get(tur, 0) >= a.tur_basina:
                sayac["tur_siniri"] += 1; continue
            rr = random.Random(f"{a.tohum}:v:{q}:{tur}"); k = rr.randrange(len(kaliplar))
            talimat, cvp = kaliplar[k].format(**alan), cevap.format(**alan)
            if talimat in gor:
                sayac["yineleme"] += 1; continue
            if kirli and (S.parcalar8(talimat) | S.parcalar8(cvp)) & kirli:
                sayac["cakisma"] += 1; continue
            gor.add(talimat); sinir[tur] = sinir.get(tur, 0) + 1
            f.write(json.dumps({"talimat": talimat, "cevap": cvp, "kategori": "olgu", "kalip": f"{tur}.{k}",
                                "kaynak_url": f"https://www.wikidata.org/w/index.php?title={q}&oldid={rev}", "kaynak_kimlik": q,
                                "kaynak_revizyon": rev, "lisans": "CC0-1.0", "yontem": "sablon", "kaynak": "Vikiveri"}, ensure_ascii=False) + "\n")
            n += 1; dag[tur] = dag.get(tur, 0) + 1
            if n >= a.hedef:
                break
    man = {"surum": "0.1", "yontem": "sablon", "kaynak": "Vikiveri", "lisans": "CC0-1.0", "tohum": a.tohum, "hedef": a.hedef,
           "tur_basina": a.tur_basina, "ornek": n, "sayac": sayac, "tur_dagilimi": dict(sorted(dag.items())),
           "onbellek": {d: S.dosya_ozeti(os.path.join(a.onbellek, d)) for d in ("secilen.tsv", "varliklar.jsonl.gz", "etiketler.jsonl.gz")},
           "degerlendirme_dosyalari": deg_ozet, "kod_sha256": S.dosya_ozeti(os.path.abspath(__file__)), "cikti_sha256": S.dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "sayac", "tur_dagilimi", "cikti_sha256")}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(); alt = ap.add_subparsers(dest="adim", required=True)
    p = alt.add_parser("sec"); p.add_argument("--wiki", required=True); p.add_argument("--cikti", required=True); p.add_argument("--n", type=int, default=6000)
    p = alt.add_parser("cek"); p.add_argument("--cikti", required=True)
    p = alt.add_parser("uret"); p.add_argument("--onbellek", required=True); p.add_argument("--cikti", required=True)
    p.add_argument("--hedef", type=int, default=2000); p.add_argument("--tur-basina", type=int, default=350)
    p.add_argument("--tohum", type=int, default=20261123); p.add_argument("--degerlendirme", nargs="*", default=[])
    a = ap.parse_args(); {"sec": sec, "cek": cek, "uret": uret}[a.adim](a)


if __name__ == "__main__":
    main()
