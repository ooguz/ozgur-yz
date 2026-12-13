#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Makale kanıt koşuları (21 Ekim 2026). Adımlar sırayla; biten adım <M>/<adım>.tamam bırakır, yeniden başlatmada atlanır.
# 1) threads=1 + ısıtmalı egit, v0 config, 100 adım x2   2) ısıtmasız egit, threads=4, MKL_ENABLE_INSTRUCTIONS=AVX, 100 adım x16
# 3b) farklı MKL sürümüyle yarış testi (3'ten önce koşar)
# 3) v0 tohum 1004 ve 1005, 20.000 adım, threads=4        4) v1 tam tekrar, config_v1, seed 1234, baştan sona (kesinti olursa --devam, not düşülür)
set -e
P=$HOME/odak/.venv/bin/python; O=$HOME/odak; M=$O/makale_kosulari
E12=$M/egit_v1.2.py; E0=$M/egit_isitmasiz.py
V0VERI=$O/egitim/veri; V1VERI=$O/veri_v1/veri_bpe16k
ozet() { $P -c "import json;r=json.load(open('$1/rapor.json'));print(r['agirlik_sha256'], r['son_dogrulama_kaybi'])"; }
z() { date '+%F %T'; }
cd $M

# config kopyaları (bir kez)
[ -f c_t1.json ] || $P -c "import json;c=json.load(open('$O/egitim/config.json'));c['threads']=1;json.dump(c,open('c_t1.json','w'))"
[ -f c_t4.json ] || cp $O/egitim/config.json c_t4.json
[ -f c_v1.json ] || cp $O/ozgur-yz/config_v1.json c_v1.json

if [ ! -f adim1.tamam ]; then
  for r in a b; do
    rm -rf a1_$r; t0=$(date +%s)
    $P $E12 --config c_t1.json --veri $V0VERI --cikti a1_$r --steps 100 > a1_$r.log 2>&1
    echo "$(z) adim1 kosu=$r sure=$(( $(date +%s)-t0 ))s $(ozet a1_$r)" | tee -a adim1.txt
  done
  touch adim1.tamam
fi

if [ ! -f adim2.tamam ]; then
  i=$(( $(wc -l < adim2.txt 2>/dev/null || echo 0) + 1 ))
  while [ $i -le 16 ]; do
    rm -rf a2_$i; t0=$(date +%s)
    MKL_ENABLE_INSTRUCTIONS=AVX $P $E0 --config c_t4.json --veri $V0VERI --cikti a2_$i --steps 100 > a2_$i.log 2>&1
    echo "$(z) adim2 kosu=$i sure=$(( $(date +%s)-t0 ))s $(ozet a2_$i)" >> adim2.txt
    i=$((i+1))
  done
  touch adim2.tamam
fi

# 3b) Farklı MKL sürümü (venv_mkl_alt: torch 2.2.2+cpu, MKL 2022.2): ısıtmasız 16 koşu, ısıtmalı 4 koşu; threads=4, 100 adım
PA=$O/venv_mkl_alt/bin/python
if [ ! -f adim3b.tamam ]; then
  n=$(grep -c isitmasiz adim3b.txt 2>/dev/null) || true; i=$(( ${n:-0} + 1 ))
  while [ $i -le 16 ]; do
    rm -rf a3b_i_$i; t0=$(date +%s)
    $PA $E0 --config c_t4.json --veri $V0VERI --cikti a3b_i_$i --steps 100 > a3b_i_$i.log 2>&1 || echo "$(z) adim3b isitmasiz kosu=$i CIKIS=$?" >> adim3b_hata.txt
    [ -f a3b_i_$i/rapor.json ] && echo "$(z) adim3b isitmasiz kosu=$i sure=$(( $(date +%s)-t0 ))s $(ozet a3b_i_$i)" >> adim3b.txt
    i=$((i+1))
  done
  n=$(grep -c isitmali adim3b.txt 2>/dev/null) || true; i=$(( ${n:-0} + 1 ))
  while [ $i -le 4 ]; do
    rm -rf a3b_w_$i; t0=$(date +%s)
    $PA $E12 --config c_t4.json --veri $V0VERI --cikti a3b_w_$i --steps 100 > a3b_w_$i.log 2>&1 || echo "$(z) adim3b isitmali kosu=$i CIKIS=$?" >> adim3b_hata.txt
    [ -f a3b_w_$i/rapor.json ] && echo "$(z) adim3b isitmali kosu=$i sure=$(( $(date +%s)-t0 ))s $(ozet a3b_w_$i)" >> adim3b.txt
    i=$((i+1))
  done
  touch adim3b.tamam
fi

if [ ! -f adim3.tamam ]; then
  for s in 1004 1005; do
    [ -f a3_$s/rapor.json ] && continue
    if [ -f a3_$s/ckpt.pt ]; then
      echo "$(z) adim3 tohum=$s kontrol noktasindan surduruluyor" >> adim3.txt
      $P -u $E12 --config c_t4.json --veri $V0VERI --cikti a3_$s --seed $s --devam a3_$s/ckpt.pt >> a3_$s.log 2>&1
    else
      $P -u $E12 --config c_t4.json --veri $V0VERI --cikti a3_$s --seed $s > a3_$s.log 2>&1
    fi
    echo "$(z) adim3 tohum=$s $(ozet a3_$s)" >> adim3.txt
  done
  touch adim3.tamam
fi

if [ ! -f adim4.tamam ]; then
  if [ -f a4/ckpt.pt ]; then
    echo "$(z) adim4 KESINTI: $($P -c "import torch;print(torch.load('a4/ckpt.pt',weights_only=False)['adim'])" 2>/dev/null) adimdan --devam; kosu kesintisiz DEGIL" >> adim4.txt
    $P -u $E12 --config c_v1.json --veri $V1VERI --cikti a4 --devam a4/ckpt.pt >> a4.log 2>&1
  else
    echo "$(z) adim4 basladi (kesintisiz)" >> adim4.txt
    $P -u $E12 --config c_v1.json --veri $V1VERI --cikti a4 > a4.log 2>&1
  fi
  echo "$(z) adim4 bitti $(ozet a4) (beklenen 824cbea836d9424ffc246c00021bb6a1cfd5f3ddfe47c80efce854c1709a59d6)" >> adim4.txt
  touch adim4.tamam
fi
