# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı (aşama 1) çağrısının teşhisi: planla() ile aynı gövdeyi gönderir, ham yanıtı saklar.

    python3 teshis_qwen.py sicak1
    python3 teshis_qwen.py arac_ham --arac
"""
import argparse, hashlib, json, os, urllib.request

from istekten_sunum import SISTEM, SEMA, SECENEK

BURASI = os.path.dirname(os.path.abspath(__file__))


def sha(s):
    return hashlib.sha256((s or "").encode()).hexdigest()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("ad")
    a.add_argument("--arac", action="store_true")
    a.add_argument("--model", default="qwen3:8b")
    a.add_argument("--istek", default=os.path.join(BURASI, "istek_ornek.txt"))
    a.add_argument("--url", default="http://localhost:11434")
    g = a.parse_args()

    with open(g.istek, encoding="utf-8") as f:
        istek = f.read()
    govde = {"model": g.model,
             "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": istek}],
             "stream": False, "think": False, "options": dict(SECENEK, num_ctx=8192)}
    if g.arac:
        govde["tools"] = [{"type": "function", "function": {
            "name": "sunum_olustur",
            "description": "Ana hattı verilen sunumu Beamer olarak üretir ve PDF'e derler.",
            "parameters": SEMA}}]
    else:
        govde["format"] = SEMA

    r = urllib.request.Request(g.url + "/api/chat", json.dumps(govde).encode(),
                               {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=3600) as y:
        d = json.load(y)

    klasor = os.path.join(BURASI, "teshis")
    os.makedirs(klasor, exist_ok=True)
    with open(os.path.join(klasor, g.ad + ".json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)

    m = d.get("message", {})
    ozet = {"ad": g.ad,
            "content_sha256": sha(m.get("content")),
            "thinking_len": len(m.get("thinking") or ""),
            "eval_count": d.get("eval_count"),
            "prompt_eval_count": d.get("prompt_eval_count"),
            "prompt_eval_duration": d.get("prompt_eval_duration"),
            "done_reason": d.get("done_reason")}
    if g.arac:
        ozet["tool_calls"] = m.get("tool_calls")
        ozet["content"] = m.get("content")
        ozet["thinking"] = m.get("thinking")
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == "__main__":
    main()
