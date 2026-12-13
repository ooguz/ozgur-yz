#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# v2 kodlanmış verisini GitHub ön sürümüne (veri-v2) parçalar hâlinde yükler. Biten aşama işaret bırakır; yükleme ek bazında sürer.
set -euo pipefail
export OMP_NUM_THREADS=2
H=$HOME/odak/veri_v2_hazir; R=$HOME/odak/ozgur-yz; Y=$HOME/odak/veri_v2_yukleme; REPO=ooguz/ozgur-yz; TAG=veri-v2
ION="ionice -c3 nice -n 19"
mkdir -p $Y; cd $Y
z() { date '+%F %T'; }
V=(veri_bpe/manifest.json veri_bpe/train.bin veri_bpe/train.bin.bilgi.json veri_bpe/val.bin veri_bpe/val.bin.bilgi.json
   veri_bpe/val_en.bin veri_bpe/val_en.bin.bilgi.json veri_bpe/val_es.bin veri_bpe/val_es.bin.bilgi.json
   veri_bpe/val_pl.bin veri_bpe/val_pl.bin.bilgi.json veri_bpe/val_tr.bin veri_bpe/val_tr.bin.bilgi.json)
D=(bpe16k_v2/bpe.json bpe16k_v2/merges.txt veri_seti/v2_veri.json $(cd $R && ls sonuclar/v2_pencereler/* | sort))
TAROPT=(--sort=name --mtime=2026-10-26T00:00:00Z --owner=0 --group=0 --numeric-owner --format=gnu --transform 's,^,veri-v2/,')

if [ ! -f ozet.tamam ]; then
  echo "$(z) özgün dosyaların sha256'sı"
  : > SHA256SUMS.orijinal
  for f in "${V[@]}"; do (cd $H && $ION sha256sum "$f") | sed 's,  ,  veri-v2/,' >> SHA256SUMS.orijinal; done
  for f in "${D[@]}"; do (cd $R && $ION sha256sum "$f") | sed 's,  ,  veri-v2/,' >> SHA256SUMS.orijinal; done
  touch ozet.tamam
fi
if [ ! -f parca.tamam ]; then
  echo "$(z) tar | zstd -6 -T2 | split -b 1900M"; rm -f veri-v2.tar.zst.part-* tam.sha256
  $ION tar -c "${TAROPT[@]}" -C $H "${V[@]}" -C $R "${D[@]}" \
    | $ION zstd -6 -T2 -q -c | tee >(sha256sum | cut -d' ' -f1 > tam.sha256) \
    | $ION split -b 1900M -d -a 2 - veri-v2.tar.zst.part-
  sleep 2; [ -s tam.sha256 ]
  { cat SHA256SUMS.orijinal; $ION sha256sum veri-v2.tar.zst.part-*; } > SHA256SUMS
  echo "$(cat tam.sha256)  (birleşik veri-v2.tar.zst, cat veri-v2.tar.zst.part-* çıktısı)" > TAM_SHA256.txt
  touch parca.tamam; echo "$(z) parçalar hazır: $(ls veri-v2.tar.zst.part-* | wc -l)"
fi
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "v2 verisi (BPE 16k kodlanmış, ön sürüm)" \
    --notes "v2 eğitim verisi: BPE 16k ile kodlanmış train/val (uint16), bpe16k_v2/, veri_seti/v2_veri.json, sonuclar/v2_pencereler/. tar | zstd -6 | split -b 1900M. Doğrulama: SHA256SUMS (parçalar ve açıldıktan sonra özgün dosyalar). Birleştir: cat veri-v2.tar.zst.part-* | zstd -dc | tar -x"
  echo "$(z) ön sürüm açıldı"
fi
uzak() { gh api "repos/$REPO/releases/tags/$TAG" --jq ".assets[] | select(.name==\"$1\") | \"\(.id) \(.size) \(.state)\""; }
for f in veri-v2.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  yerel=$(stat -c %s "$f"); read -r id boy durum <<< "$(uzak "$f")" || true
  if [ -n "${id:-}" ] && [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "$(z) $f zaten yüklü ($boy)"; continue; fi
  [ -n "${id:-}" ] && gh api -X DELETE "repos/$REPO/releases/assets/$id" && echo "$(z) $f eksik/hatalı ek silindi"
  echo "$(z) $f yükleniyor ($yerel bayt)"; $ION gh release upload $TAG "$f" -R $REPO
  id=; boy=; durum=
done
hata=0
for f in veri-v2.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  read -r id boy durum <<< "$(uzak "$f")" || true; yerel=$(stat -c %s "$f")
  if [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "KONTROL $f $boy TAMAM"; else echo "KONTROL $f yerel=$yerel uzak=$boy $durum HATA"; hata=1; fi
done
[ $hata = 0 ] && echo YUKLEME_BITTI
exit $hata
