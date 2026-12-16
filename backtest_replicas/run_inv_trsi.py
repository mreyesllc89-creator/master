"""run_inv_trsi.py: Triple RSI Pullback FGF [Update 1], by time frame, with the canonical replica trsi.py
(REPLICA_SPEC.md stage 3; the runner of INV_BT_SPEC.md item 3; SPEC_trsi.md section 13).

Usage: python3 -I run_inv_trsi.py PAIR TF [TF ...] [--trades]
  PAIR in BTC, XAU; TF in 1, 5, 15, 30, 60, 120, 240.

For the full window of PAIR (BTC 1731801600..1794873600, XAU 1483315200..1529366400, by t_close) and the
script's default inputs (RSI 5, SMA 200, buy when RSI below 30 after three falling RSI values with RSI 3 candles
ago below 60 and close above the SMA, sell when RSI above 50; 100 % of equity per trade, compounding, capital
10,000, commission 0.01 % per side, orders filled at the signal candle's close; filter ON by default) it runs

    direction {normal, inverted} x filter {off, on} x path {tv, mag} x cost {script, ours}

  direction  normal = trsiInv off; inverted = trsiInv on (Pine input "Inverted direction: opposite side at the
             same entries", Update 1). The script has no other reverse or direction option.
  filter     off = "Enable filter" off; on = the FlashGold Direction Filter with its defaults (the file's default)
  path       tv = TradingView without Bar Magnifier; mag = the 1-minute Bar Magnifier path. This script places
             no price order (both orders are market orders at the bar close, filled at that close), so mag ==
             tv by construction on every chart; the runner checks it on every key
  cost       script = the script's own Properties (commission 0.01 % of the fill value per fill, no slippage;
             trsi cost 'tv'); ours = XAU $0.30 per ounce per round trip, BTC 0.02 % of the fill value per fill
             + $0.20 per unit per round trip (trsi cost 'ours')

and writes out/inv_trsi_<PAIR>_<TF>.json:
  runs['<direction>/<filter>/<path>/<cost>']   the full summary of trsi.summary, plus trades_per_year
  runs_stress['<direction>/<filter>/mag/stress']  cost 'stress' (XAU $0.50 / oz per round trip + 1 tick per
      fill; BTC 0.035 % per fill + $0.20 / unit per round trip + 1 tick per fill)
  runs_controls['<control>/<direction>/<filter>/tv/<cost>']   qtyStep0 (XAU only: no lot rounding instead of
      whole ounces, assumption Q3) and rsiFlatExact (both pairs: RSI unchanged on a flat close, Q8)
  checks: every mag run equals its tv run (trades, equity, summary); the 1-minute sub-bars rebuild the chart
      bars (open, high, low, close) and each chart bar's close, its on-close fill price, is its last sub-bar's.
long / short = the REAL side of each trade; raw_long / blocked_long = the FGD counters (normal frame, buy signals
while flat / blocked by the filter); raw_short = blocked_short = 0 (the signal is long only).
--trades also saves the trade lists to out/inv_trsi_trades/inv_trsi_<PAIR>_<TF>_<group>_<key>.parquet.
"""
import json
import math
import os
import resource
import sys
import time

import numpy as np

W = os.path.dirname(os.path.abspath(__file__))
if W not in sys.path:
    sys.path.insert(0, W)
import trsi as M  # noqa: E402

OUT = os.path.join(W, 'out')
TRD = os.path.join(OUT, 'inv_trsi_trades')
TFS = ('1', '5', '15', '30', '60', '120', '240')
DIRECTIONS = (('normal', False), ('inverted', True))
FILTERS = ('off', 'on')
PATHS = ('tv', 'mag')
COSTS = (('script', 'tv'), ('ours', 'ours'))
YEAR = 365.25 * 86400


def clean(v):
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (np.floating, float)):
        v = float(v)
        if math.isnan(v):
            return None
        if math.isinf(v):
            return 'inf' if v > 0 else '-inf'
        return v
    return v


def same_trades(ta, tb):
    if len(ta) != len(tb) or list(ta.columns) != list(tb.columns):
        return False
    for c in ta.columns:
        x, y = ta[c].to_numpy(), tb[c].to_numpy()
        if x.dtype.kind == 'f':
            if not ((x == y) | (np.isnan(x) & np.isnan(y))).all():
                return False
        elif not (x == y).all():
            return False
    return True


