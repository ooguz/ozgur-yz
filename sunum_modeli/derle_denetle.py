# SPDX-License-Identifier: GPL-3.0-or-later
"""Beamer çıktılarını pdflatex ile derler ve ölçer.

Kullanım: python3 derle_denetle.py GIRDI.jsonl [--alan cikti] [--en-cok N] [--is 4] [--rapor rapor.json]
Her satırda 'girdi' (ana hat), 'kip' (deste|bolum) ve --alan ile verilen .tex metni olmalı.
Ölçüler: derlenme oranı; frame sayısı ana hatla aynı mı; ana hattaki madde metinleri çıktıda var mı.
v3: başvuru yazıcının (anahat.py) çıktısıyla birebir aynı mı; ön bilgi satırları (\\title, \\author, ...)
aynı mı; enumerate ortamı sayısı aynı mı (bölünmüş numaralı liste "1, 1" hatasını yakalar).
"""
import argparse, concurrent.futures as cf, json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anahat   # noqa: E402


def sar(tex, kip):
    if kip == "deste":
        return tex
    on = anahat.on_bilgi_yaz({"baslik": "Deneme"}, 0)
    return "\n".join(on) + "\n" + tex + "\n\\end{document}\n"


def derle(tex):
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "s.tex"), "w", encoding="utf-8").write(tex)
        try:
            r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "s.tex"],
                               cwd=d, capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            return False, "zaman aşımı"
        ok = r.returncode == 0 and os.path.exists(os.path.join(d, "s.pdf"))
        hata = ""
        if not ok:
            log = r.stdout.decode("utf-8", "replace")
            m = re.search(r"^!.*$", log, re.M)
            hata = m.group(0) if m else log[-300:]
        return ok, hata


def maddeler(girdi):
    out = []
    kodda = False
    for s in girdi.split("\n"):
        if s.startswith("```"):
            kodda = not kodda
        if kodda:
            continue
        m = re.match(r"^ *(?:[-*]|\d+\.) (.*)$", s)
        if m:
            out.append(m.group(1))
    return out


ON_KOMUT = re.compile(r"^\\(?:title|subtitle|author|institute|date)\{.*$", re.M)


def basvuru(o):
    ah = anahat.ayristir(o["girdi"])
    return anahat.deste_yaz(ah) if o["kip"] == "deste" else anahat.bolum_yaz(ah)


def olc(o, alan):
    tex = o[alan]
    ah = anahat.ayristir(o["girdi"])
    beklenen_frame = sum(len(b["slaytlar"]) for b in ah["bolumler"])
    if o["kip"] == "deste" and sum(1 for b in ah["bolumler"] if b["ad"]) >= 2:
        beklenen_frame += 1   # içindekiler
    frame = len(re.findall(r"\\begin\{frame\}(?:\[[^\]]*\])?\{", tex))
    mad = maddeler(o["girdi"])
    korunan = sum(1 for m in mad if "\\item " + anahat.satirici(m) in tex)
    ok, hata = derle(sar(tex, o["kip"]))
    ref = basvuru(o)
    enum = lambda t: t.count("\\begin{enumerate}")
    return {"id": o["id"], "derlendi": ok, "hata": hata, "frame_ayni": frame == beklenen_frame,
            "madde": len(mad), "madde_korunan": korunan,
            "birebir": tex.strip() == ref.strip(),
            "on_bilgi_ayni": ON_KOMUT.findall(tex) == ON_KOMUT.findall(ref),
            "enumerate_ayni": enum(tex) == enum(ref)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("girdi"); a.add_argument("--alan", default="cikti")
    a.add_argument("--en-cok", type=int, default=0); a.add_argument("--is", type=int, default=4)
    a.add_argument("--rapor")
    g = a.parse_args()
    L = [json.loads(s) for s in open(g.girdi, encoding="utf-8")]
    if g.en_cok:
        L = L[:g.en_cok]
    with cf.ThreadPoolExecutor(getattr(g, "is")) as h:
        R = list(h.map(lambda o: olc(o, g.alan), L))
    n = len(R)
    ozet = {"n": n, "derlenme": sum(r["derlendi"] for r in R) / n,
            "frame_ayni": sum(r["frame_ayni"] for r in R) / n,
            "madde_korunma": sum(r["madde_korunan"] for r in R) / max(1, sum(r["madde"] for r in R)),
            "birebir": sum(r["birebir"] for r in R) / n,
            "on_bilgi_ayni": sum(r["on_bilgi_ayni"] for r in R) / n,
            "enumerate_ayni": sum(r["enumerate_ayni"] for r in R) / n}
    print(json.dumps(ozet, ensure_ascii=False))
    for r in R:
        if not r["derlendi"]:
            print("DERLENMEDİ", r["id"], r["hata"][:200])
    if g.rapor:
        json.dump({"ozet": ozet, "ayrinti": R}, open(g.rapor, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
