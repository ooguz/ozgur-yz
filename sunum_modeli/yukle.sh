#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# sunum_modeli/ betiklerini repoya ekler ve veri paketini özel ön sürüm sunum-v1'e yükler (Z240'ta, gh oturumuyla).
# Kullanım: bash ~/odak/sunum_modeli/yukle.sh
set -euo pipefail
H=$HOME/odak; S=$H/sunum_modeli; R=$H/ozgur-yz; REPO=ooguz/ozgur-yapay-zeka; TAG=sunum-v1
cd $S/yukleme
sha256sum -c SHA256SUMS.paket
# 1) betikler -> repo (kod_model.py, bpe_kod.py, gguf_qwen3.py kopyaları eklenmez: asılları kod_ana/ altında)
cd $R
git pull --ff-only
mkdir -p sunum_modeli
for f in BENIOKU.md anahat.py viki.py veri_uret.py sft_kodla.py egit_sft_kod.py sunum_uret.py derle_denetle.py beamer_oku.py \
         tara_beamer.py cikar_parca.py birlestir.py config_sunum_sft.json test_v1.jsonl ornek.md defter_uret.py \
         paket_ozet.json sunum_sft_colab.ipynb yukle.sh; do
  cp $S/$f sunum_modeli/$f
done
git add sunum_modeli
git commit -m "sunum_modeli: ana hat -> Beamer ince ayarı (veri üretici, SFT, ölçüm, Colab defteri)" || true
git push
echo "COMMIT $(git rev-parse HEAD)"
# 2) veri paketi -> özel ön sürüm
cd $S/yukleme
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Sunum modeli SFT verisi (ana hat -> Beamer, ön sürüm)" \
    --notes "31.174 eğitim + 603 doğrulama örneği, 22,8M token, kod modelinin 32k BPE'siyle. Vikipedi/Vikikitap/Wikibooks (CC BY-SA 4.0); YZ yazımı metin yok. Ayrıntı: KAYNAK.md (paketin içinde). Doğrulama: SHA256SUMS."
fi
gh release upload $TAG sunum-v1.tar.gz SHA256SUMS -R $REPO --clobber
gh api "repos/$REPO/releases/tags/$TAG" --jq '.assets[] | "\(.name) \(.size) \(.state)"'
echo YUKLEME_BITTI
