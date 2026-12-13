# SPDX-License-Identifier: GPL-3.0-or-later
"""Eğitilmiş modelden deterministik metin üretir.

Kullanım: python uret.py --config config.json --ckpt kosu1/ckpt.pt --istem "Türkiye'nin" [--uzunluk 200]
Varsayılan açgözlü (greedy) çözümleme; --sicaklik > 0 verilirse sabit tohumlu örnekleme yapılır (isteğe bağlı --top-p).
--tekrar-cezasi > 1 daha önce geçen tokenları cezalandırır (CTRL usulü); 1.0 (varsayılan) kapalıdır.
--bpe verilirse istem BPE ile kodlanır, çıktı BPE ile çözülür.
Toplu iş (batch) boyutu her zaman 1'dir; aynı girdi aynı platformda her zaman aynı çıktıyı verir.
"""
import argparse, json, os, sys
import torch
from egit import GPT, sabitle


def model_sinifi(m):
    """v3 (config model.qk_norm) için egit_gpu_v3.GPT (CPU'da SDPA math); diğer config'ler için egit.GPT, eskisi gibi."""
    if m.get("qk_norm"):
        from egit_gpu_v3 import GPT as GPT_v3
        return GPT_v3
    return GPT

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True)
    ap.add_argument("--istem", required=True); ap.add_argument("--uzunluk", type=int, default=200)
    ap.add_argument("--sicaklik", type=float, default=0.0); ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--bpe", help="BPE klasörü (merges.txt); verilmezse bayt düzeyi")
    ap.add_argument("--top-p", type=float, default=1.0, help="örneklemede çekirdek (nucleus) eşiği; 1.0 kapalı")
    ap.add_argument("--tekrar-cezasi", type=float, default=1.0,
                    help="dizide (istem + üretilen) geçmiş tokenların logitine ceza (CTRL usulü: >0 ise böl, <0 ise çarp); 1.0 kapalı")
    a = ap.parse_args()
    cfg = json.load(open(a.config)); m = cfg["model"]
    sabitle(a.tohum, cfg["threads"])
    model = model_sinifi(m)(m); model.load_state_dict(torch.load(a.ckpt, map_location="cpu", mmap=True)["model"]); model.eval()
    g = torch.Generator().manual_seed(a.tohum)
    if a.bpe:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tokenizer"))
        from bpe import BPE
        tk = BPE(a.bpe)
        kodla, coz = tk.kodla, tk.coz
    else:
        kodla = lambda m: list(m.encode("utf-8"))
        coz = lambda k: bytes(k).decode("utf-8", errors="replace")
    idx = torch.tensor([kodla(a.istem)], dtype=torch.long)
    with torch.no_grad():
        for _ in range(a.uzunluk):
            logits = model(idx[:, -m["ctx"]:])[0][:, -1, :]
            if a.tekrar_cezasi != 1.0:  # 1.0'da hiç dokunulmaz: ön tanımlı çıktı önceki sürümle bit düzeyinde aynı
                gecmis = torch.unique(idx[0])
                lg = logits[0, gecmis]
                logits[0, gecmis] = torch.where(lg > 0, lg / a.tekrar_cezasi, lg * a.tekrar_cezasi)
            if a.sicaklik <= 0:
                yeni = logits.argmax(-1, keepdim=True)
            else:
                p = torch.softmax(logits / a.sicaklik, -1)
                if a.top_p < 1.0:
                    sp, si = torch.sort(p[0], descending=True); kes = torch.cumsum(sp, 0) - sp > a.top_p
                    sp[kes] = 0; p = torch.zeros_like(p[0]).scatter(0, si, sp)[None]; p = p / p.sum()
                yeni = torch.multinomial(p, 1, generator=g)
            idx = torch.cat([idx, yeni], dim=1)
    print(coz(idx[0].tolist()))

if __name__ == "__main__":
    main()
