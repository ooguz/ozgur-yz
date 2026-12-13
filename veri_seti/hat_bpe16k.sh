#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# BPE 16384: iki kez eğit, karşılaştır, dil bazında sıkıştırmayı ölç, tüm veriyi kodla. Kayıt: hat_bpe16k.log
set -e
P=/home/m3rcury/odak/.venv/bin/python; V=/home/m3rcury/odak/veri_v1
cd /home/m3rcury/odak/ozgur-yz
z() { date '+%F %T'; }
for r in 1 2; do
  $P tokenizer/bpe.py egit --girdi $V/veri/train.bin --cikti $V/bpe16k_$r --sozluk 16384 --orneklem 400 > $V/bpe16k_$r.log 2>&1
  echo "$(z) BPE16k eğitimi $r bitti: $($P -c "import json;print(json.load(open('$V/bpe16k_$r/bpe.json'))['merges_sha256'])")"
done
cmp $V/bpe16k_1/merges.txt $V/bpe16k_2/merges.txt && echo "$(z) MERGES_AYNI"
$P - <<PY
import sys; sys.path.insert(0, "tokenizer")
from bpe import BPE
tk = BPE("$V/bpe16k_1")
for dil in ("tr", "en"):
    veri = open(f"$V/veri/val_{dil}.bin", "rb").read()
    if dil == "en": veri = veri[:40_000_000]
    n = sum(len(tk.kodla(s)) for s in veri.decode("utf-8").splitlines(keepends=True))
    print(f"SIKISTIRMA {dil}: {len(veri)/n:.3f} bayt/token", flush=True)
PY
$P tokenizer/bpe.py kodla --bpe $V/bpe16k_1 --girdi $V/veri --cikti $V/veri_bpe16k > $V/kodla16k.log 2>&1
echo "$(z) kodlama bitti"
echo HAT_BITTI
