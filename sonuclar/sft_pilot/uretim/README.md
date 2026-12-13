# Talimat verisi yol 2: asıl üretim (23 Kasım 2026, Spark)

- **Kod:** `veri_seti/sft_sablon.py`, `61eae48` (akışlı yazım).
- **Ortam:** CPU, `nice -n 19`.
- **Çakışma filtresi:** Pilotla aynı (Belebele tur/eng, XCOPA-tr test/val, değerlendirme takımı v0.2 ve v0.3; 8 sözcüklük ortak dizi). v1 doğrulama tarafı da elendi.
- **Veri dosyaları depoda değil;** Spark'ta `odak/sft_uretim/` altında. Burada yalnız manifestler var.

| Üretim | Kaynak | Seçim | Örnek | Çakışma (elenen) | sha256 | Boyut | Süre |
|---|---|---|---|---|---|---|---|
| `vikipedi_tam` | trwiki-20251229 (tam, 2.115.587.199 bayt, sha256 `1a109a5c…` = `ham/kaynak.json`) | tüm maddeler | 565.464 | 2.692 | `a59898bb…` | 327 MB | 96 sn |
| `vikisozluk_tam` | trwiktionary-20251229 (110.547.360 bayt, `749fd8d4…`) | tüm maddeler | 47.418 | 6 | `1a891e4f…` | 19,7 MB | 17 sn |
| `karisim_v01` | ikisi | `--oran 0.01 --hedef 4000`, `--oran-sozluk 0.05 --hedef-sozluk 1500` | 5.500 | 15 | `e58ecfde…` | 3,1 MB | — |

## Tür dağılımı

| Üretim | Tanım | Kişi tanımı | Yer | Özet | Sözlük anlamı | Eş anlam | Zıt anlam |
|---|---|---|---|---|---|---|---|
| `vikipedi_tam` | 391.124 | 56.713 | 52.278 | 65.349 | – | – | – |
| `vikisozluk_tam` | – | – | – | – | 45.856 | 1.004 | 558 |
| `karisim_v01` | 2.576 | 401 | 464 | 559 | 1.456 | 31 | 13 |

## Notlar

- **Yer türü:** Büyük bölümü köy ve mahalle maddeleri ("X, Erzurum ilinin Pasinler ilçesine bağlı bir kırsal mahalledir"). Kalıplı ve düşük çeşitlilikte olduğu için SFT karışımında oranı düşük tutulmalı.
- **Karışım önerisi:** `karisim_v01` (5.500), elle yazılan örneklerle (yol 1) birleştirilecek dengeli bir başlangıç. Tam üretimler gerektiğinde konu ya da türe göre ek örnek seçmek için duruyor.
- **Belirlenimcilik:** Aynı döküm, aynı kod ve aynı seçeneklerle çıktı bayt bayt aynıdır (pilotta ve Vikisözlük tam üretiminde iki kez sınandı).

## Programla üretilen görevler ve biçimbilim (pilot v0.1)

| Üretim | Betik | Kaynak | Örnek | Elenen | sha256 | İki tur |
|---|---|---|---|---|---|---|
| `program_v01` | `veri_seti/sft_program.py` | yok (CC0, cevaplar kodla hesaplanır) | 2.000 | 0 (dış veri yok) | `645eb2ff…` | bayt bayt aynı |
| `bicimbilim_v01` | `veri_seti/sft_bicimbilim.py` | Vikisözlük çekim maddeleri (CC BY-SA 4.0) | 2.000 (676 fiil) | 1.524 (bkz. aşağı) | `07ea5de9…` | bayt bayt aynı |

### `program_v01`

- **Türler:** Aritmetik (toplama, çıkarma, çarpma, bölme/kalan, yüzde), birim dönüştürme (7 tür), tarih (N gün sonrası ve gün adı, iki tarih arası gün, haftanın günü), Türk alfabesine göre sıralama, sayı sıralama, sayma, JSON, numaralı liste, Türkçe büyük harf (i→İ, ı→I).
- **Sayı ekleri:** Sayının okunuşuna göre ünlü uyumu ve ünsüz benzeşmesiyle seçilir. Örnekler: 3'ün, 3'te, 40'ın, 40'ta, 100'de, 1.000.000'un. Bütün durumlar sınandı.

### `bicimbilim_v01`

- **Kapsam:** Bildirme kipi, 5 zaman, 6 şahıs, olumlu ya da olumsuz.
- **Kalıplar:**
  - İleri yön (3 kalıp): "fiilin X çekimi nedir?", "fiili 'sen' için çek", "boşluğa yaz".
  - Geri yön (2 kalıp): "'X' hangi fiilin hangi çekimidir?"
