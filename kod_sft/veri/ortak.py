# SPDX-License-Identifier: GPL-3.0-or-later
"""Kod SFT veri üreticilerinin ortak parçaları.

Örnek biçimi (jsonl, bir satır bir örnek):
  {"id", "kaynak", "lisans", "atif", "dil", "kip", "istek", "yol", "onek", "cevap"}
Model girdisi (ön eğitimdeki belge biçiminin aynısı, yeni özel token yok, hiçbir sarmalayıcı cümle yok):
  <|file_sep|>istek.md\\n{istek}\\n<|file_sep|>{yol}\\n{onek}   -> hedef: {cevap}\\n<|endoftext|>
İstek ve cevap metinleri kaynaktaki insan yazımı metinlerdir; dil modeli ya da makine çevirisi metni yoktur.
"""
import hashlib, json, os


def sha256_metin(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def tohum(*parcalar):
    """Örnek başına deterministik tohum: sha256(parçalar) ilk 8 bayt."""
    return int.from_bytes(hashlib.sha256(":".join(map(str, parcalar)).encode()).digest()[:8], "big")


def ornek(**k):
    alanlar = ["id", "kaynak", "lisans", "atif", "dil", "kip", "istek", "yol", "onek", "cevap"]
    eksik = [a for a in alanlar if a not in k]
    assert not eksik, eksik
    assert k["istek"].strip() and k["cevap"].strip(), k["id"]
    return {a: k[a] for a in alanlar}


def yaz(ornekler, yol):
    """Kimliğe göre sıralı, ensure_ascii=False, sort_keys: iki üretim bayt bayt aynı olur."""
    ornekler = sorted(ornekler, key=lambda o: o["id"])
    kimlikler = [o["id"] for o in ornekler]
    assert len(set(kimlikler)) == len(kimlikler), "yinelenen kimlik"
    os.makedirs(os.path.dirname(os.path.abspath(yol)), exist_ok=True)
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        for o in ornekler:
            f.write(json.dumps(o, ensure_ascii=False, sort_keys=True) + "\n")
    h = hashlib.sha256(open(yol, "rb").read()).hexdigest()
    return {"dosya": os.path.basename(yol), "ornek": len(ornekler), "sha256": h}


def git_commit(klasor):
    import subprocess
    return subprocess.check_output(["git", "-C", klasor, "rev-parse", "HEAD"], text=True).strip()
