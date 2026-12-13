# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı testinden sabit tohumlu 50 örnekte Qwen3 8B'yi (ollama, JSON şeması, açgözlü) ölçer ve kendi modelimizle yan yana koyar.

  python3 karsilastir_qwen.py --test test.jsonl --bizim tahmin_test.jsonl --cikti qwen_50/ [--model qwen3:8b] [--n 50]

Girdi bizim modelle aynı: talimat(istek, metin). Sistem istemi zincirdekinin metinli hâli (maddeleri metinden aynen al).
Qwen'in JSON'u ana hatta çevrilir, kırpma yapılmaz; sonra anahat.py ile kanonik biçime getirilip planlayici_olc ile ölçülür.
Her örnekten önce model bellekten atılır (bosalt: önbellek açgözlü çıktıyı değiştiriyor). Kesilirse kaldığı yerden sürer.
"""
import argparse, json, os, random, sys, time, urllib.request

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)
import planlayici_olc as O            # noqa: E402
from planlayici_olc import anahat     # noqa: E402

MADDE = {"type": "object", "properties": {"metin": {"type": "string"}}, "required": ["metin"]}
SLAYT = {"type": "object", "properties": {
    "baslik": {"type": "string"}, "numarali": {"type": "boolean"},
    "maddeler": {"type": "array", "items": MADDE}, "tanim": {"type": "string"}},
    "required": ["baslik", "numarali", "maddeler", "tanim"]}
SEMA = {"type": "object", "properties": {
    "baslik": {"type": "string"},
    "bolumler": {"type": "array", "items": {"type": "object", "properties": {
        "ad": {"type": "string"}, "slaytlar": {"type": "array", "items": SLAYT}}, "required": ["ad", "slaytlar"]}}},
    "required": ["baslik", "bolumler"]}
SISTEM = """Sen bir sunum planlayıcısısın. Kullanıcı bir istek ve bir metin verir; metinden bir sunumun ANA HATTINI çıkarırsın.
Yalnızca istenen JSON'u yaz. Kurallar:
- Her madde metinde geçen bir cümledir: cümleyi metinden AYNEN kopyala, değiştirme, kısaltma, birleştirme, uydurma.
- İstekteki slayt sayısına, slayt başına madde sınırına, numaralı liste isteğine ve sunum adına tam uy.
- Numaralı liste istenmişse her slaytta "numarali": true, yoksa false.
- Sunum adı verilmemişse "baslik" metnin konusu olsun.
- "Bölüm kullanmadan" istenmişse tek bir bölüm yap ve "ad" boş ("") olsun; yoksa bölüm adlarını metindeki başlıklardan al.
- İlk slaytta tanım kutusu istenmişse ilk slaydın "tanim" alanına metnin ilk cümlesini aynen yaz; yoksa her slaytta "tanim" "" olsun.
- Slayt başlıklarını metindeki başlıklardan al."""
SECENEK = {"temperature": 0, "top_k": 1, "seed": 0}


def post(url, yol, govde, zaman=3600):
    r = urllib.request.Request(url + yol, data=json.dumps(govde).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=zaman) as y:
        return json.load(y)


def bosalt(model, url):
    try:
        post(url, "/api/generate", {"model": model, "keep_alive": 0}, 120)
    except Exception:
        pass


def json_anahat(v, numarali_varsayilan=False):
    out = ["---", "baslik: " + (v.get("baslik") or "Sunum").strip(), "---"]
    for b in v.get("bolumler", []):
        ad = (b.get("ad") or "").strip()
        if ad:
            out += ["", "# " + ad]
        for s in b.get("slaytlar", []):
            out += ["", "## " + ((s.get("baslik") or "").strip() or "Slayt")]
            if (s.get("tanim") or "").strip():
                out.append("> **Tanım:** " + s["tanim"].strip())
            for k, m in enumerate([m for m in s.get("maddeler", []) if (m.get("metin") or "").strip()], 1):
                out.append((f"{k}. " if s.get("numarali") else "- ") + m["metin"].strip())
    return "\n".join(out) + "\n"


def kanonik(t):
    try:
        return anahat.ana_hat_yaz(anahat.ayristir(t))
    except Exception:
        return t


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--test", required=True); a.add_argument("--bizim", required=True); a.add_argument("--cikti", required=True)
    a.add_argument("--model", default="qwen3:8b"); a.add_argument("--url", default="http://localhost:11434")
    a.add_argument("--n", type=int, default=50); a.add_argument("--tohum", type=int, default=20261203)
    a.add_argument("--baglam", type=int, default=8192)
    g = a.parse_args()
    os.makedirs(g.cikti, exist_ok=True)
    T = [json.loads(s) for s in open(g.test, encoding="utf-8")]
    secim = sorted(random.Random(g.tohum).sample(sorted(o["id"] for o in T), g.n))
    T = [o for o in T if o["id"] in set(secim)]
    json.dump(secim, open(os.path.join(g.cikti, "secim.json"), "w"), indent=0)
    B = {d["id"]: d for d in map(json.loads, open(g.bizim, encoding="utf-8"))}
    yol = os.path.join(g.cikti, "qwen_tahmin.jsonl")
    yapilan = {json.loads(s)["id"] for s in open(yol, encoding="utf-8")} if os.path.exists(yol) else set()
    with open(yol, "a", encoding="utf-8") as f:
        for i, o in enumerate(T, 1):
            if o["id"] in yapilan:
                continue
            bosalt(g.model, g.url); t0 = time.time()
            govde = {"model": g.model, "stream": False, "think": False, "format": SEMA,
                     "options": dict(SECENEK, num_ctx=g.baglam),
                     "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": O.talimat(o["istek"], o["metin"])}]}
            try:
                d = post(g.url, "/api/chat", govde); ham = d["message"]["content"]
                cikti = kanonik(json_anahat(json.loads(ham))); hata = None
            except Exception as e:
                ham, cikti, hata, d = "", "", repr(e)[:300], {}
            kayit = {"id": o["id"], "cikti": cikti, "ham": ham, "hata": hata, "sn": round(time.time() - t0, 1),
                     "istem_token": d.get("prompt_eval_count"), "uretilen_token": d.get("eval_count")}
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())
            print(f"{i}/{len(T)} {o['id']} {kayit['sn']} sn {'HATA ' + hata if hata else ''}", flush=True)
    Q = {d["id"]: d for d in map(json.loads, open(yol, encoding="utf-8"))}
    sonuc = {"model": g.model, "n": len(T), "tohum": g.tohum,
             "qwen": O.ozetle([O.olc(o, Q[o["id"]]["cikti"]) for o in T]),
             "bizim": O.ozetle([O.olc(o, B[o["id"]]["cikti"]) for o in T]),
             "qwen_sn_ortalama": round(sum(Q[o["id"]]["sn"] for o in T) / len(T), 1),
             "qwen_hata": sum(1 for o in T if Q[o["id"]]["hata"])}
    json.dump(sonuc, open(os.path.join(g.cikti, "sonuc.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(sonuc, indent=1, ensure_ascii=False))
    print("KARSILASTIRMA_BITTI")


if __name__ == "__main__":
    main()
