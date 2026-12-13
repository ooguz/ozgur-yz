#!/usr/bin/env python3
# tarama/parca-XXXX.tsv satırlarını çıkarır -> tarama/metin-XXXX.jsonl {id, metin}
import gzip, json, os, sys
kok = sys.argv[1]
for p in map(int, sys.argv[2:]):
    t = f'tarama/parca-{p:04d}.tsv'; h = f'tarama/metin-{p:04d}.jsonl'
    hedef = {int(s) for s in open(t) if not s.startswith('#')}
    if not hedef or os.path.exists(h): continue
    with gzip.open(os.path.join(kok, f'parca-{p:04d}.jsonl.gz'), 'rt', encoding='utf-8') as f, open(h + '.tmp', 'w', encoding='utf-8') as o:
        for i, s in enumerate(f):
            if i in hedef: o.write(json.dumps({'id': p * 200000 + i, 'metin': json.loads(s)['metin']}, ensure_ascii=False) + '\n')
    os.replace(h + '.tmp', h); print(p, len(hedef), flush=True)