- **Çeşitlilik:** Bir fiilden en çok 3 örnek.
- **Neden 8 sözcük denetimi burada kullanılmadı:** Değerlendirme takımının `sozluk_bosluk_tr` maddeleri de aynı kalıp cümleleri içerdiği için bu denetim her örneği yakalardı. Yerine daha sıkı ve anlamlı bir sözcük denetimi kuruldu: `sozluk_bosluk_*` (v0.2, v0.3) maddelerinin başlık, aday ve bağlam sözcükleri ile `ud_morfoloji_tr` maddelerinin değişen sözcükleri ve cümle sözcükleri bir kara listeye alındı (15.117 sözcük). Çekimli biçimi, mastarı ya da gövdesi bu listede olan örnek elendi. Belebele, XCOPA ve `sonraki_cumle` için 8 sözcük denetimi ayrıca uygulandı.
- **Elenen sayıları:** Kara liste 1.458, v1 doğrulama tarafı 66, 8 sözcük denetimi 0. Fiil başına sınır yüzünden ayrıca 3.400 örnek alınmadı.
- **Not (v0.1):** Vikisözlük'te geçen her fiil kullanılıyordu; argo ya da kaba sayılabilecek birkaç fiil de vardı (örneğin "domaltmak"). Bu, v0.2'de düzeltildi.

### `bicimbilim_v02`: argo ve kaba fiil dışlama

| | v0.1 | v0.2 |
|---|---|---|
| Örnek | 2.000 | 2.000 |
| Fiil | 676 | 676 |
| sha256 | `07ea5de9…` | `8688bbd76bbb8192c0cbe4823d1e1a1f5c1ba3d082ad105a9398c5fb13e6971d` |
| Dışlama nedeniyle elenen | — | 10 |

- **Dışlama kuralı:**
  - Türkçe bölümünde bir anlamı **müstehcen, küfür, aşağılayıcı ya da hakaret** etiketli fiiller dışlanır.
  - **Bütün anlamları argo ya da kaba** etiketli fiiller dışlanır.
  - Bu kurallarla 104 fiil etiketli çıktı; bunlara Türkçe müstehcen/küfür/aşağılayıcı kategorilerindeki fiiller ve küçük bir elle kalıp (`KABA_EL`) eklenir.
- **Neden "kaba" ve "argo" yalnız bütün anlamlarda aranıyor:** "kaba konuşma" ve "argo" etiketleri "indirmek" gibi sıradan fiillerin yan anlamlarında da geçiyor. Herhangi bir anlamda aransaydı bu fiiller de elenirdi.
- **Elle kalıp:** "sıçramak" gibi masum fiilleri yakalamayacak biçimde yazıldı. "becermek" (asıl anlamı "başarmak") listede yok.
- **v0.1'den çıkan başlıklar:** domalacaklar, domalmış, domaltacaksın, domaltıyorlar, domaltıyorsun, domalıyor. Yerlerine aynı tohumla sıradaki maddeler girdi.
- **Belirlenimcilik:** İki tur bayt bayt aynı.

## Tatoeba ve Vikiveri (pilot v0.1)

| Üretim | Betik | Kaynak ve lisans | Örnek | sha256 | İki tur |
|---|---|---|---|---|---|
| `tatoeba_v01` | `veri_seti/sft_tatoeba.py` | Tatoeba, 2.000 örneğin hepsi CC BY 2.0 FR | 2.000 | `b9445c89…` | bayt bayt aynı |
| `vikiveri_v01` | `veri_seti/sft_vikiveri.py` | Vikiveri, CC0 | 2.000 | `eac64181…` | bayt bayt aynı |

- **Tatoeba, elenenler:** sahipsiz 185, uzunluk 796, Tom/Mary 478, yineleme 2, değerlendirme çakışması 0. Çeviri kalitesi değişken, Türkçe tarafta katkıcı çeşitliliği düşük. Cümle başına lisans sütunu yok; lisans, indirme sayfasının beyanı ve CC0 listesinden belirlendi.
- **Vikiveri, tekrarlanabilirlik:** Ağ yalnız `cek` adımında kullanıldı. 6.000 varlık ve 5.788 etiket önbelleğe alındı (sha256'lar manifestte); önbellek depoda değil. `uret` yalnız önbellekten çalışır. Varlıklar revizyon kimliğiyle kaydedildi ama API'den "o anki" hâliyle çekildi; önbellek kaybolursa aynı dosya yeniden çekilerek üretilemez.
- **Vikiveri, elenenler:** tür sınırı 189, yineleme 5, çakışma 0. Kurala göre hiç alınmayanlar: bitiş tarihi olan eski değerler, tek sözcüklük kişi adları, yazar ve yayım yılı, sıradağ ve bölge yükseklikleri.
- **Vikiveri, zayıflıklar:** Olgular Vikiveri'de yazdığı gibidir, ayrıca doğrulanmadı. Tartışmalı konular var (örneğin Kuzey Kıbrıs ve Kosova'nın kıtası). Bazı Türkçe etiketlerin yazımı alışılmıştan farklı (örneğin "Gietaga").

