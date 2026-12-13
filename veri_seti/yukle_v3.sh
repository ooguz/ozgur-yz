#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v3 (Türkçe x6) kodlanmış verisini GitHub ön sürümüne (veri-v3) parçalar hâlinde yükler. Biten aşama işaret bırakır; yükleme ek bazında sürer.
set -euo pipefail
export OMP_NUM_THREADS=2
H=$HOME/odak/veri_v3_hazir_tr6; R=$HOME/odak/ozgur-yz; Y=$HOME/odak/veri_v3_yukleme; REPO=ooguz/ozgur-yz; TAG=veri-v3
ION="ionice -c3 nice -n 19"
mkdir -p $Y; cd $Y
z() { date '+%F %T'; }
V=($(cd $H && ls veri_bpe/* | sort))
D=(bpe16k_v3_tr6/bpe.json bpe16k_v3_tr6/merges.txt veri_seti/v3_hazirla.py veri_seti/hat_v3.sh $(cd $R && find sonuclar/v3_veri_tr6 -maxdepth 1 -type f | sort))
TAROPT=(--sort=name --mtime=2026-10-26T00:00:00Z --owner=0 --group=0 --numeric-owner --format=gnu --transform 's,^,veri-v3/,')

if [ ! -f ozet.tamam ]; then
  echo "$(z) özgün dosyaların sha256'sı"
  : > SHA256SUMS.orijinal
  for f in "${V[@]}"; do (cd $H && $ION sha256sum "$f") | sed 's,  ,  veri-v3/,' >> SHA256SUMS.orijinal; done
  for f in "${D[@]}"; do (cd $R && $ION sha256sum "$f") | sed 's,  ,  veri-v3/,' >> SHA256SUMS.orijinal; done
  touch ozet.tamam
fi
if [ ! -f parca.tamam ]; then
  echo "$(z) tar | zstd -6 -T2 | split -b 1900M"; rm -f veri-v3.tar.zst.part-* tam.sha256
  $ION tar -c "${TAROPT[@]}" -C $H "${V[@]}" -C $R "${D[@]}" \
    | $ION zstd -6 -T2 -q -c | tee >(sha256sum | cut -d' ' -f1 > tam.sha256) \
    | $ION split -b 1900M -d -a 2 - veri-v3.tar.zst.part-
  sleep 2; [ -s tam.sha256 ]
  { cat SHA256SUMS.orijinal; $ION sha256sum veri-v3.tar.zst.part-*; } > SHA256SUMS
  echo "$(cat tam.sha256)  (birleşik veri-v3.tar.zst, cat veri-v3.tar.zst.part-* çıktısı)" > TAM_SHA256.txt
  touch parca.tamam; echo "$(z) parçalar hazır: $(ls veri-v3.tar.zst.part-* | wc -l)"
fi
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "v3 verisi (Türkçe x6, BPE 16k kodlanmış, ön sürüm)" \
    --notes "v3 eğitim verisi (Türkçe x6): BPE 16k ile kodlanmış train/val (uint16) ve sabit pencereler (veri_bpe/), bpe16k_v3_tr6/, veri_seti/v3_hazirla.py, hat_v3.sh, sonuclar/v3_veri_tr6/ özetleri. tar | zstd -6 | split -b 1900M. Doğrulama: SHA256SUMS (parçalar ve açıldıktan sonra özgün dosyalar). Birleştir: cat veri-v3.tar.zst.part-* | zstd -dc | tar -x"
  echo "$(z) ön sürüm açıldı"
fi
uzak() { gh api "repos/$REPO/releases/tags/$TAG" --jq ".assets[] | select(.name==\"$1\") | \"\(.id) \(.size) \(.state)\""; }
for f in veri-v3.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  yerel=$(stat -c %s "$f"); read -r id boy durum <<< "$(uzak "$f")" || true
  if [ -n "${id:-}" ] && [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "$(z) $f zaten yüklü ($boy)"; continue; fi
  [ -n "${id:-}" ] && gh api -X DELETE "repos/$REPO/releases/assets/$id" && echo "$(z) $f eksik/hatalı ek silindi"
  echo "$(z) $f yükleniyor ($yerel bayt)"; $ION gh release upload $TAG "$f" -R $REPO
  id=; boy=; durum=
done
hata=0
for f in veri-v3.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  read -r id boy durum <<< "$(uzak "$f")" || true; yerel=$(stat -c %s "$f")
  if [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "KONTROL $f $boy TAMAM"; else echo "KONTROL $f yerel=$yerel uzak=$boy $durum HATA"; hata=1; fi
done
[ $hata = 0 ] && echo YUKLEME_BITTI
exit $hata
