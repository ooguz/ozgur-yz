# SPDX-License-Identifier: GPL-3.0-or-later
"""egit.py kontrol noktasını llama.cpp / Ollama'nın okuyabildiği GGUF (gpt2 mimarisi) dosyasına çevirir.

Kullanım: python araclar/gguf_aktar.py --config config_v2_es_24m.json --ckpt kosu/ckpt.pt --bpe bpe16k_v2 --cikti model.gguf [--ad ...]

- Bağımlılık yok (numpy + torch, egit.py ile aynı ortam); GGUF v3 biçimi burada yazılır.
- Ağırlıklar float32, değiştirilmeden kopyalanır; bas (çıkış) katmanı tok ağırlığına bağlı olduğu için output.weight
  olarak ayrıca yazılır.
- Tokenizer: bpe.py'nin bayt düzeyi BPE'si "gpt2" tokenizer olarak (GPT-2 bayt->unicode eşlemesiyle) aktarılır.
  Sınırlama: llama.cpp ön bölme düzenli ifadesi olarak "gpt-2" kullanılır; bizimki ( ?[^\\W\\d_]+| ?\\d{1,3}|
  ?[^\\s\\w]+|\\s+|_+) ondan sayılarda (1-3 hane), art arda boşluklarda, alt çizgide ve İngilizce kesme ekinde ayrılır.
  Bu metinlerde token dizisi eğitimdekinden farklı olabilir; model çalışır ama kalite biraz düşebilir.
- Özel token yok: BOS eklenmez, EOS olarak eğitimde görülmeyen 0x00 baytı (kimlik 0) yazılır; üretim uzunlukla durur.
- GELU: egit.py erf tabanlı nn.GELU kullanır, llama.cpp yaklaşık (tanh) GELU; sonuçlar çok küçük farklarla ayrışabilir.
"""
import argparse, hashlib, json, os, struct, sys
import numpy as np
import torch

U32, I32, F32, BOOL, STR, ARR, U64 = 4, 5, 6, 7, 8, 9, 10
HIZA = 32


def bayt_unicode():
    """GPT-2'nin bayt -> yazdırılabilir unicode eşlemesi (llama.cpp gpt2 tokenizer'ı bunu bekler)."""
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]; n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b); cs.append(256 + n); n += 1
    return {b: chr(c) for b, c in zip(bs, cs)}


def s(x):
    b = x.encode("utf-8"); return struct.pack("<Q", len(b)) + b


