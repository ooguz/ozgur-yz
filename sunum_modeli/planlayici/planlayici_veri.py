# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı SFT verisi: (istek + kaynak metin) -> sunum ana hattı (anahat.md).

Kendi modelimizin istekten_sunum zincirinin 1. aşamasını yapabilmesi için. Görev çıkarımsaldır:
ana hattaki her madde kaynak metinde birebir geçen bir cümledir (yeniden yazma yok, YZ yazımı metin yok).
İstek, şablonlardan kurulur ve hedef isteğe birebir uyar (slayt sayısı, madde sınırı, numaralandırma, tanım kutusu,
bölüm başlıkları).

  python3 planlayici_veri.py --kaynak trwiki:BINDE:trwiki_10b.jsonl.gz --cikti DIZIN [--en-cok N]

Her örnek kendi tohumuyla (sha256(kaynak:sayfa)) üretilir; sıra ve süreç sayısı sonucu değiştirmez.
Çıktı: DIZIN/egitim.jsonl, dogrulama.jsonl (sayfaya göre %2), test.jsonl (doğrulamadan ayrı %0,5), ozet.json.

--surum 2 (planlayıcı v2, 5 Aralık 2026; v1 çıktısı --surum 1 ile birebir aynı kalır):
  * madde üst sınırı 170 -> 260 karakter (uzun giriş cümleleri atlanıp slayt eksik kalmasın),
  * tanım kutusu ilk slaytta tek madde olsa da istenebilir,
  * "tam N slayt" istenip kaynakta N'den az bölüm varsa slaytlar "(devam)" slaytlarıyla N'e tamamlanır,
  * başlıksız not kipi: tek paragraflık başlıksız metin, 2-4 slayta bölünür.
