#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# sunum_modeli v2: değişen betikleri + v1 sonuçlarını repoya ekler, veri paketini özel ön sürüm sunum-v2'ye yükler (Z240).
# Kullanım: bash ~/odak/sunum_modeli/yukle_v2.sh
set -euo pipefail
H=$HOME/odak; S=$H/sunum_modeli; R=$H/ozgur-yz; REPO=ooguz/ozgur-yapay-zeka; TAG=sunum-v2
cd $S/yukleme_v2
sha256sum -c SHA256SUMS.paket
cd $R
git pull --ff-only
mkdir -p sunum_modeli/sonuc_v1
for f in BENIOKU.md veri_uret.py defter_uret.py sunum_sft_colab_v2.ipynb test_v2.jsonl paket_ozet.json yukle_v2.sh; do
  cp $S/$f sunum_modeli/$f
done
cp $S/sonuc_v1/ozet.json $S/sonuc_v1/olcum_sunum.json $S/sonuc_v1/olcum_temel20.json $S/sonuc_v1/ornek.pdf sunum_modeli/sonuc_v1/
git add sunum_modeli
git commit -m "sunum_modeli v2: başlıksız bölümler, karma slaytlar, hizalı tablolar, teknik varyantlar; test_v2; v1 sonuçları" || true
git push
echo "COMMIT $(git rev-parse HEAD)"
cd $S/yukleme_v2
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Sunum modeli SFT verisi v2 (ana hat -> Beamer, ön sürüm)" \
    --notes "39.783 eğitim + 776 doğrulama örneği, 29,7M token, kod modelinin 32k BPE'siyle. Vikipedi/Vikikitap/Wikibooks (CC BY-SA 4.0); YZ yazımı metin yok. v1'den farklar ve ayrıntı: KAYNAK.md (paketin içinde). Doğrulama: SHA256SUMS."
fi
gh release upload $TAG sunum-v2.tar.gz SHA256SUMS -R $REPO --clobber
gh api "repos/$REPO/releases/tags/$TAG" --jq '.assets[] | "\(.name) \(.size) \(.state)"'
echo YUKLEME_BITTI
