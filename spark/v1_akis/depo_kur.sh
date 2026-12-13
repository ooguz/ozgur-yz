#!/usr/bin/env bash
# v1depo/'yu gizli depodan (gh ile) dosya başına doğru commit'ten kurar ve SHA256SUMS ile doğrular.
set -euo pipefail
cd /workspace/odak
[ -d ozgur-yapay-zeka/.git ] || gh repo clone ooguz/ozgur-yapay-zeka ozgur-yapay-zeka
git -C ozgur-yapay-zeka fetch -q origin
mkdir -p v1depo
while read c p; do
  mkdir -p "v1depo/$(dirname "$p")"; git -C ozgur-yapay-zeka show "$c:$p" > "v1depo/$p"
done <<'LISTE'
4552e32 veri_seti/kaynaklar_v1.json
f632d87 sonuclar/v1_kaynak_manifest.json
0fecee1 veri_seti/indir.py
ef895e0 veri_seti/cirrus_metin.py
ef895e0 veri_seti/tekillestir.py
4552e32 veri_seti/hazirla_v1.py
87a8837 tokenizer/bpe.py
87a8837 tokenizer/README.md
d0a364e bpe16k_v1/bpe.json
d0a364e bpe16k_v1/merges.txt
510d19f sonuclar/m1/v1_veri/hat_m1.sh
4552e32 veri_seti/hat_v1.sh
d0a364e veri_seti/hat_bpe16k.sh
130f89b egit.py
9a33300 config_v1.json
53766f0 requirements.txt
53766f0 requirements.lock
97692dd sonuclar/makale_kosulari/sabit_dogrulama.py
LISTE
cp v1_akis/SHA256SUMS v1depo/SHA256SUMS
grep -v '^#' v1depo/SHA256SUMS | (cd v1depo && sha256sum -c)
echo DEPO_TAMAM