"""
import argparse, hashlib, json, os, random, re, sys

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BURASI, ".."))
import anahat      # noqa: E402
import viki        # noqa: E402
from veri_uret import satirlari_oku, karakter_uygun, tohum   # noqa: E402

KAYNAK_SINIR = 3600       # kaynak metin karakter sınırı (~1100-1300 token); 2048 bağlamda istek + hedefe yer kalsın
TOPLAM_SINIR = 6200       # istek + kaynak + hedef
EN_COK_SLAYT = 8
EN_COK_MADDE = 5
CUMLE_PARAGRAF = 3        # paragraf başına en çok bu kadar cümle maddeye girer (viki.py ile aynı)
SURUM = 1                 # --surum ile değişir
V2_UZUN_MADDE = 260
V2_TAM_PAYI = 0.35        # v2: sayı istenen örneklerde kaynaktan fazla "tam N" isteği payı
V2_NOT_PAYI = 0.12        # v2: başlıksız not kipi payı
TAM_KALIP = ["{n} slaytlık olsun.", "Toplam {n} slayt olsun.", "Tam {n} slayt olsun."]
DEVAM = " (devam)"

ISTEK_KALIP = [
    "{konu} hakkında bir sunum hazırla.",
    "Aşağıdaki metinden {konu} konulu bir sunum hazırla.",
    "Bu metni sunuma çevir.",
    "Şu metinden bir sunum ana hattı çıkar.",
    "{konu} konusunu anlatan bir sunum yap, aşağıdaki metni kullan.",
    "Bana {konu} üzerine slaytlar hazırla.",
    "Metni slaytlara böl.",
    "{konu} için bir sunum taslağı oluştur.",
]
SAYI_KALIP = ["{n} slaytlık olsun.", "Toplam {n} slayt olsun.", "{n} slayt yeterli.", "En fazla {n} slayt kullan."]
MADDE_KALIP = ["Her slaytta en çok {k} madde olsun.", "Slayt başına {k} maddeyi geçme.", "Slaytlarda {k} maddeden fazlası olmasın."]
NUMARA_KALIP = ["Maddeleri numaralandır.", "Numaralı liste kullan.", "Maddeler numaralı olsun."]
TANIM_KALIP = ["İlk slaytta tanımı kutu içinde ver.", "İlk cümleyi tanım kutusu olarak göster.", "Tanımı ayrı bir kutuda vurgula."]
BOLUMSUZ_KALIP = ["Bölüm başlığı kullanma.", "Bölümlere ayırma, yalnız slaytlar olsun.", "Bölüm kullanmadan hazırla."]
BASLIK_KALIP = ["Başlık \"{b}\" olsun.", "Sunumun adı \"{b}\" olsun.", "Başlığı \"{b}\" koy."]


AYLAR = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"
TARIH_SAYFASI = re.compile(r"^(\d{1,2} (" + AYLAR + r")|(MÖ |MS )?\d{1,4}( \(.*\))?|(MÖ )?\d{1,4}'?(ler|lar|\.? yüzyıl)|(" + AYLAR + r") \d{4})$")
AZ_SLAYT_PAYI = 0.3       # 2 slaytlık (kısa madde) örneklerin bu kadarı tutulur


def _duz(s):
    """Kaynak ve hedefte aynı düz metin: viki biçim işaretleri (** *) atılır."""
    return re.sub(r"\s+", " ", s.replace("**", "").replace("*", "")).strip()


_ARTIK = re.compile(r"\.,|,,|,\s*,|\(\s|\s\)|^[,.;:]|:$|\s[,.;:]|\.\.(?!\.)")


def _madde_uygun(s):
    """viki.py ölçütleri + silinen şablon/matematik artıkları ('denir., ve', 'olarak , ...', iki nokta ile biten).
    v2: üst sınır 260 karakter."""
    if SURUM >= 2:
        ok = (viki.EN_KISA_MADDE <= len(s) <= V2_UZUN_MADDE and viki._gecerli_satirici(s)
              and s.count("(") == s.count(")") and s.count("“") == s.count("”") and s.count('"') % 2 == 0)
    else:
        ok = viki._madde_uygun(s)
    return ok and "`" not in s and not _ARTIK.search(s)


def makale(kaynak_metin, baslik):
    """-> (parçalar, bölümler). parçalar: kaynak metnin sıralı parçaları [(bölüm_no, metin_satırları)];
    bölümler: [{'ad', 'slaytlar': [{'baslik', 'maddeler': [(tur, metin)], 'parca'}]}]."""
    parcalar, _ = viki.bolumle(kaynak_metin)
    bolumler, metin = [], []
    cari = None
    for no, (duz, ad, govde) in enumerate(parcalar):
        if no > 0:
            if ad is None or ad.lower().strip(" :") in viki.ATLA_BOLUM or not viki._gecerli_satirici(ad) or len(ad) > 60:
                if duz == 2:
                    cari = None
                continue
            ad = _duz(ad)
            if duz == 2:
                cari = {"ad": ad, "slaytlar": []}
                bolumler.append(cari)
            elif cari is None:
                continue
        else:
            cari = {"ad": None, "slaytlar": []}
            bolumler.append(cari)
        satirlar, maddeler, paragraf, tum = [], [], [], []
        liste_var = [False]

        def bitir():
            if not paragraf:
                return
            p = _duz(viki.satir_temizle(" ".join(paragraf)))
            paragraf.clear()
            if not p:
                return
            satirlar.append(p)
            cs = viki._cumleler(p)
            for c in cs[:CUMLE_PARAGRAF]:
                if len(maddeler) < EN_COK_MADDE and _madde_uygun(c):
                    maddeler.append(("-", c))
            tum.extend(c for c in cs if _madde_uygun(c))

        for s in govde:
            if s.startswith("\x00"):
                bitir(); continue
            m = re.match(r"^([*#]+)\s*(.*)$", s)
            if m:
                bitir()
                t = _duz(viki.satir_temizle(m.group(2)))
                if t:
                    liste_var[0] = True
                    satirlar.append("- " + t)
                    if _madde_uygun(t) and len(m.group(1)) == 1:
                        tum.append(t)
                    if len(maddeler) < EN_COK_MADDE and _madde_uygun(t) and len(m.group(1)) == 1:
                        maddeler.append(("-", t))
                continue
            if s.startswith((":", ";", "|", "!", "{", "}")) or not s.strip():
                bitir(); continue
            paragraf.append(s)
        bitir()
        if not satirlar:
            continue
        sbaslik = baslik if no == 0 else ad
        metin.append((no, (["## " + ad] if no > 0 else []) + satirlar))
        if maddeler:
            cari["slaytlar"].append({"baslik": sbaslik, "maddeler": maddeler, "parca": no, "tum": tum,
                                     "paragraflar": None if liste_var[0] else [x for x in satirlar]})
    return metin, [b for b in bolumler if b["slaytlar"]]


def _tamamla(slaytlar, n, k):
    """v2: slaytları '(devam)' slaytlarıyla n'e tamamlar. slaytlar: [(bölüm, slayt)]; her slaytın maddeleri ilk k
    maddedir, devam slaytları aynı bölümün sonraki (kullanılmamış) uygun cümlelerinden k'şar alır. Olmazsa None."""
    parcalar = []
    for ad, s in slaytlar:
        ilk = [t for _, t in s["maddeler"][:k]]
        kalan = [t for t in s["tum"] if t not in ilk]
        parcalar.append([ad, s, [ilk], kalan])
    toplam = len(parcalar)
    while toplam < n:
        aday = [p for p in parcalar if p[3]]
        if not aday:
            return None
        en = max(len(p[3]) for p in aday)
        p = next(p for p in aday if len(p[3]) == en)        # en çok cümlesi kalan, eşitse ilk
        p[2].append(p[3][:k]); del p[3][:k]; toplam += 1
    out = []
    for ad, s, gruplar, _ in parcalar:
        for i, g in enumerate(gruplar):
            out.append((ad, {"baslik": s["baslik"] + (DEVAM if i else ""), "maddeler": [("-", t) for t in g]}))
    return out


