# The 30m plateau tie: the three settings the neighbour screen rated equally (share 1.0) with limit
# entries, on 2021-2023 with both executions; and where the pick ranks among the group test's 400
# random settings (the same draw as untouched_check.py: seed 77 + 30, rows with 30 trades per half).
import json, os, sys
from multiprocessing import get_context
import numpy as np
sys.path.insert(0, '/workspace/master/amvi_calibration/tools')
import final_eval as F, holdout, space, sweep
LR = '/workspace/master/amvi_calibration/limit/results'
TF = 30
pl = json.load(open(f'{LR}/plateau_{TF}m.json'))['picks']
tied = [p['row'] for p in pl if round(p['share_both_positive'], 2) == 1.0]
print('plateau order (row, share both positive, median worst half t):', [(p['row'], round(p['share_both_positive'], 2), round(p['median_worst_t'], 2)) for p in pl[:6]])
d, settings = holdout.load(os.path.join(LR, 'sweeps'), TF)
M = holdout.split_masks(d['gross'].shape[1]); cnt = d['cnt']
ok = np.nonzero((cnt[:, M['h1']].sum(1) >= 30) & (cnt[:, M['h2']].sum(1) >= 30))[0]
rnd = np.random.default_rng(77 + TF).choice(ok, size=min(400, ok.size), replace=False)
ft, fund = sweep.load_context(start=F.PRE_LOAD, end=F.PRESAMPLE[1], sec_start=F.PRESAMPLE[0])
sweep.precompute(ft, TF)
sweep.G.update(ft=ft, fund=fund, chart_tf=TF, start_ms=sweep.ms(F.PRESAMPLE[0]), end_ms=sweep.ms(F.PRESAMPLE[1]))
def work(row):
    r = sweep.evaluate(settings[int(row)])
    return int(row), float((r['gross'].astype(np.float64) - holdout.BASE_FEE * r['feeu'] - r['fund']).sum()), int(r['n'])
out = {}
for mode in ('limit', 'market'):
    os.environ['AMVI_EXEC'] = mode
    rows = list(tied) + ([int(i) for i in rnd] if mode == 'limit' else [])
    with get_context('fork').Pool(4) as pool:
        res = pool.map(work, rows, chunksize=4)
    out[mode] = {r: (t, n) for r, t, n in res}
    for r in tied:
        print(f'{mode:6} row {r:5}: 2021-2023 {out[mode][r][0]:+6.1f}R in {out[mode][r][1]} trades')
rt = np.array([out['limit'][int(i)][0] for i in rnd])
wf = np.array([not settings[int(i)]['inverted'] for i in rnd])
pick = out['limit'][tied[0]][0]
print(f'400 random settings (limit entries): median {np.median(rt):+.1f}R, at or above the pick ({pick:+.1f}R): {np.mean(rt >= pick)*100:.1f}%;'
      f' with the filter only ({wf.sum()}): median {np.median(rt[wf]):+.1f}R, at or above the pick {np.mean(rt[wf] >= pick)*100:.1f}%, 90th pct {np.percentile(rt[wf],90):+.1f}R, 95th pct {np.percentile(rt[wf],95):+.1f}R')
json.dump(dict(tied=tied, results={m: {str(k): v for k, v in o.items()} for m, o in out.items()}, random_rows=[int(i) for i in rnd]),
          open(f'{LR}/checks/tie_30m.json', 'w'), indent=1)
