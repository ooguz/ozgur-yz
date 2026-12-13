"""egit_gpu_kod.py kontrol noktasını llama.cpp'nin 'llama' mimarisiyle okuyabildiği GGUF dosyasına çevirir.

Kullanım: python kod_pilot/gguf_llama.py --config config.json --ckpt kosu/ckpt.pt --bpe veri/bpe --cikti model.gguf

- araclar/gguf_aktar.py'nin GGUF yazıcısını ve tokenizer aktarımını kullanır (aynı ön bölme sınırlaması geçerli: llama.cpp
  'gpt-2' düzenli ifadesi bizimkinden sayılarda, art arda boşluklarda ve alt çizgide ayrılır; v4'te düzelecek).
- RoPE: egit_gpu_kod.py ardışık çiftleri döndürür = llama.cpp LLAMA_ROPE_TYPE_NORM; q/k ağırlıkları olduğu gibi yazılır
  (HF dönüştürücüsündeki permütasyon gerekmez).
- FIM: tokenizer.ggml.fim_pre/suf/mid_token_id = 0/1/2 (llama-server /infill bunları kullanır); kimlik 0-2 kontrol token'ı.
- Ağırlıklar float32.
"""
import argparse, hashlib, json, os, struct, sys
import torch

_O = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_O, os.path.join(_O, "..", "araclar")]
from gguf_aktar import bayt_unicode, s, kv, U32, I32, F32, BOOL, STR, ARR, HIZA  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True); ap.add_argument("--bpe", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--ad", default="ozgur-kod-pilot")
    a = ap.parse_args()
    m = json.load(open(a.config))["model"]
    sd = torch.load(a.ckpt, weights_only=False, map_location="cpu")["model"]
    L, d, h = m["n_layer"], m["d_model"], m["n_head"]
    assert not m.get("qk_norm"), "llama mimarisinde q/k normu yok"

    bu = bayt_unicode(); tok = [bytes([i]) for i in range(256)]; birlesim = []
    with open(os.path.join(a.bpe, "merges.txt")) as f:
        for satir in f:
            x, y = map(int, satir.split()); tok.append(tok[x] + tok[y]); birlesim.append((x, y))
    assert len(tok) == m["vocab_size"], (len(tok), m["vocab_size"])
    metin = ["".join(bu[b] for b in t) for t in tok]; gorulen = {}
    for i, t in enumerate(metin):
        if t in gorulen: metin[i] = f"[TEKRAR{i}]"
        else: gorulen[t] = i
    merges = [f"{metin[x]} {metin[y]}" for x, y in birlesim]
    tur = [1] * len(metin); tur[0] = tur[1] = tur[2] = 3

    T = [("token_embd.weight", sd["tok.weight"])]
    for i in range(L):
        p = f"bloklar.{i}."
        T += [(f"blk.{i}.attn_norm.weight", sd[p + "n1.weight"]), (f"blk.{i}.attn_q.weight", sd[p + "q.weight"]),
              (f"blk.{i}.attn_k.weight", sd[p + "k.weight"]), (f"blk.{i}.attn_v.weight", sd[p + "v.weight"]),
              (f"blk.{i}.attn_output.weight", sd[p + "o.weight"]), (f"blk.{i}.ffn_norm.weight", sd[p + "n2.weight"]),
              (f"blk.{i}.ffn_gate.weight", sd[p + "gate.weight"]), (f"blk.{i}.ffn_up.weight", sd[p + "up.weight"]),
              (f"blk.{i}.ffn_down.weight", sd[p + "down.weight"])]
    T += [("output_norm.weight", sd["n.weight"]), ("output.weight", sd["bas.weight"])]
    T = [(ad, t.detach().contiguous().float().numpy()) for ad, t in T]

    kvs = [kv("general.architecture", STR, "llama"), kv("general.name", STR, a.ad), kv("general.alignment", U32, HIZA),
           kv("general.license", STR, "CC-BY-SA-4.0"),
           kv("llama.context_length", U32, m["ctx"]), kv("llama.embedding_length", U32, d),
           kv("llama.feed_forward_length", U32, m["ffn"]), kv("llama.block_count", U32, L),
           kv("llama.attention.head_count", U32, h), kv("llama.attention.head_count_kv", U32, h),
           kv("llama.attention.layer_norm_rms_epsilon", F32, 1e-5), kv("llama.rope.dimension_count", U32, d // h),
           kv("llama.rope.freq_base", F32, float(m.get("rope_theta", 10000.0))), kv("llama.vocab_size", U32, len(metin)),
           kv("tokenizer.ggml.model", STR, "gpt2"), kv("tokenizer.ggml.pre", STR, "gpt-2"),
           kv("tokenizer.ggml.tokens", ARR, (STR, metin)), kv("tokenizer.ggml.token_type", ARR, (I32, tur)),
           kv("tokenizer.ggml.merges", ARR, (STR, merges)),
           kv("tokenizer.ggml.eos_token_id", U32, 0), kv("tokenizer.ggml.bos_token_id", U32, 0),
           kv("tokenizer.ggml.add_bos_token", BOOL, False),
           kv("tokenizer.ggml.fim_pre_token_id", U32, 0), kv("tokenizer.ggml.fim_suf_token_id", U32, 1),
           kv("tokenizer.ggml.fim_mid_token_id", U32, 2)]

    bilgi = b""; ofs = 0; veri = []
    for ad, x in T:
        bilgi += s(ad) + struct.pack("<I", x.ndim) + b"".join(struct.pack("<Q", n) for n in reversed(x.shape))
        bilgi += struct.pack("<IQ", 0, ofs)
        b = x.astype("<f4").tobytes(); veri.append(b); ofs += len(b); ofs += (-ofs) % HIZA
    bas = b"GGUF" + struct.pack("<IQQ", 3, len(T), len(kvs)) + b"".join(kvs) + bilgi
    with open(a.cikti + ".tmp", "wb") as f:
        f.write(bas); f.write(b"\0" * ((-len(bas)) % HIZA))
        for b in veri:
            f.write(b); f.write(b"\0" * ((-len(b)) % HIZA))
    os.replace(a.cikti + ".tmp", a.cikti)
    hs = hashlib.sha256(open(a.cikti, "rb").read()).hexdigest()
    print(json.dumps({"cikti": a.cikti, "bayt": os.path.getsize(a.cikti), "sha256": hs, "tensor": len(T)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
