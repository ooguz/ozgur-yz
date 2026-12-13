#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# v0 ve v1'i iki kez puanla, sonuç dosyalarını karşılaştır.
P=/home/m3rcury/odak/.venv/bin/python; O=/home/m3rcury/odak
cd $O/degerlendirme && mkdir -p sonuc
for r in 1 2; do
  nice -n 15 $P puanla.py --egit $O/ozgur-yz --config $O/egitim/config.json --ckpt $O/egitim/kosu1/ckpt.pt --maddeler maddeler --cikti sonuc/v0_$r.json > sonuc/v0_$r.log 2>&1
  nice -n 15 $P puanla.py --egit $O/ozgur-yz --config $O/kosu_v1/config_v1.json --ckpt $O/kosu_v1/cikti/ckpt.pt --bpe $O/ozgur-yz/bpe16k_v1 --maddeler maddeler --cikti sonuc/v1_$r.json > sonuc/v1_$r.log 2>&1
  echo "$(date '+%T') tur $r bitti"
done
cmp sonuc/v0_1.json sonuc/v0_2.json && echo V0_AYNI
cmp sonuc/v1_1.json sonuc/v1_2.json && echo V1_AYNI
sha256sum sonuc/*.json
echo KOS_BITTI
