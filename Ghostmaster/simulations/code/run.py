# run.py MARKET STRAT TF[,TF] [preset gm-file]   -> res/<job>.parquet (trades) + .json (placebo)
import sys,os,re,json,time,importlib,traceback,numpy as np,pandas as pd
mk,st,tfs=sys.argv[1:4];preset=sys.argv[4] if len(sys.argv)>4 else ''
H=os.path.dirname(os.path.abspath(__file__));W=f'{H}/ws_{mk}';sys.path[:0]=[W,H];os.chdir(W)
import gmz,fgf
SL='XAU' if mk=='XAU' else 'BTC';T=lambda s:int(np.datetime64(s,'s').astype(int))
W0,W1=(T('2026-03-02'),T('2026-12-01')) if mk=='XAU' else (T('2024-01-01'),T('2026-11-30'))
if st=='amvi' and mk!='XAU': W0=T('2024-07-15')
R_='/home/user/master/';NS=int(os.environ.get('NS','200'))
GM={'amvi':'AMVI_Full_MTF_Strategy_GM.pine','apex':'ApexForge_Flow_Resonance_Strategy_GM.pine','danny':'DannyPhantomFX_V10_21_1_LiveSafe_GM.pine','fgds':'FlashGold_Direction_Strategy_GM.pine','fgv5':'FlashGold_v5_Strategy_BTCUSD_GM.pine','gvl':'GVLiveV2_Polymarket_PreCandle_Strategy_GM.pine','hrd':'HRD_Full_Divergence_Strategy_v1_03_GM.pine','trsi':'Triple_RSI_Pullback_Strategy_GM.pine','xpw23':'xpw_orientation_tdi_v2.8_strategy_GM.pine','xpwtp':'xpw_orientation_tdi_v2.8_strategy_trailtp_GM.pine','xpw24':'xpw_orientation_tdi_v2.4_strategy_GM.pine'}
gmfile=R_+'Ghostmaster/'+(preset or GM[st])
def inputs(f):
    o={}
    for l in open(f):
        m=re.match(r'^(?:(?:simple|int|float|bool|string)\s+)*(\w+)\s*=\s*input(?:\.(\w+))?\((.*)',l)
        if not m or m[1].startswith('gm') and st!='gvl' or m[2] in('color','source'): continue
        if m[1].startswith('gm'): continue
        a=m[3].strip()
        s=re.match(r'"([^"]*)"',a)
        if s: v=s[1]
        else:
            t=re.match(r'[^,)]+',a)[0].strip()
            if t in('true','false'): v=t=='true'
            else:
                try: v=float(t);v=int(v) if m[2]=='int' or (re.fullmatch(r'-?\d+',t) and m[2]!='float') else v
                except ValueError: continue
        o[m[1]]=v
    return o
X=st.startswith('xpw') and st!='xpw23'
def xpwd():
    import xpw
    return xpw.DEFAULTS
if X:
    import calib_xpw as C,sweep_core as sc,run_tf,engine,xpw;run_tf.WINDOWS[SL]=(W0,W1);KEYS=set(engine.DEFAULTS)|set(xpw.DEFAULTS);D={**xpw.DEFAULTS,**engine.DEFAULTS}
else:
    fee=5e-4 if mk in('BTC','ETH','SOL') else 1.5e-4 if mk=='PAXG' else 1e-4
    MM=[importlib.import_module(st)]+([importlib.import_module(st+'_gm')] if st in('fgv5','gvl') else [])
    for M in MM:
        M.WINDOWS[SL]=(W0,W1);
        if isinstance(M.COSTS,dict): M.COSTS['ours'][SL]=(0.0,fee)+M.COSTS['ours'][SL][2:]
        if st=='trsi': M.LOT_STEP['XAU']=1e-6
        if st=='trsi': M.LOT_STEP['BTC']=1e-6
    M=MM[0];D=dict(M.DEFAULTS) if st!='xpw23' else {**xpwd(),**fgf.DEFAULTS,**M.X_DEFAULTS}
orig=fgf.fgf_permissions;MODE='gm'
def perms(pair,tf,start,end,params=None):
    if MODE!='gm' or not (params or {}).get('fgfOn',True): return orig(pair,tf,start,end,params)
    b=fgf._bars(pair,str(tf));tc=b['t_close'];w0=int(np.searchsorted(tc,start,'left'));w1=int(np.searchsorted(tc,end,'right'))
    z,q,lv,nw=gmz.ghost(*[np.asarray(b[k],float) for k in('open','high','low','close')],*gmz.params(mk,tf));s=slice(w0,w1);z,q,lv,nw=z[s],q[s],lv[s],nw[s]
    return pd.DataFrame(dict(t_close=tc[s],buyOk=z==1,sellOk=z==-1,level=lv,open_=~np.isnan(lv),sigDir=q,newSig=nw,sigOk=(z!=0)&(z==q),zone=z),index=np.arange(w0,w1))
