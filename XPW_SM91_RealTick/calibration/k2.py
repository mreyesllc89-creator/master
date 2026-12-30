import zipfile,glob,numpy as np,pandas as pd
for s in('XAUUSDT',):
    for era,ys in(('train',range(1,8)),('val',range(8,12))):
        fr=[]
        for y in ys:
            for f in sorted(glob.glob(f'../xk/{s}-1m-2026-{y:02d}.zip')):
                z=zipfile.ZipFile(f); d=pd.read_csv(z.open(z.namelist()[0]),header=0,names=range(12),usecols=[0,1,2,3,4,5]); fr.append(d)
        d=pd.concat(fr); t=d[0].astype('int64').values; t=np.where(t>10**14,t//1000,t); o,h,l,c=[d[i].astype(float).values for i in(1,2,3,4)]
        if True:
            ny=t//1000-4*3600; hr=(ny%86400)//3600; wd=(ny//86400+4)%7
            k=~((hr==17)|(wd==6)|((wd==0)&(hr<18))|((wd==5)&(hr>=17))); t,o,h,l,c=t[k],o[k],h[k],l[k],c[k]
        up=(h-o)<=(o-l); a=np.where(up,h,l); b=np.where(up,l,h)
        r=np.zeros(len(t)*4,dtype=[('t','i8'),('p','f8')])
        for i,(p,dt) in enumerate(((o,0),(a,15000),(b,30000),(c,59000))): r['t'][i::4]=t+dt; r['p'][i::4]=p
        r.tofile(f'../data/{s[:3].lower()}_{era}.bin'); print(s,era,len(t),o[0],c[-1])
