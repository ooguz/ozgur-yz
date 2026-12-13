# Değerlendirme takımı v0.2

Kayıptan öte, deterministik ve özgür lisanslı bir değerlendirme. Kod: `maddeler.py` (soru maddelerini üretir), `puanla.py` (bir modeli puanlar), `kos.sh` (v0 ve v1'i iki kez puanlayıp karşılaştırır).

## Görevler

| Görev | Madde | Kaynak (lisans) | Ölçüt | Şans |
|---|---|---|---|---|
| `sonraki_cumle_tr` | 494 | Türkçe Vikipedi, v1 doğrulama tarafı (CC BY-SA 4.0) | 4 aday cümleden doğru devam | 0,25 |
| `sonraki_cumle_en` | 497 | İngilizce Vikipedi, v1 doğrulama tarafı (CC BY-SA 4.0) | aynı | 0,25 |
| `ud_morfoloji_tr` | 921 | UD Turkish-BOUN r2.18 test (CC BY-SA 4.0) | özgün cümle, bir sözcüğü aynı lemmanın başka çekimiyle değiştirilmiş hâlinden olası mı | 0,50 |
| `sozluk_bosluk_tr` *(deneysel)* | 500 | Türkçe Vikisözlük, v1 doğrulama tarafı (CC BY-SA 4.0) | maskelenmiş başlık sözcüğü 4 aday arasından | 0,25 |
| `sozluk_bosluk_en` *(deneysel)* | 500 | İngilizce Vikisözlük, v1 doğrulama tarafı (CC BY-SA 4.0) | aynı | 0,25 |

- Vikimedia maddeleri yalnızca v1'in doğrulama tarafından (`crc32 < 0,01·2^32`) seçilir; eğitimde görülmemiştir. UD BOUN eğitim verisinde yoktur.
- UD Turkish-IMST CC BY-NC-SA olduğu için kullanılmadı. Kenet de CC BY-SA 4.0; sonraki sürümde eklenebilir.
- Bütün seçimler sabit tohumla (20261018) ve sıralı girdilerle yapılır. `maddeler/manifest.json` her görev dosyasının ve girdinin sha256'sını tutar.
- Çoktan seçmeli görevlerde puan, adayın bağlama göre log olasılığının aday bayt uzunluğuna bölümüdür; UD'de iki cümlenin toplam log olasılığı karşılaştırılır.
- Puanlama 2 iş parçacığıyla yapılır (sonuç bu sayıya bağlıdır), model önce tek iş parçacığıyla ısıtılır.

## Sonuçlar (Z240, 18 Ekim 2026)

| Görev | v0 (bayt, yalnız Türkçe, 10,8M) | v1 (16k BPE, tr+en, 24,1M) |
|---|---|---|
| sonraki_cumle_tr | 0,366 | **0,453** |
| sonraki_cumle_en | 0,394 | **0,511** |
| ud_morfoloji_tr | 0,783 | 0,796 |
| sozluk_bosluk_tr *(deneysel)* | 0,516 | 0,494 |
| sozluk_bosluk_en *(deneysel)* | 0,672 | 0,702 |

- Tekrarlanabilirlik: iki bağımsız koşu her iki model için bayt bayt aynı sonuç dosyası verdi (v0 `12419a54…`, v1 `8342e5f3…`).
- Sonraki cümle görevinde v1 açıkça daha iyi (Türkçe +8,7, İngilizce +11,7 puan; ~500 maddede standart hata ~2,2 puan).
- Morfolojide fark küçük (+1,3 puan, standart hata ~1,4): v1'in Türkçe biçimbilimi v0'dan belirgin biçimde iyi değil.
- Vikisözlük görevi yüzey ipuçlarıyla çözülebiliyor: yalnızca Türkçe görmüş v0 İngilizce maddelerde %67 alıyor. v0.1'de başlık sözcüğünün kökü bağlamda kalıyordu (Türkçe maddelerin %41'i, İngilizcelerin %61'i); v0.2 bunları eledi, ama yazım çeşitleri ve çeviri yazılar hâlâ ipucu veriyor. Bu görev şimdilik karşılaştırma için kullanılmamalı; v0.3'te bağlamı yalnızca tanım cümlesine indirmek ve çeldiricileri karakter benzerliğine göre seçmek gerekiyor.

## Sürüm geçmişi

- v0.1: ilk sürüm; Vikisözlük maddelerinde kök sızıntısı bulundu (sonuçlar `sonuc_v01/`, maddeler `maddeler_v01/`).
- v0.2: Vikisözlük maddelerinde kökü bağlamda geçenler elendi.
