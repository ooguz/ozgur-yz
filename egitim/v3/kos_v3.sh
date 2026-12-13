#!/usr/bin/env bash
# v3 218M, 10 milyar token: (1) 200 adımlık kısa koşu x2, ağırlıklar aynıysa (2) tam koşu 1234, (3) sabit v3 pencereleri,
# (4) aynı config ve tohumla 1234b, (5) 1234 ile 1234b bit düzeyinde karşılaştırma. Her başlangıç ve sürdürmeden önce veri
# manifestle doğrulanır. Kesilirse aynı komutla sürer: biten adım atlanır, yarım koşu ckpt.pt'den --devam ile sürdürülür.
# Kullanım (odak/ kökünden): nohup nice -n 19 bash ozgur-yapay-zeka/egitim/v3/kos_v3.sh >> kosu_v3.log 2>&1 &
set -euo pipefail
O=$(pwd); R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; E=$R/egitim/v3; PY=$O/venv/bin/python; V=$O/veri_v3_indir/veri-v3/veri_bpe
C=$E/config_v3_218m.json; K=$O/kosu_v3_218m_qkn; SAKLA=2500,5000,7500,10000,12500,15000,17500,20000,30000,40000,50000,60000,70000
# Önceki denemeler: deneme1_lr4e4/ (kosu_v3_218m_*), deneme2_lr2e4/ (kosu_v3_218m_lr2e4_*); dosyaları yerinde, bkz. README.md.
echo "$(date -u +%FT%TZ) BASLADI kod $(sha256sum $R/egit_gpu_v3.py | cut -c1-64) config $(sha256sum $C | cut -c1-64)"
dogrula() { $PY $E/dogrula_veri.py $V | tail -1 | grep -q VERI_TAMAM || { echo "$(date -u +%FT%TZ) VERI_TUTMUYOR"; $PY $E/dogrula_veri.py $V | grep -v ' OK$' || true; exit 1; }; echo "$(date -u +%FT%TZ) veri doğrulandı"; }
bekci() {  # bekci.py: kayıp/gradyan normu NaN ya da 200 adımlık ortalama en iyiyi 0,5 aşarsa eğitimi durdurur (yalnız okur)
  local d=$1 pid=$2
  while kill -0 $pid 2>/dev/null; do
    sleep 120
    [ -f $d/log.jsonl ] || continue
    local m; if ! m=$($PY $E/bekci.py $d/log.jsonl); then
      echo "$(date -u +%FT%TZ) KAYIP_PATLADI $d: $m"; touch $d/DURDURULDU; kill $pid; return
    fi
    for f in $d/agirlik_*.pt; do  # yeni ağırlık kopyalarında q/k normları (qk_izle.jsonl)
      [ -f "$f" ] && [ -f "${f%.pt}.json" ] || continue
      grep -qF "\"$f\"" $d/qk_izle.jsonl 2>/dev/null || nice -n 19 $PY $E/qk_izle.py "$f" >> $d/qk_izle.jsonl 2>/dev/null || true
    done
  done
}
egit() {  # egit <klasör> [ek seçenekler]
  local d=$1; shift
  [ -f $d/rapor.json ] && [ ! -f $d/KISA ] && { echo "$d atlandı (bitmiş)"; return 0; }
  [ -f $d/DURDURULDU ] && { echo "$d daha önce bekçi tarafından durduruldu; elle incele"; exit 1; }
  dogrula
  local ek=(); [ -f $d/ckpt.pt ] && ek=(--devam $d/ckpt.pt)
  $PY $R/egit_gpu_v3.py --config $C --veri $V --cikti $d --bf16 "${ek[@]}" "$@" >> $d.out 2>&1 & local pid=$!
  bekci $d $pid & local bp=$!
  local rc=0; wait $pid || rc=$?; kill $bp 2>/dev/null || true
  [ $rc -eq 0 ] || { echo "$(date -u +%FT%TZ) $d HATA rc=$rc"; exit 1; }
  echo "$(date -u +%FT%TZ) $d bitti $($PY -c "import json;r=json.load(open('$d/rapor.json'));print(r['agirlik_sha256'], r['son_kayip'], r['son_dogrulama_kaybi'])")"
}
# (1) kısa koşular: tam config, 200. adımda dur, her adımda ağırlık özeti
for k in a b; do
  d=${K}_kisa_$k
  if [ ! -f $d/rapor.json ]; then mkdir -p $d; touch $d/KISA; rm -f $d/rapor.json; egit $d --dur-adim 200 --adim-ozeti --sakla 200; fi
done
if cmp -s ${K}_kisa_a/log.jsonl ${K}_kisa_b/log.jsonl; then echo "KISA_AYNI $(cut -c1-64 <<< "$($PY -c "import json;print(json.load(open('${K}_kisa_a/rapor.json'))['agirlik_sha256'])")")"
else echo "KISA_FARKLI ilk farklı adım: $($PY -c "
import json
a=[json.loads(l) for l in open('${K}_kisa_a/log.jsonl')]; b=[json.loads(l) for l in open('${K}_kisa_b/log.jsonl')]
print(next((x['adim'] for x,y in zip(a,b) if x!=y), 'uzunluk farkı'))")"; exit 1; fi
# (2) tam koşu 1234, (3) sabit pencereler
mkdir -p ${K}_1234; egit ${K}_1234 --sakla $SAKLA
[ -f $E/sabit_v3_218m_qkn_1234.json ] || $PY $E/sabit_v3.py --config $C --veri $V --agirlik 1234=${K}_1234/ckpt.pt --cikti $E/sabit_v3_218m_qkn_1234.json
echo "$(date -u +%FT%TZ) SABIT_1234_BITTI"
# (4) 1234b, (5) karşılaştırma
mkdir -p ${K}_1234b; egit ${K}_1234b --sakla $SAKLA
a=$($PY -c "import json;print(json.load(open('${K}_1234/rapor.json'))['agirlik_sha256'])"); b=$($PY -c "import json;print(json.load(open('${K}_1234b/rapor.json'))['agirlik_sha256'])")
[ "$a" = "$b" ] && echo "1234 = 1234b BIT_AYNI $a" || echo "1234 ve 1234b FARKLI $a $b"
cmp -s ${K}_1234/log.jsonl ${K}_1234b/log.jsonl && echo "log.jsonl AYNI" || echo "log.jsonl FARKLI"
[ -f $E/sabit_v3_218m_qkn_1234b.json ] || $PY $E/sabit_v3.py --config $C --veri $V --agirlik 1234b=${K}_1234b/ckpt.pt --cikti $E/sabit_v3_218m_qkn_1234b.json
echo "$(date -u +%FT%TZ) TUM_V3_BITTI"
