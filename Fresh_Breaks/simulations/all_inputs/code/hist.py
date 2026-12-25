import glob,zipfile,io,pandas as pd,numpy as np,shutil,os
for m in 'BTC ETH SOL PAXG'.split():
    P=[]
    for f in sorted(glob.glob(f'rawd/{m}USDT-1d-*.zip')):
        z=zipfile.ZipFile(f);x=pd.read_csv(io.BytesIO(z.read(z.namelist()[0])),header=None,usecols=range(5),dtype=str)
        if not x.iloc[0,0].isdigit(): x=x.iloc[1:]
        P.append(x.astype(float))
    d=pd.concat(P);d.columns=['t','open','high','low','close'];d['t']=(d.t//1000).astype('int64');d=d.drop_duplicates('t').sort_values('t');D=f'ws_{m}/data/'
    nd=(1672531200-d.t.iloc[0])//86400;print(m,pd.to_datetime(d.t.iloc[0],unit='s'),'missing days',nd-len(d))
    b=pd.read_parquet(D+'BTC_D.parquet');assert b.t_open.iloc[0]==1672531200
    n=pd.DataFrame(dict(open=d.open,high=d.high,low=d.low,close=d.close,t_open=d.t,t_close=d.t+86400,sess=d.t//86400));A=pd.concat([n,b]).reset_index(drop=True).astype(b.dtypes.to_dict())
    idx=pd.to_datetime(A.t_open,unit='s');wk=(A.t_open//86400+3)//7;mk=idx.dt.year*12+idx.dt.month-1
    ag=lambda k:A.groupby(k.to_numpy()).agg(dict(open='first',high='max',low='min',close='last',sess='first'))
    w=ag(wk);w['t_open']=w.index*604800-3*86400;w['t_close']=w.t_open+604800
    q=ag(mk);e=lambda k:np.array([np.datetime64(f'{i//12}-{i%12+1:02d}-01','s').astype('int64') for i in k]);q['t_open']=e(q.index);q['t_close']=e(q.index+1)
    for k,v in(('D',A),('W',w),('M',q)):
        o=pd.read_parquet(D+f'BTC_{k}.parquet');v=v[list(o.columns)].reset_index(drop=True).astype(o.dtypes.to_dict())
        c=o.merge(v,on='t_open',suffixes=('','_n'));j=c.iloc[1:];assert (j.close==j.close_n).all() and (j.t_close==j.t_close_n).all(),(m,k)
        v.to_parquet(D+f'BTC_{k}.parquet');print(' ',k,len(o),'->',len(v))
