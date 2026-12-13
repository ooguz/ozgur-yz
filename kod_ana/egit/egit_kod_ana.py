"""Ana kod modeli eğitimi (235M, 5B token). Pilot betiği kod_pilot/egit_gpu_kod.py'den türetildi. Farklar:
  Mimari   kod_model.KodModel (llama.cpp 'qwen3' ile birebir: RMSNorm eps 1e-6, QK-norm, NEOX RoPE, SwiGLU, bağlı gömme).
  Sözlük   32k BPE; son 6 kimlik özel: endoftext, fim_prefix, fim_middle, fim_suffix, fim_end, file_sep.
  FIM      train.fim_orani olasılıkla pencere FIM'e çevrilir. Pencere önce belge sınırlarında (endoftext) bölünür; her belge
           parçası değişken uzunlukta parçalara (train.fim_parcalar içinden, ör. 256/512/1024/2048) ayrılır. Her parça SPM
           (llama.cpp --spm-infill) düzenine çevrilir: fim_suffix sonek fim_prefix önek fim_middle orta fim_end.
           Orta 1..fim_orta_max token. FIM hiçbir zaman belge sınırını geçmez; endoftext yerinde kalır. Pencere uzunluğu değişmez.
           Rastgelelik pencere başına sabit boyutlu dizi olarak ana iş parçacığında çekilir (sürdürme bit eşit).
  Doğrulama val_kod / val_tr / val_en ayrı ölçülür (sabit üreteç), log'a ayrı yazılır.
  Bekçi    son 200 adımın ortalaması o ana kadarki en düşük 200 adım ortalamasını train.bekci_esik kadar aşarsa durur (çıkış 3).
  İzleme   her eval'de blok başına q/k etkinleşme normu (ilk doğrulama toplu işinde) qk_izle.jsonl'a yazılır.
Kullanım: python egit_kod_ana.py --config config.json --veri veri/ --cikti kosu/ [--bf16] [--devam kosu/ckpt.pt]
          [--dur-adim N] [--sakla 2500,5000,...] [--olcum] [--adim-ozeti]
"""
import argparse, hashlib, json, math, os, platform, random, sys, time
import numpy as np
import torch
import torch.nn.functional as F
from torch.nn.attention import SDPBackend

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kod_model   # noqa: E402
from kod_model import KodModel   # noqa: E402

CIHAZ = torch.device(os.environ.get("ODAK_CIHAZ", "cuda"))
CUDA = CIHAZ.type == "cuda"
SDPA = {"math": SDPBackend.MATH, "flash": SDPBackend.FLASH_ATTENTION, "efficient": SDPBackend.EFFICIENT_ATTENTION}
OZEL_ADLAR = ["endoftext", "fim_prefix", "fim_middle", "fim_suffix", "fim_end", "file_sep"]
K_PARCA = 64          # pencere başına en çok FIM parçası (rastgele dizi boyutu)
MIN_PARCA = 16        # bundan kısa belge parçaları FIM'e çevrilmez


def ozel_kimlikler(vocab):
    return {a: vocab - len(OZEL_ADLAR) + i for i, a in enumerate(OZEL_ADLAR)}


def sabitle(seed, threads):
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_float32_matmul_precision("highest")
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt(); torch.set_num_threads(threads)


def fim_pencere(w, r, oz, parcalar, orta_max):
    """w: ctx+1 token (int64). r: (K_PARCA, 3) [0,1) sayıları (parça uzunluğu seçimi, orta uzunluğu, orta konumu).
    Çıktı aynı uzunlukta. Belge parçaları endoftext'ten sonra biter; endoftext FIM dışında kalır."""
    eot, suf, pre, mid, son = oz["endoftext"], oz["fim_suffix"], oz["fim_prefix"], oz["fim_middle"], oz["fim_end"]
    sinir = np.flatnonzero(w == eot)
    out = []; a = 0; ri = 0
    for b in list(sinir) + [len(w)]:
        govde_son = b                      # [a, b) belge gövdesi; b < len(w) ise w[b] endoftext
        i = a
        while i < govde_son:
            kalan = govde_son - i
            if kalan < MIN_PARCA or ri >= K_PARCA:
                out.append(w[i:govde_son]); break
            L = parcalar[min(int(r[ri][0] * len(parcalar)), len(parcalar) - 1)]
            n = kalan if kalan - L < MIN_PARCA else L
            c = w[i:i + n - 4]; Lc = len(c)        # 4 özel token yer açmak için son 4 token düşer
            m = 1 + int(r[ri][1] * min(orta_max, Lc - 1)); j = int(r[ri][2] * (Lc - m + 1))
            out.append(np.concatenate(([suf], c[j + m:], [pre], c[:j], [mid], c[j:j + m], [son])))
            ri += 1; i += n
        if b < len(w): out.append(w[b:b + 1])
        a = b + 1
    x = np.concatenate(out).astype(np.int64)
    assert len(x) == len(w), (len(x), len(w))
    return x