## SPDX başlıkları (2026-11-24)

- `veri_seti/sft_*.py` ve `araclar/*.py` dosyalarının ilk satırına `# SPDX-License-Identifier: GPL-3.0-or-later` eklendi. Yalnız yorum satırıdır, davranış değişmedi.
- Bundan önceki üretimlerin manifestlerindeki `kod_sha256`, başlıksız sürüme aittir. Başlıksız dosyalar `8a027ac` commit'inde (ve `vikisozluk_tam` ile `bicimbilim_v01` için daha eskisinde) durur; yeni dosyanın ilk satırı silinince aynı özet elde edilir (bu ikisi hariç).
- `sft_program.py` başlıkla yeniden koşuldu, çıktı aynı: `645eb2ff…`.

## Bilmiyorum, Aya, Dolly ve karışım v0.2 (2026-11-24)

| Üretim | Betik | Lisans | Örnek | sha256 | İki tur |
|---|---|---|---|---|---|
| `bilmiyorum_v01` | `veri_seti/sft_bilmiyorum.py` | CC0 | 500 | `4abcd05d…` | bayt bayt aynı |
| `aya_v01` | `veri_seti/sft_insan.py aya` | Apache-2.0 | 91 | `29885f43…` | bayt bayt aynı |
| `dolly_v01` | `veri_seti/sft_insan.py dolly` | CC BY-SA 3.0 | 13.386 | `cea9f26c…` | bayt bayt aynı |
| `karisim_v02` (eğitim / doğrulama) | `veri_seti/sft_karisim.py` | örnek başına | 10.826 / 554 | `ab96152b…` / `166cfde1…` | bayt bayt aynı |
| `karisim_v02_bpe` | `veri_seti/sft_kodla.py` | örnek başına | 607.988 token (326.632'si cevap) | manifestte | bayt bayt aynı |

- **Bilmiyorum, ad denetimi:** Uydurma ad ve sözcüklerin hiçbiri trwiki dökümünün 657.578 maddesinde (başlık, yönlendirme, metin) ve Vikiveri önbelleğinde geçmedi (`bilmiyorum_tara.json`). Yapay eser adları yalnız başlıklarla karşılaştırıldı. Vikipedi'de olmayan gerçek adlar çakışabilir; cevaplar "böyle biri yok" demez, "bilgim yok" der.
- **Aya Türkçe özgün:** 3.055 örneğin 2.725'i tek bir kullanıcıdan ve cevaplar açıkça web sayfalarından kopya (banka ve kurum siteleri, sözlükler, "tıklayınız"). Kümenin Apache-2.0 lisansı bu metinlerin hakkını vermeyeceği için dışlandı. Kalan 330'dan uzun (> 40 sözcük) cevaplar, çoktan seçmeli sorular, YZ kuşkusu taşıyanlar, şarkı sözleri ve ünlülerin çocuklarını soranlar da elendi: 91 kaldı. Kalanlar tek tek okunmadı. **Karışıma alınmadı** (Özcan'ın kararı, 24 Kasım 2026): köken kuşkusu 91 örneğin katkısına değmiyor. Süzgeç betiği ve manifesti kayıt olarak duruyor; Aya'lı ilk karışım `2ff90f9` commit'indeydi (10.915 / 556). Aya'sız karışım, öncekinden Aya satırları çıkarılınca kalanla aynı.
- **Dolly:** Dolly'nin veri kartı, çalışanlara üretken YZ kullanmamalarının söylendiğini yazar; uyulduğu doğrulanamaz. YZ izi 34, çakışma 55, uzun 1.317 örnek elendi. Wikipedia bağlamları CC BY-SA 3.0.
- **Karışım:** Doğrulama bölümü grup düzeyinde (madde, fiil, varlık, çeviri çifti, Dolly bağlamı) ve tohuma bağlı; oranlar değişse de bir grup taraf değiştirmez. İngilizce Dolly payı örnekte %9, cevap tokenında %22 (kayıp cevap tokenında hesaplandığı için bu oran asıl etkidir). Vikipedi özetleri %1,4.
- **Boyut ve kalite:** 10.826 örnekten 1.000'i insan yazımı (Dolly, İngilizce); Türkçe insan yazımı yok, kalan şablon ya da program. Kalite tek tek okunarak denetlenmedi.

## Karışım v0.3 (2026-11-24)

Pilot 2'nin gösterdiği eksiklere karşı. v0.2 dosyaları değişmedi (`sft_karisim.py` yeni haliyle v0.2'yi aynı üretiyor).

| Üretim | Betik | Lisans | Örnek | sha256 |
|---|---|---|---|---|
| `program_v02` | `sft_program.py` | CC0 | 2.000 | `ea5cd82a…` |
| `ilkokul_v01` | `sft_ilkokul.py` | CC0 | 2.600 | `67efcb63…` |
| `okuma_v01` okuma / tanınan | `sft_okuma.py` | CC BY-SA 4.0 | 2.400 / 1.000 | `af38f0b7…` / `260444c0…` |
| `cumle_v01` | `sft_cumle.py` (Tatoeba) | CC BY 2.0 FR | 500 | `e595e8d8…` |
| `karisim_v03` eğitim / doğrulama | `sft_karisim.py` | örnek başına | 13.820 / 714 | `1f6c7c89…` / `be25c5e0…` |

Hepsi iki turda bayt bayt aynı.

- **program_v02:** yüzde eki düzeltildi ("yüzde 50'si"); 2.000 örnekten 15'i değişti, rastgele akış aynı.
- **ilkokul:** 1-3 basamaklı işlemler (bir kısmı ara adımlı), sözlü problemler, birim, takvim, sayı okuma; yapılabilir küçük istekler (mesaj, liste, "üç meyve say"). Cevaplar hesaplanır ya da boşluk doldurmalı kalıptan gelir. Kalıplar YZ yardımıyla yazılmış kodun parçasıdır; dil modeli örnek üretmedi. Mesaj kalıpları (249 örnek) bu nedenle insan yazımı sayılmaz.
- **okuma:** Vikipedi giriş paragrafı ve programla kurulan soru; cevap paragraftan çıkarılır (tarih, yer, il/ilçe, yıl cümlesi, boşluk doldurma). havuzdaki 2.400 sorunun 347'si (karışımda 279) "metinde yok" sorusu; bunlar yanlış olabilir, çünkü denetim yalnız kalıplara bakıyor.
- **taninan:** bilmiyorum kalıplarının bir kısmı, gelen bağlantısı en az 150 olan gerçek kişi ve yerlerle; aşırı redde karşı. Mahalle, köy ve bucaklar elendi (gezinme kutuları yüzünden bağlantıları çok görünüyor); 1.000 örneğin 927'si kişi, 73'ü yer, yerler arasında birkaç yanlış tür kalmış olabilir. İlk hali (`c2122c7`) bu elemeyi içermiyordu. Bedeli: bilinmeyen adlarda uydurmayı artırabilir.
- **cumle:** "İçinde X geçen bir cümle yaz"; cevap Tatoeba'dan insan yazımı cümle. Çeviri kokan cümleler var.
- **bilmiyorum payı:** %4,4'ten %1,6'ya indi (476 → 220); "metinde yok" örnekleri ayrıca.
- **Kesik cevaplar:** cümle bölücünün "II." ve "ö." gibi yerlerde kestiği 77 cevap bu karışımdan elendi; v0.1 ve v0.2'de duruyor.
- **Pilot istemleri:** karışımda birebir yok (`disla`).
- **Not:** v0.3'ün doğrulama kaybı v0.2'ninkiyle karşılaştırılamaz, küme farklı. v0.2 doğrulama talimatlarının hiçbiri v0.3 eğitiminde yok.

## Kalıp kimlikleri (2026-11-24)

`sft_ilkokul.py`, `sft_bilmiyorum.py` ve `sft_okuma.py` artık `--kaliplar` ile insan yazımı kalıp alabilir. Dosya verilmediğinde ilkokul (`67efcb63…`) ve bilmiyorum (`4abcd05d…`) çıktıları yeniden koşularak aynı bulundu; okuma yeniden koşulmadı. Manifestlerdeki `kod_sha256` önceki commit'lere aittir. Kalıp listesi: `veri_seti/sft_ai_kaliplari.json`.

## Karışım v0.3b (2026-11-24)

v0.3'ten, cevabı YZ yardımıyla yazılmış kalıplardan kurulan örnekler çıkarıldı (Özcan'ın kararı): mesajlar 204, bilmiyorum 220, "metinde yok" 279; doğrulamada 41. Kalan 13.117 + 673 örnek v0.3'ün birebir alt kümesi. sha256: eğitim `2f192e0c…`, doğrulama `6d56a0b9…`; iki tur bayt bayt aynı.

