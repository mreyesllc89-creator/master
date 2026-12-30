import numpy as np, pandas as pd, glob, os
from numba import njit
W='/tmp/claude-0/s/747135661714/scratchpad/w'; C='/tmp/claude-0/s/747135661714/scratchpad/cal'
COMM=0.13; SLIP=0.05
def load5():
    f=C+'/all5.npz'
    if not os.path.exists(f):
        d=pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(W+'/*.pq'))]).groupby(level=0).agg(dict(o='first',h='max',l='min',c='last',s='median'))
        t=d.index.to_numpy(); et=pd.to_datetime(t,unit='s',utc=True).tz_convert('America/New_York')
        lm=et.hour*60+et.minute; wd=et.dayofweek
        keep=~((lm>=1020)&(lm<1080)) & ~((wd==4)&(lm>=1020)) & (wd!=5) & ~((wd==6)&(lm<1080))
        keep=np.asarray(keep)
        loc=et.normalize().tz_localize(None)+pd.to_timedelta(np.where(lm>=1080,18,-6),unit='h')
        ss=loc.tz_localize('America/New_York').tz_convert('UTC').as_unit('s').asi8
        np.savez(f,t=t[keep],ss=ss[keep],**{k:d[k].to_numpy()[keep] for k in 'ohlcs'})
    z=np.load(f); return {k:z[k] for k in z}
def bars(D,m):
    t,ss=D['t'],D['ss']; k=ss+(t-ss)//(m*60)*(m*60)
    i=np.r_[0,np.flatnonzero(np.diff(k))+1]; e=np.r_[i[1:],len(t)]
    return dict(to=k[i],tc=np.minimum(k[i]+m*60,ss[i]+23*3600),i=i,e=e,o=D['o'][i],h=np.maximum.reduceat(D['h'],i),l=np.minimum.reduceat(D['l'],i),c=D['c'][e-1])
def rma(x,n):
    r=np.full(len(x),np.nan); a=np.flatnonzero(~np.isnan(x))[0]
    r[a+n-1]=x[a:a+n].mean()
    for j in range(a+n,len(x)): r[j]=(r[j-1]*(n-1)+x[j])/n
    return r
def atr(b,n=14):
    pc=np.r_[np.nan,b['c'][:-1]]; tr=np.fmax(b['h']-b['l'],np.fmax(abs(b['h']-pc),abs(b['l']-pc))); return rma(tr,n)
def fast(b,n=14,s=2):
    d=np.r_[np.nan,np.diff(b['c'])]; u=rma(np.where(np.isnan(d),d,np.maximum(d,0)),n); v=rma(np.where(np.isnan(d),d,np.maximum(-d,0)),n)
    r=np.where(v==0,100.,100-100/(1+u/np.where(v==0,1,v))); r[np.isnan(u)]=np.nan
    return pd.Series(r).rolling(s).mean().to_numpy()
def vote(b): return np.sign(np.diff(fast(b),prepend=np.nan))
def diverg(x,y,tc,gap=24,life=5):
    n=len(x); live=np.zeros(n); piv=[]; id_=np.nan; since=10**9
    for j in range(n):
        since+=1
        if j>=4 and x[j-2]<min(x[j],x[j-1],x[j-3],x[j-4]):
            a,b_,c_=y[j-1],y[j-2],y[j-3]
            k=3 if (c_<=b_ and c_<=a) else 2 if b_<=a else 1
            tr=y[j-k]<y[j-k-1] and y[j-k]<y[j-k+1]
            ok=False
            if piv: ox,oy,oj=piv[-1]; ok=tr and x[j-2]<ox and y[j-k]>oy and j-oj<=gap
            id_=tc[j] if ok else 0; piv.append((x[j-2],y[j-k] if tr else np.nan,j)); since=0
        live[j]=id_ if since<life else 0
    return np.r_[np.nan,live[:-1]]
def gm(D,F,burst=.5,band=.5):
    b=bars(D,F); P=bars(D,F*3); K=bars(D,F*2); n=len(b['c'])
    vp=vote(P); ip=np.searchsorted(P['tc'],b['tc'],'right')-1   # last parent candle completed by this close
    p=np.where(ip>=0,vp[ip],np.nan)
    vk=vote(K); ik=np.searchsorted(K['to'],b['to'],'right')-2; c=np.where(ik>=0,vk[ik],np.nan)
    y=fast(b); up=diverg(b['l'],y,b['tc']); dn=diverg(-b['h'],-y,b['tc']); a=atr(b); f=np.diff(b['c'],prepend=np.nan)/a
    su=sd=0; last=0; anc=unit=np.nan; z=np.zeros(n)
    for j in range(n):
        bu=up[j]>su and f[j]>=burst; se=dn[j]>sd and f[j]<=-burst
        if bu: su=up[j]
        if se: sd=dn[j]
        q=1 if bu else -1 if se else 0
        if q: last=q; anc=b['c'][j]; unit=a[j]
        if last and unit==unit: z[j]=1 if b['c'][j]>anc+band*unit else -1 if b['c'][j]<anc-band*unit else 0
    return b,z,p,c
