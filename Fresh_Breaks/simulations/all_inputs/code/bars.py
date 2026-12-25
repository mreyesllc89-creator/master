import sys,glob,os,zipfile,io,numpy as np,pandas as pd
sys.path.insert(0,'/home/user/master/backtest_replicas');import build_bars as bb
m=sys.argv[1];D=f'ws_{m}/data';os.makedirs(D,exist_ok=True)
if m=='XAU':
    import pyarrow.csv
    P=[]
    for f in sorted(glob.glob('/home/user/touhid-hz/xauusd-tick-data-2026/**/*.gz',recursive=True)):
        d=pd.read_csv(f)
        if not P: print(d.head(2).to_string(),flush=True)
        c={x.lower():x for x in d.columns};t=pd.to_datetime(d[[c[k] for k in c if 'time' in k or 'date' in k][0]],utc=True,format='mixed')
        b=d[[c[k] for k in c if 'bid' in k and 'vol' not in k][0]].to_numpy();a=d[[c[k] for k in c if 'ask' in k and 'vol' not in k][0]].to_numpy()
        g=pd.DataFrame(dict(b=b,s=a-b,k=t.dt.floor('min'))).groupby('k');P.append(pd.DataFrame(dict(open=g.b.first(),high=g.b.max(),low=g.b.min(),close=g.b.last(),volume=g.b.size(),spread=g.s.median())))
    d=pd.concat(P);d=d.groupby(level=0).agg(dict(open='first',high='max',low='min',close='last',volume='sum',spread='median'));print('median spread',d.spread.median(),'price',d.close.median())
    d=d.drop(columns='spread')
else:
    P=[]
    for f in sorted(glob.glob(f'raw/{m}USDT-1m-*.zip')):
        z=zipfile.ZipFile(f);x=pd.read_csv(io.BytesIO(z.read(z.namelist()[0])),header=None,usecols=range(6),dtype=str)
        if not x.iloc[0,0].isdigit(): x=x.iloc[1:]
        P.append(x.astype(float))
    d=pd.concat(P);d.columns=['t','open','high','low','close','volume'];t=d.t.astype('int64');t=np.where(t>10**14,t//10**6,t//1000)
    d=d.assign(t=t).drop_duplicates('t').sort_values('t');d.index=pd.to_datetime(d.pop('t'),unit='s',utc=True)
d.index.name=None
r=(bb.build_xau if m=='XAU' else bb.build_btc)(d)
S='XAU' if m=='XAU' else 'BTC'
m1=r['1'];v=pd.Series(d.volume.to_numpy(float),index=bb.epoch_s(d.index)).reindex(m1.t_open.to_numpy()).to_numpy();cum=np.r_[0,np.cumsum(v)];t1=m1.t_open.to_numpy()
if m!='XAU':
    g=np.diff(t1);print(m,'gaps',(g!=60).sum(),'max gap min',g.max()/60)
for k,b in r.items():
    b.to_parquet(f'{D}/{S}_{k}.parquet')
    if k not in 'DWM': pd.DataFrame(dict(volume=cum[np.searchsorted(t1,b.t_close)]-cum[np.searchsorted(t1,b.t_open)])).to_parquet(f'{D}/{S}_{k}_vol.parquet')
print(m,d.index[0],d.index[-1],len(d),{k:len(b) for k,b in r.items()})
