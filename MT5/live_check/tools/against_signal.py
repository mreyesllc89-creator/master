# zone against or with the last signal; candle before a signal: last live zone against the zone kept in the chart; signals marked on the 4-hour chart. usage: against_signal.py <folder with watch/ and data/>
import sys,numpy as np,pandas as pd
S=sys.argv[1]
def live(tag):
    a=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_live.csv'); a['t']=pd.to_datetime(a.time,format='%Y.%m.%d %H:%M:%S'); return a
def closed(tag,per):
    c=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_closed.csv'); c['open']=pd.to_datetime(c.candle,format='%Y.%m.%d %H:%M'); c['t']=c.open+pd.Timedelta(per); return c
for tag,year in (('w24m15','2024'),('w26m15','2026')):
    a=live(tag); c=closed(tag,'15min'); m=pd.to_datetime(np.load(f'{S}/data/xau_m1_{year}.npz')['t'],unit='s'); s=c[c.new_signal.fillna(0)!=0]
    m=m[(m>=s.t.iloc[0])&(m<a.t.iloc[-1])]; z=a.set_index('t').zone; z=z[~z.index.duplicated(keep='last')]; zone=z.values[np.searchsorted(z.index.values,m.values+np.timedelta64(59,'s'),'right')-1]; side=s.new_signal.values[np.searchsorted(s.t.values,m.values,'right')-1]
    print(f'{year}: market time with the zone on the side of the last signal {100*np.mean(zone*side>0):.0f} %, against it {100*np.mean(zone*side<0):.0f} %, NO TRADE {100*np.mean(zone==0):.0f} %')
    p=np.searchsorted(z.index.values,s.t.values,'left')-1; last=z.values[p]; diff=last!=s.zone.values; print(f'   candle just before a signal: last live zone differs from the zone kept in the chart in {diff.sum()} of {len(s)}; live it was on the side of the coming signal in {100*np.mean(last*s.new_signal.values>0):.0f} %')
    f=np.searchsorted(z.index.values,s.t.values,'left'); f=np.minimum(f,len(z)-1); after=z.values[np.searchsorted(z.index.values,(s.t+pd.Timedelta('1s')).values,'right')-1]; print(f'   with the first price after the signal the zone is on the opposite side in {100*np.mean(after*s.new_signal.values<0):.0f} %')
    o=c[c.new_signal.fillna(0)==0]; q=np.searchsorted(z.index.values,o.t.values,'left')-1; ok=q>=0; print(f'   all other closed candles: kept zone differs from the last live zone in {int((z.values[q[ok]]!=o.zone.values[ok]).sum())} of {int(ok.sum())}')
h=closed('w26h4','4h'); n=int((h.new_signal.fillna(0)!=0).sum()); print('4-hour chart 2026: signals marked',n,'of',int((closed('w26m15','15min').new_signal.fillna(0)!=0).sum()))