- **Sınır:** Çıkarılanlar cümle düzeyindeki kalıplardır. "36 − 16 = 20. 20 çiçek kaldı.", "Ölüm yeri: …", "… kelimesinin anlamları:" gibi değeri hesaplanan ya da kaynaktan gelen cevapların kısa sarmalayıcı sözleri duruyor; tam liste `veri_seti/sft_ai_kaliplari.json` içinde (tur "ornek"). İstem kalıplarının hepsi YZ yardımıyla yazılmıştır.
- **Sonuç:** karışımda artık hiç "bilmiyorum" örneği yok; modelin bilmediğini söylemesi beklenmemeli.
- **Yedek:** özel depoda `sft-veri-v03` ön sürümü (yalnız v0.3b ve kodlanmış hali).
- **İkinci istem kümesi:** `egitim/sft/istemler_pilot2.py` (36, v0.3'ten sonra yazıldı); temel model cevapları `sonuclar/sft_pilot/pilot1/taban2_1234.jsonl`.

## Karışım v0.4 (2026-11-25; hazırlık, eğitim koşulmadı)

Kur: `bash ozgur-yapay-zeka/egitim/sft/kur_v04.sh <cikti> [kalip_yazimlari.json|-] [cevaplar.jsonl|-]` (odak kökünden; insan girdileri isteğe bağlı, sonradan gelince aynı komut). İki tur bayt bayt aynı: eğitim 14.300 `e209b852…`, doğrulama 739 `358a38ca…`. v0.3b'nin eğitim kümesi yeni betikle hâlâ aynı üretiliyor; v0.3b doğrulama talimatlarının hiçbiri v0.4 eğitiminde yok.

- **Elenen (havuzda):** kalıplaşmış Vikipedi maddeleri 1.053 (mahalle/köy/ilçe, familya/cins, gökcismi, "civil parish", "şu anlamlara gelebilir"), "Mahallenin ilçedeki yeri" kalıntısı 1 (kalanları zaten şablona takıldı), bozuk Vikisözlük 55 (işaret/HTML kalıntısı, kendini tanımlayan, boş), YZ yazımı cevap kalıpları 617, kaynaklar arası yineleme 138, kesik cevap 77, telaffuz 45. Şablon eleme listesi elle yazılmış düzenli ifadelerdir; kalanlarda familya/köy geçen 45 vikipedi_tanim örneği var (ör. "Ağaçkakan…"), çoğu gerçek tanım.
- **Yeni kaynak `adim_v01`** (2.500, CC0, `48554f26…`): toplama, çıkarma, çarpma, bölme, yüzde ve birim için ara adımlı cevaplar. Cevaplardaki 4.603 "a op b = c" eşitliğinin hepsi bağımsız ayrıştırmayla doğru bulundu. Çarpım tablosu kapsanır; ölçüm istemleri birebir yok ama aynı sayı çiftleri (7 × 8, 9 × 6, 64 + 29 …) başka sözlerle geçebilir.
- **Şablon denetimi:** Dolly dışı 13.300 + 687 örnek şablonuna tam uyuyor (`sft_yeniden_yaz.py denetle`).
- **İnsan girdileri:** `sft_insan_ekle.py`; kalip_yazimlari.json biçimi `{kimlik: [{metinler, yazar, yazar_kimligi, lisans, zaman}]}`, aynı kalıba birden çok yazar olabilir (metinler birleşir, örnek başına yazar `kalip_yazari`nda). Cevaplar `insan_cevap` olarak eklenir. CC0-1.0, CC BY 4.0, CC BY-SA 4.0 dışındakiler, telefon/bağlantı/e-posta taşıyanlar, yinelenenler atlanır; sayaçlar manifestte. Cevap dosyası cevap_defteri.jsonl: gorev, grup, istem, istem_ozgun, cevap, yazar, yazar_kimligi, lisans, yontem, zaman; talimat = istem (yazarın yeniden yazdığı ya da özgün). Yer tutucu tutmayan, boş ya da bilinmeyen kimlikli kalıplar durdurmaz, atlanıp sayılır. Uydurma dosyalarla uçtan uca ve iki tur aynı olarak sınandı; gerçek dosyayla henüz koşulmadı.
- **Config:** `config_pilot4_gpu.json` (1 devir, LR 5e-5 → 5e-6). İleride değerlendirme sonrasında kullanılacak.
