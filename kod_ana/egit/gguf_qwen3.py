"""Ana kod modeli (kod_model.KodModel) kontrol noktasını llama.cpp 'qwen3' mimarili GGUF'a çevirir.

Kullanım: python gguf_qwen3.py --config config.json --ckpt kosu/ckpt.pt --bpe bpe/ --cikti model.gguf [--f16]

- Bağımlılık yok (numpy + torch); GGUF v3 burada yazılır. Ağırlıklar float32 (ya da --f16), değiştirilmeden.
- Hesap llama.cpp qwen3 ile aynı: RMSNorm eps 1e-6, attn_q_norm/attn_k_norm, RoPE NEOX; output.weight yazılmaz
  (bağlı gömme, llama.cpp token_embd'i kullanır).
- Tokenizer: bpe_kod.py'nin BPE'si "gpt2" modeli + "qwen2" ön bölmesiyle; özel token'lar kontrol token'ı.
  FIM: fim_pre/suf/mid; eot = <|fim_end|> (orta sonu, üretim orada durur); eos = <|endoftext|>; fim_sep = <|file_sep|>.
  Eğitimdeki FIM sırası SPM: llama-server --spm-infill.
"""
import argparse, hashlib, json, os, struct, sys
import numpy as np
import torch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tokenizer"))
from bpe_kod import OZEL  # noqa: E402

U32, I32, F32, BOOL, STR, ARR = 4, 5, 6, 7, 8, 9
HIZA = 32


def bayt_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]; n = 0
    for b in range(256):
        if b not in bs: bs.append(b); cs.append(256 + n); n += 1
    return {b: chr(c) for b, c in zip(bs, cs)}


def s(x):
    b = x.encode("utf-8"); return struct.pack("<Q", len(b)) + b


def kv(anahtar, tur, deger):
    out = s(anahtar) + struct.pack("<I", tur)
    if tur == STR: return out + s(deger)
    if tur == U32: return out + struct.pack("<I", deger)
    if tur == F32: return out + struct.pack("<f", deger)
    if tur == BOOL: return out + struct.pack("<?", deger)
    if tur == ARR:
        et, liste = deger; out += struct.pack("<IQ", et, len(liste))
        if et == STR: return out + b"".join(s(x) for x in liste)
        if et == I32: return out + struct.pack(f"<{len(liste)}i", *liste)
    raise ValueError(tur)


def tokenizer_kv(bpe):
    bu = bayt_unicode(); tok = [bytes([i]) for i in range(256)]; birlesim = []
    with open(os.path.join(bpe, "merges.txt")) as f:
        for satir in f:
            x, y = map(int, satir.split()); tok.append(tok[x] + tok[y]); birlesim.append((x, y))
    metin = ["".join(bu[b] for b in t) for t in tok]
    assert len(set(metin)) == len(metin), "aynı metinli iki token var"
    merges = [f"{metin[x]} {metin[y]}" for x, y in birlesim]
    ozel = {t: len(metin) + i for i, t in enumerate(OZEL)}
    metin += OZEL; tur = [1] * len(tok) + [3] * len(OZEL)
    return len(metin), [
        kv("tokenizer.ggml.model", STR, "gpt2"), kv("tokenizer.ggml.pre", STR, "qwen2"),
        kv("tokenizer.ggml.tokens", ARR, (STR, metin)), kv("tokenizer.ggml.token_type", ARR, (I32, tur)),
        kv("tokenizer.ggml.merges", ARR, (STR, merges)), kv("tokenizer.ggml.add_bos_token", BOOL, False),
        kv("tokenizer.ggml.bos_token_id", U32, ozel["<|endoftext|>"]),
        kv("tokenizer.ggml.eos_token_id", U32, ozel["<|endoftext|>"]),
        kv("tokenizer.ggml.eot_token_id", U32, ozel["<|fim_end|>"]),
        kv("tokenizer.ggml.fim_pre_token_id", U32, ozel["<|fim_prefix|>"]),
        kv("tokenizer.ggml.fim_suf_token_id", U32, ozel["<|fim_suffix|>"]),
        kv("tokenizer.ggml.fim_mid_token_id", U32, ozel["<|fim_middle|>"]),
        kv("tokenizer.ggml.fim_sep_token_id", U32, ozel["<|file_sep|>"])]