fgf.fgf_permissions=perms
AL={'apxTrailOn','apxTrailAct','apxTrailOff','apxUseTarget','apxBlkClose','apxInv'}
def keep(f):
    i=inputs(f);out={};drop=[]
    if st=='hrd': al=M._ALIASES
    else: al={}
    for k,v in i.items():
        k2=al.get(k,k)
        if k in('fgfShowBg','fgfShowLv','fgfShowTbl','fgfTblPos','lsCloseOnly','lsGuard') or k.startswith('fgs'): continue
        if (k2 in D) if not X else (k in KEYS):
            d=D[k2] if k2 in D else None
            if k2 in('startTime','endTime'): continue
            if isinstance(d,float) and isinstance(v,int) and not isinstance(v,bool): v=float(v)
            out[k2]=v
        else: drop.append(k)
    return out,drop
src=json.load(open(H+'/src.json'))
def ret(t):
    g=(t.pnl_gross/(t.qty*t.entry_px) if 'pnl_gross' in t else t.dir*(t.exit_px-t.entry_px)/t.entry_px).to_numpy(float)
    et=t.entry_time.to_numpy(float);f=np.full(len(t),5e-4 if mk in('BTC','ETH','SOL') else 1e-4)
    if mk=='PAXG': f=np.where(et<T('2026-01-01'),3e-4,1e-4)
    return 100*(g-f*(1+(t.exit_px/t.entry_px).to_numpy(float))),100*g
def frame(t,mode,tf):
    r,g=ret(t);w=(t.qty*t.entry_px).to_numpy(float) if 'qty' in t else np.ones(len(t))
    return pd.DataFrame(dict(mk=mk,st=st,preset=preset,tf=int(tf),mode=mode,time=t.entry_time.to_numpy('int64'),dir=t.dir.to_numpy(),entry=t.entry_px.to_numpy(float),exit=t.exit_px.to_numpy(float),xtime=t.exit_time.to_numpy('int64') if 'exit_time' in t else 0,r=r,gross=g))
