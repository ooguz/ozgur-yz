# SPDX-License-Identifier: GPL-3.0-or-later
"""Kod SFT değerlendirmesi: açgözlü üretim + testleri çalıştırma (pass@1) + başvuru cevabı kaybı.

Kipler (--istem):
  sft    [fs] "istek.md\\n" istek "\\n" [fs] yol "\\n" onek       (SFT biçimi)
  temel  [fs] yol "\\n" onek                                       (temel modelin en adil hali: yalnız dosya öneki;
                                                                   MBPP'de onek boş olduğundan istek yorum satırı olarak
                                                                   DEĞİL, hiç verilmez -> MBPP temelde anlamsız, raporlanmaz)
Üretim [endoftext] ya da [file_sep]'te durur, en çok --en-cok token. Python kodu = onek + üretim.
Çıktı: --cikti klasörüne <kume>.jsonl (id, uretim, uretim_sha256, gecti, neden) ve ozet.json
(küme başına pass@1, ortalama başvuru cevap kaybı, tüm üretimlerin birleşik sha256'sı -> ×2 karşılaştırma için).
Kullanım: python3 degerlendir.py --agirlik agirlik.pt --config config.json --bpe BPE/ --kume deg/humaneval.jsonl
          --kume deg/mbpp.jsonl --kume deg/exercism_py.jsonl --istem sft --cikti sonuc/ [--cihaz cuda --bf16] [--sinir N]
"""
import argparse, hashlib, json, os, sys, time
import torch
import torch.nn.functional as F
BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI); sys.path.insert(0, os.path.join(BURASI, "..", "veri"))
import uret, calistir   # noqa


def istem_kodla(bpe, o, kip):
    fs = bpe.ozel["<|file_sep|>"]
    dosya = [fs] + bpe.kodla(o["yol"] + "\n" + o["onek"])
    if kip == "temel": return dosya
    return [fs] + bpe.kodla("istek.md\n" + o["istek"] + "\n") + dosya


@torch.no_grad()
def cevap_kaybi(model, ist, cevap, cihaz, oto):
    x = torch.tensor([ist + cevap], device=cihaz)
    with oto(): lo = model(x[:, :-1])[0].float()
    hedef = x[0, 1:].clone(); hedef[:len(ist) - 1] = -100
    return F.cross_entropy(lo[0], hedef, ignore_index=-100, reduction="sum").item(), len(cevap)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--agirlik", required=True); a.add_argument("--config", required=True); a.add_argument("--bpe", required=True)
    a.add_argument("--kume", action="append", required=True); a.add_argument("--istem", choices=["sft", "temel"], default="sft")
    a.add_argument("--cikti", required=True); a.add_argument("--cihaz", default="cpu"); a.add_argument("--bf16", action="store_true")
    a.add_argument("--en-cok", type=int, default=384); a.add_argument("--sinir", type=int)
    a.add_argument("--kod-dizini", default=os.path.join(BURASI, "..", "..", "kod_ana", "egit"))
    g = a.parse_args()
    sys.path.insert(0, g.kod_dizini)
    import kod_model, bpe_kod
    torch.use_deterministic_algorithms(True); torch.backends.cuda.matmul.allow_tf32 = False
    cfg = json.load(open(g.config)); m = cfg["model"]
    model = kod_model.KodModel(m)
    c = torch.load(g.agirlik, map_location="cpu", weights_only=True); model.load_state_dict(c.get("model", c)); del c
    model = model.to(g.cihaz).eval()
    oto = lambda: torch.autocast(g.cihaz, dtype=torch.bfloat16, enabled=g.bf16)
    bpe = bpe_kod.BPE(g.bpe); dur = {bpe.ozel["<|endoftext|>"], bpe.ozel["<|file_sep|>"]}
    os.makedirs(g.cikti, exist_ok=True); ozet = {"istem": g.istem, "agirlik_sha256": hashlib.sha256(open(g.agirlik, "rb").read()).hexdigest(),
                                                  "en_cok": g.en_cok, "bf16": g.bf16, "cihaz": g.cihaz, "kumeler": {}}; sureler = {}
    for kp in g.kume:
        ad = os.path.basename(kp)[:-6]; kayitlar = []; h = hashlib.sha256(); kt = kn = 0; t0 = time.time()
        ornekler = [json.loads(s) for s in open(kp, encoding="utf-8")][:g.sinir]
        for o in ornekler:
            ist = istem_kodla(bpe, o, g.istem)
            cevap = bpe.kodla(o["cevap"] + "\n") + [bpe.ozel["<|endoftext|>"]]
            if len(ist) + g.en_cok > m["ctx"]:   # istem sığmıyor: kesilmez, başarısız sayılır
                kayitlar.append({"id": o["id"], "uretim": "", "durdu": False, "gecti": False, "neden": "istem_uzun",
                                 "uretim_sha256": None}); h.update(b"\1"); continue
            out, durdu = uret.uret(model, ist, g.en_cok, dur, ctx=m["ctx"], cihaz=g.cihaz, oto=oto)
            metin = bpe.coz(out); h.update(metin.encode("utf-8") + b"\0")
            gecti, neden = calistir.calistir(o, o["onek"] + metin)
            if len(ist) + len(cevap) <= m["ctx"] + 1:
                k, n = cevap_kaybi(model, ist, cevap, g.cihaz, oto); kt += k; kn += n
            kayitlar.append({"id": o["id"], "uretim": metin, "durdu": durdu, "gecti": gecti, "neden": neden,
                             "uretim_sha256": hashlib.sha256(metin.encode("utf-8")).hexdigest()})
        with open(os.path.join(g.cikti, ad + ".jsonl"), "w", encoding="utf-8") as f:
            for r in kayitlar: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        ozet["kumeler"][ad] = {"ornek": len(kayitlar), "pass@1": sum(r["gecti"] for r in kayitlar) / max(1, len(kayitlar)),
                               "gecen": sum(r["gecti"] for r in kayitlar),
                               "istem_uzun": sum(r["neden"] == "istem_uzun" for r in kayitlar), "cevap_kaybi": kt / max(1, kn),
                               "uretimler_sha256": h.hexdigest()}
        sureler[ad] = round(time.time() - t0, 1)
        print(ad, ozet["kumeler"][ad], sureler[ad], flush=True)
    json.dump(ozet, open(os.path.join(g.cikti, "ozet.json"), "w"), indent=1)
    json.dump(sureler, open(os.path.join(g.cikti, "sure.json"), "w"), indent=1)   # ozet.json x2 cmp ile karşılaştırılabilsin


if __name__ == "__main__":
    main()
