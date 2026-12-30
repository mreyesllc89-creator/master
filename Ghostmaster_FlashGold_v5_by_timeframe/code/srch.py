import sys;from eng import *
tf=int(sys.argv[1]);N=int(sys.argv[2]);D=load5();M=Mk(D,tf);rng=np.random.default_rng(tf);R=[];seen=set()
ch=lambda x:x[rng.integers(len(x))]
FG=[(0,'Z')]*4+[(60,'Z'),(240,'Z'),(60,'P'),(240,'P'),(60,'PC'),(240,'PC')]
import time;t0=time.time()
while len(R)<N and time.time()-t0<540:
    F,g=ch(FG)
    if F==60 and tf==60 and g=='Z': pass
    k=dict(burst=ch([.3,.5,.75,1.,1.5]),dist=ch([0.,.1,.25,.5]),F=F,g=g,sl=ch([.1,.25,.5,.75,1.,1.5,2.,3.]),tpR=ch([1.,1.5,2.,3.,5.]),rev=ch([True,False]),valid=ch([1,3,6]),maxb=ch([0,0,12,48]))
    st=ch(['fixed','runner','runner','trail'])
    if st=='fixed': k.update(part=1.,off=None)
    elif st=='runner': k.update(part=ch([0.,.3,.5,.7]),off=ch([.5,1.,1.5,2.5,4.,6.]),beon=ch([True,False]))
    else: k.update(part=1.,off=ch([.5,.75,1.,1.5,2.5,4.]),act=ch([.5,1.,2.,3.]))
    q=str(sorted(k.items()))
    if q in seen: continue
    seen.add(q);R.append({'tf':tf,'style':st,**k,**stats(M.run(**k))})
pd.DataFrame(R).to_parquet(f's_{tf}.pq');print(tf,len(R),round(time.time()-t0))
