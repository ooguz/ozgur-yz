"""egit_gpu_v2.py'nin v3 sürümü (v2 dosyası değiştirilmedi). Eklenenler:
  --bf16                 ileri/geri geçiş bf16 autocast; ağırlıklar, gradyanlar ve AdamW durumu fp32 kalır
  bağlam uzunluğu        config model.ctx (256 / 1024 / 2048 ...)
  toplu iş / biriktirme  config train.batch_size (mikro toplu iş) ve train.grad_accum (varsayılan 1);
                         adım başına token = batch_size * grad_accum * ctx
  --sdpa                 math | flash | efficient (varsayılan: bf16 ile flash, fp32 ile math = v2 ile aynı yol).
                         use_deterministic_algorithms(True) açıkken PyTorch flash ve efficient geri geçişinde
                         deterministik algoritmayı seçer (yoksa "defaults to a non-deterministic algorithm" uyarısı verir).
  --olcum                hız ölçümü: ilk 50 adım ısınma, sonrası token/sn ve en yüksek GPU belleği (rapor.json "olcum")
  --adim-ozeti           her adımdan sonra ağırlık sha256'sı log'a yazılır (belirlenimcilik karşılaştırması için)
  --dur-adim N           öğrenme oranı takvimini değiştirmeden N. adımda durur
  log.jsonl              her adımda kayıp, lr ve kırpmadan önceki gradyan normu (grad_norm; sonucu değiştirmez)
  model.qk_norm          true ise q ve k'ya kafa başına LayerNorm (QK-norm); yoksa ya da false ise mimari önceki gibi
  Veri okuma: toplu iş konumları v2'deki gibi CPU üretecinden sırayla çekilir; pencereler arka planda birkaç
  iş parçacığıyla önceden okunur (sıra korunur, sonuç değişmez).

egit.py'nin GPU (CUDA) sürümü: DGX Spark gibi platformlarda ±2σ doğrulaması için.
Model CPU'da kurulur (başlangıç ağırlıkları CPU ile aynı), toplu seçim CPU üreteciyle yapılır
(aynı tohum = aynı örnekler), sonra her şey GPU'da hesaplanır. TF32 kapalı, dikkat math çekirdeğinde.

Kullanım: python egit.py --config config.json --veri veri/ --cikti kosu1/ [--steps N] [--devam kosu1/ckpt.pt]
          [--sakla 80000,...]  (bu adımlardan sonra yalnız ağırlıkların kalıcı bir kopyası: agirlik_<adim>.pt)
Aynı kod, veri, config, PyTorch sürümü ve işlemci mimarisiyle her koşu aynı ağırlıkları üretir.
"""
import argparse, hashlib, json, math, os, platform, random, sys
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.attention import sdpa_kernel, SDPBackend

CIHAZ = torch.device("cuda")
SDPA = {"math": SDPBackend.MATH, "flash": SDPBackend.FLASH_ATTENTION, "efficient": SDPBackend.EFFICIENT_ATTENTION}
SDPA_SECIM = [SDPBackend.MATH]  # main() içinde --sdpa ile ayarlanır

def sabitle(seed, threads):
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    # TF32 tam fp32 değildir; CPU ile karşılaştırılabilirlik için kapalı tut
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_float32_matmul_precision("highest")
    # MKL VML (ör. sqrt) ilk çağrıda kod yolunu tembel seçer; çok iş parçacıklı ilk çağrıda bu seçim
    # yarışa girip bir parçayı genel (daha az doğru) yolla hesaplayabiliyor. Tek iş parçacığıyla ısıt.
    torch.set_num_threads(1)
    torch.ones(1 << 17).sqrt()
    torch.set_num_threads(threads)  # iş parçacığı sayısı toplama sırasını etkiler

