import pandas as pd,numpy as np
pd.set_option('display.width',230,'display.max_columns',40)
d=pd.concat([pd.read_parquet(f's_{t}.pq') for t in(5,15,30,60)],ignore_index=True)
d['FG']=d.F.astype(str)+d.g;d.loc[d.F==0,'FG']='off'
d['ntr']=d.n0+d.n1+d.n2;d['tr']=d.net0+d.net1+d.net2;d['rtr']=d.R0+d.R1+d.R2
d['wpf']=d[['pf0','pf1','pf2']].min(axis=1); ok=(d[['n0','n1','n2']].min(axis=1)>=60)
d['stress']=d.tr-.36*d.ntr; d['pos3']=(d[['net0','net1','net2']]>0).all(axis=1)&(d.stress>0)
d['per']=d.tr/d.ntr;d['hper']=d.net3/d.n3
d=d[ok]; d.to_parquet('all.pq')
for t,q in d.groupby('tf'):
    p=q[q.pos3]; b=p.sort_values('wpf',ascending=False).head(40)
    print(f"\n== {t}m n={len(q)} train+ {100*(q.tr>0).mean():.0f}% all3halves+cost2x {len(p)} | holdout+ all {100*(q.net3>0).mean():.0f}%, candidates {100*(p.net3>0).mean():.0f}%, top40 {100*(b.net3>0).mean():.0f}% ; holdout med $/oz all {q.net3.median():.0f} cand {p.net3.median():.0f} top40 {b.net3.median():.0f}")
    print(b.head(6)[['burst','dist','FG','style','sl','tpR','off','act','part','beon','rev','valid','maxb','ntr','tr','wpf','win','dd','long','short','n3','net3','pf3']].round(2).to_string(index=False))
print('\nMARGINALS train: median $/trade | % positive train || holdout % positive')
for c in ['FG','style','sl','tpR','off','act','part','beon','burst','dist','rev','valid','maxb']:
    g=d.groupby([c,'tf']); x=pd.concat([g.per.median().unstack().round(2),g.tr.apply(lambda s:round(100*(s>0).mean())).unstack(),g.net3.apply(lambda s:round(100*(s>0).mean())).unstack()],axis=1,keys=['$/tr','tr+%','ho+%']); print(x.to_string())
