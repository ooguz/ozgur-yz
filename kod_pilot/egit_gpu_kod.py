"""Kod modeli eğitimi (Colab pilotu): egit_gpu_v3.py'den türetildi (v3 dosyası değiştirilmedi). Farklar:
  Mimari    Llama uyumlu: RMSNorm (eps 1e-5), RoPE (ardışık çiftler, llama.cpp 'llama' düzeni, theta config'ten),
            SwiGLU (gizli boyut model.ffn), doğrusal katmanlarda sapma yok, konum gömmesi yok.
            model.bagli_gomme=true ise çıkış katmanı token gömmesine bağlı (llama.cpp output.weight yoksa bunu kullanır).
  FIM       train.fim_orani olasılıkla her eğitim penceresi PSM düzenine çevrilir (bağlam düzeyinde FIM):
            pencere = 0x00 önek 0x01 sonek 0x02 orta, uzunluk değişmez. Kesme noktaları ve FIM kararı, toplu iş
            konumlarıyla aynı CPU üretecinden, aynı sırayla çekilir; kontrol noktası bu durumu saklar (sürdürme bit eşit).
            Z240 pilotunda FIM bütün belgeye uygulanmıştı (belge ~3.200 token, bağlam 256) ve öğrenilmemişti.
  Bekçi     son 100 adımın ortalama kaybı, o ana kadarki en düşük 100 adım ortalamasını train.bekci_esik kadar aşarsa
            koşu durur (kontrol noktası yazılır, çıkış kodu 3). Birim harcamasını keser.
  Diğer     grad_norm log'a yazılır; her eval'de token/sn basılır; ODAK_CIHAZ=cpu ile CPU'da sınanabilir.
Kullanım: python egit_gpu_kod.py --config config.json --veri veri/ --cikti kosu/ [--bf16] [--devam kosu/ckpt.pt]
          [--dur-adim N] [--adim-ozeti] [--olcum] [--sakla 2000,...]
"""
import argparse, hashlib, json, math, os, platform, random, sys, time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.attention import sdpa_kernel, SDPBackend

CIHAZ = torch.device(os.environ.get("ODAK_CIHAZ", "cuda"))
CUDA = CIHAZ.type == "cuda"
SDPA = {"math": SDPBackend.MATH, "flash": SDPBackend.FLASH_ATTENTION, "efficient": SDPBackend.EFFICIENT_ATTENTION}
SDPA_SECIM = [SDPBackend.MATH]
PRE, SUF, MID = 0, 1, 2

def sabitle(seed, threads):
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_float32_matmul_precision("highest")
    torch.set_num_threads(1); torch.ones(1 << 17).sqrt(); torch.set_num_threads(threads)

def rope_tablosu(ctx, hd, theta):
    f = 1.0 / (theta ** (torch.arange(0, hd, 2, dtype=torch.float64) / hd))
    a = torch.outer(torch.arange(ctx, dtype=torch.float64), f)
    return a.cos().float(), a.sin().float()          # (ctx, hd/2)

def rope(x, cos, sin):
    # x: (B, h, T, hd); ardışık çiftler (x0,x1),(x2,x3)... döndürülür (llama.cpp LLAMA_ROPE_TYPE_NORM)
    T = x.shape[2]; c, s = cos[:T], sin[:T]
    x2 = x.float().unflatten(-1, (-1, 2)); a, b = x2[..., 0], x2[..., 1]
    return torch.stack((a * c - b * s, a * s + b * c), dim=-1).flatten(-2).type_as(x)

