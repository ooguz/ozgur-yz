---
baslik: Özgür Yapay Zekâ: Halkın Verisi, Halkın Modeli
yazar: Özcan Oğuz
tarih: 13 Aralık 2026
tema: Warsaw
oran: 16:9
---

# Neden?

## Dört özgürlük
- Çalıştırma özgürlüğü (0)
- İnceleme ve değiştirme (1)
  - Kaynak kod = **veri + tarif**
- Dağıtma (2) ve iyileştirmeyi paylaşma (3)

## Tekrarlanabilirlik
> **Tanım:** Aynı girdi, aynı çıktı: referans platformda bit düzeyinde eşitlik.
|||
1. Veri manifesti (sha256)
2. Sabit tohum, %100 açık `egit.py`

# Nasıl?

## Kod
```python
torch.use_deterministic_algorithms(True)
print("şğüöçı")
```
Not: Burada canlı demo var.

## Sonuçlar
| Model | Parametre | Doğrulama |
|---|---:|---:|
| v0 | 10.8M | 1.0345 |
| v3 | 218M | 2.367 |
