#!/bin/sh
# Ana kod modeli veri hattı (odak-is@kodveri). Aşama işaretleri $C/*.tamam; yeniden açılışta kaldığı aşamadan sürer.
# Ağır adımlar systemd kapsamında MemoryMax=20G ile, nice 19 + ionice idle çalışır. Boş yer < ihtiyaç + 50 GB ise durur.
set -e
P=$HOME/odak/.venv/bin/python; R=$HOME/odak/ozgur-yz/kod_ana; C=${KOD_CIKTI:-$HOME/odak/kod_ana_veri}
S="systemd-run --user --scope -q -p MemoryMax=20G nice -n 19 ionice -c3"
cd $R; mkdir -p $C
z() { date '+%F %T'; }
yer() {
  bos=$(df -BG --output=avail $C | tail -1 | tr -dc 0-9)
  if [ "$bos" -lt $(( $2 + 50 )) ]; then echo "$(z) $1: boş $bos GB < $2+50 GB, durdu" | tee $C/DISK_YETMEZ; exit 75; fi
  rm -f $C/DISK_YETMEZ; echo "$(z) $1 başlıyor (boş $bos GB)"
}
H="$P veri/kod_veri.py --cikti $C"
$P -c "import regex, numpy; print('regex', regex.__version__, 'numpy', numpy.__version__)"
[ -f $C/say.tamam ] || { yer say 2; $S $H say > $C/say.log 2>&1; touch $C/say.tamam; echo "$(z) say bitti"; }
if [ ! -f $C/bpe.tamam ]; then
  yer bpe 1; rm -rf $C/bpe32k_1 $C/bpe32k_2
  $S $P tokenizer/bpe_kod.py egit --girdi $C/bpe_orneklem.jsonl --cikti $C/bpe32k_1 --sozluk 32768 --orneklem 2 > $C/bpe32k_1.log 2>&1 & p1=$!
  $S $P tokenizer/bpe_kod.py egit --girdi $C/bpe_orneklem.jsonl --cikti $C/bpe32k_2 --sozluk 32768 --orneklem 2 > $C/bpe32k_2.log 2>&1 & p2=$!
  wait $p1; wait $p2
  echo "$(z) BPE 1: $(sha256sum < $C/bpe32k_1/merges.txt | cut -c1-64)"; echo "$(z) BPE 2: $(sha256sum < $C/bpe32k_2/merges.txt | cut -c1-64)"
  cmp $C/bpe32k_1/merges.txt $C/bpe32k_2/merges.txt; echo "$(z) MERGES_AYNI"; touch $C/bpe.tamam
fi
[ -f $C/oran.tamam ] || { $S $H oran --bpe $C/bpe32k_1 > $C/oran.log 2>&1; touch $C/oran.tamam; echo "$(z) oran bitti: $(tail -1 $C/oran.log)"; }
[ -f $C/kodla.tamam ] || { yer kodla 15; $S $H kodla --bpe $C/bpe32k_1 --isci 3 > $C/kodla.log 2>&1; touch $C/kodla.tamam; echo "$(z) kodla bitti"; }
cp $C/bpe32k_1/bpe.json $C/bpe32k_1/merges.txt $C/ 2>/dev/null || true
[ -f $C/bitir.tamam ] || { $H bitir --bpe $C/bpe32k_1 > $C/bitir.log 2>&1; touch $C/bitir.tamam; echo "$(z) bitir bitti"; }
echo "$(z) $(tail -1 $C/kodla.log)"
echo HAT_BITTI
