#!/usr/bin/env bash
# kod-v2 tam koşusu (kosu_kod_v2_235m_1234/) başlayınca oto_devam_v2.sh'yi açar; kısa koşular farklı çıkarsa açmaz.
cd /workspace/odak
until [ -d kosu_kod_v2_235m_1234 ]; do pgrep -f '^bash kos_kod_v2_235m.sh' >/dev/null || { echo "$(date -u +%FT%TZ) BEKLE_CIK koşu betiği yok, bekçi açılmadı" >> oto_devam_v2.log; exit 0; }; sleep 60; done
exec bash oto_devam_v2.sh >> oto_devam_v2.log 2>&1
