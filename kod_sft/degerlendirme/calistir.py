# SPDX-License-Identifier: GPL-3.0-or-later
"""Üretilen Python çözümlerini testleriyle ayrı süreçte çalıştırır (geçici klasör, python -I, zaman/bellek sınırı).
Model çıktısı güvenilmez koddur: bu betiği yalnız atılabilir bir makinede/kapsayıcıda, ağ kapalıyken çalıştırın.

calistir(ornek, kod) -> (gecti: bool, neden: str)
  humaneval/mbpp: dosya = kod + "\\n" + test ; exercism: kod -> yol, test -> test_dosyasi, python -m unittest
Komut satırı: python3 calistir.py --kume deg/humaneval.jsonl --referans   (kümedeki doğru cevaplar %100 geçmeli)
"""
import argparse, json, os, resource, subprocess, sys, tempfile

SURE = 10


def _sinir():
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    resource.setrlimit(resource.RLIMIT_CPU, (SURE, SURE))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    os.setsid()


def calistir(o, kod):
    with tempfile.TemporaryDirectory() as d:
        if o["kaynak"].startswith("exercism"):
            open(os.path.join(d, o["yol"]), "w", encoding="utf-8").write(kod)
            open(os.path.join(d, o["test_dosyasi"]), "w", encoding="utf-8").write(o["test"])
            komut = [sys.executable, "-E", "-s", "-m", "unittest", "-q", o["test_dosyasi"][:-3]]
        else:
            open(os.path.join(d, "t.py"), "w", encoding="utf-8").write(kod + "\n\n" + o["test"])
            komut = [sys.executable, "-I", "t.py"]
        try:
            r = subprocess.run(komut, cwd=d, capture_output=True, timeout=SURE + 5, preexec_fn=_sinir,
                               env={"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0", "HOME": d})
        except subprocess.TimeoutExpired:
            return False, "zaman_asimi"
        if r.returncode == 0: return True, ""
        son = (r.stderr.decode("utf-8", "replace").strip().split("\n") or [""])[-1]
        return False, son[:200]


def main():
    a = argparse.ArgumentParser(); a.add_argument("--kume", required=True); a.add_argument("--referans", action="store_true")
    g = a.parse_args(); n = ok = 0
    for s in open(g.kume, encoding="utf-8"):
        o = json.loads(s); kod = o["onek"] + o["cevap"]
        gecti, neden = calistir(o, kod); n += 1; ok += gecti
        if not gecti: print(o["id"], neden)
    print(f"{g.kume}: {ok}/{n}")


if __name__ == "__main__":
    main()
