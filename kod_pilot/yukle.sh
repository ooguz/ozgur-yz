#!/bin/bash
# Kod pilotu verisini (~/odak/kod_pilot/veri) GitHub ön sürümüne (kod-pilot) parçalar hâlinde yükler. yukle_v3.sh'nin kopyası.
set -euo pipefail
export OMP_NUM_THREADS=2
H=$HOME/odak/kod_pilot; R=$HOME/odak/ozgur-yz; Y=$HOME/odak/kod_pilot/yukleme; REPO=ooguz/ozgur-yapay-zeka; TAG=kod-pilot
ION="ionice -c3 nice -n 19"
mkdir -p $Y; cd $Y
z() { date '+%F %T'; }
V=($(cd $H && find veri -type f | sort))
D=(kod_pilot/veri_hazirla.py kod_pilot/yukle.sh veri_seti/v3_hazirla.py)
TAROPT=(--sort=name --mtime=2026-11-13T00:00:00Z --owner=0 --group=0 --numeric-owner --format=gnu --transform 's,^,kod-pilot/,')
if [ ! -f ozet.tamam ]; then
  : > SHA256SUMS.orijinal
  for f in "${V[@]}"; do (cd $H && $ION sha256sum "$f") | sed 's,  ,  kod-pilot/,' >> SHA256SUMS.orijinal; done
  for f in "${D[@]}"; do (cd $R && $ION sha256sum "$f") | sed 's,  ,  kod-pilot/,' >> SHA256SUMS.orijinal; done
  touch ozet.tamam
fi
if [ ! -f parca.tamam ]; then
  echo "$(z) tar | zstd -6 -T2 | split -b 1900M"; rm -f kod-pilot.tar.zst.part-* tam.sha256
  $ION tar -c "${TAROPT[@]}" -C $H "${V[@]}" -C $R "${D[@]}" \
    | $ION zstd -6 -T2 -q -c | tee >(sha256sum | cut -d' ' -f1 > tam.sha256) \
    | $ION split -b 1900M -d -a 2 - kod-pilot.tar.zst.part-
  sleep 2; [ -s tam.sha256 ]
  { cat SHA256SUMS.orijinal; $ION sha256sum kod-pilot.tar.zst.part-*; } > SHA256SUMS
  echo "$(cat tam.sha256)  (birleşik kod-pilot.tar.zst)" > TAM_SHA256.txt
  touch parca.tamam; echo "$(z) parçalar hazır: $(ls kod-pilot.tar.zst.part-* | wc -l)"
fi
if ! gh release view $TAG -R $REPO >/dev/null 2>&1; then
  gh release create $TAG -R $REPO --prerelease --target main --title "Kod modeli Colab pilotu verisi (BPE 16k, ön sürüm)" \
    --notes "~1 milyar token kod ağırlıklı karışım (kod ~%50, Türkçe, İngilizce; v3 x6 kaynakları ve val ayrımı), v3 x6 değerlendirme dosyaları ve BPE. FIM dosyada yok. Doğrulama: SHA256SUMS. Birleştir: cat kod-pilot.tar.zst.part-* | zstd -dc | tar -x"
fi
uzak() { gh api "repos/$REPO/releases/tags/$TAG" --jq ".assets[] | select(.name==\"$1\") | \"\(.id) \(.size) \(.state)\""; }
for f in kod-pilot.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  yerel=$(stat -c %s "$f"); read -r id boy durum <<< "$(uzak "$f")" || true
  if [ -n "${id:-}" ] && [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "$(z) $f zaten yüklü"; continue; fi
  [ -n "${id:-}" ] && gh api -X DELETE "repos/$REPO/releases/assets/$id"
  echo "$(z) $f yükleniyor ($yerel bayt)"; $ION gh release upload $TAG "$f" -R $REPO
  id=; boy=; durum=
done
hata=0
for f in kod-pilot.tar.zst.part-* SHA256SUMS TAM_SHA256.txt; do
  read -r id boy durum <<< "$(uzak "$f")" || true; yerel=$(stat -c %s "$f")
  if [ "$boy" = "$yerel" ] && [ "$durum" = uploaded ]; then echo "KONTROL $f TAMAM"; else echo "KONTROL $f HATA"; hata=1; fi
done
[ $hata = 0 ] && echo YUKLEME_BITTI
exit $hata
