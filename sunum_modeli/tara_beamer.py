#!/usr/bin/env python3
# Debian tekil_son havuzunda Beamer belgelerini bulur. Kullanım: tara_beamer.py KOK CIKTI_KLASORU PARCA_NO...
# Her parça için CIKTI/parca-XXXX.tsv: parça içi satır no TAB global satır no (koken.tsv ile eşleşir).
import gzip, json, sys, re, os
kok, cikti = sys.argv[1], sys.argv[2]
rx = re.compile(r'\\documentclass\s*(\[[^\]]*\])?\s*\{beamer\}')
parcalar = sorted(p for p in os.listdir(kok) if p.startswith('parca-'))
for n in map(int, sys.argv[3:]):
    p = parcalar[n]
    hedef = os.path.join(cikti, p.replace('.jsonl.gz', '.tsv'))
    if os.path.exists(hedef): continue
    sat = []
    with gzip.open(os.path.join(kok, p), 'rt', encoding='utf-8') as f:
        for i, satir in enumerate(f):
            if '{beamer}' in satir and rx.search(json.loads(satir)['metin']):
                sat.append(f"{i}\n")
    with open(hedef + '.tmp', 'w') as o: o.writelines(sat); o.write(f"#satir\t{i+1}\n")
    os.replace(hedef + '.tmp', hedef)
    print(p, len(sat), i + 1, flush=True)
