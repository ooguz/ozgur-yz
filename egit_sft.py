# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT (talimat ince ayarı): egit_gpu_v3.GPT'yi sohbet örnekleriyle eğitir; kayıp yalnız cevap tokenlarında (maske 1).

Kullanım:
  python egit_sft.py --config egitim/sft/config_sft_v02.json --veri sft_bpe/ --cikti kosu_sft/ --baslangic kosu_v3/ckpt.pt --bf16
      [--devam kosu_sft/ckpt.pt] [--dur-adim N] [--adim-ozeti] [--cihaz cuda|cpu] [--seed N]
  --sifirdan   yalnız sınama: ağırlık dosyası yerine tohumdan başlat
- Veri: veri_seti/sft_kodla.py çıktısı; her başlangıçta bütün dosyalar manifestteki sha256 ile doğrulanır.
- Başlangıç ağırlığı: train.baslangic_agirlik_sha256 verilmişse yüklenen ağırlığın özeti ona eşit olmalı.
- Sıra: her devirde torch.randperm(tohum + 1000 + devir); adım -> örnekler yalnız (tohum, adım)'dan hesaplanır, RNG durumu saklamak
  gerekmez. Mikro toplu iş sağdan doldurulur (dikkat nedensel olduğundan dolgu gerçek konumları etkilemez); uzunluk 64'ün katına
  yuvarlanır. Kayıp = adımdaki bütün cevap tokenlarının CE toplamı / cevap token sayısı (birikim ve toplu iş bölünüşünden bağımsız pay).
- Devir sonunda artan (adım toplu işinden az) örnekler o devirde kullanılmaz. Devir sayısı train.epochs; takvim: ısınma + kosinüs.
- train.egitilen_son_katman = N (isteğe bağlı): yalnız son N blok ve son LayerNorm eğitilir, kalanı donuktur (pilot, düşük bellek).
- train.mikro_token = B (isteğe bağlı): adımın örnekleri uzunluğa göre sıralanıp dolgulu token sayısı B'yi aşmayan mikro toplu işlere
  bölünür, uzunluk 16'nın katına yuvarlanır. Kayıp payı aynı olduğundan yalnız yuvarlama düzeyinde fark eder.
- --dusuk-bellek: donuk ağırlıklar dosyadan mmap ile okunur (bellek baskısında geri verilebilir); oom_score_adj 1000 yapılır ki bellek
  biterse çekirdek başka işi değil bu süreci öldürsün; MemAvailable --asgari-mb altına düşerse adım sonunda kaydedip durur (çıkış 3).
- Devir sonlarında agirlik_devir<n>.pt (yalnız ağırlıklar) saklanır.
- Belirlenimcilik: egit_gpu_v3.sabitle (TF32 kapalı, use_deterministic_algorithms), AdamW foreach/fused kapalı. --devam, kesintisiz
  koşuyla bit düzeyinde aynıdır (sınama: egitim/sft/sina_cpu.sh).
