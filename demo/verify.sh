#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Verify it yourself: train a 7.4M-parameter model on a fixed 10M-token slice of the v1 data, twice, and compare
# the weight digests with each other and with the reference.
#   sh demo/verify.sh            (from the repository root; needs python3.12, ~15-40 min on a laptop CPU)
# Same digest twice on your machine  -> training is deterministic on your platform.
# Same digest as REF_X86 below       -> bit-identical to our reference machine (expected on x86_64 Linux with the
#                                       locked wheels; other CPUs/BLAS may differ in the last bits, then the loss
#                                       should still be within ~1% of REF_LOSS).
set -e
REF_X86=d848e672da047c4cc8b28adf9e8d8434264d84924bb04613ed319db2f113ad3b
REF_LOSS=5.098634958267212
TRAIN_SHA=0fef604d5d6abeeea083cecebe19681febb6cc73920422839c96c0b15afae2e1
VAL_SHA=4a8e80d041d67d69bee8ce14aa37bce97396473c96882bb0233e4cfe86085f20
URL=https://github.com/ooguz/ozgur-yz/releases/download/demo-mini
D=demo/veri; mkdir -p $D
for f in train.bin val.bin manifest.json; do
  [ -f $D/$f ] && continue
  if ! curl -fL --retry 3 -o $D/$f.part $URL/$f; then
    rm -f $D/$f.part
    echo "download failed: $URL/$f" >&2
    echo "  (if the repository is not public yet: gh release download demo-mini -R ooguz/ozgur-yz -D $D)" >&2
    exit 5
  fi
  mv $D/$f.part $D/$f
done
if command -v sha256sum >/dev/null; then SUM="sha256sum"; else SUM="shasum -a 256"; fi  # macOS: shasum
echo "$TRAIN_SHA  $D/train.bin" | $SUM -c -
echo "$VAL_SHA  $D/val.bin" | $SUM -c -
if [ ! -d demo/.venv ]; then
  python3.12 -m venv demo/.venv
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) L=requirements.lock; X="--index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple" ;;
    Darwin-arm64) L=requirements-macos-arm64.lock; X="" ;;
    *) echo "no lock file for this platform; installing torch==2.14.1 numpy==2.5.3 without hashes"; L=""; X="" ;;
  esac
  if [ -n "$L" ]; then demo/.venv/bin/pip install --require-hashes --no-deps -r $L $X
  else demo/.venv/bin/pip install torch==2.14.1 numpy==2.5.3; fi
fi
for r in 1 2; do
  demo/.venv/bin/python egit.py --config demo/config_demo.json --veri $D --cikti demo/run$r
done
demo/.venv/bin/python - <<PY
import json, platform
a, b = (json.load(open(f"demo/run{i}/rapor.json")) for i in (1, 2))
print("run 1:", a["agirlik_sha256"]); print("run 2:", b["agirlik_sha256"]); print("reference (x86_64):", "$REF_X86")
print("deterministic on this machine:", a["agirlik_sha256"] == b["agirlik_sha256"])
ayni = a["agirlik_sha256"] == "$REF_X86"
if ayni or platform.machine() in ("x86_64", "AMD64"):
    print("bit-identical to reference:   ", ayni)
else:
    print("bit-identical to reference:   ", ayni, f"(expected on {platform.machine()}: different CPU/BLAS changes the last bits; check the loss below)")
fark = 100 * (a["son_dogrulama_kaybi"] / $REF_LOSS - 1)
print(f"val loss {a['son_dogrulama_kaybi']:.6f} vs reference {$REF_LOSS:.6f} ({fark:+.3f}%):", "OK (within 1%)" if abs(fark) <= 1 else "LARGE DIFFERENCE (more than 1%)")
PY
