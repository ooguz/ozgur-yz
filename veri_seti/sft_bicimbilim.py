# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: Türkçe fiil çekimi (biçimbilim) soruları, Vikisözlük çekim maddelerinden (CC BY-SA 4.0).

Kullanım:
  python veri_seti/sft_bicimbilim.py --sozluk trwiktionary-20251229-cirrussearch-content.json.gz --cikti sft_bicimbilim/ \
      [--hedef 2000] [--oran 0.2] [--lemma-basina 3] [--tohum 20261123] --degerlendirme <dosyalar>

Kaynak: Vikisözlük'te çekimli biçimlerin kendi maddeleri vardır; tanım satırı kalıplıdır
("yemek fiilinin bildirme kipi şimdiki zaman 2. teklik şahıs olumlu çekimi", başlık: "yiyorsun"). Bu satır ayrıştırılıp
iki yönde soru kurulur:
  ileri (3 kalıp)  "yemek fiilinin şimdiki zaman 2. tekil şahıs olumlu çekimi nedir?" → "yiyorsun"
  geri  (2 kalıp)  "\"yiyorsun\" hangi fiilin hangi çekimidir?" → "yemek fiilinin bildirme kipi şimdiki zaman, 2. tekil şahıs…"
Yalnız bildirme kipi, 5 zaman (şimdiki, geniş, gelecek, görülen geçmiş, öğrenilen geçmiş), 6 şahıs, olumlu/olumsuz.
Çeşitlilik: bir fiilden en çok --lemma-basina örnek; madde seçimi crc32(başlık), kalıp seçimi tohumlu.

