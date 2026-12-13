# Planlayıcı v1 sonucu (Colab L4, 3 Aralık 2026)

v3 218M + planlayıcı SFT (2 devir, 4.272 adım, 64 dk). Ağırlık özeti c5b4b181…, dosya 05ee4bf4…; kısa koşu ×2 ve üretim ×2 bit aynı.
Doğrulama kaybı 0,958 → 0,033.

Test 398 (açgözlü): ayrışma %100, kaynakta %98,6, slayt %98,0, madde sınırı %100, numara %100, tanım %100, bölümsüz %100,
başlık %99,25, madde F1 %91,2, referansla bayt bayt aynı %46,0, bitti %99,5. **Kapı geçti** (≥98 / ≥95 / ≥90).

Hatalar (tahmin sha c98037dd…):
- Kaynakta olmayan maddeler 20 örnekte. Çoğu kopyalama kayması: harf düşmesi (Hearthstone → Earthstone, Harmonia axyridis → Harmoniaaxyridis),
  iki cümleyi birleştirme, küçük ekler ("özdeşleşmişmiştir"). Gerçek uydurmaya yakın 2-3 madde var (ör. "Ön ayaklarında 4 parmakları bulunur.").
- 2 örnek bitmedi: biri otobüs hattı listesinde tekrar döngüsü (trwiki:3374235), biri uzun.
- Slayt sayısı 8 örnekte tutmadı (çoğu ±1).
- Başlık 3 örnekte farklı (2'si harf düşmesi, 1'i kısaltma AMS).
