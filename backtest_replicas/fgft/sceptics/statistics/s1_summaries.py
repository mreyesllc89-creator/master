"""Sceptic (statistics lens), part 1: everything that can be read from the Stage A summaries alone.
python3 -I s1_summaries.py  -> prints; writes s1_out.json next to itself."""
import json, os, sys, glob
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
import calib_analyze as CA
HOSTS = ('xpw', 'xpw23', 'apex', 'hrd', 'danny', 'gvl', 'fgds', 'amvi', 'fgv5', 'trsi')
CELLS = [(p, t) for p in ('BTC', 'XAU') for t in ('15', '60', '240')]
MIN_TR = 30
OUT = {}
rng = np.random.default_rng(20261217)

def load(host, pair, tf):
    df = pd.read_parquet(W + f'out/calib_fgft_{host}_{pair}_{tf}.parquet').reset_index(drop=True)
    df['on'] = df.p_fgfOn.astype(bool); df['inv'] = df.p_inv.astype(bool)
    df['blk'] = df.p_blkClose.map(lambda v: 'none' if v is None or (isinstance(v, float) and np.isnan(v)) else str(bool(v)))
    df['worst'] = np.minimum(df.h1r_pct, df.h2r_pct)
    df['elig'] = (df.h1_trades >= MIN_TR) & (df.h2_trades >= MIN_TR)
    return df

def blocks(df):
    """Tick rows of the filter, per (inv, blk) block, with the off control of the same inv."""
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

# ------------------------------------------------------------------ 1. permutation null of the consistent counts
print('== 1. consistent settings: observed vs a within-block permutation of the second half (h2r, h2_trades shuffled across the 147 settings; h1 fixed)')
print('   NOTE: settings in a block are strongly correlated (families), so this null UNDERSTATES the spread: a non-small P is decisive, a small P is not.')
REPS = 2000
perm_rows = []
tot_obs = {False: 0, True: 0}; tot_null = {False: np.zeros(REPS), True: np.zeros(REPS)}
for host in HOSTS:
    for pair, tf in CELLS:
        df = load(host, pair, tf)
        for inv, blk, o, g in blocks(df):
            n = len(g); obs = int(g.cons.sum())
            h1 = g.h1r_pct.to_numpy(); h2 = g.h2r_pct.to_numpy(); t1 = g.h1_trades.to_numpy(); t2 = g.h2_trades.to_numpy()
            c1 = (h1 > 0) & (h1 > o.h1r_pct) & (t1 >= MIN_TR)
            null = np.zeros(REPS, int); nullbest = np.full(REPS, -np.inf)
            for r in range(REPS):
                pi = rng.permutation(n)
                c2 = (h2[pi] > 0) & (h2[pi] > o.h2r_pct) & (t2[pi] >= MIN_TR)
                c = c1 & c2
                null[r] = c.sum()
                if c.any(): nullbest[r] = np.minimum(h1[c], h2[pi][c]).max()
            obsbest = float(np.minimum(h1, h2)[g.cons.to_numpy()].max()) if obs else None
            P = float((null >= obs).mean()); Pb = float((nullbest >= obsbest).mean()) if obs else None
            perm_rows.append(dict(host=host, pair=pair, tf=tf, inv=inv, blk=blk, n=n, obs=obs, null_mean=float(null.mean()), null_q95=float(np.quantile(null, .95)),
                                  P_count=P, obs_best_worst=obsbest, null_best_worst_q95=float(np.quantile(nullbest[np.isfinite(nullbest)], .95)) if np.isfinite(nullbest).any() else None, P_best=Pb,
                                  share_h1_ok=float(c1.mean()), share_h2_ok=float(((h2 > 0) & (h2 > o.h2r_pct) & (t2 >= MIN_TR)).mean())))
            tot_obs[inv] += obs; tot_null[inv] += null
