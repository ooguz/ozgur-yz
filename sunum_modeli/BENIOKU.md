# Sunum modeli: ana hattan Beamer

Ana kod modelinin (235M, `fc5b02ab…`) ince ayarlı hali. Girdi Markdown ana hat, çıktı derlenen bir Beamer dosyası.
Model içerik yazmaz: başlıkları ve maddeleri sen yazarsın, model LaTeX'e döker (kaçış karakterleri, Türkçe ayarları,
`[fragile]` kod slaytları, tablolar, bloklar, sütunlar, konuşmacı notları).

## Ana hat biçimi

```
---
baslik: Özgür Yapay Zekâ
yazar: Ad Soyad
tarih: 13 Aralık 2026
tema: Madrid          # Madrid, Warsaw, Berlin, CambridgeUS, Copenhagen, Singapore, Boadilla, AnnArbor, Frankfurt, Darmstadt, Antibes, Montpellier, default
oran: 16:9            # yoksa 4:3
dil: tr               # tr ya da en
---

# Bölüm
## Slayt başlığı
- madde **kalın** *eğik* `kod` [bağlantı](https://…)
  - alt madde
1. numaralı madde
> **Tanım:** blok          (> [!uyari] … uyarı bloğu, > [!ornek] … örnek bloğu)
|||                        iki sütuna böl
| a | b |                  tablo (ikinci satır |---|---|)
Not: konuşmacı notu
```

Kod bloğu ```` ```python ```` … ```` ``` ```` biçiminde.

## Dosyalar

| Dosya | İş |
|---|---|
| `anahat.py` | Ana hat ayrıştırıcısı ve deterministik Beamer yazıcısı (eğitim verisinin "doğru cevabı") |
| `viki.py` | Viki metninden ana hat çıkarır (cümleler kısaltılmaz, yeniden yazılmaz) |
| `veri_uret.py` | Viki dökümlerinden (ana hat, Beamer) çiftleri; örnek başına tohum = sha256(kaynak:sayfa) |
| `sft_kodla.py` | Kod modelinin 32k BPE'siyle kodlar; kayıp yalnız Beamer kısmında |
| `egit_sft_kod.py` | SFT eğitimi (egit_sft.py'nin kod modeline uyarlaması; tekrar + sürdürme bit aynı) |
| `sunum_uret.py` | Açgözlü üretim (KV önbellekli); uzun ana hatları bölüm bölüm üretir |
| `derle_denetle.py` | pdflatex ile derler; derlenme, frame sayısı, madde korunma oranı |
| `beamer_oku.py`, `tara_beamer.py`, `cikar_parca.py`, `birlestir.py` | Debian havuzundaki gerçek Beamer dosyalarından test ana hatları |
| `test_v1.jsonl` | 200 ayrılmış ana hat (100 Debian sunumu: Expat (MIT)/BSD/Artistic/CC BY-SA; 100 Vikigezgin/Vikihaber) |
| `test_v2.jsonl` | 300: test_v1 + 40 tablolu, 40 karma sütunlu, 20 başlıksız bölüm; `alt_kume` alanıyla |
| `config_sunum_sft.json` | 2 devir, adım başına 32 örnek, LR 5e-5 → 5e-6 |
| `defter_uret.py` → `sunum_sft_colab_v2.ipynb` | Colab defteri (L4/A100); v1 defteri a3a6218'de |
| `test_v3.jsonl` | 381: test_v2 + 40 sıralı numaralı listeli, 40 havuzdan yazarlı deste, `ornek.md`; `alt_kume` alanıyla |
| `test_v4.jsonl` | test_v3'ün aynısı, `cikti` v4 yazıcısıyla (boşluklu sütun tanımı) |
| `sonuc_v1/`, `sonuc_v2/`, `sonuc_v3/` | v1–v3 Colab sonuçları (ozet, ölçümler, örnek PDF; v2'de örnek .tex) |
| `yukle.sh`, `yukle_v2.sh`, `yukle_v3.sh`, `yukle_v4.sh` | Betikleri repoya ekler, veri paketini özel ön sürüm `sunum-v1` … `sunum-v4`'e yükler (Z240) |

Biçim istemi (llama.cpp ile de aynı):
`<|file_sep|>anahat.md\n{ana hat}<|file_sep|>sunum.tex\n` → model `\documentclass…\end{document}<|endoftext|>` üretir
(`bolum.tex` ile yalnız `\section` + frame'ler).

## Sürümler

- **v1** (a3a6218): Viki test ana hatlarında %100 derlenme, gerçek Debian sunumlarında %64 (toplam %82; sahne ölçütü
  geçilmedi). Nedenler: başlıksız bölüm örneği yoktu; blok/sütun/numaralı liste aynı slaytta hiç yoktu; tablo hizalaması
  yoktu; teknik içerik (%1) azdı. Ayrıntı: `sonuc_v1/`.
- **v2** (a9e718c): `sunum-v2` paketi (39.783 eğitim örneği, 29,7M token), `test_v2.jsonl`. Colab A100'de sahne ölçütü
  geçildi (derlenme %97,3, frame %100, madde %99,1; Debian başlıklı %93,1, başlıksız %95,2). Demo ana hattında üç hata:
  yazar "Wikibooks", numaralı liste her maddede yeniden başlıyor ("1, 1"), içindekiler slaydı yok. Ayrıntı: `sonuc_v2/`.
- **v3** (5b34be9): `sunum-v3` paketi (39.750 eğitim örneği, 30,0M token), `test_v3.jsonl`. Sıralı numaralı listeler,
  yazar/kurum havuzu; `derle_denetle.py`'ye birebir, ön bilgi ve enumerate ölçütleri. Colab A100'de sahne ölçütü geçildi
  (derlenme %96,9, frame %100, madde %99,5, birebir %92,1); demo örneğinde yazar ve numaralama düzeldi. Tablolu kümede
  derlenme %85: model sütun tanımından harf düşürüyor (BPE `rll`yi `r`+`ll` diye bölüyor). Ayrıntı: `sonuc_v3/`.
- **v4**: `sunum-v4` paketi (39.748 eğitim örneği, 30,0M token), `test_v4.jsonl`. Yazıcı sütun tanımını boşluklu yazar
  (`{r l l}`); `sunum_uret.py` uzun sunumda içindekiler slaydını ekler. Değişiklikler paketteki KAYNAK.md'de.

## Veri (v1)

`sunum-v1` ön sürümü, `KAYNAK.md`: 31.174 eğitim + 603 doğrulama örneği, 22,8M token, CC BY-SA 4.0
(trwiki onda biri, trwikibooks tümü, enwikibooks dörtte biri; 20251229 dökümleri). İki bağımsız üretim bayt bayt aynı.
Yazıcının kendi çıktısı 374 rastgele örnekte ve 285 Debian test ana hattında %100 derlendi.

Bilinen sınırlar: pdflatex ile dizilemeyen karakterler (Kiril, Yunan, Arap, CJK…) içeren örnekler veriden çıkarıldı;
model bu karakterleri görmedi. `lstlisting` dilleri yalnız listings'in Türkçe babel ile sorunsuz yüklediği diller.
