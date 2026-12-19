<!--
SPDX-FileCopyrightText: 2026 Özcan Oğuz
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Özgür Yapay Zeka Tanımı (Taslak 0.2)

> **Bu bir taslaktır ve yoruma açıktır.** Görüş ve itirazlarınızı depoda bir konu (issue) açarak iletebilirsiniz. 1.0 sürümü, gelen geri bildirimler işlendikten sonra yayımlanacak.

*Sürüm 0.2 (29 Kasım 2026):* platformlar arası ölçüt ±2σ yerine %95 kestirim aralığı oldu ve birincil ölçüt ilan ediliyor. İstatistiksel uyumun kaynak doğrulaması olmadığı ve özel mülk matematik kütüphanesi notu eklendi. *Sürüm 0.1:* 8 Ekim 2026.

Bir yapay zeka sistemi, kullanıcılarına onu çalıştırma, inceleme, değiştirme ve paylaşma özgürlüklerini **ve bu özgürlükleri anlamlı kılan her şeyi** (eğitim verisi dahil) veriyorsa özgürdür. Bu taslak, FSF'nin özgür yazılım tanımını temel alır. OSI'nin Açık Kaynak Yapay Zeka Tanımı'nı (OSAID 1.0) yalnız karşılaştırma için kullanır.

## Amaç ve kapsam

Özgür yazılımda kullanıcıyı özgür kılan şey ikili dosya değil, kaynak koddur. Yapay zekada model ağırlıkları ikili dosyaya benzer: çalıştırılabilir, ama tek başına incelenemez ve kökten değiştirilemez. Bu yüzden ağırlıkları özgür bir lisansla yayınlamak, sistemi özgür yapmaya yetmez.

Bu tanım şunlara uygulanır:

- Dil modelleri ve diğer makine öğrenmesi modelleri (görüntü, ses, çok kipli)
- Bu modelleri içeren uygulamalar ve servisler
- İnce ayar (fine-tuning) ile türetilmiş modeller

Tanımın ikinci bir işlevi de var: aynı projede yürüyen tekrarlanabilir dil modeli eğitimi, kendini bu tanımın ölçütleriyle sınıyor.

## Dört özgürlük, yapay zeka için

FSF'nin dört özgürlüğü aynen korunur. Değişen, her birinin ön koşuludur.

| Özgürlük | Özgür yazılımda | Özgür yapay zekada | Ön koşul |
|---|---|---|---|
| 0. Çalıştırma | Programı her amaçla çalıştırmak | Modeli her amaçla, kullanım kısıtlaması olmadan çalıştırmak | Ağırlıklar, çıkarım (inference) kodu, tokenizer |
| 1. İnceleme ve değiştirme | Kaynak kodu inceleyip istediğin gibi değiştirmek | Modelin nasıl oluştuğunu incelemek, yeniden eğitmek, verisini ve mimarisini değiştirmek | Eğitim verisi, veri işleme kodu, eğitim kodu, yapılandırma |
| 2. Paylaşma | Kopyaları dağıtmak | Modeli ve tüm bileşenlerini yeniden dağıtmak | Tüm bileşenlerin dağıtımına izin veren lisanslar |
| 3. Değiştirilmiş sürümü paylaşma | Değiştirilmiş sürümü dağıtmak | İnce ayarlı ya da yeniden eğitilmiş modeli dağıtmak | 1 ve 2'deki her şey |

Üç yorum kuralı bu tabloyu tamamlar:

