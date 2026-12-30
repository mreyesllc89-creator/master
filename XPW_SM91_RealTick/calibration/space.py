import random,sys
# every input that changes signals, entries or exits; first list value = EA default
SP={
'InpTradeDir':[0,1,2],'InpTurnEntry':[0,1,2],'InpFailExit':[0,1],'InpOppMode':[0,1,2],
'InpArmMode':[0,1],'InpPredBuf':[100,-500,0,500,2000,5000],'InpCatchUp':[1,0],'InpMaxChase':[0,500,2000,10000],
'InpContEntry':[0,1],'InpContStopBuf':[50,0,500,2000],'InpContStopBars':[3,1,2,5,10],
'InpExAtrLen':[14,5,7,21,50],'InpSlAtrM':[2,0.5,1,1.5,3,4,6,10],'InpTpR':[2,0.5,1,1.5,3,5,10,0],
'TRAIL':['InpTrActAtr=4 InpTrDisAtr=0.2','InpTrailOn=0','InpTrActAtr=0.5 InpTrDisAtr=0.5','InpTrActAtr=1 InpTrDisAtr=0.5','InpTrActAtr=1 InpTrDisAtr=1','InpTrActAtr=2 InpTrDisAtr=1','InpTrActAtr=2 InpTrDisAtr=2','InpTrActAtr=3 InpTrDisAtr=1.5','InpTrActAtr=3 InpTrDisAtr=3','InpTrActAtr=5 InpTrDisAtr=3','InpTrActAtr=0 InpTrDisAtr=3','InpTrActAtr=0 InpTrDisAtr=5'],
'InpTimeStop':[0,3,6,12,24,48,96],
'InpLossRevOn':[1,0],'InpLossRevWhat':[0,1],'InpLossRevMax':[1,0,2,3],'InpLossRevTiny':[1,0],'InpLossRevTinyPts':[1500,500,5000,20000],
'InpRsiLen':[14,5,7,10,21,28],'InpFastLen':[2,1,3,4,5],'InpSlowLen':[7,6,9,13,21,34],'InpInvertFill':[1,0],
'InpAreaLook':[20,10,40,80],'InpLoFrac':[0.2,0.1,0.33,0.5],'InpHiFrac':[0.67,0.5,0.8,0.9],
'InpAllOn':[1,0],'InpAllCtx':[1,2,3,5],
'InpBotMinW':[1,2,3],'InpBotMaxW':[3,1,2,5,8],'InpBotCtxIn':[2,1,3,5],'InpBotNeedLow':[1,0],'InpBotSepIn':[5,0,10,20],
'InpTopMinW':[1,2,3],'InpTopMaxW':[2,1,3,5,8],'InpTopCtxIn':[3,1,2,5],'InpTopNeedHigh':[1,0],'InpTopSepIn':[5,0,10,20],
'InpBotOn':[1,0],'InpTopOn':[1,0],
'InpTurnMax':[12,4,8,20,40],'InpTurnHold':[2,0,1,3,4,6],
'InpAtrLen':[14,7,21,50],'InpBotWickRange':[0.55,0.4,0.7,0.8],'InpBotWickAtr':[0.8,0.4,0.6,1.2,1.6],'InpTopWickRange':[0.7,0.4,0.55,0.8],'InpTopWickAtr':[1.2,0.4,0.8,1.6],
'InpContBigAtr':[1,0.5,1.5,2],'InpContLook':[30,15,60],'InpContNeedRed':[1,0],'InpContRedMax':[12,4,24],'InpContPinch':[1,0.5,2,5,20],'InpContAfter':[6,2,12],'InpContSep':[5,0,15],'InpContMirror':[1,0]}
TF=[300,900,1800,3600,7200,14400,28800,86400]
G='InpTradeDir InpOppMode InpExAtrLen InpSlAtrM InpTpR TRAIL InpTimeStop InpLossRevOn InpLossRevWhat InpLossRevMax InpLossRevTiny InpLossRevTinyPts'.split()
TDI='InpRsiLen InpFastLen InpSlowLen InpInvertFill'.split()
SQ=[k for k in SP if k.startswith(('InpBot','InpTop')) and 'Wick' not in k]+['InpAreaLook','InpLoFrac','InpHiFrac','InpAllOn','InpAllCtx']
REL={0:G+TDI+SQ,1:G+TDI+SQ+['InpTurnEntry','InpFailExit','InpArmMode','InpPredBuf','InpCatchUp','InpMaxChase','InpTurnMax','InpTurnHold'],
2:G+[k for k in SP if 'Wick' in k]+['InpAtrLen'],3:G+TDI+['InpAtrLen']+[k for k in SP if k.startswith('InpCont')]}
def fmt(tf,s,d,sp):
    return f'{tf}|InpSigMode={s} spread={sp} InpExitUnit=1 InpRiskPct=0.25 InpQtyMax=1e9 '+' '.join(str(v) if k=='TRAIL' else f'{k}={v}' for k,v in d.items())
if __name__=='__main__':
    kind,mk,n,seed=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); sp={'btc':10,'pax':0.15}[mk]
    if kind=='one':
        for tf in(900,3600,14400):
            for s in range(4):
                base={'InpSlAtrM':3,'InpTpR':5,'TRAIL':'InpTrActAtr=3 InpTrDisAtr=3'}
                print(fmt(tf,s,base,sp))
                for k in REL[s]:
                    for v in SP[k]: print(fmt(tf,s,{**base,k:v},sp))
        # points mode trail / stop / target sizes
            for s in range(4):
                for sl in(2000,7000,20000,50000,100000):
                    for tr in('InpTrActPts=1000 InpTrDisPts=100','InpTrActPts=10000 InpTrDisPts=5000','InpTrActPts=50000 InpTrDisPts=20000','InpTrailOn=0'):
                        for tp in(10000,50000,200000):
                            div=1 if mk=='btc' else 20
                            print(f'{tf}|InpSigMode={s} spread={sp} InpExitUnit=0 InpRiskPct=0.25 InpQtyMax=1e9 InpSlPts={sl/div} InpTpPts={tp/div} '+tr)
    else:
        r=random.Random(seed); seen=set()
        while len(seen)<n:
            s=r.randrange(4); d={}
            for k in REL[s]:
                if k in('InpBotOn','InpTopOn','InpInvertFill'): p=.1
                elif k in('InpSlAtrM','InpTpR','TRAIL','InpRsiLen','InpSlowLen','InpArmMode','InpTurnEntry','InpLossRevOn','InpOppMode'): p=1
                else: p=.35
                if r.random()<p: d[k]=r.choice(SP[k])
            if d.get('InpFastLen',2)>=d.get('InpSlowLen',7): continue
            l=fmt(r.choice(TF),s,d,sp)
            if l not in seen: seen.add(l); print(l)
