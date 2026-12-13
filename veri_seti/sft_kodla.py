# SPDX-License-Identifier: GPL-3.0-or-later
"""SFT karışımını (sft_karisim.py çıktısı) sohbet şablonuyla tokenlara çevirir.

Kullanım: python veri_seti/sft_kodla.py --girdi karisim_v02/ --bpe bpe16k_v3_tr6/ --cikti sft_bpe/ [--azami 1024]
Her bölüm (egitim, dogrulama) için: <bölüm>.bin (uint16 tokenlar, art arda), <bölüm>.maske.bin (uint8, 1 = kayıp hesaplanır),
<bölüm>.ofset.bin (int64, örnek başlangıçları + son). --azami'den uzun örnekler kesilmez, atılır (sayısı manifestte).
Her örnekte çözülen cevap denetlenir: tokenların çözümü şablonun baytlarıyla aynı olmalı.
"""
import argparse, hashlib, json, os, sys
import numpy as np

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [KOK, os.path.join(KOK, "tokenizer")]
import sohbet  # noqa: E402
from bpe import BPE, sha256_dosya  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--girdi", required=True); ap.add_argument("--bpe", required=True)
    ap.add_argument("--cikti", required=True); ap.add_argument("--azami", type=int, default=1024)
    a = ap.parse_args(); bpe = BPE(a.bpe); os.makedirs(a.cikti, exist_ok=True)
    man = {"sablon_surumu": sohbet.SURUM, "azami": a.azami, "bpe_merges_sha256": sha256_dosya(os.path.join(a.bpe, "merges.txt")),
           "karisim_manifest_sha256": sha256_dosya(os.path.join(a.girdi, "manifest.json")),
           "kod_sha256": {"sft_kodla.py": sha256_dosya(os.path.abspath(__file__)), "sohbet.py": sha256_dosya(sohbet.__file__),
                          "bpe.py": sha256_dosya(os.path.join(KOK, "tokenizer", "bpe.py"))}, "bolumler": {}}
    for b in ("egitim", "dogrulama"):
        tok, mas, ofs, atilan = [], [], [0], 0
        for satir in open(os.path.join(a.girdi, b + ".jsonl"), encoding="utf-8"):
            x = json.loads(satir); t, c = sohbet.temiz(x["talimat"]), sohbet.temiz(x["cevap"])
            k, m = sohbet.kodla(bpe, [(t, c)])
            assert bpe.coz(k) == f"\n\x02{t}\x03{c}\x04" and len(k) == len(m) and max(k) < len(bpe.tok)
            if len(k) > a.azami: atilan += 1; continue
            tok += k; mas += m; ofs.append(len(tok))
        cikt = {f"{b}.bin": np.array(tok, dtype="<u2"), f"{b}.maske.bin": np.array(mas, dtype="u1"), f"{b}.ofset.bin": np.array(ofs, dtype="<i8")}
        uz = np.diff(cikt[f"{b}.ofset.bin"])
        man["bolumler"][b] = {"ornek": len(uz), "atilan": atilan, "token": len(tok), "cevap_token": int(sum(mas)), "en_uzun": int(uz.max()),
                              "ortanca": int(np.median(uz)), "dosyalar": {}}
        for ad, d in cikt.items():
            d.tofile(os.path.join(a.cikti, ad)); man["bolumler"][b]["dosyalar"][ad] = sha256_dosya(os.path.join(a.cikti, ad))
    json.dump(man, open(os.path.join(a.cikti, "manifest.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps(man["bolumler"], ensure_ascii=False))


if __name__ == "__main__":
    main()