pr = pd.DataFrame(perm_rows)
OUT['perm_blocks'] = perm_rows
for inv in (False, True):
    nm = 'inverted' if inv else 'normal'
    print(f'   {nm}: observed consistent total {tot_obs[inv]}; permutation null mean {tot_null[inv].mean():.1f}, q05 {np.quantile(tot_null[inv], .05):.0f}, q95 {np.quantile(tot_null[inv], .95):.0f}, P(null >= obs) {(tot_null[inv] >= tot_obs[inv]).mean():.3f}')
    OUT[f'perm_total_{nm}'] = dict(obs=tot_obs[inv], null_mean=float(tot_null[inv].mean()), q05=float(np.quantile(tot_null[inv], .05)), q95=float(np.quantile(tot_null[inv], .95)), P=float((tot_null[inv] >= tot_obs[inv]).mean()))
sig = pr[(pr.obs > 0)]
print(f'   blocks with any consistent setting: {len(sig)} of {len(pr)}; blocks with P_count < 0.05: {(sig.P_count < .05).sum()}, P_best < 0.05: {(sig.P_best < .05).sum()}; expected false positives at 5 %: {0.05 * len(pr):.1f}')
print('   blocks with P_count < 0.05 (host pair tf inv blk: obs vs null mean / q95, P_count, P_best):')
for _, r in sig[sig.P_count < .05].sort_values('P_count').iterrows():
    print(f"     {r.host:5s} {r.pair} {r.tf:>3s} inv={r.inv!s:5s} blk={r.blk:5s}: {r.obs:3d} vs {r.null_mean:5.1f} / {r.null_q95:3.0f}  P_count {r.P_count:.3f}  best worst {r.obs_best_worst:.2f} vs q95 {r.null_best_worst_q95}  P_best {r.P_best}")
# the cells of interest
print('   cells of the pass / the two OOT-consistent bests:')
for h, p_, t, inv in (('amvi', 'BTC', '60', False), ('amvi', 'BTC', '60', True), ('hrd', 'BTC', '15', False), ('hrd', 'BTC', '15', True), ('amvi', 'XAU', '15', True), ('amvi', 'XAU', '15', False)):
    for _, r in pr[(pr.host == h) & (pr.pair == p_) & (pr.tf == t) & (pr.inv == inv)].iterrows():
        print(f"     {r.host:5s} {r.pair} {r.tf:>3s} inv={r.inv!s:5s} blk={r.blk:5s}: obs {r.obs:3d} null mean {r.null_mean:5.1f} q95 {r.null_q95:3.0f} P_count {r.P_count:.3f} | best worst {r.obs_best_worst} null q95 {r.null_best_worst_q95} P_best {r.P_best} | share h1 ok {r.share_h1_ok:.2f} h2 ok {r.share_h2_ok:.2f}")

# ------------------------------------------------------------------ 2. hold-out pass counts across cells
print('\n== 2. rule C hold-outs across cells (from out/calib_rule_fgft_<host>.json)')
hr = []
for host in HOSTS:
    J = json.load(open(W + f'out/calib_rule_fgft_{host}.json'))
    for k, r in J.items():
        hr.append(dict(host=host, cell=k, eligible=r['eligible'], possible=r['eligible'] >= 80, fwd=r['forward']['pass'], rev=r['reverse']['pass'],
                       fwd_share=r['forward'].get('share_pos'), rev_share=r['reverse'].get('share_pos'), fwd_mean=r['forward'].get('mean'), fwd_q95=r['forward'].get('q95'),
                       rev_mean=r['reverse'].get('mean'), rev_q95=r['reverse'].get('q95'), pick=r['pick'] is not None, passes=r['passes'], c2=r['passes_c2'],
                       nf=r['nested_fwd']['pass'], nr=r['nested_rev']['pass']))
H = pd.DataFrame(hr); Hp = H[H.possible]
from math import comb
def binom_tail(n, k, p):
    return sum(comb(n, i) * p**i * (1-p)**(n-i) for i in range(k, n+1))
