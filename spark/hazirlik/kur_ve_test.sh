#!/usr/bin/env bash
# DGX Spark: ortam + v0 verisi + Spark içi tekrar testi (2 x 100 adım).
# Kullanım: cd /workspace/odak && nohup bash kur_ve_test.sh > kur_ve_test.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")"
export PIP_CONFIG_FILE=/dev/null PIP_EXTRA_INDEX_URL=  # /etc/pip.conf içindeki çözülemeyen NGC indeksini atla
PIPX="--isolated --timeout 120 --retries 10 --index-url"
if ! venv/bin/python -c "import torch" 2>/dev/null; then
  [ -x venv/bin/python ] || python3 -m venv venv
  venv/bin/pip install $PIPX https://download.pytorch.org/whl/cu130 torch==2.14.1
  venv/bin/pip install $PIPX https://pypi.org/simple numpy==2.5.3
fi
venv/bin/pip freeze --isolated > requirements.lock
PY=venv/bin/python
$PY -c "import torch;print('torch',torch.__version__,'cuda',torch.version.cuda,torch.cuda.get_device_name(0))"
# v0 verisi: Z240 ile aynı döküm (trwiki 20251229), aynı hazırlama
[ -f veri/manifest.json ] || {
  $PY vikipedi_indir.py --tarih 20251229 --cikti ham
  $PY veri_hazirla.py --cikti veri ham/trwiki.txt
}
echo "beklenen döküm  1a109a5c7c0a6d94107c3e39795c2d57e7857ec2237dd3ee0fc29c16f32b9dae"; grep sha256 ham/kaynak.json
echo "beklenen train a6cf457f…4125872 (1430724096 B), val 71ac6bb8…f1bace3 (15399298 B)"; cat veri/manifest.json
# Spark içi tekrar testi
for k in a b; do $PY egit_gpu.py --config config.json --veri veri --cikti kosu_100_$k --steps 100; done
A=$($PY -c "import json;print(json.load(open('kosu_100_a/rapor.json'))['agirlik_sha256'])")
B=$($PY -c "import json;print(json.load(open('kosu_100_b/rapor.json'))['agirlik_sha256'])")
[ "$A" = "$B" ] && echo "TEKRARLANABİLİR: $A" || echo "FARKLI: $A != $B"
