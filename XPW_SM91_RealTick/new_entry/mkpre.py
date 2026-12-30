import re,subprocess
R='/home/user/master/XPW_SM91_RealTick/presets/'
src=open(R+'XAU_H1_Turn_trail_0.75-3ATR.set',encoding='utf-16').read().splitlines()
mq=open(R+'../XPW_SM91_RealTick.mq5',encoding='utf-8-sig').read()
def mk(nm,tf,sec,mag,ch,head):
    df={'InpSigMode':'4','InpImpBody':'2.0','InpExitUnit':'1','InpRiskPct':'0.25','InpLossRevOn':'false','InpTrailCostMult':'0','InpMaxCostPct':'15','InpSlAtrM':'1.5','InpExAtrLen':'14','InpAtrLen':'14','InpImpSmaLen':'200','InpMagic':str(mag),'InpLogTag':nm,**ch}
    L=['; '+h for h in['XPW_SM91_RealTick v2.10 preset: '+nm,'Chart: BTCUSD '+tf+'. Demo first.']+head]; seen=set()
    for l in src[next(i for i,l in enumerate(src) if l.startswith('; S1.')):]:
        if l[:1]==';' or '=' not in l: L.append(l); continue
        k,v=l.split('=',1); L.append(f'{k}={df.get(k,v)}'); seen.add(k)
    assert set(df)<=seen and len(seen)==90
    open(R+nm+'.set','wb').write(b'\xff\xfe'+('\r\n'.join(L)+'\r\n').encode('utf-16-le'))
    kv=dict(x.split('=',1) for x in L if x[0]!=';'); a=[f'{k}={v}' for k,v in kv.items() if v and k!='InpWriteLog']
    base=dict(df); base.pop('InpLogTag'); o=[]
    for z in(a,[f'{k}={v}' for k,v in base.items()]):
        for f in('btc_oct_nov',): o.append(subprocess.run(['../v2/run3',f'../data/{f}.bin',sec,'spread=10','delay=100','csize=0.001',*z],capture_output=True,text=True).stdout)
    print(nm,'file==tested',o[0]==o[1],o[0][:80]); print('  $10k real lot',subprocess.run(['../v2/run3','../data/btc_oct_nov.bin',sec,'spread=10','delay=100','csize=1',*a],capture_output=True,text=True).stdout[:110])
S='Points assume 2 decimals ($0.01 per point). Costs assumed: spread 0.03%, commission 0.01% per side, financing 10% a year.'
mk('BTC_H1_Impulse','H1','3600',20261311,{'InpTpR':'0','InpTrailOn':'true','InpTrActAtr':'0','InpTrDisAtr':'3','InpImpTrend':'false'},
 ['Chosen on BTC 2021-23: +25.4% (415 trades, PF 1.40).','Later or unseen: BTC 2017-20 +14.1% (PF 1.19), 2024 +15.6% (PF 1.71), Jan 2025-Nov 2026 +2.3% (PF 1.06). ETH 2017-26 positive in all three periods.','Weak point: with double spread or late fills most of the profit goes. Worst fall on BTC 7.4%.','Balance needed at 0.25% risk with 0.01 minimum lot: about $3,000, $6,000 for the widest stops.',S])
mk('BTC_H4_Impulse','H4','14400',20261312,{'InpTpR':'2','InpTrailOn':'false','InpImpTrend':'true'},
 ['Chosen on BTC 2021-23: +10.0% (100 trades, PF 1.71).','Later or unseen: BTC 2017-20 +9.6% (PF 1.75), 2024 +0.2% (PF 1.03), Jan 2025-Nov 2026 +5.1% (PF 1.61). ETH 2017-26 positive in all three periods.','Weak point: with 4h candles on UTC+2 or UTC+3 server time, BTC made about -0.5% in 2024-26 instead of +5.3%. About 30 trades a year.','Balance needed at 0.25% risk with 0.01 minimum lot: about $7,000, $11,000 for the widest stops.',S])
