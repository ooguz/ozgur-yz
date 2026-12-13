import os,sys,hashlib
import numpy as np
def files(d): return {os.path.relpath(os.path.join(r,f),d):os.path.join(r,f) for r,_,fs in os.walk(d) for f in fs if f.endswith('.tensorbin')}
def dig(d,h):
    s=hashlib.sha256()
    for n,p in sorted(files(d).items()):
        s.update(open(p,'rb').read()[h:])
    return s.hexdigest()
a,ha,b,hb=sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4])
A,B=files(a),files(b); same=0;mx=0.0;d=[]
for n in sorted(A):
    x,y=open(A[n],'rb').read()[ha:],open(B[n],'rb').read()[hb:]
    if len(x)!=len(y): d.append((n,'boyut',len(x),len(y))); continue
    if x==y: same+=1
    else:
        u,v=np.frombuffer(x,np.uint16),np.frombuffer(y,np.uint16); d.append((n,int((u!=v).sum()),u.size))
print(a.split('/')[-2],'vs',b.split('/')[-2],'govdesi ayni:',same,'/',len(A),'| ozet',dig(a,ha)[:10],dig(b,hb)[:10]); [print('   ',x) for x in d[:4]]
