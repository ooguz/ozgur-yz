#!/bin/bash
# v2 verisini GitHub ön sürümünden (veri-v2) az diskle indirir ve açar.
# Her parça indirilir, sha256'sı doğrulanır, açıcıya akıtılır ve silinir; tepe disk ≈ 23,8 GB + 1 parça (≈1,9 GB).
# Yarıda kalırsa: klasörü (veri-v2/ dahil) silip baştan çalıştırın; tar akışı ortadan devam edemez.
set -euo pipefail
H=${1:-/workspace/odak/veri_v2_indir}
R=ooguz/ozgur-yz; T=veri-v2
mkdir -p "$H"; cd "$H"
gh release download "$T" -R "$R" -p SHA256SUMS -p TAM_SHA256.txt --clobber
rm -f akis.fifo; mkfifo akis.fifo
( zstd -dc < akis.fifo | tar -x ) & AC=$!
exec 3> akis.fifo
for i in 00 01 02 03 04 05 06; do
  p=veri-v2.tar.zst.part-$i
  gh release download "$T" -R "$R" -p "$p" --clobber
  grep -E "[[:space:]](\./)?$p\$" SHA256SUMS | sha256sum -c -
  cat "$p" >&3
  rm -f "$p"
done
exec 3>&-
wait "$AC"
rm -f akis.fifo
sha256sum -c --ignore-missing SHA256SUMS
echo "Tamam: veri $H/veri-v2/veri_bpe altında"
