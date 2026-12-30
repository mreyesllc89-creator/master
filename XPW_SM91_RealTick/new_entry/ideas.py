import numpy as np,pandas as pd,ctypes,itertools
L=ctypes.CDLL('./sim.so'); P=lambda a:a.ctypes.data_as(ctypes.c_void_p); D=ctypes.c_double; LG=ctypes.c_long
TFS={'15m':900,'30m':1800,'1h':3600,'2h':7200,'4h':14400,'8h':28800,'1D':86400}
COST={'btc':(3e-4,.10),'eth':(8e-4,.10),'xau':(.5e-4,.06),'xag':(5e-4,.06)}
ts=lambda s:int(pd.Timestamp(s,tz='UTC').timestamp())
def load(n): z=np.load(f'd/{n}.npz'); return z['t'],z['x']
def bars(t,x,tf):
    b=t//tf; s=np.flatnonzero(np.r_[True,b[1:]!=b[:-1]]); e=np.r_[s[1:],len(t)]
    return dict(tf=tf,bs=np.r_[s,len(t)].astype('int64'),t=b[s]*tf,o=x[s,0],h=np.maximum.reduceat(x[:,1],s),l=np.minimum.reduceat(x[:,2],s),c=x[e-1,3])
S=pd.Series
def ind(B):
    c,h,l=S(B['c']),S(B['h']),S(B['l']); pc=c.shift(1); tr=np.maximum(h,pc)-np.minimum(l,pc); B['atr']=np.nan_to_num(tr.ewm(alpha=1/14,adjust=False,min_periods=50).mean().values)
    B['sma']=c.rolling(200).mean().values; B['m20']=c.rolling(20).mean().values; B['s20']=c.rolling(20).std(ddof=0).values; return B
ev=lambda a:a&~np.r_[False,a[:-1]]
PAR={'donch':[10,20,50,100],'mom':[10,20,50,100],'squeeze':[(50,2.),(100,2.),(50,1.5),(100,1.5)],'pull':[5,10,20],'fade':[2.,2.5,3.],'sweep':[10,20,50],'impulse':[1.5,2.,3.],'nr7':[4,7],
     'orb':[(z,m) for z in('Europe/London','America/New_York','UTC') for m in(30,60)]}
def signal(B,idea,p):
    c,h,l,o=B['c'],B['h'],B['l'],B['o']; n=len(c); xl=np.zeros(n,bool); xs=xl; 
    hh=lambda N:S(h).rolling(N).max().shift(1).values; ll=lambda N:S(l).rolling(N).min().shift(1).values
    if idea=='donch': u,d=ev(c>hh(p)),ev(c<ll(p))
    elif idea=='mom': r=c-S(c).shift(p).values; u,d=ev(r>0),ev(r<0)
    elif idea=='squeeze':
        w=B['s20']/B['m20']; q=S(w).rolling(p[0]).quantile(.25).values; q=S(w<q).shift(1).rolling(5).max().values>0; u,d=ev(c>B['m20']+p[1]*B['s20'])&q,ev(c<B['m20']-p[1]*B['s20'])&q
    elif idea=='pull':
        g=S(c).diff(); a=g.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); b=(-g.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); r=(100*a/(a+b)).values; u,d=ev((r<p)&(c>B['sma'])),ev((r>100-p)&(c<B['sma']))
    elif idea=='fade': u,d=ev(c<B['m20']-p*B['s20']),ev(c>B['m20']+p*B['s20']); xl,xs=c>=B['m20'],c<=B['m20']
    elif idea=='sweep': u,d=(l<ll(p))&(c>ll(p)),(h>hh(p))&(c<hh(p)); u,d=u&~d,d&~u
    elif idea=='impulse': pa=np.r_[0,B['atr'][:-1]]; u,d=((c-o)>p*pa)&(pa>0),((o-c)>p*pa)&(pa>0)
    elif idea=='nr7':
        rg=S(h-l); nr=(rg<=rg.rolling(p).min()).values; u=np.zeros(n,bool); d=u.copy(); alive=np.ones(n,bool)
        for k in(1,2,3): # within 3 candles, first break only
            H=S(h).shift(k).values; Lw=S(l).shift(k).values; N=S(nr).shift(k,fill_value=False).values
            ok=N.copy()
            for q in range(1,k): cc=S(c).shift(q).values; ok&=(cc<=H)&(cc>=Lw)
            u|=ok&(c>H); d|=ok&(c<Lw)
        u,d=u&~d,d&~u
    elif idea=='orb':
        z,m=p; lt=pd.to_datetime(B['t'],unit='s',utc=True).tz_convert(z); so={'Europe/London':480,'America/New_York':570,'UTC':0}[z]
        mi=lt.hour.values*60+lt.minute.values-so; day=lt.normalize().asi8; tfm=B['tf']//60; inr=(mi>=0)&(mi<m); act=(mi>=m)&(mi<480)
        g=S(day); H=S(np.where(inr,h,np.nan)).groupby(g).transform('max').values; Lw=S(np.where(inr,l,np.nan)).groupby(g).transform('min').values  # range is complete before act starts
        a=act&(c>H); b=act&(c<Lw); fa=S(a).groupby(g).cumsum().values; fb=S(b).groupby(g).cumsum().values; u,d=a&(fa==1),b&(fb==1); xl=xs=(mi+tfm>=480)|(mi<0)
        end=mi+tfm>=480; u,d=u&~end,d&~end
    return u,d,xl,xs
EX={'2R':(2.,0.),'trail3':(0.,3.),'none':(0.,0.)}
def configs(tf):
    for idea,ps in PAR.items():
        if idea=='orb' and tf not in('15m','30m'): continue
        for p in ps:
            for f in((1,) if idea=='pull' else (0,1)):
                for sl in(1.5,3.):
                    for e in EX: yield (idea,p,f,sl,e)
def run(t,x,B,cfg,cost,periods,flip=1):
    idea,p,f,sl,e=cfg; u,d,xl,xs=B['sg'].get((idea,p)) or signal(B,idea,p); B['sg'][(idea,p)]=(u,d,xl,xs)
    if f: u,d=u&(B['c']>B['sma']),d&(B['c']<B['sma'])
    s=np.ascontiguousarray(u.astype('i1')-d.astype('i1')); a,b=np.ascontiguousarray(np.asarray(xl).astype('i1')),np.ascontiguousarray(np.asarray(xs).astype('i1')); n=len(s); out=[]
    for t0,t1 in periods:
        R=np.empty(n);T=np.empty(n,'int64');Z=np.empty(n,'i1');H=np.empty(n); tp,tr=EX[e]
        k=L.sim(P(t),P(x),P(B["bs"]),n,P(s),P(a),P(b),P(B['atr']),D(sl),D(tp),D(tr),D(cost[0]),D(1e-4),D(cost[1]),D(.15),LG(t0),LG(t1),P(R),P(T),P(Z),P(H)); out.append((R[:k].copy(),T[:k].copy(),Z[:k].copy(),H[:k].copy()))
    return out
def st(R):
    n=len(R)
    if n<2: return dict(n=n,ret=0.,pf=0.,t=0.,avg=0.,dd=0.)
    eq=np.cumsum(np.log1p(R*.0025)); g=R[R>0].sum(); q=-R[R<0].sum(); return dict(n=n,ret=100*np.expm1(eq[-1]),pf=float(g/q) if q>0 else 9.99,t=float(R.mean()/R.std(ddof=1)*n**.5),avg=float(R.mean()),dd=100*float(-np.expm1((eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min())))
