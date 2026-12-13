# SPDX-License-Identifier: GPL-3.0-or-later
"""diag.py çıktılarını (satır başına bir JSON) karşılaştırır: kaç farklı sonuç, ilk ayrışma nerede."""
import collections, json, sys

kosular = [json.loads(l) for l in open(sys.argv[1]) if l.startswith("{")]
imza = collections.Counter(k["adim"][-1]["agirlik"] for k in kosular)
print(f"{len(kosular)} koşu, son ağırlık özetleri: {dict(imza)}")
ref = kosular[0]
for i, k in enumerate(kosular[1:], 1):
    if k["adim"][-1]["agirlik"] == ref["adim"][-1]["agirlik"]:
        continue
    for s, (a, b) in enumerate(zip(ref["adim"], k["adim"])):
        if a == b:
            continue
        # adım içinde ilk ayrışan: ileri modüller (sırayla), kayıp, gradyanlar, ağırlık
        fark_ileri = [n for n in a["ileri"] if a["ileri"][n] != b["ileri"].get(n)]
        fark_grad = [n for n in a["grad"] if a["grad"][n] != b["grad"].get(n)]
        print(f"koşu {i}: ilk ayrışma adım {s}; ileri farkı {len(fark_ileri)} modül (ilk: {fark_ileri[:3]}); "
              f"kayıp {'aynı' if a['kayip'] == b['kayip'] else 'farklı'}; gradyan farkı {len(fark_grad)} (ilk: {fark_grad[:4]})")
        break
