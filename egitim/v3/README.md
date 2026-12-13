# v3 eğitimi: 218M, 10 milyar token

- **Model:** 218M (L16, d1024, 16 kafa), sözlük 16.384 (`bpe16k_v3_tr6`), bağlam 2048, **QK-norm** (`qk_norm: true`). Parametre sayısı 220.420.096: konum gömmesi 2048 olduğu için hız testindeki 218.580.992'den fazla, QK-norm da blok başına 2 × 128 parametre ekliyor.
- **Veri:** veri-v3-tr6 (`veri_bpe`, manifest `55f97edb…`), 21,54 milyar token. Her başlangıç ve sürdürmeden önce `dogrula_veri.py` ile manifest, 7 veri dosyası ve 4 pencere listesi doğrulanır.
- **Adım:** Mikro toplu iş 8 × biriktirme 8 × 2048 = 131.072 token. 76.294 adım ≈ 10,0 milyar token.
- **Öğrenme oranı:** 2000 adım ısınma, kosinüsle 2e-4'ten 2e-5'e (alt sınır tepenin %10'u). AdamW (0,9, 0,95), ağırlık sönümü 0,1, gradyan kırpma 1,0.
  - İlk deneme tepe 4e-4 ile 6.500. adımdan sonra kararsızlaştı ve durduruldu: `deneme1_lr4e4/`.
  - İkinci deneme tepe 2e-4 ile kayıp bozulmadan durduruldu: 5.000. adımdan sonra gradyan normu üstel büyüyordu, nedeni 1. blokta q ve k'nın büyümesi (dikkat logitleri). Bkz. `deneme2_lr2e4/`. Üçüncü deneme aynı LR ile, QK-norm eklenerek sıfırdan başladı.
- **Kesinlik:** `--bf16`, ağırlıklar ve AdamW durumu fp32; SDPA flash (deterministik yol).
- **Tohum:** 1234. Toplu iş konumları sabit tohumlu CPU üretecinden.
- **Kod ve kayıt:** `egit_gpu_v3.py` (966e622'ye ek olarak `log.jsonl`'a her adımda kırpmadan önceki gradyan normu `grad_norm` yazılır; sonucu değiştirmez, 24M v2 sınamasında ağırlık özeti yine `f7b37b34…`). Kod ve config özetleri `SHA256SUMS` dosyasında.
- **Kontrol noktası:** Her 1000 adımda `ckpt.pt` (sürdürmek için). Ağırlık kopyası (`--sakla`; sonucu etkilemez) ilk 20.000 adımda her 2.500 adımda, sonra her 10.000 adımda.
- **Klasörler:** `odak/kosu_v3_218m_qkn_{kisa_a,kisa_b,1234,1234b}`.
- **q/k izleme:** Her ağırlık kopyası için `qk_izle.py` blok başına q, k ve v normlarını, en büyük kafa normlarını ve q_ln/k_ln kazançlarını koşu klasöründeki `qk_izle.jsonl`'a yazar.
- **Koşu:** `nohup nice -n 19 bash ozgur-yapay-zeka/egitim/v3/kos_v3.sh >> kosu_v3.log 2>&1 &` (odak/ kökünden). Kesilirse aynı komutla sürer.
  1. 200 adımlık kısa koşu × 2, her adımda ağırlık özetiyle; aynıysa tam koşuya geçilir.
  2. Tam koşu `kosu_v3_218m_1234`.
  3. Sabit v3 pencereleri (`sabit_v3.py`: egitim_ici, son_tr, son_en, son_kod; 256 token, CPU fp32, v2 ile aynı yöntem).
  4. Aynı config ve tohumla `kosu_v3_218m_1234b`.
  5. Ağırlık özeti ve `log.jsonl` bit düzeyinde karşılaştırılır.
- **Sonuç (3 Aralık 2026):** 1234b, 1234 ile bit düzeyinde aynı. 1234b dört kez kesilip sürdürüldü. Ağırlık özeti `df0ebf46…`, `log.jsonl`, ara ağırlık kopyaları ve sabit pencereler aynı. Ayrıntılar: `sonuc_1234/`, `sonuc_1234b/`.
- **Bekçi (`bekci.py`, 2 dakikada bir):** Kayıp ya da gradyan normu NaN/sonsuz olursa veya son 200 adımın ortalaması o ana kadarki en iyi 200 adımlık ortalamayı 0,5'ten fazla aşarsa koşuyu durdurur. Yalnız log'u okur, sonuca dokunmaz.

## Model kartı için: mimari fark (v2 → v3)

- **QK-norm:** v3, v2'deki GPT mimarisine tek bir ek yapar. Her dikkat bloğunda q ve k, kafa başına (64 boyut) ayrı bir LayerNorm'dan geçirilir; LayerNorm'lar öğrenilebilir kazanç ve sapma içerir. Bunun dışında katmanlar, bağlı çıktı katmanı, GELU MLP ve önceden LayerNorm düzeni v2 ile aynı.
- **Neden:** QK-norm olmadan iki deneme, dikkat logitlerinin büyümesi yüzünden kararsızlaştı (`deneme1_lr4e4/`, `deneme2_lr2e4/`). Bu, büyük dil modellerinde bilinen bir sorundur (Dehghani vd. 2023, *Scaling Vision Transformers to 22 Billion Parameters*; Wortsman vd. 2023, *Small-scale proxies for large-scale Transformer training instabilities*).
- **Eski davranışla uyum:** `qk_norm` kapalıyken (v2 config'leri) kod önceki sürümle bit düzeyinde aynı sonucu verir. 24M v2 sınaması `f7b37b34…`; 218M bf16'nın ilk 20 adımında kayıplar ve gradyan normları kısa koşu A ile aynı.
- **Diğer v2'den farklar:** bağlam 256 → 2048, sözlük `bpe16k_v2` → `bpe16k_v3_tr6`, fp32 → bf16 (ağırlıklar ve AdamW fp32), SDPA math → flash (deterministik yol), tepe LR 6e-4 → 2e-4, 131.072 token/adım.
