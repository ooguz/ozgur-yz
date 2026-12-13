#!/bin/sh
# kod-v2 veri hattı (odak-is@kodv2veri). Aşama işaretleri $C/*.tamam; yeniden açılışta kaldığı aşamadan sürer.
set -e
P=$HOME/odak/.venv/bin/python; R=$HOME/odak/ozgur-yz; C=$HOME/odak/kod_v2_veri
S="systemd-run --user --scope -q -p MemoryMax=20G nice -n 19 ionice -c3"
cd $R; mkdir -p $C
z() { date '+%F %T'; }
H="$P kod_ana/veri/kod_v2.py --cikti $C"
yer() { bos=$(df -BG --output=avail $C | tail -1 | tr -dc 0-9); [ "$bos" -ge $(( $1 + 50 )) ] || { echo "$(z) boş $bos GB < $1+50, durdu" | tee $C/DISK_YETMEZ; exit 75; }; }
[ -f $C/dogrula.tamam ] || { $S $H dogrula > $C/dogrula.log 2>&1; touch $C/dogrula.tamam; echo "$(z) dogrula bitti"; }
[ -f $C/kodla.tamam ] || { yer 22; $S $H kodla > $C/kodla.log 2>&1; touch $C/kodla.tamam; echo "$(z) kodla bitti"; }
[ -f $C/sha.tamam ] || { $S $H sha > $C/sha.log 2>&1; touch $C/sha.tamam; echo "$(z) sha bitti"; }
[ -f $C/bitir.tamam ] || { $S $H bitir > $C/bitir.log 2>&1; touch $C/bitir.tamam; echo "$(z) bitir bitti"; }
echo "$(z) $(tail -1 $C/bitir.log)"
echo HAT_BITTI
