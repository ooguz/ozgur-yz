#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# spark/v2/indir_v2.sh'nin macOS uyarlaması (sha256sum yerine shasum -a 256). Parça başına: indir, doğrula, açıcıya akıt, sil.
set -euo pipefail
H=/Users/ooguz/odak/veri_v2
R=ooguz/ozgur-yz; T=veri-v2
cd "$H"
gh release download "$T" -R "$R" -p SHA256SUMS -p TAM_SHA256.txt --clobber
rm -f akis.fifo; mkfifo akis.fifo
( zstd -dc < akis.fifo | tar -x ) & AC=$!
exec 3> akis.fifo
for i in 00 01 02 03 04 05 06; do
  p=veri-v2.tar.zst.part-$i
  echo "$(date -u +%FT%TZ) $p"
  gh release download "$T" -R "$R" -p "$p" --clobber
  grep -E "[[:space:]](\./)?$p\$" SHA256SUMS | shasum -a 256 -c -
  cat "$p" >&3
  rm -f "$p"
done
exec 3>&-
wait "$AC"
rm -f akis.fifo
grep "veri-v2/" SHA256SUMS | shasum -a 256 -c -
echo "TAMAM $(date -u +%FT%TZ)"
