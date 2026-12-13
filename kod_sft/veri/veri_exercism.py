# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercism dil izleri (MIT) -> (alıştırma metni -> örnek çözüm) örnekleri.

istek: .docs/introduction.md + .docs/instructions.md (+ instructions.append.md); insan yazımı, İngilizce.
cevap: .meta/config.json'daki example/exemplar dosyası; yol: config'deki ilk çözüm dosyası adı.
Ayrılmış küme: alıştırma adı (slug) bazında, tohum("exercism", slug) % 5 == 0 olanlar TÜM dillerde test kümesine gider
(aynı problem başka dilde eğitimde görülmesin). Python testli alıştırmaları ayrıca degerlendirme/exercism_py.jsonl'a yazılır
(çözüm dosyası adı, test dosyası içeriği), çalıştırılarak puanlanır.
Kullanım: python3 veri_exercism.py --kaynak KLASOR (python/ javascript/ c/ go/ rust/ bash/ alt klasörleri) --cikti cikti/
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import ornek, yaz, git_commit, tohum

IZLER = ["python", "javascript", "c", "go", "rust", "bash"]


def oku(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def test_mi(slug):
    return tohum("exercism", slug) % 5 == 0


def main():
    a = argparse.ArgumentParser(); a.add_argument("--kaynak", required=True); a.add_argument("--cikti", required=True)
    g = a.parse_args()
    egitim, test, py_test, commitler = [], [], [], {}
    for iz in IZLER:
        repo = os.path.join(g.kaynak, iz); commitler[iz] = commit = git_commit(repo)
        for tur in ("practice", "concept"):
            kok = os.path.join(repo, "exercises", tur)
            if not os.path.isdir(kok): continue
            for slug in sorted(os.listdir(kok)):
                d = os.path.join(kok, slug); cfgp = os.path.join(d, ".meta", "config.json")
                if not os.path.exists(cfgp): continue
                cfg = json.load(open(cfgp, encoding="utf-8")); f = cfg.get("files", {})
                ornekler = f.get("example") or f.get("exemplar") or []
                cozum = [x for x in f.get("solution", []) if not x.endswith(".h")] or f.get("solution", [])
                ornekler = [x for x in ornekler if os.path.splitext(x)[1] == os.path.splitext(cozum[0])[1]] if cozum else []
                if not ornekler or not cozum: continue
                istek = "\n\n".join(x.strip() for x in (oku(os.path.join(d, ".docs", n)) for n in
                                    ("introduction.md", "instructions.md", "instructions.append.md")) if x.strip())
                cevap = oku(os.path.join(d, ornekler[0])).rstrip("\n")
                if not istek or not cevap.strip(): continue
                rel = f"exercises/{tur}/{slug}"
                o = ornek(id=f"exercism:{iz}:{tur}:{slug}", kaynak=f"exercism/{iz}", lisans="MIT",
                          atif=f"https://github.com/exercism/{iz}/tree/{commit}/{rel} (yazarlar: {', '.join(cfg.get('authors', []))})",
                          dil="en", kip="alistirma", istek=istek, yol=cozum[0], onek="", cevap=cevap)
                (test if test_mi(slug) else egitim).append(o)
                if iz == "python" and tur == "practice" and test_mi(slug) and f.get("test"):
                    py_test.append({**o, "test_dosyasi": f["test"][0], "test": oku(os.path.join(d, f["test"][0]))})
    os.makedirs(g.cikti, exist_ok=True)
    print(yaz(egitim, os.path.join(g.cikti, "exercism_egitim.jsonl")))
    print(yaz(test, os.path.join(g.cikti, "exercism_test.jsonl")))
    print(yaz(py_test, os.path.join(g.cikti, "exercism_py_test.jsonl")))
    json.dump(commitler, open(os.path.join(g.cikti, "exercism_commitler.json"), "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