class Blok(nn.Module):
    def __init__(s, c):
        super().__init__()
        d, s.h = c["d_model"], c["n_head"]; f = c["ffn"]
        s.n1, s.n2 = nn.RMSNorm(d, eps=1e-5), nn.RMSNorm(d, eps=1e-5)
        s.q, s.k, s.v, s.o = (nn.Linear(d, d, bias=False) for _ in range(4))
        s.gate, s.up, s.down = nn.Linear(d, f, bias=False), nn.Linear(d, f, bias=False), nn.Linear(f, d, bias=False)
        s.qk_norm = c.get("qk_norm", False)
        if s.qk_norm:
            s.qn, s.kn = nn.RMSNorm(d // s.h, eps=1e-5), nn.RMSNorm(d // s.h, eps=1e-5)
    def forward(s, x, cos, sin):
        B, T, C = x.shape; hd = C // s.h
        h = s.n1(x)
        q, k, v = (l(h).view(B, T, s.h, hd).transpose(1, 2) for l in (s.q, s.k, s.v))
        if s.qk_norm: q, k = s.qn(q), s.kn(k)
        q, k = rope(q, cos, sin), rope(k, cos, sin)
        with sdpa_kernel(SDPA_SECIM[0]):
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + s.o(y.transpose(1, 2).reshape(B, T, C))
        h = s.n2(x)
        return x + s.down(F.silu(s.gate(h)) * s.up(h))

class Llama(nn.Module):
    def __init__(s, c):
        super().__init__()
        s.tok = nn.Embedding(c["vocab_size"], c["d_model"])
        s.bloklar = nn.ModuleList(Blok(c) for _ in range(c["n_layer"]))
        s.n = nn.RMSNorm(c["d_model"], eps=1e-5)
        s.bas = nn.Linear(c["d_model"], c["vocab_size"], bias=False)
        if c.get("bagli_gomme", True): s.bas.weight = s.tok.weight
        cos, sin = rope_tablosu(c["ctx"], c["d_model"] // c["n_head"], c.get("rope_theta", 10000.0))
        s.register_buffer("cos", cos, persistent=False); s.register_buffer("sin", sin, persistent=False)
        s.apply(s._init)
    def _init(s, m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, 0.0, 0.02)
    def forward(s, idx, hedef=None):
        x = s.tok(idx)
        for b in s.bloklar:
            x = b(x, s.cos, s.sin)
        logits = s.bas(s.n(x))
        kayip = None if hedef is None else F.cross_entropy(logits.float().view(-1, logits.size(-1)), hedef.view(-1))
        return logits, kayip

def fim_donustur(w, i, j):
    """w: ctx+1 token'lık pencere. İçerik ilk len(w)-3 token; i<=j kesme noktaları. Çıktı aynı uzunlukta."""
    c = w[:len(w) - 3]
    return np.concatenate(([PRE], c[:i], [SUF], c[j:], [MID], c[i:j])).astype(np.int64)

def toplu(veri, ctx, bs, g):
    i = torch.randint(len(veri) - ctx - 1, (bs,), generator=g)
    x = torch.stack([torch.from_numpy(veri[j:j + ctx].astype(np.int64)) for j in i.tolist()])
    y = torch.stack([torch.from_numpy(veri[j + 1:j + 1 + ctx].astype(np.int64)) for j in i.tolist()])
    return x.to(CIHAZ), y.to(CIHAZ)

class OnOkuyucu:
    """Konumlar, FIM kararları ve kesme noktaları ana iş parçacığında sırayla çekilir; pencereler arka planda okunur."""
    def __init__(s, veri, ctx, bs, g, fim_orani, derinlik=4, isci=8):
        import concurrent.futures as cf, collections
        s.veri, s.ctx, s.bs, s.g, s.fim = veri, ctx, bs, g, fim_orani
        s.havuz = cf.ThreadPoolExecutor(isci); s.kuyruk = collections.deque(); s.derinlik = derinlik
    def _oku(s, idx, fim, kes):
        out = []
        for j, f, (a, b) in zip(idx, fim, kes):
            w = s.veri[j:j + s.ctx + 1].astype(np.int64)
            out.append(fim_donustur(w, min(a, b), max(a, b)) if f else w)
        x = torch.from_numpy(np.stack(out))
        return x.pin_memory() if CUDA else x
    def _ekle(s):
        durum = s.g.get_state()
        i = torch.randint(len(s.veri) - s.ctx - 1, (s.bs,), generator=s.g).tolist()
        if s.fim > 0:
            fim = (torch.rand(s.bs, generator=s.g, dtype=torch.float64) < s.fim).tolist()
            kes = torch.randint(s.ctx - 2 + 1, (s.bs, 2), generator=s.g).tolist()   # 0..ctx-2 (içerik uzunluğu ctx-2)
        else:
            fim, kes = [False] * s.bs, [(0, 0)] * s.bs
        s.kuyruk.append((durum, s.havuz.submit(s._oku, i, fim, kes)))
    def al(s):
        while len(s.kuyruk) < s.derinlik:
            s._ekle()
        xy = s.kuyruk.popleft()[1].result().to(CIHAZ, non_blocking=True)
        return xy[:, :-1].contiguous(), xy[:, 1:].contiguous()
    def rng_durumu(s):
        return s.kuyruk[0][0] if s.kuyruk else s.g.get_state()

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
    ap.add_argument("--cikti", required=True); ap.add_argument("--steps", type=int)
    ap.add_argument("--devam"); ap.add_argument("--sakla", default="")
    ap.add_argument("--seed", type=int); ap.add_argument("--bf16", action="store_true")
    ap.add_argument("--sdpa", choices=sorted(SDPA)); ap.add_argument("--dur-adim", type=int)
    ap.add_argument("--olcum", action="store_true"); ap.add_argument("--adim-ozeti", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(a.config)); m, t = cfg["model"], cfg["train"]
    if a.steps: t["steps"] = a.steps
    if a.seed is not None: cfg["seed"] = a.seed
    birik = t.get("grad_accum", 1)
    sdpa = a.sdpa or ("flash" if a.bf16 and CUDA else "math"); SDPA_SECIM[0] = SDPA[sdpa]
    dur = min(t["steps"], a.dur_adim or t["steps"])
    sakla = {int(x) for x in a.sakla.split(",") if x.strip()}
    sabitle(cfg["seed"], cfg["threads"])
    os.makedirs(a.cikti, exist_ok=True)
    tr = np.memmap(os.path.join(a.veri, "train.bin"), dtype=np.uint16, mode="r")
    va = np.memmap(os.path.join(a.veri, "val.bin"), dtype=np.uint16, mode="r")
    g_tr = torch.Generator().manual_seed(cfg["seed"] + 1)
    model = Llama(m).to(CIHAZ)
    n_param = sum(p.numel() for p in model.parameters())
    karar = [p for p in model.parameters() if p.dim() >= 2]
    diger = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]},
                             {"params": diger, "weight_decay": 0.0}],
                            lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)
    def oto():
        return torch.autocast(CIHAZ.type, dtype=torch.bfloat16, enabled=a.bf16)
    def lr_at(s):
        if s < t["warmup"]: return t["lr"] * (s + 1) / t["warmup"]
        o = (s - t["warmup"]) / max(1, t["steps"] - t["warmup"])
        return t["min_lr"] + 0.5 * (t["lr"] - t["min_lr"]) * (1 + math.cos(math.pi * o))
    @torch.no_grad()
    def degerlendir():
        model.eval(); g = torch.Generator().manual_seed(cfg["seed"] + 2); k = 0.0
        for _ in range(t["eval_batches"]):
            with oto():
                k += model(*toplu(va, m["ctx"], t["batch_size"], g))[1].item()
        model.train(); return k / t["eval_batches"]

    baslangic = 0; log_yolu = os.path.join(a.cikti, "log.jsonl"); gecmis = []
    if a.devam:
        c = torch.load(a.devam, map_location="cpu", weights_only=False)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); g_tr.set_state(c["rng"])
        baslangic = c["adim"]
        eski = open(log_yolu).readlines() if os.path.exists(log_yolu) else []
        eski = [l for l in eski if json.loads(l)["adim"] < baslangic]
        gecmis = [json.loads(l)["kayip"] for l in eski]
        log = open(log_yolu, "w"); log.writelines(eski)
        print(f"sürdürülüyor: adım {baslangic}", flush=True)
    else:
        log = open(log_yolu, "w")
    okuyucu = OnOkuyucu(tr, m["ctx"], t["batch_size"], g_tr, t.get("fim_orani", 0.0))
    adim_token = t["batch_size"] * birik * m["ctx"]
    print(f"parametre: {n_param:,}  adım başına token: {adim_token:,}  bf16: {a.bf16}  sdpa: {sdpa}  "
          f"fim: {t.get('fim_orani', 0.0)}  cihaz: {CIHAZ}", flush=True)
    ISINMA = 50; t0 = None; tz, sz = time.time(), baslangic
    if CUDA: torch.cuda.reset_peak_memory_stats()
    esik = t.get("bekci_esik", 1.0); en_dusuk = float("inf"); durdu = False
    for s in range(baslangic, dur):
        if a.olcum and s == baslangic + ISINMA:
            if CUDA: torch.cuda.synchronize()
            t0 = time.time()
        for grp in opt.param_groups: grp["lr"] = lr_at(s)
        opt.zero_grad(set_to_none=True); top = 0.0
        for _ in range(birik):
            x, y = okuyucu.al()
            with oto():
                _, kayip = model(x, y)
            (kayip / birik).backward(); top += kayip.item()
        gn = torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False).item()
        opt.step()
        kayit = {"adim": s, "kayip": top / birik, "kayip_hex": (top / birik).hex(), "lr": lr_at(s), "grad_norm": gn}
        if a.adim_ozeti: kayit["agirlik_sha256"] = agirlik_ozeti(model)
        gecmis.append(kayit["kayip"])
        if len(gecmis) >= 100:
            ort = sum(gecmis[-100:]) / 100; en_dusuk = min(en_dusuk, ort)
            if ort > en_dusuk + esik:
                kayit["bekci"] = f"100 adım ortalaması {ort:.3f}, en düşük {en_dusuk:.3f}: durduruldu"; durdu = True
        if (s + 1) % t["eval_every"] == 0 or s + 1 == t["steps"] or durdu:
            kayit["dogrulama_kaybi"] = degerlendir()
            if CUDA: torch.cuda.synchronize()
            # token/sn yalnız ekrana; log.jsonl iki koşu arasında bayt bayt karşılaştırılabilsin
            hiz = round((s + 1 - sz) * adim_token / (time.time() - tz)); tz, sz = time.time(), s + 1
            print(json.dumps({**kayit, "token_sn": hiz}), flush=True)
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
            print("BEKÇİ:", kayit["bekci"], flush=True); log.close(); sys.exit(3)
    if CUDA: torch.cuda.synchronize()
    bitis = time.time(); log.close()
    rapor = {
        "agirlik_sha256": agirlik_ozeti(model), "son_adim": dur, "son_kayip": kayit["kayip"],
        "son_dogrulama_kaybi": kayit.get("dogrulama_kaybi"), "parametre": n_param, "bf16": a.bf16, "sdpa": sdpa,
        "adim_basina_token": adim_token, "config": cfg, "kod_sha256": dosya_ozeti(os.path.abspath(__file__)),
        "veri_manifest_sha256": dosya_ozeti(os.path.join(a.veri, "manifest.json")),
        "ortam": {"python": sys.version.split()[0], "torch": torch.__version__, "numpy": np.__version__,
                  "makine": platform.machine(), "os": platform.platform(),
                  **({"cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version(),
                      "gpu": torch.cuda.get_device_name(0), "yetenek": list(torch.cuda.get_device_capability(0))} if CUDA else {})},
    }
    if a.olcum and t0 is not None:
        sn = (bitis - t0) / (dur - baslangic - ISINMA)
        rapor["olcum"] = {"sn_adim": sn, "token_sn": adim_token / sn,
                          **({"tepe_ayrilan_GB": torch.cuda.max_memory_allocated() / 1e9} if CUDA else {})}
        print(json.dumps(rapor["olcum"]), flush=True)
    json.dump(rapor, open(os.path.join(a.cikti, "rapor.json"), "w"), indent=2, ensure_ascii=False)
    print("ağırlık özeti:", rapor["agirlik_sha256"], flush=True)

if __name__ == "__main__":
    main()