"""
import argparse, hashlib, json, math, os, platform, sys, time
import numpy as np
import torch
import torch.nn.functional as F
import egit_gpu_v3 as E


def dosya_ozeti(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def veri_yukle(klasor, bolum, man):
    for ad, s in man["bolumler"][bolum]["dosyalar"].items():
        assert dosya_ozeti(os.path.join(klasor, ad)) == s, f"{ad}: sha256 tutmuyor"
    y = lambda ad, dt: np.fromfile(os.path.join(klasor, ad), dtype=dt)
    return y(f"{bolum}.bin", "<u2"), y(f"{bolum}.maske.bin", "u1"), y(f"{bolum}.ofset.bin", "<i8")


def mikro(veri, idx, ctx, kat=64):
    """Örnekleri sağdan doldurur; y'de maskesiz konumlar -100."""
    tok, mas, ofs = veri
    uz = max(int(ofs[i + 1] - ofs[i]) for i in idx) - 1
    uz = min(ctx, (uz + kat - 1) // kat * kat)
    x = np.zeros((len(idx), uz), dtype=np.int64); y = np.full((len(idx), uz), -100, dtype=np.int64)
    for s, i in enumerate(idx):
        t = tok[ofs[i]:ofs[i + 1]].astype(np.int64); m = mas[ofs[i]:ofs[i + 1]]; n = len(t) - 1
        assert n <= uz
        x[s, :n] = t[:-1]; y[s, :n] = np.where(m[1:] == 1, t[1:], -100)
    return torch.from_numpy(x), torch.from_numpy(y)


def bol(veri, idx, mbs, butce):
    """Adımın örneklerini mikro toplu işlere böler. butce yoksa sırayla mbs'lik; varsa uzundan kısaya, dolgulu token <= butce."""
    if not butce: return [idx[j:j + mbs] for j in range(0, len(idx), mbs)]
    ofs = veri[2]; u = lambda i: (int(ofs[i + 1] - ofs[i]) - 1 + 15) // 16 * 16
    out, en = [], 0
    for i in sorted(idx, key=lambda i: (-u(i), i)):
        if out and en * (len(out[-1]) + 1) <= butce: out[-1].append(i)
        else: out.append([i]); en = u(i)
    return out


def bos_bellek_mb():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1]) // 1024


