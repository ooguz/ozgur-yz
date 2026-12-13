#!/usr/bin/env python3
import json, os, sys, collections
kok = sys.argv[1]
L = []
for t in sorted(os.listdir('tarama')):
    if t.startswith('metin-'): L += [json.loads(s) for s in open('tarama/' + t, encoding='utf-8')]
ids = {d['id'] for d in L}; koken = {}
with open(os.path.join(kok, 'koken.tsv'), encoding='utf-8') as f:
    for s in f:
        i = int(s[:s.index('\t')])
        if i in ids: koken[i] = s.rstrip('\n').split('\t')
with open('tarama/beamer.jsonl', 'w', encoding='utf-8') as o:
    for d in sorted(L, key=lambda d: d['id']):
        k = koken[d['id']]
        o.write(json.dumps({'id': d['id'], 'paket': k[1], 'surum': k[2], 'dosya': k[3], 'lisans': k[4], 'sha256': k[5], 'metin': d['metin']}, ensure_ascii=False) + '\n')
L = [json.loads(s) for s in open('tarama/beamer.jsonl')]
print(len(L), sum(len(d['metin']) for d in L))
print(collections.Counter(d['lisans'] for d in L).most_common())
print(collections.Counter(d['paket'] for d in L).most_common(20))
