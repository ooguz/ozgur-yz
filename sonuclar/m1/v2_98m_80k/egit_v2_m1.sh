#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# M1'de v2 98M ara nokta koşusu: tohum 1234, takvim 732.422 adım, 80.000'de dur. Kesilirse ckpt.pt'den sürdürür.
set -e
until grep -q "^TAMAM" /Users/ooguz/odak/veri_v2/indir.log; do sleep 60; done
cd /Users/ooguz/odak/ozgur-yapay-zeka; . .venv/bin/activate
d=kosu_v2_98m_m1
[ -f "$d/rapor.json" ] && { echo ZATEN_BITTI; exit 0; }
ek=""; [ -f "$d/ckpt.pt" ] && ek="--devam $d/ckpt.pt"
echo "BASLA $d $(date -u +%FT%TZ) $ek"
python egit.py --config /Users/ooguz/odak/veri_v2/config_v2_98m.json --veri /Users/ooguz/odak/veri_v2/veri-v2/veri_bpe --cikti "$d" --dur-adim 80000 --ckpt-adim 1000 $ek >> "$d.log" 2>&1
echo "BITTI $d $(date -u +%FT%TZ)"
