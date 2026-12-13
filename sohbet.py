# SPDX-License-Identifier: GPL-3.0-or-later
"""Sabit sohbet şablonu (sürüm 1). v3 tokenizer'ı (bpe16k_v3_tr6) değişmez, yeni token eklenmez: işaretler, mevcut tek bayt
tokenlarıdır (kimlik = bayt değeri). Bu baytlar Türkçe/İngilizce metinde geçmez (eğitim akışının ilk 5,6 milyar tokenında 0 kez,
doğrulama kümesinde, kod bölümünde, birkaç düzine kez).

  [10] [2] talimat [3] cevap [4]   ([10] = "\\n": ön eğitimde belgeler arası ayraç; [1] sistem iletisi, isteğe bağlı, en başta)
Çok turlu: [10] ([1] sistem) ([2] kullanıcı [3] asistan [4])*
Kodlama parça parça yapılır ve işaretler kimlik olarak eklenir; metnin içindeki 0x01-0x04 baytları silinir. Böylece kullanıcı
metni işaret üretemez. Kayıp yalnız cevap tokenlarında ve onu kapatan [4]'te hesaplanır (maske 1).
"""
SURUM = 1
BAS, SISTEM, KULLANICI, ASISTAN, SON = 10, 1, 2, 3, 4
_SIL = {c: None for c in (1, 2, 3, 4)}


def temiz(metin):
    return metin.translate(_SIL).strip()


def kodla(bpe, turlar, sistem=None):
    """turlar: [(talimat, cevap), ...]; cevap None ise (çıkarım) dizi [3] ile biter. Döner: (kimlikler, maske)."""
    k, m = [BAS], [0]
    if sistem:
        s = bpe.kodla(temiz(sistem)); k += [SISTEM] + s; m += [0] * (len(s) + 1)
    for talimat, cevap in turlar:
        t = bpe.kodla(temiz(talimat)); k += [KULLANICI] + t + [ASISTAN]; m += [0] * (len(t) + 2)
        if cevap is not None:
            c = bpe.kodla(temiz(cevap)) + [SON]; k += c; m += [1] * len(c)
    return k, m
