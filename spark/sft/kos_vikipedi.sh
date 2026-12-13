#!/usr/bin/env bash
# Tam trwiki dökümünü kaldığı yerden indirir, sha256'yı v1 kaydıyla (ham/kaynak.json) doğrular, sonra Vikipedi tam üretimini yapar.
set -uo pipefail
cd /workspace/odak; F=sft_ornek/trwiki-20251229-cirrussearch-content.json.gz
U=https://dumps.wikimedia.org/other/cirrussearch/20251229/trwiki-20251229-cirrussearch-content.json.gz
BOY=2115587199; BEK=$(python3 -c "import json;print(json.load(open('ham/kaynak.json'))['sha256'])")
echo "$(date -u +%FT%TZ) INDIRME_BASLADI $(stat -c%s $F 2>/dev/null || echo 0) bayt mevcut"
for i in $(seq 1 30); do
  [ "$(stat -c%s $F 2>/dev/null || echo 0)" -ge $BOY ] && break
  curl -sS -A "ozgur-yz-egitim/0.1 (tekrarlanabilir egitim)" -C - -o $F "$U" || { echo "$(date -u +%FT%TZ) curl hata, deneme $i, $(stat -c%s $F) bayt"; sleep 30; }
done
S=$(sha256sum $F | cut -c1-64); echo "$(date -u +%FT%TZ) INDIRME_BITTI $(stat -c%s $F) bayt sha256 $S"
[ "$S" = "$BEK" ] || { echo "SHA256_TUTMUYOR beklenen $BEK"; exit 1; }
echo "SHA256_TUTUYOR (ham/kaynak.json ile aynı)"; t0=$(date +%s)
nice -n 19 venv/bin/python -I ozgur-yapay-zeka/veri_seti/sft_sablon.py --wiki $F --cikti sft_uretim/vikipedi_tam --oran 1 --hedef 100000000   --degerlendirme ozgur-yapay-zeka/degerlendirme/maddeler/*.jsonl ozgur-yapay-zeka/degerlendirme/maddeler_v03/*.jsonl v2_test_veri/belebele/tur_Latn.jsonl v2_test_veri/belebele/eng_Latn.jsonl v2_test_veri/xcopa/test.tr.jsonl v2_test_veri/xcopa/val.tr.jsonl
echo "$(date -u +%FT%TZ) URETIM_BITTI sure $(( $(date +%s)-t0 )) sn"; sha256sum sft_uretim/vikipedi_tam/sft_sablon_tr.jsonl
