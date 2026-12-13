# Kök neden: çok iş parçacıklı CPU eğitiminde nadir bit farkı

Tarih: 11 Ekim 2026. Platform: HP Z240 (Xeon E3-1245 v6), torch 2.14.1+cpu (MKL 2024.2, oneDNN 3.12, OpenMP).

## Belirti
`threads=4` ile 100 adımlık koşuların ~%12'si referans özet `1510dc33…` yerine `28f2faa7…` verdi; `threads=2` ve `threads=8` aynı ayarla iki koşuda farklı özetler verdi. Sonuçlar hep birkaç sabit değerden birine düşüyordu.

## Neden
AdamW'deki `exp_avg_sq.sqrt()`, PyTorch tarafından büyük bitişik tensörlerde **Intel MKL VML**'e gönderiliyor. MKL, kullanacağı kod yolunu ilk çağrıda tembel biçimde seçiyor. İlk çağrı birden çok OpenMP iş parçacığından eşzamanlı yapıldığında bu seçim yarışa giriyor ve bazen bir iş parçacığı kendi parçasını MKL'in genel (daha az doğru) yoluyla hesaplıyor. O parçadaki elemanların ~%17'si 1 ulp farklı çıkıyor. Seçim sonrasında sabitlendiği için fark yalnızca 0. adımda bir kez oluşuyor.

## Kanıt
| Aşama | Betik | Bulgu |
|---|---|---|
| 1 | `diag.py`, `karsilastir.py` | 40 süreç × 8 adım: 0. adımda ileri çıktılar, kayıp ve tüm gradyanlar aynı; ağırlıklar AdamW sonrası ayrışıyor (3 farklı sonuç) |
| 2 | `diag2.py` | Gradyan normu ve kırpma 12/12 aynı |
| 3 | `diag3.py` | Yalnızca `tok.weight` farklı; `exp_avg`, `exp_avg_sq` aynı |
| 4 | `diag4.py` | Girdiler aynıyken 1–2 elemanda 1 ulp fark |
| 5 | `diag5.py` | Yalıtılmış tekrarda fark yok |
| 6 | `diag6.py` | İş parçacığı başına FTZ/DAZ/yuvarlama kipi normal (MXCSR elendi) |
| 7 | `diag7.py` | Aynı süreçte AdamW 20 kez: yalnızca **ilk** çağrı sapıyor |
| 8 | `diag8.py` | İlk sapan işlem `sqrt` |
| 9 | `diag9.py`, `diag9b.py` | numpy'nin doğru yuvarlanmış sqrt'üne göre: normalde 0 fark, sapan ilk çağrıda ~4.000; `MKL_CBWR=COMPATIBLE` ile her zaman 16.615 (MKL kanıtı). `MKL_DYNAMIC=FALSE` (3/12 sapma) ve `MKL_CBWR=AVX2` (6/24 sapma) çözmüyor; tek iş parçacıklı ısıtma 24/24 çözüyor |

## Düzeltme
`sabitle()` içinde, `torch.set_num_threads(threads)` öncesine (`egit_isinma.py`):

```python
    torch.set_num_threads(1)
    torch.ones(1 << 17).sqrt()
```

Uçtan uca doğrulama (`uctan_uca.log`, 100 adım):

| threads | Koşu | Özet |
|---|---|---|
| 4 | 6/6 | `1510dc33…` (referansla aynı) |
| 2 | 4/4 | `5bfc4d20…` |
| 8 | 4/4 | `57531812…` |

Isıtma, doğru yuvarlanmış yolu sabitler; bu yüzden mevcut `threads=4` referans özetleri değişmez. Farklı `threads` değerleri hâlâ farklı (ama her biri kendi içinde tekrarlanabilir) özetler verir, çünkü toplama sırası iş parçacığı sayısına bağlıdır.

Durum: yama v1.1 ile kökteki `egit.py`'ye uygulandı.
