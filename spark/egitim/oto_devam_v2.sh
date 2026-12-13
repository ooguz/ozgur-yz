#!/usr/bin/env bash
# Otomatik sürdürme bekçisi, kod-v2 235M koşusu (Özcan, 2026-12-11: "sırada bekleyen iş varsa başlat"; v1 bekçisinin kopyası).
# kos_kod_235m.sh ve eğitim süreci yoksa:
#   - koşu bitmişse (KOD_V2_BITTI / rapor.json) ya da bekçi çıkışıysa (rc=3) DURUR, yeniden başlatmaz;
#   - aksi halde (OOM/kill/kesinti) log.jsonl'i yedekler (üzerine yazmaz), MemAvailable >= ESIK_GB olana dek
#     bekler ve aynı komutla sürdürür (betik --devam ckpt.pt kullanır).
# Döngü koruması: 6 saatte 4'ten fazla yeniden başlatma olursa durur.
# Durdurmak için: kill $(cat /workspace/odak/oto_devam_v2.pid)   (eğitimi etkilemez)
# Kullanım: nohup bash oto_devam_v2.sh >> oto_devam_v2.log 2>&1 &
O=/workspace/odak; K=$O/kosu_kod_v2_235m_1234; L=$O/kosu_kod_v2_235m.log
ESIK_GB=${ESIK_GB:-35}; MAKS=4; PENCERE=21600; gecmis=()
cd $O; echo $$ > $O/oto_devam_v2.pid
z() { date -u +%FT%TZ; }
calisiyor() { pgrep -f '^bash kos_kod_v2_235m.sh' >/dev/null || pgrep -f '^/workspace/odak/venv/bin/python .*egit_kod_ana.py' >/dev/null; }
bos_gb() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
echo "$(z) OTO_DEVAM basladi pid=$$ esik=${ESIK_GB}GB maks=${MAKS}/6sa"
while true; do
  while calisiyor; do sleep 60; done
  sleep 10; calisiyor && continue
  son=$(tail -3 $L)
  if grep -q KOD_V2_BITTI <<<"$son" || [ -f $K/rapor.json ]; then echo "$(z) OTO_BITTI koşu tamamlandı, bekçi kapanıyor"; exit 0; fi
  if grep -q "rc=3" <<<"$son"; then echo "$(z) OTO_DUR eğitim bekçisi durdurdu (rc=3), yeniden başlatılmadı"; exit 0; fi
  simdi=$(date +%s); yeni=(); for t in "${gecmis[@]}"; do [ $((simdi-t)) -lt $PENCERE ] && yeni+=($t); done; gecmis=("${yeni[@]}")
  if [ ${#gecmis[@]} -ge $MAKS ]; then echo "$(z) OTO_DUR 6 saatte $MAKS yeniden başlatma oldu, döngü koruması"; exit 1; fi
  adim=$(tail -1 $K/log.jsonl | python3 -c 'import json,sys
try: print(json.loads(sys.stdin.read())["adim"])
except Exception: print("bilinmiyor")')
  echo "$(z) OTO_DUSTU log_son_adim=$adim son_satir: $(tail -1 $L | cut -c1-200)"
  y=$O/kosu_kod_v2_235m_1234_log_kesinti_${adim}.jsonl; [ -e $y ] && y=$O/kosu_kod_v2_235m_1234_log_kesinti_${adim}_$(date -u +%Y%m%dT%H%M%S).jsonl
  cp -p $K/log.jsonl $y && echo "$(z) yedek: $y"
  while [ $(bos_gb) -lt $ESIK_GB ]; do sleep 60; done
  gecmis+=($(date +%s))
  echo "$(z) OTO_BASLAT deneme=${#gecmis[@]}/6sa bos_bellek=$(bos_gb)GB"
  nohup nice -n 19 bash kos_kod_v2_235m.sh >> kosu_kod_v2_235m.log 2>&1 &
  sleep 120
done
