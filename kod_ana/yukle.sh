#!/bin/bash
# Ana kod modeli verisini (~/odak/kod_ana_veri) GitHub ön sürümüne (kod-v1) parçalar hâlinde yükler. kod_pilot/yukle.sh uyarlaması.
set -euo pipefail
export OMP_NUM_THREADS=2
H=$HOME/odak; R=$HOME/odak/ozgur-yz; Y=$HOME/odak/kod_ana_veri_yukleme; REPO=ooguz/ozgur-yz; TAG=kod-v1
ION="ionice -c3 nice -n 19"
mkdir -p $Y; cd $Y
z() { date '+%F %T'; }
V=($(cd $H && find kod_ana_veri -maxdepth 1 -type f ! -name bpe_orneklem.jsonl ! -name '*.tamam' | sort))
D=($(cd $R && git ls-files kod_ana | sort) veri_seti/v3_hazirla.py)
TAROPT=(--sort=name --mtime=2026-11-16T00:00:00Z --owner=0 --group=0 --numeric-owner --format=gnu --transform 's,^,kod-v1/,')
if [ ! -f ozet.tamam ]; then
  : > SHA256SUMS.orijinal
  for f in "${V[@]}"; do (cd $H && $ION sha256sum "$f") | sed 's,  ,  kod-v1/,' >> SHA256SUMS.orijinal; done
  for f in "${D[@]}"; do (cd $R && $ION sha256sum "$f") | sed 's,  ,  kod-v1/,' >> SHA256SUMS.orijinal; done
  touch ozet.tamam
fi
if [ ! -f parca.tamam ]; then
  echo "$(z) tar | zstd -6 -T2 | split -b 1900M"; rm -f kod-v1.tar.zst.part-* tam.sha256
  $ION tar -c "${TAROPT[@]}" -C $H "${V[@]}" -C $R "${D[@]}" \
    | $ION zstd -6 -T2 -q -c | tee >(sha256sum | cut -d' ' -f1 > tam.sha256) \
    | $ION split -b 1900M -d -a 2 - kod-v1.tar.zst.part-
  sleep 2; [ -s tam.sha256 ]
  { cat SHA256SUMS.orijinal; $ION sha256sum kod-v1.tar.zst.part-*; } > SHA256SUMS
  echo "$(cat tam.sha256)  (birleşik kod-v1.tar.zst)" > TAM_SHA256.txt
  touch parca.tamam; echo "$(z) parçalar hazır: $(ls kod-v1.tar.zst.part-* | wc -l)"
fi
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Ana kod modeli verisi (235M, 5,24 milyar token, BPE 32k, ön sürüm)" \
    --notes "Ana kod modeli eğitim verisi: 5.239.837.572 token (Debian izinli %51,3, en %30,6, tr %10,7, kod %6,0, belge %0,9, paralel %0,6), BPE 32k (merges 61406c44…), val dosyaları, say/oran/kodla özetleri, kod_ana/ betikleri. manifest.json 469be9f1…. Doğrulama: SHA256SUMS. Birleştir: cat kod-v1.tar.zst.part-* | zstd -dc | tar -x"
fi
uzak() { gh api "repos/$REPO/releases/tags/$TAG" --jq ".assets[] | select(.name==\"$1\") | \"\(.id) \(.size) \(.state)\""; }
for f in kod-v1.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  yerel=$(stat -c %s "$f"); read -r id boy durum <<< "$(uzak "$f")" || true
  if [ -n "${id:-}" ] && [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "$(z) $f zaten yüklü"; continue; fi
  [ -n "${id:-}" ] && gh api -X DELETE "repos/$REPO/releases/assets/$id"
  echo "$(z) $f yükleniyor ($yerel bayt)"; $ION gh release upload $TAG "$f" -R $REPO
  id=; boy=; durum=
done
hata=0
for f in kod-v1.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  read -r id boy durum <<< "$(uzak "$f")" || true; yerel=$(stat -c %s "$f")
  if [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "KONTROL $f TAMAM"; else echo "KONTROL $f HATA"; hata=1; fi
done
[ $hata = 0 ] && echo YUKLEME_BITTI
exit $hata