1. **Kullanım kısıtlaması yoktur.** "Ahlaki kullanım" maddeleri içeren lisanslar (RAIL ailesi, Llama lisansları gibi) özgürlük 0'ı ihlal eder. Zararı önlemenin yolu lisans değil, yasa ve kamu denetimidir. Bu, FSF'nin yazılımdaki tutumunun aynısıdır.
2. **İncelemek, ağırlıklara bakmak değildir.** Özgür yazılımda kaynak kod "değişiklik yapmak için tercih edilen biçim"dir. Bir modelde bu biçim, modeli sıfırdan üretmeye yetecek her şeydir: veri, kod ve tarif. Yalnız ağırlıkları veren bir model, yalnız ikili dosya veren bir programa denktir.
3. **İnce ayar, tam değiştirme değildir.** Ağırlıklar üzerinde ince ayar yapmak mümkündür. Ama öğrenilmiş bir davranışı ya da veri kaynaklı bir önyargıyı kökünden kaldırmak verisiz yapılamaz. Bu yüzden özgürlük 1, eğitim verisine erişimi gerektirir.

## Bir yapay zeka sisteminin kaynağı

Bir sistemin özgür sayılması için aşağıdaki bileşenlerin tamamı özgür lisansla ve gerçekten erişilebilir biçimde yayınlanmalıdır. "Zorunlu" sütunundaki tek bir eksik, sistemi özgür olmaktan çıkarır.

| Bileşen | İçerik | Zorunlu mu | Hangi özgürlük için |
|---|---|---|---|
| Eğitim verisi | Ön eğitim, ince ayar ve tercih (RLHF/DPO) verisinin kendisi; yalnız tarifi değil | Evet | 1, 3 |
| Veri işleme kodu | Toplama, filtreleme, tekilleştirme, karışım oranları | Evet | 1, 3 |
| Tokenizer | Sözlük, birleştirme kuralları ve onu üreten kod | Evet | 0, 1 |
| Eğitim kodu | Mimari, optimizasyon, dağıtık eğitim betikleri | Evet | 1, 3 |
| Eğitim yapılandırması | Hiperparametreler, tohum (seed) değerleri, veri sırası, ortam tanımı | Evet | 1 |
| Ağırlıklar | Son model ve ara kontrol noktaları (checkpoint) | Son model evet, ara noktalar önerilir | 0, 2 |
| Çıkarım kodu | Modeli çalıştırmaya yeten kod | Evet | 0 |
| Değerlendirme | Testler, ölçütler ve bunları çalıştıran kod | Evet | 1 |
| Belgeler | Model kartı, veri kartı, bilinen sınırlamalar | Evet | 1 |
| Eğitim kayıtları | Kayıp eğrileri, donanım, süre, enerji | Önerilir | 1 |

**Veri neden zorunlu?** Veriyi vermeyip yalnız betimlemek, bir programın kaynak kodu yerine "kodun ne yaptığını anlatan bir belge" vermeye benzer. Bu taslak bunu yeterli saymaz.

**Verinin kendisi dağıtılamıyorsa** (örneğin kişisel ya da tıbbi veri) sistem özgür sayılmaz. Bu, kötü niyet varsayımı değildir: özgür yazılımda da dağıtılamayan bir kaynak dosyası programı özgür yapmaz. Ara bir derece yoktur. Bir sistem ya özgürdür ya değildir; ağırlıkları açık olsa bile "kısmen özgür" denmez.

## Tekrarlanabilirlik

Özgür bir model, yayınlanan bileşenlerden başka bir kişi tarafından yeniden üretilebilmelidir; aksi halde "kaynak" gerçekten kaynak değildir. Taslak, ilan edilen bir referans platformda bit düzeyinde aynı sonucu şart koşar: aynı girdi her seferinde aynı ağırlıkları ve aynı çıktıyı üretmelidir.

