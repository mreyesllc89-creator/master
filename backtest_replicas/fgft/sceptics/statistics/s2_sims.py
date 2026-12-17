"""Sceptic (statistics lens), part 2: re-simulations with trade capture (1 process).
- amvi BTC 60 pick: per-trade returns, t-stat, bootstrap of the halves; its twin.
- hrd BTC 15 best, amvi BTC 60 pick, amvi XAU 15 best on BTCB: the setting, its direction twin and its one-dimension
  neighbours (mag / ours), plus per-trade statistics of the setting itself.
Writes s2_out.json; BTCB runs are cached in btcb_runs_sceptic.jsonl (own file, the analysis cache is not touched)."""
import json, os, sys, time
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/'
HERE = os.path.dirname(os.path.abspath(__file__))
for p_ in (W, W + 'fgft'):
    sys.path.insert(0, p_)
import calib_fgft as R
import fgft_analyze as FA
FA.BTCB_CACHE = os.path.join(HERE, 'btcb_runs_sceptic.jsonl')
R.install_perm_cache()
OUT = {}
rng = np.random.default_rng(7)

def trade_stats(r, first, label):
    """r = per-trade return on the equity before the trade (fraction); first = entered in the first half."""
    r = np.asarray(r, float); first = np.asarray(first, bool); n = len(r)
    m, sd = r.mean(), r.std(ddof=1)
    t = m / (sd / np.sqrt(n))
    # bootstrap: resample trades within each half, P(both halves' compounded return > 0) and CI of the mean
    B = 20000
    i1, i2 = np.flatnonzero(first), np.flatnonzero(~first)
    both = 0; means = np.empty(B)
    for b in range(B):
        s1 = r[rng.choice(i1, len(i1))] if len(i1) else np.zeros(0); s2 = r[rng.choice(i2, len(i2))] if len(i2) else np.zeros(0)
        both += (np.prod(1 + s1) > 1) & (np.prod(1 + s2) > 1)
        means[b] = np.concatenate([s1, s2]).mean()
    # permutation (sign-flip) test of mean > 0
    flips = rng.choice([-1, 1], size=(B, n))
    P_sign = float(((flips * r).mean(axis=1) >= m).mean())
    out = dict(label=label, n=n, n_h1=int(first.sum()), n_h2=int((~first).sum()), mean_pct=m * 100, sd_pct=sd * 100, t=t,
               h1_pct=(np.prod(1 + r[first]) - 1) * 100, h2_pct=(np.prod(1 + r[~first]) - 1) * 100,
               boot_P_both_halves_pos=both / B, boot_mean_ci_pct=[float(np.quantile(means, .025) * 100), float(np.quantile(means, .975) * 100)],
               P_signflip_mean_le0=P_sign, win_pct=float((r > 0).mean() * 100), largest_pct=float(r.max() * 100), top5_share_of_sum=float(np.sort(r)[-5:].sum() / r.sum()) if r.sum() > 0 else None,
               median_pct=float(np.median(r) * 100))
    print(f"   {label}: n {n} ({out['n_h1']}/{out['n_h2']}) mean/trade {m*100:+.4f} % sd {sd*100:.3f} % t {t:+.2f}; halves {out['h1_pct']:+.2f} / {out['h2_pct']:+.2f}; "
          f"bootstrap P(both halves > 0) {out['boot_P_both_halves_pos']:.3f}; 95 % CI of the mean/trade [{out['boot_mean_ci_pct'][0]:+.4f}, {out['boot_mean_ci_pct'][1]:+.4f}] %; "
          f"sign-flip P(mean <= 0) {P_sign:.3f}; win {out['win_pct']:.1f} %; median/trade {out['median_pct']:+.4f} %; largest {out['largest_pct']:+.2f} %; top-5 trades = {out['top5_share_of_sum'] if out['top5_share_of_sum'] is None else round(out['top5_share_of_sum'], 2)} of the sum")
    return out

def amvi_trades(pair, tf, praw, win=None):
    if pair == 'BTCB':
        R.BTCB_WINDOW = win; R.register_pair('BTCB')
    H = R.get_host('amvi'); shared = H.warm(pair, tf)
    p = R.normalize('amvi', praw); sig = {k: p[k] for k in R.FILTER_DIMS} if p['fgfOn'] else None
    P = H.prepare(pair, tf, sig, shared)
    pp = H.host_p(True, p['inv'], None, pair, tf)
    X = H.C.exit_params({k: pp[k] for k in H.C.EXIT_DIMS}, pair, tf, 'mag', 'ours')
    Rr = H.M.simulate(P, X)
    tr = H.M.trades(P, Rr); s = H.M.summary(P, Rr)
    first = (tr.entry_time <= P['mid']).to_numpy()
    H.clear_setting_caches()
    return tr.pnl.to_numpy() / tr.eq_before.to_numpy(), first, s

