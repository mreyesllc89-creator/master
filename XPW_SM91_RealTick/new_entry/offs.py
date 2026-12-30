from ideas import *
from check import wk
c=('impulse',2.,1,1.5,'2R')
for off in range(0,4):
    o=[]
    Ts=[];Rs=[]
    for a in('btc','eth'):
        t,x=load(a); x=np.ascontiguousarray(x); t=t+off*3600; B=ind(bars(t,x,14400)); B['sg']={}
        P0=[(ts('2017-08-17'),ts('2021-01-01')),(ts('2021-01-01'),ts('2024-01-01')),(ts('2024-01-01'),ts('2026-12-30'))]
        for (R,T,Z,H),n in zip(run(t,x,B,c,COST[a],P0),('17-20','21-23','24-26')): o.append(f"{a} {n} {st(R)['ret']:+.1f}% PF{st(R)['pf']:.2f}"); Ts.append(T);Rs.append(R)
    T=np.concatenate(Ts);R=np.concatenate(Rs); print('server time UTC+%d'%off,' | '.join(o),'| all: avgR %+.3f weekly t %.2f'%(R.mean(),wk(T,R)))
