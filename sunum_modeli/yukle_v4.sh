#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# sunum_modeli v4: değişen betikleri + v3 sonuçlarını repoya ekler, veri paketini özel ön sürüm sunum-v4'e yükler (Z240).
# Kullanım: bash ~/odak/sunum_modeli/yukle_v4.sh
set -euo pipefail
H=$HOME/odak; S=$H/sunum_modeli; R=$H/ozgur-yz; REPO=ooguz/ozgur-yapay-zeka; TAG=sunum-v4
cd $S/yukleme_v4
sha256sum -c SHA256SUMS.paket
cd $R
git pull --ff-only
mkdir -p sunum_modeli/sonuc_v3
for f in BENIOKU.md anahat.py sunum_uret.py defter_uret.py sunum_sft_colab_v4.ipynb test_v4.jsonl paket_ozet.json yukle_v4.sh; do
  cp $S/$f sunum_modeli/$f
done
cp $S/sonuc_v3/ozet.json $S/sonuc_v3/olcum_sunum.json $S/sonuc_v3/olcum_temel20.json $S/sonuc_v3/olcum_ozet.json \
   $S/sonuc_v3/ornek.pdf $S/sonuc_v3/ornek_a.tex sunum_modeli/sonuc_v3/
git add sunum_modeli
git commit -m "sunum_modeli v4: boşluklu tablo sütun tanımı, uzun sunumda içindekiler; test_v4; v3 sonuçları" || true
git push
echo "COMMIT $(git rev-parse HEAD)"
cd $S/yukleme_v4
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Sunum modeli SFT verisi v4 (ana hat -> Beamer, ön sürüm)" \
    --notes "39.748 eğitim + 788 doğrulama örneği, 30,0M token, kod modelinin 32k BPE'siyle. Vikipedi/Vikikitap/Wikibooks (CC BY-SA 4.0); YZ yazımı metin yok. v3'ten farklar ve ayrıntı: KAYNAK.md (paketin içinde). Doğrulama: SHA256SUMS."
fi
gh release upload $TAG sunum-v4.tar.gz SHA256SUMS -R $REPO --clobber
gh api "repos/$REPO/releases/tags/$TAG" --jq '.assets[] | "\(.name) \(.size) \(.state)"'
echo YUKLEME_BITTI