def gate(D,cb,F,g,cache={}):
    n=len(cb['c'])
    if F==0: return np.ones(n,bool),np.ones(n,bool)
    if F not in cache: cache[F]=gm(D,F)
    b,z,p,c=cache[F]; i=np.searchsorted(b['to'],cb['to'],'right')-2
    v=z if g=='Z' else p if g=='P' else c if g=='C' else np.where(p==c,p,0)
    v=np.where(i>=0,v[i],0); return v==1,v==-1
@njit
def _p(T,n,a,b,c,d,e,f):
    T[n,0]=a;T[n,1]=b;T[n,2]=c;T[n,3]=d;T[n,4]=e;T[n,5]=f
@njit
def _q(k,i,a,b,c,d):
    k[i,0]=a;k[i,1]=b;k[i,2]=c;k[i,3]=d
@njit(cache=True)
def sim(O,H,L,Cc,bi,be,bh,bl,bc,to,A,buy,sell,m5h,m5l,dist,sl,tp,off,act,part,beon,rev,valid,maxb,per,comm,slip,noskip):
    # all distances are per-bar arrays in price units. part: fraction closed at tp (1 = fixed target)
    n=len(bc); T=np.zeros((400000,6)); nt=0
    pos=0; ent=0.;rem=0.;pk=0.;ta=False;base=0.;tpl=0.;tdone=False;off_=0.;act_=0.;risk=0.;pnl=0.;ej=0;et=0.;hit=False
    PB=np.nan;PS=np.nan;pbj=0;psj=0
    lk=np.zeros((2,4)); closeN=False
    for j in range(n):
        for blk in range(bi[j],be[j],60):
            e=min(blk+60,be[j])
            if blk==bi[j]:
                if not noskip and not closeN:
                    if pos==0 and PB!=PB and PS!=PS: break
                    lo=bl[j];hi=bh[j]
                    q=not(hi>=PB or lo<=PS)
                    if q and pos!=0:
                        st=max(base,pk-off_) if (pos==1 and ta) else min(base,pk+off_) if (pos==-1 and ta) else base
                        if pos==1:
                            np_=max(pk,hi); q=lo>st and (tdone or part<=0 or hi<tpl) and not(np_-ent>=act_ and lo<=np_-off_)
                            if q: pk=np_; ta=ta or pk-ent>=act_
                        else:
                            np_=min(pk,lo); q=hi<st and (tdone or part<=0 or lo>tpl) and not(ent-np_>=act_ and hi>=np_+off_)
                            if q: pk=np_; ta=ta or ent-pk>=act_
                    if q: break
            for i in range(blk,e):
                o=O[i];h=H[i];l=L[i];c=Cc[i]
                if closeN:
                    closeN=False
                    if pos!=0:
                        x=o-pos*slip; pnl+=rem*(pos*(x-ent)); _p(T,nt,et,to[j],pos,pnl-2*comm,risk,4);nt+=1;pos=0
                if h-o<o-l: pts=(o,o,h,l,c)
                else: pts=(o,o,l,h,c)
                for g in range(5):
                    if g<2: cur=o;b=o;d=1 if g==0 else -1
                    else:
                        cur=pts[g-1];b=pts[g]
                        if b==cur: continue
                        d=1 if b>cur else -1
                    while True:
                        best=1e18;k=0
                        Eo=PB if d==1 else PS
                        if Eo==Eo and pos!=d:
                            best=max(0.,d*(Eo-cur));k=1
                        if pos==d and not tdone and part>0:
                            x=max(0.,d*(tpl-cur))
                            if x<best: best=x;k=2
                        if pos==-d:
                            st=base
                            if ta: st=max(base,pk-off_) if pos==1 else min(base,pk+off_)
                            x=max(0.,d*(st-cur))
                            if x<=best: best=x;k=3
                        if k==0 or best>d*(b-cur)+1e-12: break
                        cur=cur+d*best
                        if k==1:
                            f=cur+d*slip
                            if pos!=0: pnl+=rem*(pos*(f-ent)); _p(T,nt,et,to[j],pos,pnl-2*comm,risk,3);nt+=1
                            pos=d;ent=f;rem=1.;pk=cur;ta=False;q_=0 if d==1 else 1
                            risk=lk[q_,0];base=f-d*risk;tpl=f+d*lk[q_,1];off_=lk[q_,2];act_=lk[q_,3];tdone=False;pnl=0.;ej=j;et=to[j];hit=False
                            PB=np.nan;PS=np.nan
                        elif k==2:
                            tdone=True;pnl+=part*(pos*(cur-ent));rem-=part
                            if rem<=1e-9: _p(T,nt,et,to[j],pos,pnl-2*comm,risk,1);nt+=1;pos=0
                        else:
                            x=cur-pos*slip;pnl+=rem*(pos*(x-ent));_p(T,nt,et,to[j],pos,pnl-2*comm,risk,5 if ta else 6 if hit else 2);nt+=1;pos=0
                    if pos==d and d*(b-pk)>0:
                        pk=b
                    if pos!=0 and pos*(pk-ent)>=act_: ta=True
        # ---- chart bar close ----
        if pos!=0 and beon and part<1 and not hit:
            if (pos==1 and bh[j]>=tpl) or (pos==-1 and bl[j]<=tpl): hit=True;base=ent
        a=A[j]
        if a==a:
            if buy[j] and pos!=1 and (pos==0 or rev): PB=bc[j]+0.125+dist[j];pbj=j;_q(lk,0,sl[j],tp[j],off[j],act[j])
            if sell[j] and pos!=-1 and (pos==0 or rev): PS=bc[j]-0.125-dist[j];psj=j;_q(lk,1,sl[j],tp[j],off[j],act[j])
        if valid>0:
            if PB==PB and j-pbj>=valid: PB=np.nan
            if PS==PS and j-psj>=valid: PS=np.nan
        if maxb>0 and pos!=0 and j-ej>=maxb: closeN=True
        if nt>399000: break
    return T[:nt]
