from search import *
with Pool(3) as P:
    res={m:[] for m in CH}
    for sd in range(0,21):
        R=P.map(job,[(m,tn,sd) for m in CH for tn in TFS],chunksize=1)
        for m in CH:
            g=groups([r for q in R for r in q if r[0]==m]); ok=[x for x in g if x['ok']]; res[m].append((ok[0]['med_t'] if ok else 0.,len(ok),max(c[1]['t'] for x in g for c in x['cells'] if c[1]['n']>=60)))
for m in CH: r=np.array(res[m]); print(m,'real [top group median t, groups ok, best t]',r[0].round(2),'| scrambled median',np.median(r[1:],0).round(2),'max',r[1:].max(0).round(2),'| scrambled >= real',(r[1:]>=r[0]).sum(0),'of 20')
