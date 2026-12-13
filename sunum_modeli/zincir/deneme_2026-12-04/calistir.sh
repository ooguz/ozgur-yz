#!/usr/bin/env bash
# Deneme seti: her istek ×2, yerel planlayıcı + bölüm onarımı; sonra sha karşılaştırması.
# Kullanım: cd ~/odak/sunum_modeli/zincir/deneme_2026-12-04 && bash calistir.sh
set -u
PY=${PY:-$HOME/odak/.venv/bin/python3}
cd "$(dirname "$0")"
n=$(python3 -c 'import json;print(len(json.load(open("istekler.json"))))')
for i in $(seq 0 $((n-1))); do
  ad=$(python3 -c "import json;print(json.load(open('istekler.json'))[$i]['ad'])")
  istek=$(python3 -c "import json;print(json.load(open('istekler.json'))[$i]['istek'])")
  for k in a b; do
    echo "== $ad $k" >&2
    "$PY" ../istekten_sunum.py "$istek" --planlayici yerel --metin "$ad.txt" -o "cikti/${ad}_$k" --renk 4C2447 \
      2> "cikti_${ad}_$k.log" || echo "HATA $ad $k" >&2
    mkdir -p cikti; mv "cikti_${ad}_$k.log" "cikti/${ad}_$k/calisma.log" 2>/dev/null
  done
done
echo "== karşılaştırma" >&2
for i in $(seq 0 $((n-1))); do
  ad=$(python3 -c "import json;print(json.load(open('istekler.json'))[$i]['ad'])")
  for f in plan.md anahat.md sunum.tex; do
    a=$(sha256sum "cikti/${ad}_a/$f" 2>/dev/null | cut -c1-16); b=$(sha256sum "cikti/${ad}_b/$f" 2>/dev/null | cut -c1-16)
    [ -n "$a" ] && [ "$a" = "$b" ] && s=AYNI || s=FARKLI
    echo "$ad $f $a $b $s"
  done
done | tee karsilastirma.txt
