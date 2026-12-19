# Kod modeli SFT (talimat ince ayarı) hazırlığı, 4 Aralık 2026

Hedef: Spark'ta eğitilen 235M kod modeli (kod-v1, 38.150 adım, bitiş ~10 Aralık) biter bitmez SFT'yi aynı makinede
koşabilmek. Model yalnız FIM ile kod tamamlıyor; SFT ona "açıklamadan kod yazma" ve "açıklamadan komut bulma"
öğretecek. Bu boyutta sohbet ya da genel asistan beklenmiyor.

## Biçim

Yeni özel token yok, sarmalayıcı cümle yok. Ön eğitimdeki belge biçiminin aynısı (`<|file_sep|>yol\n metin`):

```
<|file_sep|>istek.md\n{istek}\n<|file_sep|>{yol}\n{onek}  ->  {cevap}\n<|endoftext|>
```

Kayıp yalnız cevap ve `<|endoftext|>` üzerinde. `yol` gerçek dosya adı (`two_fer.py`, `linux/tar.sh`); dil dosya
uzantısından anlaşılır. llama.cpp/Ollama'da ham istemle aynen kullanılır. `onek` boş değilse modelin yazmaya
başlayacağı dosya öneki verilmiş olur (HumanEval biçimi).

## Veri (çekirdek; hepsi insan yazımı, örnek başına lisans ve atıf)

| Kaynak | Lisans | Örnek | Not |
|---|---|---|---|
| tldr-pages `152f82ea` | CC BY 4.0 | 35.834 (Türkçe 2.204) | açıklama → komut; `{{[-o\|--output]}}` → `--output` |
| Exercism 6 dil izi + problem-specifications | Expat (MIT) | 675 eğitim, 145 ayrılmış | alıştırma metni → örnek çözüm; ayrılmış alıştırmalar tüm dillerde dışarıda |
| Debian copyleft olmayan Python (kod-v1 kaynağı) | Expat (MIT)/BSD/Apache-2.0/ISC/CC0 | en çok 60.000 (Z240'ta üretilecek) | docstring → fonksiyon (yaz) ya da imza+docstring → gövde; paket başına ≤40 |
| Ön eğitim tekrarı (kod-v1 train.bin) | kod-v1 ile aynı | kayıp token'larının %20'si | 1025 token'lık pencereler, yarısı FIM (SPM); FIM yeteneği unutulmasın |

Elenenler: dil modeli üretimi setler (Magicoder, Evol-Instruct, Code Alpaca), makine çevirisi, GFDL (Rosetta Code),
NC. 13-gram süzgeci: değerlendirme kümeleriyle 13 sözcüklük ortak dizisi olan eğitim örneği atılır
(Exercism'de 50 örnek; çoğu minesweeper/flower-field gibi aynı problemin farklı adı).

Açık kararlar: CommitPackFT (insan commit mesajlarıyla düzenleme; depo düzeyinde otomatik lisans tespiti) ve
Stack Overflow (CC BY-SA, ama Stack Exchange 2024'ten beri dökümü YZ eğitimini kısıtlayan koşullarla veriyor).

## Eğitim

`egit/egit_sft_kod.py` (sunum modelinde kullanılan, değişmeden), `egit/config_kod_sft_235m.json`: adım başına 64 örnek,
mikro toplu iş 16.384 token, 2 devir, LR 3e-5 → 3e-6, ısınma 100, AdamW wd 0,01, bf16, tohum 1234.
Tahmini boyut ~30M token/devir; Spark'ta koşu başına ~2 saat (kod modeli koşusuyla ölçülen hıza göre kaba tahmin).
`egit/kos_sft.sh` tüm sırayı yapar: veri ×2 (cmp), 50 adım ×2 (adım başına ağırlık özeti), tam koşu 1234 ve 1234b
(bit aynı olmalı), değerlendirme ×2.

## Değerlendirme (`degerlendirme/`)

- Çalıştırarak puanlama, açgözlü pass@1: HumanEval 164 (Expat (MIT)), MBPP sanitized 427 (CC BY 4.0),
  Exercism Python ayrılmış 22 (Expat (MIT), kendi testleri). Başvuru çözümleri üçünde de %100 geçiyor.
- Başvuru cevabı kaybı (aynı kümelerde), SFT doğrulama kaybı.
- Karşılaştırma: temel model (yalnız dosya öneki), temel model SFT istemiyle, SFT modeli.
- FIM gerilemesi: mevcut `kod_test_ana.py` (500 madde) SFT modelinin GGUF'u ile; soldan sağa ve FIM tam eşleşme
  temel modele göre en çok 2 puan düşmeli (öneri).
- Türkçe: tldr Türkçe doğrulama örneklerinde komut tam eşleşme (otomatik); Türkçe kod istekleri için insan yazımı
  küçük bir küme gerekir (Cevap Defteri/atölye).
- Gerçekçi beklenti: 235M, kodu %57 olan bir modelde HumanEval pass@1 birkaç yüzde. Asıl ölçü temel modele göre fark.
- Model çıktısı güvenilmez koddur: `calistir.py` ayrı süreç, bellek/CPU/dosya sınırı, ağ kapalı makinede çalıştırılmalı.

## Tekrarlanabilirlik

Bulut kapsayıcıda CPU'da küçük modelle sınandı (4 Aralık): veri iki üretimde bayt bayt aynı; 20 adımlık eğitim ×2 ve
10+10 sürdürmeli koşu log ve ağırlıkta aynı (`1bf1b080…`); KV önbellekli üretim önbelleksiz üretimle token token aynı;
değerlendirme ×2 aynı.

## Dosyalar

| Dosya | İş |
|---|---|
| `veri/veri_tldr.py`, `veri/veri_exercism.py`, `veri/veri_docstring.py` | kaynak → ortak jsonl |
| `veri/hazirla.py` | karışım, 13-gram süzgeci, ayrım, 32k BPE kodlama, FIM tekrarı |
| `veri/ortak.py`, `veri/bpe_kod.py` | ortak biçim; kod_ana/tokenizer/bpe_kod.py kopyası |
| `degerlendirme/deg_kumeleri.py`, `calistir.py`, `uret.py`, `degerlendir.py` | değerlendirme |
| `egit/egit_sft_kod.py`, `egit/config_kod_sft_235m.json`, `egit/kos_sft.sh` | eğitim |
| `cikti/` | üretilmiş tldr/Exercism/değerlendirme jsonl'leri + SHA256SUMS |
