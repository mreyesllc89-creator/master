# what the box shows right after a signal, and whether / when the signal gets confirmed before the next one
import sys,numpy as np,pandas as pd
S=sys.argv[1]
for tag,npz in (('w24m15','xau_m1_2024'),('w26m15','xau_m1_2026'),('w26m15off','xau_m1_2026')):
    c=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_closed.csv'); s=c[c.new_signal.fillna(0)!=0]
    v=(s.zone*s.new_signal).value_counts(); n=len(s)
    print(f'{tag}: {n} signals; zone on the signal candle at its close: opposite side {v.get(-1.0,0)}, no trade {v.get(0.0,0)}, signal side {v.get(1.0,0)}')
    a=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_live.csv'); a['t']=pd.to_datetime(a.time,format='%Y.%m.%d %H:%M:%S'); m=np.load(f'{S}/data/{npz}.npz')['t'].astype('int64')
    t=pd.to_datetime(s.candle,format='%Y.%m.%d %H:%M')+pd.Timedelta('15min'); st=t.values.astype('datetime64[s]').astype('int64'); nx=np.append(st[1:],m[-1]+60)
    at=a.t.values.astype('datetime64[s]').astype('int64'); cf=a.confirmed.fillna(0).values==1; ct=at[cf]
    i=np.searchsorted(ct,st); first=np.where(i<len(ct),ct[np.minimum(i,len(ct)-1)],1<<60); ok=first<nx; w=(np.searchsorted(m,first[ok])-np.searchsorted(m,st[ok])); gap=np.searchsorted(m,nx)-np.searchsorted(m,st)
    print(f'   confirmed at some moment before the next signal: {ok.sum()} = {100*ok.mean():.0f} %; open-market wait: median {np.median(w):.0f} min, quarter within {np.percentile(w,25):.0f} min, quarter longer than {np.percentile(w,75):.0f} min')
    # closed 15-minute candles only
    cc=c.copy(); cc['id']=(cc.new_signal.fillna(0)!=0).cumsum(); g=cc[cc.id>0].groupby('id').confirmed.max(); print(f'   confirmed on a closed 15-minute candle before the next signal: {int((g==1).sum())} = {100*(g==1).mean():.0f} %')
