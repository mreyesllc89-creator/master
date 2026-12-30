import eaimp_h as E
from eaimp_h import *
# 1) real ticks BTC 2026  2) long history with every leg split into 2 bp steps
J=[]
t,x=load('btc'); x=np.ascontiguousarray(x)
for per,p,q in(('apr_sep','2026-04-01','2026-10-01'),('oct_nov','2026-10-01','2026-12-01')):
    for tf,(sec,ins,c) in CF.items():
        # the EA starts cold on the first tick, so the engine gets the same data window
        k=(t>=ts(p))&(t<ts(q)); T,X=t[k],np.ascontiguousarray(x[k]); B=ind(bars(T,X,TFS[tf])); B['sg']={}; sp=round(float(np.median(X[:,3]))*3e-4,2); s=st(run(T,X,B,c,(3e-4,0.),[(ts(p),ts(q))])[0][0])
        for d in(0,100,1000): J.append((f'ticks {per} {tf} delay{d}',f'../data/btc_{per}.bin',sec,ins,sp,d,s))
def go(j): return subprocess.run(['../v2/run3',j[1],j[2],f'spread={j[4]}',f'delay={j[5]}','csize=0.0001',*BASE.split(),*j[3].split(),'InpWarmupBars=1'],capture_output=True,text=True).stdout
with ThreadPoolExecutor(4) as P: R=list(P.map(go,J))
for j,o in zip(J,R): print(j[0],'| engine n%d ret%+.2f PF%.2f'%(j[6]['n'],j[6]['ret'],j[6]['pf']),'| EA',o[:95])
