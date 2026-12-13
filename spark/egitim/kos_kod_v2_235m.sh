#!/usr/bin/env bash
# Kod modeli 235M, kod-v2 verisi (9,96 milyar token), config_kod_v2_235m.json (76.294 adım), seed 1234: (1) 200 adımlık kısa koşu x2 (--adim-ozeti),
# log.jsonl ve ağırlıklar aynıysa (2) tam koşu 1234. Kesilirse aynı komutla sürer: biten adım atlanır,
# yarım koşu ckpt.pt'den --devam ile sürdürülür. Bekçi egit_kod_ana.py içindedir (çıkış 3).
# Kullanım (odak/ kökünden): nohup nice -n 19 bash kos_kod_v2_235m.sh >> kosu_kod_v2_235m.log 2>&1 &
set -euo pipefail
O=/workspace/odak; R=${R:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}; PY=$O/venv/bin/python; B=$R/kod_ana/egit/egit_kod_ana.py
V=$O/kod_v2/kod-v2; C=$R/kod_ana/egit/config_kod_v2_235m.json; K=$O/kosu_kod_v2_235m
SAKLA=2500,5000,7500,10000,12500,15000,17500,20000,22500,25000,27500,30000,32500,35000,37500,40000,42500,45000,47500,50000,52500,55000,57500,60000,62500,65000,67500,70000,72500,75000,76294
cd $O
echo "$(date -u +%FT%TZ) BASLADI kod $(sha256sum $B | cut -c1-64) model $(sha256sum $R/kod_ana/egit/kod_model.py | cut -c1-64) config $(sha256sum $C | cut -c1-64)"
dogrula() { [ "$(sha256sum $V/train.bin | cut -c1-64)" = 0a7c4a8c055be5a78bed56c637c55ae5f3b6e5d6ba040988d38037daafdaffd2 ] \
  || { echo "$(date -u +%FT%TZ) VERI_TUTMUYOR"; exit 1; }; echo "$(date -u +%FT%TZ) veri doğrulandı"; }
egit() {  # egit <klasör> [ek seçenekler]
  local d=$1; shift
  [ -f $d/rapor.json ] && { echo "$d atlandı (bitmiş)"; return 0; }
  local ek=(); [ -f $d/ckpt.pt ] && ek=(--devam $d/ckpt.pt)
  mkdir -p $d
  local rc=0; $PY $B --config $C --veri $V --cikti $d --bf16 "${ek[@]}" "$@" >> $d.out 2>&1 || rc=$?
  [ $rc -eq 0 ] || { echo "$(date -u +%FT%TZ) $d HATA rc=$rc (3 = bekçi)"; exit 1; }
  echo "$(date -u +%FT%TZ) $d bitti $($PY -c "import json;r=json.load(open('$d/rapor.json'));print(r['agirlik_sha256'],r['son_kayip'],r['son_dogrulama'])")"
}
dogrula
# (1) kısa koşular
for k in a b; do egit ${K}_kisa_$k --dur-adim 200 --adim-ozeti --sakla 200 --olcum; done
ha=$($PY -c "import json;print(json.load(open('${K}_kisa_a/rapor.json'))['agirlik_sha256'])")
hb=$($PY -c "import json;print(json.load(open('${K}_kisa_b/rapor.json'))['agirlik_sha256'])")
if [ "$ha" = "$hb" ] && cmp -s ${K}_kisa_a/log.jsonl ${K}_kisa_b/log.jsonl; then echo "KISA_AYNI $ha"
else echo "KISA_FARKLI a=$ha b=$hb ilk farklı adım: $($PY -c "
import json
a=[json.loads(l) for l in open('${K}_kisa_a/log.jsonl')]; b=[json.loads(l) for l in open('${K}_kisa_b/log.jsonl')]
print(next((x['adim'] for x,y in zip(a,b) if x!=y), 'uzunluk farkı'))")"; exit 1; fi
# (2) tam koşu 1234
dogrula
egit ${K}_1234 --sakla $SAKLA
echo "$(date -u +%FT%TZ) KOD_V2_BITTI"
