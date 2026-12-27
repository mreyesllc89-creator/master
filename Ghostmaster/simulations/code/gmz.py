import numpy as np
from numba import njit
@njit(cache=True)
def rma(x,n):
    o=np.full(len(x),np.nan);i=0
    while np.isnan(x[i]): i+=1
    o[i+n-1]=x[i:i+n].mean()
    for k in range(i+n,len(x)): o[k]=(o[k-1]*(n-1)+x[k])/n
    return o
@njit(cache=True)
def legs(x,y,gap,life):
    n=len(x);live=np.zeros(n,np.int64);pi=-1;px=0.;py=np.nan;idv=0
    for i in range(4,n):
        if x[i-2]<min(x[i],x[i-1],x[i-3],x[i-4]):
            a,b,c=y[i-1],y[i-2],y[i-3];k=3 if c<=b and c<=a else 2 if b<=a else 1
            t=y[i-k]<y[i-k-1] and y[i-k]<y[i-k+1]
            ok=pi>=0 and t and x[i-2]<px and y[i-k]>py and i-pi<=gap
            pi=i;px=x[i-2];py=y[i-k] if t else np.nan;idv=i if ok else 0
        live[i]=idv if pi>=0 and i-pi<life else 0
    r=np.zeros(n,np.int64);r[1:]=live[:-1];return r
@njit(cache=True)
def zone(c,a,ch,U,D,burst,band):
    n=len(c);z=np.zeros(n,np.int64);last=np.zeros(n,np.int64);lev=np.full(n,np.nan);new=np.zeros(n,np.bool_);su=sd=0;an=un=np.nan;q=0
    for i in range(n):
        f=ch[i]/a[i];p=0
        if U[i]>su and f>=burst: su=U[i];p=1
        elif D[i]>sd and f<=-burst: sd=D[i];p=-1
        if p!=0: an=c[i];un=a[i];q=p;new[i]=True
        last[i]=q;lev[i]=an
        if an==an: z[i]=1 if c[i]>an+band*un else -1 if c[i]<an-band*un else 0
    return z,last,lev,new
def params(mk,tf):
    m=int(tf);r,s,bu,ba=14,2,.5,.5
    if mk=='BTC':
        if m in(15,30): r=7
        if m in(10,20): s=1
        if m==5: ba=1.
    if mk=='XAU':
        if m==10: r=7
        if m in(5,15): bu=.25
        if m==20: ba=1.
    return r,s,bu,ba
def ghost(o,h,l,c,rl,sm,burst,band):
    ch=np.diff(c,prepend=np.nan);up=rma(np.where(np.isnan(ch),np.nan,np.maximum(ch,0)),rl);dn=rma(np.where(np.isnan(ch),np.nan,np.maximum(-ch,0)),rl)
    with np.errstate(all='ignore'): r=np.where(dn==0,100.,np.where(up==0,0.,100-100/(1+up/dn)))
    r[np.isnan(up)]=np.nan
    y=r.copy() if sm==1 else np.r_[np.full(sm-1,np.nan),sum(r[i:len(r)-sm+1+i] for i in range(sm))/sm]
    pc=np.r_[np.nan,c[:-1]];tr=np.where(np.isnan(pc),h-l,np.fmax(h-l,np.fmax(abs(h-pc),abs(l-pc))));a=rma(tr,14)
    return zone(c,a,ch,legs(l,y,24,5),legs(-h,-y,24,5),burst,band)
