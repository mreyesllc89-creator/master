"""perm_timing.py: seconds of fgf.fgf_permissions on BTC chart 15 and 60 for fgfTf in 5, 15, 60, 240, D
with zoneMode follow (parent T, zones T / 2T / 4T; D -> D / W / M), one process.

Per (chart, fgfTf): bars = seconds to load / build the bar files the setting needs (first use in the
process), cold = a call with the filter-series caches cleared (fgf._FILTER / _DIR) but the bars loaded,
warm = a second call that differs only in fgfLast (reuses the filter series: chart-level work only),
check = a third call that differs only in fgfCheck. Also the permitted shares.
Writes fgft/scout/out/perm_timing.json. Usage: python3 -I perm_timing.py
"""
import json
import os
import sys
import time

W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W)
import numpy as np  # noqa: E402
import fgf  # noqa: E402

OUT = os.path.join(W, 'fgft', 'scout', 'out')
os.makedirs(OUT, exist_ok=True)
START, END = 1731801600, 1794873600          # BTC window (CALIB_SPEC.md)


def follow(t):
    if t == 'D':
        return dict(fgfParentTf='D', fgfZTf1='D', fgfZTf2='W', fgfZTf3='M')
    m = int(t)
    return dict(fgfParentTf=str(m), fgfZTf1=str(m), fgfZTf2=str(2 * m), fgfZTf3=str(4 * m))


def share(df):
    return dict(rows=int(len(df)), buyOk=float(df['buyOk'].mean()), sellOk=float(df['sellOk'].mean()),
                open_=float(df['open_'].mean()), newSig=int(df['newSig'].sum()))


res = {'window': [START, END], 'bars_load_s': {}, 'cells': {}}
t0 = time.time()
fgf._bars('BTC', '1')
res['bars_load_s']['1'] = round(time.time() - t0, 3)
for chart in ('15', '60'):
    for t in ('5', '15', '60', '240', 'D'):
        p = dict(fgfTf=t, **follow(t))
        need = [chart, t, p['fgfParentTf'], p['fgfZTf1'], p['fgfZTf2'], p['fgfZTf3']]
        for tfn in need:
            if tfn not in res['bars_load_s']:
                t0 = time.time()
                fgf._bars('BTC', tfn)
                res['bars_load_s'][tfn] = round(time.time() - t0, 3)
        fgf._FILTER.clear()
        fgf._DIR.clear()
        t0 = time.time()
        df = fgf.fgf_permissions('BTC', chart, START, END, p)
        cold = time.time() - t0
        t0 = time.time()
        df2 = fgf.fgf_permissions('BTC', chart, START, END, dict(p, fgfLast='Minutes', fgfMinutes=60))
        warm = time.time() - t0
        t0 = time.time()
        df3 = fgf.fgf_permissions('BTC', chart, START, END, dict(p, fgfCheck='Candle close'))
        check = time.time() - t0
        r = dict(cold_s=round(cold, 3), warm_lastMinutes60_s=round(warm, 3), warm_checkClose_s=round(check, 3),
                 params=p, default=share(df), minutes60=share(df2), candle_close=share(df3))
        res['cells'][f'BTC_{chart}_fgfTf{t}'] = r
        print(f'chart {chart} fgfTf {t:>3}: cold {cold:6.2f}s  warm(Minutes 60) {warm:6.2f}s  warm(Candle close) {check:6.2f}s '
              f'| buyOk {r["default"]["buyOk"]:.3f} sellOk {r["default"]["sellOk"]:.3f} rows {r["default"]["rows"]} '
              f'| Minutes60 buyOk {r["minutes60"]["buyOk"]:.3f} sellOk {r["minutes60"]["sellOk"]:.3f}', flush=True)
print('bars load s:', res['bars_load_s'])
json.dump(res, open(os.path.join(OUT, 'perm_timing.json'), 'w'), indent=1)
print('wrote', os.path.join(OUT, 'perm_timing.json'))
