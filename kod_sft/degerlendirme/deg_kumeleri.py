# SPDX-License-Identifier: GPL-3.0-or-later
"""Çalıştırılarak puanlanan değerlendirme kümelerini SFT istem biçimine çevirir (eğitime GİRMEZ; eğitim verisi bunlara
karşı 8-gram süzgecinden geçer).

  HumanEval (MIT, openai/human-eval)    164  istek = istemdeki docstring, yol cozum.py, onek = istem (imza + docstring)
  MBPP sanitized (CC BY 4.0)             427  istek = görev cümlesi + ilk assert satırı, yol cozum.py, onek ""
  Exercism Python ayrılmış (MIT)         veri_exercism.py çıktısı exercism_py_test.jsonl (test dosyası çalıştırılır)
Kullanım: python3 deg_kumeleri.py --human-eval human-eval/ --mbpp sanitized-mbpp.json --exercism exercism_py_test.jsonl
          --cikti deg/
"""
import argparse, ast, gzip, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "veri"))
from ortak import yaz, git_commit, sha256_metin


def he_doc(istem, giris):
    agac = ast.parse(istem + "    pass\n")
    for d in ast.walk(agac):
        if isinstance(d, ast.FunctionDef) and d.name == giris:
            return ast.get_docstring(d) or ""
    return ""


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--human-eval", required=True); a.add_argument("--mbpp", required=True)
    a.add_argument("--mbpp-commit", default="431d68437ec3689c6e0b9b01c1b0c58e50acd57d")
    a.add_argument("--exercism", required=True); a.add_argument("--cikti", required=True)
    g = a.parse_args(); os.makedirs(g.cikti, exist_ok=True); ozet = {}
    he_c = git_commit(g.human_eval); he = []
    for s in gzip.open(os.path.join(g.human_eval, "data", "HumanEval.jsonl.gz"), "rt", encoding="utf-8"):
        p = json.loads(s); doc = he_doc(p["prompt"], p["entry_point"])
        he.append({"id": "humaneval:" + p["task_id"].split("/")[1].zfill(3), "kaynak": "humaneval", "lisans": "MIT",
                   "atif": f"https://github.com/openai/human-eval/blob/{he_c}/data/HumanEval.jsonl.gz", "dil": "en",
                   "kip": "govde", "istek": doc, "yol": "cozum.py", "onek": p["prompt"], "cevap": p["canonical_solution"],
                   "test": p["test"] + f"\ncheck({p['entry_point']})\n"})
    ozet["humaneval"] = yaz(he, os.path.join(g.cikti, "humaneval.jsonl"))
    mb = []
    for p in json.load(open(g.mbpp, encoding="utf-8")):
        mb.append({"id": f"mbpp:{p['task_id']:04d}", "kaynak": "mbpp-sanitized", "lisans": "CC-BY-4.0",
                   "atif": f"https://github.com/google-research/google-research/blob/{g.mbpp_commit}/mbpp/sanitized-mbpp.json",
                   "dil": "en", "kip": "yaz", "istek": p["prompt"].strip() + "\n\n" + p["test_list"][0], "yol": "cozum.py",
                   "onek": "", "cevap": p["code"],
                   "test": "\n".join(p["test_imports"] + p["test_list"]) + "\n"})
    ozet["mbpp"] = yaz(mb, os.path.join(g.cikti, "mbpp.jsonl"))
    ex = [json.loads(s) for s in open(g.exercism, encoding="utf-8")]
    ozet["exercism_py"] = yaz(ex, os.path.join(g.cikti, "exercism_py.jsonl"))
    ozet["mbpp_kaynak_sha256"] = sha256_metin(open(g.mbpp, encoding="utf-8").read())
    json.dump(ozet, open(os.path.join(g.cikti, "ozet.json"), "w"), indent=1, sort_keys=True)
    print(json.dumps(ozet, indent=1))


if __name__ == "__main__":
    main()
