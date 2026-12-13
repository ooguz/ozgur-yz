# SPDX-License-Identifier: GPL-3.0-or-later
"""Temel model ile SFT cevaplarını yan yana markdown tabloya döker. Kullanım: karsilastir.py taban.jsonl sft.jsonl kosu/ cikti.md"""
import json, os, sys
taban, sft, kosu, cikti = sys.argv[1:5]
oku = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
A, B = oku(taban), oku(sft); assert [x["talimat"] for x in A] == [x["talimat"] for x in B]
r = json.load(open(os.path.join(kosu, "rapor.json"), encoding="utf-8")); L = oku(os.path.join(kosu, "log.jsonl"))
h = lambda s: s.replace("|", "\\|").replace("\n", "<br>")
with open(cikti, "w", encoding="utf-8") as f:
    f.write(f"# SFT pilotu: önce / sonra\n\nBaşlangıç ağırlığı `{r['baslangic_agirlik_sha256']}`, son ağırlık `{r['agirlik_sha256']}`, "
            f"{r['ortam']['gpu']}, torch {r['ortam']['torch']}, bf16 {r['bf16']}.\n\n| Adım | Doğrulama kaybı |\n|---|---|\n")
    for x in L:
        if "dogrulama_kaybi" in x: f.write(f"| {x['adim'] + 1} | {x['dogrulama_kaybi']:.4f} |\n")
    f.write(f"\nCevabını kendisi bitirenler: {sum(x['bitti'] for x in B)}/{len(B)}. Temel model \"Soru: … Cevap:\" biçimiyle, SFT modeli sohbet şablonuyla soruldu; "
            "ikisi de açgözlü çözümleme (temel 64, SFT en çok 96 token).\n\n| Tür | İstem | Ölçüt | Temel 1234 | SFT |\n|---|---|---|---|---|\n")
    for x, y in zip(A, B): f.write(f"| {x['tur']} | {h(x['talimat'])} | {h(x['olcut'])} | {h(x['cevap'])} | {h(y['cevap'])} |\n")
print(cikti)
