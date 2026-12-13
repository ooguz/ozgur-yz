# SPDX-License-Identifier: GPL-3.0-or-later
"""Vikipedi düz metninin sonundaki kaynakça / dış bağlantı kuyruğunu kesen deterministik kural (v2 için öneri).

Kural:
  1. Metinde " ^ " varsa (Türkçe cirrus biçimi: kaynakça girdileri ^ ile başlar), ilk " ^ "dan sonrası atılır.
  2. Yoksa kaynakça işaretleri (Retrieved, Archived from the original, ISBN, doi:, PMID, ...) aranır. Bir işaretten
     metin sonuna kadar yoğunluk >= YOGUNLUK işaret/1000 karakter olan ilk işaret bulunur; bu işaretin ait olduğu
     girdinin başı (en fazla GERI karakter geriye, son ". " sonrası) kesim noktasıdır.
  3. 2. kuralda kesim belgenin ilk %ALT_SINIR'ından önceye düşüyorsa kesilmez.
Yalnızca Vikipedi projelerine (trwiki, enwiki) uygulanır: Vikisözlük'te kaynaklar dil bölümlerinin arasındadır ve kesmek
sonraki dilleri de silerdi.

Kullanım (ölçüm): python kaynakca_kesici.py <tekil_klasoru> [kaynak ...]
"""
import re, sys, zlib

ISARET = re.compile(r"Retrieved \d|Retrieved on|Archived from the original|\bISBN\b|\bdoi:|\bPMID\b|\bISSN\b|\barXiv:"
                    r"|Erişim tarihi|kaynağından arşivlendi|Wayback Machine")
YOGUNLUK = 1.0   # işaret / 1000 karakter
GERI = 300
ALT_SINIR = 0.25


def kesim_noktasi(t):
    i = t.find(" ^ ")
    if i >= 0:
        return i  # Türkçe biçimde ^ güvenilir bir kaynakça başlangıcı; alt sınır uygulanmaz
    konum = [m.start() for m in ISARET.finditer(t)]
    if not konum:
        return None
    for k, p in enumerate(konum):
        kuyruk = len(t) - p
        if (len(konum) - k) * 1000 / max(kuyruk, 1) >= YOGUNLUK:
            bas = t.rfind(". ", max(0, p - GERI), p)
            # girdi başı: işaretten önceki cümle sonu; tırnaklı başlık varsa onun başı
            q = t.rfind(' "', max(0, p - GERI), p)
            c = min(x for x in (bas + 2 if bas >= 0 else p, q + 1 if q >= 0 else p))
            # aynı bölgedeki daha önceki tırnaklı girdileri de kapsa
            return c if c >= ALT_SINIR * len(t) else None
    return None


def temizle(t):
    c = kesim_noktasi(t)
    return t if c is None else t[:c].rstrip()


if __name__ == "__main__":
    klasor, kaynaklar = sys.argv[1], sys.argv[2:]
    for ad in kaynaklar:
        n = b = kes = atilan = erken = 0; isaret_once = isaret_sonra = 0
        with open(f"{klasor}/{ad}.txt", "rb") as f:
            for s in f:
                if zlib.crc32(s) % 200:
                    continue
                t = s.decode("utf-8").rstrip("\n"); n += 1; b += len(s)
                c = kesim_noktasi(t)
                isaret_once += len(ISARET.findall(t)); isaret_sonra += len(ISARET.findall(temizle(t)))
                if c is not None:
                    kes += 1; atilan += len(t[c:].encode())
                    erken += c < 0.5 * len(t)
        print(f"{ad:13s} örnek {n:6d} | kesilen belge %{100*kes/max(1,n):5.1f} | atılan bayt %{100*atilan/max(1,b):5.1f} | kesim belgenin ilk yarısında: {erken} | kalan işaret %{100*isaret_sonra/max(1,isaret_once):.1f}")