class Blok(nn.Module):
    def __init__(s, d, h, p, qk_norm=False):
        super().__init__()
        s.ln1, s.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        s.qkv, s.proj = nn.Linear(d, 3 * d), nn.Linear(d, d)
        s.mlp = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))
        s.h, s.p = h, p
        # QK-norm (config model.qk_norm): q ve k'ya kafa başına LayerNorm; dikkat logitlerinin büyümesine karşı.
        # Kapalıyken modül oluşturulmaz: durum sözlüğü, başlangıç RNG tüketimi ve sonuç önceki sürümle bit düzeyinde aynı.
        s.qk_norm = qk_norm
        if qk_norm:
            s.q_ln, s.k_ln = nn.LayerNorm(d // h), nn.LayerNorm(d // h)
    def forward(s, x):
        B, T, C = x.shape
        q, k, v = s.qkv(s.ln1(x)).split(C, dim=2)
        q, k, v = (t.view(B, T, s.h, C // s.h).transpose(1, 2) for t in (q, k, v))
        if s.qk_norm:
            q, k = s.q_ln(q).to(v.dtype), s.k_ln(k).to(v.dtype)  # autocast'te LayerNorm fp32 döner; SDPA aynı tür ister
        # Matematik çekirdeği: platformlar arası en öngörülebilir yol
        with sdpa_kernel(SDPA_SECIM[0]):
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True, dropout_p=s.p if s.training else 0.0)
        x = x + s.proj(y.transpose(1, 2).reshape(B, T, C))
        return x + s.mlp(s.ln2(x))

class GPT(nn.Module):
    def __init__(s, c):
        super().__init__()
        s.tok = nn.Embedding(c["vocab_size"], c["d_model"])
        s.pos = nn.Embedding(c["ctx"], c["d_model"])
        s.bloklar = nn.ModuleList(Blok(c["d_model"], c["n_head"], c["dropout"], c.get("qk_norm", False)) for _ in range(c["n_layer"]))
        s.ln = nn.LayerNorm(c["d_model"])
        s.bas = nn.Linear(c["d_model"], c["vocab_size"], bias=False)
        s.bas.weight = s.tok.weight
        s.apply(s._init)
    def _init(s, m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, 0.0, 0.02)
        if isinstance(m, nn.Linear) and m.bias is not None:
            nn.init.zeros_(m.bias)
    def forward(s, idx, hedef=None):
        x = s.tok(idx) + s.pos(torch.arange(idx.shape[1], device=idx.device))
        for b in s.bloklar:
            x = b(x)
        logits = s.bas(s.ln(x))
        kayip = None if hedef is None else F.cross_entropy(logits.view(-1, logits.size(-1)), hedef.view(-1))
        return logits, kayip

def toplu(veri, ctx, bs, g):
    i = torch.randint(len(veri) - ctx - 1, (bs,), generator=g)
    x = torch.stack([torch.from_numpy(veri[j:j + ctx].astype(np.int64)) for j in i.tolist()])
    y = torch.stack([torch.from_numpy(veri[j + 1:j + 1 + ctx].astype(np.int64)) for j in i.tolist()])
    return x.to(CIHAZ), y.to(CIHAZ)

class OnOkuyucu:
    """toplu() ile aynı konumlar, aynı sıra; pencereler arka planda okunur. Konumlar ana iş parçacığında sırayla
    çekilir; her çekimden önceki üreteç durumu saklanır, böylece kontrol noktası tüketilen son toplu işe göre yazılır."""
    def __init__(s, veri, ctx, bs, g, derinlik=4, isci=8):
        import concurrent.futures as cf, collections
        s.veri, s.ctx, s.bs, s.g = veri, ctx, bs, g
        s.havuz = cf.ThreadPoolExecutor(isci); s.kuyruk = collections.deque(); s.derinlik = derinlik
    def _oku(s, idx):
        x = np.stack([s.veri[j:j + s.ctx + 1].astype(np.int64) for j in idx])
        return torch.from_numpy(x).pin_memory()
    def _ekle(s):
        durum = s.g.get_state()
        i = torch.randint(len(s.veri) - s.ctx - 1, (s.bs,), generator=s.g).tolist()
        s.kuyruk.append((durum, s.havuz.submit(s._oku, i)))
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
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def main():
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--veri", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--steps", type=int)
    ap.add_argument("--devam", help="kontrol noktasından sürdür; kesintisiz koşuyla bit düzeyinde aynı sonucu verir")
    ap.add_argument("--sakla", default="", help="virgüllü adım listesi; o adımdan sonraki ağırlıklar ayrıca saklanır (ckpt.pt her seferinde ezilir)")
    ap.add_argument("--seed", type=int, help="config.json içindeki tohumu geçersiz kılar (çoklu tohum ölçümü için)")
    ap.add_argument("--bf16", action="store_true", help="bf16 autocast; ağırlıklar ve AdamW durumu fp32")
    ap.add_argument("--sdpa", choices=sorted(SDPA), help="dikkat çekirdeği; varsayılan bf16 ile flash, fp32 ile math")
    ap.add_argument("--dur-adim", type=int, help="öğrenme oranı takvimini değiştirmeden bu adımda dur")
    ap.add_argument("--olcum", action="store_true", help="hız ölçümü: ilk 50 adım ısınma; rapor.json'a yazılır")
    ap.add_argument("--adim-ozeti", action="store_true", help="her adımdan sonra ağırlık sha256'sı log'a yazılır")
    a = ap.parse_args()
    cfg = json.load(open(a.config)); m, t = cfg["model"], cfg["train"]
    if a.steps: t["steps"] = a.steps
    if a.seed is not None: cfg["seed"] = a.seed
    birik = t.get("grad_accum", 1)
    sdpa = a.sdpa or ("flash" if a.bf16 else "math"); SDPA_SECIM[0] = SDPA[sdpa]
    dur = min(t["steps"], a.dur_adim or t["steps"])
    sakla = {int(x) for x in a.sakla.split(",") if x.strip()}
    sabitle(cfg["seed"], cfg["threads"])
    os.makedirs(a.cikti, exist_ok=True)

    # 256'dan büyük sözlük (BPE) uint16 kimlikler demek; bayt modelinde uint8.
    dt = np.uint16 if m["vocab_size"] > 256 else np.uint8
    tr = np.memmap(os.path.join(a.veri, "train.bin"), dtype=dt, mode="r")
    va = np.memmap(os.path.join(a.veri, "val.bin"), dtype=dt, mode="r")
    g_tr = torch.Generator().manual_seed(cfg["seed"] + 1)
    model = GPT(m).to(CIHAZ)
    n_param = sum(p.numel() for p in model.parameters())
    karar = [p for p in model.parameters() if p.dim() >= 2]
    diger = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": karar, "weight_decay": t["weight_decay"]},
                             {"params": diger, "weight_decay": 0.0}],
                            lr=t["lr"], betas=(0.9, 0.95), foreach=False, fused=False)

    def oto():
        return torch.autocast("cuda", dtype=torch.bfloat16, enabled=a.bf16)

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

    baslangic = 0
    log_yolu = os.path.join(a.cikti, "log.jsonl")
    if a.devam:
        # Model, AdamW durumu ve veri örnekleyicinin RNG durumu geri yüklenir; öğrenme oranı adımdan hesaplanır.
        c = torch.load(a.devam, map_location="cpu", weights_only=False)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); g_tr.set_state(c["rng"])
        baslangic = c["adim"]
        eski = open(log_yolu).readlines() if os.path.exists(log_yolu) else []
        eski = [l for l in eski if json.loads(l)["adim"] < baslangic]  # kontrol noktasından sonraki kayıtlar atılır
        log = open(log_yolu, "w"); log.writelines(eski)
        print(f"sürdürülüyor: adım {baslangic}")
    else:
        log = open(log_yolu, "w")
    okuyucu = OnOkuyucu(tr, m["ctx"], t["batch_size"], g_tr)
    adim_token = t["batch_size"] * birik * m["ctx"]
    print(f"parametre: {n_param:,}  adım başına token: {adim_token:,}  bf16: {a.bf16}  sdpa: {sdpa}", flush=True)
    ISINMA = 50; t0 = None; torch.cuda.reset_peak_memory_stats()
    for s in range(baslangic, dur):
        if a.olcum and s == baslangic + ISINMA:
            torch.cuda.synchronize(); t0 = time.time()
        for grp in opt.param_groups: grp["lr"] = lr_at(s)
        opt.zero_grad(set_to_none=True); top = 0.0
        for _ in range(birik):
            x, y = okuyucu.al()
            with oto():
                _, kayip = model(x, y)
            (kayip / birik).backward(); top += kayip.item()
        gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), t["grad_clip"], foreach=False).item()  # kırpmadan önceki norm; yalnız kayıt
        opt.step()
        kayit = {"adim": s, "kayip": top / birik, "kayip_hex": (top / birik).hex(), "lr": lr_at(s), "grad_norm": gnorm}
        if a.adim_ozeti:
            kayit["agirlik_sha256"] = agirlik_ozeti(model)
        if (s + 1) % t["eval_every"] == 0 or s + 1 == t["steps"]:
            kayit["dogrulama_kaybi"] = degerlendir()
            print(json.dumps(kayit), flush=True)
        log.write(json.dumps(kayit) + "\n")
        if s + 1 in sakla:
            # Yalnız ağırlıklar; eğitimin durumuna (RNG, optimizer) dokunmaz, sonucu değiştirmez.
            yol = os.path.join(a.cikti, f"agirlik_{s + 1}.pt")
            torch.save({"model": model.state_dict(), "adim": s + 1}, yol + ".tmp"); os.replace(yol + ".tmp", yol)
            json.dump({"adim": s + 1, "agirlik_sha256": agirlik_ozeti(model), "dosya_sha256": dosya_ozeti(yol)},
                      open(os.path.join(a.cikti, f"agirlik_{s + 1}.json"), "w"), indent=2)
            print(f"saklandı: {yol}", flush=True)
        if (s + 1) % t["ckpt_every"] == 0 or s + 1 == t["steps"]:
            # Önce geçici dosyaya yaz, sonra taşı: elektrik kesintisinde yarım kontrol noktası kalmaz.
            ckpt = os.path.join(a.cikti, "ckpt.pt")
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "adim": s + 1,
                        "rng": okuyucu.rng_durumu()}, ckpt + ".tmp")
            log.flush(); os.replace(ckpt + ".tmp", ckpt)
    torch.cuda.synchronize(); bitis = time.time()
    log.close()

    kod = os.path.abspath(__file__)
    rapor = {
        "agirlik_sha256": agirlik_ozeti(model),
        "son_adim": dur, "son_kayip": kayit["kayip"],
        "son_dogrulama_kaybi": kayit.get("dogrulama_kaybi"),
        "parametre": n_param, "bf16": a.bf16, "sdpa": sdpa, "adim_basina_token": adim_token,
        "config": cfg,
        "kod_sha256": dosya_ozeti(kod),
        "veri_manifest_sha256": dosya_ozeti(os.path.join(a.veri, "manifest.json")),
        "ortam": {"python": sys.version.split()[0], "torch": torch.__version__, "numpy": np.__version__,
                  "makine": platform.machine(), "islemci": platform.processor(), "os": platform.platform(),
                  "cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version(),
                  "gpu": torch.cuda.get_device_name(0), "yetenek": list(torch.cuda.get_device_capability(0))},
    }
    if a.olcum and t0 is not None:
        sn = (bitis - t0) / (dur - baslangic - ISINMA)
        rapor["olcum"] = {"isinma_adim": ISINMA, "olculen_adim": dur - baslangic - ISINMA, "sn_adim": sn,
                          "token_sn": adim_token / sn,
                          "tepe_ayrilan_GB": torch.cuda.max_memory_allocated() / 1e9,
                          "tepe_ayrilmis_GB": torch.cuda.max_memory_reserved() / 1e9}
        print(json.dumps(rapor["olcum"]), flush=True)
    json.dump(rapor, open(os.path.join(a.cikti, "rapor.json"), "w"), indent=2, ensure_ascii=False)
    print("ağırlık özeti:", rapor["agirlik_sha256"])

if __name__ == "__main__":
    main()
