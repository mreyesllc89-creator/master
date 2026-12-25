"""Sceptic part 3: direction-restricted hold-out, the 'D helps' marginal vs the off control's loss, the per-best verdict table,
zone/duration stability, the amvi BTC 60 normal-vs-inverted entry overlap."""
import json, os, sys
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/'
HERE = os.path.dirname(os.path.abspath(__file__))
for p_ in (W, W + 'fgft'): sys.path.insert(0, p_)
import calib_analyze as CA
import calib_fgft as R
R.install_perm_cache()
S = json.load(open(W + 'out/fgft_summary.json')); S1 = json.load(open(os.path.join(HERE, 's1_out.json')))
HOSTS = ('xpw', 'xpw23', 'apex', 'hrd', 'danny', 'gvl', 'fgds', 'amvi', 'fgv5', 'trsi'); CELLS = [(p, t) for p in ('BTC', 'XAU') for t in ('15', '60', '240')]
MIN_TR = 30; OUT = {}
def load(host, pair, tf):
    df = pd.read_parquet(W + f'out/calib_fgft_{host}_{pair}_{tf}.parquet').reset_index(drop=True)
    df['on'] = df.p_fgfOn.astype(bool); df['inv'] = df.p_inv.astype(bool)
    df['blk'] = df.p_blkClose.map(lambda v: 'none' if v is None or (isinstance(v, float) and np.isnan(v)) else str(bool(v)))
    df['worst'] = np.minimum(df.h1r_pct, df.h2r_pct); df['elig'] = (df.h1_trades >= MIN_TR) & (df.h2_trades >= MIN_TR)
    df['sig'] = (df.trades.astype(str) + '|' + df.net_pct.round(6).astype(str) + '|' + df.h1r_pct.round(6).astype(str) + '|' + df.h2r_pct.round(6).astype(str))
    df['dur'] = np.where(df.p_fgfLast == 'Until next signal', 'Until', df.p_fgfLast.astype(str) + ' ' + df.p_lastLen.fillna(0).astype(int).astype(str))
    return df
def blocks(df):
    out = []
    for inv in (False, True):
        off = df[(~df.on) & (df.inv == inv)]
        if not len(off): continue
        o = off.iloc[0]
        for blk in sorted(df[df.on & (df.inv == inv)].blk.unique()):
            g = df[df.on & (df.inv == inv) & (df.blk == blk) & (df.p_fgfCheck == 'Tick')].copy()
            g['d_h1'] = g.h1r_pct - o.h1r_pct; g['d_h2'] = g.h2r_pct - o.h2r_pct
            g['cons'] = (g.d_h1 > 0) & (g.d_h2 > 0) & (g.h1r_pct > 0) & (g.h2r_pct > 0) & g.elig
            out.append((inv, blk, o, g))
    return out

# ---------------------------------------------------------------- 1. amvi BTC 60: the forward hold-out restricted to the pick's direction
print('== 1. amvi BTC 60: hold-outs with the pool restricted to ONE direction (the pick is normal)')
df = load('amvi', 'BTC', '60'); pool = df[~df.sig.duplicated(keep='first')]; el = pool[pool.elig]
top = el.sort_values('h1r_pct', ascending=False, kind='mergesort').head(40)
pos = top[top.h2r_pct > 0]
print(f'   pooled (as rule C ran it): top-40 by h1 has {len(pos)} with h2 > 0, of which inverted-direction settings: {int(pos.inv.sum())}, normal: {int((~pos.inv).sum())}; sum of positive h2 from inverted {pos[pos.inv].h2r_pct.sum():.2f} vs normal {pos[~pos.inv].h2r_pct.sum():.2f}')
for inv in (False, True):
    e = el[el.inv == inv]
    for fwd in (True, False):
        r_ = CA.holdout(e, np.random.default_rng(CA.SEED), fwd)
        print(f"   {'inverted' if inv else 'normal  '} only (eligible {len(e)}): {'forward' if fwd else 'reverse'} {'PASS' if r_['pass'] else 'fail'}: mean {r_.get('mean')} q95 {r_.get('q95')} share_pos {r_.get('share_pos')} {r_.get('why', '')}")
        OUT[f'holdout_{"inv" if inv else "norm"}_{"fwd" if fwd else "rev"}'] = r_

# ---------------------------------------------------------------- 2. entry overlap: the normal pick vs the inverted best of the same cell
print('\n== 2. amvi BTC 60: entries shared by the normal pick (fgfTf 15 off Candles 1) and the inverted best (fgfTf 60 follow Minutes 240 inv)')
H = R.get_host('amvi'); shared = H.warm('BTC', '60')
def amvi_tr(praw):
    p = R.normalize('amvi', praw); sig = {k: p[k] for k in R.FILTER_DIMS}
    P = H.prepare('BTC', '60', sig, shared); pp = H.host_p(True, p['inv'], None, 'BTC', '60')
    X = H.C.exit_params({k: pp[k] for k in H.C.EXIT_DIMS}, 'BTC', '60', 'mag', 'ours'); Rr = H.M.simulate(P, X)
    t = H.M.trades(P, Rr); H.clear_setting_caches(); return t
