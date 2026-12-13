# SPDX-License-Identifier: GPL-3.0-or-later
"""KodModel için KV önbellekli açgözlü üretim (deterministik: argmax, eşitlikte en küçük kimlik).
Hesap kod_model.KodModel ile aynı modülleri kullanır; tam ileri geçişle eşdeğerliği --sina ile denetlenir.
"""
import torch
import torch.nn.functional as F


@torch.no_grad()
def ileri_kv(model, idx, kv, bas):
    """idx: (1, T) yeni token'lar; kv: blok başına [k, v] ya da None; bas: önbellekteki konum sayısı."""
    x = model.tok(idx); T = idx.shape[1]
    cos, sin = model.cos[bas:bas + T], model.sin[bas:bas + T]
    for i, b in enumerate(model.bloklar):
        B, _, C = x.shape; a = b.n1(x)
        q, k, v = (l(a).view(B, T, b.h, b.hd).transpose(1, 2) for l in (b.q, b.k, b.v))
        q, k = b.qn(q), b.kn(k)
        c, s_ = cos.to(q.dtype), sin.to(q.dtype)
        rot = lambda t: torch.cat((t.chunk(2, -1)[0] * c - t.chunk(2, -1)[1] * s_, t.chunk(2, -1)[1] * c + t.chunk(2, -1)[0] * s_), -1)
        q, k = rot(q), rot(k)
        if kv[i] is not None:
            k = torch.cat((kv[i][0], k), 2); v = torch.cat((kv[i][1], v), 2)
        kv[i] = [k, v]
        if bas == 0:
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        else:   # yeni token'lar önbelleğin tamamını ve kendi aralarında nedensel görür
            S = k.shape[2]; maske = torch.ones(T, S, dtype=torch.bool, device=x.device).tril(S - T)
            y = F.scaled_dot_product_attention(q, k, v, attn_mask=maske)
        x = x + b.o(y.transpose(1, 2).reshape(B, T, C))
        bb = b.n2(x); x = x + b.down(F.silu(b.gate(bb)) * b.up(bb))
    return F.linear(model.n(x[:, -1:]), model.tok.weight)[0, -1]


@torch.no_grad()
def uret(model, istem, en_cok, dur, ctx=2048, cihaz="cpu", oto=None):
    """istem: token listesi. dur: durdurucu token kümesi. Döner: üretilen token'lar (durdurucu hariç), durdu mu."""
    istem = istem[-(ctx - en_cok):] if len(istem) > ctx - en_cok else istem
    kv = [None] * len(model.bloklar); out = []
    ctxm = oto() if oto else torch.autocast("cpu", enabled=False)
    with ctxm:
        lo = ileri_kv(model, torch.tensor([istem], device=cihaz), kv, 0); n = len(istem)
        for _ in range(en_cok):
            t = int(torch.argmax(lo.float()).item())
            if t in dur: return out, True
            out.append(t)
            lo = ileri_kv(model, torch.tensor([[t]], device=cihaz), kv, n); n += 1
    return out, False


@torch.no_grad()
def uret_tam(model, istem, en_cok, dur):
    """Önbelleksiz başvuru (yalnız sınama için)."""
    x = list(istem); out = []
    for _ in range(en_cok):
        lo = model(torch.tensor([x]))[0][0, -1]
        t = int(torch.argmax(lo.float()).item())
        if t in dur: return out, True
        out.append(t); x.append(t)
    return out, False
