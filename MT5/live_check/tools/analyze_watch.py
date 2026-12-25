# what somebody watching the chart would have seen in 2026, from the log of every change of the indicator's live answer
import sys,numpy as np,pandas as pd
S=sys.argv[1]; tag=sys.argv[2]; Y24='24' in tag   # usage: analyze_watch.py <folder with watch/ and data/> <recording, e.g. w24m15 or w26m15>
a=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_live.csv'); a['t']=pd.to_datetime(a.time,format='%Y.%m.%d %H:%M:%S')
m=np.load(f"{S}/data/xau_m1_{'2024' if Y24 else '2026'}.npz"); mt=pd.to_datetime(m['t'],unit='s')
end=pd.Timestamp('2025-01-01 00:00' if Y24 else '2026-12-24 02:00'); start=a.t.iloc[0]
# open market minutes between two moments (nights and weekends do not count)
ts=mt.values.astype('datetime64[s]').astype('int64'); tt=a.t.values.astype('datetime64[s]').astype('int64')
def openmin(x,y): return np.searchsorted(ts,y)-np.searchsorted(ts,x)
a['mins']=[0]*len(a); nxt=np.append(tt[1:],int(end.timestamp())); a['mins']=openmin(tt,nxt)
a['zone']=a.zone.fillna(9).astype(int)
tot=a.mins.sum(); print('first answer',start,'| market minutes',tot)
print('share of time: BUY ZONE %.1f %%, SELL ZONE %.1f %%, NO TRADE %.1f %%'%tuple(100*a[a.zone==z].mins.sum()/tot for z in (1,-1,0)))
days=pd.Series(mt[(mt>=start)&(mt<end)].normalize().unique()); nd=len(days)
lev=a[a.level.ne(a.level.shift())]; print('new levels (signals):',len(lev)-1,'on',nd,'days =',round((len(lev)-1)/nd,1),'a day; minute of the hour:',lev.t.dt.minute.value_counts().head(3).to_dict())
g=lev.t.diff().dropna(); gm=openmin(lev.t.values[:-1].astype('datetime64[s]').astype('int64'),lev.t.values[1:].astype('datetime64[s]').astype('int64')); print('open hours between signals: median %.1f, 10%% shorter than %.1f, 10%% longer than %.1f'%tuple(np.percentile(gm,[50,10,90])/60))
z=a[a.zone.ne(a.zone.shift())].copy(); z['dur']=openmin(z.t.values.astype('datetime64[s]').astype('int64'),np.append(z.t.values[1:].astype('datetime64[s]').astype('int64'),int(end.timestamp())))
print('zone changes seen live:',len(z),'=',round(len(z)/nd,1),'a day')
for q,n in ((1,'BUY ZONE'),(-1,'SELL ZONE'),(0,'NO TRADE')):
    d=z[z.zone==q].dur; print(f'  {n}: {len(d)} stretches, median {d.median():.0f} min, shorter than 5 min {100*(d<5).mean():.0f} %, longer than 60 min {100*(d>60).mean():.0f} %')
# zone seen at some moment of a candle against the zone the closed candle keeps
zt=z.t.values.astype('datetime64[s]').astype('int64'); zv=z.zone.values
def at(x): return zv[np.searchsorted(zt,x,'right')-1]
for tf,sec in (('M5',300),('M15',900),('H1',3600),('H4',14400)):
    b=np.unique(ts[(ts>=zt[0])&(ts<int(end.timestamp()))]//sec)*sec; starts=0; gone=0; cand=0; changed=0
    for x in b:
        lo,hi=np.searchsorted(zt,x,'right')-1,np.searchsorted(zt,x+sec-1,'right')-1
        lo=max(lo,0); s=set(zv[lo:hi+1]); fin=zv[hi]; cand+=1; changed+=len(s)>1
        prev=zv[lo]
        for q in (1,-1):
            if q in zv[lo+1:hi+1] and prev!=q: starts+=1; gone+=fin!=q
    print(f'{tf}: {cand} candles, zone changed while the candle was open in {100*changed/cand:.0f} %; zones that appeared inside a candle {starts}, gone again at its close {gone} = {100*gone/max(1,starts):.0f} %')
z['day']=z.t.dt.date; d=z[z.t>=('2024-12-16' if Y24 else '2026-12-14')].groupby('day').zone.value_counts().unstack().fillna(0).astype(int); print(d)
