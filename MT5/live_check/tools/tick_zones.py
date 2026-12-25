# Own calculation of level, band and zone (not the indicator's code): 1H candles from 1-minute data, ATR Wilder 14, level from the signal list; then every real price of 14-23 December.
import sys,numpy as np,pandas as pd
S=sys.argv[1]; m=np.load(f'{S}/data/xau_m1_2026.npz'); r2=lambda x:np.round(np.round(x/0.01)*0.01,2)
df=pd.DataFrame({'o':r2(m['bo']),'h':r2(m['bh']),'l':r2(m['bl']),'c':r2(m['bc'])},index=pd.to_datetime(m['t'],unit='s'))
def bars(rule): return df.resample(rule).agg({'o':'first','h':'max','l':'min','c':'last'}).dropna()
h1=bars('1h'); pc=h1.c.shift(); tr=np.maximum(h1.h-h1.l,np.maximum((h1.h-pc).abs(),(h1.l-pc).abs())); tr.iloc[0]=h1.h.iloc[0]-h1.l.iloc[0]
def wilder(x,n):
    a=np.full(len(x),np.nan); a[n-1]=np.mean(x[:n])
    for i in range(n,len(x)): a[i]=(a[i-1]*(n-1)+x[i])/n
    return a
atr=pd.Series(wilder(tr.values,14),h1.index)
def rsi(c,n):
    d=np.diff(c.values); u=np.maximum(d,0); v=np.maximum(-d,0); au=np.full(len(c),np.nan); av=au.copy(); au[n]=u[:n].mean(); av[n]=v[:n].mean()
    for i in range(n+1,len(c)): au[i]=(au[i-1]*(n-1)+u[i-1])/n; av[i]=(av[i-1]*(n-1)+v[i-1])/n
    with np.errstate(divide='ignore',invalid='ignore'): x=np.where(av==0,100.0,np.where(au==0,0.0,100-100/(1+au/av)))
    return pd.Series(np.where(np.isnan(au),np.nan,x),c.index)
def tdi(rule): b=bars(rule); f=rsi(b.c,14).rolling(2).mean(); return np.sign(f.diff())
d1,d2,d4=tdi('1h'),tdi('2h'),tdi('4h')
def closed(d,rule,t):                       # direction of the last candle of a higher timeframe closed at time t
    end=d.index+pd.Timedelta(rule); i=np.searchsorted(end.values,t.values,'right')-1; return np.where(i>=0,d.values[np.maximum(i,0)],np.nan)
close=h1.index+pd.Timedelta('1h'); a1=d1.values; a2=closed(d2,'2h',h1.index); a4=closed(d4,'4h',h1.index)
mv=(h1.c-h1.c.shift()).values; k=np.vstack([a1,a2,a4]); buy=(mv>=0.5*atr.values)&(a1>0)&((k>0).sum(0)>=2); sell=(-mv>=0.5*atr.values)&(a1<0)&((k<0).sum(0)>=2)
side=np.where(buy,1,np.where(sell,-1,0)); sig=pd.DataFrame({'side':side,'c':h1.c.values,'atr':atr.values},index=close); sig=sig[sig.side!=0]
tick=0.01; off=sig.side*(0.25*sig.atr+25*tick/2); sig['level']=sig.c+off
sig['up']=np.ceil((sig.level+0.25*sig.atr)/tick-1e-9)*tick; sig['dn']=np.floor((sig.level-0.25*sig.atr)/tick+1e-9)*tick
# compare with what MetaTrader's indicator marked
c=pd.read_csv(f'{S}/watch/w26m15/fgf_w26m15_closed.csv'); c['t']=pd.to_datetime(c.candle,format='%Y.%m.%d %H:%M')+pd.Timedelta('15min'); mt=c[c.new_signal.fillna(0)!=0].set_index('t')
own=sig[(sig.index>=mt.index[0])&(sig.index<=mt.index[-1])]; j=mt[['new_signal','level']].join(own[['side','level']],rsuffix='_own',how='outer')
print('signals: MetaTrader',len(mt),'own calculation',len(own),'| same time and side',int((j.new_signal==j.side).sum()),'| largest level difference',round(float((j.level-j.level_own).abs().max()),4))
if (j.new_signal!=j.side).any(): print(j[j.new_signal!=j.side].head())
lv=own.reindex(own.index.union(c.t)).ffill().reindex(c.t); q=df.c.reindex(df.index.union(c.t-pd.Timedelta('1min'))).ffill().reindex(c.t-pd.Timedelta('1min')).values
z=np.where(q>lv.up.values+tick/2,1,np.where(q<lv.dn.values-tick/2,-1,0)); ok=~np.isnan(lv.level.values); print('closed 15-minute candles compared',int(ok.sum()),'zone different',int((z[ok]!=c.zone.values[ok]).sum()))
# every real price
tdt=np.dtype([('time','<i8'),('bid','<f8'),('ask','<f8'),('last','<f8'),('volume','<u8'),('time_msc','<i8'),('flags','<u4'),('volume_real','<f8')]); t=np.fromfile(f'{S}/data/fgf_xau_ticks_live2.bin',tdt); t=t[t['time']<int(pd.Timestamp('2026-12-24').timestamp())]
st=own.index.values.astype('datetime64[s]').astype('int64'); i=np.searchsorted(st,t['time'],'right')-1; b=t['bid']; up=own.up.values[i]; dn=own.dn.values[i]
zt=np.where(b>up+tick/2,1,np.where(b<dn-tick/2,-1,0)); ch=np.flatnonzero(np.diff(zt)!=0)+1; days=len(np.unique(t['time']//86400)); print('real prices',len(t),'days',days,'| zone changes',len(ch),'=',round(len(ch)/days),'a day')
w=pd.read_csv(f'{S}/watch/w26m15/fgf_w26m15_live.csv'); w['t']=pd.to_datetime(w.time,format='%Y.%m.%d %H:%M:%S'); w=w[(w.t>='2026-12-14')&(w.t<'2026-12-24')]; print('same days with four prices a minute:',int(w.zone.ne(w.zone.shift()).sum()-1),'=',round((w.zone.ne(w.zone.shift()).sum()-1)/days),'a day')
m15=t['time']//900; first=np.r_[True,np.diff(m15)!=0]; idx=np.flatnonzero(first); ends=np.r_[idx[1:],len(t)]; app=gone=0
for x,y in zip(idx,ends):
    s=zt[x:y]; f=s[-1]
    for v in (1,-1):
        if s[0]!=v and (s==v).any(): app+=1; gone+=f!=v
print(f'zones that appeared inside a 15-minute candle {app}, gone at its close {gone} = {100*gone/app:.0f} %')
dur=np.diff(np.r_[t["time_msc"][np.r_[0,ch]],t["time_msc"][-1]])/1000; on=zt[np.r_[0,ch]]!=0; print(f'BUY/SELL ZONE stretches {on.sum()}, shorter than 60 s {100*(dur[on]<60).mean():.0f} %, median {np.median(dur[on]):.0f} s')
