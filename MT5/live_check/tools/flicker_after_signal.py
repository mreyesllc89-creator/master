# when does the zone flicker? every real price 14-23 December, own zone calculation (checked: same signals and zones as MetaTrader)
import os,sys,numpy as np,pandas as pd
S=sys.argv[1]; src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'tick_zones.py')).read().split('dur=np.diff')[0]; exec(compile(src,'tick_zones','exec'))
tm=t['time_msc']; sm=st*1000; age=(tm-sm[i])/60000.0                       # minutes since the last signal
order=pd.DataFrame({'age':age,'chg':np.r_[0,(np.diff(zt)!=0).astype(int)],'sec':np.minimum(np.r_[0,np.diff(tm)],60000)/1000})
print(); print('minutes since the signal | share of the open time | share of the zone changes | changes per minute')
for a,b_ in ((0,5),(5,15),(15,60),(60,240),(240,1e9)):
    m=(order.age>=a)&(order.age<b_); print(f'{a:>4.0f}-{b_:<6.0f}  {100*order.sec[m].sum()/order.sec.sum():5.1f} %  {100*order.chg[m].sum()/order.chg.sum():5.1f} %  {order.chg[m].sum()/(order.sec[m].sum()/60):6.2f}')
# distance of the first price after a signal to the nearer edge, in dollars and in band widths
ts=own.index[(own.index>='2026-12-14')&(own.index<'2026-12-24')]; k=np.searchsorted(tm,(ts.values.astype('datetime64[ms]').astype('int64'))); ok=k<len(tm); s=own.loc[ts][ok]; p=t['bid'][k[ok]]
near=np.where(s.side>0,p-s.dn,p-s.up); print('signals',len(s),'| first price minus the nearer edge: median absolute',round(float(np.median(np.abs(near))),2),'USD; band is',round(float(np.median(s.up-s.dn)),2),'USD wide')
allc=own.copy(); e=np.where(allc.side>0,allc.dn-allc.c,allc.c-allc.up); print('all 2026 signals: edge is beyond the signal candle close by',round(e.min(),3),'to',round(e.max(),3),'USD (half the assumed 0.25 spread = 0.125)')
