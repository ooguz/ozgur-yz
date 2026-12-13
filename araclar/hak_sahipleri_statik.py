# SPDX-License-Identifier: GPL-3.0-or-later
"""Hak sahibi ve paket araması için site içinde sunulan statik JSON parçalarını üretir (GitHub Pages; sunucu yok).
Girdi: --db (Hugging Face ooguz/ozgur-yz-veri hak_sahipleri/web parçalarının birleşimi; salt okunur). Çıktı: --cikti (önce silinir).
  meta.json                       : biçim, normalleştirme ve önek kuralları (sayfadaki JS aynısını uygular)
  <tur>/onek/<ilk harf>/<ab>.json : normalleştirilmiş sözcük öneki (2 harf) -> [[kimlik, ad, satır sayısı], ...]
                                    BUYUK bayttan büyükse {"bolundu": true} ve <abc>.json 3 harfli dosyalar;
                                    bölünen kovada 2 harfli sözcükler <ab>_.json
  <tur>/satir/<kimlik // KOVA>.json : {kimlik: [ilk ILK satır]}
  tur "ad"   : hak sahibi metni; satır = [paket, sürüm, dosya_yolu, lisans, veri_kumesi, kume]
  tur "paket": paket adı;        satır = [sürüm, dosya_yolu, lisans, hak_sahibi, veri_kumesi, kume]
Belirlenimci: aynı veritabanından bayt bayt aynı dosyalar. Kullanım: python3 araclar/hak_sahipleri_statik.py --db db.sqlite3 [--cikti site/hak-sahipleri/veri]
"""
import hashlib, json, re, shutil, sqlite3, time, unicodedata
from collections import defaultdict
from pathlib import Path
import argparse
ap = argparse.ArgumentParser(); ap.add_argument("--db", required=True, help="web_v2 db.sqlite3 (birleştirilmiş parçalar: cat db.sqlite3.* > db.sqlite3)")
ap.add_argument("--cikti", default="site/hak-sahipleri/veri"); a_ = ap.parse_args()
DB, C = Path(a_.db), Path(a_.cikti)
ILK, KOVA, BUYUK = 50, 100, 150_000
DURAK = sorted({"copyright", "c", "the", "and", "of", "by", "inc", "ltd", "llc", "gmbh", "co", "corp", "corporation", "contributors",
                "authors", "author", "other", "others", "et", "al", "see", "file", "from", "for", "all", "rights", "reserved", "with", "in", "to", "is"})
DURAK_K = set(DURAK)
def norm(s): return "".join(ch for ch in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(ch))
def sozcukler(s): return sorted({w for w in re.findall(r"[^\W_]+", norm(s)) if len(w) >= 2 and not w.isdigit() and w not in DURAK_K})
def jd(v): return json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
def jd_satirli(v):
    """Kayıt başına bir satır (gitleaks parmak izleri ve diff'ler satır düzeyinde kalsın)."""
    if isinstance(v, list): return b"[\n" + b",\n".join(jd(e) for e in v) + b"\n]\n"
    if isinstance(v, dict) and len(v) > 1: return b"{\n" + b",\n".join(jd(k) + b":" + jd(x) for k, x in v.items()) + b"\n}\n"
    return jd(v) + b"\n"

t0 = time.time(); shutil.rmtree(C, ignore_errors=True); C.mkdir(parents=True)
db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
yazilan = []
def yaz(yol, veri):
    b = jd_satirli(veri); yol.parent.mkdir(parents=True, exist_ok=True); yol.write_bytes(b); yazilan.append(yol); return len(b)

