#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# GPT-2 124M ile standart.py kalibrasyonu (bağlam 1024 ve 256), iki tur; odak/ kökünden çalıştırılır.
set -euo pipefail
O=$(pwd); K=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}/degerlendirme/kalibrasyon; PY=$O/venv/bin/python
[ -f $O/gpt2_124m/ckpt.pt ] || $PY $K/gpt2/donustur.py $O/gpt2_124m/model.safetensors $O/gpt2_124m/ckpt.pt
for tur in 1 2; do for c in 1024 256; do
  nice -n 19 $PY ${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}/degerlendirme/standart/standart.py --egit $K/gpt2 --config $K/gpt2/config_ctx$c.json \
    --ckpt $O/gpt2_124m/ckpt.pt --bpe $O/gpt2_124m --veri $O/v2_test_veri --gorevler piqa,arc_easy,lambada \
    --cikti $K/sonuc/gpt2_ctx${c}_tur$tur.json > $K/sonuc/gpt2_ctx${c}_tur$tur.log 2>&1
  echo "$(date -u +%FT%T) ctx $c tur $tur bitti"
done; done
for c in 1024 256; do cmp $K/sonuc/gpt2_ctx${c}_tur1.json $K/sonuc/gpt2_ctx${c}_tur2.json && echo "AYNI ctx$c"; done
sha256sum $K/sonuc/*.json; echo KALIBRASYON_BITTI
