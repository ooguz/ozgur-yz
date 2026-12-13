# SPDX-License-Identifier: GPL-3.0-or-later
"""İstekten sunuma: doğal dil isteği -> anahat.md -> Beamer .tex (-> PDF).

    python3 istekten_sunum.py "Özgür yazılımın dört özgürlüğü üzerine 8 slaytlık bir sunum hazırla" -o cikti/
    python3 istekten_sunum.py istek.txt -o cikti/ --planlayici qwen3:8b --renk 4C2447 --derle

Aşama 1 (planlayıcı): ollama'daki genel amaçlı bir sohbet modeli, isteği JSON şemasına uyan bir ana hatta çevirir.
  Şema ollama'nın 'format' alanıyla dayatılır (dilbilgisiyle sınırlı üretim), yani model biçimi bozamaz.
  JSON'dan anahat.md'yi bu betik yazar (deterministik), sunum modelinin zayıf olduğu yapıları ayıklar:
  satır içi matematik ($...$), başlıksız bloklar, LaTeX komutları, Yunan harfleri.
Aşama 2 (sunum modeli): ozgur-sunum-v4, sunum_ollama.sunum() ile bölüm bölüm Beamer üretir.
Aşama 3 (isteğe bağlı): pdflatex iki kez.

Her iki model de açgözlü (temperature 0, top_k 1, sabit tohum) çalışır; aynı istek, aynı model sürümleri,
aynı makine -> aynı anahat.md ve aynı .tex. Bunun için her model çağrısından önce model bellekten indirilir
(ollama'nın istem önbelleği greedy çıktıyı değiştirebiliyor; bkz. bosalt()). Ara çıktıların SHA-256'sı kayit.json'a yazılır.

--planlayici yerel: aşama 1'i kendi planlayıcımız (v3 218M + planlayıcı SFT, sunum_modeli/planlayici/) yapar.
  Kullanıcının metni gerekir (--metin dosya): görev çıkarımsal, maddeler metindeki cümlelerdir. torch ile, KV önbellekli,
  açgözlü; ağırlık --planlayici-agirlik (varsayılan sunum_modeli/planlayici/planlayici_agirlik.pt).

--arac: araç çağrısı varyantı. Planlayıcıya 'sunum_olustur' aracı verilir; model aracı kendisi çağırır,
argümanları aynı şemadır. (Sabit hat varsayılandır; araç çağrısı modelin karar vermesine bağlıdır.)
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, unicodedata, urllib.request

BURASI = os.path.dirname(os.path.abspath(__file__))
for yol in (os.path.join(BURASI, ".."), BURASI):
    sys.path.insert(0, yol)
import anahat           # noqa: E402
import sunum_ollama     # noqa: E402

TEMALAR = anahat.TEMALAR

# ------------------------------------------------------------------ şema

MADDE = {"type": "object", "properties": {
    "metin": {"type": "string"},
    "alt": {"type": "array", "items": {"type": "string"}}},
    "required": ["metin", "alt"]}
SLAYT = {"type": "object", "properties": {
    "baslik": {"type": "string"},
    "numarali": {"type": "boolean"},
    "maddeler": {"type": "array", "items": MADDE},
    "kutu_baslik": {"type": "string"},
    "kutu_metin": {"type": "string"},
    "tablo_basliklar": {"type": "array", "items": {"type": "string"}},
    "tablo_satirlar": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
    "not": {"type": "string"}},
    "required": ["baslik", "numarali", "maddeler", "kutu_baslik", "kutu_metin",
                 "tablo_basliklar", "tablo_satirlar", "not"]}
SEMA = {"type": "object", "properties": {
    "baslik": {"type": "string"},
    "altbaslik": {"type": "string"},
    "dil": {"type": "string", "enum": ["tr", "en"]},
    "bolumler": {"type": "array", "items": {"type": "object", "properties": {
        "ad": {"type": "string"},
        "slaytlar": {"type": "array", "items": SLAYT}},
        "required": ["ad", "slaytlar"]}}},
    "required": ["baslik", "altbaslik", "dil", "bolumler"]}

SISTEM = """Sen bir sunum planlayıcısısın. Kullanıcının isteğinden bir Beamer sunumunun ANA HATTINI çıkarırsın.
Yalnızca istenen JSON'u yaz. Kurallar:
- İsteğin dilinde yaz (Türkçe istek -> dil "tr", İngilizce -> "en").
- 2 ile 6 arasında bölüm; her bölümde 1 ile 4 slayt. Slayt sayısı istenmişse ona uy.
- Her slaytta 2 ile 5 kısa madde (her biri en çok 15 kelime). "alt" en çok 3 kısa alt madde; gerekmezse [].
- Sıra önemliyse (adımlar, aşamalar) "numarali": true, yoksa false.
- Tanım, kural ya da önemli bir alıntı varsa "kutu_baslik" (ör. "Tanım") ve "kutu_metin" doldur; yoksa ikisi de "".
  Kutu varsa maddeler 3'ü geçmesin.
