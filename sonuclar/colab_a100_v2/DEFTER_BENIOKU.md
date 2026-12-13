# v2 24M vekil model, tohum 1001, Colab A100

Amaç: v2'nin 24M vekil modelini (config_v2_es_24m.json, 1 milyar token, 244.141 adım) tohum 1001 ile Ampere mimarisinde (A100, sm_80) eğitmek ve sabit v2 pencerelerinde (son_tr, son_en, egitim_ici) Spark'ın (v2 referans platformu) aynı tohumuyla ve Z240'ın 1001 koşusuyla karşılaştırmak. Ölçüt %1. Spark'ın 5 tohumu bitince ±2σ aralığına da bakılır. Colab sahipli bir servistir, bu sonuç yalnızca ek kanıttır.

## Dosyalar
- `v2_24m_a100.ipynb`: Colab defteri. Betikler gömülü olduğundan ayrıca dosya yüklemeye gerek yok.
- Gömülü betikler, açık depodaki yerleri: [`spark/egitim/egit_gpu_v2.py`](../../spark/egitim/egit_gpu_v2.py) (sha256 981ea37e…dce7), [`sonuclar/makale_kosulari/sabit_v2.py`](../makale_kosulari/sabit_v2.py) (deftere gömülü olan dc12a3b sürümü; depodaki dosyada yalnız ilk satırdaki SPDX başlığı fazladır), [`config_v2_es_24m.json`](../../config_v2_es_24m.json). Spark'takilerle bayt düzeyinde aynı.
- [`defter_uret.py`](defter_uret.py): Defteri bu dosyalardan bayt bayt aynı olarak yeniden üretir (`python3 sonuclar/colab_a100_v2/defter_uret.py`).

## Adımlar
1. **Token oluştur:** GitHub → Settings → Developer settings → Fine-grained tokens. Yalnız `ooguz/ozgur-yz` deposunu seç, izin olarak **Contents: Read-only** ver, süreyi 7 gün yap.
2. **Colab'a ekle:** Defteri aç. Soldaki anahtar simgesinden (Gizli anahtarlar) `GH_TOKEN` adıyla ekle ve not defteri erişimini aç.
3. **Çalıştır:** *Çalışma zamanı türü → A100 GPU*, ardından *Tümünü çalıştır*.
4. **Kesilirse:** Yine *Tümünü çalıştır*. Veri yeniden indirilir (13 GB), eğitim Drive'daki son kontrol noktasından devam eder. Kontrol noktası 10.000 adımda bir yazıldığı için en fazla bu kadar adım kaybolur. **Mutlaka aynı GPU türünü seç**, çünkü yarım koşu başka bir GPU'da sürdürülemez. Defter bunu kendisi denetler.
5. **Bitince:** Son hücre `sabit_v2_24m_1001_a100.json`, `rapor_1001.json`, `ortam.json` ve `testler.json` dosyalarını indirir. Bunları projeye yükle.

## Süre ve kredi (tahmin)
- Spark'ta bu koşu ~7,6 saat sürüyor (0,113 sn/adım). A100'de tahminim 4–7 saat, ölçmedim.
- A100 saatte kabaca 11–13 kredi harcar, bu da toplam ~50–90 kredi eder. Kurulum, indirme ve ölçüm için ~1 saat daha eklenir.
- Gerçek hız 5.000 adımda bir ekrana yazılıyor. İlk değerde hız ile Colab'ın gösterdiği saatlik kredi oranını çarp. Sonuç kalan krediyi aşıyorsa koşuyu durdur, Drive'daki `ozgur_yz_v2_a100/kosu_v2_24m_1001` klasörünü sil ve L4 ile baştan başla. L4 daha ucuz, mimarisi de farklı (Ada, sm_89).

## Testler (defterin 5. bölümü)
- **Tekrar:** 200 adım iki kez koşulur, ağırlıklar aynı olmalı.
- **Devam:** 300 adımlık kesintisiz koşu ile 200. adım civarında öldürülüp `--devam` ile sürdürülen koşu aynı ağırlığı ve aynı log'u vermeli.
- Bu devam testi bulut kapsayıcıda CPU üzerinde küçük bir modelle sınandı. Süreç 210. adımda öldürüldü, ağırlık ve log aynı çıktı. Veri açma adımı (zstandard → tar akışı, parça parça) da sahte bir arşivle sınandı.
