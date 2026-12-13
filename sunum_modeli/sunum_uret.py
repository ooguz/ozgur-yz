# SPDX-License-Identifier: GPL-3.0-or-later
"""Sunum modeliyle ana hattan Beamer üretir (açgözlü, deterministik).

Tek ana hat:   python sunum_uret.py --agirlik A.pt --bpe BPE/ ana_hat.md > sunum.tex
Test kümesi:   python sunum_uret.py --agirlik A.pt --bpe BPE/ --test test_v1.jsonl --cikti uretim.jsonl
Uzun ana hat:  ön bilgi + ilk bölüm 'deste' kipinde, kalan her bölüm 'bolum' kipinde üretilir ve
               \\end{document}'tan önce eklenir (bağlam 2048 token olduğu için).
Model: kod_ana/egit/kod_model.KodModel; üretim için KV önbellekli kendi ileri geçişi (eğitimdekiyle aynı hesap).
"""
import argparse, json, os, sys
import torch
import torch.nn.functional as F

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)


@torch.no_grad()
def uret(model, ids, en_cok, dur_kimlik, ctx):
    """Açgözlü üretim, KV önbellekli. ids: istem kimlikleri. Dönüş: yeni kimlikler (dur_kimlik hariç)."""
    from kod_model import rope
    dev = model.tok.weight.device
    x_ids = torch.tensor([ids], device=dev)
    onb = [None] * len(model.bloklar)
    out = []
    konum = 0
    while True:
        T = x_ids.shape[1]
        x = model.tok(x_ids)
        cos, sin = model.cos[konum:konum + T], model.sin[konum:konum + T]
        for bi, b in enumerate(model.bloklar):
            B, _, C = x.shape; a = b.n1(x)
            q, k, v = (l(a).view(B, T, b.h, b.hd).transpose(1, 2) for l in (b.q, b.k, b.v))
            q, k = rope(b.qn(q), cos, sin), rope(b.kn(k), cos, sin)
            if onb[bi] is not None:
                k = torch.cat([onb[bi][0], k], 2); v = torch.cat([onb[bi][1], v], 2)
            onb[bi] = (k, v)
            y = F.scaled_dot_product_attention(q, k, v, is_causal=(T > 1 and konum == 0))
            x = x + b.o(y.transpose(1, 2).reshape(B, T, C))
            bb = b.n2(x); x = x + b.down(F.silu(b.gate(bb)) * b.up(bb))
        lo = F.linear(model.n(x[:, -1]), model.tok.weight)
        nxt = int(lo.float().argmax(-1))
        konum += T
        if nxt == dur_kimlik or len(out) >= en_cok or konum >= ctx:
            return out
        out.append(nxt)
        x_ids = torch.tensor([[nxt]], device=dev)


class Uretici:
    def __init__(s, agirlik, bpe_klasor, config, cihaz="cpu", kod_dizini=None):
        sys.path.insert(0, kod_dizini or BURASI)
        import kod_model, bpe_kod
        cfg = json.load(open(config)); s.ctx = cfg["model"]["ctx"]
        s.model = kod_model.KodModel(cfg["model"])
        c = torch.load(agirlik, map_location="cpu", weights_only=True)
        s.model.load_state_dict(c["model"] if "model" in c else c); s.model.eval().to(cihaz)
        s.bpe = bpe_kod.BPE(bpe_klasor)

    def tek(s, ana_hat, kip):
        import sft_kodla
        ist = sft_kodla.istem(s.bpe, ana_hat, kip)
        yeni = uret(s.model, ist, s.ctx - len(ist), s.bpe.ozel["<|endoftext|>"], s.ctx)
        return s.bpe.coz(yeni)

    def sunum(s, ana_hat):
        """Uzun ana hattı bölüm bölüm üretir."""
        import anahat
        ah = anahat.ayristir(ana_hat)
        bolumler = ah["bolumler"]
        ilk = anahat.ana_hat_yaz({"on": ah["on"], "bolumler": bolumler[:1]})
        tex = s.tek(ilk, "deste")
        # İlk parça tek bölümlük bir deste olarak üretildiği için yazıcı (ve model) içindekiler slaydını
        # koymaz; tüm ana hatta iki ya da daha çok adlı bölüm varsa yazıcının yapacağı gibi burada eklenir.
        if sum(1 for b in bolumler if b["ad"]) >= 2 and "\\tableofcontents" not in tex:
            k = tex.find("\\end{frame}", max(0, tex.find("\\titlepage")))
            if k >= 0:
                k += len("\\end{frame}")
                dil = ah["on"].get("dil", "tr") if ah["on"].get("dil", "tr") in anahat.ICINDEKILER else "tr"
                tex = (tex[:k] + "\n\n\\begin{frame}{" + anahat.ICINDEKILER[dil] + "}\n  \\tableofcontents\n\\end{frame}"
                       + tex[k:])
        ek = []
        for b in bolumler[1:]:
            ek.append(s.tek(anahat.ana_hat_yaz({"on": {}, "bolumler": [b]}), "bolum").rstrip("\n"))
        if ek:
            son = tex.rfind("\\end{document}")
            if son < 0:
                tex = tex.rstrip("\n") + "\n"; son = len(tex)
            tex = tex[:son] + "\n\n".join(ek) + "\n\n" + tex[son:]
        return tex


def main():
    a = argparse.ArgumentParser()
    a.add_argument("ana_hat", nargs="?"); a.add_argument("--agirlik", required=True); a.add_argument("--bpe", required=True)
    a.add_argument("--config", default=os.path.join(BURASI, "config_sunum_sft.json"))
    a.add_argument("--kod-dizini"); a.add_argument("--cihaz", default="cuda" if torch.cuda.is_available() else "cpu")
    a.add_argument("--test"); a.add_argument("--cikti")
    g = a.parse_args()
    torch.manual_seed(0)
    u = Uretici(g.agirlik, g.bpe, g.config, g.cihaz, g.kod_dizini)
    if g.test:
        with open(g.cikti, "w", encoding="utf-8") as o:
            for k, s in enumerate(open(g.test, encoding="utf-8")):
                d = json.loads(s)
                d["uretilen"] = u.tek(d["girdi"], d["kip"])
                o.write(json.dumps(d, ensure_ascii=False) + "\n"); o.flush()
                print(k, d["id"], len(d["uretilen"]), flush=True)
    else:
        sys.stdout.write(u.sunum(open(g.ana_hat, encoding="utf-8").read()))


if __name__ == "__main__":
    main()
