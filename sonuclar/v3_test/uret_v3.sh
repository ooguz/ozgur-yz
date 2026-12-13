#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v3 218M (QK-norm) tohum 1234 son ağırlıklarıyla örnek üretim: v2 testindeki 10 tr + 10 en istem, 200 token, açgözlü.
# Yalnız CPU (CUDA_VISIBLE_DEVICES boş), nice 19; kullanılabilir bellek 6 GB'ın altına düşerse durur.
# Kullanım (odak/ kökünden): bash ozgur-yapay-zeka/sonuclar/v3_test/uret_v3.sh [cikti.jsonl]
set -euo pipefail
export CUDA_VISIBLE_DEVICES=""
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; PY=$O/venv/bin/python; I=$R/sonuclar/v2_test/istemler.json
C=$R/egitim/v3/config_v3_218m.json; K=$O/kosu_v3_218m_qkn_1234/ckpt.pt; B=$R/bpe16k_v3_tr6
out=${1:-$R/sonuclar/v3_test/uretim/v3_218m_1234_tur1.jsonl}; : > $out
for dil in tr en; do
  n=$($PY -c "import json;print(len(json.load(open('$I'))['$dil']))")
  for ((i=0;i<n;i++)); do
    a=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo); [ "$a" -lt 6 ] && { echo "BELLEK_DUSUK ${a} GB, durdu"; exit 1; }
    istem=$($PY -c "import json;print(json.load(open('$I'))['$dil'][$i])")
    metin=$(cd $R && nice -n 19 $PY uret.py --config $C --ckpt $K --bpe $B --istem "$istem" --uzunluk 200)
    ISTEM="$istem" METIN="$metin" $PY -c "import json,os;print(json.dumps({'model':'v3_218m_1234','dil':'$dil','sira':$i,'istem':os.environ['ISTEM'],'cikti':os.environ['METIN']},ensure_ascii=False))" >> $out
    echo "$(date -u +%T) $dil $i bitti"
  done
done
sha256sum $out; echo URETIM_V3_BITTI