def hrd_trades(pair, tf, praw, win=None):
    if pair == 'BTCB':
        R.BTCB_WINDOW = win; R.register_pair('BTCB')
    H = R.get_host('hrd'); shared = H.warm(pair, tf)
    p = R.normalize('hrd', praw); sig = {k: p[k] for k in R.FILTER_DIMS} if p['fgfOn'] else None
    P = H.prepare(pair, tf, sig, shared)
    pp = H.host_p(True, p['inv'], p['blkClose'])
    X = H.C.exit_params({k: pp[k] for k in H.C.EXIT_DIMS}, 'mag', 'ours')
    Rr = H.M.simulate(P, X); s = H.M.summary_fast(P, Rr)
    pnl = Rr['gross'] - Rr['cost']; first = P['t_open'][Rr['ek']] <= P['mid']
    H.clear_setting_caches()
    return pnl / Rr['eqb'], first, s

# ---------------------------------------------------------------- 1. amvi BTC 60 pick in sample
print('== 1. amvi BTC 60 pick (BTC, Stage A window), per-trade statistics')
PICK = dict(fgfOn=True, fgfTf='15', zoneMode='off', fgfLast='Candles', lastLen=1, fgfCheck='Tick', inv=False, blkClose=None)
r, first, s = amvi_trades('BTC', '60', PICK)
print(f"   summary check: trades {s['trades']} net {s['net_pct']:.4f} h1 {s['h1r_pct']:.4f} h2 {s['h2r_pct']:.4f} (Stage A row: 151, 4.8586, 2.5638, 2.2375)")
OUT['amvi_pick_trades'] = trade_stats(r, first, 'amvi BTC 60 pick, normal')
r2, first2, s2 = amvi_trades('BTC', '60', dict(PICK, inv=True))
OUT['amvi_twin_trades'] = trade_stats(r2, first2, 'amvi BTC 60 pick twin, inverted')
# how many of the pick's trades does the pair (normal, inverted) share? same entries, opposite side: per-trade r_norm vs r_inv
print(f"   twin: {s2['trades']} trades; sum of the pick's and the twin's per-trade returns {(r.sum() + r2.sum())*100:+.3f} % (a pure mirror with no cost would be 0; costs twice)")

# ---------------------------------------------------------------- 2. BTCB: setting, twin and neighbours
FA.btcb_setup()
cache = FA.load_btcb_cache(); shared = {}
def run(host, tf, p, win):
    x = FA.btcb_run(host, tf, p, 'mag', 'ours', cache, shared, win)
    return x['summary']

def nb_table(host, tf, base, nbs, win, title):
    print(f'\n== {title} (BTCB, window {time.strftime("%Y-%m-%d", time.gmtime(win[0]))} .. {time.strftime("%Y-%m-%d", time.gmtime(win[1]))}, mag / ours)')
    rows = []
    for lab, p in [('SETTING', base), ('twin (direction flipped)', dict(base, inv=not base['inv']))] + nbs:
        try:
            s = run(host, tf, p, win)
            rows.append(dict(label=lab, p=p, trades=s['trades'], h1=s['h1r_pct'], h2=s['h2r_pct'], net=s['net_pct'], h1_tr=s['h1_trades'], h2_tr=s['h2_trades'], perm=s.get('perm_buy_share')))
            print(f"   {lab:38s} tr {s['trades']:4d} ({s['h1_trades']}/{s['h2_trades']}) h1 {s['h1r_pct']:+7.2f} h2 {s['h2r_pct']:+7.2f} net {s['net_pct']:+7.2f} perm {s.get('perm_buy_share', float('nan')):.3f}")
        except Exception as e:  # noqa
            rows.append(dict(label=lab, p=p, error=repr(e)[:200])); print(f'   {lab:38s} ERROR {e!r}'[:200])
    nb = [x for x in rows[2:] if 'error' not in x]
    if nb:
        w = np.array([min(x['h1'], x['h2']) for x in nb])
        print(f"   neighbours: n {len(nb)}, mean worst half {w.mean():+.2f}, positive both halves {(w > 0).sum()} of {len(nb)}; mean h1 {np.mean([x['h1'] for x in nb]):+.2f} mean h2 {np.mean([x['h2'] for x in nb]):+.2f}")
    return rows

SPEC = tuple(FA.BTCB_WINDOW); SHIFT = (FA.BTCB_SHIFT['amvi'], FA.BTCB_WINDOW[1])
# hrd BTC 15 best
HB = dict(fgfOn=True, fgfTf='240', zoneMode='follow', fgfLast='Minutes', lastLen=1440, fgfCheck='Tick', inv=False, blkClose=True)
hn = [('fgfTf 120', dict(HB, fgfTf='120')), ('fgfTf D', dict(HB, fgfTf='D')), ('zoneMode default', dict(HB, zoneMode='default')), ('zoneMode off', dict(HB, zoneMode='off')),
      ('Until next signal', dict(HB, fgfLast='Until next signal', lastLen=None)), ('Minutes 240', dict(HB, lastLen=240)), ('blkClose False', dict(HB, blkClose=False)),
      ('filter off', dict(fgfOn=False, fgfTf=None, zoneMode=None, fgfLast=None, lastLen=None, fgfCheck=None, inv=False, blkClose=None))]
