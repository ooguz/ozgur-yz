#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pilot 2 (tam 218M, GPU, bf16): (0) ozet.py SFT_MUSAIT değilse ya da 1234b çalışıyorsa başlamaz, (1) 10 adımlık kısa koşu x2 bit aynı
# mı, (2) 2 devir, (3) 36 istem. Elle başlatılır, Özcan'ın açık onayıyla. Kesilirse aynı komutla sürer. Kullanım (odak/ kökünden):
#   setsid nohup nice -n 19 bash ozgur-yapay-zeka/egitim/sft/kos_pilot_gpu.sh >> kosu_sft_pilot2.log 2>&1 < /dev/null &
set -euo pipefail
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; PY=$O/venv/bin/python; C=$R/egitim/sft/config_pilot2_gpu.json; V=$O/sft_uretim/karisim_v02_bpe
B=$O/v3_surum/agirlik_son.pt; K=$O/kosu_sft_pilot2; B16=$R/bpe16k_v3_tr6; g() { date -u +%FT%TZ; }
musait() { python3 -I $O/musaitlik/ozet.py | grep -q '^SFT_MUSAIT'; }
pgrep -f '[e]git_gpu_v3.py' >/dev/null && { echo "$(g) 1234b çalışıyor, başlamadı"; exit 1; }
kos() { local d=$1; shift; "$PY" $R/egit_sft.py --config $C --veri $V --cikti $d --baslangic $B --bf16 --sdpa flash --asgari-mb 3000 --gpu-gb 6.5 "$@"; }
if [ ! -f ${K}_kisa_tamam ]; then
  musait || { echo "$(g) SFT_MUSAIT değil, başlamadı"; exit 1; }
  echo "$(g) KISA_BASLADI"
  for k in a b; do kos ${K}_kisa_$k --dur-adim 10 --adim-ozeti > ${K}_kisa_$k.out 2>&1 || { echo "$(g) KISA_HATA $k"; tail -3 ${K}_kisa_$k.out; exit 1; }; done
  cmp ${K}_kisa_a/log.jsonl ${K}_kisa_b/log.jsonl || { echo "$(g) KISA_FARKLI"; exit 1; }
  echo "$(g) KISA_AYNI"; touch ${K}_kisa_tamam
fi
if [ ! -f $K/rapor.json ]; then
  musait || { echo "$(g) SFT_MUSAIT değil, başlamadı"; exit 1; }
  echo "$(g) TAM_BASLADI"; ek=(); [ -f $K/ckpt.pt ] && ek=(--devam $K/ckpt.pt)
  t0=$(date +%s); kos $K "${ek[@]}" >> $K.out 2>&1 || { echo "$(g) TAM_HATA"; tail -3 $K.out; exit 1; }
  echo "$(g) TAM_BITTI sure $(( $(date +%s) - t0 )) sn"; tail -1 $K.out
fi
CUDA_VISIBLE_DEVICES= "$PY" $R/egitim/sft/pilot_uret.py --config $R/egitim/v3/config_v3_218m.json --ckpt $K/agirlik_devir2.pt --bpe $B16 --bicim sohbet --karisim $O/sft_uretim/karisim_v02 --cikti $K/sft_cevaplar.jsonl
echo "$(g) PILOT_BITTI"
