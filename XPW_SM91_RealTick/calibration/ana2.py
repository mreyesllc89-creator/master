from ana import rd,ok
import numpy as np,collections
for m in('btc','pax'):
    tr={r[0]:r for r in rd(f'rnd_{m}.out')}; v={r[0]:r for r in rd(f'cand_{m}_val.out')}; h={r[0]:r for r in rd(f'cand_{m}_hold.out')}
    P=[k for k in v if v[k][1]>0 and v[k][2]>=15]
    P.sort(key=lambda k:-min(tr[k][5]/3**.5,v[k][5]))
    H=[h[k][1] for k in v]; print('\n==',m,'candidates',len(v),'| 2024 positive',sum(v[k][1]>0 for k in v),'| hold positive among all cand %.0f%%'%(100*np.mean(np.array(H)>0)),'| passed both',len(P),'-> hold positive',sum(h[k][1]>0 for k in P),'median hold ret %.2f'%np.median([h[k][1] for k in P]), 'median hold PF %.3f'%np.median([h[k][3] for k in P]))
    print('top20 hold positive',sum(h[k][1]>0 for k in P[:20]),'median PF',np.median([h[k][3] for k in P[:20]]))
    for k in P[:8]:
        print(' | '.join('%.1f%% n%d PF%.2f DD%.0f t%.1f'%x[k][1:] for x in(tr,v,h)),k.replace('InpExitUnit=1 InpRiskPct=0.25 InpQtyMax=1e9 ',''))
    print('by tf',{tf:(len(q),sum(h[k][1]>0 for k in q),round(float(np.median([h[k][3] for k in q])),2)) for tf in sorted({int(k.split('|')[0]) for k in P}) for q in [[k for k in P if k.startswith(f'{tf}|')]]})
    print('by sig',{s:(len(q),sum(h[k][1]>0 for k in q),round(float(np.median([h[k][3] for k in q])),2)) for s in range(4) for q in [[k for k in P if f'InpSigMode={s} ' in k]] if q})
    # rank correlation of training and hold
    ks=list(v); a=np.argsort(np.argsort([tr[k][5] for k in ks])); b=np.argsort(np.argsort([h[k][5] for k in ks])); print('rank corr train/hold %.2f'%np.corrcoef(a,b)[0,1])
