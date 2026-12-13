#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v2 testleri, GPU kısmı: standart testler (degerlendirme/standart/standart.py), iki model, iki tur; iki tur aynı mı?
# Kullanım (odak/ kökünden): bash ozgur-yapay-zeka/sonuclar/v2_test/kos_standart.sh
set -euo pipefail
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; S=$R/sonuclar/v2_test/standart; PY=$O/venv/bin/python
declare -A CFG=([98m_1234]=v2/config_v2_98m.json [24m_1001]=v2/config_v2_es_24m.json)
declare -A CK=([98m_1234]=kosu_v2_98m_1234/ckpt.pt [24m_1001]=kosu_v2_24m_1001/ckpt.pt)
mkdir -p $S
for tur in 1 2; do for m in 98m_1234 24m_1001; do
  $PY $R/degerlendirme/standart/standart.py --egit $O --config $O/${CFG[$m]} --ckpt $O/${CK[$m]} --bpe $R/bpe16k_v2 \
    --veri $O/v2_test_veri --cikti $S/${m}_tur$tur.json > $S/${m}_tur$tur.log 2>&1
  echo "$(date -u +%FT%T) standart $m tur $tur bitti"
done; done
for m in 98m_1234 24m_1001; do cmp $S/${m}_tur1.json $S/${m}_tur2.json && echo "STANDART_AYNI $m"; done
sha256sum $S/*.json
echo GPU_KISMI_BITTI
