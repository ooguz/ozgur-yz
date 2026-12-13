# İstekten sunuma zincir (prototip, 1 Aralık 2026)

```
python3 istekten_sunum.py "… konulu 10 slaytlık bir sunum hazırla" -o cikti/ \
    --planlayici qwen3:8b --yazar "Özcan Oğuz" --kurum "Özgür Yazılım Derneği" --renk 4C2447 [--derle]
```

1. **Planlayıcı** (ollama'da genel bir model): istek → JSON. Biçim ollama `format` alanıyla şemaya bağlı.
2. **Betik**: JSON → `anahat.md` (deterministik). Sunum modelinin zorlandığı yapıları ayıklar: `$…$`, ters bölü,
   Yunan harfleri, `|`, başlıksız blok, boş tablo sütunları, aynı slaytta blok + tablo, rakamdan oluşan bölüm adları.
3. **Sunum modeli** (`ozgur-sunum-v4`): `anahat.md` → Beamer, bölüm bölüm (`sunum_ollama.sunum`). Renk en sonda eklenir.

Her model çağrısından önce model bellekten indirilir (`bosalt`). Bunun nedeni şu: ollama'nın istem (KV) önbelleği
greedy çıktıyı değiştirebiliyor. Önbellekten tam isabetle başlayan bir qwen3:8b koşusu farklı bir plan üretti,
soğuk koşular ise hep aynı çıktıyı verdi.

## Z240 sonuçları (örnek istek: `istek_ornek.txt`)

| Planlayıcı | 1. aşama | 2. aşama | ×2 / ×3 | Derleme |
|---|---:|---:|---|---|
| qwen3:8b (Apache-2.0) | ~440–480 sn | ~35 sn | a = c = d bayt bayt aynı (bosalt ile) | derlendi, 7 frame; model .tex'i = yazıcı referansı |
| olmo2:13b (Apache-2.0, verisi açık) | ~1560–1660 sn | ~60 sn | a = b aynı | derlenmedi (blok + tablo aynı slaytta); Türkçesi zayıf |

- Örnek çıktı: `ornek_qwen/` (anahat 00898050…, sunum.tex 529c04a1…, PDF).
- Araç çağrısı varyantı (`--arac`, qwen3:8b): model 831 token üretti, ollama 0.17.4 boş içerik döndürdü
  (`tool_calls` yok). Sabit hat önerilir.

## Kendi planlayıcımızla (3 Aralık 2026)

Aşama 1'i Qwen yerine kendi planlayıcımız (v3 218M + planlayıcı SFT; test 398'de kapıyı geçti, 50 örnekte Qwen3 8B'den iyi)
yapabilir. Görev çıkarımsal olduğu için kaynak metin gerekir:

    python3 istekten_sunum.py "Bu metni sunuma çevir. Toplam 4 slayt olsun." --planlayici yerel --metin ornek_metin.txt -o cikti_yerel/ --derle

Ağırlık: `../planlayici/planlayici_agirlik.pt` (Colab çıktısı, ağırlık özeti c5b4b181…, dosya 05ee4bf4…). Üretim torch ile CPU'da,
KV önbellekli, açgözlü (`planlayici_uret.uret_kv`; küçük modelde tam ileri geçişle token token aynı). Planlayıcının ana hattına
ön bilgi (yazar, tema, oran, dil) eklenir, satırlar `temizle` ile sunum modeli için arındırılır (kırpılmadan).
--metin ollama planlayıcısıyla da kullanılabilir (istek + "Metin:" + metin).

## Bölüm onarımı ve deneme seti (4 Aralık 2026)

Yerel planlayıcı bazen bölüme kaynaktaki bir başlığın adını verip altına başka bir başlığın slaydını koyuyordu
(Marche: "Sanat" slaydı "İller ve önemli şehirler" altında). `bolumleri_onar` kaynak metne bakarak bunu düzeltir:
bölümün adı kaynakta bir başlıksa, o başlığın altından hiç slayt alınmamışsa ve bölümdeki slaytların hepsi tek bir
başka başlıktan geliyorsa bölüm o başlıkla yeniden adlandırılır. Test 398'de 4 bölüm düzeldi, hiçbiri bozulmadı
(bölümü doğru slayt 847 → 851 / 921). Kapatmak için `--bolum-onarma`.

Deneme seti `deneme_2026-12-04/` (7 istek × 2, Z240): 21/21 dosya bayt bayt aynı, 7/7 PDF derlendi. Zayıf yanlar:
slayt sayısı bazen az (3 yerine 2 ve 1), tanım kutusu isteği bir kez uygulanmadı, başlıksız notlar eğitim verisinin
dışında. Ayrıntı `deneme_2026-12-04/KAYIT.md`, 3 Aralık örneği `ornek_yerel/KAYIT.md`.
