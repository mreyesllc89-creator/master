from eng import *
D=load5();M=Mk(D,30)
B=dict(sl=1.5,tpR=5,off=1.5,part=.3)
def show(n,k,M=M):
    T=M.run(**k);s=stats(T);p=T[:,3];w=pd.Series(p,index=pd.to_datetime(T[:,1],unit='s')).resample('W').sum();x=w.to_numpy();rng=np.random.default_rng(1);bs=x[rng.integers(len(x),size=(20000,len(x)))].sum(1)
    print(f"{n:32s} n {s['n']} net10oz {10*s['net']:.0f} PF {s['pf']:.2f} win {s['win']:.0f} DD10 {10*s['dd']:.0f} halves {[round(10*s[f'net{i}']) for i in range(4)]} pf3 {s['pf3']:.2f} t {x.mean()/x.std(ddof=1)*len(x)**.5:.2f} P(loss) {(bs<0).mean():.2f} L/S {10*s['long']:.0f}/{10*s['short']:.0f}")
    return T
T=show('30m pick',B)
print('exit kinds 1tp 2sl 3reverse 4time 5trail 6be',{int(k):(int((T[:,5]==k).sum()),round(10*T[T[:,5]==k,3].sum())) for k in np.unique(T[:,5])})
m=pd.Series(T[:,3]*10,index=pd.to_datetime(T[:,1],unit='s')).resample('MS').sum();print('months + ',(m>0).sum(),'/',len(m),m.round().astype(int).tolist())
print('top5 trades share',10*np.sort(T[:,3])[-5:].sum())
show('cost x2',{**B,'comm':.26,'slip':.10}); show('cost x3',{**B,'comm':.39,'slip':.15})
show('no partial',{**B,'part':0.}); show('GM4H zone',{**B,'F':240}); show('GM1H zone',{**B,'F':60}); show('burst .3',{**B,'burst':.3});show('burst .75',{**B,'burst':.75});show('dist .1',{**B,'dist':.1});show('dist .5',{**B,'dist':.5})
show('no BE',{**B,'beon':False});show('trail 4',{**B,'off':4.});show('no reverse',{**B,'rev':False});show('valid 1',{**B,'valid':1});show('sl1',{**B,'sl':1.});show('sl2',{**B,'sl':2.});show('sl2 tp3',{**B,'sl':2.,'tpR':3})
show('defaults 30m',dict(unit='PIPS',sl=15,tpR=3,off=160))
for t in(5,15,60):
    m_=Mk(D,t);show(f'pick on {t}m',B,m_);show(f'defaults {t}m',dict(unit='PIPS',sl=15,tpR=3,off=160),m_)
# candle grid shifted by 10 min: same rule, different candles
for sh in (5,10,15,20,25):
    D2={**D,'ss':D['ss']+sh*60}; D2['ss']=np.where(D['t']<D2['ss'],D['ss']-(30-sh)*60,D2['ss']); show(f'candles shifted {sh}m',B,Mk(D2,30))
