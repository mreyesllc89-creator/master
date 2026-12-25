# The 30m limit pick with only the execution changed: market or limit entry, 0.05% on every fill
# or 0.02% on limit fills (entry and target). Base costs otherwise. Output: exec_30m_pick.txt.
# Run from amvi_calibration/tools: NUMBA_NUM_THREADS=3 python3 ../limit/results/checks/exec_30m_pick.py
import json, sys
sys.path.insert(0, '/workspace/master/amvi_calibration/tools')
import amvi_exec as X, final_eval as F, space, sweep
fin = json.load(open('/workspace/master/amvi_calibration/limit/results/final_30m.json')); p = space.normalize(fin['setting'])
FRESH = ("2026-11-01", "2026-12-21")
ctx = {'search': sweep.load_context(start=sweep.LOAD_START, end=F.SEARCH[1], sec_start=F.SEARCH[0]),
       'untouched': sweep.load_context(start=F.PRE_LOAD, end=F.PRESAMPLE[1], sec_start=F.PRESAMPLE[0]),
       'fresh': sweep.load_context(start=sweep.LOAD_START, end=FRESH[1], sec_start=FRESH[0])}
per = {'search': F.SEARCH, 'untouched': (fin['eval']['pre_from'], F.PRESAMPLE[1]), 'fresh': FRESH}
var = {'market, 0.05% on every fill (the lab rule)': dict(entry_mode=0, taker=X.TAKER, maker=X.TAKER, maker_targets=False),
       'market, maker-priced targets': dict(entry_mode=0, taker=X.TAKER, maker=X.MAKER, maker_targets=True),
       'limit, 0.05% on every fill': dict(entry_mode=1, taker=X.TAKER, maker=X.TAKER, maker_targets=False),
       'limit, maker on limit fills (the file)': dict(entry_mode=1, maker_targets=True)}
for vn, kw in var.items():
    row = []
    for pn, (a, b) in per.items():
        ft, fund = ctx[pn]; t = X.trades_x(ft, fund, 30, p, a, b, **kw)
        fr = f", {100*(1-t['n_unfilled']/t['n_limit']):.0f}% filled" if t['n_limit'] else ''
        row.append(f"{pn} {t['r'].sum():+6.1f}R ({t['r'].size} tr{fr})")
    print(f"{vn:<44} " + " | ".join(row))
