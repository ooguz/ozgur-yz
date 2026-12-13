#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v3 218M tohum 1234: üretim ayarları denemesi. 20 istem (v2 testi), 200 token, yalnız CPU, nice 19.
# Ayarlar: acgozlu (1 tur; önceki uretim/v3_218m_1234_tur1.jsonl ile aynı olmalı), ornek (T 0,7, top-p 0,9, tohum 1234),
# ornek_c11 (+ tekrar cezası 1,1), ornek_c12 (+ 1,2); örnekleme ayarları iki tur (aynı tohum => aynı çıktı).
# Kullanılabilir bellek 6 GB'ın altına düşerse durur. Kullanım (odak/ kökünden): bash ozgur-yapay-zeka/sonuclar/v3_test/ayarlar.sh
set -euo pipefail
export CUDA_VISIBLE_DEVICES=""
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; PY=$O/venv/bin/python; I=$R/sonuclar/v2_test/istemler.json; U=$R/sonuclar/v3_test/ayarlar
C=$R/egitim/v3/config_v3_218m.json; K=$O/kosu_v3_218m_qkn_1234/agirlik_son.pt; B=$R/bpe16k_v3_tr6
mkdir -p $U
declare -A OPT=([acgozlu]="" [ornek]="--sicaklik 0.7 --top-p 0.9 --tohum 1234" \
  [ornek_c11]="--sicaklik 0.7 --top-p 0.9 --tohum 1234 --tekrar-cezasi 1.1" [ornek_c12]="--sicaklik 0.7 --top-p 0.9 --tohum 1234 --tekrar-cezasi 1.2")
kos() {  # kos <ayar> <tur>
  local ay=$1 tur=$2 out=$U/$1_tur$2.jsonl; [ -f $out.tamam ] && return 0; : > $out
  for dil in tr en; do for ((i=0;i<10;i++)); do
    a=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo); [ "$a" -lt 6 ] && { echo "BELLEK_DUSUK ${a} GB, durdu"; exit 1; }
    istem=$($PY -c "import json;print(json.load(open('$I'))['$dil'][$i])")
    metin=$(cd $R && nice -n 19 $PY uret.py --config $C --ckpt $K --bpe $B --istem "$istem" --uzunluk 200 ${OPT[$ay]})
    ISTEM="$istem" METIN="$metin" $PY -c "import json,os;print(json.dumps({'ayar':'$ay','dil':'$dil','sira':$i,'istem':os.environ['ISTEM'],'cikti':os.environ['METIN']},ensure_ascii=False))" >> $out
  done; done
  touch $out.tamam; echo "$(date -u +%T) $ay tur $tur bitti"
}
kos acgozlu 1
cmp -s $U/acgozlu_tur1.jsonl <($PY -c "
import json
for l in open('$R/sonuclar/v3_test/uretim/v3_218m_1234_tur1.jsonl'):
    d=json.loads(l); print(json.dumps({'ayar':'acgozlu','dil':d['dil'],'sira':d['sira'],'istem':d['istem'],'cikti':d['cikti']},ensure_ascii=False))") \
  && echo "ACGOZLU_ONCEKIYLE_AYNI" || echo "ACGOZLU_FARKLI"
for ay in ornek ornek_c11 ornek_c12; do for tur in 1 2; do kos $ay $tur; done
  cmp -s $U/${ay}_tur1.jsonl $U/${ay}_tur2.jsonl && echo "${ay}: iki tur AYNI" || echo "${ay}: iki tur FARKLI"; done
sha256sum $U/*.jsonl; echo AYARLAR_BITTI
