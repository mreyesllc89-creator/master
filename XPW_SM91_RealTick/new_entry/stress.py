from ideas import *
from check import wk,bs,PE
import ideas,itertools
C={}
V=[('4h',('impulse',2.,1,1.5,'2R')),('1h',('impulse',2.,0,1.5,'trail3'))]
def pooled(tf,c,sm=1,fin=None,late=0,assets=('btc','eth')):
    Ts=[];Rs=[];yr={}
    for a in assets:
        t,x,B=bs(C,a,tf); co=COST[a]
        if late:
            B=dict(B); B['sg']=dict(B['sg']); k=(a,tf,late)
            if k not in C: # every candle's first `late` minutes moved to the previous candle: acting late
                b=np.minimum(B['bs'][:-1]+late,B['bs'][1:]-1); C[k]=np.r_[b,B['bs'][-1]]
            B['bs']=C[k]
        per=[(ts('2017-08-17'),ts('2021-01-01')),(ts('2024-01-01'),ts('2026-12-30'))] if a=='btc' else [(ts('2017-08-17'),ts('2026-12-30'))]
        for R,T,Z,H in run(t,x,B,c,(co[0]*sm,co[1] if fin is None else fin),per): Ts.append(T);Rs.append(R)
    T=np.concatenate(Ts);R=np.concatenate(Rs); return T,R
for tf,c in V:
    print('\n',tf,c)
    for n,kw in(('base',{}),('spread x2',dict(sm=2)),('spread x3',dict(sm=3)),('1 min late',dict(late=1)),('5 min late',dict(late=5)),('financing 20%',dict(fin=.2)),('financing 30%',dict(fin=.3)),('x2, 1 min late, 20%',dict(sm=2,late=1,fin=.2))):
        T,R=pooled(tf,c,**kw); print(f'  {n:22s} n {len(R)} avgR {R.mean():+.3f} PF {st(R)["pf"]:.2f} weekly t {wk(T,R):.2f}')
    T,R=pooled(tf,c); o=np.sort(R); print('  without best 1%% of trades: avgR %+.3f'%o[:-max(1,len(o)//100)].mean(),'| win rate %.0f%%'%(100*(R>0).mean()),'| worst losing run',max(len(list(g)) for k,g in itertools.groupby(R[np.argsort(T)]<0) if k))
    for a in('btc','eth'):
        t,x,B=bs(C,a,tf); print('  ',a,'by year %R:',' '.join(f"{y}:{st(run(t,x,B,c,COST[a],[(ts(f'{y}-01-01'),ts(f'{y+1}-01-01'))])[0][0])['ret']:+.1f}" for y in range(2018,2027)), '| 2017-26 dd %.1f%%'%st(run(t,x,B,c,COST[a],[(ts('2017-08-17'),ts('2026-12-30'))])[0][0])['dd'])
print('\nWhole family, all settings, unseen checks (BTC 2017-20 + ETH): share profitable, median t')
for tf in('15m','30m','1h','2h','4h','8h'):
    q=[]
    for c in configs(tf):
        if c[0]!='impulse': continue
        Rs=[]
        for a,p in(('btc',('2017-08-17','2021-01-01')),('eth',('2017-08-17','2026-12-30'))): t,x,B=bs(C,a,tf); Rs.append(run(t,x,B,c,COST[a],[(ts(p[0]),ts(p[1]))])[0][0])
        q.append(st(np.concatenate(Rs)))
    print('  ',tf,'%.0f%%'%(100*np.mean([s['ret']>0 for s in q])),'t %.2f'%np.median([s['t'] for s in q]),'PF %.2f'%np.median([s['pf'] for s in q]))
