import sys;sys.path.insert(0,'.')
from eng import *
# independent plain-Python broker: walks a price list one move at a time, orders as objects, looks for the first touched level
def ref(D,M,buy,sell,bc,n1,sl,tpR,off,part,rev,dist,act_mult=None):
    b=M.b;out=[];pos=None;orders={}
    geo={}
    for j in range(n1):
        for i in range(b['i'][j],b['e'][j]):
            o,h,l,c=(float(D[k][i]) for k in 'ohlc')
            path=[o]+([h,l] if h-o<o-l else [l,h])+[c]; px=path[0]; first=True
            for tgt in path:
                while True:
                    ev=[]
                    for sd,(lvl,_) in orders.items():
                        if pos and pos['sd']==sd: continue
                        if sd*(px-lvl)>=0: ev.append((0,1,'E',sd,px))
                        elif sd*(tgt-lvl)>=0 : ev.append((abs(lvl-px),1,'E',sd,lvl))
                    if pos:
                        sd=pos['sd']; stop=pos['stop']
                        if pos['armed']: stop=max(stop,pos['best']-pos['off']) if sd==1 else min(stop,pos['best']+pos['off'])
                        if sd*(stop-px)>=0: ev.append((0,0,'S',sd,px))
                        elif sd*(stop-tgt)>=0: ev.append((abs(px-stop),0,'S',sd,stop))
                        if not pos['tpd'] and part>0:
                            if sd*(px-pos['tp'])>=0: ev.append((0,2,'T',sd,px))
                            elif sd*(tgt-pos['tp'])>=0: ev.append((abs(pos['tp']-px),2,'T',sd,pos['tp']))
                    if not ev: break
                    _,_,k,sd,p=min(ev)
                    px=p
                    if k=='S': pos['pnl']+=pos['q']*sd*(p-sd*SLIP-pos['en']); out.append((b['to'][pos['j']],sd,pos['pnl']-2*COMM)); pos=None
                    elif k=='T':
                        pos['pnl']+=part*sd*(p-pos['en']);pos['q']-=part;pos['tpd']=True
                        if sd*(p-pos['best'])>0: pos['best']=p
                        if off: pos['armed']=True
                        if pos['q']<1e-9: out.append((b['to'][pos['j']],sd,pos['pnl']-2*COMM)); pos=None
                    else:
                        f=p+sd*SLIP
                        if pos: pos['pnl']+=pos['q']*pos['sd']*(f-pos['en']); out.append((b['to'][pos['j']],pos['sd'],pos['pnl']-2*COMM))
                        r=orders[sd][1]; g=geo[sd]
                        pos=dict(sd=sd,en=f,q=1.,best=p,armed=False,tpd=False,pnl=0.,j=j,stop=f-sd*g[0],tp=f+sd*g[1],off=g[2]); orders={}
                px=tgt
                if pos and pos['sd']*(px-pos['best'])>0: pos['best']=px
                if pos and off and pos['sd']*(pos['best']-pos['en'])>=geo[pos['sd']][1]: pos['armed']=True
        if pos and part<1 and ((pos['sd']==1 and b['h'][j]>=pos['tp']) or (pos['sd']==-1 and b['l'][j]<=pos['tp'])): pos['stop']=pos['en']
        a=M.a[j]
        for sg,sd in ((buy,1),(sell,-1)):
            if a==a and sg[j] and (pos is None or (pos['sd']!=sd and rev)):
                orders[sd]=(bc[j]+sd*(.125+dist*a),j); geo[sd]=(sl*a,sl*a*tpR,(off or 0)*a)
        for sd in list(orders):
            if j-orders[sd][1]>=3: del orders[sd]
    return out
if __name__=='__main__':
    D=load5()
    for tf,n1 in ((5,9000),(60,2500)):
        M=Mk(D,tf)
        for kw in (dict(sl=.1,tpR=1.5,off=1.5,part=.3),dict(sl=.6,tpR=1,off=.7,part=0),dict(sl=1.,tpR=2,off=None,part=1,rev=False),dict(sl=.4,tpR=2,off=1.,part=.5,F=60)):
            T=M.run(**kw); F=kw.pop('F',0); bo,so=gate(D,M.b,F,'Z'); a=M.a
            R=ref(D,M,(M.dc>=.5*a)&bo,(M.dc<=-.5*a)&so,M.b['c'],n1,kw['sl'],kw['tpR'],kw['off'],kw['part'],kw.get('rev',True),.25)
            m=len(R);X=np.array(R);Y=T[:m][:,[0,2,3]];print(tf,kw,F,m,'identical' if np.allclose(X,Y,atol=1e-6) else ('DIFF',np.flatnonzero(abs(X-Y).max(1)>1e-6)[:5],X[:,2].sum(),Y[:,2].sum()),flush=True)
    M=Mk(D,60);T=M.run(unit='PIPS',sl=15,tpR=3,off=160);T=M.run(unit='PIPS',sl=15,tpR=3,off=160)
    w=(T[:,0]>=pd.Timestamp('2026-09-21',tz='UTC').timestamp())&(T[:,0]<pd.Timestamp('2026-10-09',tz='UTC').timestamp())
    for nm,q in(('header window',T[w]),('2 years',T)): print(nm,'10oz net',round(q[:,3].sum()*10),'n',len(q),'PF',round(q[q[:,3]>0,3].sum()/-q[q[:,3]<0,3].sum(),2))
    for F in(60,240):
        b,z,p,c=gm(D,F); print('GM',F,'zone share',[round(float((z==v).mean()),2) for v in(1,0,-1)],'activ. div',len(np.unique(diverg(b['l'],fast(b),b['tc'])))-2)
