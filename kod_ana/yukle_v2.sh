#!/bin/bash
# kod-v2 verisini (~/odak/kod_v2_veri) GitHub ön sürümüne (kod-v2) belirlenimci tar.zst parçaları hâlinde yükler.
# kod_ana/yukle.sh (kod-v1) uyarlaması. Her yüklenen parça GitHub'dan geri indirilip (diske yazmadan) sha256'sı denetlenir.
set -euo pipefail
export OMP_NUM_THREADS=2
H=$HOME/odak; R=$HOME/odak/ozgur-yz; Y=$HOME/odak/kod_v2_yukleme; REPO=ooguz/ozgur-yz; TAG=kod-v2
ION="ionice -c3 nice -n 19"
mkdir -p $Y; cd $Y
z() { date '+%F %T'; }
V=(kod_v2_veri/train.bin $(cd $H && ls kod_v2_veri/val_*.bin | sort) kod_v2_veri/manifest.json kod_v2_veri/SHA256SUMS)
D=(kod_ana/egit/config_kod_v2_235m.json)
TAROPT=(--sort=name --mtime=2026-12-06T00:00:00Z --owner=0 --group=0 --numeric-owner --format=gnu --transform 's,^[^/]*/\(.*/\)\?,kod-v2/,')
bos=$(df -BG --output=avail $Y | tail -1 | tr -dc 0-9); [ -f parca.tamam ] || [ "$bos" -ge 62 ] || { echo "$(z) boş $bos GB, 50 GB sınırı için yetmez"; exit 75; }
if [ ! -f ozet.tamam ]; then
  : > SHA256SUMS.orijinal
  for f in "${V[@]}"; do (cd $H && $ION sha256sum "$f") | sed 's,  kod_v2_veri/,  kod-v2/,' >> SHA256SUMS.orijinal; done
  for f in "${D[@]}"; do (cd $R && $ION sha256sum "$f") | sed 's,  kod_ana/egit/,  kod-v2/,' >> SHA256SUMS.orijinal; done
  touch ozet.tamam
fi
if [ ! -f parca.tamam ]; then
  echo "$(z) tar | zstd -6 -T2 | split -b 1900M"; rm -f kod-v2.tar.zst.part-* tam.sha256
  $ION tar -c "${TAROPT[@]}" -C $H "${V[@]}" -C $R "${D[@]}" \
    | $ION zstd -6 -T2 -q -c | tee >(sha256sum | cut -d' ' -f1 > tam.sha256) \
    | $ION split -b 1900M -d -a 2 - kod-v2.tar.zst.part-
  sleep 2; [ -s tam.sha256 ]
  { cat SHA256SUMS.orijinal; $ION sha256sum kod-v2.tar.zst.part-*; } > SHA256SUMS
  echo "$(cat tam.sha256)  (birleşik kod-v2.tar.zst)" > TAM_SHA256.txt
  touch parca.tamam; echo "$(z) parçalar hazır: $(ls kod-v2.tar.zst.part-* | wc -l)"
fi
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "kod-v2 verisi (235M kod modeli, 9,96 milyar token, BPE 32k, ön sürüm)" \
    --notes "kod-v2 eğitim verisi: 9.962.094.022 token (v4 paketleri %60,15, Debian izinli %19,89, en %11,21, tr+paralel %5,69, AFP/mathlib4/Metamath ×2 %3,06), kod-v1 BPE 32k (merges 61406c44…). train.bin sha256 0a7c4a8c…daffd2; manifest.json f14d04e2…; val_debian/kod/tr/en kod-v1 ile bayt bayt aynı, yeni val_rust/python/ts/php. config_kod_v2_235m.json (76.294 adım). Betik ve özet: kod_ana/veri/kod_v2.py, sonuclar/kod_v2_veri/ozet.md. Doğrulama: SHA256SUMS, TAM_SHA256.txt. Birleştir: cat kod-v2.tar.zst.part-* | zstd -dc | tar -x"
fi
uzak() { gh api "repos/$REPO/releases/tags/$TAG" --jq ".assets[] | select(.name==\"$1\") | \"\(.id) \(.size) \(.state)\""; }
for f in kod-v2.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  yerel=$(stat -c %s "$f"); read -r id boy durum <<< "$(uzak "$f")" || true
  if [ -n "${id:-}" ] && [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "$(z) $f zaten yüklü"; id=; boy=; durum=; continue; fi
  [ -n "${id:-}" ] && gh api -X DELETE "repos/$REPO/releases/assets/$id"
  echo "$(z) $f yükleniyor ($yerel bayt)"; $ION gh release upload $TAG "$f" -R $REPO
  id=; boy=; durum=
done
# Geri indirme doğrulaması: her varlık GitHub'dan indirilir, sha256 yerel dosyanınkiyle karşılaştırılır (diske yazılmaz).
hata=0; : > geri_indirme.tsv
for f in kod-v2.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  y=$(sha256sum "$f" | cut -d' ' -f1)
  g=$(gh release download $TAG -R $REPO -p "$f" -O - | $ION sha256sum | cut -d' ' -f1)
  if [ "$y" = "$g" ]; then s=TAMAM; else s=HATA; hata=1; fi
  printf '%s\t%s\t%s\t%s\n' "$f" "$(stat -c %s "$f")" "$g" "$s" | tee -a geri_indirme.tsv
done
[ $hata = 0 ] && echo YUKLEME_BITTI
exit $hata