A = amvi_tr(dict(fgfOn=True, fgfTf='15', zoneMode='off', fgfLast='Candles', lastLen=1, fgfCheck='Tick', inv=False, blkClose=None))
B = amvi_tr(dict(fgfOn=True, fgfTf='60', zoneMode='follow', fgfLast='Minutes', lastLen=240, fgfCheck='Tick', inv=True, blkClose=None))
Dn = amvi_tr(dict(fgfOn=True, fgfTf='60', zoneMode='default', fgfLast='Until next signal', lastLen=None, fgfCheck='Tick', inv=True, blkClose=None))
A['r'] = A.pnl / A.eq_before; B['r'] = B.pnl / B.eq_before; Dn['r'] = Dn.pnl / Dn.eq_before
m = A.merge(B, on='entry_time', suffixes=('_n', '_i'))
print(f'   pick {len(A)} trades, inverted best {len(B)} trades; shared entry bars {len(m)}; on them dir equal? {(m.dir_n == m.dir_i).mean():.2f} (0 = opposite sides as expected)')
print(f"   shared entries: pick sum r {m.r_n.sum()*100:+.2f} %, inverted sum r {m.r_i.sum()*100:+.2f} %; pick-only entries ({len(A)-len(m)}) sum {A[~A.entry_time.isin(m.entry_time)].r.sum()*100:+.2f} %; inverted-only entries ({len(B)-len(m)}) sum {B[~B.entry_time.isin(m.entry_time)].r.sum()*100:+.2f} %")
print(f"   exit kinds pick: {A.exit_kind.value_counts().to_dict()} | inverted best: {B.exit_kind.value_counts().to_dict()}")
m2 = A.merge(Dn, on='entry_time', suffixes=('_n', '_i'))
print(f'   pick vs the file-default inverted setting ({len(Dn)} tr, +1.81/+1.80): shared entries {len(m2)}; pick sum there {m2.r_n.sum()*100:+.2f} %, default-inverted sum there {m2.r_i.sum()*100:+.2f} %')
OUT['overlap'] = dict(n_pick=len(A), n_invbest=len(B), shared=len(m), shared_sum_pick=float(m.r_n.sum()*100), shared_sum_inv=float(m.r_i.sum()*100))
# trade timing concentration of the pick: by month
A['month'] = pd.to_datetime(A.entry_time, unit='s').dt.to_period('M').astype(str)
mon = A.groupby('month').r.agg(['count', 'sum']); mon['sum'] *= 100
print('   pick by month (n, sum r %):', ', '.join(f'{k}: {int(v["count"])}/{v["sum"]:+.2f}' for k, v in mon.iterrows()))
print(f'   months positive {int((mon["sum"] > 0).sum())} of {len(mon)}; best month {mon["sum"].max():+.2f} % = {mon["sum"].max()/A.r.sum()/100:.0%} of the net')

# ---------------------------------------------------------------- 3. 'fgfTf D helps': does the benefit track the off control's loss?
print("\n== 3. 'fgfTf D helps' (mean d higher than other values in both halves in 41/72 blocks): is it just 'trades least where the host loses'?")
rows = []
for host in HOSTS:
    for pair, tf in CELLS:
        df = load(host, pair, tf)
        for inv, blk, o, g in blocks(df):
            if host == 'fgv5': continue
            gd = g[g.p_fgfTf == 'D']; go = g[g.p_fgfTf != 'D']
            rows.append(dict(host=host, pair=pair, tf=tf, inv=inv, blk=blk, off=(o.h1r_pct + o.h2r_pct) / 2, off_tr=o.trades,
                             dD=((gd.d_h1 + gd.d_h2) / 2).mean(), dO=((go.d_h1 + go.d_h2) / 2).mean(), trD=gd.trades.mean(), trO=go.trades.mean(),
                             permD=gd.perm_buy_share.mean(), permO=go.perm_buy_share.mean(), setD=((gd.h1r_pct + gd.h2r_pct) / 2).mean(), setO=((go.h1r_pct + go.h2r_pct) / 2).mean()))
