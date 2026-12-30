from ideas import *
import json,pickle
F=json.load(open('frozen.json')); A={}
PE={'btc':[('BTC 2017-20*','btc','2017-08-17','2021-01-01'),('BTC 2024','btc','2024-01-01','2025-01-01'),('BTC 2025-Nov26','btc','2025-01-01','2026-12-01'),('BTC Dec26*','btc','2026-12-01','2026-12-30'),('ETH 2017-20*','eth','2017-08-17','2021-01-01'),('ETH 2021-23*','eth','2021-01-01','2024-01-01'),('ETH 2024-26*','eth','2024-01-01','2026-12-30')],
    'xau':[('Gold Dec25*','xau','2025-12-11','2026-01-01'),('Gold Aug-Nov26','xau','2026-08-01','2026-12-01'),('Gold Dec26*','xau','2026-12-01','2026-12-29'),('Silver 2026*','xag','2026-01-07','2026-12-29')]}
def wk(T,R,step=7*86400):
    if len(R)<5: return 0.
    w=T//step; w-=w.min(); s=np.bincount(w,R); return float(s.mean()/s.std(ddof=1)*len(s)**.5)
def bs(cache,a,tn):
    if (a,tn) not in cache: t,x=load(a); x=np.ascontiguousarray(x); B=ind(bars(t,x,TFS[tn])); B['sg']={}; cache[(a,tn)]=(t,x,B)
    return cache[(a,tn)]
if __name__=='__main__':
    C={}; out={}
    for m in PE:
        for f in F[m]:
            c=tuple(tuple(z) if isinstance(z,list) else z for z in f['cfg']); print('\n##',m,f['tf'],c,'| chosen: ret %.1f PF %.2f t %.2f n %d'%tuple(f['choose'][k] for k in('ret','pf','t','n'))); al=[];cl=[]
            for nm,a,p,q in PE[m]:
                t,x,B=bs(C,a,f['tf']); R,T,Z,H=run(t,x,B,c,COST[a],[(ts(p),ts(q))])[0]; s=st(R); al.append((T,R)); nm[-1]=='*' and cl.append((T,R)); out[f"{m}|{f['tf']}|{c}|{nm}"]=(s,R,T,Z,H)
                print(f"  {nm:15s} n {s['n']:4d} ret {s['ret']:6.1f}% PF {s['pf']:.2f} avgR {s['avg']:+.3f} t {s['t']:+.2f} dd {s['dd']:.1f}% | long {st(R[Z>0])['ret']:+.1f} short {st(R[Z<0])['ret']:+.1f} | hold {np.median(H) if len(H) else 0:.0f}h")
            for nm,g in(('ALL checks',al),('CLEAN only',cl)): T=np.concatenate([z[0] for z in g]);R=np.concatenate([z[1] for z in g]); print(f"  {nm}: n {len(R)} avgR {R.mean():+.3f} trade t {st(R)['t']:.2f}, weekly t {wk(T,R):.2f}")
    pickle.dump(out,open('check.pkl','wb'))
