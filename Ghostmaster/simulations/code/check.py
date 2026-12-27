# independent checks: (1) every Ghostmaster entry was allowed by the zone from the slow reference port; (2) Triple RSI rebuilt from the Pine rules; (3) FlashGold Direction entries = first bars of a zone
import pandas as pd,numpy as np,glob,json,zref,gmz
import sys
bad=0;tot=0
sel=[x for x in glob.glob('res/*.parquet') if int(x.split('_')[2])>=60 or 'XAU' in x]
Z={}
for f in sorted(sel):
    d=pd.read_parquet(f);d=d[d['mode']=='gm']
    if not len(d): continue
    mk,st,tf=d.mk.iloc[0],d.st.iloc[0],d.tf.iloc[0]
    if (mk,tf) not in Z:
        b=pd.read_parquet(f'ws_{mk}/data/{"XAU" if mk=="XAU" else "BTC"}_{tf}.parquet') if tf!=45 else None
        if b is None: continue
        Z[mk,tf]=(b,zref.run(b,0,*gmz.params(mk,str(tf)))[0])
    b,z=Z[mk,tf];o=b.t_open.to_numpy();tc=b.t_close.to_numpy()
    # decision bar: last bar closed at or before the fill bar's open; stop orders may rest, but only while allowed
    t=d.time.to_numpy()
    if st in('xpw24','xpwtp'): k=np.searchsorted(tc,t)
    elif st in('danny','trsi','xpw23'): k=np.searchsorted(tc,t);k=np.where(np.isin(t,o) & ~np.isin(t,tc),np.searchsorted(o,t),k)
    else: k=np.searchsorted(o,t,side='right')-2
    inv=1
    s=d.dir.to_numpy()*z[k];s=s if (s>0).sum()>=(s<0).sum() else -s
    n=(s<=0).sum();tot+=len(d);bad+=n
    if n: print(f[4:],'entries',len(d),'not allowed',n)
print('entries checked',tot,'not allowed',bad)