class OnOkuyucu:
    """Konumlar, FIM kararları ve rastgele diziler ana iş parçacığında sırayla çekilir; pencereler arka planda hazırlanır."""
    def __init__(s, veri, ctx, bs, g, fim_orani, oz, parcalar, orta_max, derinlik=4, isci=8):
        import concurrent.futures as cf, collections
        s.veri, s.ctx, s.bs, s.g, s.fim, s.oz, s.parcalar, s.orta_max = veri, ctx, bs, g, fim_orani, oz, parcalar, orta_max
        s.havuz = cf.ThreadPoolExecutor(isci); s.kuyruk = collections.deque(); s.derinlik = derinlik
    def _oku(s, idx, fim, r):
        out = []
        for j, f, rr in zip(idx, fim, r):
            w = s.veri[j:j + s.ctx + 1].astype(np.int64)
            out.append(fim_pencere(w, rr, s.oz, s.parcalar, s.orta_max) if f else w)
        x = torch.from_numpy(np.stack(out))
        return x.pin_memory() if CUDA else x
    def _ekle(s):
        durum = s.g.get_state()
        i = torch.randint(len(s.veri) - s.ctx - 1, (s.bs,), generator=s.g).tolist()
        fim = (torch.rand(s.bs, generator=s.g, dtype=torch.float64) < s.fim).tolist()
        r = torch.rand(s.bs, K_PARCA, 3, generator=s.g, dtype=torch.float64).numpy()
        s.kuyruk.append((durum, s.havuz.submit(s._oku, i, fim, r)))
    def al(s):
        while len(s.kuyruk) < s.derinlik: s._ekle()
        xy = s.kuyruk.popleft()[1].result().to(CIHAZ, non_blocking=True)
        return xy[:, :-1].contiguous(), xy[:, 1:].contiguous()
    def rng_durumu(s):
        return s.kuyruk[0][0] if s.kuyruk else s.g.get_state()


def toplu(veri, ctx, bs, g):
    i = torch.randint(len(veri) - ctx - 1, (bs,), generator=g).tolist()
    xy = torch.stack([torch.from_numpy(veri[j:j + ctx + 1].astype(np.int64)) for j in i])
    return xy[:, :-1].to(CIHAZ), xy[:, 1:].to(CIHAZ)