def shifts(n): return np.random.default_rng(11).integers(int(.05*n),int(.95*n),NS)
def go(tf):
    global MODE
    pg,dg=keep(gmfile);po,do=keep(R_+src[os.path.relpath(gmfile,R_+'Ghostmaster')]);out=[];info=dict(drop=dg)
    po['fgfOn']=True
    if X:
        v24=st=='xpw24';sp={k:v for k,v in pg.items() if k in xpw.DEFAULTS}
        if v24: sp.update(actDL='exit only',actDS='exit only',actEnd='exit only',actInf='off')
        else: assert all(sp.get(k)==xpw.DEFAULTS[k] for k in sp)
        old=C.signal_params;C.signal_params=lambda s:sp
        S=C.signal_arrays(SL,tf,{});B=C.load_bars(SL,tf,S['rows'],S['t_close']);sub=sc.sub_bars(SL,tf,B['rows']);mo=1 if v24 else pg['maxOpen'];pr=[None]
        def sim(pm):
            g=C.gate(S,pm,pm is not None,True)
            v=dict(o=B['o'],h=B['h'],l=B['l'],c=B['c'],goL=g['goL'],goS=g['goS'],nL=S['nL'],nS=S['nS'],cL=g['cL'],cS=g['cS'],maxOpen=mo,pyr=1 if v24 else g['pyr'],mt=g['mt'],tol=g['tol'],cap=g['cap'],ocap=max(mo,S['maxn'])+2,inv=False)
            r=sc.run_cfg(v,dict(trailOn=pg['trailOn'],trailUnit=pg['trailUnit'],trailAct=pg['trailAct'],trailOff=pg['trailOff'],slOn=pg['slOn'],slDist=pg['slDist']),'mag',sub=sub,inv=False)
            return pd.DataFrame(dict(dir=r['dir'],entry_px=r['epx'],exit_px=r['xpx'],entry_time=B['t_close'][r['erow']],exit_time=B['t_close'][r['xrow']]))
        def pm_of(m):
            global MODE
            MODE=m;p=perms(SL,tf,W0,W1,{});return np.array(p.buyOk,bool),np.array(p.sellOk,bool)
        g=pm_of('gm');out=[frame(sim(g),'gm',tf),frame(sim(None),'off',tf),frame(sim(pm_of('old')),'old',tf)]
        shf=lambda k:sim((np.roll(g[0],k),np.roll(g[1],k)));n=len(g[0])
    else:
        def once(Mx,p,m):
            global MODE
            MODE=m
            for c in('_PERM','_DIR'):
                if hasattr(Mx,c): getattr(Mx,c).clear()
            if st=='apex': Mx._CACHE.clear()
            if st=='trsi': Mx._CACHE['perm'].clear()
            pp={k:v for k,v in p.items() if k not in('path','cost')};pp.update(path='mag',cost='ours')
            x={}
            if hasattr(Mx,'split_params'): pp,x=Mx.split_params(pp)
            elif st=='amvi': x={k:v for k,v in pp.items() if k in Mx.SIM_KEYS};pp={k:v for k,v in pp.items() if k in Mx.PREP_KEYS}
            elif st=='fgds': x={k:v for k,v in pp.items() if k not in Mx.PREP_DEFAULTS};pp={k:v for k,v in pp.items() if k in Mx.PREP_DEFAULTS}
            P=Mx.prepare(SL,tf,pp);return P,x
        tr=lambda Mx,P,x:(lambda R:(Mx.trades if hasattr(Mx,'trades') else Mx.trades_frame)(P,R[0] if st=='apex' else R))(Mx.simulate(P,x) if st!='hrd' else Mx.simulate(P,x or None))
        Mg=MM[-1];P,x=once(Mg,pg,'gm');t0=tr(Mg,P,x);out.append(frame(t0,'gm',tf))
        P2,x2=once(M,{**pg,'fgfOn':False},'gm')
        if st not in('amvi','fgds'): out.append(frame(tr(M,P2,x2),'off',tf))
        P3,x3=once(M,po,'old');out.append(frame(tr(M,P3,x3),'old',tf))
        base=perms;z=None;MODE='gm'
        a,b=('buyOk','sellOk') if 'buyOk' in P else('buy_ok','sell_ok');cc=np.ascontiguousarray
        if st=='amvi': n=len(P['dirUp'])
        else: n=len(P[a])
        def shf(k):
            if st=='fgds':
                q=orig_p(SL,tf);p=q.copy()
                for c in('buyOk','sellOk','level','open_','sigDir','newSig','sigOk'): p[c]=np.roll(q[c].to_numpy(),k)
                fgf.fgf_permissions=lambda *aa,**kk:p
                try: Q=Mg.prepare(SL,tf,{kk:v for kk,v in pg.items() if kk in Mg.PREP_DEFAULTS})
                finally: fgf.fgf_permissions=perms
            else:
                Q=dict(P);Q.pop('_cap',None)
                if st=='amvi': Q['dirUp']=np.roll(P['dirUp'],k);Q['dirDn']=np.roll(P['dirDn'],k);Q=Mg._finish_P(Q)
                else:
                    Q[a]=cc(np.roll(P[a],k))
                    if b in P: Q[b]=cc(np.roll(P[b],k))
            return tr(Mg,Q,x)
        orig_p=lambda s,t:_q
        if st=='fgds':
            cap=[];
            fgf.fgf_permissions=lambda *aa,**kk:cap.append(perms(*aa,**kk)) or cap[-1]
            Mg.prepare(SL,tf,{kk:v for kk,v in pg.items() if kk in Mg.PREP_DEFAULTS});fgf.fgf_permissions=perms;_q=cap[-1]
    f0=frame(shf(0),'gm',tf);assert len(f0)==len(out[0]) and np.allclose(f0.r,out[0].r),'zero shift differs'
    pl=[]
    for k in shifts(n):
        r=ret(shf(int(k)))[0];pl.append([len(r),float(r.sum())])
    info.update(mk=mk,st=st,preset=preset,tf=int(tf),bars=int(n),placebo=pl);return pd.concat(out),info
if __name__=='__main__':
    for tf in tfs.split(','):
        fn=f'{H}/res/{mk}_{st}_{tf}_{os.path.basename(preset)[:-5]}'
        if os.path.exists(fn+'.json'): continue
        t=time.time()
        try:
            d,i=go(tf);d.to_parquet(fn+'.parquet');json.dump(i,open(fn+'.json','w'))
            s=' '.join(f"{m}:{len(g)}/{g.r.sum():.0f}%" for m,g in d.groupby('mode'));print(mk,st,tf,preset[-30:],s,'placebo beats %.0f%%'%(100*np.mean([p[1]>=d[d['mode']=='gm'].r.sum() for p in i['placebo']])) if NS else '',i['drop'] if NS<20 else '',f'{time.time()-t:.0f}s',flush=True)
        except Exception as e: print('FAIL',mk,st,tf,preset[-30:],repr(e)[:300],flush=True);traceback.print_exc()
