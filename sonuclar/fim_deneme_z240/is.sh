#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Coder FIM denemesi: A (kod ağırlıklı) ve B (A + FIM) 24M, tohum 1001, 20.000 adım; sonra fim_test.py.
# fimveri ve deg03 bitmeden başlamaz (CPU paylaşmasın). Kesilirse ckpt.pt'den --devam.
set -e
P=$HOME/odak/.venv/bin/python; R=$HOME/odak/ozgur-yz; F=$HOME/odak/fim_deneme; I=$HOME/odak/isler
while [ ! -f $I/fimveri.bitti ] || [ ! -f $I/deg03.bitti ]; do sleep 120; done
cd $R
z() { date '+%F %T'; }
for d in A B; do
  K=$F/kosu_$d
  if [ ! -f $K/rapor.json ]; then
    mkdir -p $K
    if [ -f $K/ckpt.pt ]; then
      echo "$(z) $d sürdürülüyor" >> $F/olaylar.txt
      nice -n 19 $P -u egit.py --config config_fim_24m.json --veri $F/$d --cikti $K --devam $K/ckpt.pt >> $K/egitim.log 2>&1
    else
      echo "$(z) $d başladı" >> $F/olaylar.txt
      nice -n 19 $P -u egit.py --config config_fim_24m.json --veri $F/$d --cikti $K > $K/egitim.log 2>&1
    fi
    echo "$(z) $d eğitim bitti" >> $F/olaylar.txt
  fi
done
V=$HOME/odak/veri_v3_hazir_tr6
[ -f $F/test_A.json ] || nice -n 19 $P degerlendirme/fim_test.py --config config_fim_24m.json --ckpt $F/kosu_A/ckpt.pt --bpe $V/bpe16k_1 --v3 $V --cikti $F/test_A.json --fim > $F/test_A.log 2>&1
[ -f $F/test_B.json ] || nice -n 19 $P degerlendirme/fim_test.py --config config_fim_24m.json --ckpt $F/kosu_B/ckpt.pt --bpe $V/bpe16k_1 --v3 $V --cikti $F/test_B.json --fim > $F/test_B.log 2>&1
echo "$(z) testler bitti" >> $F/olaylar.txt
