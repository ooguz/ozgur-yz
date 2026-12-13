#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# M1'de v1 eğitimleri: tohum 1234 (Z240 ile aynı), sonra 1001 ve 1002. Kesilirse ckpt.pt'den sürdürür.
set -e
cd /Users/ooguz/odak/ozgur-yapay-zeka; . .venv/bin/activate
V=/Users/ooguz/odak/veri_v1/veri_bpe16k
for s in 1234 1001 1002; do
  d=kosu_v1_m1_$s
  [ -f "$d/rapor.json" ] && continue
  ek=""; [ -f "$d/ckpt.pt" ] && ek="--devam $d/ckpt.pt"
  echo "BASLA $d $(date -u +%FT%TZ) $ek"
  python egit.py --config config_v1.json --veri $V --cikti "$d" --seed $s $ek >> "$d.log" 2>&1
  echo "BITTI $d $(date -u +%FT%TZ)"
done
echo ZINCIR_TAMAM
