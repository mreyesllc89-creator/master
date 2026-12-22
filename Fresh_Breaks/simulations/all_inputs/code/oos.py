# oos.py MARKET STRAT TF [xau] : picks from 2024-25, run once on 2026
import sys,os,json,time
mk,st,tf=sys.argv[1:4];xau=len(sys.argv)>4
import pandas as pd,numpy as np
G=os.path.dirname(os.path.abspath(__file__));tag=f'{mk}_{st}_{tf}'+('_xau' if xau else '')
o=f'{G}/oos/{tag}.parquet';os.makedirs(G+'/oos',exist_ok=True)
if os.path.exists(o): sys.exit()
rng=np.random.default_rng(5);sel=[]
for mode in('off','with','against'):
    per='m1' if tf=='1' else 'is'
    f=f'{G}/res/{mk}_{mode}_{per}/calib_{st}_BTC_{tf}.parquet'
    if not os.path.exists(f): continue
    d=pd.read_parquet(f).reset_index(drop=True)
    if 'floor_ok' in d: d=d[d.floor_ok.astype(bool)]
    if st=='fgv5': d=d[d.p_exitStyle!='pips_default']
    if st=='fgds' and mode!='off': d=d[d.p_dsReverse.astype(bool)]
    d['worst']=d[['h1r_pct','h2r_pct']].min(axis=1);e=d[(d.h1_trades>=30)&(d.h2_trades>=30)&d.worst.notna()]
    e=e[~(e.trades.astype(str)+e.net_pct.round(6).astype(str)).duplicated()]
    n=dict(n_grid=len(d),n_el=len(e),n_both=int((e.worst>0).sum()))
    if not len(e): sel.append(pd.DataFrame([dict(mode=mode,kind='none',**n)]));continue
    t=e.sort_values('worst',ascending=False,kind='mergesort').head(1 if xau else 20).copy();t['kind']=['pick']+['top']*(len(t)-1)
    r=e.sample(0 if xau else min(30,len(e)),random_state=int(rng.integers(1e9))).copy();r['kind']='random'
    z=pd.concat([t,r]);z['mode']=mode
    for k,v in n.items(): z[k]=v
    sel.append(z)
S=pd.concat(sel,ignore_index=True)
src=open(G+'/run.py').read().split("if __name__=='__main__':")[0]
out=[]
for mode in S['mode'].unique():
    if os.fork()==0:   # own process per mode: the switch patches the module
        sys.argv=['run.py','XAU' if xau else mk,st,tf,mode,'xoos' if xau else 'oos'];os.environ['RES']='junk';os.environ['FINE']='1'
        ns={'__file__':G+'/run.py','__name__':'r'};exec(compile(src,'run.py','exec'),ns);C,SL=ns['C'],ns['SL'];rr=[]
        for i,row in S[(S['mode']==mode)&(S.kind!='none')].iterrows():
            p={k[2:]:(None if pd.isna(v) else (v.item() if hasattr(v,'item') else v)) for k,v in row.items() if k.startswith('p_')}
            p={k:v for k,v in p.items() if 'p_'+k in S.columns}
            keep=set(c[2:] for c in pd.read_parquet(f'{G}/res/{mk}_{mode}_{per}/calib_{st}_BTC_{tf}.parquet').columns if c.startswith('p_')) if not rr else keep
            for k in list(p):
                if k not in keep: del p[k]
            if xau and st=='danny' and tf=='5': p['presetMode']='Manual'
            try: q=C.one(SL,tf,p,off_grid=True)
            except Exception as ex: rr.append(dict(i=i,err=repr(ex)[:200]));continue
            rr.append(dict(i=i,o_trades=q.get('trades'),o_net=q.get('net_pct'),o_pf=q.get('pf'),o_h1=q.get('h1r_pct'),o_h2=q.get('h2r_pct'),o_dd=q.get('max_dd_pct')))
        pd.DataFrame(rr).to_pickle(f'{o}.{mode}.pkl');os._exit(0)
while True:
    try: stt=os.wait()[1]
    except ChildProcessError: break
    if stt: sys.exit('child failed')
P=[pd.read_pickle(f'{o}.{m}.pkl') for m in S['mode'].unique() if os.path.exists(f'{o}.{m}.pkl')];P=[x for x in P if len(x)]
R=S.join(pd.concat(P).set_index('i')) if P else S
pc=[c for c in R if c.startswith('p_')]
R['setting']=[json.dumps({c[2:]:(v.item() if hasattr(v,'item') else v) for c,v in r.items() if not pd.isna(v)}) for r in R[pc].to_dict('records')] if pc else '{}'
R=R.drop(columns=pc+[c for c in('pair','tf','path','cost') if c in R]);R.insert(0,'mk',mk);R.insert(1,'st',st);R.insert(2,'tf',tf)
ok=[c for c in 'mk st tf mode kind n_grid n_el n_both setting trades net_pct pf h1r_pct h2r_pct worst o_trades o_net o_pf o_h1 o_h2 o_dd err'.split() if c in R]
R[ok].to_parquet(o)
for m in S['mode'].unique():
    if os.path.exists(f'{o}.{m}.pkl'): os.remove(f'{o}.{m}.pkl')
