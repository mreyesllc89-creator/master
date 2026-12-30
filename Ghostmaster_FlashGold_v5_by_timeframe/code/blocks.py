from eng import *
D=load5()
for tf in (5,15,60):
    M=Mk(D,tf); a=M.a; s=(abs(M.dc)>=.5*a)
    for F,g in((0,'Z'),(240,'Z'),(60,'Z'),(240,'P'),(240,'PC')):
        T=M.run(unit='PIPS',sl=15,tpR=3,off=160,F=F,g=g); bo,so=gate(D,M.b,F,g); no=~(bo|so)
        w=(M.b['to']>=pd.Timestamp('2026-12-01',tz='UTC').timestamp())
        e=np.flatnonzero(np.diff(np.r_[0,no.astype(int),0])); run=(e[1::2]-e[::2]).max() if len(e) else 0
        print(tf,F,g,'trades/week',round(len(T)/103,1),'blocked both sides %',round(100*no.mean()),'longest full block days',round(run*tf/1380,1),'trades Dec26',int((T[:,0]>=pd.Timestamp('2026-12-01',tz='UTC').timestamp()).sum()))