Değerlendirmeyle çakışma (sıkı):
  - v1 doğrulama tarafındaki maddeler (crc32(satır) < 0,01·2^32; sozluk_bosluk maddelerinin kaynağı) kullanılmaz.
  - Değerlendirme takımındaki (v0.2, v0.3) sozluk_bosluk_* maddelerinin başlık, aday ve bağlam sözcükleri ile ud_morfoloji_tr
    maddelerinin değişen sözcükleri ve cümle sözcükleri bir kara listeye alınır; çekimli biçimi ya da fiil kökü (mastar
    ve -mak/-mek'siz gövde) bu listede olan örnek elenir.
  - Diğer değerlendirme dosyaları (Belebele, XCOPA, sonraki_cumle) ile 8 sözcüklük ortak dizi denetimi (sft_sablon.py ile aynı).
Argo/kaba fiiller dışlanır: Vikisözlük'te Türkçe bölümünde bir anlamı müstehcen/küfür/aşağılayıcı/hakaret etiketli ya da bütün
anlamları argo/kaba etiketli fiiller, Türkçe müstehcen/küfür/aşağılayıcı kategorilerindeki fiiller ve küçük bir elle kalıp (KABA_EL).
Şema: talimat, cevap, kategori="bicimbilim", kalip, kaynak_url, kaynak_baslik, kaynak_revizyon, lisans, yontem="sablon".
"""
import argparse, hashlib, json, os, random, re, sys, zlib
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_sablon as S  # noqa: E402  (döküm okuma, vikimetin ayrıştırma, 8 sözcük denetimi, v1 bölmesi ortak)

CEKIM = re.compile(r"^(\S+) (?:fiilinin|eyleminin) bildirme kipi (şimdiki|geniş|gelecek|görülen geçmiş|öğrenilen geçmiş) zaman "
                   r"([123])\. (teklik|çokluk) şahıs (olumlu|olumsuz) çekimi\.?$")
ZAMIR = {("1", "teklik"): "ben", ("2", "teklik"): "sen", ("3", "teklik"): "o",
         ("1", "çokluk"): "biz", ("2", "çokluk"): "siz", ("3", "çokluk"): "onlar"}
SAYI = {"teklik": "tekil", "çokluk": "çoğul"}
ILERI = ['"{L}" fiilinin {Z} zaman {N}. {S} şahıs {O} çekimi nedir?',
         '{L} fiilini {Z} zamanda "{ZM}" için {O} olarak çek.',
         '"{ZM} ___" cümlesindeki boşluğa "{L}" fiilinin {Z} zaman {O} biçimini yaz.']
GERI = ['"{F}" hangi fiilin hangi çekimidir?', '"{F}" sözcüğü hangi fiilin çekimidir? Zamanı ve şahsı nedir?']


def kara_liste(yollar):
    kl, yol8 = set(), []
    for y in yollar:
        ad = os.path.basename(y)
        if ad.startswith("sozluk_bosluk") or ad.startswith("ud_morfoloji"):
            for satir in open(y, encoding="utf-8"):
                d = json.loads(satir)
                for alan in ("baslik", "baglam", "iyi", "kotu"):
                    kl.update(S.sozcukler(d.get(alan, "")))
                for x in d.get("adaylar", []) + d.get("degisen", []):
                    kl.update(S.sozcukler(x))
        else:
            yol8.append(y)
    return kl, yol8


# Argo/kaba/müstehcen fiiller: (1) Vikisözlük'te Türkçe bölümünde bu etiketlerden birini taşıyan ya da bu kategorilerdeki
# maddeler (dökümün önceden taranmasıyla), (2) küçük elle liste (kalıp, "sıçramak" gibi masum fiilleri yakalamayacak biçimde).
KABA_ETIKET = re.compile(r"\{\{[^{}]*\b(müstehcen|küfür|aşağılayıcı|hakaret)\b[^{}]*\}\}")  # bir anlamda bile varsa
ARGO_ETIKET = re.compile(r"\{\{[^{}]*\b(argo|kaba)\b[^{}]*\}\}")                              # bütün anlamlarda varsa
KABA_KATEGORI = re.compile(r"(müstehcen|küfür|aşağılayıcı)", re.IGNORECASE)
KABA_EL = re.compile(r"^(sik(mek|tirmek|ilmek|işmek|tirilmek)|siktir|domal(mak|tmak|tılmak)|osur(mak|tmak)|sıç(mak|ılmak|tırmak)|"
                     r"götle(mek|nmek)|yarra(k|klamak)|ibne(lik|leşmek))")


def kaba_fiiller(dokum):
    """Türkçe bölümünde bir anlamı müstehcen/küfür/aşağılayıcı/hakaret etiketli, ya da bütün anlamları argo/kaba etiketli
    fiiller, ve Türkçe müstehcen/küfür/aşağılayıcı kategorilerindeki fiiller. ("kaba konuşma" etiketi "indirmek" gibi sıradan
    fiillerin yan anlamlarında da geçtiği için yalnız bütün anlamlarda aranır.)"""
    kume = set()
    for d, kesik in S.maddeler(dokum):
        if kesik:
            break
        w = (d.get("title") or "").strip()
        if d.get("namespace") != 0 or not re.search(r"m[ae]k$", w):
            continue
        kaynak = d.get("source_text") or ""; i = kaynak.find("==Türkçe==")
        if i < 0:
            continue
        bolum = kaynak[i + 10:]; j = re.search(r"\n==[^=]", bolum); bolum = bolum[:j.start()] if j else bolum
        anlamlar = [x for x in bolum.split("\n") if re.match(r"^#(?![*:#])", x)]
        if any(KABA_ETIKET.search(x) for x in anlamlar) or (anlamlar and all(ARGO_ETIKET.search(x) for x in anlamlar)) \
                or any(KABA_KATEGORI.search(k) and "Türkçe" in k for k in (d.get("category") or [])):
            kume.add(w)
    return kume


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sozluk", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--hedef", type=int, default=2000); ap.add_argument("--oran", type=float, default=0.2)
    ap.add_argument("--lemma-basina", type=int, default=3); ap.add_argument("--tohum", type=int, default=20261123)
    ap.add_argument("--degerlendirme", nargs="*", default=[])
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    kl, yol8 = kara_liste(a.degerlendirme)
    kirli, deg_ozet = S.degerlendirme_kumesi(a.degerlendirme)
    kirli8, _ = S.degerlendirme_kumesi(yol8)
    kaba = kaba_fiiller(a.sozluk)
    secme = int(a.oran * 2**32)
    sayac = {"madde": 0, "aday": 0, "cekim_maddesi": 0, "v1_dogrulama": 0, "kara_liste": 0, "kaba": 0, "cakisma8": 0, "lemma_siniri": 0}
    lemma_say, goruldu, n, dagilim = {}, set(), 0, {}
    yol = os.path.join(a.cikti, "sft_bicimbilim_tr.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for d, kesik in S.maddeler(a.sozluk):
            if kesik:
                break
            sayac["madde"] += 1
            w = (d.get("title") or "").strip()
            if d.get("namespace") != 0 or not S.SOZ_BASLIK.match(w) or zlib.crc32(w.encode("utf-8")) >= secme:
                continue
            sayac["aday"] += 1
            tanimlar, _, _ = S.sozluk_ayristir(d.get("source_text") or "")
            m = next((CEKIM.match(t) for _, t in tanimlar if CEKIM.match(t)), None)
            if not m:
                continue
            sayac["cekim_maddesi"] += 1
            satir = (S.nfc((d.get("text") or "").replace("\n", " ").strip()) + "\n").encode("utf-8")
            if zlib.crc32(satir) < S.ESIK:
                sayac["v1_dogrulama"] += 1; continue
            L, zaman, kisi, sayi, olum = m.groups()
            govde = re.sub(r"m[ae]k$", "", L)
            if not re.search(r"m[ae]k$", L) or {S.nfc(w).casefold(), S.nfc(L).casefold(), S.nfc(govde).casefold()} & kl:
                sayac["kara_liste"] += 1; continue
            if L in kaba or KABA_EL.match(L):
                sayac["kaba"] += 1; continue
            if lemma_say.get(L, 0) >= a.lemma_basina:
                sayac["lemma_siniri"] += 1; continue
            rnd = random.Random(f"{a.tohum}:b:{d.get('page_id')}")
            alan = dict(L=L, Z=zaman, N=kisi, S=SAYI[sayi], O=olum, ZM=ZAMIR[(kisi, sayi)], F=w)
            cozum = f"{L} fiilinin bildirme kipi {zaman} zaman, {kisi}. {SAYI[sayi]} şahıs, {olum} çekimi"
            if rnd.random() < 0.6:
                k = rnd.randrange(len(ILERI)); talimat = ILERI[k].format(**alan); kalip = f"bicimbilim.ileri.{k}"
                cevap = [f"{w}", f"{ZAMIR[(kisi, sayi)].capitalize()} {w}.", f"{w}"][k]
                if k == 0: cevap = f"\"{w}\" ({ZAMIR[(kisi, sayi)]} {w})."
            else:
                k = rnd.randrange(len(GERI)); talimat = GERI[k].format(**alan); kalip = f"bicimbilim.geri.{k}"
                cevap = f"\"{w}\", {cozum}dir." if k == 0 else f"\"{L}\" fiilinin çekimidir: {zaman} zaman, {kisi}. {SAYI[sayi]} şahıs, {olum}."
            if talimat in goruldu:
                continue
            if kirli8 and (S.parcalar8(talimat) | S.parcalar8(cevap)) & kirli8:
                sayac["cakisma8"] += 1; continue
            goruldu.add(talimat); lemma_say[L] = lemma_say.get(L, 0) + 1
            url = f"https://tr.wiktionary.org/w/index.php?title={quote(w)}&oldid={d.get('version')}"
            f.write(json.dumps({"talimat": talimat, "cevap": cevap, "kategori": "bicimbilim", "kalip": kalip, "kaynak_url": url,
                                "kaynak_baslik": w, "kaynak_revizyon": d.get("version"), "lisans": "CC BY-SA 4.0",
                                "yontem": "sablon"}, ensure_ascii=False) + "\n")
            n += 1; dagilim[kalip] = dagilim.get(kalip, 0) + 1
            if n >= a.hedef:
                break
    man = {"surum": "0.1", "yontem": "sablon", "tur": "bicimbilim (fiil çekimi)", "tohum": a.tohum, "oran": a.oran,
           "hedef": a.hedef, "lemma_basina": a.lemma_basina, "ornek": n, "fiil": len(lemma_say), "sayac": sayac,
           "kalip_dagilimi": dict(sorted(dagilim.items())),
           "kaynak": {"dosya": os.path.basename(a.sozluk), "sha256": S.dosya_ozeti(a.sozluk), "lisans": "CC BY-SA 4.0 (Wikimedia)"},
           "kara_liste_sozcuk": len(kl), "kaba_fiil_etiketli": len(kaba), "kaba_el_kalibi": KABA_EL.pattern, "degerlendirme_dosyalari": deg_ozet,
           "kod_sha256": S.dosya_ozeti(os.path.abspath(__file__)), "cikti_sha256": S.dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "fiil", "sayac", "kalip_dagilimi", "kara_liste_sozcuk", "cikti_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
