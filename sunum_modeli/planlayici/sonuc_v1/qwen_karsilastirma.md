# Planlayıcı v1 ve Qwen3 8B: 50 örneklik karşılaştırma (3 Aralık 2026)

Test 398'den tohum 20261203 ile seçilmiş 50 örnek. Girdi iki modelde aynı (istek + metin). Qwen3 8B: ollama, JSON şeması,
açgözlü (temperature 0, top_k 1, seed 0, think false), her örnekten önce bellekten atılarak; sistem istemi "maddeleri metinden aynen al"
kurallarıyla. Qwen'in JSON'u kırpılmadan ana hatta çevrildi (dönüştürücü 398 referansta kayıpsız: hepsi %100).
Betik `karsilastir_qwen.py`, çıktılar Z240 `~/odak/sunum_modeli/planlayici/qwen_50/`.

| Ölçü (%) | Qwen3 8B | Bizim 218M |
|---|---:|---:|
| Ayrışma (2 zaman aşımı dahil) | 96,0 | 100 |
| Maddeler kaynakta | 97,2 | 98,9 |
| Slayt sayısı uyumu | 69,7 | 97,1 |
| Slayt başına madde sınırı | 53,9 | 100 |
| Numaralı liste uyumu | 79,2 | 100 |
| Başlık | 87,5 | 100 |
| Tanım kutusu | 100 | 100 |
| Bölümsüz | 100 | 100 |
| Madde F1 (referansa göre) | 51,5 | 88,2 |
| Referansla bayt bayt aynı | 0 | 34 |

Süre: Qwen Z240 CPU'da ortalama 433 sn/örnek, 2 örnek (trwiki:95195, trwiki:1601455) 3600 sn sınırında kesildi.
Bizim model Colab L4'te ~4,8 sn/örnek (KV önbelleksiz); donanım farklı olduğu için süreler doğrudan karşılaştırılamaz.

Not: Madde F1 ve birebir, verinin kendi seçim kurallarına (hangi cümleler, kaç madde) uyumu ölçer; bizim model bu kurallarla eğitildiği için
avantajlıdır. İstek talimatlarına uyum (slayt, madde, numara, başlık) ve kaynakta kalma ise iki model için de adil ölçülerdir.
