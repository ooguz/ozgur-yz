# SPDX-License-Identifier: GPL-3.0-or-later
"""Kod modeli (kod_ana/egit/kod_model.KodModel, 235M) için SFT: sunum ana hattı -> Beamer.

egit_sft.py'nin (v3 SFT) kod modeline uyarlanmış hali; veri biçimi ve sıralama kuralları aynı:
- Veri: sft_kodla.py çıktısı (manifest.json + egitim/dogrulama .bin/.maske.bin/.ofset.bin); başlangıçta sha256 doğrulanır.
- Sıra: devir başına torch.randperm(tohum + 1000 + devir); adımın örnekleri yalnız (tohum, adım)'dan hesaplanır.
- Mikro toplu iş: örnekler uzunluğa göre sıralanıp dolgulu token sayısı train.mikro_token'ı aşmayacak biçimde bölünür;
  sağdan dolgu (nedensel dikkat). Kayıp = adımdaki cevap tokenlarının CE toplamı / cevap token sayısı.
- Isınma + kosinüs; AdamW foreach/fused kapalı; egit_kod_ana.sabitle (TF32 kapalı, deterministik algoritmalar).
- --devam kesintisiz koşuyla bit düzeyinde aynıdır.
Kullanım:
  python egit_sft_kod.py --config config_sunum_sft.json --veri sunum_bpe/ --cikti kosu/ --baslangic kod_ana/agirlik.pt --bf16
      [--devam kosu/ckpt.pt] [--dur-adim N] [--adim-ozeti] [--cihaz cuda|cpu] [--kod-dizini KOD_ANA_EGIT]
"""
import argparse, hashlib, json, math, os, platform, sys, time
import numpy as np
import torch
import torch.nn.functional as F
from torch.nn.attention import SDPBackend

SDPA = {"math": SDPBackend.MATH, "flash": SDPBackend.FLASH_ATTENTION, "efficient": SDPBackend.EFFICIENT_ATTENTION}


