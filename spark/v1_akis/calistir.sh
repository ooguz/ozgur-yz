#!/usr/bin/env bash
# Spark: akışlı v1 veri hattı + BPE yeniden üretim kanıtı. Kesilirse aynı komutla kaldığı kaynaktan sürer.
set -euo pipefail
cd /workspace/odak
PY=venv/bin/python
D=v1depo; V=veri_v1
grep -v '^#' $D/SHA256SUMS | (cd $D && sha256sum -c --quiet) && echo "depo dosyaları TAMAM"
df -h /workspace | tail -1
$PY -u v1_akis/akisli_hat.py --depo $D --veri $V --isci 16
if [ ! -f $V/bpe_kontrol/merges.txt ]; then
  echo "$(date -u +%FT%TZ) BPE örneklemden yeniden eğitiliyor"
  $PY -u $D/tokenizer/bpe.py egit --girdi $V/orneklem.bin --cikti $V/bpe_kontrol --sozluk 16384 --orneklem 400 > $V/bpe_kontrol.log 2>&1
fi
cmp $V/bpe_kontrol/merges.txt $D/bpe16k_v1/merges.txt && echo "$(date -u +%FT%TZ) MERGES_AYNI" || echo "$(date -u +%FT%TZ) MERGES_FARKLI"
echo TUM_HAT_BITTI
