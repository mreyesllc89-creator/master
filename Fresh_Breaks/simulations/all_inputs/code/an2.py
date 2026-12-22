import pandas as pd,numpy as np,glob
def L(d,x=None):
    o=[]
    for f in glob.glob(d+'/*.parquet'):
        isx='_xau' in f
        if x is not None and isx!=x: continue
        t=pd.read_parquet(f);t['tf']=t.tf.astype(str);t=t[t.kind!='none'];
        if isx:t['mk']='XAU'
        o.append(t)
    d=pd.concat(o,ignore_index=True);d['pf']=d.pf.fillna(0);d['o_pf']=d.o_pf.fillna(0);d['win']=d.o_net>0;d['both']=(d.o_h1>0)&(d.o_h2>0);return d
K=['mk','st','tf','mode']
A=pd.concat([L('oos',False),L('oosx',True)]);C5=L('oosc').assign(mk='PAXG@.05')
# identical picks xau
o=L('oos',True).merge(L('oosx',True).query("kind=='pick'"),on=K);print('xau pick same',(o.o_net_x==o.o_net_y).mean(),len(o))
D=pd.concat([A,C5])
def summ(g):
    r=g[g.kind=='random']
    rows=[]
    for k,h in g.groupby(K):
        rr=h[h.kind=='random'];p=h[h.kind=='pick'];t=h[h.kind!='random']
        if not len(p) or len(rr)<10: continue
        p=p.iloc[0];lo=rr[(rr.o_trades<=p.o_trades*1.5)&(rr.o_trades>=p.o_trades/1.5)]
        rows.append(dict(pw=p.win,pb=p.both,ppf=p.o_pf,tw=t.win.mean(),tb=t.both.mean(),rw=rr.win.mean(),rb=rr.both.mean(),rpf=rr.o_pf.median(),pct=((rr.o_pf<p.o_pf).mean()+(rr.o_pf<=p.o_pf).mean())/2,mw=lo.win.mean() if len(lo)>=5 else np.nan,mpw=p.win if len(lo)>=5 else np.nan,mpct=(lo.o_pf<p.o_pf).mean() if len(lo)>=5 else np.nan))
    z=pd.DataFrame(rows);return pd.concat([pd.Series({'cells':len(z)}),z.mean()])
G_=lambda d,b:pd.DataFrame({k:summ(g) for k,g in d.groupby(b)}).T
print('all by market');print(G_(D,'mk').round(2).to_string())
D=D[D.tf!='1']
for by in ('st','mode','tf'):
    for nm,m in (('crypto',['BTC','ETH','SOL']),('PAXG',['PAXG']),('XAU',['XAU'])):
        print(nm);print(G_(D[D.mk.isin(m)],by).round(2).to_string())
D.to_pickle('D.pkl')
# picks that were + in both halves everywhere
P=A[A.kind=='pick'];print('XAU+PAXG both halves + , pf>1.1');x=P[P.mk=='XAU'].merge(P[P.mk=='PAXG'],on=K[1:],suffixes=('','_p'));x['ok']=x.both&x.both_p;print(len(x),x.ok.sum(),'expected if indep',(x.both.mean()*x.both_p.mean()*len(x)));print(x[x.ok][['st','tf','mode','pf','o_trades','o_net','o_pf','o_h1','o_h2','o_trades_p','o_pf_p']].round(2).sort_values('o_pf').to_string())
q=P[P.mk!='XAU'].groupby(K[1:]).agg(n=('win','size'),w=('win','sum'),b=('both','sum'),mpf=('o_pf','min'));print(q[q.n==4].w.value_counts());print(q[(q.w==4)&(q.n==4)])
R=A[(A.kind=='random')&(A.mk!='XAU')];print('rand win by mk',R.groupby('mk').win.mean())
