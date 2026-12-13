# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT üreteçlerindeki yazılı kalıplar (yazarı: YZ yardımı) için kimlik, dışa aktarma ve insan yazımıyla değiştirme.

Kimlik: "<üreteç>.<yapı>.<anahtar/dizin>..." (ör. bilmiyorum.CEVAP.kisi.0.2). Üreteç kodunda sıra değişmedikçe sabittir.
Değiştirme dosyası (--kaliplar): {"<kimlik>": {"metinler": ["...", ...], "yazar": "takma ad", "lisans": "CC0-1.0"}, ...}. Kimliğin kalıbı,
verilen metinlerin hepsiyle değişir (liste içinde yerine eklenir; hizalı yapılarda birden çok metin varsa rastgele biri seçilir). Yer tutucular
({ad}, {X} ...) korunmalıdır; eksik/fazla yer tutucu hata verir. Dosya verilmezse üretim önceki sürümle bayt bayt aynıdır.
"""
import json, re, string

YAZAR_VARSAYILAN = "YZ yardımı (üreteç kodu)"


def tutucular(s):
    return sorted({f for _, f, _, _ in string.Formatter().parse(s) if f})


def gez(yapi, onek):
    """Yapıdaki bütün boş olmayan metinler için (kimlik, metin) üretir (sözlük sırası, liste dizini)."""
    if isinstance(yapi, str):
        if yapi: yield onek, yapi
    elif isinstance(yapi, dict):
        for k, v in yapi.items(): yield from gez(v, f"{onek}.{k}")
    elif isinstance(yapi, (list, tuple)):
        for i, v in enumerate(yapi): yield from gez(v, f"{onek}.{i}")


def yukle(yol):
    return json.load(open(yol, encoding="utf-8")) if yol else {}


def _yeni(metin, kimlik, d):
    k = d.get(kimlik)
    if not k: return [metin]
    for m in k["metinler"]:
        if tutucular(m) != tutucular(metin): raise ValueError(f"{kimlik}: yer tutucular {tutucular(m)} beklenen {tutucular(metin)}")
    return list(k["metinler"])


def degistir(yapi, onek, d):
    """Değiştirilmiş kopya. Listede düz metin: yerine eklenir (birden çok olabilir). Demet (tuple) ve sözlük değeri: birden çoksa liste olur
    (kullanan yer sec() ile seçer)."""
    if not d: return yapi
    if isinstance(yapi, str):
        y = _yeni(yapi, onek, d); return y[0] if len(y) == 1 else y
    if isinstance(yapi, dict): return {k: degistir(v, f"{onek}.{k}", d) for k, v in yapi.items()}
    if isinstance(yapi, tuple): return tuple(degistir(v, f"{onek}.{i}", d) for i, v in enumerate(yapi))
    out = []
    for i, v in enumerate(yapi):
        if isinstance(v, str) and v: out += _yeni(v, f"{onek}.{i}", d)
        else: out.append(degistir(v, f"{onek}.{i}", d))
    return out


def sec(r, x):
    """Değiştirilmiş kalıp liste olduysa birini seçer; metinse rastgeleliğe dokunmaz."""
    return r.choice(x) if isinstance(x, list) else x


def regex(kalip):
    """Kalıbı eşleyen düzenli ifade (yer tutucular serbest)."""
    return re.compile("".join(re.escape(t) + (".+?" if f is not None else "") for t, f, _, _ in string.Formatter().parse(kalip)), re.S)