1. **Süreç tekrarlanabilirliği:** Yayınlanan veri, kod ve yapılandırma ile eğitim baştan sona eksiksiz çalıştırılabilir. Gizli bir adım, elle yapılmış bir düzeltme ya da kayıp bir dosya yoktur.
2. **Referans platformda bit düzeyinde eşitlik (zorunlu):** Model kartı bir referans platform ilan eder. Bu beyan işlemci mimarisini, yazılım ortamını ve sürümlerini, iş parçacığı sayısını, bit aynılığı için gereken ortam ayarlarını ve ısıtma adımlarını içerir. İş parçacığı sayısı değişince toplama sırası ve dolayısıyla ağırlıklar değişir. Kütüphanelerin tembel başlatması da ilk çağrıda farklı kod yolu seçebilir. Bu platformda aynı komut, her çalıştırmada aynı SHA-256 özetli ağırlıkları üretir.
3. **Başka platformlarda istatistiksel uyum:** Farklı bir mimaride (örneğin x86 yerine ARM) kayan nokta işlemleri son basamaklarda ayrışır. Bu yüzden orada bit eşitliği değil istatistiksel uyum aranır.
   - Bütün ölçütler, modelle birlikte yayımlanan ve özet değeriyle (hash) tanımlanan sabit doğrulama alt kümelerinde hesaplanır.
   - Model kartı birincil ölçütü ilan eder: bu alt kümelerde doğrulama kaybı. Diğer ölçütler yalnız bilgi içindir.
   - Özgün model referans platformda en az 5 farklı tohumla eğitilir. Bu koşuların ortalaması x̄, örneklem standart sapması s'dir.
   - Başka platformdaki koşu iki koşulla geçer. Birincisi, birincil ölçüt %95 kestirim aralığı x̄ ± t(n−1; 0,975) · s · √(1 + 1/n) içinde kalmalıdır; 5 tohumda bu aralık yaklaşık x̄ ± 3,04 s'dir. İkincisi, aynı tohumlu referans koşusundan en çok %1 ayrılmalıdır. %1 sınırı istatistiksel bir test değil, bir mühendislik toleransıdır.
   - Yayımlanan modeli 5 kez eğitmek pratikte mümkün değilse, tohumlar ve platformlar arası kontrol model kartında beyan edilen bir vekil modelde yapılabilir. Vekil aynı kod, veri ve ayarlarla eğitilir; yayımlanan modelden yalnız boyut ve eğitim uzunluğunda ayrılır.
   - Mümkün olduğunda yayımlanan model de ikinci bir platformda aynı tohumla bir kez yeniden eğitilir ve %1 içinde kalmalıdır.

**Neden ±2σ değil?** Önceki taslak x̄ ± 2s kullanıyordu. 5 tohumla hem ortalama hem sapma tahmin edildiği için bu aralık dar kalır. Referans platformun kendi sağlam koşularının yaklaşık %14'ünü reddeder, oysa hedeflenen oran %5'tir. Kestirim aralığı bu belirsizliği hesaba katar. Daha önce 3 tohum isteniyordu. v0'da 3 tohumun sapmayı küçük tahmin ettiği görüldü; tohuma bağlı doğrulama alt kümesi ise sapmayı yaklaşık 4 kat büyütüyordu.

**İstatistiksel uyum, kaynak doğrulaması değildir.** Bu kontrol, tarifin başka donanıma taşındığını gösterir. Yayımlanan bileşenlerin modelin gerçek kaynağı olduğunu göstermez. v0 deneylerinde üç değişiklik bu kontrolü geçti: belgelerin %1'ini çıkarmak, öğrenme hızını %10 artırmak ve veriye 1.000 yabancı satır eklemek. Üçünü de yalnız ağırlık özeti yakaladı. Kaynağın doğrulanması yalnız referans platformdaki bit düzeyinde eşitliğe dayanır.

Bit düzeyinde eşitlik şöyle sağlanır:

