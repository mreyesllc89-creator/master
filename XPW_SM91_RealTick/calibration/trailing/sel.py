import re,json,subprocess,numpy as np,collections,sys,os
def rd(fn):
    R={}
    for l in open(fn):
        a=l.strip().split('|'); R[a[0]+'|'+a[1]]=(float(a[2]),int(a[3]),float(a[4]),float(a[5]),float(a[6]))
    return R
def split(k):
    m=re.match(r'(.*?) ?(InpTrailOn=0|InpTrAct\w+=(\S+) InpTrDis\w+=(\S+))$',k); return m[1],(None if m[3] is None else (float(m[3]),float(m[4])))
def load(fn):
    S=collections.defaultdict(dict)
    for k,v in rd(fn).items(): h,c=split(k); S[h][c]=(v,k)
    return S
def pick(S,mn,top=5):
    P=[]; st=collections.Counter()
    for h,C in S.items():
        off=C[None][0]; A=sorted({c[0] for c in C if c}); D=sorted({c[1] for c in C if c}); best=None
        for c,(v,k) in C.items():
            if c is None: continue
            st['cells']+=1; st['profit']+=v[0]>0
            if v[1]<mn: continue
            st['enough']+=1; st['enough_profit']+=v[0]>0
            if v[0]<=0 or v==off or v[4]<=off[4]: continue
            i,j=A.index(c[0]),D.index(c[1]); N={C[(A[x],D[y])][0] for x in range(max(0,i-1),min(len(A),i+2)) for y in range(max(0,j-1),min(len(D),j+2)) if (x,y)!=(i,j) and (A[x],D[y]) in C}
            if len(N)<5 or np.mean([n[0]>0 for n in N])<.75: continue
            st['ok']+=1; sc=float(np.median([v[4]]+[n[4] for n in N]))
            if best is None or sc>best[0]: best=(sc,k,v,C[None][1],off)
        if best: P.append(best)
    P.sort(key=lambda p:-p[0]); st['setups']=len(P); return P[:top],st
if __name__=='__main__':
    CH={('wide','btc'):[('2024','btc_val','m'),('2025-26','btc_hold','m')],('wide','xau'):[('Aug-Nov 26','xau_val','m')]}
    out={}
    for m in('btc','xau'):
        for g in('wide','tight','dollar'):
            if not os.path.exists(f'{g}_{m}.out') or os.path.getsize(f'{g}_{m}.out')==0: continue
            S=load(f'{g}_{m}.out'); P,st=pick(S,100 if m=='btc' else 60); print('\n##',g,m,dict(st))
            ks=[p[1] for p in P]+[p[3] for p in P]; res={}
            for nm,f,x in CH.get((g,m),[('Oct-Nov 26 ticks',f'{m}_oct_nov','')]):
                o=subprocess.run(['./cal3',f'../data/{f}.bin','4']+([x] if x else []),input='\n'.join(ks)+'\n',capture_output=True,text=True).stdout.strip().split('\n') if ks else []
                res[nm]=[tuple(map(float,l.split('|')[2:])) for l in o]
            n=len(P); L=[]
            for i,p in enumerate(P):
                ck={nm:(r[i],r[i+n]) for nm,r in res.items()}
                en=[c for c in ck.values() if c[0][1]>=30]; ps='too few trades' if len(en)<len(ck) else ('PASS' if all(a[0]>0 and a[0]>b[0] for a,b in en) else 'FAIL')
                L.append(dict(score=p[0],key=p[1],choose=p[2],off=p[4],checks=ck,verdict=ps))
                print(f'{p[0]:.2f}',re.sub(r'InpRiskPct\S* InpQtyMax\S* InpQtyStep\S* |Inp|spread=\S+ ','',p[1]),'| choose ret%.1f n%d PF%.2f dd%.1f t%.1f (off %.1f PF%.2f)'%(*p[2],p[4][0],p[4][2]),*['| %s ret%.1f n%d PF%.2f (off %.1f)'%(nm,a[0],a[1],a[2],b[0]) for nm,(a,b) in ck.items()],ps)
            out[g+'_'+m]=dict(stats=st,list=L)
    json.dump(out,open('frozen.json','w'))
    for m in('xau','btc'):
        T=[]
        for i in range(21):
            f=f'nul_{m}.{i}'
            if os.path.exists(f) and os.path.getsize(f):
                S=load(f); P,st=pick(S,100 if m=='btc' else 60); a=[c[0] for h in S.values() for q,c in h.items() if q and c[0][1]>=(100 if m=='btc' else 60)]
                T.append((max([x[4] for x in a],default=0),P[0][0] if P else 0,100*np.mean([x[0]>0 for x in a])))
        if len(T)>1: print('\nNULL',m,'real best t %.2f, best score %.2f, %.0f%% profitable'%T[0],'| scrambled beat real: best t %d/%d, score %d/%d, share %d/%d'%tuple(z for q in range(3) for z in (sum(x[q]>=T[0][q] for x in T[1:]),len(T)-1)),'| medians',np.round(np.median(T[1:],0),2))
