# Örnek kayıt: kendi planlayıcımızla istekten sunuma (3 Aralık 2026)

Tek bir isteğin zincirde baştan sona izi: **istem → ara ürün → çıktı**.
Z240'ta CPU'da, açgözlü (greedy) üretimle iki kez çalıştırıldı; iki çalıştırma bayt bayt aynı.

## Ortam

| | |
|---|---|
| Makine | Z240 (Xeon E3-1245 v6, 4 çekirdek, GPU yok), `~/odak/.venv/bin/python3` (torch 2.14.1+cpu) |
| Aşama 1 (planlayıcı) | v3 218M + planlayıcı SFT (Colab L4, 2 dönem). Ağırlık dosyası sha `05ee4bf4…`, ağırlıklar `c5b4b181…`. KV önbellekli greedy, azami 800 token |
| Aşama 2 (yazıcı) | ollama `ozgur-sunum-v4`, greedy, her çağrıdan önce boşaltma |
| PDF | Bulutta `pdflatex` ×2 (Z240'ta pdflatex yok) |

Komut (`~/odak/sunum_modeli/zincir/` içinde):

```sh
~/odak/.venv/bin/python3 istekten_sunum.py \
  "Bu metni sunuma çevir. Toplam 4 slayt olsun. İlk slaytta tanımı kutu içinde ver." \
  --planlayici yerel --metin ornek_metin.txt -o cikti_yerel_a --renk 4C2447
```

## 1. İstem

**İstek:** Bu metni sunuma çevir. Toplam 4 slayt olsun. İlk slaytta tanımı kutu içinde ver.

**Metin** ([ornek_metin.txt](ornek_metin.txt), 3212 bayt, sha `244f52cf5ed2bedde58b8ee9b4b51ef39738f8f501c660b827834cf2a7d12a75`):

```text
Marche
Marche İtalya'nın 1948 Anayasası ile kısmi bölgesel özerklik verilmiş 20 bölgesinden birisidir. Ankona şehri bölge merkezidir.
## Coğrafi konumu
Tatil beldeleri ve ince kumlu plajları ile dünyaca ünlü Bölge Apenin Dağları ile Adriyatik Denizi arasında uzanır. Adriatik Denizi'ne bakan kısmı daha çok dağlık ve tepelerle yükseltili bir görünüm arz eder. Dağlık kısmı kıraç ve dar vadileri, derin dar geçitleri, bazen çok hızla akan bazen ulaşılmaz ırmakları (Furlo Gorgo) ile görülmeye değer yerler arasına girmektedir. Yine yumuşak biçimde inip çıkan tepeleri ve ırmaklar ile yer yer kesilen düz ovaları ile kıyı şeridi güzel bir gezi olanağı sunmaktadır.
## İller ve önemli şehirler
Marche bölgesinde, 2009'da kurulmuş olan Fermo ili dahil 5 il bulunmaktadır; fakat Fermo ili çok yeni olduğu için verilen şu istatistikler 2009'dan daha onceki durumu yansıtmaktadır:
Marche bölgesinde bulunan önemli şehirlerin listesi şudur:
## Sanat
Çok sayıda ve kayda değer Roma Dönemi kalıntıları Ascoli, Fano, Ankona, Fermo, Urbisaglia ve Macerata yakınlarında bulunur. Bizans öğelerinin karıştığı Romanesk Mimari tarzı, Ancona ile Ascoli arasındaki alanda görülür. Gotik tarz ise daha çok Ascoli ve Tolentino'da rastlanmaktadır. Bölge en yüksek sanatsal altın çağına Rafael ve Bramante gibi yerel sanatçılar sayesinde Rönesans döneminde ulaşmıştır.
## Müzeler
İtalya Adriatik kiyilarinda en büyük ticari limanı olan Ankona kentinde gezilecek yerler arasında; ilginç bir arkeolojik koleksiyon ile "Marche'liler Ulusal Müzesi"; Orta Çağ buluntularına, "Şehir Pinacoteca"'sında bulunan önemli resim sanatı eserleri (Tiziano, Lotto) ile "Katedral Diocesan Müzesi"; Ascoli "Belediye Pinacoteca"’sındaki zengin fresk sergisi; Pesaro kenti "Şehir Müze"lerinde tablolar, ünlü Rönesans "botteghe" (sanatevi) seramikleri ve arkeolojik buluntuları bulunmaktadır.
Urbino "Marche Ulusal Galerisi"nde Marchigiana Sanat koleksiyonu (Rafaello, Titian, Piero della Francesca); Albani kenti "Museo del Duomo" ondördüncü yüzyıl freskleri, tablolar, seramikler ve kutsal emanetler görülebilir; Rafaello'nun doğduğu ev de bir ziyareti hak etmektedir.
Macerata "Belediye Kütüphanesi" çok eski bir incunabula; "Araba Müzesi"nde bazı antik araba örneklerini görmek mümkündür.
## Gezilecek yerler
San Giorgio Limanı, Fano ve Senigallia gibi balıkçı kasabaları ve tatil beldeleri ile öne çıkan kumlu sahillleri; kıyışeridi ve panoramik görünümlü yaban hayatı sığınağı dimdik kayalık Mount Conero Dağlık Burnu; iç kısımlar Sibillini Ulusal Parkına doğru tepelik ve vahşi görünüm alır. Jesi kentinde Akordeon Fabrikası gezilebilir. Urbino kenti çevresi (San Leo Kalesi) çok dinlendirici bir yer olarak bilinir. Panoramik görüntüsü ve çevresi ile şirin bir kent olan Pesaro'da bir geziyi hak etmektedir.
## Ulaşım
Marche bölgesinde bulunan il merkezleri arasında karayoluyla en yakın uzaklıklar şu tabloda verilmiştir:
Ancona'ya Yunanistan'ın Patras limanından 25 saatlik bir feribot yolculuğu ile ulaşılabilir.
## Resimler
Marche
```

Modele giden talimat: `istek + "\n\nMetin:\n" + metin`, sohbet şablonu `[10][2] talimat [3] … [4]`.

## 2. Ara ürünler

### 2a. Planlayıcının ham çıktısı: plan.md

Süre 46,9 sn / 45,5 sn (iki çalıştırma), 360 token, bitiş işaretiyle durdu. sha `29583cbe814fb6534ab8d605ec7e9d42c1a8d6d7f4d6f8245e68f93904334ade`

```markdown
---
baslik: Marche
---

## Marche
> **Tanım:** Marche İtalya'nın 1948 Anayasası ile kısmi bölgesel özerklik verilmiş 20 bölgesinden birisidir.
- Ankona şehri bölge merkezidir.

# Coğrafi konumu

## Coğrafi konumu
- Tatil beldeleri ve ince kumlu plajları ile dünyaca ünlü Bölge Apenin Dağları ile Adriyatik Denizi arasında uzanır.
- Adriatik Denizi'ne bakan kısmı daha çok dağlık ve tepelerle yükseltili bir görünüm arz eder.
- Dağlık kısmı kıraç ve dar vadileri, derin dar geçitleri, bazen çok hızla akan bazen ulaşılmaz ırmakları (Furlo Gorgo) ile görülmeye değer yerler arasına girmektedir.

# İller ve önemli şehirler

## Sanat
- Çok sayıda ve kayda değer Roma Dönemi kalıntıları Ascoli, Fano, Ankona, Fermo, Urbisaglia ve Macerata yakınlarında bulunur.
- Bizans öğelerinin karıştığı Romanesk Mimari tarzı, Ancona ile Ascoli arasındaki alanda görülür.
- Gotik tarz ise daha çok Ascoli ve Tolentino'da rastlanmaktadır.

# Müzeler

## Müzeler
- Macerata "Belediye Kütüphanesi" çok eski bir incunabula; "Araba Müzesi"nde bazı antik araba örneklerini görmek mümkündür.
```

### 2b. Ön bilgi eklenmiş anahat: anahat.md

Betik ham plana tema/oran/dil ön bilgisini ekler, satırları temizler (kesmez). sha `f6cae2f60ebf867a8215df56013442ebd0465c4d2ceb9d2886e1d251dc69d9c6`

```markdown
---
baslik: Marche
tema: Madrid
oran: 16:9
dil: tr
---

## Marche
> **Tanım:** Marche İtalya'nın 1948 Anayasası ile kısmi bölgesel özerklik verilmiş 20 bölgesinden birisidir.
- Ankona şehri bölge merkezidir.

# Coğrafi konumu

## Coğrafi konumu
- Tatil beldeleri ve ince kumlu plajları ile dünyaca ünlü Bölge Apenin Dağları ile Adriyatik Denizi arasında uzanır.
- Adriatik Denizi'ne bakan kısmı daha çok dağlık ve tepelerle yükseltili bir görünüm arz eder.
- Dağlık kısmı kıraç ve dar vadileri, derin dar geçitleri, bazen çok hızla akan bazen ulaşılmaz ırmakları (Furlo Gorgo) ile görülmeye değer yerler arasına girmektedir.

# İller ve önemli şehirler

## Sanat
- Çok sayıda ve kayda değer Roma Dönemi kalıntıları Ascoli, Fano, Ankona, Fermo, Urbisaglia ve Macerata yakınlarında bulunur.
- Bizans öğelerinin karıştığı Romanesk Mimari tarzı, Ancona ile Ascoli arasındaki alanda görülür.
- Gotik tarz ise daha çok Ascoli ve Tolentino'da rastlanmaktadır.

# Müzeler

## Müzeler
- Macerata "Belediye Kütüphanesi" çok eski bir incunabula; "Araba Müzesi"nde bazı antik araba örneklerini görmek mümkündür.
```

## 3. Çıktı

### 3a. Beamer: sunum.tex

`ozgur-sunum-v4`, ~30 sn, 6 frame (başlık + içindekiler + 4 içerik slaydı). sha `994e22305b5b88f514064e90a5c3078ccc7495ee5e5aa722cd15a59e0010bc65`

```latex
\documentclass[aspectratio=169]{beamer}
\usetheme{Madrid}
\definecolor{anarenk}{HTML}{4C2447}
\usecolortheme[named=anarenk]{structure}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[turkish]{babel}
\usepackage{booktabs}
\usepackage{listings}
\lstset{basicstyle=\ttfamily\small,breaklines=true,columns=fullflexible,
  literate={ç}{{\c{c}}}1 {Ç}{{\c{C}}}1 {ğ}{{\u{g}}}1 {Ğ}{{\u{G}}}1 {ı}{{\i}}1 {İ}{{\.{I}}}1 {ö}{{\"o}}1 {Ö}{{\"O}}1 {ş}{{\c{s}}}1 {Ş}{{\c{S}}}1 {ü}{{\"u}}1 {Ü}{{\"U}}1 {â}{{\^a}}1 {î}{{\^i}}1 {û}{{\^u}}1 {é}{{\'e}}1}

\title{Marche}

\begin{document}

\begin{frame}
  \titlepage
\end{frame}

\begin{frame}{İçindekiler}
  \tableofcontents
\end{frame}

\begin{frame}{Marche}
  \begin{block}{Tanım}
    Marche İtalya'nın 1948 Anayasası ile kısmi bölgesel özerklik verilmiş 20 bölgesinden birisidir.
  \end{block}
  \begin{itemize}
    \item Ankona şehri bölge merkezidir.
  \end{itemize}
\end{frame}

\section{Coğrafi konumu}

\begin{frame}{Coğrafi konumu}
  \begin{itemize}
    \item Tatil beldeleri ve ince kumlu plajları ile dünyaca ünlü Bölge Apenin Dağları ile Adriyatik Denizi arasında uzanır.
    \item Adriatik Denizi'ne bakan kısmı daha çok dağlık ve tepelerle yükseltili bir görünüm arz eder.
    \item Dağlık kısmı kıraç ve dar vadileri, derin dar geçitleri, bazen çok hızla akan bazen ulaşılmaz ırmakları (Furlo Gorgo) ile görülmeye değer yerler arasına girmektedir.
  \end{itemize}
\end{frame}

\section{İller ve önemli şehirler}

\begin{frame}{Sanat}
  \begin{itemize}
    \item Çok sayıda ve kayda değer Roma Dönemi kalıntıları Ascoli, Fano, Ankona, Fermo, Urbisaglia ve Macerata yakınlarında bulunur.
    \item Bizans öğelerinin karıştığı Romanesk Mimari tarzı, Ancona ile Ascoli arasındaki alanda görülür.
    \item Gotik tarz ise daha çok Ascoli ve Tolentino'da rastlanmaktadır.
  \end{itemize}
\end{frame}

\section{Müzeler}

\begin{frame}{Müzeler}
  \begin{itemize}
    \item Macerata ''Belediye Kütüphanesi'' çok eski bir incunabula; ''Araba Müzesi''nde bazı antik araba örneklerini görmek mümkündür.
  \end{itemize}
\end{frame}

\end{document}
```

### 3b. PDF: [sunum.pdf](sunum.pdf)

6 sayfa, derleme hatasız. sha `19e07a166dda2460fcacc66762f44a51e4f0991afdbeacff1802c6fc6b5f4730` (PDF zaman damgası içerdiği için bu sha yeniden derlemede değişir; `.tex` değişmez).

## Değerlendirme

- İstek karşılandı: 4 içerik slaydı, tanım ilk slaytta kutu içinde.
- Bütün maddeler metinden birebir cümleler; uydurma içerik yok.
- Kusur: "Sanat" slaydı "İller ve önemli şehirler" bölümünün altına düşmüş (bölüm başlığı yanlış seçilmiş).
- Belirlenimcilik: iki çalıştırmada plan.md, anahat.md ve sunum.tex bayt bayt aynı.