OUT['hrd_btcb'] = nb_table('hrd', '15', HB, hn, SPEC, 'hrd BTC 15 best in sample (fgfTf 240, follow, Minutes 1440, normal, blk True)')
r, first, s = hrd_trades('BTCB', '15', HB, SPEC)
print(f"   per-trade check: trades {s['trades']} h1 {s['h1r_pct']:.2f} h2 {s['h2r_pct']:.2f} (analysis: 289, 5.73 / 8.13)")
OUT['hrd_btcb_trades'] = trade_stats(r, first, 'hrd BTC 15 best on BTCB')
# the same setting's in-sample trades (BTC 15) for comparison
r, first, s = hrd_trades('BTC', '15', HB)
OUT['hrd_btc_trades'] = trade_stats(r, first, 'hrd BTC 15 best in sample (BTC)')
# amvi BTC 60 pick on BTCB (shifted)
an = [('fgfTf 5', dict(PICK, fgfTf='5')), ('fgfTf 30', dict(PICK, fgfTf='30')), ('zoneMode follow', dict(PICK, zoneMode='follow')), ('zoneMode default', dict(PICK, zoneMode='default')),
      ('Until next signal', dict(PICK, fgfLast='Until next signal', lastLen=None)), ('Candles 3', dict(PICK, lastLen=3))]
OUT['amvi60_btcb'] = nb_table('amvi', '60', PICK, an, SHIFT, 'amvi BTC 60 rule-C pass (fgfTf 15, off, Candles 1, normal)')
r, first, s = amvi_trades('BTCB', '60', PICK, SHIFT)
OUT['amvi60_btcb_trades'] = trade_stats(r, first, 'amvi BTC 60 pick on BTCB (shifted)')
# amvi XAU 15 best on BTCB 15 (shifted)
AX = dict(fgfOn=True, fgfTf='15', zoneMode='off', fgfLast='Candles', lastLen=1, fgfCheck='Tick', inv=True, blkClose=None)
xn = [('fgfTf 5', dict(AX, fgfTf='5')), ('fgfTf 30', dict(AX, fgfTf='30')), ('zoneMode follow', dict(AX, zoneMode='follow')), ('zoneMode default', dict(AX, zoneMode='default')),
      ('Until next signal', dict(AX, fgfLast='Until next signal', lastLen=None)), ('Candles 3', dict(AX, lastLen=3))]
OUT['amviXAU15_btcb'] = nb_table('amvi', '15', AX, xn, SHIFT, 'amvi XAU 15 best in sample (fgfTf 15, off, Candles 1, INVERTED) on BTCB 15')
r, first, s = amvi_trades('BTCB', '15', AX, SHIFT)
OUT['amviXAU15_btcb_trades'] = trade_stats(r, first, 'amvi XAU 15 best on BTCB 15 (shifted)')
# the same family in the other cells of Stage A: fgfTf 15 / off / Candles 1, both directions, all amvi cells
print('\n== amvi family (fgfTf 15, off, Candles 1) across the 6 Stage A cells, normal / inverted (h1 / h2, trades):')
fam = {}
for pair in ('BTC', 'XAU'):
    for tf in ('15', '60', '240'):
        df = pd.read_parquet(W + f'out/calib_fgft_amvi_{pair}_{tf}.parquet')
        g = df[(df.p_fgfOn.astype(bool)) & (df.p_fgfTf == '15') & (df.p_zoneMode == 'off') & (df.p_fgfLast == 'Candles') & (df.p_lastLen == 1) & (df.p_fgfCheck == 'Tick')]
        n_ = g[~g.p_inv.astype(bool)].iloc[0]; i_ = g[g.p_inv.astype(bool)].iloc[0]
        fam[f'{pair} {tf}'] = dict(normal=(float(n_.h1r_pct), float(n_.h2r_pct), int(n_.trades)), inverted=(float(i_.h1r_pct), float(i_.h2r_pct), int(i_.trades)))
        print(f'   {pair} {tf:>3s}: normal {n_.h1r_pct:+6.2f} / {n_.h2r_pct:+6.2f} ({int(n_.trades)} tr) | inverted {i_.h1r_pct:+6.2f} / {i_.h2r_pct:+6.2f} ({int(i_.trades)} tr)')
OUT['amvi_family'] = fam
json.dump(OUT, open(os.path.join(HERE, 's2_out.json'), 'w'), default=str, indent=0)
print('\nwritten', os.path.join(HERE, 's2_out.json'))
