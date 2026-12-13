# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcıyla açgözlü üretim (test kümesi ya da tek istek). KV önbelleği yok: her adım tam ileri geçiş (basit, deterministik).

  python sunum_modeli/planlayici/planlayici_uret.py --config C --ckpt W --girdi test.jsonl --cikti tahmin.jsonl [--cihaz cuda] [--bf16]
  python sunum_modeli/planlayici/planlayici_uret.py --config C --ckpt W --istek "…" --metin metin.txt      (tek istek, stdout'a)
Yeniden çalıştırılınca --cikti'de olan kimlikler atlanır (kesintiden devam). Çıktı satırı: {"id", "cikti", "bitti", "token"}.
"""
import argparse, json, os, sys, time
import torch

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(os.path.join(BURASI, "..", ".."))
if not os.path.exists(os.path.join(KOK, "egit_gpu_v3.py")):        # Z240: ~/odak/sunum_modeli, depo ~/odak/ozgur-yz
    KOK = os.environ.get("OZGUR_KOK") or os.path.join(KOK, "ozgur-yz")
sys.path[:0] = [KOK, os.path.join(KOK, "tokenizer"), BURASI]
import egit_gpu_v3 as E, sohbet   # noqa: E402,E401
from bpe import BPE   # noqa: E402
from planlayici_olc import talimat   # noqa: E402


def yukle(config, ckpt, cihaz, threads=4):
    m = json.load(open(config))["model"]
    E.sabitle(0, threads)
    with torch.device("meta"):
        model = E.GPT(m)
    model.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True, mmap=True)["model"], assign=True)
    model.bas.weight = model.tok.weight
    return model.to(cihaz).eval(), m["ctx"]


@torch.no_grad()
def uret(model, ctx, bpe, istek, metin, cihaz, bf16, azami=800):
    k = sohbet.kodla(bpe, [(talimat(istek, metin), None)])[0]
    n0, bitti = len(k), False
    while len(k) - n0 < azami and len(k) < ctx:
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=bf16):
            y = int(model(torch.tensor([k], device=cihaz))[0][0, -1].float().argmax())
        if y == sohbet.SON:
            bitti = True; break
        k.append(y)
    return bpe.coz(k[n0:]), bitti, len(k) - n0


@torch.no_grad()
def _ileri_kv(model, ids, konum, onb):
    """KV önbellekli ileri geçiş (egit_gpu_v3.GPT ile aynı hesap; yalnız çıkarım). onb: blok başına (k, v) ya da None."""
    import torch.nn.functional as F
    x = model.tok(ids) + model.pos(torch.arange(konum, konum + ids.shape[1], device=ids.device))
    for i, b in enumerate(model.bloklar):
        B, T, C = x.shape
        q, k, v = b.qkv(b.ln1(x)).split(C, dim=2)
        q, k, v = (t.view(B, T, b.h, C // b.h).transpose(1, 2) for t in (q, k, v))
        if b.qk_norm:
            q, k = b.q_ln(q).to(v.dtype), b.k_ln(k).to(v.dtype)
        if onb[i] is not None:
            k, v = torch.cat([onb[i][0], k], 2), torch.cat([onb[i][1], v], 2)
        onb[i] = (k, v)
        y = F.scaled_dot_product_attention(q, k, v, is_causal=(T > 1))
        x = x + b.proj(y.transpose(1, 2).reshape(B, T, C))
        x = x + b.mlp(b.ln2(x))
    return model.bas(model.ln(x[:, -1:]))[0, -1]


@torch.no_grad()
def uret_kv(model, ctx, bpe, istek, metin, cihaz, bf16, azami=800):
    """uret() ile aynı sözleşme, KV önbellekli (CPU'da hızlı). Sayısal yol farklı olduğu için çıktı uret()'ten nadiren ayrılabilir."""
    k = sohbet.kodla(bpe, [(talimat(istek, metin), None)])[0]
    n0, bitti, onb = len(k), False, [None] * len(model.bloklar)
    with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=bf16):
        y = int(_ileri_kv(model, torch.tensor([k], device=cihaz), 0, onb).float().argmax())
        while True:
            if y == sohbet.SON:
                bitti = True; break
            k.append(y)
            if len(k) - n0 >= azami or len(k) >= ctx:
                break
            y = int(_ileri_kv(model, torch.tensor([[y]], device=cihaz), len(k) - 1, onb).float().argmax())
    return bpe.coz(k[n0:]), bitti, len(k) - n0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True)
    ap.add_argument("--bpe", default=os.path.join(KOK, "bpe16k_v3_tr6"))
    ap.add_argument("--girdi"); ap.add_argument("--cikti"); ap.add_argument("--istek"); ap.add_argument("--metin")
    ap.add_argument("--cihaz", default="cpu", choices=["cpu", "cuda"]); ap.add_argument("--bf16", action="store_true")
    ap.add_argument("--sdpa", default="math", choices=sorted(E.SDPA)); ap.add_argument("--azami", type=int, default=800)
    ap.add_argument("--kv", action="store_true", help="KV önbellekli üretim (CPU için)")
    a = ap.parse_args()
    E.SDPA_SECIM[0] = E.SDPA[a.sdpa]
    model, ctx = yukle(a.config, a.ckpt, a.cihaz)
    global uret
    if a.kv:
        uret = uret_kv
    bpe = BPE(a.bpe)
    if a.istek:
        metin = open(a.metin, encoding="utf-8").read() if a.metin and os.path.isfile(a.metin) else (a.metin or "")
        c, bitti, n = uret(model, ctx, bpe, a.istek, metin, a.cihaz, a.bf16, a.azami)
        sys.stdout.write(c if c.endswith("\n") else c + "\n")
        print(f"[{n} token, {'bitti' if bitti else 'KESİLDİ'}]", file=sys.stderr)
        return
    yapilan = set()
    if os.path.exists(a.cikti):
        yapilan = {json.loads(l)["id"] for l in open(a.cikti, encoding="utf-8") if l.endswith("\n")}
    test = [json.loads(l) for l in open(a.girdi, encoding="utf-8")]
    t0 = time.time()
    with open(a.cikti, "a", encoding="utf-8") as f:
        for j, o in enumerate(test):
            if o["id"] in yapilan:
                continue
            c, bitti, n = uret(model, ctx, bpe, o["istek"], o["metin"], a.cihaz, a.bf16, a.azami)
            f.write(json.dumps({"id": o["id"], "cikti": c, "bitti": bitti, "token": n}, ensure_ascii=False) + "\n"); f.flush()
            if j % 20 == 0:
                print(f"{j + 1}/{len(test)} {time.time() - t0:.0f} sn", flush=True)


if __name__ == "__main__":
    main()
