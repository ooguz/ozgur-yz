# SPDX-License-Identifier: GPL-3.0-or-later
"""Üretim çıktılarında tekrar ölçüsü (yalnız istemden sonraki devam, bpe16k_v3_tr6 tokenlarıyla):
- tekrar_4gram: daha önce aynı çıktıda geçmiş 4-gramların oranı (%); düşük = az tekrar
- distinct_2: farklı ikili sayısı / toplam ikili; yüksek = çeşitli
Kullanım: python tekrar_olc.py <bpe klasörü> <dosya.jsonl> [...]"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tokenizer"))
from bpe import BPE
tk = BPE(sys.argv[1]); sonuc = {}
for f in sys.argv[2:]:
    t4 = n4 = d2 = n2 = 0; satir = []
    for l in open(f, encoding="utf-8"):
        d = json.loads(l); k = tk.kodla(d["cikti"][len(d["istem"]):])
        g4 = [tuple(k[i:i + 4]) for i in range(len(k) - 3)]; goruldu = set(); r = 0
        for g in g4:
            r += g in goruldu; goruldu.add(g)
        g2 = [tuple(k[i:i + 2]) for i in range(len(k) - 1)]
        t4 += r; n4 += len(g4); d2 += len(set(g2)); n2 += len(g2)
        satir.append({"dil": d["dil"], "sira": d["sira"], "tekrar_4gram": round(100 * r / max(1, len(g4)), 1), "distinct_2": round(len(set(g2)) / max(1, len(g2)), 3)})
    ad = os.path.basename(f).replace(".jsonl", "")
    sonuc[ad] = {"tekrar_4gram_yuzde": round(100 * t4 / max(1, n4), 1), "distinct_2": round(d2 / max(1, n2), 3), "istem": satir}
    print(f"{ad:28s} tekrar_4gram %{sonuc[ad]['tekrar_4gram_yuzde']:5.1f}  distinct_2 {sonuc[ad]['distinct_2']:.3f}")
json.dump(sonuc, open(os.path.join(os.path.dirname(sys.argv[2]), "tekrar_olcu.json"), "w"), indent=1, ensure_ascii=False)
