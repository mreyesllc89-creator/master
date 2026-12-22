# run.py MARKET STRAT TF MODE PERIOD [workers]
import sys,os,time,importlib,numpy as np
mk,st,tf,mode,per=sys.argv[1:6];wk=int(sys.argv[6]) if len(sys.argv)>6 else 1
R=os.path.dirname(os.path.abspath(__file__));W=f'{R}/ws{5 if int(tf)>=15 and mk!="XAU" and st not in("xpw","xpw23","amvi") and not os.environ.get("FINE") else ""}_{"PAXGI" if mk=="PAXG" and per=="is" else mk}/';sys.path.insert(0,W);os.chdir(W)
out=f'{R}/{os.environ.get("RES","res")}/{mk}_{mode}_{per}';os.makedirs(out,exist_ok=True)
SL='XAU' if mk=='XAU' else 'BTC'
fn=f'{out}/calib_{st}_{SL}_{tf}.parquet'
if os.path.exists(fn): sys.exit()
T=lambda y,m,d:int(np.datetime64(f'{y}-{m:02d}-{d:02d}','s').astype(int))
win={'is':(T(2024,1,1),T(2026,1,1)),'m1':(T(2025,7,1),T(2026,1,1)),'oos':(T(2026,1,1),T(2026,12,1)),'xoos':(T(2026,3,2),T(2026,12,1))}[per]
import fgf
from numba import njit
C=importlib.import_module('calib_'+st);fee=(3e-4 if mk=='PAXG' and per=='is' else 1e-4) if mk in('PAXG','XAU') else 5e-4
if st=='xpw': import run_tf;run_tf.WINDOWS[SL]=win
else:
    M=importlib.import_module(st);M.WINDOWS[SL]=win
    if isinstance(M.COSTS,dict): M.COSTS['ours'][SL]=(0.0,fee)+M.COSTS['ours'][SL][2:]
if st=='trsi': M.LOT_STEP['XAU']=1e-6
if hasattr(C,'_cache_keys') and st!='apex': C._cache_keys=lambda *a,**k:None
if mk=='PAXG':
    for n in('FLOOR_PCT','TRAIL_D','TRAIL_R'):
        d=getattr(C,n,None)
        if d:
            for k in list(d):
                if k=='XAU': d['BTC']=d[k]
                elif k[0]=='XAU': d[('BTC',k[1])]=d[k]
@njit
def brk(armed,at,lev,val,h,l,tc):
    n=len(h);nh=np.zeros(n,np.bool_);nl=np.zeros(n,np.bool_);ep=-1.;top=0.;bot=0.
    for i in range(n):
        if not armed[i]: continue
        if ep!=at[i]:
            ep=at[i];m=tc[i]>at[i];top=max(lev[i],h[i] if m else val[i]);bot=min(lev[i],l[i] if m else val[i]);continue
        nh[i]=h[i]>top+.005;nl[i]=l[i]<bot-.005
        top=max(top,h[i]);bot=min(bot,l[i])
    return nh,nl
_c={}
def fresh(sp,s,e):
    F={k:v for k,v in sp.items() if k in fgf.DEFAULTS and v is not None};F['fgfOn']=True;k=(repr(sorted(F.items(),key=str)),s,e)
    if k not in _c:
        p=fgf.fgf_permissions(SL,tf,s,e,F);b=fgf._bars(SL,tf);ix=p.index.to_numpy()
        nh,nl=brk(p.armed.to_numpy(bool),p.sigAt.to_numpy(float),p.level.to_numpy(float),p.value.to_numpy(float),b['high'][ix].astype(float),b['low'][ix].astype(float),b['t_close'][ix].astype(float))
        _c[k]=(nh,nl) if mode=='with' else (nl,nh)
    return _c[k]
if mode!='off':
    A=np.ascontiguousarray
    if st=='xpw':
        o=C.gate
        def g(S,perm,fgfOn,blk):
            fb,fs=fresh({},*win);B,S_=perm if (fgfOn and perm is not None) else (np.ones(len(fb),bool),np.ones(len(fs),bool))
            r=dict(o(S,(A(B&fb),A(S_&fs)),True,blk));r['filter_on']=bool(fgfOn);return r
        C.gate=g
    else: o=M.prepare
    def prep(pair,t,sp=None,*a,**k):
        P=o(pair,t,sp,*a,**k) if sp is not None else o(pair,t,*a,**k)
        fb,fs=fresh(sp or {},P['start'],P['end']) if 'start' in P else fresh(sp or {},*win)
        P=dict(P)
        if st=='amvi':
            assert len(P['dirUp'])==len(fb);P['dirUp']=P['dirUp']&fb;P['dirDn']=P['dirDn']&fs;return M._finish_P(P)
        if st=='fgds':
            op=P['diag']['open_']
            for rb,rs,kb,ks,x_,y_ in(('buyEdge','sellEdge',P['buyOk'],P['sellOk'],'eB1','eS1'),('confEdgeB','confEdgeS',P['confBuy'],P['confSell'],'eB2','eS2'),('newBuy','newSell',op,op,'eB3','eS3')):
                P[x_],P[y_]=latch(np.asarray(P[rb],bool),np.asarray(P[rs],bool),np.asarray(kb,bool),np.asarray(ks,bool),fb,fs)
            P['gated']=True;return P
        if st=='xpw23': P['nLong']=A(np.where(fb,P['nLong'],0));P['nShort']=A(np.where(fs,P['nShort'],0))
        a_,b_=('buyOk','sellOk') if 'buyOk' in P else('buy_ok','sell_ok')
        assert len(P[a_])==len(fb);P[a_]=A(P[a_]&fb);P.update({b_:A(P[b_]&fs)} if b_ in P else {});return P
    if st!='xpw': M.prepare=prep
@njit
def latch(B,S,kb,ks,fb,fs):
    n=len(fb);x=np.zeros(n,np.bool_);y=np.zeros(n,np.bool_);w=0
    for i in range(n):
        if B[i]: w=1
        elif S[i]: w=-1
        if (w>0 and not kb[i]) or (w<0 and not ks[i]): w=0
        if w>0 and fb[i]: x[i]=True;w=0
        elif w<0 and fs[i]: y[i]=True;w=0
    return x,y
if __name__=='__main__':
    t0=time.time();frac=float(os.environ.get('FRAC','1'))
    if frac<1 and st!='apex':
        n=len(C.SIGNALS if hasattr(C,'SIGNALS') else C.signals(SL,tf));ix=sorted(int(i) for i in np.random.default_rng(1).permutation(n)[:max(6,int(n*frac))])
        df,_=C.run_cell(SL,tf,workers=wk,sig_idx=ix,write=False,verbose=False);df.to_parquet(fn+'.tmp');os.replace(fn+'.tmp',fn)
    else: C.run_cell(SL,tf,workers=wk,out_dir=out,verbose=bool(os.environ.get('V')))
    open(f'{R}/done.log','a').write(f'{mk} {st} {tf} {mode} {per} {time.time()-t0:.0f}s\n')