def dosya_ozeti(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def agirlik_ozeti(model):
    h = hashlib.sha256()
    for ad, t in sorted(model.state_dict().items()):
        h.update(ad.encode()); h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def sabitle(seed, threads):
    import random
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_float32_matmul_precision("highest")
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt(); torch.set_num_threads(threads)


def veri_yukle(klasor, bolum, man):
    for ad, s in man["bolumler"][bolum]["dosyalar"].items():
        assert dosya_ozeti(os.path.join(klasor, ad)) == s, f"{ad}: sha256 tutmuyor"
    y = lambda ad, dt: np.fromfile(os.path.join(klasor, ad), dtype=dt)
    return y(f"{bolum}.bin", "<u2"), y(f"{bolum}.maske.bin", "u1"), y(f"{bolum}.ofset.bin", "<i8")


def mikro(veri, idx, ctx, kat=16):
    tok, mas, ofs = veri
    uz = max(int(ofs[i + 1] - ofs[i]) for i in idx) - 1
    uz = min(ctx, (uz + kat - 1) // kat * kat)
    x = np.zeros((len(idx), uz), dtype=np.int64); y = np.full((len(idx), uz), -100, dtype=np.int64)
    for s, i in enumerate(idx):
        t = tok[ofs[i]:ofs[i + 1]].astype(np.int64); m = mas[ofs[i]:ofs[i + 1]]; n = len(t) - 1
        x[s, :n] = t[:-1]; y[s, :n] = np.where(m[1:] == 1, t[1:], -100)
    return torch.from_numpy(x), torch.from_numpy(y)


def bol(veri, idx, butce):
    ofs = veri[2]; u = lambda i: (int(ofs[i + 1] - ofs[i]) - 1 + 15) // 16 * 16
    out, en = [], 0
    for i in sorted(idx, key=lambda i: (-u(i), i)):
        if out and en * (len(out[-1]) + 1) <= butce: out[-1].append(i)
        else: out.append([i]); en = u(i)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--veri", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--baslangic"); ap.add_argument("--sifirdan", action="store_true"); ap.add_argument("--devam")
    ap.add_argument("--dur-adim", type=int); ap.add_argument("--seed", type=int); ap.add_argument("--bf16", action="store_true")
    ap.add_argument("--sdpa", choices=sorted(SDPA)); ap.add_argument("--cihaz", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--adim-ozeti", action="store_true")
    ap.add_argument("--kod-dizini", default=os.path.dirname(os.path.abspath(__file__)), help="kod_model.py'nin klasörü")
    a = ap.parse_args()
    assert bool(a.baslangic) != a.sifirdan, "--baslangic ya da (sınama için) --sifirdan"
    sys.path.insert(0, a.kod_dizini)
    import kod_model
    cfg = json.load(open(a.config)); m, t = cfg["model"], cfg["train"]
    if a.seed is not None: cfg["seed"] = a.seed
    sdpa = a.sdpa or ("flash" if a.bf16 and a.cihaz == "cuda" else "math"); kod_model.SDPA_SECIM[0] = SDPA[sdpa]
    sabitle(cfg["seed"], cfg["threads"]); cihaz = torch.device(a.cihaz)
    os.makedirs(a.cikti, exist_ok=True)
    man_yolu = os.path.join(a.veri, "manifest.json"); man = json.load(open(man_yolu, encoding="utf-8"))
    tr, va = (veri_yukle(a.veri, b, man) for b in ("egitim", "dogrulama"))
    n_tr, n_va = len(tr[2]) - 1, len(va[2]) - 1
    assert int(tr[0].max()) < m["vocab_size"] and man["azami"] <= m["ctx"]
    adim_ornek, butce = t["adim_ornek"], t["mikro_token"]
    devir_adim = n_tr // adim_ornek; toplam = devir_adim * t["epochs"]; dur = min(toplam, a.dur_adim or toplam)
    model = kod_model.KodModel(m)
    if a.baslangic and not a.devam:
        c = torch.load(a.baslangic, map_location="cpu", weights_only=True, mmap=True)
        model.load_state_dict(c["model"] if "model" in c else c); del c
    bas_ozet = agirlik_ozeti(model) if not a.devam else None
    if bas_ozet and t.get("baslangic_agirlik_sha256") and a.baslangic:
        assert bas_ozet == t["baslangic_agirlik_sha256"], f"başlangıç ağırlığı {bas_ozet}"
    model = model.to(cihaz)
    karar = [p for p in model.parameters() if p.dim() >= 2]; diger = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                            lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
    oto = lambda: torch.autocast(a.cihaz, dtype=torch.bfloat16, enabled=a.bf16)

    def ce_toplam(x, y):
        lo = model(x)[0]
        return F.cross_entropy(lo.view(-1, lo.size(-1)).float(), y.view(-1), ignore_index=-100, reduction="sum")

    def lr_at(s):
        if s < t["warmup"]: return t["lr"] * (s + 1) / t["warmup"]
        o = (s - t["warmup"]) / max(1, toplam - t["warmup"])
        return t["min_lr"] + 0.5 * (t["lr"] - t["min_lr"]) * (1 + math.cos(math.pi * o))

    @torch.no_grad()
    def degerlendir():
        model.eval(); top = 0.0; n = 0
        for q in bol(va, list(range(n_va)), butce):
            x, y = mikro(va, q, m["ctx"])
            with oto(): top += ce_toplam(x.to(cihaz), y.to(cihaz)).item()
            n += int((y != -100).sum())
        model.train(); return top / n

    onb = {}
    def sira(devir):
        if devir not in onb:
            onb.clear(); g = torch.Generator().manual_seed(cfg["seed"] + 1000 + devir)
            onb[devir] = torch.randperm(n_tr, generator=g).tolist()
        return onb[devir]

    log_yolu = os.path.join(a.cikti, "log.jsonl"); bas = 0
    if a.devam:
        c = torch.load(a.devam, map_location="cpu", weights_only=True, mmap=True)
        for ad, v in (("config", cfg), ("veri_manifest_sha256", dosya_ozeti(man_yolu))):
            assert c[ad] == v, f"--devam: {ad} farklı"
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); bas, bas_ozet = c["adim"], c["baslangic_agirlik_sha256"]
        eski = [l for l in open(log_yolu) if l.endswith("\n") and json.loads(l)["adim"] < bas] if os.path.exists(log_yolu) else []
        log = open(log_yolu, "w"); log.writelines(eski)
    else:
        log = open(log_yolu, "w")
        ilk = {"adim": -1, "dogrulama_kaybi": degerlendir()}; log.write(json.dumps(ilk) + "\n"); print(json.dumps(ilk), flush=True)
    print(f"örnek {n_tr}, doğrulama {n_va}, adım {toplam} ({devir_adim}/devir), sdpa {sdpa}, bf16 {a.bf16}, başlangıç {bas}", flush=True)

    def kaydet(s):
        p = os.path.join(a.cikti, "ckpt.pt")
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "adim": s, "config": cfg,
                    "baslangic_agirlik_sha256": bas_ozet, "veri_manifest_sha256": dosya_ozeti(man_yolu)}, p + ".tmp")
        log.flush(); os.replace(p + ".tmp", p)

    kayit = {}; t0 = time.time()
    for s in range(bas, dur):
        for g in opt.param_groups: g["lr"] = lr_at(s)
        devir, i0 = divmod(s, devir_adim); p = sira(devir)[i0 * adim_ornek:(i0 + 1) * adim_ornek]
        mk = [mikro(tr, q, m["ctx"]) for q in bol(tr, p, butce)]
        n_cevap = sum(int((y != -100).sum()) for _, y in mk)
        opt.zero_grad(set_to_none=True); top = 0.0
        for x, y in mk:
            with oto(): k = ce_toplam(x.to(cihaz), y.to(cihaz))
            (k / n_cevap).backward(); top += k.item()
        gn = torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False).item()
        opt.step()
        kayit = {"adim": s, "kayip": top / n_cevap, "kayip_hex": (top / n_cevap).hex(), "lr": lr_at(s), "grad_norm": gn,
                 "cevap_token": n_cevap}
        if not math.isfinite(top): log.write(json.dumps(kayit) + "\n"); log.flush(); sys.exit("KAYIP_SONLU_DEGIL")
        if a.adim_ozeti: kayit["agirlik_sha256"] = agirlik_ozeti(model)
        if (s + 1) % t["eval_every"] == 0 or s + 1 == toplam:
            kayit["dogrulama_kaybi"] = degerlendir(); print(json.dumps(kayit), flush=True)
        log.write(json.dumps(kayit) + "\n")
        if (s + 1) % 25 == 0 or s - bas < 3:
            print(f"{time.strftime('%H:%M:%S')} adım {s + 1}/{toplam} kayıp {top / n_cevap:.4f} "
                  f"{(s + 1 - bas) / (time.time() - t0):.2f} adım/sn", flush=True)
        if (s + 1) % t["ckpt_every"] == 0 or s + 1 == dur: kaydet(s + 1)
        if (s + 1) % devir_adim == 0:
            yol = os.path.join(a.cikti, f"agirlik_devir{(s + 1) // devir_adim}.pt")
            torch.save({"model": model.state_dict(), "adim": s + 1}, yol + ".tmp"); os.replace(yol + ".tmp", yol)
            print(f"saklandı {yol} {agirlik_ozeti(model)}", flush=True)
    log.close()
    rapor = {"agirlik_sha256": agirlik_ozeti(model), "baslangic_agirlik_sha256": bas_ozet, "son_adim": dur, "toplam_adim": toplam,
             "son_kayip": kayit.get("kayip"), "son_dogrulama_kaybi": kayit.get("dogrulama_kaybi"), "bf16": a.bf16, "sdpa": sdpa,
             "cihaz": a.cihaz, "config": cfg,
             "kod_sha256": {"egit_sft_kod.py": dosya_ozeti(os.path.abspath(__file__)), "kod_model.py": dosya_ozeti(kod_model.__file__)},
             "veri_manifest_sha256": dosya_ozeti(man_yolu),
             "ortam": {"python": sys.version.split()[0], "torch": torch.__version__, "numpy": np.__version__,
                       "makine": platform.machine(), "os": platform.platform(), "cuda": torch.version.cuda,
                       "gpu": torch.cuda.get_device_name(0) if a.cihaz == "cuda" else None}}
    json.dump(rapor, open(os.path.join(a.cikti, "rapor.json"), "w"), indent=2, ensure_ascii=False)
    print("ağırlık özeti:", rapor["agirlik_sha256"], flush=True)


if __name__ == "__main__":
    main()