print(f'   cells {len(H)}, hold-outs possible {len(Hp)}; forward passes {int(Hp.fwd.sum())}, reverse passes {int(Hp.rev.sum())}, both {int((Hp.fwd & Hp.rev).sum())}; picks {int(H["pick"].sum())}; rule C passes {int(H.passes.sum())}; C2 {int(H.c2.sum())}')
print(f'   forward: mean > random 95th pct is a 5 % test by construction: P(>= {int(Hp.fwd.sum())} of {len(Hp)} | 5 %) = {binom_tail(len(Hp), int(Hp.fwd.sum()), .05):.2f}; reverse: P(>= {int(Hp.rev.sum())} | 5 %) = {binom_tail(len(Hp), int(Hp.rev.sum()), .05):.2f}; expected passes at 5 %: {.05*len(Hp):.2f}')
print(f'   nested forward passes {int(H.nf.sum())}, nested reverse passes {int(H.nr.sum())} of 60')
print(f'   audit reference (CALIB_SPEC.md: no-edge pass rate 2 % - 19 % per cell): P(>= 1 rule-C pass of {len(Hp)} cells) at 2 % = {1-(1-.02)**len(Hp):.2f}, at 5 % = {1-(1-.05)**len(Hp):.2f}, at 19 % = {1-(1-.19)**len(Hp):.3f}; expected passes 2 % -> {.02*len(Hp):.1f}, 19 % -> {.19*len(Hp):.1f}')
OUT['holdouts'] = dict(cells=len(H), possible=len(Hp), fwd=int(Hp.fwd.sum()), rev=int(Hp.rev.sum()), both=int((Hp.fwd & Hp.rev).sum()), passes=int(H.passes.sum()),
                       P_fwd_5pct=binom_tail(len(Hp), int(Hp.fwd.sum()), .05), P_rev_5pct=binom_tail(len(Hp), int(Hp.rev.sum()), .05))
print('   hold-out margins where a hold-out passed:')
for _, r in Hp[Hp.fwd | Hp.rev].iterrows():
    print(f"     {r.host:5s} {r.cell:8s} fwd {'ok' if r.fwd else 'no'} mean {r.fwd_mean} q95 {r.fwd_q95} share {r.fwd_share} | rev {'ok' if r.rev else 'no'} mean {r.rev_mean} q95 {r.rev_q95} share {r.rev_share}")

# ------------------------------------------------------------------ 3. amvi BTC 60: the pass under the lens
print('\n== 3. amvi BTC 60 (the one pass)')
D = json.load(open(W + 'out/calib_fgft_amvi_dims.json'))
df = load('amvi', 'BTC', '60')
df['sig'] = (df.trades.astype(str) + '|' + df.net_pct.round(6).astype(str) + '|' + df.h1r_pct.round(6).astype(str) + '|' + df.h2r_pct.round(6).astype(str))
pool = df[~df.sig.duplicated(keep='first')]
el = pool[pool.elig]
print(f'   pool {len(pool)} eligible {len(el)} (calib_analyze: pool 211 eligible 194)')
# 3a forward hold-out recomputed and seed sensitivity
top = el.sort_values('h1r_pct', ascending=False, kind='mergesort').head(40)
print(f'   forward top-40 by h1: h2 mean {top.h2r_pct.mean():.3f}, positive {int((top.h2r_pct > 0).sum())} of 40 = {(top.h2r_pct > 0).mean():.3f} (threshold 0.60: AT the edge, one sign flip fails it)')
print(f'   forward top-40 composition: inv counts {top.inv.value_counts().to_dict()}, fgfTf counts {top.p_fgfTf.value_counts().to_dict()}, zoneMode {top.p_zoneMode.value_counts().to_dict()}')
# family structure: cluster by (inv, fgfTf, fgfLast/lastLen) and by rounded results
fam = top.groupby(['inv', 'p_fgfTf']).size()
print(f'   forward top-40 (inv, fgfTf) families: {len(fam)} groups: {fam.to_dict()}')
near = top[['h1r_pct', 'h2r_pct']].round(1).drop_duplicates()
print(f'   distinct (h1, h2) at 0.1 % resolution among the top-40: {len(near)}')
# correlation of h2 within the top-40 families: show the h2 values per family
for (inv, tfv), g in top.groupby(['inv', 'p_fgfTf']):
    print(f'      inv={inv!s:5s} fgfTf={tfv:>3s}: n {len(g):2d} h1 {np.round(g.h1r_pct.to_numpy(), 2).tolist()} h2 {np.round(g.h2r_pct.to_numpy(), 2).tolist()}')
