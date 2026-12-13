#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Planlayıcı: betikleri + Colab defterini repoya ekler, veri paketini özel ön sürüm planlayici-veri-v1'e yükler (Z240).
# Kullanım: bash ~/odak/sunum_modeli/planlayici/yukle_planlayici.sh
set -euo pipefail
H=$HOME/odak; P=$H/sunum_modeli/planlayici; R=$H/ozgur-yz; REPO=ooguz/ozgur-yapay-zeka; TAG=planlayici-veri-v1
cd $P/paket
sha256sum -c SHA256SUMS
cd $R
git pull --ff-only
mkdir -p sunum_modeli/planlayici
for f in BENIOKU.md planlayici_veri.py planlayici_olc.py planlayici_kodla.py planlayici_uret.py colab_planlayici.py \
         config_planlayici.json planlayici_colab.ipynb yukle_planlayici.sh; do
  cp $P/$f sunum_modeli/planlayici/$f
done
cp $P/paket/SHA256SUMS sunum_modeli/planlayici/SHA256SUMS.paket
git add sunum_modeli/planlayici
git commit -m "sunum_modeli/planlayici: istek + metin -> ana hat SFT verisi (trwiki, çıkarımsal), v3 218M Colab eğitimi" || true
git push
echo "COMMIT $(git rev-parse HEAD)"
cd $P/paket
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Planlayıcı SFT verisi v1 (istek + metin -> sunum ana hattı, ön sürüm)" \
    --notes "trwiki 20251229 (CC BY-SA 4.0) maddelerinden çıkarımsal örnekler: eğitim 34.197 / doğrulama 227 / test 398 (eğitimde 8'i 2048 tokenı aştığı için atılır). v3 16k BPE (merges e9ddd10d…) ile kodlu .bin'ler, ham jsonl'ler ve BPE paketin içinde. YZ yazımı metin yok. Ayrıntı: BENIOKU.md (paketin içinde). Doğrulama: SHA256SUMS."
fi
gh release upload $TAG planlayici-veri-v1.tar.gz SHA256SUMS -R $REPO --clobber
gh api "repos/$REPO/releases/tags/$TAG" --jq '.assets[] | "\(.name) \(.size) \(.state)"'
echo YUKLEME_BITTI
