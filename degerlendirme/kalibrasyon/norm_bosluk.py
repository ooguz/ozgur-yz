# SPDX-License-Identifier: GPL-3.0-or-later
"""Kalibrasyon yan ölçümü: GPT-2 ile PIQA/ARC-Easy acc_norm, (1) aday UTF-8 bayt uzunluğu ve (2) baştaki boşluk hariç karakter
uzunluğu (lm-evaluation-harness f079e322: len(choice)) ile. Puanlar standart.py ile aynı biçimde (bağlam+aday, ctx 1024)."""
import sys, json, torch, torch.nn.functional as F
sys.path.insert(0,'/workspace/odak/ozgur-yapay-zeka/degerlendirme/kalibrasyon/gpt2'); import egit_gpu_v2 as G
sys.path.insert(0,'/workspace/odak/ozgur-yapay-zeka/degerlendirme/standart'); import standart as S
G.sabitle(0,2); m=json.load(open('/workspace/odak/ozgur-yapay-zeka/degerlendirme/kalibrasyon/gpt2/config_ctx1024.json'))['model']
g=G.GPT(m); g.load_state_dict(torch.load('/workspace/odak/gpt2_124m/ckpt.pt')['model']); g.to('cuda').eval(); tk=G.BPE('/workspace/odak/gpt2_124m')
for ad in ['piqa','arc_easy']:
    md=S.GOREVLER[ad][1]('/workspace/odak/v2_test_veri'); db=dc=0; asc=0
    for x in md:
        b=tk.kodla(x['baglam']); sc=[]
        for c in x['adaylar']:
            d=tk.kodla(c); seq=(b+d)[-1025:]; t=torch.tensor([seq[:-1]],device='cuda')
            with torch.no_grad(): lp=F.log_softmax(g(t)[0][0,-len(d):],-1)
            sc.append(lp.gather(1,torch.tensor(d,device='cuda')[:,None]).sum().item())
        asc+= any(not c.isascii() for c in x['adaylar'])
        db+= max(range(len(sc)),key=lambda i: sc[i]/len(x['adaylar'][i].encode()))==x['dogru']
        dc+= max(range(len(sc)),key=lambda i: sc[i]/len(x["adaylar"][i][1:]))==x["dogru"]
    print(ad,'n',len(md),'ascii_disi_madde',asc,'norm_bayt',db/len(md),'norm_karakter_bosluksuz',dc/len(md))
