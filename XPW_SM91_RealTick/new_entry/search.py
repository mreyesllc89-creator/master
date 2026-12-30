import sys,json,pickle,numpy as np,time
from multiprocessing import Pool
from ideas import *
CH={'btc':('2021-01-01','2024-01-01','2020-05-01'),'xau':('2026-01-01','2026-08-01','2025-12-01')}
def series(m,seed):
    t,x=load(m); a,b=ts(CH[m][2]),ts(CH[m][1]); k=(t>=a)&(t<b); t,x=t[k],np.ascontiguousarray(x[k])   # nothing after the choosing period is loaded
    if seed:
        f=np.where(np.random.default_rng(seed).random(len(t))<.5,-1.,1.); lx=np.log(x); pc=np.r_[lx[0,0],lx[:-1,3]]; d=(lx-pc[:,None])*f[:,None]; q=np.r_[0,np.cumsum(d[:,3])[:-1]]+lx[0,0]; y=np.exp(q[:,None]+d)
        x=np.ascontiguousarray(np.stack([y[:,0],np.where(f>0,y[:,1],y[:,2]),np.where(f>0,y[:,2],y[:,1]),y[:,3]],1))
    return t,x
def job(a):
    m,tn,seed=a; t,x=series(m,seed); B=ind(bars(t,x,TFS[tn])); B['sg']={}; per=[(ts(CH[m][0]),ts(CH[m][1]))]
    return [(m,tn,seed,c,st(run(t,x,B,c,COST[m],per)[0][0])) for c in configs(tn)]
def groups(rows):
    G={}
    for m,tn,sd,c,s in rows: G.setdefault((tn,c[0]),[]).append((c,s))
    out=[]
    for k,q in G.items():
        T=np.array([s['t'] for _,s in q]); N=np.median([s['n'] for _,s in q]); pr=np.mean([s['ret']>0 for _,s in q]); out.append(dict(tf=k[0],idea=k[1],med_t=float(np.median(T)),n=float(N),share=float(pr),best_t=float(T.max()),pf=float(np.median([s['pf'] for _,s in q])),cells=q,ok=bool(N>=60 and pr>=.7)))
    return sorted(out,key=lambda g:-g['med_t'])
def near(a,b):  # differ in one input, neighbours for the idea parameter
    df=[i for i in range(1,5) if a[i]!=b[i]]; return len(df)<=1
if __name__=='__main__':
    t0=time.time()
    with Pool(4) as P: R=P.map(job,[(m,tn,0) for m in CH for tn in list(TFS)[::1]],chunksize=1)
    fr={}
    for m in CH:
        g=groups([r for q in R for r in q if r[0]==m]); print(f'\n## {m} groups by median t (settings {sum(len(x["cells"]) for x in g)})')
        for x in g[:16]: print(f"{x['idea']:8s}{x['tf']:4s} med t {x['med_t']:.2f} PF {x['pf']:.2f} profitable {x['share']:.0%} n {x['n']:.0f} best t {x['best_t']:.2f} {'ok' if x['ok'] else ''}")
        fr[m]=[]
        for x in [x for x in g if x['ok']][:3]:
            c,s,sc=max(((c,s,float(np.median([q['t'] for d,q in x['cells'] if near(c,d)]))) for c,s in x['cells'] if s['n']>=60),key=lambda z:z[2]); fr[m].append(dict(tf=x['tf'],cfg=c,choose=s,score=sc,med_t=x['med_t'])); print('  FROZEN',x['tf'],c,{k:round(v,2) for k,v in s.items()})
    json.dump(fr,open('frozen.json','w')); pickle.dump(R,open('grid.pkl','wb')); print('sec',time.time()-t0)
