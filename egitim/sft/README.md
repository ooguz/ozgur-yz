# egitim/sft: talimat ince ayarı (henüz koşulmadı)

- `../../sohbet.py`: sabit sohbet şablonu. Yeni token yok; işaretler mevcut tek bayt tokenları: `[10] [2] talimat [3] cevap [4]`. Metindeki 0x01-0x04 silinir, kullanıcı metni işaret üretemez.
- `../../egit_sft.py`: kayıp yalnız cevap (ve kapanış) tokenlarında; `--baslangic` ile v3 1234 ağırlığından başlar (özeti `df0ebf46…` config'te, tutmazsa durur); `--devam` bit düzeyinde aynı sürer.
- `config_sft_v02.json`: v3 218M mimarisi, 3 devir, 16 örnek/adım, LR 3e-5 → 3e-6. Ön değer, ayarlanmadı.
- `karisim_v02.json`: karışım oranları ve girdi sha256'ları.
- `sina_cpu.sh`, `config_sina.json`: küçük modelle CPU sınaması. 24 Kasım 2026'da iki koşu bayt bayt aynı (log, ckpt), 20. adımda kesilip sürdürülen koşu log ve ağırlıkta aynı.
- GPU'da (bf16, flash) henüz koşulmadı; belirlenimcilik orada da kısa koşu ×2 ile sınanacak.

## Pilot 1 (2026-11-24; hazırlandı, uzun koşu başlatılmadı)

- `config_pilot1.json`: 1234 ağırlığından (`df0ebf46…`), yalnız son 8 blok eğitilir (bellek darlığı), LR 5e-5 → 5e-6, CPU fp32. Tam model koşusu değildir.
- Kısa koşu (218M, CPU): iki koşunun ilk 3 adımı log'da aynı (ağırlık özetleri dahil). Doğrulama kaybı eğitimden önce 3,1993. Adım başına ortalama yaklaşık 14-17 sn.
- `istemler_pilot.py`, `pilot_uret.py`: 36 istem (karışımda birebir yok) ve açgözlü üretim. Temel modelin cevapları: `../../sonuclar/sft_pilot/pilot1/taban_1234.jsonl` (sha256 `3ee4a724…`). Temel model sohbet şablonunu bilmediği için "Soru: … Cevap:" biçimiyle soruldu.

## Pilot 2 (hazır; GPU'da tam model)

- `kos_pilot_gpu.sh`, `config_pilot2_gpu.json`: tam 218M, bf16, 2 devir, LR 5e-5 → 5e-6, tohum 1234. Müsaitlik eşiği (≥ 10 GB boş bellek, 10 dakika) tutunca bir kez başlatılır (Özcan'ın onayı, 24 Kasım 2026). Sınırlar: GPU belleği 6,5 GB, boş bellek 3 GB altında kaydedip durur. GPU yolu ilk kez o koşunun kısa denemesinde (10 adım ×2) çalışacak.

## Colab

- `colab_pilot.ipynb` (ince sarmalayıcı) ve `colab_pilot.py` (asıl koşucu): indirme ve sha256, kısa koşu ×2, tam koşu, 36 istem, yan yana tablo, `sonuc.json`. CPU'da küçük modelle uçtan uca ve kesintiden devam sınandı; GPU'da ve gerçek GitHub indirmesiyle henüz denenmedi.
- Spark'takinden farkı: bellek sınırları yok, PyTorch ve GPU başka. Spark ile bit düzeyinde aynı olması beklenmez.
