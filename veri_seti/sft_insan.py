# SPDX-License-Identifier: GPL-3.0-or-later
"""Talimat (SFT) verisi: insan yazımı açık kümelerin süzülmüş biçimi (Aya Türkçe özgün, Apache-2.0; Dolly 15k, CC BY-SA 3.0).

Kullanım:
  python veri_seti/sft_insan.py aya   --girdi train-00000-of-00001.parquet --cikti aya/   [--degerlendirme dosyalar]   (pyarrow ister)
  python veri_seti/sft_insan.py dolly --girdi databricks-dolly-15k.jsonl   --cikti dolly/ [--degerlendirme dosyalar]
Girdi sürümleri (Hugging Face, jetonsuz; sha256'lar manifestte):
  CohereLabs/aya_dataset            f9ea04583f02a8f86404ff6c58bf75fe637df8a2  data/train-00000-of-00001.parquet
  databricks/databricks-dolly-15k   bdd27f4d94b9c1f951818a7da7fd7aeea5dbff1a  databricks-dolly-15k.jsonl

Aya süzgeci: yalnız language_code == "tur" ve annotation_type == "original-annotations"; ayrıca
  - AYA_DISLANAN kullanıcısı dışlanır: 3.055 özgün Türkçe örneğin 2.725'i bu kullanıcıdan ve cevaplar açıkça web sayfalarından
    kopyalanmış (banka/kurum sitesi metinleri, "Görsel 11", satır sonu tirelemeleri, "tıklayınız", "sitemiz"). Kümenin Apache-2.0
    lisansı bu metinlerin hakkını vermez; özgür lisanslı bir kümeye alınamaz.
  - "Tabii ki!", "Elbette" ile başlayan (YZ kuşkusu), şarkı sözü ya da ünlülerin çocuklarını soran örnekler elenir;
  - cevap 40 sözcükten uzunsa (kopya olasılığı yüksek), çoktan seçmeli sınav sorusuysa, bağlantı/kopya/YZ işareti taşıyorsa elenir.
Dolly süzgeci: YZ çıktısı izi ("as an AI", "language model", ChatGPT, GPT-n …) taşıyan talimat ya da cevaplar; bağlantı içerenler;
  bağlam > 250 ya da cevap > 250 sözcük; 2 karakterden kısa cevap; [42] biçimli atıf numaraları silinir.
Her ikisinde: NFC, yinelenen talimat elenir, değerlendirme dosyalarıyla 8 sözcüklük ortak dizi taşıyanlar elenir.
Şema: talimat, cevap, kategori, kalip, kaynak, kaynak_kimlik, lisans, yontem="insan". Deterministik: girdi sırası.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sft_sablon as S  # noqa: E402

AYA_REV = "f9ea04583f02a8f86404ff6c58bf75fe637df8a2"
DOLLY_REV = "bdd27f4d94b9c1f951818a7da7fd7aeea5dbff1a"
AYA_DISLANAN = "7ad73c36"
YZ = re.compile(r"(?i)\bas (?:an|a large) (?:ai|language)|\bas a language model|language model|chat ?gpt|openai|\bgpt-?\d|\bi(?:'m| am) an ai\b|"
                r"ai assistant|artificial intelligence (?:language )?model|yapay zek[aâ] (?:dil )?model|dil modeli|as an? ai\b")
WEB = re.compile(r"(?i)https?:|www\.|\.com\b|\.net\b|sitemiz|tıklayın|tıklayabilir|©|\[\d+\]|görsel \d|bizi arayın|\bcevap:|\bkaynak:")
COKTAN = re.compile(r"(?m)^\s*[A-Ea-e][.)]\s*\S|\([A-Ea-e]\)|aşağıdakilerden hangisi|hangisinde|hangisidir\s*\?")
YZ_GIRIS = re.compile(r"(?i)^(tabi+ ki|elbette|memnuniyetle|kesinlikle!)")  # Aya: sohbet robotu kalıbıyla başlayan cevap (YZ kuşkusu)
TELIF = re.compile(r"(?i)nakarat|şarkı(?:sının|nın)? söz|\blyrics?\b|çocuğu var|kızlarının|kızının|oğlunun")  # söz alıntısı; ünlülerin çocukları
ATIF = re.compile(r"\[\d+\]")


def temiz(s):
    return S.nfc(s.replace("\r\n", "\n").replace("​", "").strip())


def yaz(a, ornek, sayac, ek):
    os.makedirs(a.cikti, exist_ok=True); yol = os.path.join(a.cikti, f"sft_{a.komut}.jsonl")
    with open(yol, "w", encoding="utf-8") as f:
        for o in ornek: f.write(json.dumps(o, ensure_ascii=False) + "\n")
    dag = {}
    for o in ornek: dag[o["kategori"]] = dag.get(o["kategori"], 0) + 1
    man = {"surum": "0.1", "yontem": "insan", "kaynak": a.komut, "ornek": len(ornek), "sayac": sayac, "kategori_dagilimi": dict(sorted(dag.items())),
           **ek, "girdi": {os.path.basename(a.girdi): S.dosya_ozeti(a.girdi)},
           "kod_sha256": S.dosya_ozeti(os.path.abspath(__file__)), "cikti_sha256": S.dosya_ozeti(yol)}
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: man[k] for k in ("ornek", "sayac", "kategori_dagilimi", "cikti_sha256")}, ensure_ascii=False))


def ortak(talimat, cevap, kirli, gor, say):
    if talimat.casefold() in gor: say["yineleme"] += 1; return False
    if kirli and (S.parcalar8(talimat) | S.parcalar8(cevap)) & kirli: say["cakisma"] += 1; return False
    gor.add(talimat.casefold()); return True


def aya(a, kirli, deg):
    import pyarrow.parquet as pq
    tab = pq.read_table(a.girdi, filters=[("language_code", "=", "tur")]).to_pylist()
    say = {k: 0 for k in ("satir", "yeniden_yazim", "dislanan_kullanici", "uzun", "coktan_secmeli", "web_izi", "yz_izi", "telif_mahremiyet", "bos", "yineleme", "cakisma")}
    gor, out = set(), []
    for i, x in enumerate(tab):
        say["satir"] += 1
        if x["annotation_type"] != "original-annotations": say["yeniden_yazim"] += 1; continue
        if x["user_id"].startswith(AYA_DISLANAN): say["dislanan_kullanici"] += 1; continue
        t, c = temiz(x["inputs"]), temiz(x["targets"])
        if len(t) < 5 or len(c) < 2: say["bos"] += 1; continue
        if len(c.split()) > 40: say["uzun"] += 1; continue
        if COKTAN.search(t): say["coktan_secmeli"] += 1; continue
        if WEB.search(t + "\n" + c): say["web_izi"] += 1; continue
        if YZ.search(t + "\n" + c) or YZ_GIRIS.search(c): say["yz_izi"] += 1; continue
        if TELIF.search(t): say["telif_mahremiyet"] += 1; continue
        if not ortak(t, c, kirli, gor, say): continue
        out.append({"talimat": t, "cevap": c, "kategori": "insan_soru", "kalip": "aya", "kaynak": "Aya (Cohere Labs)",
                    "kaynak_url": "https://huggingface.co/datasets/CohereLabs/aya_dataset", "kaynak_kimlik": f"tur:{i}",
                    "katkici": x["user_id"][:16], "lisans": "Apache-2.0", "yontem": "insan"})
    yaz(a, out, say, {"revizyon": AYA_REV, "lisans": "Apache-2.0", "degerlendirme_dosyalari": deg})


def dolly(a, kirli, deg):
    say = {k: 0 for k in ("satir", "bos", "uzun", "web_izi", "yz_izi", "telif_mahremiyet", "yineleme", "cakisma")}
    gor, out = set(), []
    with open(a.girdi, encoding="utf-8") as f:
        for i, satir in enumerate(f):
            x = json.loads(satir); say["satir"] += 1
            t, b, c = (temiz(ATIF.sub("", x[k])) for k in ("instruction", "context", "response"))
            if len(t) < 5 or len(c) < 2: say["bos"] += 1; continue
            if len(b.split()) > 250 or len(c.split()) > 250: say["uzun"] += 1; continue
            if re.search(r"(?i)https?:|www\.", t + "\n" + c): say["web_izi"] += 1; continue
            if TELIF.search(t): say["telif_mahremiyet"] += 1; continue
            if YZ.search(t + "\n" + b + "\n" + c): say["yz_izi"] += 1; continue
            talimat = f"{t}\n\n{b}" if b else t
            if not ortak(talimat, c, kirli, gor, say): continue
            out.append({"talimat": talimat, "cevap": c, "kategori": "en_" + x["category"], "kalip": "dolly", "kaynak": "databricks-dolly-15k",
                        "kaynak_url": "https://huggingface.co/datasets/databricks/databricks-dolly-15k", "kaynak_kimlik": i,
                        "lisans": "CC BY-SA 3.0", "yontem": "insan"})
    yaz(a, out, say, {"revizyon": DOLLY_REV, "lisans": "CC BY-SA 3.0", "degerlendirme_dosyalari": deg})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("komut", choices=["aya", "dolly"])
    ap.add_argument("--girdi", required=True); ap.add_argument("--cikti", required=True); ap.add_argument("--degerlendirme", nargs="*", default=[])
    a = ap.parse_args(); kirli, deg = S.degerlendirme_kumesi(a.degerlendirme)
    {"aya": aya, "dolly": dolly}[a.komut](a, kirli, deg)


if __name__ == "__main__":
    main()
