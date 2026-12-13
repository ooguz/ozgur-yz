import os,sys,hashlib
a,b=sys.argv[1:3]
def files(d): return {os.path.relpath(os.path.join(r,f),d):os.path.join(r,f) for r,_,fs in os.walk(d) for f in fs}
A,B=files(a),files(b)
print(a.split('/')[-2],'vs',b.split('/')[-2],'dosya',len(A),len(B),'ortak ad',len(set(A)&set(B)))
same=diff=0; boyut=0; k={}
for n in sorted(set(A)&set(B)):
    x,y=open(A[n],'rb').read(),open(B[n],'rb').read()
    if x==y: same+=1; continue
    diff+=1
    if len(x)!=len(y): boyut+=1
    k[n]=(len(x),len(y),sum(p!=q for p,q in zip(x,y)))
print('ayni',same,'farkli',diff,'boyutu farkli',boyut)
for n in list(k)[:8]: print('  ',n,k[n])
