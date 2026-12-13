#!/usr/bin/env bash
# Spark v2, koşu 1'den sonrası: (1) 98M 1234 son ağırlıkların sabit pencere ölçümü,
# (2) 98M 1234b (bit eşitliği), (3) 24M eş model tohum 1001-1005, (4) hepsinin sabit pencere ölçümü.
# Kesilirse aynı komutla sürer: biten adım atlanır, yarım koşu ckpt.pt'den --devam ile sürdürülür.
set -euo pipefail
cd "$(dirname "$0")"
PY=venv/bin/python; V=veri_v2_indir/veri-v2/veri_bpe; C98=v2/config_v2_98m.json; C24=v2/config_v2_es_24m.json
[ "$(sha256sum $V/manifest.json | cut -d' ' -f1)" = b193916108a3f2cffb6d709cc54c2e77ce46d3c57b792575a744c1ef7d60f5be ] || { echo "v2 manifest tutmuyor"; exit 1; }
[ -f kosu_v2_98m_1234/rapor.json ] || { echo "koşu 1 bitmemiş"; exit 1; }
[ -f sabit_v2_98m_son.json ] || $PY sabit_v2.py --config $C98 --veri $V --agirlik 1234=kosu_v2_98m_1234/ckpt.pt --cikti sabit_v2_98m_son.json --gpu
echo OLCUM_1234_BITTI
kos() {  # kos <config> <klasör> <tohum>
  local c=$1 d=$2 t=$3; [ -f $d/rapor.json ] && return 0
  local bas=$(date +%s)
  if [ -f $d/ckpt.pt ]; then $PY egit_gpu_v2.py --config $c --veri $V --cikti $d --seed $t --devam $d/ckpt.pt
  else $PY egit_gpu_v2.py --config $c --veri $V --cikti $d --seed $t; fi
  echo "$d sure_sn=$(( $(date +%s) - bas ))"
  $PY -c "import json;r=json.load(open('$d/rapor.json'));print('$d',r['agirlik_sha256'],r['son_dogrulama_kaybi'])"
}
kos $C98 kosu_v2_98m_1234b 1234
a=$($PY -c "import json;print(json.load(open('kosu_v2_98m_1234/rapor.json'))['agirlik_sha256'])")
b=$($PY -c "import json;print(json.load(open('kosu_v2_98m_1234b/rapor.json'))['agirlik_sha256'])")
[ "$a" = "$b" ] && echo "98M 1234 = 1234b BIT_AYNI $a" || echo "98M 1234 ve 1234b FARKLI $a $b"
cmp -s kosu_v2_98m_1234/log.jsonl kosu_v2_98m_1234b/log.jsonl && echo "log.jsonl AYNI" || echo "log.jsonl FARKLI"
for s in 1001 1002 1003 1004 1005; do kos $C24 kosu_v2_24m_$s $s; done
[ -f sabit_v2_24m.json ] || $PY sabit_v2.py --config $C24 --veri $V --cikti sabit_v2_24m.json \
  --agirlik 1001=kosu_v2_24m_1001/ckpt.pt,1002=kosu_v2_24m_1002/ckpt.pt,1003=kosu_v2_24m_1003/ckpt.pt,1004=kosu_v2_24m_1004/ckpt.pt,1005=kosu_v2_24m_1005/ckpt.pt
[ -f sabit_v2_98m_1234b.json ] || $PY sabit_v2.py --config $C98 --veri $V --agirlik 1234b=kosu_v2_98m_1234b/ckpt.pt --cikti sabit_v2_98m_1234b.json
echo TUM_V2_BITTI
