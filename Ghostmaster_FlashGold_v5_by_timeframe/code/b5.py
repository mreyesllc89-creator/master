import sys,glob,numpy as np,pandas as pd,os
from multiprocessing import Pool
out=sys.argv[1]
def f(p):
    d=pd.read_csv(p,usecols=['timestamp','ask','bid'])
    t=pd.to_datetime(d.timestamp,format='ISO8601').to_numpy('datetime64[ms]').astype('int64')
    a=d.ask.to_numpy();b=d.bid.to_numpy();m=(a+b)/2;k=t//5000*5
    g=pd.DataFrame(dict(k=k,m=m,s=a-b)).groupby('k')
    r=pd.DataFrame(dict(o=g.m.first(),h=g.m.max(),l=g.m.min(),c=g.m.last(),s=g.s.median(),n=g.m.size()))
    r.to_parquet(out+'/'+os.path.basename(p)[:-7]+'.pq'); return (os.path.basename(p),len(d),len(r),str(d.timestamp.iloc[0])[:16],str(d.timestamp.iloc[-1])[:16],round(r.c.iloc[-1],1),round(r.s.median(),3),bool((np.diff(t)<0).any()))
if __name__=='__main__':
    with Pool(4) as p:
        for r in p.imap(f,sorted(glob.glob('/home/user/touhid-hz/xauusd-tick-data-202[5]/data/tick/*.gz'))): print(*r,flush=True)
