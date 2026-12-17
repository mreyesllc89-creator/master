"""probe: (a) pre-window history in the BTC / XAU / BTCB bar files; (b) amvi warm-up on BTCB: first window bar where
every enabled timeframe's AMVI value is finite, per chart TF."""
import sys, os, json, time
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W); sys.path.insert(0, W + '/fgft')
import numpy as np, pandas as pd
import calib_fgft as R
R.register_pair('BTCB')
import amvi
out = {}
for pair, win in (('BTC', amvi.WINDOWS['BTC']), ('XAU', amvi.WINDOWS['XAU']), ('BTCB', amvi.WINDOWS['BTCB'])):
    d = pd.read_parquet(f'{W}/data/{pair}_60.parquet')
    out[pair] = {'data_first_t_open': int(d.t_open.min()), 'window_start': int(win[0]), 'pre_window_days': round((win[0] - int(d.t_open.min())) / 86400, 1),
                 'data_last_t_close': int(d.t_close.max()), 'window_end': int(win[1])}
print(json.dumps(out, indent=1))
Q = amvi._check(amvi._merge(amvi.DEFAULTS, {}))
print('enabled:', {k: Q[k] for k in amvi.EN_KEYS}, 'periods', (Q['fastATRPeriod'], Q['slowATRPeriod'], Q['stdDevPeriod'], Q['candleRangePeriod'], Q['normalizationPeriod']), 'noRepaint', Q['noRepaint'])
per = (Q['fastATRPeriod'], Q['slowATRPeriod'], Q['stdDevPeriod'], Q['candleRangePeriod'], Q['normalizationPeriod'])
wts = (Q['aatrWeight'], Q['vrWeight'], Q['nsdWeight'], Q['acrWeight'])
ltf = Q['ltfRule'] if Q['noRepaint'] else 'first'
s0, e0 = amvi.WINDOWS['BTCB']
res = {}
for tf in ('15', '60', '240'):
    b = amvi._bars('BTCB', tf)
    tc = b['t_close']
    w0 = int(np.searchsorted(tc, s0, 'left')); w1 = int(np.searchsorted(tc, e0, 'right'))
    last_nan_t = None
    per_tf = {}
    for T, on in zip(amvi.TFS, [Q[k] for k in amvi.EN_KEYS]):
        if not on:
            continue
        v = amvi._v_on_chart('BTCB', tf, w0, w1, per, wts, Q['noRepaint'], ltf, T)
        nan = np.flatnonzero(np.isnan(v[1:]))
        if len(nan):
            t = int(tc[w0 + nan[-1]])
            per_tf[T] = {'nan_bars': int(len(nan)), 'last_nan_t_close': t, 'days_from_start': round((t - s0) / 86400, 1)}
            last_nan_t = t if last_nan_t is None else max(last_nan_t, t)
        else:
            per_tf[T] = {'nan_bars': 0}
    res[tf] = {'window_bars': w1 - w0, 'per_tf': per_tf, 'first_all_finite_t_close': last_nan_t, 'days_from_start': round(((last_nan_t or s0) - s0) / 86400, 1)}
    print(tf, json.dumps(res[tf]))
json.dump({'history': out, 'amvi_btcb': res}, open(W + '/fgft/analysis/probe_warmup.json', 'w'), indent=1)
