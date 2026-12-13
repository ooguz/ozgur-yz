#!/usr/bin/env bash
# v0 tam koşular (20k adım): Z240 referans tohumları 1001-1005 + 1234 iki kez (bit eşitliği)
set -euo pipefail
cd "$(dirname "$0")"
PY=venv/bin/python
for s in 1234 1001 1002 1003 1004 1005 1234b; do
  t=${s%b}; d=kosu_20k_$s
  [ -f $d/rapor.json ] && continue
  bas=$(date +%s)
  $PY egit_gpu.py --config config.json --veri veri --cikti $d --seed $t
  echo "$s sure_sn=$(( $(date +%s) - bas ))"
  $PY -c "import json;r=json.load(open('$d/rapor.json'));print('$s',r['agirlik_sha256'],r['son_dogrulama_kaybi'])"
done
echo BITTI