def agirlik_ozeti(model):
    h = hashlib.sha256()
    for ad, t in sorted(model.state_dict().items()):
        h.update(ad.encode()); h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def dosya_ozeti(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()


def kaydet(yol, nesne):
    torch.save(nesne, yol + ".tmp"); os.replace(yol + ".tmp", yol)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--veri", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--devam"); ap.add_argument("--sakla", default="")
    ap.add_argument("--seed", type=int); ap.add_argument("--bf16", action="store_true")
    ap.add_argument("--sdpa", choices=sorted(SDPA)); ap.add_argument("--dur-adim", type=int)
    ap.add_argument("--olcum", action="store_true"); ap.add_argument("--adim-ozeti", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(a.config)); m, t = cfg["model"], cfg["train"]
    if a.seed is not None: cfg["seed"] = a.seed
    birik = t.get("grad_accum", 1)
    sdpa = a.sdpa or ("flash" if a.bf16 and CUDA else "math"); kod_model.SDPA_SECIM[0] = SDPA[sdpa]
    dur = min(t["steps"], a.dur_adim or t["steps"])
    sakla = {int(x) for x in a.sakla.split(",") if x.strip()}
    sabitle(cfg["seed"], cfg["threads"])
    os.makedirs(a.cikti, exist_ok=True)
    oz = ozel_kimlikler(m["vocab_size"])
    bpe_json = os.path.join(a.veri, "bpe.json")
    if os.path.exists(bpe_json):
        beklenen = json.load(open(bpe_json))["ozel"]
        assert all(beklenen[f"<|{k}|>"] == v for k, v in oz.items()), "özel token kimlikleri BPE ile uyuşmuyor"
    tr = np.memmap(os.path.join(a.veri, "train.bin"), dtype=np.uint16, mode="r")
    vals = {k: np.memmap(os.path.join(a.veri, f"val_{k}.bin"), dtype=np.uint16, mode="r") for k in t.get("val", ["kod", "tr", "en"])}
    g_tr = torch.Generator().manual_seed(cfg["seed"] + 1)
    model = KodModel(m).to(CIHAZ)
    n_param = sum(p.numel() for p in model.parameters())
    karar = [p for p in model.parameters() if p.dim() >= 2]
    diger = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]}, {"params": diger, "weight_decay": 0.0}],
                            lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
    oto = lambda: torch.autocast(CIHAZ.type, dtype=torch.bfloat16, enabled=a.bf16)

    def lr_at(s):
        if s < t["warmup"]: return t["lr"] * (s + 1) / t["warmup"]
        o = (s - t["warmup"]) / max(1, t["steps"] - t["warmup"])
        return t["min_lr"] + 0.5 * (t["lr"] - t["min_lr"]) * (1 + math.cos(math.pi * o))

    qk = {}
    def kanca(ad):
        def f(mod, girdi, cikti): qk.setdefault(ad, cikti.detach().float().norm(dim=-1).mean().item())
        return f
    @torch.no_grad()
    def degerlendir():
        model.eval(); sonuc = {}; qk.clear()
        kancalar = [b.q.register_forward_hook(kanca(f"q{i}")) for i, b in enumerate(model.bloklar)] + \
                   [b.k.register_forward_hook(kanca(f"k{i}")) for i, b in enumerate(model.bloklar)]
        for ad, va in vals.items():
            g = torch.Generator().manual_seed(cfg["seed"] + 2); k = 0.0
            for _ in range(t["eval_batches"]):
                with oto(): k += model(*toplu(va, m["ctx"], t["batch_size"], g))[1].item()
            sonuc[ad] = k / t["eval_batches"]
            for h in kancalar: h.remove()
            kancalar = []
        model.train(); return sonuc, dict(qk)

    baslangic = 0; log_yolu = os.path.join(a.cikti, "log.jsonl"); qk_yolu = os.path.join(a.cikti, "qk_izle.jsonl"); gecmis = []
    if a.devam:
        c = torch.load(a.devam, map_location="cpu", weights_only=False)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); g_tr.set_state(c["rng"]); baslangic = c["adim"]
        eski = [l for l in (open(log_yolu).readlines() if os.path.exists(log_yolu) else []) if json.loads(l)["adim"] < baslangic]
        gecmis = [json.loads(l)["kayip"] for l in eski]
        log = open(log_yolu, "w"); log.writelines(eski)
        eski_qk = [l for l in (open(qk_yolu).readlines() if os.path.exists(qk_yolu) else []) if json.loads(l)["adim"] <= baslangic]
        qlog = open(qk_yolu, "w"); qlog.writelines(eski_qk)
        print(f"sürdürülüyor: adım {baslangic}", flush=True)
    else:
        log = open(log_yolu, "w"); qlog = open(qk_yolu, "w")
    okuyucu = OnOkuyucu(tr, m["ctx"], t["batch_size"], g_tr, t["fim_orani"], oz, t["fim_parcalar"], t["fim_orta_max"])
    adim_token = t["batch_size"] * birik * m["ctx"]
    print(f"parametre: {n_param:,}  adım başına token: {adim_token:,}  adım: {t['steps']}  bf16: {a.bf16}  sdpa: {sdpa}  "
          f"fim: {t['fim_orani']} spm parçalar {t['fim_parcalar']} orta<= {t['fim_orta_max']}  cihaz: {CIHAZ}", flush=True)
    ISINMA = 50; t0 = None; tz, sz = time.time(), baslangic
    if CUDA: torch.cuda.reset_peak_memory_stats()
    esik = t.get("bekci_esik", 1.0); pen = t.get("bekci_pencere", 200); en_dusuk = float("inf"); durdu = False; kayit = {}
    for s in range(baslangic, dur):
        if a.olcum and s == baslangic + ISINMA:
            if CUDA: torch.cuda.synchronize()
            t0 = time.time()
        for grp in opt.param_groups: grp["lr"] = lr_at(s)
        opt.zero_grad(set_to_none=True); top = 0.0
        for _ in range(birik):
            x, y = okuyucu.al()
            with oto(): _, kayip = model(x, y)
            (kayip / birik).backward(); top += kayip.item()
        gn = torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False).item()
        opt.step()
        kayit = {"adim": s, "kayip": top / birik, "kayip_hex": (top / birik).hex(), "lr": lr_at(s), "grad_norm": gn}
        if a.adim_ozeti: kayit["agirlik_sha256"] = agirlik_ozeti(model)
        gecmis.append(kayit["kayip"])
        if not math.isfinite(kayit["kayip"]):
            kayit["bekci"] = "kayıp sonlu değil: durduruldu"; durdu = True
        elif len(gecmis) >= pen:
            ort = sum(gecmis[-pen:]) / pen; en_dusuk = min(en_dusuk, ort)
            if ort > en_dusuk + esik:
                kayit["bekci"] = f"{pen} adım ortalaması {ort:.3f}, en düşük {en_dusuk:.3f}: durduruldu"; durdu = True
        if (s + 1) % t["eval_every"] == 0 or s + 1 == t["steps"] or durdu:
            dk, qkn = degerlendir(); kayit["dogrulama"] = dk
            qlog.write(json.dumps({"adim": s + 1, **qkn}) + "\n"); qlog.flush()
            if CUDA: torch.cuda.synchronize()
            hiz = round((s + 1 - sz) * adim_token / (time.time() - tz)); tz, sz = time.time(), s + 1
            print(json.dumps({**kayit, "token_sn": hiz, "q_max": max(v for k, v in qkn.items() if k[0] == "q")}), flush=True)
        log.write(json.dumps(kayit) + "\n")
        if s + 1 in sakla:
            yol = os.path.join(a.cikti, f"agirlik_{s + 1}.pt"); kaydet(yol, {"model": model.state_dict(), "adim": s + 1})
            json.dump({"adim": s + 1, "agirlik_sha256": agirlik_ozeti(model), "dosya_sha256": dosya_ozeti(yol)},
                      open(os.path.join(a.cikti, f"agirlik_{s + 1}.json"), "w"), indent=2)
        if (s + 1) % t["ckpt_every"] == 0 or s + 1 == t["steps"] or durdu:
            log.flush()
            kaydet(os.path.join(a.cikti, "ckpt.pt"), {"model": model.state_dict(), "opt": opt.state_dict(),
                                                      "adim": s + 1, "rng": okuyucu.rng_durumu()})
        if durdu:
            print("BEKÇİ:", kayit["bekci"], flush=True); log.close(); qlog.close(); sys.exit(3)
    if CUDA: torch.cuda.synchronize()
    bitis = time.time(); log.close(); qlog.close()
    man = os.path.join(a.veri, "manifest.json")
    rapor = {
        "agirlik_sha256": agirlik_ozeti(model), "son_adim": dur, "son_kayip": kayit.get("kayip"),
        "son_dogrulama": kayit.get("dogrulama"), "parametre": n_param, "bf16": a.bf16, "sdpa": sdpa,
        "adim_basina_token": adim_token, "config": cfg, "ozel": oz,
        "kod_sha256": {os.path.basename(p): dosya_ozeti(p) for p in (os.path.abspath(__file__), kod_model.__file__)},
        "veri_manifest_sha256": dosya_ozeti(man) if os.path.exists(man) else None,
        "ortam": {"python": sys.version.split()[0], "torch": torch.__version__, "numpy": np.__version__,
                  "makine": platform.machine(), "os": platform.platform(),
                  **({"cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version(),
                      "gpu": torch.cuda.get_device_name(0), "yetenek": list(torch.cuda.get_device_capability(0))} if CUDA else {})},
    }
    if a.olcum and t0 is not None and dur - baslangic > ISINMA:
        sn = (bitis - t0) / (dur - baslangic - ISINMA)
        rapor["olcum"] = {"sn_adim": sn, "token_sn": adim_token / sn,
                          **({"tepe_ayrilan_GB": torch.cuda.max_memory_allocated() / 1e9} if CUDA else {})}
        print(json.dumps(rapor["olcum"]), flush=True)
    json.dump(rapor, open(os.path.join(a.cikti, "rapor.json"), "w"), indent=2, ensure_ascii=False)
    print("ağırlık özeti:", rapor["agirlik_sha256"], flush=True)


if __name__ == "__main__":
    main()
