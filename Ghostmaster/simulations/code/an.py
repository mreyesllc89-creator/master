import pandas as pd,numpy as np,glob,json
from multiprocessing import Pool
T=lambda s:int(np.datetime64(s,'s').astype(int))
def stat(g,a,b):
    r=g.r.to_numpy();n=len(r);o=dict(n=n)
    if not n: return o
    w=r[r>0].sum();l=-r[r<0].sum();yr=(b-a)/31557600;mid=(a+b)//2
    o.update(net=r.sum(),peryear=r.sum()/yr,avg=r.mean(),win=(r>0).mean()*100,pf=w/l if l else np.nan,h1=g.r[g.time<mid].sum(),h2=g.r[g.time>=mid].sum())
    cs=np.cumsum(g.sort_values('time').r.to_numpy());o['dd']=(np.maximum.accumulate(np.maximum(cs,0))-cs).max()
    if n>=20:
        nw=(b-a)//604800;w_=np.clip((g.time.to_numpy()-a)//604800,0,nw-1);W=np.bincount(w_,weights=r,minlength=nw)
        rg=np.random.default_rng(7);f=W[rg.integers(0,nw,(10000,52))].sum(1);o.update(pwin=(f>0).mean()*100,med=np.median(f),lo=np.percentile(f,5),hi=np.percentile(f,95))
    return o
def one(f):
    i=json.load(open(f));d=pd.read_parquet(f[:-5]+'.parquet');mk,st,tf=i['mk'],i['st'],i['tf']
    a,b=(T('2026-03-02'),T('2026-12-01')) if mk=='XAU' else (T('2024-07-15') if st=='amvi' else T('2024-01-01'),T('2026-11-30'))
    row=dict(mk=mk,st=st,preset=i['preset'],tf=tf,weeks=(b-a)//604800)
    for m in('gm','off','old'):
        if m=='off' and st in('amvi','fgds'): continue
        for k,v in stat(d[d['mode']==m],a,b).items(): row[f'{m}_{k}']=v
    p=np.array(i['placebo'],float);g=row
    if g.get('gm_n',0)>=20:
        pa=p[:,1]/np.maximum(p[:,0],1);row.update(p_total=(1+(p[:,1]>=g['gm_net']-1e-9).sum())/(len(p)+1),p_avg=(1+(pa>=g['gm_avg']-1e-9).sum())/(len(p)+1),pl_avg=np.median(pa),pl_n=np.median(p[:,0]),pl_net=np.median(p[:,1]))
    return row
if __name__=='__main__':
    with Pool(2) as q: D=pd.DataFrame(q.map(one,sorted(glob.glob('res/*.json'))))
    D.to_csv('summary.csv',index=False);M=D[D.preset==''];print(len(D),'cells')
    e=D[D.gm_n>=20];f=lambda x:f'{x:.1f}'
    print('with >=20 trades',len(e),'| net>0: gm',(e.gm_net>0).sum(),'| median pwin gm',f(e.gm_pwin.median()),'| pwin>=90',(e.gm_pwin>=90).sum(),'| p_avg<.05',(e.p_avg<.05).sum(),'p_total<.05',(e.p_total<.05).sum(),'mean p_avg',f(100*e.p_avg.mean()))
    c=e[(e.off_n>=20)&(e.old_n>=20)];print('vs off/old common',len(c),'median pwin',{m:f(c[m+'_pwin'].median()) for m in('gm','off','old')},'net>0',{m:int((c[m+'_net']>0).sum()) for m in('gm','off','old')},'avg/trade better than off',(c.gm_avg>c.off_avg).sum(),'than old',(c.gm_avg>c.old_avg).sum(),'median avg',{m:round(c[m+'_avg'].median(),3) for m in('gm','off','old')})
    for k in('mk','st','tf'): print(e.groupby(k).agg(n=('gm_net','size'),pos=('gm_net',lambda x:(x>0).sum()),pwin=('gm_pwin','median'),off=('off_pwin','median'),old=('old_pwin','median'),p05=('p_avg',lambda x:(x<.05).sum()),pav=('p_avg','mean')).round(2).to_string())
    print(e[(e.gm_net>0)|(e.p_avg<.05)].sort_values('gm_pwin',ascending=False)[['mk','st','tf','preset','gm_n','gm_net','gm_avg','gm_pf','gm_h1','gm_h2','gm_dd','gm_pwin','gm_lo','off_pwin','old_pwin','p_avg','p_total']].round(2).head(60).to_string())
