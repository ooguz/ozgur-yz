# SPDX-License-Identifier: GPL-3.0-or-later
"""egit.py modelini OpenAI uyumlu küçük bir HTTP API olarak sunar (yalnız standart kitaplık + torch).

Kullanım: python araclar/sunucu.py --config config_v2_es_24m.json --ckpt kosu/ckpt.pt --bpe bpe16k_v2 [--port 8088] [--ad ozgur-v2-24m]
Uç noktalar: GET /v1/models, POST /v1/completions, POST /v1/chat/completions (akış yok).
- Tokenizer eğitimdekinin aynısı (tokenizer/bpe.py); GGUF yolundaki ön bölme farkı burada yok.
- Model yalnızca metin devam ettirir, talimat eğitimi almadı. Sohbet ucu mesajları düz metin olarak birleştirir
  ("Kullanıcı: …\\nAsistan:") ve devamını üretir; bu bir deneme arayüzüdür, sohbet modeli değildir.
- Bağlam ctx token'dır (v2: 256, v3: 2048); daha uzun istemlerin yalnız son ctx token'ı görülür.
- v3 config'i (model.qk_norm) egit_gpu_v3.GPT ile yüklenir; v2 config'leri için yol değişmedi. Ağırlıklar CPU'ya, mmap ile okunur.
- temperature 0 açgözlü ve deterministik; > 0 ise seed (varsayılan 0) ile örnekleme. top_p ve repetition_penalty
  (CTRL usulü, varsayılan 1.0 = kapalı) desteklenir.
- Yalnızca 127.0.0.1'e bağlanır (varsayılan); dışarı açmak için --host verin.
"""
import argparse, json, os, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import torch

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [KOK, os.path.join(KOK, "tokenizer")]
from egit import GPT as GPT_v2  # noqa: E402


def model_sinifi(m):
    """v3 (config model.qk_norm) için egit_gpu_v3.GPT (CPU'da SDPA math); diğer config'ler için egit.GPT, eskisi gibi."""
    if m.get("qk_norm"):
        from egit_gpu_v3 import GPT as GPT_v3
        return GPT_v3
    return GPT_v2
from bpe import BPE  # noqa: E402


class Model:
    def __init__(s, a):
        s.m = json.load(open(a.config))["model"]
        torch.set_num_threads(a.threads)
        s.model = model_sinifi(s.m)(s.m); s.model.load_state_dict(torch.load(a.ckpt, weights_only=False, map_location="cpu", mmap=True)["model"]); s.model.eval()
        s.tk = BPE(a.bpe); s.ad = a.ad; s.kilit = threading.Lock()

    @torch.no_grad()
    def uret(s, istem, n=64, sicaklik=0.0, top_p=1.0, tohum=0, dur=(), tekrar_cezasi=1.0):
        ids = s.tk.kodla(istem) or [10]
        g = torch.Generator().manual_seed(int(tohum)); cikti = []; neden = "length"
        with s.kilit:
            for _ in range(int(n)):
                x = torch.tensor([(ids + cikti)[-s.m["ctx"]:]])
                lo = s.model(x)[0][0, -1].float()
                if tekrar_cezasi != 1.0:  # 1.0'da hiç dokunulmaz (ön tanımlı davranış değişmez)
                    gecmis = torch.unique(torch.tensor(ids + cikti)); lg = lo[gecmis]
                    lo[gecmis] = torch.where(lg > 0, lg / tekrar_cezasi, lg * tekrar_cezasi)
                if sicaklik <= 0:
                    t = int(lo.argmax())
                else:
                    p = torch.softmax(lo / sicaklik, -1)
                    if top_p < 1.0:
                        sp, si = torch.sort(p, descending=True); kes = torch.cumsum(sp, 0) - sp > top_p
                        sp[kes] = 0; p = torch.zeros_like(p).scatter(0, si, sp); p /= p.sum()
                    t = int(torch.multinomial(p, 1, generator=g))
                cikti.append(t)
                metin = s.tk.coz(cikti)
                for d in dur:
                    if d and d in metin:
                        return metin[:metin.index(d)], "stop", len(ids), len(cikti)
        return s.tk.coz(cikti), neden, len(ids), len(cikti)


def isleyici(M):
    class H(BaseHTTPRequestHandler):
        def _yanit(s, kod, veri):
            b = json.dumps(veri, ensure_ascii=False).encode("utf-8")
            s.send_response(kod); s.send_header("Content-Type", "application/json; charset=utf-8")
            s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)

        def do_GET(s):
            if s.path.rstrip("/") == "/v1/models":
                return s._yanit(200, {"object": "list", "data": [{"id": M.ad, "object": "model", "owned_by": "ozgur-yapay-zeka"}]})
            s._yanit(404, {"error": {"message": "bulunamadı"}})

        def do_POST(s):
            try:
                g = json.loads(s.rfile.read(int(s.headers.get("Content-Length", 0))) or b"{}")
            except ValueError:
                return s._yanit(400, {"error": {"message": "geçersiz JSON"}})
            dur = g.get("stop") or []
            dur = [dur] if isinstance(dur, str) else dur
            ort = dict(n=min(int(g.get("max_tokens", 64)), 1024), sicaklik=float(g.get("temperature", 0.0)),
                       top_p=float(g.get("top_p", 1.0)), tohum=g.get("seed", 0),
                       tekrar_cezasi=float(g.get("repetition_penalty", 1.0)))
            yol = s.path.rstrip("/")
            if yol == "/v1/completions":
                istem = g.get("prompt", ""); istem = istem[0] if isinstance(istem, list) else istem
                metin, neden, pi, ci = M.uret(istem, dur=dur, **ort)
                return s._yanit(200, {"id": f"cmpl-{int(time.time()*1e3)}", "object": "text_completion", "created": int(time.time()),
                                      "model": M.ad, "choices": [{"index": 0, "text": metin, "finish_reason": neden}],
                                      "usage": {"prompt_tokens": pi, "completion_tokens": ci, "total_tokens": pi + ci}})
            if yol == "/v1/chat/completions":
                rol = {"system": "Sistem", "user": "Kullanıcı", "assistant": "Asistan"}
                istem = "".join(f"{rol.get(m.get('role'), m.get('role'))}: {m.get('content', '')}\n" for m in g.get("messages", [])) + "Asistan:"
                metin, neden, pi, ci = M.uret(istem, dur=dur + ["\nKullanıcı:"], **ort)
                return s._yanit(200, {"id": f"chatcmpl-{int(time.time()*1e3)}", "object": "chat.completion", "created": int(time.time()),
                                      "model": M.ad, "choices": [{"index": 0, "message": {"role": "assistant", "content": metin.strip()},
                                                                  "finish_reason": neden}],
                                      "usage": {"prompt_tokens": pi, "completion_tokens": ci, "total_tokens": pi + ci}})
            s._yanit(404, {"error": {"message": "bulunamadı"}})

        def log_message(s, *a): sys.stderr.write("%s %s\n" % (time.strftime("%F %T"), a[0] % a[1:]))
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True); ap.add_argument("--ckpt", required=True); ap.add_argument("--bpe", required=True)
    ap.add_argument("--ad", default="ozgur-yapay-zeka"); ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=8088)
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args()
    M = Model(a)
    print(f"{M.ad}: http://{a.host}:{a.port}/v1 (ctx {M.m['ctx']})", flush=True)
    ThreadingHTTPServer((a.host, a.port), isleyici(M)).serve_forever()


if __name__ == "__main__":
    main()