def ornek_uret(d, kaynak, varyant=0):
    sayfa = d["page_id"]
    rng = random.Random(tohum("planlayici", kaynak, sayfa, varyant))
    baslik = _duz(d["title"])
    if not viki._gecerli_satirici(baslik) or not karakter_uygun(baslik) or len(baslik) > 70 \
            or TARIH_SAYFASI.match(baslik) or baslik.lower().startswith(("liste", "list of")) or " listesi" in baslik:
        return None
    metin, bolumler = makale(d["source_text"], baslik)
    if not bolumler:
        return None
    if SURUM >= 2 and rng.random() < V2_NOT_PAYI:
        return not_ornegi(d, kaynak, varyant, rng, baslik, bolumler)
    # Kaynak metni sınıra kadar parça parça al; hedef yalnız alınan parçalardan seçilir.
    basliklari_goster = rng.random() < 0.6
    baslik_satiri = rng.random() < 0.4
    alinan, uzunluk = set(), (len(baslik) + 2 if baslik_satiri else 0)
    kaynak_satir = [baslik] if baslik_satiri else []
    for no, satirlar in metin:
        if not basliklari_goster:
            satirlar = [s for s in satirlar if not s.startswith("## ")]
        ek = sum(len(s) + 1 for s in satirlar)
        if uzunluk + ek > KAYNAK_SINIR:
            break
        kaynak_satir += satirlar; uzunluk += ek; alinan.add(no)
    slaytlar = [(b["ad"], s) for b in bolumler for s in b["slaytlar"] if s["parca"] in alinan]
    if len(slaytlar) < 2 or (len(slaytlar) == 2 and rng.random() >= AZ_SLAYT_PAYI):
        return None
    if sum(1 for x in kaynak_satir if x.startswith("- ")) > len(kaynak_satir) / 2:
        return None                         # çoğu liste olan sayfalar (kronoloji, dizin) dışarıda
    kaynak_metin = "\n".join(kaynak_satir)

    # İstek ve ona uyan hedef.
    ozellik = {}
    kalip = rng.choice(ISTEK_KALIP)
    istek = [kalip.format(konu=baslik)]
    if "{konu}" not in kalip and not baslik_satiri:     # başlık istekte ya da metinde bir yerde geçmeli
        kaynak_metin = baslik + "\n" + kaynak_metin
    tam_n = None
    if rng.random() < 0.7:
        if SURUM >= 2 and len(slaytlar) < EN_COK_SLAYT and rng.random() < V2_TAM_PAYI:
            tam_n = rng.randint(len(slaytlar) + 1, min(len(slaytlar) + 3, EN_COK_SLAYT))
            n = tam_n
            ozellik["slayt"] = n; ozellik["tamamlama"] = True
            istek.append(rng.choice(TAM_KALIP).format(n=n))
        else:
            n = rng.randint(2, min(len(slaytlar), EN_COK_SLAYT))
            ozellik["slayt"] = n
            istek.append(rng.choice(SAYI_KALIP).format(n=n))
    else:
        n = min(len(slaytlar), EN_COK_SLAYT)
    slaytlar = slaytlar[:n]
    k = EN_COK_MADDE
    if rng.random() < 0.3:
        k = rng.choice([2, 3])
        ozellik["madde"] = k
        istek.append(rng.choice(MADDE_KALIP).format(k=k))
    if tam_n is not None:
        slaytlar = _tamamla(slaytlar, tam_n, k)
        if slaytlar is None:
            return None
    numarali = rng.random() < 0.15
    if numarali:
        ozellik["numarali"] = True
        istek.append(rng.choice(NUMARA_KALIP))
    tanim = rng.random() < 0.2 and len(slaytlar[0][1]["maddeler"]) >= (1 if SURUM >= 2 else 2)
    if tanim:
        ozellik["tanim"] = True
        istek.append(rng.choice(TANIM_KALIP))
    bolumsuz = not basliklari_goster or rng.random() < 0.2
    if bolumsuz and basliklari_goster:
        ozellik["bolumsuz"] = True
        istek.append(rng.choice(BOLUMSUZ_KALIP))
    sunum_basligi = baslik
    if rng.random() < 0.15:
        sunum_basligi = baslik + rng.choice([": Genel bakış", ": Kısa tanıtım", " nedir?", " üzerine"])
        ozellik["baslik"] = sunum_basligi
        istek.append(rng.choice(BASLIK_KALIP).format(b=sunum_basligi))
    rng.shuffle(istek_ek := istek[1:])
    istek = " ".join([istek[0]] + istek_ek)

    bolumler_h = []
    for j, (ad, s) in enumerate(slaytlar):
        maddeler = s["maddeler"][:k]
        ogeler = []
        for i, (_, t) in enumerate(maddeler):
            if tanim and j == 0 and i == 0:
                ogeler.append(("satir", "> **Tanım:** " + t))
            else:
                no = sum(1 for o in ogeler if not o[1].startswith(">")) + 1
                ogeler.append(("satir", (f"{no}. " if numarali else "- ") + t))
        bad = None if bolumsuz else ad
        if not bolumler_h or bolumler_h[-1]["ad"] != bad:
            bolumler_h.append({"ad": bad, "slaytlar": []})
        bolumler_h[-1]["slaytlar"].append({"baslik": s["baslik"], "ogeler": ogeler})
    hedef = anahat.ana_hat_yaz({"on": {"baslik": sunum_basligi}, "bolumler": bolumler_h})
    # Tutarlılık: hedef yeniden ayrıştırılınca aynı metni vermeli; her madde kaynakta birebir geçmeli.
    if anahat.ana_hat_yaz(anahat.ayristir(hedef)) != hedef:
        return None
    if any(t not in kaynak_metin for _, s in slaytlar for _, t in s["maddeler"][:k]):
        return None
    if len(istek) + len(kaynak_metin) + len(hedef) > TOPLAM_SINIR or not karakter_uygun(istek + kaynak_metin + hedef):
        return None
    return {"id": f"{kaynak}:{sayfa}:v{varyant}", "kaynak": kaynak, "baslik": d["title"], "lisans": "CC-BY-SA-4.0",
            "istek": istek, "metin": kaynak_metin, "hedef": hedef, "ozellik": ozellik,
            "slayt_sayisi": len(slaytlar)}


