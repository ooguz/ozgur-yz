#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# v2 hazırlama -> BPE (x2, birleşmeler aynı olmalı) -> kodlama + sabit doğrulama pencereleri. Biten aşama işaret bırakır.
set -e
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
P=$HOME/odak/.venv/bin/python; B=$HOME/odak/veri_v2_birlesik; H=$HOME/odak/veri_v2_hazir
A=veri_seti/v2_veri.json
cd $HOME/odak/ozgur-yz; mkdir -p $H
z() { date '+%F %T'; }
SOZ=$($P -c "import json;print(json.load(open('$A'))['bpe']['sozluk'])"); ORN=$($P -c "import json;print(json.load(open('$A'))['bpe']['orneklem'])")
if [ ! -f $H/hazirla.tamam ]; then
  echo "$(z) hazırla başlıyor"; rm -rf $H/veri
  $P veri_seti/hazirla_v2.py --ayar $A --birlesik $B --cikti $H/veri > $H/hazirla.log 2>&1
  touch $H/hazirla.tamam; echo "$(z) hazırla bitti"
fi
if [ ! -f $H/bpe.tamam ]; then
  rm -rf $H/bpe_1 $H/bpe_2
  $P tokenizer/bpe.py egit --girdi $H/veri/train.bin --cikti $H/bpe_1 --sozluk $SOZ --orneklem $ORN > $H/bpe_1.log 2>&1 & p1=$!
  $P tokenizer/bpe.py egit --girdi $H/veri/train.bin --cikti $H/bpe_2 --sozluk $SOZ --orneklem $ORN > $H/bpe_2.log 2>&1 & p2=$!
  wait $p1; wait $p2
  for r in 1 2; do echo "$(z) BPE $r: $($P -c "import json;print(json.load(open('$H/bpe_$r/bpe.json'))['merges_sha256'])")"; done
  cmp $H/bpe_1/merges.txt $H/bpe_2/merges.txt
  echo "$(z) MERGES_AYNI"; touch $H/bpe.tamam
fi
if [ ! -f $H/kodla.tamam ]; then
  V=$(cd $H/veri && ls val*.bin | tr '\n' ',' | sed 's/,$//')
  $P veri_seti/kodla_v2.py kodla --bpe $H/bpe_1 --girdi $H/veri --cikti $H/veri_bpe --dosyalar train.bin > $H/kodla_train.log 2>&1 & pt=$!
  $P veri_seti/kodla_v2.py kodla --bpe $H/bpe_1 --girdi $H/veri --cikti $H/veri_bpe --dosyalar $V > $H/kodla_val.log 2>&1
  wait $pt
  $P veri_seti/kodla_v2.py bitir --ayar $A --bpe $H/bpe_1 --girdi $H/veri --cikti $H/veri_bpe > $H/bitir.log 2>&1
  touch $H/kodla.tamam; echo "$(z) kodlama ve pencereler bitti"
fi
echo HAT_BITTI
