#!/usr/bin/env bash
set -euo pipefail
cd /workspace/odak
t0=$(date +%s); echo "$(date -u +%FT%TZ) BASLADI kod $(sha256sum ozgur-yapay-zeka/veri_seti/sft_sablon.py | cut -c1-64)"
nice -n 19 venv/bin/python -I ozgur-yapay-zeka/veri_seti/sft_sablon.py --sozluk sft_ornek/trwiktionary-20251229-cirrussearch-content.json.gz   --cikti sft_uretim/vikisozluk_tam --oran-sozluk 1 --hedef-sozluk 100000000   --degerlendirme ozgur-yapay-zeka/degerlendirme/maddeler/*.jsonl ozgur-yapay-zeka/degerlendirme/maddeler_v03/*.jsonl v2_test_veri/belebele/tur_Latn.jsonl v2_test_veri/belebele/eng_Latn.jsonl v2_test_veri/xcopa/test.tr.jsonl v2_test_veri/xcopa/val.tr.jsonl
echo "$(date -u +%FT%TZ) BITTI sure $(( $(date +%s)-t0 )) sn"; sha256sum sft_uretim/vikisozluk_tam/sft_sablon_tr.jsonl
