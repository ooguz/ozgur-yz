# SPDX-License-Identifier: GPL-3.0-or-later
"""sonuclar/v2_test: sonuç JSON'larından RAPOR_tablolar.md ve uretim/ornekler.md yazar (tur 1 dosyaları)."""
import json, math, os
S = os.path.dirname(os.path.abspath(__file__))
M = [("98m_1234", "98M (tohum 1234)"), ("24m_1001", "24M eş (tohum 1001)")]
f = lambda x: f"{x:.3f}".replace(".", ",")
t = {m: json.load(open(f"{S}/takim/{m}_tur1.json")) for m, _ in M}
s = {m: json.load(open(f"{S}/standart/{m}_tur1.json")) for m, _ in M}
o = ["## Değerlendirme takımı v0.2 (degerlendirme/puanla.py, CPU fp32, 2 iş parçacığı)", "",
     "| Görev | Madde | Şans | 98M | 24M | ≈ std. hata |", "|---|---|---|---|---|---|"]
for g in sorted(t[M[0][0]]["gorevler"]):
    a, b = t["98m_1234"]["gorevler"][g], t["24m_1001"]["gorevler"][g]
    p = a["dogruluk"]; o.append(f"| `{g}` | {a['madde']} | {f(a['sans_duzeyi'])} | {f(p)} | {f(b['dogruluk'])} | {f(math.sqrt(p*(1-p)/a['madde']))} |")
o += ["", "## Standart testler (degerlendirme/standart/standart.py, GPU fp32, TF32 kapalı, SDPA math, sıfır atış)", "",
      "| Test | Bölüm | n | Bağlamı kırpılan | Şans | 98M acc | 98M acc_norm_byte | 24M acc | 24M acc_norm_byte | ≈ std. hata |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for g, r in s["98m_1234"]["gorevler"].items():
    q = s["24m_1001"]["gorevler"][g]; se = f(math.sqrt(r["acc"]*(1-r["acc"])/r["n"]))
    kirp = f"{r['kirpilan']}" + (f" (+{r['aday_kirpilan']} adayı da)" if r.get("aday_kirpilan") else "")
    if g == "lambada":
        o.append(f"| LAMBADA (son sözcük, açgözlü) | {r['bolum']} | {r['n']} | {kirp} | 0 | {f(r['acc'])} | ppl {r['ppl']:.0f} | {f(q['acc'])} | ppl {q['ppl']:.0f} | {se} |")
    else:
        o.append(f"| {g} | {r['bolum']} | {r['n']} | {kirp} | {f(r['sans'])} | {f(r['acc'])} | {f(r['acc_norm_byte'])} | {f(q['acc'])} | {f(q['acc_norm_byte'])} | {se} |")
o.append("| HellaSwag | – | – | – | 0,250 | atlandı | | atlandı | | |")
open(f"{S}/RAPOR_tablolar.md", "w", encoding="utf-8").write("\n".join(o) + "\n")
u = ["# v2 örnek üretim (uret.py, açgözlü, 200 token, CPU)", "",
     "Çıktılar düzenlenmeden, `uret.py`'nin yazdığı gibidir (istem + devam). Kaynak: `uretim/<model>_tur1.jsonl`.", ""]
for m, ad in M:
    u += [f"## {ad}", ""]
    for l in open(f"{S}/uretim/{m}_tur1.jsonl", encoding="utf-8"):
        d = json.loads(l)
        u += [f"### {d['dil']} {d['sira'] + 1}: {d['istem']}", "", "```text", d["cikti"], "```", ""]
open(f"{S}/uretim/ornekler.md", "w", encoding="utf-8").write("\n".join(u))
print("\n".join(o))
