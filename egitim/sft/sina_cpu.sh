#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# CPU sınaması (küçük model, GPU kullanmaz): (1) iki tam koşu bayt bayt aynı, (2) 20. adımda kesilip --devam ile süren koşu da aynı.
# Kullanım: bash egitim/sft/sina_cpu.sh <sft_bpe klasörü> <geçici klasör> [python]
set -euo pipefail
V=$1; G=$2; PY=${3:-python}; R=$(cd "$(dirname "$0")/../.." && pwd)
export CUDA_VISIBLE_DEVICES=
kos() { "$PY" "$R/egit_sft.py" --config "$R/egitim/sft/config_sina.json" --veri "$V" --sifirdan --cihaz cpu --cikti "$@" | tail -1; }
mkdir -p "$G"
kos "$G/a" --dur-adim 30 --adim-ozeti
kos "$G/b" --dur-adim 30 --adim-ozeti
kos "$G/c" --dur-adim 20 --adim-ozeti
kos "$G/c" --dur-adim 30 --adim-ozeti --devam "$G/c/ckpt.pt"
cmp "$G/a/log.jsonl" "$G/b/log.jsonl" && cmp "$G/a/ckpt.pt" "$G/b/ckpt.pt" && echo IKI_KOSU_AYNI
cmp "$G/a/log.jsonl" "$G/c/log.jsonl" && cmp "$G/a/rapor.json" "$G/b/rapor.json" && echo DEVAM_AYNI
grep -h agirlik_sha256 "$G"/{a,b,c}/rapor.json | sort | uniq -c
