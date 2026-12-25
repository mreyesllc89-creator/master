# what price did after each signal, and after each 15-minute candle that closed in a zone (open market minutes only)
import sys,numpy as np,pandas as pd
S,tag,npz=sys.argv[1:4]
c=pd.read_csv(f'{S}/watch/{tag}/fgf_{tag}_closed.csv'); c['t']=pd.to_datetime(c.candle,format='%Y.%m.%d %H:%M').values.astype('datetime64[s]').astype('int64')+900
m=np.load(npz); ts=m['t'].astype('int64'); px=m['bc'].astype(float); op=m['bo'].astype(float)
def fut(t,mins):                       # price a number of open-market minutes after t; entry = first price at/after t
    i=np.searchsorted(ts,t); j=np.minimum(i+mins-1,len(ts)-1); return op[np.minimum(i,len(ts)-1)],px[j],(i+mins-1)<len(ts)
sig=c[c.new_signal.fillna(0)!=0]; side=sig.new_signal.values.astype(float); t=sig.t.values
print(tag,'signals',len(sig),'buy',int((side>0).sum()),'sell',int((side<0).sum()))
def boot(x,days,n=2000,seed=1):
    r=np.random.default_rng(seed); u,inv=np.unique(days,return_inverse=True); s=np.bincount(inv,x); k=np.bincount(inv); q=r.integers(0,len(u),(n,len(u))); v=s[q].sum(1)/k[q].sum(1); return np.percentile(v,[2.5,97.5])
for h,n in ((1,60),(4,240),(23,1380)):
    e,p,ok=fut(t,n); d=side*(p-e)/e*1e4; d=d[ok]; w=(d>0); lo,hi=boot(w.astype(float),(t[ok]//86400)); a,b=boot(d,(t[ok]//86400))
    print(f'  {h:>2} market hours after a signal: price further in its direction {100*w.mean():.1f} % (95 % range {100*lo:.0f}-{100*hi:.0f}), average move {d.mean():+.1f} hundredths of a % ({a:+.1f} to {b:+.1f}), n={len(d)}')
z=c[c.zone.isin([1,-1])]; zs=z.zone.values.astype(float); zt=z.t.values
for h,n in ((1,60),(4,240)):
    e,p,ok=fut(zt,n); d=(zs*(p-e)/e*1e4)[ok]; w=d>0; lo,hi=boot(w.astype(float),(zt[ok]//86400)); print(f'  {h:>2} market hours after a 15-minute close in a zone: in the zone\'s direction {100*w.mean():.1f} % ({100*lo:.0f}-{100*hi:.0f}), n={len(d)}')
conf=c[(c.confirmed==1)&c.zone.isin([1,-1])]; zs=conf.zone.values.astype(float); zt=conf.t.values
e,p,ok=fut(zt,240); d=(zs*(p-e)/e*1e4)[ok]; w=d>0; lo,hi=boot(w.astype(float),(zt[ok]//86400)); print(f'   4 market hours after a 15-minute close with the signal confirmed: {100*w.mean():.1f} % ({100*lo:.0f}-{100*hi:.0f}), n={len(d)}')
