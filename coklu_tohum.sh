#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Farklı tohumlarla N koşu yapar; son doğrulama kaybının ortalamasını ve standart sapmasını verir.
# Başka mimarilerdeki yeniden eğitimler bu ortalamanın ±2σ aralığına düşmelidir.
set -e
N=${1:-3}; ADIM=${2:-}
for i in $(seq 1 "$N"); do
  python3 egit.py --config config.json --veri veri --cikti "tohum_$i" --seed "$((1000 + i))" ${ADIM:+--steps $ADIM}
done
python3 - "$N" <<'PY'
import json, statistics, sys
n = int(sys.argv[1])
k = [json.load(open(f"tohum_{i}/rapor.json"))["son_dogrulama_kaybi"] for i in range(1, n + 1)]
o, s = statistics.mean(k), statistics.stdev(k)
r = {"kayiplar": k, "ortalama": o, "std": s, "kabul_araligi_2sigma": [o - 2 * s, o + 2 * s]}
json.dump(r, open("coklu_tohum.json", "w"), indent=2); print(json.dumps(r, indent=2))
PY
