#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v2 testleri, CPU kısmı: değerlendirme takımı v0.2 (puanla.py) ve örnek üretim (uret.py), iki tur; iki tur aynı mı?
# Kullanım (odak/ kökünden): bash ozgur-yapay-zeka/sonuclar/v2_test/kos_v2_test.sh
set -euo pipefail
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; S=$R/sonuclar/v2_test; PY=$O/venv/bin/python; B=$R/bpe16k_v2
declare -A CFG=([98m_1234]=v2/config_v2_98m.json [24m_1001]=v2/config_v2_es_24m.json)
declare -A CK=([98m_1234]=kosu_v2_98m_1234/ckpt.pt [24m_1001]=kosu_v2_24m_1001/ckpt.pt)
mkdir -p $S/takim $S/uretim
for tur in 1 2; do
  for m in 98m_1234 24m_1001; do
    nice -n 10 $PY $R/degerlendirme/puanla.py --egit $R --config $O/${CFG[$m]} --ckpt $O/${CK[$m]} --bpe $B \
      --maddeler $R/degerlendirme/maddeler --cikti $S/takim/${m}_tur$tur.json > $S/takim/${m}_tur$tur.log 2>&1
    echo "$(date -u +%FT%T) takim $m tur $tur bitti"
    out=$S/uretim/${m}_tur$tur.jsonl; : > $out
    for dil in tr en; do
      n=$($PY -c "import json;print(len(json.load(open('$S/istemler.json'))['$dil']))")
      for ((i=0;i<n;i++)); do
        istem=$($PY -c "import json;print(json.load(open('$S/istemler.json'))['$dil'][$i])")
        metin=$(cd $R && nice -n 10 $PY uret.py --config $O/${CFG[$m]} --ckpt $O/${CK[$m]} --bpe $B --istem "$istem" --uzunluk 200)
        ISTEM="$istem" METIN="$metin" $PY -c "import json,os;print(json.dumps({'model':'$m','dil':'$dil','sira':$i,'istem':os.environ['ISTEM'],'cikti':os.environ['METIN']},ensure_ascii=False))" >> $out
      done
    done
    echo "$(date -u +%FT%T) uretim $m tur $tur bitti"
  done
done
for m in 98m_1234 24m_1001; do
  cmp $S/takim/${m}_tur1.json $S/takim/${m}_tur2.json && echo "TAKIM_AYNI $m"
  cmp $S/uretim/${m}_tur1.jsonl $S/uretim/${m}_tur2.jsonl && echo "URETIM_AYNI $m"
done
sha256sum $S/takim/*.json $S/uretim/*.jsonl
echo CPU_KISMI_BITTI