def yaz(sd, m, bpe, cikti, ad="ozgur-kod", f16=False):
    L, d, h = m["n_layer"], m["d_model"], m["n_head"]
    n_tok, tkv = tokenizer_kv(bpe); assert n_tok == m["vocab_size"], (n_tok, m["vocab_size"])
    T = [("token_embd.weight", sd["tok.weight"])]
    for i in range(L):
        p = f"bloklar.{i}."
        T += [(f"blk.{i}.attn_norm.weight", sd[p + "n1.weight"]), (f"blk.{i}.attn_q.weight", sd[p + "q.weight"]),
              (f"blk.{i}.attn_k.weight", sd[p + "k.weight"]), (f"blk.{i}.attn_v.weight", sd[p + "v.weight"]),
              (f"blk.{i}.attn_q_norm.weight", sd[p + "qn.weight"]), (f"blk.{i}.attn_k_norm.weight", sd[p + "kn.weight"]),
              (f"blk.{i}.attn_output.weight", sd[p + "o.weight"]), (f"blk.{i}.ffn_norm.weight", sd[p + "n2.weight"]),
              (f"blk.{i}.ffn_gate.weight", sd[p + "gate.weight"]), (f"blk.{i}.ffn_up.weight", sd[p + "up.weight"]),
              (f"blk.{i}.ffn_down.weight", sd[p + "down.weight"])]
    T += [("output_norm.weight", sd["n.weight"])]
    T = [(a, t.detach().float().contiguous().numpy()) for a, t in T]
    kvs = [kv("general.architecture", STR, "qwen3"), kv("general.name", STR, ad), kv("general.alignment", U32, HIZA),
           kv("general.license", STR, "CC-BY-SA-4.0"),
           kv("qwen3.context_length", U32, m["ctx"]), kv("qwen3.embedding_length", U32, d),
           kv("qwen3.feed_forward_length", U32, m["ffn"]), kv("qwen3.block_count", U32, L),
           kv("qwen3.attention.head_count", U32, h), kv("qwen3.attention.head_count_kv", U32, h),
           kv("qwen3.attention.key_length", U32, d // h), kv("qwen3.attention.value_length", U32, d // h),
           kv("qwen3.attention.layer_norm_rms_epsilon", F32, 1e-6),
           kv("qwen3.rope.freq_base", F32, float(m.get("rope_theta", 10000.0)))] + tkv
    bilgi = b""; ofs = 0; veri = []
    for a, x in T:
        tip = 1 if (f16 and x.ndim == 2) else 0   # 0 = F32, 1 = F16 (normlar her zaman F32)
        b = x.astype("<f2" if tip else "<f4").tobytes()
        bilgi += s(a) + struct.pack("<I", x.ndim) + b"".join(struct.pack("<Q", n) for n in reversed(x.shape))
        bilgi += struct.pack("<IQ", tip, ofs); veri.append(b); ofs += len(b); ofs += (-ofs) % HIZA
    bas = b"GGUF" + struct.pack("<IQQ", 3, len(T), len(kvs)) + b"".join(kvs) + bilgi
    with open(cikti + ".tmp", "wb") as f:
        f.write(bas); f.write(b"\0" * ((-len(bas)) % HIZA))
        for b in veri: f.write(b); f.write(b"\0" * ((-len(b)) % HIZA))
    os.replace(cikti + ".tmp", cikti)
    h_ = hashlib.sha256()
    with open(cikti, "rb") as f:
        for blok in iter(lambda: f.read(1 << 24), b""): h_.update(blok)
    return {"cikti": cikti, "bayt": os.path.getsize(cikti), "sha256": h_.hexdigest(), "tensor": len(T)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True); ap.add_argument("--bpe", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--ad", default="ozgur-kod"); ap.add_argument("--f16", action="store_true")
    a = ap.parse_args()
    m = json.load(open(a.config))["model"]
    sd = torch.load(a.ckpt, weights_only=False, map_location="cpu")["model"]
    print(json.dumps(yaz(sd, m, a.bpe, a.cikti, a.ad, a.f16), ensure_ascii=False))


if __name__ == "__main__":
    main()
