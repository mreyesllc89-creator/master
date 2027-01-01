# Information only (not a selection): the 30m limit pick with a one-day time stop (48 candles).
# Run from amvi_calibration/tools: AMVI_EXEC=limit NUMBA_NUM_THREADS=3 python3 ../limit/results/checks/timestop_30m.py
import json, sys
sys.path.insert(0, '/workspace/master/amvi_calibration/tools')
import final_eval as F, space, sweep
FRESH = ("2026-11-01", "2026-12-21")
fin = json.load(open('/workspace/master/amvi_calibration/limit/results/final_30m.json'))
ctx = {'search': sweep.load_context(start=sweep.LOAD_START, end=F.SEARCH[1], sec_start=F.SEARCH[0]),
       'untouched': sweep.load_context(start=F.PRE_LOAD, end=F.PRESAMPLE[1], sec_start=F.PRESAMPLE[0]),
       'fresh': sweep.load_context(start=sweep.LOAD_START, end=FRESH[1], sec_start=FRESH[0])}
per = {'search': F.SEARCH, 'untouched': (fin['eval']['pre_from'], F.PRESAMPLE[1]), 'fresh': FRESH}
for mb in (0, 48):
    s = dict(fin['setting']); s['max_bars'] = mb; p = space.normalize(s)
    row = []
    for pn, (a, b) in per.items():
        ft, fund = ctx[pn]
        t = F.trades_for(ft, fund, 30, p, a, b, fee=F.BASE_FEE, slip=1)
        ts = F.trades_for(ft, fund, 30, p, a, b, fee=F.STRESS_FEE, slip=3)
        h = (t['exit_t'] - t['entry_t']) / 3.6e6
        row.append(f"{pn} {t['r'].sum():+5.1f}R (stressed {ts['r'].sum():+5.1f}R, {t['r'].size} trades, longest {h.max():.0f} h)")
    print(f"time stop {'off' if mb == 0 else str(mb) + ' candles (1 day)'}: " + ' | '.join(row))
