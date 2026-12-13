#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Kod modeli SFT (Spark, kod modeli 235M eğitimi BİTTİKTEN sonra). Aşama işaretleri $C/*.tamam; yeniden açılışta sürer.
#   1) veri: hazirla.py (tldr + Exercism + Debian docstring + %20 FIM tekrarı), iki kez üretilip cmp ile karşılaştırılır
#   2) kısa koşu x2 (50 adım, --adim-ozeti): log ve ağırlık bayt bayt aynı olmalı
#   3) tam koşu 1234, ardından aynı tohumla 1234b (bit aynı olmalı)
#   4) değerlendirme: temel model (istem temel + sft) ve SFT modeli; HumanEval / MBPP / Exercism-py, x2
# Değişkenler: KOK (çalışma kökü), REPO, KODVERI (kod-v1 kod_ana_veri), TEMEL (kod modeli son ağırlığı), SFTVERI (jsonl'ler)
set -e
KOK=${KOK:-/workspace/odak}; REPO=${REPO:-$KOK/ozgur-yapay-zeka}; P=${P:-python3}
KODVERI=${KODVERI:-$KOK/kod_v1/kod-v1/kod_ana_veri}; TEMEL=${TEMEL:?kod modeli son ağırlık dosyası}
SFTVERI=${SFTVERI:-$KOK/kod_sft_veri}; C=${C:-$KOK/kod_sft}; S=$REPO/kod_sft
CFG=$S/egit/config_kod_sft_235m.json; mkdir -p $C; cd $C
z() { date -u '+%F %T UTC'; }
H="$P $S/veri/hazirla.py --bpe $KODVERI --kaynak $SFTVERI/tldr.jsonl:1 --kaynak $SFTVERI/exercism_egitim.jsonl:3
   --kaynak $SFTVERI/docstring.jsonl:1 --deg $SFTVERI/deg/humaneval.jsonl --deg $SFTVERI/deg/mbpp.jsonl
   --deg $SFTVERI/deg/exercism_py.jsonl --deg $SFTVERI/exercism_test.jsonl --tekrar-bin $KODVERI/train.bin --tekrar-pay 0.2
   --kod-ana-egit $REPO/kod_ana/egit"
if [ ! -f veri.tamam ]; then
  echo "$(z) veri"; $H --cikti veri_a > veri_a.log 2>&1; $H --cikti veri_b > veri_b.log 2>&1
  diff -r veri_a veri_b; echo "$(z) VERI_AYNI $(sha256sum < veri_a/manifest.json | cut -c1-64)"; rm -rf veri_b; touch veri.tamam
fi
E="$P $S/egit/egit_sft_kod.py --config $CFG --veri veri_a --baslangic $TEMEL --bf16 --kod-dizini $REPO/kod_ana/egit"
if [ ! -f kisa.tamam ]; then
  rm -rf kisa_a kisa_b
  $E --cikti kisa_a --dur-adim 50 --adim-ozeti > kisa_a.log 2>&1; $E --cikti kisa_b --dur-adim 50 --adim-ozeti > kisa_b.log 2>&1
  cmp kisa_a/log.jsonl kisa_b/log.jsonl; echo "$(z) KISA_AYNI $(tail -1 kisa_a.log)"; touch kisa.tamam
fi
for k in 1234 1234b; do
  if [ ! -f kosu_$k.tamam ]; then
    D=""; [ -f kosu_$k/ckpt.pt ] && D="--devam kosu_$k/ckpt.pt"
    echo "$(z) koşu $k başlıyor $D"; $E --cikti kosu_$k $D >> kosu_$k.log 2>&1; touch kosu_$k.tamam; echo "$(z) $(tail -1 kosu_$k.log)"
  fi
done
cmp kosu_1234/log.jsonl kosu_1234b/log.jsonl
$P -c "import json,sys; a,b=(json.load(open(f'kosu_{k}/rapor.json'))['agirlik_sha256'] for k in ('1234','1234b')); print('SFT_BIT_AYNI' if a==b else 'SFT_FARKLI', a); sys.exit(a!=b)"
V="$P $S/degerlendirme/degerlendir.py --config $CFG --bpe $KODVERI --cihaz cuda --bf16
   --kume $SFTVERI/deg/humaneval.jsonl --kume $SFTVERI/deg/mbpp.jsonl --kume $SFTVERI/deg/exercism_py.jsonl"
for r in a b; do
  [ -f deg_temel_$r/ozet.json ] || $V --agirlik $TEMEL --istem temel --cikti deg_temel_$r > deg_temel_$r.log 2>&1
  [ -f deg_temelsft_$r/ozet.json ] || $V --agirlik $TEMEL --istem sft --cikti deg_temelsft_$r > deg_temelsft_$r.log 2>&1
  [ -f deg_sft_$r/ozet.json ] || $V --agirlik kosu_1234/ckpt.pt --istem sft --cikti deg_sft_$r > deg_sft_$r.log 2>&1
done
for d in temel temelsft sft; do cmp deg_${d}_a/ozet.json deg_${d}_b/ozet.json && echo "$(z) DEG_AYNI $d"; done
echo "$(z) SFT_BITTI"
