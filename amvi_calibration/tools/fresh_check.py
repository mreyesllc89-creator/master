"""The picks, the candidates and random settings on data that no step has seen.

usage: python fresh_check.py [results_dir] [start] [end] [n_random]

The calibration chose on 2023-11 to 2026-10 and was graded on 2021-01 to 2023-10. Every bar
from FRESH_START on came later. For every chart timeframe this runs, at base costs (0.05% per
side, 1 tick, funding where the archive has it):
  pick        the timeframe's pick (results/final_<m>m.json)
  candidates  the 25 steadiest candidates (12 on 1m) of results/holdout_<m>m.json, each on
              its own; "as a group" = their average, i.e. the result of trading all of them
              with 1/25 of the risk each
  random      n_random random settings of the search that trade with the filter and had at
              least 30 trades in each half of the search window (the baseline)
50 days are few trades: the numbers say whether anything broke, not whether an edge holds.
Writes results/fresh_check.json and prints the table.
"""
import json
import os
import sys

import numpy as np

import amvi_exec as X
import final_eval as F
import holdout as H
import make_pine
import space
import sweep

FRESH_START, FRESH_END = "2026-11-01", "2026-12-21"


def total(tr):
    return float(tr["r"].sum()), int(tr["r"].size)


def run(res_dir, start=FRESH_START, end=FRESH_END, n_random=400, seed=11):
    ctx = sweep.load_context(start=sweep.LOAD_START, end=end, sec_start=start)
    ft, fund = ctx
    rng = np.random.default_rng(seed)
    out = []
    print(f"fresh period {start} to {end} (end exclusive), base costs; funding where published; execution {X.mode()}")
    for tf in space.CHART_TFS:
        name = make_pine.TF_NAME[tf]
        if not os.path.exists(os.path.join(res_dir, f"final_{tf}m.json")):
            continue
        fin = json.load(open(os.path.join(res_dir, f"final_{tf}m.json")))
        hold = json.load(open(os.path.join(res_dir, f"holdout_{tf}m.json")))

        def one(p):
            return total(F.trades_for(ft, fund, tf, space.normalize(p), start, end, fee=F.BASE_FEE, slip=1))
        pk = one(fin["setting"])
        cands = [one(c["setting"]) for c in hold["candidates"]]
        d, settings = H.load(os.path.join(res_dir, "sweeps"), tf)
        cnt = d["cnt"]
        ok = (cnt[:, :18].sum(1) >= 30) & (cnt[:, 18:].sum(1) >= 30)
        pool = [i for i in np.nonzero(ok)[0] if not settings[i]["inverted"]]
        pick_rows = rng.choice(pool, min(n_random, len(pool)), replace=False)
        rnd = [one(settings[i]) for i in pick_rows]
        cr = np.array([c[0] for c in cands])
        rr = np.array([r[0] for r in rnd])
        row = dict(tf=tf, name=name, verdict=fin["verdict"], pick_total=pk[0], pick_n=pk[1],
                   cand_mean=float(cr.mean()), cand_pos=float((cr > 0).mean()), cand_n_mean=float(np.mean([c[1] for c in cands])),
                   n_cand=len(cands), random_mean=float(rr.mean()), random_median=float(np.median(rr)), random_pos=float((rr > 0).mean()),
                   random_pos_traded=float((rr[[r[1] > 0 for r in rnd]] > 0).mean()) if any(r[1] > 0 for r in rnd) else 0.0,
                   random_p90=float(np.percentile(rr, 90)), n_random=len(rnd))
        out.append(row)
        print(f"{name:>4} {fin['verdict']:<16} pick {pk[0]:+6.2f}R in {pk[1]:3d} trades | {len(cands)} candidates as a group {cr.mean():+6.2f}R "
              f"({(cr > 0).mean() * 100:3.0f}% positive, {np.mean([c[1] for c in cands]):5.1f} trades each) | {len(rnd)} random with-the-filter: "
              f"mean {rr.mean():+6.2f}R, median {np.median(rr):+6.2f}R, {(rr > 0).mean() * 100:3.0f}% positive, 90th percentile {np.percentile(rr, 90):+6.2f}R",
              flush=True)
    json.dump(out, open(os.path.join(res_dir, "fresh_check.json"), "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    run(a[0] if a else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results"),
        a[1] if len(a) > 1 else FRESH_START, a[2] if len(a) > 2 else FRESH_END, int(a[3]) if len(a) > 3 else 400)
