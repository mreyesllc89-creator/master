import zipfile,glob,numpy as np,pandas as pd
def rd(fs):
    fr=[]
    for f in fs:
        z=zipfile.ZipFile(f); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=range(5),low_memory=False)
        if isinstance(d[0][0],str): d=d.iloc[1:]
        fr.append(d.astype(float))
    d=pd.concat(fr); t=d[0].values.astype('int64'); t=np.where(t>10**14,t//10**6,t//1000); x=d[[1,2,3,4]].values; i=np.argsort(t,kind='stable'); t,x=t[i],x[i]; k=np.r_[True,np.diff(t)>0]; return t[k],x[k]
M=lambda s:sorted(glob.glob(f'm/{s}-1m-*.zip'),key=lambda f:f.replace('-12.zip','-12-00.zip') if f.count('-')==3 else f)
for n,fs in(('btc',M('BTCUSDT')+sorted(glob.glob('../k1/BTCUSDT-1m-*.zip'))),('eth',M('ETHUSDT')),('xau',M('XAUUSDT')),('xag',M('XAGUSDT'))):
    t,x=rd(fs)
    if n[0]=='x':
        ny=pd.to_datetime(t,unit='s',utc=True).tz_convert('America/New_York'); h=ny.hour.values; w=ny.dayofweek.values
        k=~((h==17)|(w==5)|((w==6)&(h<18))|((w==4)&(h>=17))); t,x=t[k],x[k]
    bad=(x<=0).any(1)|(x[:,1]<x[:,2]); np.savez(f'd/{n}.npz',t=t[~bad],x=x[~bad]); print(n,len(t),bad.sum(),pd.to_datetime(t[[0,-1]],unit='s'),'gaps>1h',(np.diff(t)>3600).sum())
