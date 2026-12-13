#!/usr/bin/env bash
# Spark v1: 2×100 adım tekrar testi, sonra tam koşular (100k adım): 1234, 1234b (bit eşitliği), 1001-1005.
# Kesilirse aynı komutla sürer: biten koşu atlanır, yarım koşu ckpt.pt'den --devam ile sürdürülür.
set -euo pipefail
cd "$(dirname "$0")"
PY=venv/bin/python; C=v1depo/config_v1.json; V=veri_v1/veri_bpe16k
grep -q '"HEPSI_AYNI": true' veri_v1/akisli_sonuc.json || { echo "v1 verisi doğrulanmadı"; exit 1; }
for d in test_v1_a test_v1_b; do
  [ -f $d/rapor.json ] || $PY egit_gpu_v1.py --config $C --veri $V --cikti $d --steps 100
done
a=$($PY -c "import json;print(json.load(open('test_v1_a/rapor.json'))['agirlik_sha256'])")
b=$($PY -c "import json;print(json.load(open('test_v1_b/rapor.json'))['agirlik_sha256'])")
[ "$a" = "$b" ] && echo "100 adım TEKRARLANABİLİR $a" || { echo "100 adım FARKLI $a $b"; exit 1; }
for s in 1234 1234b 1001 1002 1003 1004 1005; do
  t=${s%b}; d=kosu_v1_$s
  [ -f $d/rapor.json ] && continue
  bas=$(date +%s)
  if [ -f $d/ckpt.pt ]; then $PY egit_gpu_v1.py --config $C --veri $V --cikti $d --seed $t --devam $d/ckpt.pt
  else $PY egit_gpu_v1.py --config $C --veri $V --cikti $d --seed $t; fi
  echo "$s sure_sn=$(( $(date +%s) - bas ))"
  $PY -c "import json;r=json.load(open('$d/rapor.json'));print('$s',r['agirlik_sha256'],r['son_dogrulama_kaybi'])"
done
$PY sabit_v1_spark.py kosu_v1_1234 kosu_v1_1234b kosu_v1_1001 kosu_v1_1002 kosu_v1_1003 kosu_v1_1004 kosu_v1_1005
echo TUM_V1_BITTI
