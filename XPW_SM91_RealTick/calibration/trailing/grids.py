A=(0,.03,.1,.25,.5,.75,1,1.5,2,3,4,5,7,10); D=(.05,.1,.2,.3,.5,.75,1,1.5,2,3,4,5,7,10)
TF=(300,900,1800,3600,7200,14400,28800,86400); low={300:.75,900:.75,1800:.5,3600:.3,7200:.3,14400:.2,28800:.1,86400:.1}
B='InpRiskPct=0.25 InpQtyMax=1e9 InpQtyStep=0.0000001'
for m,sp in(('btc',10),('xau',.15)):
    w=open(f'wide_{m}.txt','w'); t=open(f'tight_{m}.txt','w'); d=open(f'dollar_{m}.txt','w'); n=open(f'nul_{m}.txt','w')
    for tf in TF:
        for s in range(4):
            for sl in(1.5,3,5):
                for tp in(2,5,0):
                    H=f'{tf}|InpSigMode={s} spread={sp} InpExitUnit=1 {B} InpSlAtrM={sl} InpTpR={tp} '; nul=tf>=1800 and sl==3 and tp!=2
                    w.write(H+'InpTrailOn=0\n'); nul and n.write(H+'InpTrailOn=0\n')
                    for i,a in enumerate(A):
                        for j,x in enumerate(D):
                            if x<low[tf]: continue
                            l=H+f'InpTrActAtr={a} InpTrDisAtr={x}\n'; w.write(l)
                            if nul and i%2==0 and j%2==1: n.write(l)
            if tf<86400:
              for sl in(1.5,3,5):
                for tr in['InpTrailOn=0']+[f'InpTrActAtr={a} InpTrDisAtr={x}' for a in(0,.03,.1,.25,.5,.75,1,1.5,2,3) for x in(.01,.02,.05,.1,.2,.3,.5,.75)]:
                    t.write(f'{tf}|InpSigMode={s} spread={sp} InpExitUnit=1 {B} InpSlAtrM={sl} InpTpR=5 {tr}\n')
    a,ds,L=((5,10,20,50,100,200,500,1000,2000),(.5,1,2,5,10,20,50,100,200,500,1000),(70,300,1000,2000)) if m=='btc' else ((.5,1,2,5,10,20,50),(.2,.5,1,2,5,10,20),(7,20,50))
    for tf in(300,900,3600,14400):
        for s in range(4):
            for sl in L:
                for tr in['InpTrailOn=0']+[f'InpTrActPts={x*100:g} InpTrDisPts={y*100:g}' for x in a for y in ds]:
                    d.write(f'{tf}|InpSigMode={s} spread={sp} InpExitUnit=0 {B} InpSlPts={sl*100} InpTpPts=0 {"maxcost=0 " if sl in(70,7) else ""}{tr}\n')