T = pd.DataFrame(rows); T['adv'] = T.dD - T.dO
noff = T[T.off_tr > 0]
print(f'   blocks with an off control: {len(noff)}; D permits {noff.permD.mean():.2f} of bars vs {noff.permO.mean():.2f} for the other values; trades with D {noff.trD.mean():.0f} vs {noff.trO.mean():.0f}')
print(f'   corr(D advantage over other values, off control mean half) = {noff.adv.corr(noff.off):.2f}; D advantage where the off control is negative: {noff[noff.off < 0].adv.mean():+.2f} ({int((noff[noff.off < 0].adv > 0).sum())}/{int((noff.off < 0).sum())} blocks > 0); where positive: {noff[noff.off > 0].adv.mean():+.2f} ({int((noff[noff.off > 0].adv > 0).sum())}/{int((noff.off > 0).sum())} blocks > 0)')
print(f"   the SETTINGS' own mean half (not d): D {noff.setD.mean():+.2f} vs others {noff.setO.mean():+.2f}; blocks where D's own mean half > 0: {int((noff.setD > 0).sum())}/{len(noff)}; others > 0: {int((noff.setO > 0).sum())}/{len(noff)}")
OUT['D_structural'] = dict(corr=float(noff.adv.corr(noff.off)), neg=[float(noff[noff.off < 0].adv.mean()), int((noff[noff.off < 0].adv > 0).sum()), int((noff.off < 0).sum())], pos=[float(noff[noff.off > 0].adv.mean()), int((noff[noff.off > 0].adv > 0).sum()), int((noff.off > 0).sum())])

# ---------------------------------------------------------------- 4. zoneMode / duration stability
print('\n== 4. zoneMode follow (top in 13 of 36) and Candles 3 (top in 7): per-block consistent share above / below the other values')
rows = []
for host in HOSTS:
    for pair, tf in CELLS:
        df = load(host, pair, tf)
        for inv, blk, o, g in blocks(df):
            if not g.cons.any(): continue
            for dim, col in (('zoneMode', 'p_zoneMode'), ('duration', 'dur')):
                for v in g[col].unique():
                    gv = g[g[col] == v]; go = g[g[col] != v]
                    rows.append(dict(host=host, pair=pair, tf=tf, inv=inv, dim=dim, v=v, up=gv.cons.mean() > go.cons.mean(), dn=gv.cons.mean() < go.cons.mean()))
Z = pd.DataFrame(rows)
for (dim, v), g in Z.groupby(['dim', 'v']):
    n_ = g[~g.inv]; i_ = g[g.inv]
    print(f'   {dim:8s} {v:14s}: normal above {int(n_.up.sum()):2d} below {int(n_.dn.sum()):2d} (of {len(n_)}) | inverted above {int(i_.up.sum()):2d} below {int(i_.dn.sum()):2d} (of {len(i_)})')

# ---------------------------------------------------------------- 5. verdict table for every best in sample
print('\n== 5. every best in sample: in-sample neighbours, permutation P (its block), BTCB')
PB = {(r['host'], r['pair'], r['tf'], r['inv'], r['blk']): r for r in S1['perm_blocks']}
runs = {}
for rec in S['btcb']['runs']:
    for o in rec['origins']:
        runs[(rec['host'], o['cell'])] = rec
tab = []
for ck, c in S['cells'].items():
    b = c.get('best_in_sample')
    if not b: continue
    p = b['p']; blk = 'none' if p.get('blkClose') is None else str(bool(p['blkClose']))
    pb = PB.get((c['host'], c['pair'], c['tf'], bool(p['inv']), blk))
    rec = runs.get((c['host'], f"{c['pair']} {c['tf']}"))
    mo = (rec or {}).get('results', {}).get('mag/ours', {}); off = (rec or {}).get('off_control', {}).get('mag/ours', {})
    tab.append(dict(host=c['host'], cell=f"{c['pair']} {c['tf']}", setting=b['setting'].replace('fgfOn=True, ', '').replace(', fgfCheck=Tick', ''), h1=b['h1r_pct'], h2=b['h2r_pct'], tr=int(b['trades']),
                    nb=b['n_nb'], nb_mean=b['nb_mean_worst'], nb_pos=b['nb_share_pos'], P_count=pb['P_count'] if pb else None, P_best=pb['P_best'] if pb else None,
                    btcb_h1=mo.get('h1r_pct'), btcb_h2=mo.get('h2r_pct'), btcb_tr=mo.get('trades'), off_h1=off.get('h1r_pct'), off_h2=off.get('h2r_pct'), oot=(rec or {}).get('oot', {}).get('consistent'),
                    win=(rec or {}).get('window_note', '')[:7], rulec=c['rule_c']['passes']))
TB = pd.DataFrame(tab)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_colwidth', 60)
print(TB.to_string(index=False, float_format=lambda v: f'{v:.2f}'))
print(f"\n   bests: {len(TB)}; neighbours' mean worst half negative: {int((TB.nb_mean < 0).sum())}; permutation P_best < 0.05 (anti-conservative): {int((TB.P_best < .05).sum())}; P_best >= 0.2: {int((TB.P_best >= .2).sum())}; BTCB both halves positive: {int(((TB.btcb_h1 > 0) & (TB.btcb_h2 > 0)).sum())} of {int(TB.btcb_h1.notna().sum())}; BTCB consistent: {int(TB.oot.fillna(False).astype(bool).sum())}; inverted-direction bests: {int(TB.setting.str.contains('inv=True').sum())}")
OUT['best_table'] = tab
json.dump(OUT, open(os.path.join(HERE, 's3_out.json'), 'w'), default=str, indent=0)