- Karşılaştırma gerekiyorsa tablo kullan: "tablo_basliklar" 2-4 sütun, "tablo_satirlar" 2-5 satır, her satırda
  başlık sayısı kadar kısa hücre. Tablo yoksa ikisi de []. Tablolu slaytta en çok 2 madde.
- "not": konuşmacıya kısa not ya da "".
- Matematik formülü, LaTeX komutu, dolar işareti, ters bölü, Yunan harfi, emoji KULLANMA; sözle yaz
  (ör. "artı eksi iki standart sapma").
- Bilmediğin sayı, tarih, isim, kaynak uydurma. Kullanıcı bir bilgi verdiyse onu kullan.
- Son bölüm kısa bir özet ya da kapanış olsun."""

# ------------------------------------------------------------------ ollama


def _post(url, yol, govde, zaman=3600):
    r = urllib.request.Request(url + yol, json.dumps(govde).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=zaman) as y:
        return json.load(y)


def bosalt(model, url):
    """Modeli bellekten indirir: ollama'nın istem (KV) önbelleği boşalır.
    Önbellekten gelen KV yeniden hesaplanandan bit düzeyinde farklı olabilir; açgözlü üretim bir noktada
    başka token seçip ayrışır (qwen3:8b'de ölçüldü: tam isabetli koşu farklı plan verdi, soğuk koşular hep aynı)."""
    _post(url, "/api/generate", {"model": model, "keep_alive": 0}, zaman=120)


SECENEK = {"temperature": 0, "top_k": 1, "top_p": 1, "seed": 0, "repeat_penalty": 1.0}


def planla(istek, model, url, baglam=8192, arac=False):
    """Aşama 1: istek -> şemaya uyan sözlük."""
    mesajlar = [{"role": "system", "content": SISTEM}, {"role": "user", "content": istek}]
    govde = {"model": model, "messages": mesajlar, "stream": False, "think": False,
             "options": dict(SECENEK, num_ctx=baglam)}
    if arac:
        govde["tools"] = [{"type": "function", "function": {
            "name": "sunum_olustur",
            "description": "Ana hattı verilen sunumu Beamer olarak üretir ve PDF'e derler.",
            "parameters": SEMA}}]
    else:
        govde["format"] = SEMA
    bosalt(model, url)
    t = time.time()
    d = _post(url, "/api/chat", govde)
    m = d["message"]
    bilgi = {"model": model, "sure_sn": round(time.time() - t, 1),
             "istem_token": d.get("prompt_eval_count"), "uretilen_token": d.get("eval_count")}
    if arac:
        cagri = (m.get("tool_calls") or [None])[0]
        if not cagri:
            raise SystemExit("Planlayıcı aracı çağırmadı. Yanıtı:\n" + m.get("content", ""))
        arg = cagri["function"]["arguments"]
        veri = json.loads(arg) if isinstance(arg, str) else arg
        ham = json.dumps(veri, ensure_ascii=False)
    else:
        ham = m["content"]
        veri = json.loads(ham)
    return veri, ham, bilgi

# ------------------------------------------------------------------ JSON -> anahat.md

_YUNAN = dict(zip("αβγδεθλμπρστφωΣΔΩ", ["alfa", "beta", "gama", "delta", "epsilon", "teta", "lambda", "mü", "pi",
                                        "ro", "sigma", "tau", "fi", "omega", "Sigma", "Delta", "Omega"]))
_IZINLI = set("çÇğĞıİöÖşŞüÜâÂîÎûÛéÉèàäëïô–—’‘“”…·±×°€£")


def temizle(t, uzun=160):
    """Tek satırlık metni sunum modelinin güvenle işlediği alt kümeye indirger."""
    t = str(t).replace("\n", " ").replace("\t", " ")
    t = "".join(_YUNAN.get(c, c) for c in t)
    t = t.replace("$", "").replace("\\", "/").replace("|", "/").replace("`", "'")
    t = re.sub(r"[{}]", "", t)
    t = "".join(c for c in t if ord(c) < 128 or c in _IZINLI)
    t = re.sub(r"^(?:[\s>#+]|[-*](?!\*))+", "", t)  # baştaki Markdown işaretleri (kalın ** kalır)
    t = re.sub(r"^\d+[.)]\s+", "", t)
    t = t.replace("[!", "[")
    if t.count("**") % 2:
        t = t.replace("**", "")
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > uzun:
        t = t[:uzun].rsplit(" ", 1)[0] + "…"
    return t


def anahat_yaz(veri, yazar="", kurum="", tarih="", tema="Madrid", oran="16:9"):
    on = [("baslik", temizle(veri.get("baslik", "")) or "Sunum"),
          ("altbaslik", temizle(veri.get("altbaslik", ""))),
          ("yazar", temizle(yazar)), ("kurum", temizle(kurum)), ("tarih", temizle(tarih)),
          ("tema", tema if tema in TEMALAR else "Madrid"), ("oran", oran),
          ("dil", veri.get("dil") if veri.get("dil") in ("tr", "en") else "tr")]
    out = ["---"] + [k + ": " + v for k, v in on if v] + ["---"]
    for b in veri.get("bolumler", [])[:6]:
        slaytlar = [s for s in b.get("slaytlar", [])[:4] if temizle(s.get("baslik", ""))]
        if not slaytlar:
            continue
        ad = temizle(b.get("ad", ""), 60)
        if not re.search(r"[^\W\d_]", ad):        # "1", "2." gibi adlar: ilk slaydın başlığı
            ad = temizle(slaytlar[0].get("baslik", ""), 60)
        out += ["", "# " + (ad or "Bölüm")]
        for s in slaytlar:
            out += ["", "## " + temizle(s["baslik"], 70)]
            kb, km = temizle(s.get("kutu_baslik", ""), 30).rstrip(":"), temizle(s.get("kutu_metin", ""), 220)
            bas = [temizle(x, 40) for x in s.get("tablo_basliklar", [])[:4]]
            satir = [[temizle(h, 40) for h in r[:len(bas)]] for r in s.get("tablo_satirlar", [])[:5]]
            satir = [r + [""] * (len(bas) - len(r)) for r in satir if any(r)]
            dolu = [j for j in range(len(bas)) if any(r[j] for r in satir)]      # boş sütunları at
            bas, satir = [bas[j] for j in dolu], [[r[j] for j in dolu] for r in satir]
            tablo = len(bas) >= 2 and satir
            if tablo:              # blok + tablo aynı slaytta sunum modelini bozuyor (OLMo denemesi): tablo kalır
                km = ""
            sinir = 2 if tablo else (3 if km else 6)
            maddeler = [m for m in s.get("maddeler", []) if temizle(m.get("metin", ""))][:sinir]
            no = bool(s.get("numarali"))
            for k, m in enumerate(maddeler, 1):
                out.append((f"{k}. " if no else "- ") + temizle(m["metin"]))
                for a in [temizle(x, 100) for x in m.get("alt", [])[:3]]:
                    if a:
                        out.append("  - " + a)
            if km:
                out.append("> **" + (kb or ("Tanım" if on[-1][1] == "tr" else "Definition")) + ":** " + km)
            if tablo:
                out.append("| " + " | ".join(bas) + " |")
                out.append("|" + "---|" * len(bas))
                out += ["| " + " | ".join(r) + " |" for r in satir]
            n = temizle(s.get("not", ""), 200)
            if n:
                out.append("Not: " + n)
            if out[-1].startswith("## "):            # boş slayt kalmasın
                out.append("- " + temizle(s["baslik"]))
    return "\n".join(out) + "\n"

# ------------------------------------------------------------------ ana akış


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()


def derle(tex_yolu):
    klasor, ad = os.path.split(os.path.abspath(tex_yolu))
    for _ in range(2):
        p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", ad], cwd=klasor,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        if p.returncode:
            return False, p.stdout[-1500:]
    return True, ""


# ------------------------------------------------------------------ kendi planlayıcımız (çıkarımsal)

def planla_yerel(istek, metin, agirlik, config, bpe_klasor, azami=800):
    """Aşama 1, kendi modelimizle: istek + metin -> ana hat metni (yalnız 'baslik' ön bilgisiyle)."""
    sys.path.insert(0, os.path.join(BURASI, "..", "planlayici"))
    import planlayici_uret as U                    # depo kökünü (egit_gpu_v3, sohbet, tokenizer) kendisi bulur
    from bpe import BPE
    t = time.time()
    model, ctx = U.yukle(config, agirlik, "cpu")
    cikti, bitti, n = U.uret_kv(model, ctx, BPE(bpe_klasor), istek, metin, "cpu", False, azami)
    bilgi = {"model": "yerel:" + os.path.basename(agirlik), "agirlik_sha256": dosya_sha(agirlik),
             "sure_sn": round(time.time() - t, 1), "uretilen_token": n, "bitti": bitti}
    return cikti.strip() + "\n", bilgi


# ------------------------------------------------------------------ bölüm onarımı (yerel planlayıcı)
_ONEK = re.compile(r"^(> \*\*[^*]+:\*\* |- |\d+[.)] )")


def _norm(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def metin_bolumleri(metin):
    """Kaynak metni '## Başlık' satırlarından parçalara böler: {baslik|None: govde}."""
    parca, bas, govde = {}, None, []
    for satir in metin.splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", satir)
        if m:
            parca[bas] = parca.get(bas, "") + " " + _norm(" ".join(govde))
            bas, govde = _norm(m.group(1)), []
        else:
            govde.append(satir)
    parca[bas] = parca.get(bas, "") + " " + _norm(" ".join(govde))
    return parca


def _kaynak(sl, parca):
    """Slaydın maddelerinin en çok bulunduğu kaynak bölüm; belirsizse '?'."""
    maddeler = [_norm(_ONEK.sub("", o[1])) for o in sl["ogeler"] if o[0] == "satir" and o[1].strip()]
    puan = {b: sum(1 for m in maddeler if m and m in g) for b, g in parca.items()}
    en = max(puan.values(), default=0)
    adaylar = [b for b, n in puan.items() if n == en]
    return adaylar[0] if en and len(adaylar) == 1 else "?"


def bolumleri_onar(ah, metin):
    """Model bir bölümü kaynaktaki bir başlıkla adlandırmış ama o başlığın altındaki metinden hiç slayt
    almamışsa ve bölümdeki bütün slaytlar kaynakta tek bir başka başlıktan geliyorsa, bölümü o başlıkla
    yeniden adlandırır (ör. 'İller ve önemli şehirler' altına düşen 'Sanat' slaydı). Kaynakta geçmeyen
    bölüm adlarına (gizli üst başlıklar, ör. 'Kariyeri') ve bölümsüz ana hatlara dokunmaz.
    Döner: (ah, değişen bölüm sayısı)."""
    parca = metin_bolumleri(metin)
    degisen = 0
    for b in ah["bolumler"]:
        ad = _norm(b["ad"]) if b["ad"] else None
        if not ad or ad not in parca or any(_norm(sl["baslik"]) == ad for sl in b["slaytlar"]):
            continue  # kaynakta yok (gizli üst başlık) ya da slayt başlığı bölümle aynı (içerik kayması, bölüm değil)
        kaynaklar = {_kaynak(sl, parca) for sl in b["slaytlar"]}
        if ad in kaynaklar or len(kaynaklar) != 1:
            continue
        yeni = kaynaklar.pop()
        if yeni in ("?", None):
            continue
        b["ad"] = yeni
        degisen += 1
    return ah, degisen


def yerel_anahat_yaz(ham, yazar="", kurum="", tarih="", tema="Madrid", oran="16:9", dil="tr", metin=None):
    """Planlayıcının ana hattına ön bilgiyi ekler, (metin verilirse) yanlış bölüm adlarını onarır ve
    satırları sunum modeli için temizler (kırpmadan). Döner: (anahat, onarılan bölüm sayısı)."""
    ah = anahat.ayristir(ham)
    onarilan = 0
    if metin is not None:
        ah, onarilan = bolumleri_onar(ah, metin)
    on = ah["on"]
    on.update({"baslik": temizle(on.get("baslik", ""), 200) or "Sunum", "yazar": temizle(yazar), "kurum": temizle(kurum),
               "tarih": temizle(tarih), "tema": tema if tema in TEMALAR else "Madrid", "oran": oran, "dil": dil})
    for b in ah["bolumler"]:
        if b["ad"]:
            b["ad"] = temizle(b["ad"], 200) or None
        for sl in b["slaytlar"]:
            sl["baslik"] = temizle(sl["baslik"], 200) or "Slayt"
            yeni = []
            for o in sl["ogeler"]:
                if o[0] != "satir" or not o[1].strip():
                    yeni.append(o); continue
                m = re.match(r"^(> \*\*[^*]+:\*\* |- |\d+[.)] )(.*)$", o[1])
                yeni.append(["satir", (m.group(1) + temizle(m.group(2), 2000)) if m else temizle(o[1], 2000)])
            sl["ogeler"] = yeni
    return anahat.ana_hat_yaz(ah), onarilan


def dosya_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("istek", help="istek metni ya da metni içeren dosya")
    a.add_argument("-o", "--cikti", default="cikti")
    a.add_argument("--planlayici", default="qwen3:8b", help="ollama modeli ya da 'yerel' (kendi planlayıcımız, --metin gerekir)")
    a.add_argument("--metin", help="kaynak metin dosyası (planlayıcı yerel için zorunlu)")
    PL = os.path.join(BURASI, "..", "planlayici")
    a.add_argument("--planlayici-agirlik", default=os.path.join(PL, "planlayici_agirlik.pt"))
    a.add_argument("--planlayici-config", default=os.path.join(PL, "config_planlayici.json"))
    kok = os.path.join(BURASI, "..", "..")
    if not os.path.isdir(os.path.join(kok, "bpe16k_v3_tr6")):
        kok = os.environ.get("OZGUR_KOK") or os.path.join(kok, "ozgur-yz")
    a.add_argument("--bpe", default=os.path.join(kok, "bpe16k_v3_tr6"), help="v3 BPE klasörü (yerel planlayıcı)")
    a.add_argument("--sunum-modeli", default="ozgur-sunum-v4")
    a.add_argument("--url", default="http://localhost:11434")
    a.add_argument("--yazar", default=""); a.add_argument("--kurum", default=""); a.add_argument("--tarih", default="")
    a.add_argument("--tema", default="Madrid", choices=TEMALAR); a.add_argument("--oran", default="16:9")
    a.add_argument("--renk", help="ana renk #RRGGBB (ör. ÖYD: 4C2447)")
    a.add_argument("--arac", action="store_true", help="araç çağrısı varyantı")
    a.add_argument("--yalniz-anahat", action="store_true")
    a.add_argument("--bolum-onarma", action="store_true", help="yerel planlayıcının bölüm adlarını olduğu gibi bırak")
    a.add_argument("--derle", action="store_true", help="pdflatex ile PDF üret")
    g = a.parse_args()

    istek = open(g.istek, encoding="utf-8").read() if os.path.isfile(g.istek) else g.istek
    os.makedirs(g.cikti, exist_ok=True)
    kayit = {"istek_sha256": sha(istek), "planlayici": g.planlayici, "sunum_modeli": g.sunum_modeli,
             "arac": g.arac}

    if g.planlayici == "yerel":
        if not g.metin:
            raise SystemExit("--planlayici yerel bir kaynak metin ister: --metin dosya.txt")
        metin = open(g.metin, encoding="utf-8").read()
        kayit["metin_sha256"] = sha(metin)
        ham, bilgi = planla_yerel(istek, metin, g.planlayici_agirlik, g.planlayici_config, g.bpe)
        kayit["asama1"] = bilgi
        open(os.path.join(g.cikti, "plan.md"), "w", encoding="utf-8").write(ham)
        ah, onarilan = yerel_anahat_yaz(ham, g.yazar, g.kurum, g.tarih, g.tema, g.oran,
                                        metin=None if g.bolum_onarma else metin)
        kayit["bolum_onarimi"] = onarilan
    else:
        if g.metin:
            istek = istek.strip() + "\n\nMetin:\n" + open(g.metin, encoding="utf-8").read().strip()
        veri, ham, bilgi = planla(istek, g.planlayici, g.url, arac=g.arac)
        kayit["asama1"] = bilgi
        open(os.path.join(g.cikti, "plan.json"), "w", encoding="utf-8").write(ham)
        ah = anahat_yaz(veri, g.yazar, g.kurum, g.tarih, g.tema, g.oran)
    open(os.path.join(g.cikti, "anahat.md"), "w", encoding="utf-8").write(ah)
    kayit["plan_sha256"], kayit["anahat_sha256"] = sha(ham), sha(ah)
    print(f"[1] anahat.md: {ah.count(chr(10) + '## ')} slayt, {bilgi['sure_sn']} sn", file=sys.stderr)

    if not g.yalniz_anahat:
        if g.planlayici != "yerel":
            bosalt(g.planlayici, g.url)             # belleği sunum modeline bırak
        _tek = sunum_ollama.tek

        def tek_soguk(model, ana_hat, kip, url):    # her çağrıdan önce önbelleği boşalt
            bosalt(model, url)
            return _tek(model, ana_hat, kip, url)
        sunum_ollama.tek = tek_soguk
        t = time.time()
        tex = sunum_ollama.sunum(g.sunum_modeli, ah, g.url)
        kayit["asama2"] = {"sure_sn": round(time.time() - t, 1)}
        kayit["tex_model_sha256"] = sha(tex)
        if g.renk:
            tex = sunum_ollama.renk_ekle(tex, g.renk)
        tex_yolu = os.path.join(g.cikti, "sunum.tex")
        open(tex_yolu, "w", encoding="utf-8").write(tex)
        kayit["tex_sha256"] = sha(tex)
        print(f"[2] sunum.tex: {tex.count(chr(92) + 'begin{frame}')} frame, {kayit['asama2']['sure_sn']} sn",
              file=sys.stderr)
        if g.derle:
            ok, gunluk = derle(tex_yolu)
            kayit["derlendi"] = ok
            print("[3] PDF " + ("hazır" if ok else "derlenemedi:\n" + gunluk), file=sys.stderr)

    json.dump(kayit, open(os.path.join(g.cikti, "kayit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(kayit, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
