# SPDX-License-Identifier: GPL-3.0-or-later
"""GPT-2 124M (OpenAI, MIT) için standart.py uyum katmanı: yalnız ölçüm kalibrasyonu, eğitim yok.

standart.py `--egit` klasöründen `egit_gpu_v2` modülünü (GPT, sabitle, agirlik_ozeti, CIHAZ) ve depo
tokenizer klasöründen `bpe` modülünü yükler. Bu dosya o adla GPT-2 mimarisini sunar ve `bpe` adına GPT-2'nin
bayt düzeyi BPE'sini kaydeder (standart.py değiştirilmez). Paket gerekmez: yalnız torch ve standart kütüphane.
Ayarlar egit_gpu_v2.py ile aynı: TF32 kapalı, matmul "highest", deterministik algoritmalar, SDPA math.
"""
import hashlib, json, math, os, random, re, sys, types
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.attention import sdpa_kernel, SDPBackend

CIHAZ = torch.device("cuda")


def sabitle(seed, threads):
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_float32_matmul_precision("highest")
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt(); torch.set_num_threads(threads)


class Conv1D(nn.Module):  # GPT-2 düzeni: ağırlık (girdi, çıktı)
    def __init__(s, i, o):
        super().__init__(); s.weight = nn.Parameter(torch.empty(i, o)); s.bias = nn.Parameter(torch.zeros(o))
    def forward(s, x):
        return x @ s.weight + s.bias


class Dikkat(nn.Module):
    def __init__(s, d, h):
        super().__init__(); s.c_attn, s.c_proj, s.h = Conv1D(d, 3 * d), Conv1D(d, d), h
    def forward(s, x):
        B, T, C = x.shape
        q, k, v = (t.view(B, T, s.h, C // s.h).transpose(1, 2) for t in s.c_attn(x).split(C, dim=2))
        with sdpa_kernel(SDPBackend.MATH):
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        return s.c_proj(y.transpose(1, 2).reshape(B, T, C))


class MLP(nn.Module):
    def __init__(s, d):
        super().__init__(); s.c_fc, s.c_proj = Conv1D(d, 4 * d), Conv1D(4 * d, d)
    def forward(s, x):
        return s.c_proj(F.gelu(s.c_fc(x), approximate="tanh"))  # gelu_new


class Blok(nn.Module):
    def __init__(s, d, h):
        super().__init__()
        s.ln_1, s.attn, s.ln_2, s.mlp = nn.LayerNorm(d, eps=1e-5), Dikkat(d, h), nn.LayerNorm(d, eps=1e-5), MLP(d)
    def forward(s, x):
        x = x + s.attn(s.ln_1(x)); return x + s.mlp(s.ln_2(x))


class GPT(nn.Module):
    def __init__(s, c):
        super().__init__()
        d = c["d_model"]
        s.wte, s.wpe = nn.Embedding(c["vocab_size"], d), nn.Embedding(c.get("n_positions", 1024), d)
        s.h = nn.ModuleList(Blok(d, c["n_head"]) for _ in range(c["n_layer"]))
        s.ln_f = nn.LayerNorm(d, eps=1e-5)
    def forward(s, idx, hedef=None):
        x = s.wte(idx) + s.wpe(torch.arange(idx.shape[1], device=idx.device))
        for b in s.h:
            x = b(x)
        logits = s.ln_f(x) @ s.wte.weight.T  # bağlı çıktı katmanı
        kayip = None if hedef is None else F.cross_entropy(logits.view(-1, logits.size(-1)), hedef.view(-1))
        return logits, kayip


def agirlik_ozeti(model):
    h = hashlib.sha256()
    for ad, t in sorted(model.state_dict().items()):
        h.update(ad.encode()); h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


# --- GPT-2 bayt düzeyi BPE (vocab.json + merges.txt) ---
def _bayt_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]; n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b); cs.append(256 + n); n += 1
    return dict(zip(bs, map(chr, cs)))


# GPT-2'nin ön bölme ifadesi \p{L}/\p{N} kullanır; `regex` paketi kurulu olmadığı için standart re ile
# yaklaşık karşılığı: \p{L} -> [^\W\d_], \p{N} -> \d, diğerleri -> (?:[^\s\w]|_). Fark yalnız ², ½ gibi\n# Nd dışı sayı karakterlerinde çıkar (harf sayılırlar). İngilizce metinde fark beklenmez (bkz. RAPOR.md).
ON_BOLME = re.compile(r"""'s|'t|'re|'ve|'m|'ll|'d| ?[^\W\d_]+| ?\d+| ?(?:[^\s\w]|_)+|\s+(?!\S)|\s+""")


class BPE:
    def __init__(s, klasor):
        s.kodlar = json.load(open(os.path.join(klasor, "vocab.json"), encoding="utf-8"))
        satirlar = open(os.path.join(klasor, "merges.txt"), encoding="utf-8").read().split("\n")[1:]
        s.sira = {tuple(l.split()): i for i, l in enumerate(satirlar) if l.strip()}
        s.b2u = _bayt_unicode(); u2b = {v: k for k, v in s.b2u.items()}
        s.tok = [b""] * len(s.kodlar)
        for t, i in s.kodlar.items():
            s.tok[i] = bytes(u2b[ch] for ch in t)
        s.onbellek = {}
    def _parca(s, w):
        p = list(w)
        while len(p) > 1:
            ciftler = [(s.sira.get((p[i], p[i + 1]), 1 << 30), i) for i in range(len(p) - 1)]
            r, i = min(ciftler)
            if r == 1 << 30:
                break
            a, b = p[i], p[i + 1]; yeni, j = [], 0
            while j < len(p):
                if j < len(p) - 1 and p[j] == a and p[j + 1] == b:
                    yeni.append(a + b); j += 2
                else:
                    yeni.append(p[j]); j += 1
            p = yeni
        return [s.kodlar[x] for x in p]
    def kodla(s, metin):
        out = []
        for w in ON_BOLME.findall(metin):
            u = "".join(s.b2u[b] for b in w.encode("utf-8"))
            k = s.onbellek.get(u)
            if k is None:
                k = s.onbellek[u] = s._parca(u)
            out.extend(k)
        return out
    def coz(s, kimlikler):
        return b"".join(s.tok[i] for i in kimlikler).decode("utf-8", errors="replace")


_m = types.ModuleType("bpe"); _m.BPE = BPE; sys.modules["bpe"] = _m  # standart.py'nin `from bpe import BPE`'si bunu alır
