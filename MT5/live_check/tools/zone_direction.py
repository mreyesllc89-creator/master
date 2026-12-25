# do the zones say where the price goes next? usage: zone_direction.py <folder with watch/ and data/> <recording, e.g. w24m15 or w26m15>
import sys,numpy as np,pandas as pd
S,tag=sys.argv[1:3]; Y24='24' in tag; a=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_live.csv'); a['t']=pd.to_datetime(a.time,format='%Y.%m.%d %H:%M:%S')
m=np.load(f"{S}/data/xau_m1_{'2024' if Y24 else '2026'}.npz"); ts=m['t'].astype('int64'); c=m['bc'].astype(float)
zt=a.t.values.astype('datetime64[s]').astype('int64'); zv=a.zone.fillna(9).astype(int).values
end=int(pd.Timestamp('2025-01-01' if Y24 else '2026-12-24 02:00').timestamp()); b=np.unique(ts[(ts>=zt[0])&(ts<end)]//900)*900
i=np.searchsorted(ts,b+900)-1                      # last minute of every 15-minute candle
z=zv[np.searchsorted(zt,b+899,'right')-1]          # the zone shown at that moment
for n,h in (('15 minutes',15),('1 hour',60),('4 hours',240),('23 hours',1380)):
    k=(i+h<len(c))&np.isin(z,(1,-1)); mv=(c[np.minimum(i+h,len(c)-1)]-c[i]); s=np.sign(mv)*z; up=100*(mv[k]>0).sum()/(mv[k]!=0).sum()
    print(f'{tag}, {n} (open market) later: price further in the direction of the zone in {100*(s[k]>0).sum()/(s[k]!=0).sum():.1f} % of {k.sum()} candles in a BUY or SELL ZONE; price higher in {up:.1f} %')
