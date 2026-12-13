#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# v2 24M eş model, tohum 1001, Z240. Kesilirse ckpt.pt'den --devam ile sürer; sonra sabit_v2.py ile ölçer.
set -e
P=$HOME/odak/.venv/bin/python; R=$HOME/odak/ozgur-yz; K=$HOME/odak/kosu_v2_es24m_1001; V=$HOME/odak/veri_v2_hazir/veri_bpe
cd $R; mkdir -p $K
z() { date '+%F %T'; }
if [ ! -f $K/rapor.json ]; then
  if [ -f $K/ckpt.pt ]; then
    echo "$(z) sürdürülüyor: $($P -c "import torch;print(torch.load('$K/ckpt.pt',weights_only=False)['adim'])") adımdan" >> $K/olaylar.txt
    nice -n 19 $P -u egit.py --config config_v2_es_24m.json --veri $V --cikti $K --seed 1001 --devam $K/ckpt.pt >> $K/egitim.log 2>&1
  else
    echo "$(z) başladı (git $(git rev-parse --short HEAD))" >> $K/olaylar.txt
    nice -n 19 $P -u egit.py --config config_v2_es_24m.json --veri $V --cikti $K --seed 1001 > $K/egitim.log 2>&1
  fi
  echo "$(z) eğitim bitti" >> $K/olaylar.txt
fi
if [ ! -f $K/sabit_v2.json ]; then
  nice -n 19 $P sonuclar/makale_kosulari/sabit_v2.py --config config_v2_es_24m.json --veri $V --agirlik 1001=$K/ckpt.pt --cikti $K/sabit_v2.json > $K/sabit_v2.log 2>&1
  echo "$(z) sabit_v2 bitti" >> $K/olaylar.txt
fi
