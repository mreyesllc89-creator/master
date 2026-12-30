import re,json,os,subprocess,numpy as np,sys
from eatest import cfg,run,suite
R='/home/user/master/XPW_SM91_RealTick/'; src=open(R+'XPW_SM91_RealTick.mq5',encoding='utf-8-sig').read()
En={}
for body in re.findall(r'enum\s+\w+\s*\{(.*?)\}',src,re.S):
    i=0
    for ln in re.sub(r'//.*','',body).split(','):
        ln=ln.strip()
        if ln: 
            a=ln.split('='); i=int(a[1]) if len(a)>1 else i; En[a[0].strip()]=str(i); i+=1
I=[(('group',g) if g else (n,En.get(v.strip(),v.strip().strip('"')))) for g,n,v in re.findall(r'^\s*input\s+(?:group\s+"([^"]*)"|\w+\s+(\w+)\s*=\s*([^;]+);)',src,re.M)]
names=[a for a,_ in I if a!='group']; assert len(names)==len(set(names))==87,len(names)
F=json.load(open('frozen.json'))
def find(g,*w): return next(e for e in F[g]['list'] if all(x in e['key'] for x in w))
P=[('XAU_H1_Turn_trail_0.75-3ATR','xau',find('wide_xau','3600|','InpTrActAtr=0.75 InpTrDisAtr=3'),20261301),
   ('XAU_M30_Square_trail_1.5-7ATR','xau',find('wide_xau','1800|','InpTrActAtr=1.5 InpTrDisAtr=7'),20261302),
   ('BTC_H1_Cont_trail_500-10usd','btc',find('dollar_btc','3600|','InpTrActPts=50000 InpTrDisPts=1000'),20261303),
   ('BTC_H8_Cont_trail_1.5-3ATR_FAILED','btc',find('wide_btc','28800|','InpTpR=5','InpTrActAtr=1.5 InpTrDisAtr=3'),20261304)]
X={'XAU_H1_Turn_trail_0.75-3ATR':['EA code on real ticks: Apr-Sep +5.8% (PF 1.20), Oct-Nov +3.1% (PF 1.38, 82 trades).'],
 'XAU_M30_Square_trail_1.5-7ATR':['EA code on real ticks: Apr-Sep +3.6% (PF 1.25), Oct-Nov -0.6% (PF 0.87, 88 trades). Weak.'],
 'BTC_H1_Cont_trail_500-10usd':['EA code on real ticks: Oct-Nov +0.1% (PF 1.05), about zero with double spread. Older years: 2021-23 -2.2% (PF 0.94), 2024 +0.3% (PF 1.02). Weak.'],
 'BTC_H8_Cont_trail_1.5-3ATR_FAILED':['Best ATR trailing setting for BTC in 2021-23, but it lost in 2025-26. For comparison only.']}
def atr(m,tf,n=14):
    a=np.fromfile(f'../data/{m}_oct_nov.bin',dtype=[('t','i8'),('p','f8')]); b=a['t']//1000//tf; s=np.flatnonzero(np.r_[True,b[1:]!=b[:-1]]); h=np.maximum.reduceat(a['p'],s); l=np.minimum.reduceat(a['p'],s); c=a['p'][np.r_[s[1:]-1,len(a)-1]]
    tr=np.maximum(h[1:],c[:-1])-np.minimum(l[1:],c[:-1]); return np.convolve(tr,np.ones(n)/n,'valid')
os.makedirs(R+'presets',exist_ok=True); T={300:'M5',1800:'M30',3600:'H1',14400:'H4',28800:'H8'}; info={}
f1=lambda c:'%+.1f%% (%d trades, PF %.2f)'%(100*(np.exp(c[0]/100)-1),c[1],c[2])
for nm,m,e,mag in P:
    tf,d=cfg(e['key']); assert set(d)<=set(names); d['InpMagic']=str(mag); d['InpLogTag']=nm.split('_trail')[0]
    ut=float(d.get('InpSlPts',0))/100 if d['InpExitUnit']=='0' else None; A=atr(m,tf); sl=[ut,ut] if ut else [float(d['InpSlAtrM'])*np.median(A),float(d['InpSlAtrM'])*np.percentile(A,95)]
    lot=1 if m=='xau' else .01; bal=[x*lot/.0025 for x in sl]
    H=['XPW_SM91_RealTick preset: '+nm,'Chart: '+('XAUUSD+' if m=='xau' else 'BTCUSD')+' '+T[tf]+'. Demo only: no trailing setting has a proven edge.',
       'Chosen on: '+f1(e['choose'])]+[f'Later, {n}: '+f1(a)+', trailing off '+f1(b) for n,(a,b) in e['checks'].items()]+['Balance needed at 0.25%% risk with 0.01 minimum lot: about $%s (typical stop $%.0f), $%s for the widest stops. Below that trades are skipped.'%(f'{round(bal[0],-3):,.0f}',sl[0],f'{round(bal[1],-3):,.0f}'),*X.get(nm,[]),'Points assume 2 decimals ($0.01 per point).']
    L=['; '+h for h in H]
    for n,v in I:
        L.append('; '+v if n=='group' else f'{n}={d.get(n,v)}')
    fn=R+'presets/'+nm+'.set'; open(fn,'wb').write(b'\xff\xfe'+('\r\n'.join(L)+'\r\n').encode('utf-16-le'))
    kv=dict(x.split('=',1) for x in open(fn,encoding='utf-16').read().splitlines() if x and x[0]!=';'); assert list(kv)==names
    full='|'.join([str(tf),' '.join(f'{k}={v}' for k,v in kv.items() if v!='')])
    cs=(100 if m=='xau' else 1)/1000; o=[]
    for args in([f'{k}='+{'true':'1','false':'0'}.get(v,v) for k,v in kv.items() if v!='' and k!='InpWriteLog'],[f'{k}={v}' for k,v in cfg(e['key'])[1].items()]):
        o.append(subprocess.run(['../v2/run2m',f'../data/{m}_oct_nov.bin',str(tf),f'spread={10 if m=="btc" else .15}','delay=100',f'csize={cs}',*args],capture_output=True,text=True).stdout)
    print(nm,'file == tested:',o[0]==o[1],'|',o[0][:75]); print('   ',*H[2:],sep='\n    '); info[nm]=dict(head=H,bal=bal,sl=sl)
json.dump(info,open('info.json','w'))
