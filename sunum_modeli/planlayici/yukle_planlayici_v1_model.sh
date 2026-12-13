#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Planlayıcı v1 ağırlığını özel ön sürüm planlayici-v1'e yükler; zincir ve planlayıcı betiklerini repoya ekler (Z240).
# Kullanım: bash ~/odak/sunum_modeli/planlayici/yukle_planlayici_v1_model.sh
set -euo pipefail
H=$HOME/odak; S=$H/sunum_modeli; P=$S/planlayici; Z=$S/zincir; R=$H/ozgur-yz; REPO=ooguz/ozgur-yapay-zeka; TAG=planlayici-v1
AG=$P/planlayici_agirlik.pt
echo "05ee4bf4" | grep -q "^$(sha256sum $AG | cut -c1-8)$" || { echo "AGIRLIK SHA BEKLENEN DEGIL"; sha256sum $AG; exit 1; }

cd $R
git pull --ff-only
mkdir -p sunum_modeli/planlayici/sonuc_v1 sunum_modeli/zincir/ornek_yerel sunum_modeli/zincir/ornek_qwen sunum_modeli/zincir/deneme_2026-12-04
kopyala() { [ -e "$1" ] && cp "$1" "$2" || echo "YOK: $1"; }
for f in BENIOKU.md planlayici_veri.py planlayici_olc.py planlayici_kodla.py planlayici_uret.py colab_planlayici.py \
         config_planlayici.json planlayici_colab.ipynb karsilastir_qwen.py yukle_planlayici.sh yukle_planlayici_v1_model.sh; do
  kopyala $P/$f sunum_modeli/planlayici/
done
for f in OZET.md ornekler.md qwen_karsilastirma.md rapor.json sonuc.json tahmin_test.jsonl; do kopyala $P/sonuc_v1/$f sunum_modeli/planlayici/sonuc_v1/; done
for f in istekten_sunum.py BENIOKU.md ornek_metin.txt istek_ornek.txt teshis_qwen.py anahattan_sunum.py; do kopyala $Z/$f sunum_modeli/zincir/; done
for f in anahat.py sunum_ollama.py; do [ -e sunum_modeli/$f ] || kopyala $S/$f sunum_modeli/; done
for f in KAYIT.md ornek_metin.txt plan.md anahat.md sunum.tex sunum.pdf; do kopyala $Z/ornek_yerel/$f sunum_modeli/zincir/ornek_yerel/; done
for f in anahat.md sunum.tex sunum.pdf; do kopyala $Z/ornek_qwen/$f sunum_modeli/zincir/ornek_qwen/; done
D=$Z/deneme_2026-12-04
for f in KAYIT.md NOTLAR.md istekler.json calistir.sh karsilastirma.txt tum_sunumlar.pdf $(cd $D && ls *.txt); do kopyala $D/$f sunum_modeli/zincir/deneme_2026-12-04/; done
for d in $D/cikti/*_a; do n=$(basename $d _a); mkdir -p sunum_modeli/zincir/deneme_2026-12-04/cikti/$n
  for f in plan.md anahat.md sunum.tex kayit.json calisma.log; do kopyala $d/$f sunum_modeli/zincir/deneme_2026-12-04/cikti/$n/; done; done
( cd $P && sha256sum planlayici_agirlik.pt config_planlayici.json > $R/sunum_modeli/planlayici/SHA256SUMS.model )
git add sunum_modeli
git status --short | head -80
git commit -m "sunum_modeli: kendi planlayıcımız zincirde (istek + metin -> ana hat -> Beamer), bölüm onarımı, deneme seti, Qwen karşılaştırması" || true
git push
echo "COMMIT $(git rev-parse HEAD)"

cd $P
sha256sum planlayici_agirlik.pt config_planlayici.json > SHA256SUMS.model
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Planlayıcı v1 (istek + metin -> sunum ana hattı, ön sürüm)" \
    --notes "v3 218M (qk_norm) üzerine planlayıcı SFT'si (planlayici-veri-v1, Colab L4, 2 dönem, 4.272 adım, LR 5e-5 -> 5e-6). Test 398: ayrışır %100, kaynakta %98,6, slayt %98,0, F1 91,2, birebir %46,0. 50 örnekte Qwen3 8B'den her ölçütte iyi. Lisans: ağırlık CC BY-SA 4.0, kod GPL-3.0-or-later. Kullanım: sunum_modeli/zincir/istekten_sunum.py --planlayici yerel. Doğrulama: SHA256SUMS.model."
fi
gh release upload $TAG planlayici_agirlik.pt config_planlayici.json SHA256SUMS.model -R $REPO --clobber
gh api "repos/$REPO/releases/tags/$TAG" --jq '.assets[] | "\(.name) \(.size) \(.state)"'
echo YUKLEME_BITTI