- Tüm rastgelelik tek bir tohumdan türetilir. Veri karıştırma ve eğitim/doğrulama bölmesi de bu tohuma ya da içeriğin özetine bağlıdır.
- Deterministik algoritmalar zorunlu kılınır (PyTorch'ta `torch.use_deterministic_algorithms(True)`). Birleştirilmiş (fused) ve atomik toplama kullanan çekirdekler kapatılır.
- İş parçacığı sayısı, toplu iş (batch) boyutu ve hassasiyet (örneğin float32) sabittir. Bunlar değişince toplama sırası, dolayısıyla sonuç değişir.
- Yazılım ortamı sürümleriyle sabitlenir (konteyner, Nix ya da Guix).
- Her veri dosyasının ve her kontrol noktasının SHA-256 özeti yayınlanır.
- Eğitimi iki kez çalıştırıp özetleri karşılaştıran tek bir doğrulama betiği bulunur.

**Çıkarımda aynı girdi, aynı çıktı:** Model, referans platformda aynı istem için her seferinde aynı metni üretmelidir. Bunun için kod çözümü (decoding) ya açgözlü (greedy) yapılır ya da örnekleme sabit bir tohumla yapılır. Toplu iş boyutu da sabit tutulur, çünkü aynı istem farklı boyutta bir toplu işte farklı sonuç verebilir.

## Lisans ve araç zinciri

Her bileşen, türüne uygun ve dört özgürlüğü tanıyan bir lisansla yayınlanır. "Ticari olmayan" (NC), "türetilemez" (ND) ya da kullanım kısıtlamalı lisanslar kabul edilmez.

| Bileşen | Kabul edilen örnekler | Kabul edilmeyen örnekler |
|---|---|---|
| Kod | GPLv3, AGPLv3, LGPL, Apache-2.0, Expat (MIT) | SSPL, BSL, "source available" lisanslar |
| Veri | CC0, CC BY, CC BY-SA, ODbL, kamu malı | CC BY-NC, CC BY-ND, kullanım şartnamesiyle sınırlı veri |
| Ağırlıklar | GPLv3, Apache-2.0, CC BY-SA, CC0 | OpenRAIL, Llama lisansı, Gemma şartları |

**Kişisel veri:** KVKK, GDPR ve uygulanacak diğer mevzuat neye izin veriyorsa o geçerlidir. Mevzuat verinin yeniden dağıtılmasına izin vermiyorsa o veri eğitimde kullanılmaz, çünkü dağıtılamayan veri sistemi özgür olmaktan çıkarır.

**Sentetik veri:** Başka bir modelin ürettiği veri, ancak o modelin çıktı koşulları bu veriyi yukarıdaki özgür lisanslardan biriyle yayınlamaya izin veriyorsa kabul edilir. Çıktıların başka modelleri eğitmekte kullanılmasını yasaklayan ya da kısıtlayan koşullar kabul edilmez.

**Copyleft önerilir, zorunlu değildir.** Özgür yazılımda olduğu gibi hem copyleft olmayan hem copyleft lisanslar özgürdür. Ancak modellerin ince ayarlı türevleri kolayca kapalı hale getirilebildiği için bir proje kendi modeli için copyleft bir lisansı tercih edebilir.

**Araç zinciri:** Eğitim ve çıkarım, en az bir tamamen özgür yazılım yolu ile yapılabilmelidir (örneğin CPU üzerinde ya da AMD ROCm ile). CUDA veya Apple Metal gibi özel araçlar hızlandırma için kullanılabilir, ama sistemin tek yolu olamaz. Bu, GPL'deki "sistem kütüphanesi" istisnasının karşılığıdır. Özel mülk bir matematik kütüphanesine (örneğin Intel oneMKL) bağlı bir CPU derlemesi tamamen özgür bir yığın sayılmaz.

**Uzaktan servis:** Model yalnız bir API arkasından sunuluyorsa kullanıcı hiçbir özgürlüğe sahip değildir. AGPL'nin mantığıyla, servis olarak sunulan özgür bir modelin kullanıcıları bileşenlere erişebilmelidir.

## OSI Açık Kaynak Yapay Zeka Tanımı ile farkı

Temel ayrılık eğitim verisindedir. [OSAID 1.0](https://opensource.org/ai/open-source-ai-definition) (28 Ekim 2024) verinin kendisini değil, yalnız "veri bilgisini" ister; bu taslak verinin kendisini ister. Diğer konularda iki tanım büyük ölçüde örtüşür.

| Konu | OSAID 1.0 | Bu taslak |
|---|---|---|
| Dört özgürlük | Kullanma, inceleme, değiştirme, paylaşma | Aynı (FSF numaralandırmasıyla) |
| Eğitim verisi | Ayrıntılı betimleme yeterli; kamuya açık ve ücretli üçüncü taraf verisinin listesi istenir | Verinin kendisi özgür lisansla yayınlanmalı |
| Paylaşılamayan veri | Betimlenmesi koşuluyla kabul edilir | Sistemi özgür olmaktan çıkarır |
| Ücretli veri | Nereden alınacağı ve ücreti belirtilirse kabul edilir | Yeniden dağıtılamıyorsa kabul edilmez |
| Kod | Eğitim ve çalıştırma için eksiksiz kaynak kod | Aynı, ek olarak tamamen özgür bir araç zinciri yolu |
| Parametreler | Ağırlıklar; ara kontrol noktaları ve optimizer durumu örnek olarak anılır | Son ağırlıklar zorunlu, ara noktalar önerilir |
| Tekrarlanabilirlik | "Esasen eşdeğer bir sistem" kurulabilmesi | Referans platformda bit düzeyinde eşitlik zorunlu; diğer platformlarda %95 kestirim aralığı ve %1 |
| Copyleft | Lisans izin verebilir, şart değil | Aynı; proje modeli için tercih edilebilir |

**Ne alıyoruz:** OSAID'in bileşen listesi (veri bilgisi, kod, parametreler) ve "bileşenlere tek tek de uygulanır" ilkesi bu taslakta korunur. OSAID'in veri betimleme gereksinimleri de veri kartı için iyi bir şablondur.

**Neden ayrılıyoruz:** Veri betimlemesiyle "esasen eşdeğer" bir sistem kurmak, pratikte aynı veriyi yeniden toplamak demektir. Bu da çoğu kullanıcı için imkansızdır. Böylece özgür yazılımın reddettiği "çalıştırabilirsin ama yeniden üretemezsin" ilişkisi geri gelir.

## Bir model için kontrol listesi

Bu tanıma göre özgür sayılmak isteyen bir model, yayınlanmadan önce aşağıdaki maddelerin tamamını karşılamalıdır.

- [ ] Tüm eğitim verisi CC0, CC BY, CC BY-SA, ODbL ya da kamu malı; her kaynağın lisansı veri kartında yazılı. Sentetik veri varsa onu üreten model ve çıktı koşulları da yazılı.
- [ ] Veri, kalıcı bir adreste ve dosya özetleriyle yayınlandı.
- [ ] Veri işleme, tokenizer, eğitim, çıkarım ve değerlendirme kodu özgür lisansla depoda.
- [ ] Yazılım ortamı sabitlendi (konteyner, Nix ya da Guix).
- [ ] Tohum değerleri, hiperparametreler ve veri sırası yapılandırmada kayıtlı.
- [ ] Eğitim en az bir kez tamamen özgür bir yığında (CPU ya da ROCm) çalıştırıldı.
- [ ] Bağımsız bir yeniden eğitim, referans platformda aynı ağırlık özetini verdi.
- [ ] Ağırlıklar ve ara kontrol noktaları özgür lisansla yayınlandı.
- [ ] Model kartı ve veri kartı yazıldı (sınırlamalar, donanım, süre, enerji dahil).

## Açık sorular

- **Uyum:** FSF'nin bu konudaki güncel tutumu ve Debian'ın makine öğrenmesi modelleri üzerine tartışmaları henüz ayrıntılı karşılaştırılmadı; bir sonraki taslakta ele alınacak.

## Kaynaklar

- [The Free Software Definition](https://www.gnu.org/philosophy/free-sw.html), Free Software Foundation
- [The Open Source AI Definition 1.0](https://opensource.org/ai/open-source-ai-definition), Open Source Initiative
