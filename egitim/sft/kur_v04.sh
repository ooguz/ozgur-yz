#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v0.4 karışımını kurar: karisim -> (kalıp yazımları varsa) yeniden yaz -> (insan cevapları varsa) ekle -> kodla. GPU kullanmaz.
# Kullanım (odak/ kökünden): bash ozgur-yapay-zeka/egitim/sft/kur_v04.sh <cikti_kok> [kalip_yazimlari.json|-] [cevaplar.jsonl|-]
#   cikti_kok/karisim (egitim+dogrulama) ve cikti_kok/bpe üretir. Her iki insan girdisi de isteğe bağlıdır; sonradan gelince aynı komut yeniden koşulur.
set -euo pipefail
K=${1:?cikti kök}; H=${2:--}; C=${3:--}; R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; PY=${PY:-venv/bin/python}; V=$R/veri_seti; mkdir -p "$K"
$PY $V/sft_karisim.py --ayar $R/egitim/sft/karisim_v04.json --kok sft_uretim --cikti $K/1_karisim > $K/1_karisim.log
son=$K/1_karisim
if [ "$H" != - ]; then
  $PY $V/sft_insan_ekle.py cevirKalip --kaliplar "$H" --cikti $K/insan_kaliplar.json
  $PY $V/sft_yeniden_yaz.py yaz --girdi $son --kaliplar $K/insan_kaliplar.json --cikti $K/2_yeniden | cut -c1-300; $PY - "$son" "$K/2_yeniden" <<'P'
import json,sys
m=json.load(open(sys.argv[1]+"/manifest.json")); y=json.load(open(sys.argv[2]+"/manifest.json")); m["yeniden_yazim"]=y; m["ciktilar"]=y["ciktilar"]; json.dump(m,open(sys.argv[2]+"/manifest.json","w"),indent=2,ensure_ascii=False)
P
  son=$K/2_yeniden
fi
if [ "$C" != - ]; then
  D="$(ls $R/degerlendirme/maddeler/*.jsonl $R/degerlendirme/maddeler_v03/*.jsonl) v2_test_veri/belebele/tur_Latn.jsonl v2_test_veri/belebele/eng_Latn.jsonl v2_test_veri/xcopa/test.tr.jsonl v2_test_veri/xcopa/val.tr.jsonl"
  $PY $V/sft_insan_ekle.py ekle --girdi $son --cevaplar "$C" --istekler $R/sonuclar/sft_pilot/mesaj_kaliplari/istekler.jsonl --cikti $K/3_insan --degerlendirme $D --disla $R/egitim/sft/istemler_pilot.py $R/egitim/sft/istemler_pilot2.py; son=$K/3_insan
fi
[ -e "$K/karisim" ] && { echo "$K/karisim zaten var; başka klasör ver"; exit 1; }; cp -r "$son" $K/karisim
$PY $V/sft_kodla.py --girdi $K/karisim --bpe $R/bpe16k_v3_tr6 --cikti $K/bpe | cut -c1-200
echo KUR_V04_BITTI $(sha256sum $K/karisim/egitim.jsonl $K/karisim/dogrulama.jsonl | cut -c1-64 | tr '\n' ' ')
