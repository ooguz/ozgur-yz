# İlk deneme: tepe LR 4e-4 (durduruldu)

- **Ayarlar:** Bugünkü config'ten tek farkı tepe LR 4e-4 ve alt sınır 4e-5 (`config_v3_218m_lr4e4.json`); kod `5227f012…` (966e622).
- **Koşu:** 10 Kasım 23:58'den 12 Kasım 14:20 UTC'ye kadar, adım 0–20.662. Hız 6,5 sn/adım (20.100 token/sn).
- **Kısa koşu sınaması:** 200 adım × 2 bit düzeyinde aynıydı (`282028ab…`).
- **Ne oldu:** Kayıp 5.000. adımda 3,0'a indi (doğrulama 3,09). Yaklaşık 6.500. adımdan sonra kararsızlaştı:
  - 4'ü ilk aştığı adım 6.671, en yüksek değer 7.319. adımda 9,35.
  - 100 adımlık ortalama 18.000. adımda 7,35'e kadar çıktı.
  - Doğrulama kaybı 10.000. adımda 7,59, 20.000. adımda 4,38.
- **Bekçi:** O zamanki bekçi (tek değer > 9) bunu yakalayamadı. Yeni bekçi (`bekci.py`: 200 adımlık ortalama, en iyiyi 0,5 aşarsa) aynı log'da 6.736. adımda durdururdu (`bekci_ciktisi.txt`).
- **Dosyalar:** `log.jsonl.gz` tam adım logu; `agirlik_10000.json` ve `agirlik_20000.json` o adımlardaki ağırlık özetleri.
  - Ağırlıklar ve `ckpt.pt` (adım 20.000) depoya konmadı; silinmedi, Spark'ta `odak/kosu_v3_218m_1234/` altında duruyor.
  - Temiz (patlamadan önceki) bir kontrol noktası yok, bu yüzden yeni koşu sıfırdan başladı.
- **Olası neden:** Bu boyut ve 131.072 tokenlık toplu iş için LR 4e-4 yüksek. 12 Kasım'da tepe LR 2e-4 ile sıfırdan yeniden başlandı.
