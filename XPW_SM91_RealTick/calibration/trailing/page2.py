import json,numpy as np,re,sys
sys.path.insert(0,'.')
from sel import rd,load
SG=['BOT/TOP square','Turn','BOT/TOP tick','CONT']; TF={300:'5m',900:'15m',1800:'30m',3600:'1h',7200:'2h',14400:'4h',28800:'8h',86400:'1D'}
W=load('wide_btc.out'),load('widel_btc.out'),load('wide_xau.out'),load('widel_xau.out')
O={}
for m,a,b in(('btc',W[0],W[1]),('xau',W[2],W[3])):
    A=(0,.25,.5,1,2,3,5,10); D=(.75,1,1.5,2,3,5,10); H=[]
    for S,mn in((a,100 if m=='btc' else 60),(b,30)):
        g=[]
        for x in A:
            row=[]
            for d in D:
                w=t=0; p=[]
                for h,C in S.items():
                    if (x,d) not in C: continue
                    v,o=C[(x,d)][0],C[None][0]
                    if v[1]<mn or o[1]<mn//2: continue
                    p.append(v[0]>0)
                    if v!=o: t+=1; w+=v[0]>o[0]
                row.append([round(100*w/t) if t>=20 else None,t,round(100*np.mean(p)) if p else None])
            g.append(row)
        H.append(g)
    O[m]=dict(A=A,D=D,H=H)
    for S,nm,mn in((a,'choose',100 if m=='btc' else 60),(b,'later',30)):
        q=[v for C in S.values() for c,(v,k) in C.items() if c and v[1]>=mn]; off=[C[None][0] for C in S.values() if C[None][0][1]>=mn]
        print(m,nm,'trail on: %d cells, %.0f%% profitable, median PF %.2f'%(len(q),100*np.mean([v[0]>0 for v in q]),np.median([v[2] for v in q])),'| off: %d, %.0f%%, PF %.2f'%(len(off),100*np.mean([v[0]>0 for v in off]),np.median([v[2] for v in off])))
    for g,nm in zip(H,('choose','later')):
        print(nm,'rows=start',A,'cols=dist',D); [print('  ',x,[c[0] for c in r],'|',[c[2] for c in r]) for x,r in zip(A,g)]
for m,T,Cs in(('btc','r_btc.out',('c_btc_val.out','c_btc_hold.out')),('xau','r_xau.out',('c_xau_val.out',))):
    R=rd(T); C=[rd(c) for c in Cs]; H=C[-1]; ks=list(H); mn=60 if m=='btc' else 40
    print(m,'random: enough',sum(v[1]>=mn for v in R.values()),'profitable',sum(v[1]>=mn and v[0]>0 for v in R.values()),'| later profitable',sum(H[k][0]>0 for k in ks),'of',len(ks),'median PF choose %.2f later %.2f'%(np.median([R[k][2] for k in ks]),np.median([H[k][2] for k in ks])))
    if len(C)>1: P=[k for k in ks if C[0][k][0]>0 and C[0][k][1]>=15]; print('  2024 profitable',sum(C[0][k][0]>0 for k in ks),'passed',len(P),'then later',sum(H[k][0]>0 for k in P))
    O[m]['pts']=[[R[k][2],H[k][2],int(re.search(r'SigMode=(\d)',k)[1]),int(k.split('|')[0])] for k in ks]; O[m]['later']=sum(H[k][0]>0 for k in ks)
    grp=lambda f,K,n:[[n(x),len(q),sum(H[k][0]>0 for k in q)] for x in K for q in[[k for k in ks if f(k)==x]] if len(q)>=15]
    O[m]['sig']=grp(lambda k:int(re.search(r'SigMode=(\d)',k)[1]),range(4),lambda x:SG[x]); O[m]['tf']=grp(lambda k:int(k.split('|')[0]),TF,lambda x:TF[x]); print('  ',O[m]['sig'],O[m]['tf'])
try:
    r=[rd(f'one_{p}.out') for p in('train','val','hold')]; ks=[k for k in r[0] if all(x[k][1]>=15 for x in r)]; print('one: ',len(ks),'positive in all',sum(all(x[k][0]>0 for x in r) for k in ks))
    B='InpTrActAtr=3 InpTrDisAtr=3'; g={}
    for k in r[0]:
        h,s=k.split('|'); sm=h+s.split()[0]; ch=re.sub(r'^InpSigMode=\d spread=\S+ .*?InpTpR=\S+ ?','',s).replace(B,'').strip(); g.setdefault(ch,{})[sm]=[x[k][2] for x in r]
    base=g[''] ; z=[]
    for c,q in g.items():
        dl=[np.mean([min(q[s][i],3)-min(base[s][i],3) for s in q if s in base]) for i in range(3)]
        if c and min(dl)>0.01: z.append((round(min(dl),3),np.round(dl,2).tolist(),c,len(q)))
    [print('  better in all 3:',x) for x in sorted(z,reverse=True)[:25]]
except Exception as e: print('ones not ready',repr(e))
json.dump(O,open('page2.json','w'))