def kv(anahtar, tur, deger):
    out = s(anahtar) + struct.pack("<I", tur)
    if tur == STR: return out + s(deger)
    if tur == U32: return out + struct.pack("<I", deger)
    if tur == I32: return out + struct.pack("<i", deger)
    if tur == F32: return out + struct.pack("<f", deger)
    if tur == BOOL: return out + struct.pack("<?", deger)
    if tur == ARR:
        et, liste = deger
        out += struct.pack("<IQ", et, len(liste))
        if et == STR: return out + b"".join(s(x) for x in liste)
        if et == I32: return out + struct.pack(f"<{len(liste)}i", *liste)
        if et == F32: return out + struct.pack(f"<{len(liste)}f", *liste)
    raise ValueError(tur)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True); ap.add_argument("--bpe", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--ad", default="ozgur-yapay-zeka")
    a = ap.parse_args()
    m = json.load(open(a.config))["model"]
    if m.get("qk_norm"):
        sys.exit("gguf_aktar: bu config QK-norm'lu (qk_norm: true, ör. v3). q/k kafa başına LayerNorm llama.cpp 'gpt2' "
                 "mimarisinde yok ve hiçbir llama.cpp mimarisinde LayerNorm biçimiyle yok; dönüştürme bozuk model üretirdi. "
                 "v3 için araclar/sunucu.py ya da uret.py kullanın.")
    sd = torch.load(a.ckpt, weights_only=False, map_location="cpu")["model"]
    L = m["n_layer"]

    # tokenizer
    bu = bayt_unicode()
    tok = [bytes([i]) for i in range(256)]; birlesim = []
    with open(os.path.join(a.bpe, "merges.txt")) as f:
        for satir in f:
            x, y = map(int, satir.split()); tok.append(tok[x] + tok[y]); birlesim.append((x, y))
    assert len(tok) == m["vocab_size"], (len(tok), m["vocab_size"])
    metin = ["".join(bu[b] for b in t) for t in tok]
    gorulen = {}
    for i, t in enumerate(metin):  # aynı bayt dizisi iki kez oluşursa llama.cpp sözlüğü bozulur: ikinciyi işaretle
        if t in gorulen: metin[i] = f"[TEKRAR{i}]"
        else: gorulen[t] = i
    tekrar = sum(1 for t in metin if t.startswith("[TEKRAR"))
    merges = [f"{metin[x]} {metin[y]}" for x, y in birlesim]
    tur = [1] * len(metin)

    # tensörler (ad, numpy dizisi); ggml boyut sırası numpy'nin tersi
    T = [("token_embd.weight", sd["tok.weight"]), ("position_embd.weight", sd["pos.weight"])]
    for i in range(L):
        p = f"bloklar.{i}."
        T += [(f"blk.{i}.attn_norm.weight", sd[p + "ln1.weight"]), (f"blk.{i}.attn_norm.bias", sd[p + "ln1.bias"]),
              (f"blk.{i}.attn_qkv.weight", sd[p + "qkv.weight"]), (f"blk.{i}.attn_qkv.bias", sd[p + "qkv.bias"]),
              (f"blk.{i}.attn_output.weight", sd[p + "proj.weight"]), (f"blk.{i}.attn_output.bias", sd[p + "proj.bias"]),
              (f"blk.{i}.ffn_norm.weight", sd[p + "ln2.weight"]), (f"blk.{i}.ffn_norm.bias", sd[p + "ln2.bias"]),
              (f"blk.{i}.ffn_up.weight", sd[p + "mlp.0.weight"]), (f"blk.{i}.ffn_up.bias", sd[p + "mlp.0.bias"]),
              (f"blk.{i}.ffn_down.weight", sd[p + "mlp.2.weight"]), (f"blk.{i}.ffn_down.bias", sd[p + "mlp.2.bias"])]
    T += [("output_norm.weight", sd["ln.weight"]), ("output_norm.bias", sd["ln.bias"]), ("output.weight", sd["bas.weight"])]
    T = [(ad, t.detach().contiguous().float().numpy()) for ad, t in T]

    kvs = [kv("general.architecture", STR, "gpt2"), kv("general.name", STR, a.ad), kv("general.alignment", U32, HIZA),
           kv("general.license", STR, "CC-BY-SA-4.0"),
           kv("gpt2.context_length", U32, m["ctx"]), kv("gpt2.embedding_length", U32, m["d_model"]),
           kv("gpt2.feed_forward_length", U32, 4 * m["d_model"]), kv("gpt2.block_count", U32, L),
           kv("gpt2.attention.head_count", U32, m["n_head"]), kv("gpt2.attention.layer_norm_epsilon", F32, 1e-5),
           kv("tokenizer.ggml.model", STR, "gpt2"), kv("tokenizer.ggml.pre", STR, "gpt-2"),
           kv("tokenizer.ggml.tokens", ARR, (STR, metin)), kv("tokenizer.ggml.token_type", ARR, (I32, tur)),
           kv("tokenizer.ggml.merges", ARR, (STR, merges)),
           kv("tokenizer.ggml.eos_token_id", U32, 0), kv("tokenizer.ggml.bos_token_id", U32, 0),
           kv("tokenizer.ggml.add_bos_token", BOOL, False)]

    bilgi = b""; ofs = 0; veri = []
    for ad, x in T:
        bilgi += s(ad) + struct.pack("<I", x.ndim) + b"".join(struct.pack("<Q", d) for d in reversed(x.shape))
        bilgi += struct.pack("<IQ", 0, ofs)  # 0 = F32
        b = x.astype("<f4").tobytes(); veri.append(b)
        ofs += len(b); ofs += (-ofs) % HIZA
    bas = b"GGUF" + struct.pack("<IQQ", 3, len(T), len(kvs)) + b"".join(kvs) + bilgi
    with open(a.cikti + ".tmp", "wb") as f:
        f.write(bas); f.write(b"\0" * ((-len(bas)) % HIZA))
        for b in veri:
            f.write(b); f.write(b"\0" * ((-len(b)) % HIZA))
    os.replace(a.cikti + ".tmp", a.cikti)
    h = hashlib.sha256(open(a.cikti, "rb").read()).hexdigest()
    print(json.dumps({"cikti": a.cikti, "bayt": os.path.getsize(a.cikti), "sha256": h, "tensor": len(T),
                      "sozluk": len(metin), "tekrar_token": tekrar}, ensure_ascii=False))


if __name__ == "__main__":
    main()
