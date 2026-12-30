import subprocess,re,sys,json
from concurrent.futures import ThreadPoolExecutor
def cfg(k):
    tf,s=k.split('|'); d=dict(x.split('=') for x in s.split() if not x.startswith(('spread','maxcost'))); d.update(InpTrailCostMult='0',InpMaxCostPct='15'); 
    if 'maxcost=0' in s: d['InpMaxCostPct']='0'
    d.pop('InpQtyStep');d['InpQtyMax']='50'; return int(tf),d
def run(k,m,per,cs,sp=None,delay=100,extra=()):
    tf,d=cfg(k); sp=sp or (10 if m=='btc' else .15)
    o=subprocess.run(['../v2/run2',f'../data/{m}_{per}.bin',str(tf),f'spread={sp}',f'delay={delay}',f'csize={cs}',*extra,*[f'{a}={b}' for a,b in d.items()]],capture_output=True,text=True).stdout
    g=lambda p:float(re.search(p,o)[1]); return dict(n=int(g(r'trades=(\d+)')),ret=g(r'finalEq=(\d+)')/100-100,pf=g(r'PF=([\d.]+)'),dd=g(r'DD=([\d.]+)'),skip=int(g(r'skips=(\d+)')),naked=int(g(r'nakedTicks=(\d+)')),mx=int(g(r'maxOpen=(\d+)')))
def suite(k,m):
    real=100 if m=='xau' else 1; f=real/1000   # f: lot small enough that size never blocks a trade
    s2=20 if m=='btc' else .30
    T={'10k real lot AprSep':('apr_sep',real,None,100),'fine lot AprSep':('apr_sep',f,None,100),'10k real lot OctNov':('oct_nov',real,None,100),'fine lot OctNov':('oct_nov',f,None,100),'fine OctNov 2x spread':('oct_nov',f,s2,100),'fine OctNov 500ms':('oct_nov',f,None,500)}
    return {n:run(k,m,p,c,s,d) for n,(p,c,s,d) in T.items()}
if __name__=='__main__':
    F=json.load(open('frozen.json')); L=[]
    for g,x in F.items():
        if g not in sys.argv[1:]: continue
        seen=set()
        for e in x['list']:
            t=tuple(e['choose'])
            if t in seen: continue
            seen.add(t); L.append((g,e['key'],e['verdict']))
    with ThreadPoolExecutor(4) as X: R=list(X.map(lambda z:suite(z[1],z[0][-3:]),L))
    old=json.load(open('ea.json')) if __import__('os').path.exists('ea.json') else {}
    for (g,k,v),r in zip(L,R):
        old[k]=r; print('\n',g,v,k.split('InpQtyStep=0.0000001')[1],k[:20])
        for n,q in r.items(): print('   %-24s n%d ret%.2f PF%.2f dd%.1f skip%d naked%d max%d'%(n,*[q[i] for i in('n','ret','pf','dd','skip','naked','mx')]))
    json.dump(old,open('ea.json','w'))
