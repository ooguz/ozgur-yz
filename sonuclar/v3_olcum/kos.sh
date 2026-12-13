#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v3 boyut seçimi ölçümleri: 6 hız ayarı (300 adım, ilk 50 ısınma) ve 98M bf16 bağlam 2048 belirlenimcilik (200 adım x2).
# odak/ kökünden: bash ozgur-yapay-zeka/sonuclar/v3_olcum/kos.sh
set -euo pipefail
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; S=$R/sonuclar/v3_olcum; PY=$O/venv/bin/python; V=$O/veri_v3_indir/veri-v3/veri_bpe
C=$O/v3_olcum_cikti; mkdir -p $C $S/sonuc
kos() {  # kos <ad> <config> [ek seçenekler]
  local ad=$1 cfg=$2; shift 2
  [ -f $S/sonuc/$ad.rapor.json ] && { echo "$ad atlandı (var)"; return 0; }
  nice -n 19 $PY $R/egit_gpu_v3.py --config $S/config/$cfg.json --veri $V --cikti $C/$ad "$@" > $S/sonuc/$ad.log 2>&1
  cp $C/$ad/rapor.json $S/sonuc/$ad.rapor.json; cp $C/$ad/log.jsonl $S/sonuc/$ad.log.jsonl
  echo "$(date -u +%FT%T) $ad bitti"
}
kos 98m_bf16_2048 98m_bf16_2048 --bf16 --olcum
kos belirlenim_a 98m_bf16_2048 --bf16 --steps 200 --adim-ozeti
kos belirlenim_b 98m_bf16_2048 --bf16 --steps 200 --adim-ozeti
cmp $S/sonuc/belirlenim_a.log.jsonl $S/sonuc/belirlenim_b.log.jsonl && echo "BELIRLENIM_LOG_AYNI" || echo "BELIRLENIM_LOG_FARKLI"
kos 98m_bf16_256 98m_bf16_256 --bf16 --olcum
kos 218m_bf16_2048 218m_bf16_2048 --bf16 --olcum
kos 218m_bf16_256 218m_bf16_256 --bf16 --olcum
kos 98m_fp32_256 98m_fp32_256 --olcum
kos 218m_fp32_256 218m_fp32_256 --olcum
echo V3_OLCUM_BITTI
