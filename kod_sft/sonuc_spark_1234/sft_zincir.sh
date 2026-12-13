#!/usr/bin/env bash
# Kod SFT -> kod-v2 zinciri (Özcan, 2026-12-11 19:23 UTC: "SFT şimdi, kod-v2 sonra").
#   kos_sft.sh.yi çalıştırır; hata ile biterse aynı komutla bir kez daha dener (aşama işaretleriyle sürer),
#   ikinci kez de hata ile biterse DURUR ve kod-v2'yi başlatmaz.
#   SFT_BITTI görülürse kod-v2'yi (kos_kod_v2_235m.sh) aynı komutla baştan başlatır ve oto_devam_v2_bekle.sh'yi açar.
# Kayıt: /workspace/odak/sft_zincir.log. Durdurmak için: kill $(cat /workspace/odak/sft_zincir.pid)
O=/workspace/odak; cd $O; echo $$ > $O/sft_zincir.pid
z() { date -u +%FT%TZ; }
echo "$(z) ZINCIR basladi pid=$$"
for deneme in 1 2; do
  echo "$(z) SFT deneme $deneme"
  P=$O/venv/bin/python TEMEL=$O/kosu_kod_235m_1234/agirlik_38150.pt KOK=$O nice -n 19 sh ozgur-yapay-zeka/kod_sft/egit/kos_sft.sh >> kod_sft.log 2>&1
  rc=$?
  if tail -3 kod_sft.log | grep -q SFT_BITTI; then
    echo "$(z) SFT_BITTI görüldü (rc=$rc); kod-v2 başlatılıyor"
    nohup nice -n 19 bash kos_kod_v2_235m.sh >> kosu_kod_v2_235m.log 2>&1 &
    sleep 5; setsid nohup bash oto_devam_v2_bekle.sh > /dev/null 2>&1 < /dev/null &
    echo "$(z) ZINCIR_TAMAM kod-v2 ve bekçi beklemesi açıldı"; exit 0
  fi
  echo "$(z) SFT hata ile bitti rc=$rc; son satırlar: $(tail -3 kod_sft.log | tr '\n' '|' | cut -c1-300)"
  sleep 60
done
echo "$(z) ZINCIR_DUR SFT iki denemede de bitmedi; kod-v2 başlatılmadı"; exit 1