seeds = []
for s in range(20):
    r_ = CA.holdout(el, np.random.default_rng(s), True); seeds.append((r_['pass'], r_['q95']))
print(f'   forward hold-out over 20 seeds: passes {sum(p for p, _ in seeds)} of 20; q95 range {min(q for _, q in seeds):.3f} .. {max(q for _, q in seeds):.3f}; mean 0.449')
# leave-one-out of the top-40: drop each one setting, does it still pass the 60 % share?
# 3b block-level: how many of the eligible normal vs inverted settings are candidates
for inv in (False, True):
    g = el[el.inv == inv]
    print(f"   eligible inv={inv!s:5s}: {len(g)}; both halves positive {int(((g.h1r_pct > 0) & (g.h2r_pct > 0)).sum())}; mean h1 {g.h1r_pct.mean():.2f} mean h2 {g.h2r_pct.mean():.2f}; median worst {g.worst.median():.2f}; max worst {g.worst.max():.2f}")
    b = g.loc[g.worst.idxmax()]
    print(f"      best worst-half setting: {CA.label(D, b)} h1 {b.h1r_pct:.2f} h2 {b.h2r_pct:.2f} trades {int(b.trades)}")
# the pick's rank among ALL eligible by worst half and z-score
pick = df[(df.on) & (~df.inv) & (df.p_fgfTf == '15') & (df.p_zoneMode == 'off') & (df.p_fgfLast == 'Candles') & (df.p_lastLen == 1) & (df.p_fgfCheck == 'Tick')].iloc[0]
rank = int((el.worst > pick.worst).sum()) + 1
print(f'   pick worst half {pick.worst:.3f}: rank {rank} of {len(el)} eligible; z vs eligible pool worst (mean {el.worst.mean():.2f}, sd {el.worst.std():.2f}): {(pick.worst - el.worst.mean())/el.worst.std():.2f}')
# twins: correlation between normal and inverted results of the same setting
tick = df[df.on & (df.p_fgfCheck == 'Tick')]
keyc = ['p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen']
nrm = tick[~tick.inv].set_index(keyc); invd = tick[tick.inv].set_index(keyc)
j = nrm[['h1r_pct', 'h2r_pct', 'worst']].join(invd[['h1r_pct', 'h2r_pct', 'worst']], rsuffix='_inv')
print(f'   147 twin pairs: corr(h1 normal, h1 inverted) {j.h1r_pct.corr(j.h1r_pct_inv):.2f}; corr(h2) {j.h2r_pct.corr(j.h2r_pct_inv):.2f}; corr(h1 normal, h2 normal) {j.h1r_pct.corr(j.h2r_pct):.2f}; corr(h1 inv, h2 inv) {j.h1r_pct_inv.corr(j.h2r_pct_inv):.2f}')
# default setting direction
dn = df[df.on & (~df.inv) & (df.p_fgfTf == '60') & (df.p_zoneMode == 'default') & (df.p_fgfLast == 'Until next signal') & (df.p_fgfCheck == 'Tick')].iloc[0]
di = df[df.on & (df.inv) & (df.p_fgfTf == '60') & (df.p_zoneMode == 'default') & (df.p_fgfLast == 'Until next signal') & (df.p_fgfCheck == 'Tick')].iloc[0]
print(f'   file-default filter setting in this cell: normal h1 {dn.h1r_pct:.2f} h2 {dn.h2r_pct:.2f} ({int(dn.trades)} tr) | inverted h1 {di.h1r_pct:.2f} h2 {di.h2r_pct:.2f} ({int(di.trades)} tr): the default says INVERTED wins, the pick says NORMAL wins')
# which direction is consistent by fgfTf in this cell
print('   consistent (both halves > 0, 30+ each) by fgfTf, normal / inverted:')
for v in D[1]['values']:
    gn = tick[(~tick.inv) & (tick.p_fgfTf == v)]; gi = tick[(tick.inv) & (tick.p_fgfTf == v)]
    cn = int(((gn.h1r_pct > 0) & (gn.h2r_pct > 0) & gn.elig).sum()); ci = int(((gi.h1r_pct > 0) & (gi.h2r_pct > 0) & gi.elig).sum())
    print(f'      fgfTf {v:>3s}: normal {cn:2d} / 21, inverted {ci:2d} / 21; mean worst normal {gn.worst.mean():.2f} inverted {gi.worst.mean():.2f}')
