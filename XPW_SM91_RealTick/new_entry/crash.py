from eaimp_h import *
J=[]
for f,a,p,q in(('BTCUSDT-aggTrades-2020-03','btc','2020-03-01','2020-04-01'),('BTCUSDT-aggTrades-2021-05','btc','2021-05-01','2021-06-01'),('BTCUSDT-aggTrades-2022-11','btc','2022-11-01','2022-12-01'),('ETHUSDT-aggTrades-2020-03','eth','2020-03-01','2020-04-01')):
    t,x=load(a); k=(t>=ts(p))&(t<ts(q)); T,X=t[k],np.ascontiguousarray(x[k]); sp=round(float(np.median(X[:,3]))*COST[a][0],2)
    for tf in('15m','30m','1h'):
        B=ind(bars(T,X,TFS[tf])); B['sg']={}; s=st(run(T,X,B,CF['1h'][2],(sp/float(np.median(X[:,3])),0.),[(ts(p),ts(q))])[0][0]); J.append((f[:3]+f[-8:]+' '+tf,f'tk/{f}.bin',str(TFS[tf]),sp,s))
def go(j): return subprocess.run(['../v2/run3',j[1],j[2],f'spread={j[3]}','delay=200','csize=0.0001',*BASE.split(),*CF['1h'][1].split(),'InpWarmupBars=1'],capture_output=True,text=True).stdout
with ThreadPoolExecutor(3) as P: R=list(P.map(go,J))
for j,o in zip(J,R): print(j[0],'| engine n%d ret%+.2f PF%.2f'%(j[4]['n'],j[4]['ret'],j[4]['pf']),'| EA',o[:90])
