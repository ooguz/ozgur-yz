#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Planlayıcı v2: betikleri + defteri + v2 veri özetini repoya ekler, veri paketini özel ön sürüm planlayici-veri-v2'ye yükler (Z240).
# Kullanım: bash ~/odak/sunum_modeli/planlayici/yukle_planlayici_v2.sh
set -euo pipefail
H=$HOME/odak; S=$H/sunum_modeli; P=$S/planlayici; R=$H/ozgur-yz; REPO=ooguz/ozgur-yapay-zeka; TAG=planlayici-veri-v2
cd $P/paket_v2 && sha256sum -c SHA256SUMS
cd $R
git pull --ff-only
mkdir -p sunum_modeli/planlayici/veri_v2 sunum_modeli/planlayici/sonuc_v1 sunum_modeli/zincir/ornek_qwen
for f in BENIOKU.md planlayici_veri.py colab_planlayici.py paketle.py planlayici_colab_v2.ipynb defter_yap_v2.py yukle_planlayici_v2.sh; do
  cp $P/$f sunum_modeli/planlayici/$f
done
for f in BENIOKU.md SHA256SUMS ozet.json; do cp $P/veri_v2/$f sunum_modeli/planlayici/veri_v2/$f; done
cp $P/paket_v2/SHA256SUMS sunum_modeli/planlayici/SHA256SUMS.paket_v2
for f in OZET.md qwen_karsilastirma.md; do [ -e $P/sonuc_v1/$f ] && cp $P/sonuc_v1/$f sunum_modeli/planlayici/sonuc_v1/; done
for f in anahat.md sunum.tex sunum.pdf; do [ -e $S/zincir/ornek_qwen/$f ] && cp $S/zincir/ornek_qwen/$f sunum_modeli/zincir/ornek_qwen/; done
git add sunum_modeli
git status --short | head -40
git commit -m "sunum_modeli/planlayici: veri v2 (uzun cümleler, tek maddeli tanım, tam N için devam slaytları, başlıksız not), Colab v2 defteri" || true
git push
echo "COMMIT $(git rev-parse HEAD)"
cd $P/paket_v2
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Planlayıcı SFT verisi v2 (ön sürüm)" \
    --notes "v1 ile aynı kaynak (trwiki 20251229, CC BY-SA 4.0) ve görev. v2: uzun cümleler madde olabilir (260 karakter), tek maddeli tanım kutusu, 'tam N slayt' için '(devam)' slaytları, başlıksız not kipi. Eğitim 30.414 / doğrulama 245 / test 435; v1 testi de pakette (veri/test_v1.jsonl). YZ yazımı metin yok. Ayrıntı: BENIOKU.md. Doğrulama: SHA256SUMS."
fi
gh release upload $TAG planlayici-veri-v2.tar.gz SHA256SUMS -R $REPO --clobber
gh api "repos/$REPO/releases/tags/$TAG" --jq '.assets[] | "\(.name) \(.size) \(.state)"'
echo YUKLEME_BITTI
