#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Aynı eğitimi iki kez çalıştırır ve ağırlık özetlerini karşılaştırır.
set -e
ADIM=${1:-200}
python3 egit.py --config config.json --veri veri --cikti /tmp/kosu_a --steps "$ADIM"
python3 egit.py --config config.json --veri veri --cikti /tmp/kosu_b --steps "$ADIM"
A=$(python3 -c "import json;print(json.load(open('/tmp/kosu_a/rapor.json'))['agirlik_sha256'])")
B=$(python3 -c "import json;print(json.load(open('/tmp/kosu_b/rapor.json'))['agirlik_sha256'])")
if [ "$A" = "$B" ]; then echo "TEKRARLANABİLİR: $A"; else echo "FARKLI: $A != $B"; exit 1; fi
