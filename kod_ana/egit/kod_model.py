"""Ana kod modeli: llama.cpp 'qwen3' mimarisiyle birebir aynı hesap.
RMSNorm (eps 1e-6), kafa başına q/k RMSNorm (QK-norm), RoPE NEOX düzeni (yarıları döndür), SwiGLU, sapma yok,
konum gömmesi yok, çıkış katmanı token gömmesine bağlı (GGUF'ta output.weight yazılmaz)."""
import torch
import torch.nn as nn
import torch.nn.functional as F

EPS = 1e-6
SDPA_SECIM = [None]   # egitim betiği seçer (None = varsayılan)


class RMSNorm(nn.Module):
    def __init__(s, d):
        super().__init__(); s.weight = nn.Parameter(torch.ones(d))
    def forward(s, x):
        x32 = x.float()
        return (x32 * torch.rsqrt(x32.pow(2).mean(-1, keepdim=True) + EPS)).type_as(x) * s.weight.type_as(x)


def rope_tablosu(ctx, hd, theta):
    f = 1.0 / (theta ** (torch.arange(0, hd, 2, dtype=torch.float64) / hd))
    a = torch.outer(torch.arange(ctx, dtype=torch.float64), f)
    return a.cos().float(), a.sin().float()


def rope(x, cos, sin):
    """NEOX: x = [x1 | x2] (yarılar); (x1, x2) -> (x1 cos - x2 sin, x2 cos + x1 sin)."""
    T = x.shape[-2]; c, s_ = cos[:T].to(x.dtype), sin[:T].to(x.dtype)
    x1, x2 = x.chunk(2, dim=-1)
    return torch.cat((x1 * c - x2 * s_, x2 * c + x1 * s_), dim=-1)


class Blok(nn.Module):
    def __init__(s, m):
        super().__init__(); d, h = m["d_model"], m["n_head"]; s.h, s.hd = h, d // h
        s.n1, s.n2 = RMSNorm(d), RMSNorm(d)
        s.q, s.k, s.v, s.o = (nn.Linear(d, d, bias=False) for _ in range(4))
        s.qn, s.kn = RMSNorm(s.hd), RMSNorm(s.hd)
        s.gate, s.up = nn.Linear(d, m["ffn"], bias=False), nn.Linear(d, m["ffn"], bias=False)
        s.down = nn.Linear(m["ffn"], d, bias=False)
    def forward(s, x, cos, sin):
        B, T, C = x.shape; a = s.n1(x)
        q, k, v = (l(a).view(B, T, s.h, s.hd).transpose(1, 2) for l in (s.q, s.k, s.v))
        q, k = rope(s.qn(q), cos, sin), rope(s.kn(k), cos, sin)
        if SDPA_SECIM[0] is None:
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        else:
            from torch.nn.attention import sdpa_kernel
            with sdpa_kernel(SDPA_SECIM[0]): y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + s.o(y.transpose(1, 2).reshape(B, T, C))
        b = s.n2(x)
        return x + s.down(F.silu(s.gate(b)) * s.up(b))


class KodModel(nn.Module):
    def __init__(s, m):
        super().__init__(); s.m = m
        s.tok = nn.Embedding(m["vocab_size"], m["d_model"])
        s.bloklar = nn.ModuleList(Blok(m) for _ in range(m["n_layer"]))
        s.n = RMSNorm(m["d_model"])
        cos, sin = rope_tablosu(m["ctx"], m["d_model"] // m["n_head"], m.get("rope_theta", 10000.0))
        s.register_buffer("cos", cos, persistent=False); s.register_buffer("sin", sin, persistent=False)
        s.apply(s._ilk)
        for b in s.bloklar:   # artık katmanlar: GPT-2 / v3 ile aynı ölçek
            for p in (b.o.weight, b.down.weight): nn.init.normal_(p, 0.0, 0.02 / (2 * m["n_layer"]) ** 0.5)
    @staticmethod
    def _ilk(mod):
        if isinstance(mod, (nn.Linear, nn.Embedding)): nn.init.normal_(mod.weight, 0.0, 0.02)
    def forward(s, idx, hedef=None):
        x = s.tok(idx)
        for b in s.bloklar: x = b(x, s.cos, s.sin)
        lo = F.linear(s.n(x), s.tok.weight)
        if hedef is None: return lo, None
        return lo, F.cross_entropy(lo.float().view(-1, lo.size(-1)), hedef.reshape(-1))