# neighbours of the pick: how different are they really (trades)?
print('   the pick and its one-dimension neighbours (trades, h1, h2):')
for _, r in tick[(~tick.inv) & (((tick.p_fgfTf == '15') & (tick.p_zoneMode == 'off')) | ((tick.p_fgfTf.isin(['5', '30'])) & (tick.p_zoneMode == 'off') & (tick.p_fgfLast == 'Candles') & (tick.p_lastLen == 1)) | ((tick.p_fgfTf == '15') & (tick.p_fgfLast == 'Candles') & (tick.p_lastLen == 1)))].sort_values(['p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen']).iterrows():
    print(f"      {CA.label(D, r):90s} tr {int(r.trades):4d} ({int(r.h1_trades)}/{int(r.h2_trades)}) h1 {r.h1r_pct:6.2f} h2 {r.h2r_pct:6.2f} perm {r.perm_buy_share:.3f}")
OUT['amvi_fwd_top40_pos'] = int((top.h2r_pct > 0).sum())

# ------------------------------------------------------------------ 4. twin pairs by host
print('\n== 4. twin pairs (same setting, normal vs inverted): consistent normal-only / inverted-only / both, per host')
tw = {}
for host in HOSTS:
    a = b = c = 0
    for pair, tf in CELLS:
        df = load(host, pair, tf)
        B = {(inv, blk): g for inv, blk, o, g in blocks(df)}
        for (inv, blk), g in B.items():
            if inv: continue
            gi = B.get((True, blk))
            if gi is None: continue
            kn = g.set_index(keyc).cons; ki = gi.set_index(keyc).cons
            jj = pd.concat([kn, ki], axis=1, keys=['n', 'i']).fillna(False)
            a += int((jj.n & ~jj.i).sum()); b += int((~jj.n & jj.i).sum()); c += int((jj.n & jj.i).sum())
    tw[host] = (a, b, c); print(f'   {host:5s}: normal-only {a:3d}  inverted-only {b:3d}  both {c:3d}')
A = sum(v[0] for v in tw.values()); B_ = sum(v[1] for v in tw.values())
A2 = A - tw['trsi'][0]; B2 = B_ - tw['trsi'][1]
A3 = A2 - tw['xpw'][0]; B3 = B2 - tw['xpw'][1]
from math import erf, sqrt
def sign_test(a, b):
    z = (a - b) / sqrt(a + b) if a + b else 0.0
    return z, 2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2))))
print(f'   all hosts: {A} vs {B_} (z {sign_test(A, B_)[0]:.2f}, two-sided P {sign_test(A, B_)[1]:.3f}, rows treated as independent, which they are not)')
print(f'   without trsi (long-only: inverted = shorts, not a mirror): {A2} vs {B2} (z {sign_test(A2, B2)[0]:.2f}, P {sign_test(A2, B2)[1]:.3f})')
print(f'   without trsi and xpw (xpw BTC = trail noise per notes): {A3} vs {B3} (z {sign_test(A3, B3)[0]:.2f}, P {sign_test(A3, B3)[1]:.3f})')
OUT['twins'] = dict(per_host=tw, all=(A, B_), no_trsi=(A2, B2), no_trsi_xpw=(A3, B3))

