# SFT pilotu 3, Colab, karışım v0.3b (25 Kasım 2026)

**Referans kanıt değildir:** Google Colab özel mülk bir platformdur, ortamı sabitlenemez; yalnız ön deneme.

Özcan Colab'da koştu (NVIDIA L4, torch 2.14.1+cu130, bf16): v3 1234 (`df0ebf46…`) → 2 devir, 1.638 adım, 431 sn. Son ağırlık `2613d4ae75e4a3607c25860455e63e9469f8cff248a83a45bd43324f7b241f95`. Özcan'ın ekrana yapıştırdığı kayıtta kısa koşu ×2 bit aynı; kod ve veri manifesti özetleri (fce8df49…, ec96fe17…, 31cbcf0f…) depodakilerle aynı.

| Adım | Doğrulama kaybı |
|---|---|
| 0 | 3,2149 |
| 819 | 1,7580 |
| 1.638 | 1,7312 |

v0.2'nin doğrulama kaybıyla (1,6913) karşılaştırılamaz, küme farklı. İkinci devirde adım kayıpları çoğunlukla 0,5–1,2'ye indi, doğrulama yalnız 0,027 düştü: ezberleme başlıyor, sonraki denemede 1 devir yeter.

## Elle puanlama (kesin ölçüt, tek değerlendirici)

| Tür | v0.2, eski 36 | v0.3b, eski 36 | v0.3b, yeni 36 |
|---|---|---|---|
| tanım, sözlük | 0/7 | 0/7 | 0/7 |
| aritmetik, birim, tarih, liste | 0/8 | 1/8 | 0/8 |
| çeviri | 0/3 | 0/3 | 1/3 |
| fiil çekimi | 1/2 | 0/2 | 0/2 |
| olgu | 1/2 | 1/2 | 0/2 |
| bilmiyorum | 3/6 | 0/6 | 0/5 |
| okuma | – | – | 0/1 |
| açık uçlu | 0/4 | 0/4 | 0/4 |
| İngilizce | 1/4 | 0/4 | 1/4 |
| **Toplam** | **6/36** | **2/36** | **2/36** |

Eski kümede "gülüyorum" doğru ama yanındaki "(ben göülüyorum)" bozuk; kesin ölçütle yanlış sayıldı. Eski kümedeki 12 × 5 = 60 eğitimde başka sorularda iki kez geçiyor, genelleme kanıtı değil.

- **Yersiz ret gitti:** v0.2'de 5, v0.3b'de 0 (eski kümede). Yerine model istemi yineliyor (yeni kümede açık uçlularda 4'te 4 yineleme, biri küçük değişiklikle) ya da alakasız kalıba gidiyor.
- **Bilmiyorum 3/6 → 0/6, 0/5:** beklenen, örnekler çıkarılmıştı; uydurma arttı ("Meral Dövrezen … Türk besteci", "Cüzdanımda 3 lira var").
- **Aritmetik:** biçim öğrenildi ("64 + 29 = 70."), hesap değil. 9 × 6 = 54 eğitimde iki kez geçtiği hâlde 48 yazdı.
- **Vikipedi şablon maddeleri baskın:** vikipedi_tanim'in 1.500 örneğinde mahalle/köy/ilçe kalıbı 171, familya/cins kalıbı 205 (toplam kabaca %25). Model "Fotosentez", "Gökkuşağı", "Cumhuriyet" için hep "… cinsidir", "… mahallesidir" yazdı. Ayrıca 8 örnekte "Mahallenin ilçedeki yeri Mahallenin ildeki yeri" kalıntısı (6'sı vikipedi_tanim'de) var; model bunu da kopyaladı.
- **Sınır:** 218M model, yaklaşık 10 milyar token ön eğitim: olgu ve hesap bilgisi modelde yok, 1.638 adım SFT eklemez.