def not_ornegi(d, kaynak, varyant, rng, baslik, bolumler):
    """v2 başlıksız not kipi: bir bölümün paragrafları tek paragraf olarak, üstünde yalnız başlık satırıyla verilir;
    istek 2-4 slayt ister, slaytlar bölüm sırasıyla k'şar cümle ('(devam)' başlıklı) olur, bölüm başlığı yok."""
    adaylar = [s for b in bolumler for s in b["slaytlar"] if s["paragraflar"]]
    if not adaylar:
        return None
    s = adaylar[0] if rng.random() < 0.6 else rng.choice(adaylar)
    paragraf = " ".join(x for x in s["paragraflar"] if not x.startswith("## "))
    tum = [t for t in s["tum"] if t in paragraf]
    k = rng.choice([2, 3, 3, 4])
    en_cok = min(4, len(tum) // k)
    if en_cok < 2 or len(paragraf) > KAYNAK_SINIR:
        return None
    n = rng.randint(2, en_cok)
    ust = baslik if s["parca"] == 0 else _duz(s["baslik"])
    kaynak_metin = ust + "\n" + paragraf
    ozellik = {"slayt": n, "not": True}
    istek = [rng.choice(["Bu notlardan bir sunum hazırla.", "Bu metni sunuma çevir.", "Şu notu slaytlara böl.",
                         "Metni slaytlara böl.", "Aşağıdaki nottan bir sunum ana hattı çıkar."]),
             rng.choice(TAM_KALIP).format(n=n)]
    acik_k = rng.random() < 0.5
    if acik_k:
        ozellik["madde"] = k
        istek.append(rng.choice(MADDE_KALIP).format(k=k))
    numarali = rng.random() < 0.25
    if numarali:
        ozellik["numarali"] = True
        istek.append(rng.choice(NUMARA_KALIP))
    tanim = rng.random() < 0.2
    if tanim:
        ozellik["tanim"] = True
        istek.append(rng.choice(TANIM_KALIP))
    rng.shuffle(istek_ek := istek[1:])
    istek = " ".join([istek[0]] + istek_ek)
    if not acik_k:
        k = (len(tum) + n - 1) // n if len(tum) <= n * EN_COK_MADDE else EN_COK_MADDE   # örtük: cümleler eşit bölünür
    slaytlar_h = []
    for j in range(n):
        g = tum[j * k:(j + 1) * k]
        if not g:
            return None
        ogeler = []
        for i, t in enumerate(g):
            if tanim and j == 0 and i == 0:
                ogeler.append(("satir", "> **Tanım:** " + t))
            else:
                no = sum(1 for o in ogeler if not o[1].startswith(">")) + 1
                ogeler.append(("satir", (f"{no}. " if numarali else "- ") + t))
        slaytlar_h.append({"baslik": ust + (DEVAM if j else ""), "ogeler": ogeler})
    hedef = anahat.ana_hat_yaz({"on": {"baslik": ust}, "bolumler": [{"ad": None, "slaytlar": slaytlar_h}]})
    if anahat.ana_hat_yaz(anahat.ayristir(hedef)) != hedef:
        return None
    if len(istek) + len(kaynak_metin) + len(hedef) > TOPLAM_SINIR or not karakter_uygun(istek + kaynak_metin + hedef):
        return None
    return {"id": f"{kaynak}:{d['page_id']}:v{varyant}", "kaynak": kaynak, "baslik": d["title"], "lisans": "CC-BY-SA-4.0",
            "istek": istek, "metin": kaynak_metin, "hedef": hedef, "ozellik": ozellik, "slayt_sayisi": n}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--kaynak", action="append", required=True, help="ad:binde:yol")
    a.add_argument("--cikti", required=True)
    a.add_argument("--en-cok", type=int, default=0)
    a.add_argument("--dogrulama-binde", type=int, default=20)
    a.add_argument("--test-binde", type=int, default=5)
    a.add_argument("--varyant", type=int, default=3, help="sayfa başına farklı tohumlu istek/kaynak kesiti sayısı")
    a.add_argument("--surum", type=int, default=1, choices=[1, 2])
    g = a.parse_args()
    global SURUM
    SURUM = g.surum
    os.makedirs(g.cikti, exist_ok=True)
    ozet = {"surum": g.surum, "kaynaklar": {}, "egitim": 0, "dogrulama": 0, "test": 0}
    dosyalar = {t: open(os.path.join(g.cikti, t + ".jsonl"), "w", encoding="utf-8") for t in ("egitim", "dogrulama", "test")}
    for k in g.kaynak:
        ad, binde, yol = k.split(":", 2)
        say = {"makale": 0, "secilen": 0, "ornek": 0, "ozellik": {}}
        for d in satirlari_oku(yol):
            say["makale"] += 1
            if tohum("secim-planlayici", ad, d["page_id"]) % 1000 >= int(binde):
                continue
            say["secilen"] += 1
            orn, gorulen = [], set()
            for v in range(g.varyant):
                o = ornek_uret(d, ad, v)
                if o is not None and (o["istek"], o["metin"], o["hedef"]) not in gorulen:
                    gorulen.add((o["istek"], o["metin"], o["hedef"])); orn.append(o)
            if not orn:
                continue
            # bölme sayfaya göre: bir sayfanın varyantları aynı tarafta kalır
            b = tohum("bolme-planlayici", ad, d["page_id"]) % 1000
            taraf = "test" if b < g.test_binde else ("dogrulama" if b < g.test_binde + g.dogrulama_binde else "egitim")
            if taraf != "egitim":
                orn = orn[:1]
            for o in orn:
                dosyalar[taraf].write(json.dumps(o, ensure_ascii=False) + "\n")
                ozet[taraf] += 1; say["ornek"] += 1
                for x in o["ozellik"]:
                    say["ozellik"][x] = say["ozellik"].get(x, 0) + 1
            if g.en_cok and say["ornek"] >= g.en_cok:
                break
        ozet["kaynaklar"][ad] = say
        print(ad, say, flush=True)
    for t, f in dosyalar.items():
        f.close()
        ozet[t + ".jsonl_sha256"] = hashlib.sha256(open(os.path.join(g.cikti, t + ".jsonl"), "rb").read()).hexdigest()
    json.dump(ozet, open(os.path.join(g.cikti, "ozet.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == "__main__":
    main()