class Mk:
    def __init__(s,D,tf):
        s.D=D;s.tf=tf;s.b=bars(D,tf);s.a=atr(s.b);s.dc=np.diff(s.b['c'],prepend=np.nan);s.g={}
    def run(s,burst=.5,dist=.25,F=0,g='Z',unit='ATR',sl=.1,tpR=1.5,off=1.5,act=None,part=.3,beon=True,rev=True,valid=3,maxb=0,comm=COMM,slip=SLIP,noskip=False,side=0):
        b=s.b;a=s.a;n=len(a);k=(F,g)
        if k not in s.g: s.g[k]=gate(s.D,b,F,g)
        bo,so=s.g[k];u=a if unit=='ATR' else np.full(n,.1)
        S=u*sl;T=S*tpR;off_=u*off if off else np.full(n,1e9);ac=T if act is None else u*act
        if not off: ac=np.full(n,1e9)
        if part>=1 and act is None: off_=np.full(n,1e9);ac=off_
        D=s.D
        return sim(D['o'],D['h'],D['l'],D['c'],b['i'],b['e'],b['h'],b['l'],b['c'],b['to'].astype(float),a,(s.dc>=burst*a)&bo&(side>=0),(s.dc<=-burst*a)&so&(side<=0),b['h'],b['l'],a*dist,S,T,off_,ac,part,beon,rev,valid,maxb,0,comm,slip,noskip)
CUT=[pd.Timestamp(x,tz='UTC').timestamp() for x in ('2025-01-01','2025-07-01','2026-01-01','2026-07-01','2027-01-01')]
def stats(T):
    p=T[:,3];r=p/T[:,4];h=np.searchsorted(CUT,T[:,0],'right')-1
    o={'n':len(p),'net':p.sum(),'pf':p[p>0].sum()/max(1e-9,-p[p<0].sum()),'win':100*(p>0).mean() if len(p) else 0,'R':r.sum(),'long':p[T[:,2]>0].sum(),'short':p[T[:,2]<0].sum()}
    e=np.r_[0,p.cumsum()];o['dd']=(np.maximum.accumulate(e)-e).max()
    for i in range(4):
        q=p[h==i];o[f'n{i}']=len(q);o[f'net{i}']=q.sum();o[f'pf{i}']=q[q>0].sum()/max(1e-9,-q[q<0].sum());o[f'R{i}']=r[h==i].sum()
    return o
