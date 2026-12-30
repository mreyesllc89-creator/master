from sel import rd
import re,numpy as np
r=[rd(f'one_{p}.out') for p in('train','val','hold')]; g={}
B={'InpSlAtrM':'3','InpTpR':'5','InpTrActAtr':'3','InpTrDisAtr':'3'}
for k in r[0]:
    if 'InpExitUnit=1' not in k: continue
    h,s=k.split('|'); d=s.split(); it=[x.split('=') for x in d]; sm=(h,dict(it)['InpSigMode'])
    if 'InpTrailOn=0' in d: ch='InpTrailOn=0'+''.join(' '+a+'='+b for a,b in it if a in B and a[:5]!='InpTr' and float(b)!=float(B[a]))
    else: ch=' '.join(f'{a}={b}' for a,b in it[1:] if a not in('spread','InpExitUnit','InpQtyStep','InpRiskPct','InpQtyMax') and not(a in B and float(b)==float(B[a])))
    g.setdefault(ch,{})[sm]=[x[k] for x in r]
ks=[v for q in g.values() for v in q.values()]; en=[v for v in ks if all(x[1]>=30 for x in v)]
print('runs',len(ks),'with 30+ trades in each',len(en),'positive in all',sum(all(x[0]>0 for x in v) for v in en),'| changes',len(g),'setups',len(g['']))
b=g['']; z=[]
for c,q in g.items():
    s=[k for k in q if all(x[1]>=30 for x in q[k]) and all(x[1]>=30 for x in b[k]) and q[k]!=b[k]]
    if c and len(s)>=3: dl=[float(np.mean([q[k][i][2]-b[k][i][2] for k in s])) for i in range(3)]; z.append((min(dl),dl,c,len(s)))
for x in sorted(z,reverse=True)[:16]: print(np.round(x[1],2),x[2],x[3])
print('base PF',np.round([np.mean([b[k][i][2] for k in b]) for i in range(3)],2))
