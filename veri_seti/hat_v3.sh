#!/bin/sh
# v3 veri hattı (odak-is@v3veri). Aşama işaretleri ~/odak/veri_v3_hazir/*.tamam; yeniden açılışta kaldığı aşamadan sürer.
# Her aşamadan önce boş yer denetlenir: aşamanın tahmini ihtiyacı + 50 GB yoksa durur (çıkış 75) ve DISK_YETMEZ yazar.
set -e
# V3_CIKTI ve TR_TEKRAR ile ayrı bir çıktı (ör. Türkçe x6) üretilebilir; dogrula/debian işaretli girdiler önceden bağlanır.
P=$HOME/odak/.venv/bin/python; R=$HOME/odak/ozgur-yz; C=${V3_CIKTI:-$HOME/odak/veri_v3_hazir}; TR=${TR_TEKRAR:-5}; S="nice -n 19 ionice -c3"
cd $R; mkdir -p $C
z() { date '+%F %T'; }
yer() {  # $1 = aşama adı, $2 = gereken GB (50 GB pay hariç)
  bos=$(df -BG --output=avail $C | tail -1 | tr -dc 0-9)
  if [ "$bos" -lt $(( $2 + 50 )) ]; then echo "$(z) $1: boş $bos GB < $2+50 GB, durdu" | tee $C/DISK_YETMEZ; exit 75; fi
  rm -f $C/DISK_YETMEZ; echo "$(z) $1 başlıyor (boş $bos GB)"
}
H="$S $P veri_seti/v3_hazirla.py --cikti $C --tr-tekrar $TR"
[ -f $C/dogrula.tamam ] || { yer dogrula 1; $H dogrula > $C/dogrula.log 2>&1; touch $C/dogrula.tamam; echo "$(z) dogrula bitti"; }
[ -f $C/debian.tamam ]  || { yer debian 10; $H debian > $C/debian.log 2>&1; touch $C/debian.tamam; echo "$(z) debian bitti"; }
[ -f $C/hazirla.tamam ] || { yer hazirla 3; $H hazirla > $C/hazirla.log 2>&1; touch $C/hazirla.tamam; echo "$(z) hazirla bitti"; }
if [ ! -f $C/bpe.tamam ]; then
  yer bpe 1; rm -rf $C/bpe16k_1 $C/bpe16k_2
  $S $P tokenizer/bpe.py egit --girdi $C/bpe_orneklem.txt --cikti $C/bpe16k_1 --sozluk 16384 --orneklem 1 > $C/bpe16k_1.log 2>&1 & p1=$!
  $S $P tokenizer/bpe.py egit --girdi $C/bpe_orneklem.txt --cikti $C/bpe16k_2 --sozluk 16384 --orneklem 1 > $C/bpe16k_2.log 2>&1 & p2=$!
  wait $p1; wait $p2
  m1=$(sha256sum < $C/bpe16k_1/merges.txt | cut -c1-64); m2=$(sha256sum < $C/bpe16k_2/merges.txt | cut -c1-64)
  echo "$(z) BPE 1: $m1"; echo "$(z) BPE 2: $m2"
  cmp $C/bpe16k_1/merges.txt $C/bpe16k_2/merges.txt; echo "$(z) MERGES_AYNI"; touch $C/bpe.tamam
fi
if [ ! -f $C/kodla.tamam ]; then
  yer kodla 45
  $H kodla --bpe $C/bpe16k_1 --kodlu $C/veri_bpe --ne train > $C/kodla_train.log 2>&1 & pt=$!
  $H kodla --bpe $C/bpe16k_1 --kodlu $C/veri_bpe --ne val > $C/kodla_val.log 2>&1
  wait $pt; touch $C/kodla.tamam; echo "$(z) kodlama bitti"
fi
pay=$($P -c "import json;t=json.load(open('$C/veri_bpe/train.bin.bilgi.json'));print(round(100*t['kaynak_token']['debian']/t['token'],3))")
echo "$(z) Debian token payı %$pay"
if [ $($P -c "print(int($pay > 10))") = 1 ]; then echo "$(z) Debian payı %10'u aşıyor, durdu" | tee $C/DEBIAN_PAYI_ASIM; exit 76; fi
[ -f $C/bitir.tamam ] || { $H bitir --bpe $C/bpe16k_1 --kodlu $C/veri_bpe > $C/bitir.log 2>&1; touch $C/bitir.tamam; echo "$(z) bitir bitti"; }
echo HAT_BITTI
