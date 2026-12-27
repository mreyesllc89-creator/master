import pandas as pd,numpy as np,zref,gmz,os
for mk,tf in(('BTC',60),('ETH',15),('PAXG',30),('XAU',30),('SOL',240)):
    f=f'res/{mk}_trsi_{tf}_.parquet'
    if not os.path.exists(f): print('wait',f);continue
    b=pd.read_parquet(f'ws_{mk}/data/{"XAU" if mk=="XAU" else "BTC"}_{tf}.parquet');c=b.close.to_numpy(float);n=len(c)
    z=zref.run(b,0,*gmz.params(mk,str(tf)))[0]
    ch=np.r_[np.nan,np.diff(c)];u=zref.rma(np.where(np.isnan(ch),np.nan,np.maximum(ch,0)),5);d=zref.rma(np.where(np.isnan(ch),np.nan,np.maximum(-ch,0)),5);r=100-100/(1+u/d)
    ma=pd.Series(c).rolling(200).mean().to_numpy();pos=0;T=[];tc=b.t_close.to_numpy()
    w0,w1=[int(np.datetime64(x,'s').astype(int)) for x in(('2026-03-02','2026-12-01') if mk=='XAU' else('2024-01-01','2026-11-30'))]
    for i in range(4,n):
        if tc[i]<w0 or tc[i]>w1: continue
        if pos and r[i]>50: T[-1].append(c[i]);pos=0
        elif not pos and r[i]<30 and r[i]<r[i-1]<r[i-2]<r[i-3] and r[i-3]<60 and c[i]>ma[i] and z[i]==1: T.append([c[i]]);pos=1
    if pos: T[-1].append(c[(tc<=w1).nonzero()[0][-1]])
    e,x=np.array(T).T;fee={'XAU':1e-4,'PAXG':None}.get(mk,5e-4)
    q=pd.read_parquet(f);q=q[q['mode']=='gm'];print(mk,tf,'mine',len(e),round(100*(x/e-1).sum(),4),'runner',len(q),round(q.gross.sum(),4),np.allclose(e,q.entry) if len(e)==len(q) else '')