def ce_toplam(model, x, y):
    lo = model(x)[0]
    return F.cross_entropy(lo.view(-1, lo.size(-1)).float(), y.view(-1), ignore_index=-100, reduction="sum")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--veri", required=True); ap.add_argument("--cikti", required=True)
    ap.add_argument("--baslangic"); ap.add_argument("--sifirdan", action="store_true"); ap.add_argument("--devam")
    ap.add_argument("--dur-adim", type=int); ap.add_argument("--seed", type=int); ap.add_argument("--bf16", action="store_true")
    ap.add_argument("--sdpa", choices=sorted(E.SDPA)); ap.add_argument("--cihaz", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--adim-ozeti", action="store_true"); ap.add_argument("--dusuk-bellek", action="store_true"); ap.add_argument("--asgari-mb", type=int, default=0)
    ap.add_argument("--gpu-gb", type=float, help="PyTorch GPU belleği üst sınırı; aşılırsa OOM hatasıyla durur")
    a = ap.parse_args()
    assert bool(a.baslangic) != a.sifirdan, "--baslangic ya da (sınama için) --sifirdan"
    cfg = json.load(open(a.config)); m, t = cfg["model"], cfg["train"]
    if a.seed is not None: cfg["seed"] = a.seed
    sdpa = a.sdpa or ("flash" if a.bf16 and a.cihaz == "cuda" else "math"); E.SDPA_SECIM[0] = E.SDPA[sdpa]
    E.sabitle(cfg["seed"], cfg["threads"]); cihaz = torch.device(a.cihaz)
    os.makedirs(a.cikti, exist_ok=True)
    if a.asgari_mb or a.dusuk_bellek: open("/proc/self/oom_score_adj", "w").write("1000")
    if a.gpu_gb and a.cihaz == "cuda":
        torch.cuda.set_per_process_memory_fraction(a.gpu_gb * 1e9 / torch.cuda.get_device_properties(0).total_memory)
    man_yolu = os.path.join(a.veri, "manifest.json"); man = json.load(open(man_yolu, encoding="utf-8"))
    tr, va = (veri_yukle(a.veri, b, man) for b in ("egitim", "dogrulama"))
    n_tr, n_va = len(tr[2]) - 1, len(va[2]) - 1
    assert int(tr[0].max()) < m["vocab_size"] and man["azami"] <= m["ctx"]
    mbs, birik = t["batch_size"], t.get("grad_accum", 1); adim_ornek = mbs * birik
    devir_adim = n_tr // adim_ornek; toplam = devir_adim * t["epochs"]; dur = min(toplam, a.dur_adim or toplam)
    son_n, butce, kat = t.get("egitilen_son_katman"), t.get("mikro_token"), 16 if t.get("mikro_token") else 64
    if a.dusuk_bellek:
        assert a.cihaz == "cpu" and a.baslangic and son_n
        with torch.device("meta"): model = E.GPT(m)
        c = torch.load(a.devam or a.baslangic, map_location="cpu", weights_only=True, mmap=True)
        model.load_state_dict(c["model"], assign=True); model.bas.weight = model.tok.weight; del c
    else:
        model = E.GPT(m)
        if a.baslangic and not a.devam:
            c = torch.load(a.baslangic, map_location="cpu", weights_only=True, mmap=True); model.load_state_dict(c["model"]); del c
    bas_ozet = E.agirlik_ozeti(model) if not a.devam else None
    if bas_ozet and t.get("baslangic_agirlik_sha256") and a.baslangic:
        assert bas_ozet == t["baslangic_agirlik_sha256"], f"başlangıç ağırlığı {bas_ozet}"
    model = model.to(cihaz)
    if son_n:
        model.requires_grad_(False)
        for mod in [*model.bloklar[-son_n:], model.ln]:
            for q in mod.parameters():
                if a.dusuk_bellek: q.data = q.data.clone()
                q.requires_grad_(True)
    egitilen = [q for q in model.parameters() if q.requires_grad]
    karar = [p for p in egitilen if p.dim() >= 2]; diger = [p for p in egitilen if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                            lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
    oto = lambda: torch.autocast(a.cihaz, dtype=torch.bfloat16, enabled=a.bf16)

    def lr_at(s):
        if s < t["warmup"]: return t["lr"] * (s + 1) / t["warmup"]
        o = (s - t["warmup"]) / max(1, toplam - t["warmup"])
        return t["min_lr"] + 0.5 * (t["lr"] - t["min_lr"]) * (1 + math.cos(math.pi * o))

    @torch.no_grad()
    def degerlendir():
        model.eval(); top = 0.0; n = 0
        for i in range(0, n_va, mbs):
            x, y = mikro(va, list(range(i, min(n_va, i + mbs))), m["ctx"], kat)
            with oto(): k = ce_toplam(model, x.to(cihaz), y.to(cihaz))
            top += k.item(); n += int((y != -100).sum())
        model.train(); return top / n

    onb = {}
    def sira(devir):
        if devir not in onb:
            onb.clear(); g = torch.Generator().manual_seed(cfg["seed"] + 1000 + devir); onb[devir] = torch.randperm(n_tr, generator=g).tolist()
        return onb[devir]

    log_yolu = os.path.join(a.cikti, "log.jsonl"); bas = 0
    if a.devam:
        c = torch.load(a.devam, map_location="cpu", weights_only=True, mmap=True)
        for ad, v in (("config", cfg), ("veri_manifest_sha256", dosya_ozeti(man_yolu))):
            assert c[ad] == v, f"--devam: {ad} farklı"
        if not a.dusuk_bellek: model.load_state_dict(c["model"])
        opt.load_state_dict(c["opt"]); bas, bas_ozet = c["adim"], c["baslangic_agirlik_sha256"]
        eski = [l for l in open(log_yolu) if l.endswith("\n") and json.loads(l)["adim"] < bas] if os.path.exists(log_yolu) else []
        log = open(log_yolu, "w"); log.writelines(eski)
    else:
        log = open(log_yolu, "w")
        ilk = {"adim": -1, "dogrulama_kaybi": degerlendir()}; log.write(json.dumps(ilk) + "\n"); print(json.dumps(ilk), flush=True)
    print(f"örnek {n_tr}, doğrulama {n_va}, adım {toplam} ({devir_adim}/devir), sdpa {sdpa}, bf16 {a.bf16}, başlangıç {bas}", flush=True)

    def kaydet(s):
        p = os.path.join(a.cikti, "ckpt.pt")
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "adim": s, "config": cfg, "baslangic_agirlik_sha256": bas_ozet,
                    "veri_manifest_sha256": dosya_ozeti(man_yolu)}, p + ".tmp")
        log.flush(); os.replace(p + ".tmp", p)

    kayit = {}
    for s in range(bas, dur):
        for g in opt.param_groups: g["lr"] = lr_at(s)
        devir, i0 = divmod(s, devir_adim); p = sira(devir)[i0 * adim_ornek:(i0 + 1) * adim_ornek]
        mk = [mikro(tr, q, m["ctx"], kat) for q in bol(tr, p, mbs, butce)]
        n_cevap = sum(int((y != -100).sum()) for _, y in mk)
        opt.zero_grad(set_to_none=True); top = 0.0
        for x, y in mk:
            with oto(): k = ce_toplam(model, x.to(cihaz), y.to(cihaz))
            (k / n_cevap).backward(); top += k.item()
        gn = torch.nn.utils.clip_grad_norm_(egitilen, t["grad_clip"], foreach=False).item()
        opt.step()
        kayit = {"adim": s, "kayip": top / n_cevap, "kayip_hex": (top / n_cevap).hex(), "lr": lr_at(s), "grad_norm": gn, "cevap_token": n_cevap}
        if not math.isfinite(top): log.write(json.dumps(kayit) + "\n"); log.flush(); sys.exit("KAYIP_SONLU_DEGIL")
        if a.adim_ozeti: kayit["agirlik_sha256"] = E.agirlik_ozeti(model)
        if (s + 1) % t["eval_every"] == 0 or s + 1 == toplam:
            kayit["dogrulama_kaybi"] = degerlendir(); print(json.dumps(kayit), flush=True)
        log.write(json.dumps(kayit) + "\n")
        if (s + 1) % 25 == 0 or s - bas < 5: print(f"{time.strftime('%H:%M:%S')} adım {s + 1}/{toplam} kayıp {top / n_cevap:.4f} boş bellek {bos_bellek_mb()} MB", flush=True)
        az = a.asgari_mb and bos_bellek_mb() < a.asgari_mb
        if (s + 1) % t["ckpt_every"] == 0 or s + 1 == dur or az: kaydet(s + 1)
        if (s + 1) % devir_adim == 0:
            yol = os.path.join(a.cikti, f"agirlik_devir{(s + 1) // devir_adim}.pt")
            torch.save({"model": model.state_dict(), "adim": s + 1}, yol + ".tmp"); os.replace(yol + ".tmp", yol)
            print(f"saklandı {yol} {E.agirlik_ozeti(model)}", flush=True)
        if az and s + 1 < dur: log.close(); print(f"BELLEK_AZ {bos_bellek_mb()} MB, adım {s + 1} kaydedildi", flush=True); sys.exit(3)
    log.close()
    rapor = {"agirlik_sha256": E.agirlik_ozeti(model), "baslangic_agirlik_sha256": bas_ozet, "son_adim": dur, "toplam_adim": toplam, "egitilen_parametre": sum(q.numel() for q in egitilen),
             "son_kayip": kayit.get("kayip"), "son_dogrulama_kaybi": kayit.get("dogrulama_kaybi"), "bf16": a.bf16, "sdpa": sdpa, "cihaz": a.cihaz,
             "config": cfg, "kod_sha256": {f: dosya_ozeti(f_) for f, f_ in (("egit_sft.py", os.path.abspath(__file__)), ("egit_gpu_v3.py", E.__file__))},
             "veri_manifest_sha256": dosya_ozeti(man_yolu),
             "ortam": {"python": sys.version.split()[0], "torch": torch.__version__, "numpy": np.__version__, "makine": platform.machine(),
                       "os": platform.platform(), "cuda": torch.version.cuda,
                       "gpu": torch.cuda.get_device_name(0) if a.cihaz == "cuda" else None}}
    json.dump(rapor, open(os.path.join(a.cikti, "rapor.json"), "w"), indent=2, ensure_ascii=False)
    print("ağırlık özeti:", rapor["agirlik_sha256"])


if __name__ == "__main__":
    main()
