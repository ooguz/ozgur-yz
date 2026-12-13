#!/usr/bin/env bash
# Spark v2 98M: 2×100 adım tekrar testi, sonra tohum 1234 koşu 1 (732.422 adım), 80.000. adım ağırlıkları ayrıca saklanır.
# Kesilirse aynı komutla sürer: biten adım atlanır, yarım koşu ckpt.pt'den --devam ile sürdürülür.
set -euo pipefail
cd "$(dirname "$0")"
PY=venv/bin/python; C=v2/config_v2_98m.json; V=veri_v2_indir/veri-v2/veri_bpe
[ "$(sha256sum $V/manifest.json | cut -d' ' -f1)" = b193916108a3f2cffb6d709cc54c2e77ce46d3c57b792575a744c1ef7d60f5be ] || { echo "v2 manifest tutmuyor"; exit 1; }
for d in test_v2_98m_a test_v2_98m_b; do
  [ -f $d/rapor.json ] || $PY egit_gpu_v2.py --config $C --veri $V --cikti $d --steps 100
done
a=$($PY -c "import json;print(json.load(open('test_v2_98m_a/rapor.json'))['agirlik_sha256'])")
b=$($PY -c "import json;print(json.load(open('test_v2_98m_b/rapor.json'))['agirlik_sha256'])")
[ "$a" = "$b" ] && echo "100 adım TEKRARLANABİLİR $a" || { echo "100 adım FARKLI $a $b"; exit 1; }
d=kosu_v2_98m_1234
if [ ! -f $d/rapor.json ]; then
  bas=$(date +%s)
  if [ -f $d/ckpt.pt ]; then $PY egit_gpu_v2.py --config $C --veri $V --cikti $d --sakla 80000 --devam $d/ckpt.pt
  else $PY egit_gpu_v2.py --config $C --veri $V --cikti $d --sakla 80000; fi
  echo "sure_sn=$(( $(date +%s) - bas ))"
fi
$PY -c "import json;r=json.load(open('$d/rapor.json'));print('1234',r['agirlik_sha256'],r['son_dogrulama_kaybi'])"
echo KOSU1_BITTI