# ------------------------------------------------------------------ 5. "cells where top" under a uniform multinomial
print('\n== 5. "cells where a value is the strict top consistent share": max count of 36 cells over 7 values if the top were uniform')
sims = rng.integers(0, 7, size=(200000, 36))
mx = np.array([np.bincount(s, minlength=7).max() for s in sims])
print(f'   P(max >= 9) = {(mx >= 9).mean():.3f}, P(max >= 10) = {(mx >= 10).mean():.3f}; median max {np.median(mx):.0f}; observed: fgfTf 30 top in 9, D in 10 (normal, of 36); 240 top in 8 of 31 inverted')
sims31 = rng.integers(0, 7, size=(100000, 31)); mx31 = np.array([np.bincount(s, minlength=7).max() for s in sims31])
print(f'   31 cells: P(max >= 8) = {(mx31 >= 8).mean():.3f}')
OUT['top_multinomial'] = dict(P9=float((mx >= 9).mean()), P10=float((mx >= 10).mean()), P8_31=float((mx31 >= 8).mean()))

# ------------------------------------------------------------------ 6. fgfTf 30 (and D): stable across hosts / pairs / halves / directions?
print('\n== 6. fgfTf 30 and D: per-cell stability (normal direction, Tick rows, hosts with an off control excluded where noted)')
rows = []
for host in HOSTS:
    for pair, tf in CELLS:
        df = load(host, pair, tf)
        for inv, blk, o, g in blocks(df):
            for v in ('30', 'D', '15'):
                gv = g[g.p_fgfTf == v]; go = g[g.p_fgfTf != v]
                rows.append(dict(host=host, pair=pair, tf=tf, inv=inv, blk=blk, v=v, share_v=gv.cons.mean(), share_o=go.cons.mean(),
                                 d1_v=gv.d_h1.mean(), d1_o=go.d_h1.mean(), d2_v=gv.d_h2.mean(), d2_o=go.d_h2.mean(), any_cons=g.cons.any()))
R = pd.DataFrame(rows)
for v in ('30', 'D', '15'):
    for inv in (False, True):
        x = R[(R.v == v) & (R.inv == inv) & R.any_cons]
        up = int((x.share_v > x.share_o).sum()); dn_ = int((x.share_v < x.share_o).sum()); eq = int((x.share_v == x.share_o).sum())
        x2 = R[(R.v == v) & (R.inv == inv) & ~R.host.isin(['fgv5'])]
        d1 = int((x2.d1_v > x2.d1_o).sum()); d2 = int((x2.d2_v > x2.d2_o).sum()); both = int(((x2.d1_v > x2.d1_o) & (x2.d2_v > x2.d2_o)).sum()); n2 = len(x2)
        bypair = {p_: (int(((x.pair == p_) & (x.share_v > x.share_o)).sum()), int(((x.pair == p_) & (x.share_v < x.share_o)).sum())) for p_ in ('BTC', 'XAU')}
        print(f"   fgfTf {v:>2s} {'inverted' if inv else 'normal  '}: consistent share above the other values in {up} blocks, below in {dn_}, equal in {eq} (blocks with any consistent); by pair BTC {bypair['BTC']} XAU {bypair['XAU']} | mean d vs other values: h1 higher in {d1}/{n2} blocks, h2 higher in {d2}/{n2}, both {both}/{n2} (sign test both-halves: P {binom_tail(n2, both, .25):.3f} at 25 %)")
OUT['fgfTf_stability'] = R.to_dict('records')
json.dump(OUT, open(os.path.join(HERE, 's1_out.json'), 'w'), default=str, indent=0)
print('\nwritten', os.path.join(HERE, 's1_out.json'))
