# SPDX-License-Identifier: GPL-3.0-or-later
"""sonuclar/v3_olcum: sonuc/*.rapor.json ve belirlenimcilik loglarından tabloları yazar (stdout, Markdown)."""
import json, os
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sonuc")
f = lambda x, n=1: f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
SIRA = ["98m_fp32_256", "98m_bf16_256", "98m_bf16_2048", "218m_fp32_256", "218m_bf16_256", "218m_bf16_2048"]
o = ["| Ayar | Parametre | Bağlam | Mikro × biriktirme | Token/adım | sn/adım | Token/sn | Tepe bellek (ayrılan / ayrılmış GB) | 10 milyar token | 21,5 milyar token (tam v3) |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for ad in SIRA:
    p = os.path.join(S, ad + ".rapor.json")
    if not os.path.exists(p):
        o.append(f"| {ad} | – | | | | | ölçülmedi | | | |"); continue
    r = json.load(open(p)); m, t, q = r["config"]["model"], r["config"]["train"], r["olcum"]
    gun = lambda n: f(n / q["token_sn"] / 86400) + " gün"
    o.append(f"| {ad.replace('_', ' ')} | {r['parametre'] / 1e6:.1f}M | {m['ctx']} | {t['batch_size']} × {t['grad_accum']} | "
             f"{f(r['adim_basina_token'], 0)} | {f(q['sn_adim'], 2)} | **{f(q['token_sn'], 0)}** | {f(q['tepe_ayrilan_GB'])} / {f(q['tepe_ayrilmis_GB'])} | "
             f"{gun(10e9)} | {gun(21.5e9)} |")
print("\n".join(o))
a = [json.loads(l) for l in open(os.path.join(S, "belirlenim_a.log.jsonl"))]
b = [json.loads(l) for l in open(os.path.join(S, "belirlenim_b.log.jsonl"))]
fark = next((x["adim"] for x, y in zip(a, b) if x != y), None)
ra, rb = (json.load(open(os.path.join(S, f"belirlenim_{k}.rapor.json"))) for k in "ab")
print(f"\nBelirlenimcilik (98M bf16 bağlam 2048, 200 adım, iki koşu): adım {len(a)}/{len(b)}, "
      f"ilk farklı adım: {fark}, son ağırlık özeti A {ra['agirlik_sha256']} B {rb['agirlik_sha256']} "
      f"{'AYNI' if ra['agirlik_sha256'] == rb['agirlik_sha256'] else 'FARKLI'}; "
      f"her adımda ağırlık özeti ve kayıp (onaltılık) karşılaştırıldı.")
