# SPDX-License-Identifier: GPL-3.0-or-later
"""Kalıptan üretilen mesaj ve "bilmiyorum" cevaplarını, insanların yazacağı boş sütunlarla karşılaştırma dosyasına döker (eğitim verisi değildir).
Kullanım: python veri_seti/mesaj_karsilastirma.py --kok sft_uretim --cikti sonuclar/sft_pilot/mesaj_kaliplari
Seçim deterministik: blake2b(talimat) sırası, kalıp başına eşit. Çıktı: karsilastirma.md, karsilastirma.csv (doldurulacak), istekler.jsonl (yalnız istek;
YZ kalıbı yok, atölye için; 60 istek + --ek-bilmiyorum + --ek-metin ek istek, kategori alanıyla)."""
import argparse, collections, csv, hashlib, json, os

AD = {"0": "davet", "1": "teşekkür", "2": "özür / haber verme", "3": "hatırlatma", "4": "kutlama", "5": "alışveriş listesi"}
BIL = {"kisi": "bilinmeyen kişi", "yer": "bilinmeyen yer", "eser": "bilinmeyen eser", "kavram": "bilinmeyen sözcük", "gelecek": "gelecek", "guncel": "güncel bilgi",
       "kisisel": "kişisel bilgi", "eksik": "içerik verilmemiş"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--kok", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--kume", type=int, default=6)
    ap.add_argument("--ek-bilmiyorum", type=int, default=30); ap.add_argument("--ek-metin", type=int, default=10); a = ap.parse_args()
    oku = lambda p: [json.loads(l) for l in open(os.path.join(a.kok, p), encoding="utf-8")]
    an = lambda x: hashlib.blake2b(x["talimat"].encode(), digest_size=8).digest()
    grup = collections.OrderedDict()
    for x in sorted(oku("ilkokul_v01/sft_ilkokul.jsonl"), key=an):
        if x["kalip"].startswith("ilkokul.istek.mesaj"): grup.setdefault(("mesaj", AD[x["kalip"].rsplit(".", 1)[1]]), []).append(x)
    for x in sorted(oku("bilmiyorum_v01/sft_bilmiyorum.jsonl"), key=an):
        t = x["kalip"].split(".")[1]
        if t in BIL: grup.setdefault(("bilmiyorum", BIL[t]), []).append(x)
    sat = []
    for (b, t), l in sorted(grup.items()):
        gor = set()
        for x in l:
            if x["cevap"] in gor: continue
            gor.add(x["cevap"]); sat.append((f"{b}-{len(sat) + 1:03d}", b, t, x["talimat"], x["cevap"]))
            if len(gor) >= (a.kume if b == "mesaj" else a.kume // 2): break
    os.makedirs(a.cikti, exist_ok=True); p = lambda f: os.path.join(a.cikti, f)
    with open(p("karsilastirma.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["no", "bölüm", "tür", "istek", "şimdiki kalıp (YZ yardımıyla)", "insan yazımı 1", "insan yazımı 2", "insan yazımı 3", "yazan (takma ad)", "CC0 onayı (evet)", "YZ kullanmadım (evet)"])
        for s in sat: w.writerow([*s, "", "", "", "", "", ""])
    with open(p("istekler.jsonl"), "w", encoding="utf-8") as f:
        for n, b, t, q, _ in sat: f.write(json.dumps({"no": n, "bolum": b, "kategori": t, "talimat": q}, ensure_ascii=False) + "\n")
        # ek istekler (cevapsız): bilmiyorum havuzundan, türler arasında sırayla; ve metinde cevabı olmayan sorular (Vikipedi paragrafı, kaynağıyla)
        kul = {x[3] for x in sat}; sira = {t: [x for x in l if x["talimat"] not in kul] for (b, t), l in sorted(grup.items()) if b == "bilmiyorum"}; ek = []
        while len(ek) < a.ek_bilmiyorum and any(sira.values()):
            for t, l in sira.items():
                if l and len(ek) < a.ek_bilmiyorum: ek.append({"bolum": "bilmiyorum", "kategori": t, "talimat": l.pop(0)["talimat"]})
        met = sorted((x for x in oku("okuma_v01/sft_okuma.jsonl") if ".dogum_yer_yok." in x["kalip"] and len(x["talimat"].split()) <= 90), key=an)[:a.ek_metin]
        ek += [{"bolum": "metinde_yok", "kategori": "metinde yok", "talimat": x["talimat"], "kaynak_url": x["kaynak_url"], "lisans": x["lisans"]} for x in met]
        for k, x in enumerate(ek, 1): f.write(json.dumps({"no": f"ek-{k:03d}", **x}, ensure_ascii=False) + "\n")
    h = lambda s: s.replace("|", "\\|").replace("\n", "<br>")
    with open(p("karsilastirma.md"), "w", encoding="utf-8") as f:
        f.write("# Mesaj ve bilmiyorum kalıpları: karşılaştırma\n\nSağdaki boş sütuna aynı isteğe kendi cevabınızı yazın. **Önce istek sütununu okuyup kendi cevabınızı yazmak, sonra kalıba bakmak** "
                "daha iyidir; kalıbın dili yazdığınıza bulaşmasın. Kısa, doğal, farklı üsluplar (samimi, resmî, esprili) istenir. Yapay zekâ kullanmayın, gerçek kişi adı ya da özel bilgi yazmayın.\n\n"
                "Kalıplar yapay zekâ yardımıyla yazılmış kodun parçasıdır; bu dosya eğitim verisi değildir.\n")
        for b in ("mesaj", "bilmiyorum"):
            f.write(f"\n## {b}\n\n| No | Tür | İstek | Şimdiki kalıp (YZ yardımıyla) | İnsan yazımı |\n|---|---|---|---|---|\n")
            for n, bb, t, q, c in sat:
                if bb == b: f.write(f"| {n} | {t} | {h(q)} | {h(c)} | |\n")
    print(len(sat), collections.Counter(s[1] for s in sat), {f: hashlib.sha256(open(p(f), "rb").read()).hexdigest()[:12] for f in ("karsilastirma.md", "karsilastirma.csv", "istekler.jsonl")})


if __name__ == "__main__":
    main()
