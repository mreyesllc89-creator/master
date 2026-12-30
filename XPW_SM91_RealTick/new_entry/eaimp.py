from ideas import *
import subprocess,re,os
from concurrent.futures import ThreadPoolExecutor
CF={'1h':('3600','InpSlAtrM=1.5 InpTpR=0 InpTrailOn=1 InpTrActAtr=0 InpTrDisAtr=3 InpImpTrend=0',('impulse',2.,0,1.5,'trail3')),'4h':('14400','InpSlAtrM=1.5 InpTpR=2 InpTrailOn=0 InpImpTrend=1',('impulse',2.,1,1.5,'2R'))}
BASE='InpSigMode=4 InpImpBody=2 InpExitUnit=1 InpRiskPct=0.25 InpQtyMax=1000000 InpQtyStep=0.0000001 InpLossRevOn=0 InpTrailCostMult=0 InpMaxCostPct=15'
PR=[('btc','2017-08-17','2021-01-01'),('btc','2021-01-01','2024-01-01'),('btc','2024-01-01','2026-12-30'),('eth','2017-08-17','2021-01-01'),('eth','2021-01-01','2024-01-01'),('eth','2024-01-01','2026-12-30')]
os.makedirs('b',exist_ok=True); J=[]
for a in('btc','eth'):
    t,x=load(a)
    for n,p,q in [z for z in PR if z[0]==a]:
        k=(t>=ts(p)-86400*100)&(t<ts(q)); T,X=t[k],x[k]; up=(X[:,1]-X[:,0])<=(X[:,0]-X[:,2]); r=np.zeros(len(T)*4,dtype=[('t','i8'),('p','f8')])
        for i,(v,dt) in enumerate(((X[:,0],0),(np.where(up,X[:,1],X[:,2]),15000),(np.where(up,X[:,2],X[:,1]),30000),(X[:,3],59000))): r['t'][i::4]=T*1000+dt; r['p'][i::4]=v
        f=f'b/{a}_{p[:4]}.bin'; r.tofile(f); sp=round(float(np.median(X[:,3]))*COST[a][0],2)
        B=None
        for tf,(sec,ins,c) in CF.items():
            B=ind(bars(T,np.ascontiguousarray(X),TFS[tf])); B['sg']={}; R=run(T,np.ascontiguousarray(X),B,c,(COST[a][0],0.),[(ts(p)-86400*100,ts(q))])[0][0]
            J.append((a,p[:4],tf,f,sec,ins,sp,st(R)))
def go(j):
    o=subprocess.run(['../v2/run3',j[3],j[4],f'spread={j[6]}','delay=0','csize=0.0001',*BASE.split(),*j[5].split()],capture_output=True,text=True).stdout
    return o
with ThreadPoolExecutor(4) as X: R=list(X.map(go,J))
for j,o in zip(J,R):
    g=lambda p:re.search(p,o)[1]; print(j[0],j[1],j[2],'| engine n%d ret%+.1f PF%.2f'%(j[7]['n'],j[7]['ret'],j[7]['pf']),'| EA n%s ret%+.1f PF%s dd%s naked%s desync%s maxOpen%s'%(g(r'trades=(\d+)'),float(g(r'finalEq=(\d+)'))/100-100,g(r'PF=([\d.]+)'),g(r'DD=([\d.]+)'),g(r'nakedTicks=(\d+)'),g(r'desync=(\d+)'),g(r'maxOpen=(\d+)')))