def same_summary(a, b, skip=('path', 'direction', 'filter', 'cost', 'params')):
    for k, v in a.items():
        if k in skip:
            continue
        w = b[k]
        if isinstance(v, float) and isinstance(w, float) and math.isnan(v) and math.isnan(w):
            continue
        if v != w:
            return False
    return True


def run_cell(pair, tf, save_trades=False):
    t0 = time.time()
    tf = str(tf)
    P = {flt: M.prepare(pair, tf, {'fgfOn': flt == 'on'}) for flt in FILTERS}
    p0 = P['off']
    sub = M.get_sub(p0)            # the 1-minute sub-bars, built once and checked against the chart bars
    years = (p0['end'] - p0['start']) / YEAR
    res = dict(strategy='trsi', pine='Triple_RSI_Pullback_Strategy_FGF.pine [Update 1]', pair=pair, tf=tf,
               window=[int(p0['start']), int(p0['end'])], bars=int(p0['n']), sub_bars_1m=int(sub[0][-1]),
               years=years,
               inputs='script defaults: RSI 5, SMA 200 (useEma off), buy when RSI < 30 after three falling RSI values '
                      'with RSI 3 candles ago < 60 and close > SMA, sell when RSI > 50; 100 % of equity per trade '
                      '(compounding), capital 10,000, commission 0.01 % per side, process_orders_on_close (fills at '
                      'the signal candle close), margin 0; filter ON by default, filter defaults when on',
               qty_rule='Q3: qty = floor(equity / close / step + 1e-9) * step, step BTC 0.000001, XAU 1 ounce '
                        '(TradingView rounds a percent_of_equity quantity down to the lot step); no commission '
                        'reserve',
               cost_modes={'script': "trsi cost 'tv': the strategy() call, commission 0.01 % of the fill value per "
                                     "fill, no slippage",
                           'ours': "trsi cost 'ours': XAU $0.30 / oz per round trip; BTC 0.02 % of the fill value "
                                   "per fill + $0.20 / unit per round trip",
                           'stress': "trsi cost 'stress': XAU $0.50 / oz per round trip + 1 tick per fill; BTC "
                                     "0.035 % per fill + $0.20 / unit per round trip + 1 tick per fill"},
               sides='long / short = the REAL side of each trade; raw_long / blocked_long = the FGD counters (the '
                     'normal frame: buy signals while flat, and the ones the filter blocked)',
               mag_note="the script places no price order (no stop, limit, trailing): both orders are market orders "
                        "placed at the bar close and filled at that close (process_orders_on_close), so the Bar "
                        "Magnifier changes nothing and every mag row equals its tv row (checked below). The filter's "
                        "'Check price on' reads only the bar's open or close and closed filter candles on history, "
                        "never the inside of the bar.",
               reverse='none: the script has no older reverse / direction option, so there are no reversed-label '
                       'runs to store (INV_BT_SPEC item 3)',
               sig_bars=int(p0['sig_bars']), sig_bars_ok_filter_on=int(P['on']['sig_bars_ok']),
               ulp_sig=int(p0['ulp_sig']),
               runs={}, runs_stress={}, runs_controls={}, checks={})
    keep = {}
    for dname, inv in DIRECTIONS:
        for flt in FILTERS:
            for path in PATHS:
                for cname, cmode in COSTS:
                    key = '%s/%s/%s/%s' % (dname, flt, path, cname)
                    R = M.simulate(P[flt], {'trsiInv': inv, 'path': path, 'cost': cmode},
                                   sub=sub if path == 'mag' else None)
                    s = dict(M.summary(P[flt], R))
                    s['trades_per_year'] = s['trades'] / years
                    s.update(direction=dname, filter=flt, path=path, cost=cname,
                             params=dict(fgfOn=flt == 'on', trsiInv=inv, path=path, cost=cmode))
                    res['runs'][key] = s
                    keep[key] = (M.trades(P[flt], R), R['eq'])
                    if save_trades:
                        os.makedirs(TRD, exist_ok=True)
                        keep[key][0].to_parquet(os.path.join(TRD, 'inv_trsi_%s_%s_runs_%s.parquet' % (
                            pair, tf, key.replace('/', '_'))))
            key = '%s/%s/mag/stress' % (dname, flt)
            R = M.simulate(P[flt], {'trsiInv': inv, 'path': 'mag', 'cost': 'stress'})
            s = dict(M.summary(P[flt], R))
            s['trades_per_year'] = s['trades'] / years
            s.update(direction=dname, filter=flt, path='mag', cost='stress',
                     params=dict(fgfOn=flt == 'on', trsiInv=inv, path='mag', cost='stress'))
            res['runs_stress'][key] = s
    controls = [('rsiFlatExact', {'rsiFlat': 'exact'}, {})]
    if pair == 'XAU':
        controls.insert(0, ('qtyStep0', {}, {'qtyStep': 0.0}))
    for cname_, pextra, xextra in controls:
        Pc = {flt: (M.prepare(pair, tf, dict(pextra, fgfOn=flt == 'on')) if pextra else P[flt]) for flt in FILTERS}
        for dname, inv in DIRECTIONS:
            for flt in FILTERS:
                for cname, cmode in COSTS:
                    key = '%s/%s/%s/tv/%s' % (cname_, dname, flt, cname)
                    R = M.simulate(Pc[flt], dict(xextra, trsiInv=inv, cost=cmode))
                    s = dict(M.summary(Pc[flt], R))
                    s['trades_per_year'] = s['trades'] / years
                    s.update(direction=dname, filter=flt, path='tv', cost=cname, control=cname_,
                             params=dict(pextra, **xextra, fgfOn=flt == 'on', trsiInv=inv, cost=cmode))
                    res['runs_controls'][key] = s
    mag_tv = True
    for k in res['runs']:
        if '/mag/' in k:
            k2 = k.replace('/mag/', '/tv/')
            if not (same_summary(res['runs'][k], res['runs'][k2]) and same_trades(keep[k][0], keep[k2][0])
                    and np.array_equal(keep[k][1], keep[k2][1])):
                mag_tv = False
    res['checks'] = dict(mag_equals_tv_every_key=mag_tv, sub_bars_equal_chart_bars=True,
                         chart_close_is_last_sub_bar_close=True,
                         zero_qty=max(s['zero_qty'] for s in res['runs'].values()),
                         eq_le_zero=max(s['eq_le_zero'] for s in res['runs'].values()))
    res['seconds'] = round(time.time() - t0, 2)
    res['peak_rss_gb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576.0, 2)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, 'inv_trsi_%s_%s.json' % (pair, tf))
    tmp = out + '.tmp%d' % os.getpid()
    with open(tmp, 'w') as f:
        json.dump(clean(res), f, indent=1)
    os.replace(tmp, out)
    if not mag_tv:
        raise RuntimeError('%s %s: a mag run differs from its tv run' % (pair, tf))
    return res


def line(key, s):
    def g(v, fm):
        return fm % v if v is not None and not (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else '   n/a'
    return ('  %-28s trades %5d (L %5d / S %5d) %6.1f/yr  net %+9.3f%%  pf %6s  win %5s%%  maxDD %6.2f%%  '
            'h1r %+8.2f h2r %+8.2f (%d / %d)  raw/blk %d/%d  rsi/end %d/%d  hold %5s  exp %.3f' % (
                key, s['trades'], s['long'], s['short'], s['trades_per_year'], s['net_pct'], g(s['pf'], '%.3f'),
                g(s['win_pct'], '%.1f'), s['max_dd_pct'], s['h1r_pct'], s['h2r_pct'], s['h1_trades'], s['h2_trades'],
                s['raw_long'], s['blocked_long'], s['exit_rsi'], s['exit_end'], g(s['avg_bars_held'], '%.2f'),
                s['exposure']))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    save_trades = '--trades' in sys.argv
    if len(args) < 2 or args[0] not in M.WINDOWS or any(t not in TFS for t in args[1:]):
        print(__doc__)
        return 2
    pair = args[0]
    if len(args) > 2:
        # one fresh process per cell, one at a time: the peak memory is that of a single cell
        import subprocess
        rc = 0
        for tf in args[1:]:
            r = subprocess.run([sys.executable, '-I', os.path.abspath(__file__), pair, tf]
                               + (['--trades'] if save_trades else []))
            rc = rc or r.returncode
        return rc
    for tf in args[1:]:
        res = run_cell(pair, tf, save_trades)
        print("%s %s: %d bars, %d 1-minute sub-bars, longCond bars %d (with the filter's buyOk %d), ulp_sig %d, "
              '%.1fs, peak RSS %.2f GB -> out/inv_trsi_%s_%s.json' % (
                  pair, tf, res['bars'], res['sub_bars_1m'], res['sig_bars'], res['sig_bars_ok_filter_on'],
                  res['ulp_sig'], res['seconds'], res['peak_rss_gb'], pair, tf))
        for g in ('runs', 'runs_stress', 'runs_controls'):
            print(' %s' % g)
            for k, s in res[g].items():
                print(line(k, s))
        print('  checks: %r' % (res['checks'],), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