oz = {}
for tur in ("ad", "paket"):
    K = C / tur
    if tur == "ad":
        adlar = db.execute("SELECT rowid, hak_sahibi, CAST(satir_sayisi AS INTEGER) FROM ad ORDER BY rowid").fetchall()
        satirlar = defaultdict(list)
        for i, p, s, y, l, v, k in db.execute("SELECT s.ad_id, h.paket, h.surum, h.dosya_yolu, h.lisans, h.veri_kumesi, h.kume "
                                              "FROM ad_satir s JOIN hak h ON h.rowid = s.satir ORDER BY s.ad_id, s.satir"):
            L = satirlar[i]
            if len(L) < ILK: L.append([p, s, y, l, v, k])
    else:
        sayim = defaultdict(int)
        for (p,) in db.execute("SELECT paket FROM hak"): sayim[p] += 1
        adlar = [(i, p, sayim[p]) for i, p in enumerate(sorted(sayim), 1)]
        pid = {p: i for i, p, _ in adlar}; satirlar = defaultdict(list)
        for p, s, y, l, hs, v, k in db.execute("SELECT paket, surum, dosya_yolu, lisans, hak_sahibi, veri_kumesi, kume FROM hak ORDER BY rowid"):
            L = satirlar[pid[p]]
            if len(L) < ILK: L.append([s, y, l, hs, v, k])
    onek = defaultdict(dict)
    for i, a, n in adlar:
        for w in sozcukler(a): onek[w[:2]].setdefault(i, (w, [i, a, n]))
    n_dosya0, en_buyuk, bolunen = len(yazilan), 0, 0
    for o in sorted(onek):
        d = onek[o]; liste = [d[i][1] for i in sorted(d)]
        if len(jd(liste)) > BUYUK:
            bolunen += 1; alt = defaultdict(dict)
            for i in sorted(d):
                for w in sozcukler(d[i][1][1]):
                    if w[:2] == o: alt[w[:3] if len(w) >= 3 else w + "_"].setdefault(i, d[i][1])
            for o3 in sorted(alt): en_buyuk = max(en_buyuk, yaz(K / "onek" / o[0] / f"{o3}.json", [alt[o3][i] for i in sorted(alt[o3])]))
            yaz(K / "onek" / o[0] / f"{o}.json", {"bolundu": True})
        else:
            en_buyuk = max(en_buyuk, yaz(K / "onek" / o[0] / f"{o}.json", liste))
    kova = defaultdict(dict)
    for i, a, n in adlar: kova[i // KOVA][str(i)] = satirlar[i]
    for k in sorted(kova): en_buyuk = max(en_buyuk, yaz(K / "satir" / f"{k}.json", kova[k]))
    oz[tur] = {"kayit": len(adlar), "onek_kovasi": len(onek), "bolunen_onek": bolunen, "dosya": len(yazilan) - n_dosya0, "en_buyuk_bayt": en_buyuk}
    print(tur, oz[tur], round(time.time() - t0), "sn", flush=True)

meta = {"bicim": 1, "kaynak": "hak_sahipleri web_v2 (ooguz/ozgur-yz-veri hak_sahipleri/web)", "ilk_satir": ILK, "kova": KOVA,
        "normallestirme": "küçük harf (dil bağımsız), NFKD, birleşik işaretler (\\p{M}) atılır",
        "sozcuk": "[\\p{L}\\p{N}]+ dizileri; en az 2 karakter; yalnız rakamdan oluşanlar ve durak sözcükler atılır",
        "onek": "sözcüğün ilk 2 karakteri; dosya {\"bolundu\": true} ise ilk 3 karakter (2 karakterlik sözcük için <ab>_)", "durak": DURAK,
        "satir_ad": ["paket", "surum", "dosya_yolu", "lisans", "veri_kumesi", "kume"],
        "satir_paket": ["surum", "dosya_yolu", "lisans", "hak_sahibi", "veri_kumesi", "kume"], "ozet": oz}
(C / "meta.json").write_bytes(jd(meta)); yazilan.append(C / "meta.json")
(C / "BENIOKU.md").write_text(f"""# Hak sahipleri araması: statik veri

Bu klasör, `../index.html` sayfasının **hak sahibi** ve **paket** aramaları için kullandığı JSON parçalarıdır (sunucu gerekmez).
Dosya yolu ve "hepsi" aramaları Hugging Face'teki SQLite veritabanını okur.

- Kaynak: Özgür Yapay Zeka hak sahipleri listesi (v3 ve v4 kaynakları: Debian + düzeltme eki, AFP, mathlib4, Metamath, Gutenberg,
  Standard Ebooks, OPUS, mevzuat, RG, Common Voice, laravel-docs, crates, PyPI, PHP, TS git). Liste kaynakların beyanını yansıtır;
  hak sahipliğinin doğrulandığı anlamına gelmez. E-posta adresleri çıkarılmıştır.
- Hak sahibi: {oz['ad']['kayit']:,} farklı metin; paket: {oz['paket']['kayit']:,} paket. Her biri için ilk {ILK} satır.
- Biçim ve normalleştirme kuralları: `meta.json`. Üretici: açık depoda `araclar/hak_sahipleri_statik.py` (özgün yeri
  `yayin_hak_sahipleri/statik_uret.py`); aynı veritabanından bayt bayt aynı dosyalar üretir. Özetler: `SHA256SUMS`.
- Tüm liste (Vikimedia dahil): Hugging Face veri kümesi `ooguz/ozgur-yz-veri`, `hak_sahipleri/hak_sahipleri.tsv.zst`.
""".replace(",", "."), encoding="utf-8"); yazilan.append(C / "BENIOKU.md")
with open(C / "SHA256SUMS", "w") as s:
    for f in sorted(set(yazilan)): s.write(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(C).as_posix()}\n")
toplam = sum(f.stat().st_size for f in set(yazilan))
print({"dosya": len(set(yazilan)) + 1, "MB": round(toplam / 1e6, 1), "sn": round(time.time() - t0)})
