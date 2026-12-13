# SPDX-License-Identifier: GPL-3.0-or-later
"""tldr-pages (sayfalar CC BY 4.0) -> (açıklama -> komut) örnekleri. İngilizce pages/ ve Türkçe pages.tr/.

istek: sayfanın başlığı ve özeti (> satırları, "Daha fazla bilgi" satırı hariç) + örneğin açıklama satırı.
cevap: komut. Yer tutucular sadeleşir: {{path/to/file}} -> path/to/file, {{[-o|--output]}} -> --output (uzun biçim).
Açıklamadaki tldr vurgu işaretleri kaldırılır: "[c]reate" -> "create".
Kullanım: python3 veri_tldr.py --repo tldr/ --cikti cikti/tldr.jsonl
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import ornek, yaz, git_commit

DILLER = {"pages": "en", "pages.tr": "tr"}
SECENEK = re.compile(r"\{\{\[([^\]]*)\]\}\}")
YER = re.compile(r"\{\{(.*?)\}\}")
VURGU = re.compile(r"\[([^\]\s]{1,3})\]")
BILGI = re.compile(r"^(More information|Daha fazla bilgi|See also|Ayrıca bakınız|Ayrıca bakın)", re.I)


def secenek(m):
    s = m.group(1).split("|")
    return max(s, key=lambda x: (x.startswith("--"), len(x)))


def sade_komut(k):
    k = SECENEK.sub(secenek, k)
    return YER.sub(lambda m: m.group(1), k)


def sayfa_oku(yol):
    satirlar = open(yol, encoding="utf-8").read().split("\n")
    baslik = next((s[2:].strip() for s in satirlar if s.startswith("# ")), None)
    ozet = [s[2:].strip() for s in satirlar if s.startswith("> ") and not BILGI.match(s[2:].strip())]
    cift, acik = [], None
    for s in satirlar:
        if s.startswith("- "): acik = s[2:].strip()
        elif s.startswith("`") and s.endswith("`") and len(s) > 2 and acik:
            cift.append((acik, s[1:-1])); acik = None
    return baslik, ozet, cift


def main():
    a = argparse.ArgumentParser(); a.add_argument("--repo", required=True); a.add_argument("--cikti", required=True)
    g = a.parse_args()
    commit = git_commit(g.repo); out = []
    for klasor, dil in DILLER.items():
        kok = os.path.join(g.repo, klasor)
        for platform in sorted(os.listdir(kok)):
            for ad in sorted(os.listdir(os.path.join(kok, platform))):
                if not ad.endswith(".md"): continue
                rel = f"{klasor}/{platform}/{ad}"
                baslik, ozet, cift = sayfa_oku(os.path.join(kok, platform, ad))
                if not baslik: continue
                ust = f"# {baslik}\n\n" + "".join(f"> {o}\n" for o in ozet)
                for i, (acik, komut) in enumerate(cift):
                    acik = VURGU.sub(lambda m: m.group(1), acik)
                    out.append(ornek(id=f"tldr:{rel}:{i}", kaynak="tldr-pages", lisans="CC-BY-4.0",
                                     atif=f"https://github.com/tldr-pages/tldr/blob/{commit}/{rel}", dil=dil, kip="komut",
                                     istek=f"{ust}\n- {acik}", yol=f"{platform}/{baslik.replace(' ', '_')}.sh", onek="",
                                     cevap=sade_komut(komut)))
    print(yaz(out, g.cikti), {"commit": commit})


if __name__ == "__main__":
    main()
