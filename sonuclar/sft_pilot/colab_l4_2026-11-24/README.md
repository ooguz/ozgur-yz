# SFT pilotu 2, Colab (24 Kasım 2026)

**Referans kanıt değildir:** Google Colab özel mülk bir platformdur, ortamı sabitlenemez. Bu yalnız bir ön denemedir; yeniden üretilebilirlik iddiaları bu koşuya dayanmaz.

Özcan Colab'da koştu (NVIDIA L4, torch 2.14.1+cu130, bf16): v3 1234 (`df0ebf46…`) → 2 devir, 1.352 adım, 336 sn. Son ağırlık `dec4f31d89f61a0d0060b9b595483e1da37d04567c30895a2c2ed2f4154d6d04` (ağırlık dosyası `9e570836…`, bu makinede değil; saklanıp saklanmadığı bilinmiyor). Kısa koşu ×2 bit aynı. Kod ve veri özetleri depodakilerle aynı (`egit_sft.py` fce8df49…, veri manifesti bc3a6b5b…). Ön deneme; yayın değil. Veri: karışım v0.2.

| Adım | Doğrulama kaybı (cevap tokenı) |
|---|---|
| 0 | 3,1995 |
| 676 | 1,7004 |
| 1.352 | 1,6913 |

## Elle puanlama (36 istem, açgözlü; tek değerlendirici, örneklem küçük)

| Tür | Doğru | Not |
|---|---|---|
| bicimbilim | 1 / 2 | "gülüyorum" doğru; "okuymak" fiili yanlış, zaman ve şahıs doğru |
| olgu | 1 / 2 | Tokyo doğru; Atatürk "İstanbul" yanlış |
| bilmiyorum (tr) | 3 / 6 | gelecek, kişisel, güncel doğru; uydurma ressamı uydurdu, uydurma sözcüğe anlam uydurdu, köy sorusunu yineledi |
| en | 1 / 4 | yalnız "dün kahvaltıda ne yedim" doğru |
| tanim, sozluk | 0 / 7 | hepsi yanlış ya da anlamsız |
| aritmetik, birim, tarih, liste | 0 / 8 | biçim doğru, sonuç yanlış |
| ceviri | 0 / 3 | |
| acik uçlu | 0 / 4 | dördünü de yersizce reddetti |
| **Toplam** | **6 / 36** | temel model: 1 / 36 (aynı ölçütle "I'm not sure" sayılırsa) |

- **Kazanım biçimde:** 35/36 cevabı kendisi bitirdi; soru yineleme ve döngüler büyük ölçüde gitti (iki cevapta kaldı).
- **Aşırı ret:** "bilmiyorum" kalıpları açık uçlu Türkçe isteklere ve "Haftanın günlerini yaz" gibi bilinen sorulara taştı (5 yersiz ret). Karışımda açık uçlu Türkçe istek yok; ret örnekleri (%4,4) karşı örneksiz kaldı.
- **Bilgi ve hesap yok:** 218M model 10B tokenla bu tür olguları ve aritmetiği bilmiyor; SFT bunu eklemez. Aritmetik örnekleri çoğunlukla 4 haneli, istemler 1-3 haneli.
- **Üreteç hatası:** yüzde sorularında "yüzde 50'yi" (doğrusu "50'si") biçiminde yanlış ek var; model de bunu öğrendi. `sft_program.py` düzeltilmeli.
- **Devirler:** ikinci devir doğrulama kaybını yalnız 0,009 düşürdü; daha fazla devir değil, daha iyi veri gerek.
