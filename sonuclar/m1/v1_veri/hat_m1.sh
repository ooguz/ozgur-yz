#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# M1'de v1 veri hattı: indir+çıkar (döküm başına, sonra dökümü sil) -> tekilleştir -> hazırla -> BPE16k eğit -> kodla
set -e
R=/Users/ooguz/odak/ozgur-yapay-zeka; V=/Users/ooguz/odak/veri_v1
. $R/.venv/bin/activate; cd $R
z() { date -u '+%FT%TZ'; }
L=veri_seti/kaynaklar_v1.json
for ad in $(python -c "import json;print(' '.join(k['ad'] for k in json.load(open('$L'))['kaynaklar']))"); do
  if python -c "import json,sys;sys.exit(0 if '$ad' in json.load(open('$V/metin/metin_manifest.json')) else 1)" 2>/dev/null; then continue; fi
  echo "$(z) indir $ad"; python veri_seti/indir.py --liste $L --cikti $V/ham --sadece $ad
  echo "$(z) cikar $ad"; python veri_seti/cirrus_metin.py --liste $L --ham $V/ham --cikti $V/metin --sadece $ad
  rm -f $V/ham/$ad-20251229-cirrussearch-content.json.gz
done
echo "$(z) CIKARMA_BITTI"
[ -f $V/tekil/tekil_manifest.json ] && [ $(python -c "import json;print(len(json.load(open('$V/tekil/tekil_manifest.json'))))") = 14 ] || python veri_seti/tekillestir.py --liste $L --metin $V/metin --cikti $V/tekil
echo "$(z) TEKIL_BITTI"; rm -f $V/metin/*.txt $V/metin/*.tsv
[ -f $V/veri/manifest.json ] || python veri_seti/hazirla_v1.py --liste $L --tekil $V/tekil --cikti $V/veri > $V/hazirla.log 2>&1
echo "$(z) HAZIRLA_BITTI"; rm -f $V/tekil/*.txt $V/tekil/*.tsv
[ -f $V/bpe16k/merges.txt ] || python tokenizer/bpe.py egit --girdi $V/veri/train.bin --cikti $V/bpe16k --sozluk 16384 --orneklem 400 > $V/bpe16k.log 2>&1
echo "$(z) BPE_BITTI"; cmp $V/bpe16k/merges.txt bpe16k_v1/merges.txt && echo "$(z) MERGES_AYNI"
python tokenizer/bpe.py kodla --bpe $V/bpe16k --girdi $V/veri --cikti $V/veri_bpe16k > $V/kodla16k.log 2>&1
echo "$(z) KODLAMA_BITTI"
echo HAT_BITTI
