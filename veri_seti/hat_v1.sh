#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# v1 veri hattı: hazırla -> BPE eğit (x2, karşılaştır) -> kodla. Kayıt: hat_v1.log
set -e
P=/home/m3rcury/odak/.venv/bin/python; V=/home/m3rcury/odak/veri_v1
cd /home/m3rcury/odak/ozgur-yz
z() { date '+%F %T'; }
echo "$(z) hazırla başlıyor"
$P veri_seti/hazirla_v1.py --liste veri_seti/kaynaklar_v1.json --tekil $V/tekil --cikti $V/veri > $V/hazirla.log 2>&1
echo "$(z) hazırla bitti"
for r in 1 2; do
  $P tokenizer/bpe.py egit --girdi $V/veri/train.bin --cikti $V/bpe8k_$r --sozluk 8192 --orneklem 400 > $V/bpe8k_$r.log 2>&1
  echo "$(z) BPE eğitimi $r bitti: $($P -c "import json;print(json.load(open('$V/bpe8k_$r/bpe.json'))['merges_sha256'])")"
done
cmp $V/bpe8k_1/merges.txt $V/bpe8k_2/merges.txt && echo "$(z) MERGES_AYNI"
$P tokenizer/bpe.py kodla --bpe $V/bpe8k_1 --girdi $V/veri --cikti $V/veri_bpe > $V/kodla.log 2>&1
echo "$(z) kodlama bitti"
echo HAT_BITTI
