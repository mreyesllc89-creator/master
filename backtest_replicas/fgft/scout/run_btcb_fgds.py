"""run_btcb_fgds.py: ONE default fgds run on the out-of-time pair BTCB, chart 60, window 1698796800..1731801600
(2023-11-01 .. 2024-11-17), path 'mag' (5-minute sub-bars: data/BTCB_1.parquet holds the 5-minute rows) and
path 'tv', cost 'ours'; the calib_fgds.py default setting (DEFAULT_P with the grid's scale-free sizing).

The canonical module fgds.py knows the pairs BTC and XAU only (fgds.WINDOWS, fgds.COSTS): this script registers
BTCB on the IMPORTED module objects at run time (WINDOWS['BTCB'] = the window above, COSTS[c]['BTCB'] =
COSTS[c]['BTC'], i.e. BTC's cost model) without editing any file. fgf reads data/BTCB_<tf>.parquet by name.
Writes fgft/scout/out/btcb_fgds_60.json. Usage: python3 -I run_btcb_fgds.py
"""
import json
import math
import os
import sys
import time

W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W)
import numpy as np  # noqa: E402
import fgf  # noqa: E402
import fgds  # noqa: E402
import calib_fgds as C  # noqa: E402

OUT = os.path.join(W, 'fgft', 'scout', 'out')
os.makedirs(OUT, exist_ok=True)
PAIR, TF = 'BTCB', '60'
START, END = 1698796800, 1731801600

fgds.WINDOWS[PAIR] = (START, END)
for c in fgds.COSTS:
    fgds.COSTS[c][PAIR] = fgds.COSTS[c]['BTC']


def clean(v):
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, (np.integer, int)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        v = float(v)
        return None if math.isnan(v) else ('inf' if math.isinf(v) else v)
    return v


def main():
    p = C.normalize(C.DEFAULT_P)
    sig = {k: p[k] for k in C.SIGNAL_DIMS}
    x = {k: p[k] for k in C.EXIT_DIMS}
    sp = C.signal_params(sig)
    res = {'pair': PAIR, 'tf': TF, 'window': [START, END], 'setting': p, 'prepare_params': sp, 'runs': {}}
    t0 = time.time()
    P = fgds.prepare(PAIR, TF, sp)
    res['prepare_s'] = round(time.time() - t0, 3)
    res['bars'] = int(P['n'])
    res['perm_share'] = {'buyOk': float(P['buyOk'].mean()), 'sellOk': float(P['sellOk'].mean())}
    res['counts'] = clean(P['counts'])
    print(f'prepare {res["prepare_s"]}s, {P["n"]} bars, buyOk {res["perm_share"]["buyOk"]:.3f} sellOk {res["perm_share"]["sellOk"]:.3f}',
          flush=True)
    for path in ('mag', 'tv'):
        for cost in ('ours', 'stress'):
            X = C.exit_params(x, PAIR, TF, path, cost)
            t0 = time.time()
            R = fgds.simulate(P, X)
            dt = time.time() - t0
            s = fgds.summary(P, R)
            if path == 'mag':
                sub = P['sub']
                ptr = sub[0]
                per = np.diff(ptr)
                res['sub_bars'] = {'n': int(ptr[-1]), 'per_chart_bar_min': int(per.min()), 'per_chart_bar_max': int(per.max()),
                                   'seconds_between_first_two': int(sub[5][1] - sub[5][0]) if len(sub) > 5 and len(sub[5]) > 1 else None}
            res['runs'][f'{path}/{cost}'] = dict(clean(s), simulate_s=round(dt, 3))
            print(f'{path}/{cost}: {dt:.2f}s trades {s["trades"]} net {s["net_pct"]:.2f}% h1r {s["h1r_pct"]:.2f} h2r {s["h2r_pct"]:.2f} '
                  f'pf {s["pf"]:.3f} dd {s["max_dd_pct"]:.2f} exits sl/tp/zone/rev/opp/end {s["exit_sl"]}/{s["exit_tp"]}/{s["exit_zone"]}/'
                  f'{s["exit_reverse"]}/{s["exit_opp"]}/{s["exit_end"]}', flush=True)
    print('sub-bars:', res.get('sub_bars'))
    json.dump(clean(res), open(os.path.join(OUT, 'btcb_fgds_60.json'), 'w'), indent=1)
    print('wrote', os.path.join(OUT, 'btcb_fgds_60.json'))


if __name__ == '__main__':
    main()
