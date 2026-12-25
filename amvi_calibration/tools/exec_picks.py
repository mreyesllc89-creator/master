"""The existing picks and candidate groups with limit-order entries: no new choice.

usage: python exec_picks.py [results_dir]

Every timeframe's pick (results/final_<m>m.json) and its steadiest candidates
(results/holdout_<m>m.json) were chosen with market orders and the lab's 0.05% on every fill.
Here the same settings run with
  market   as chosen: market entry, 0.05% on every fill
  limit    entry by limit order at the signal close, valid one candle (amvi_exec), maker 0.02%
           on the limit entry and on targets, 0.05% on every other fill
on the search window (where they were chosen), the untouched period 2021-01 to 2023-10 (a
second look: it graded them before) and the fresh period from 2026-11-01 (no step has seen it).
The candidates' result as a group is their average: all of them traded with 1/n of the risk.
Writes results/exec_picks.json and prints the table.
"""
import json
import os
import sys

import numpy as np

import amvi_exec as X
import final_eval as F
import make_pine
import space
import sweep

FRESH = ("2026-11-01", "2026-12-21")
PERIODS = {"search": F.SEARCH, "untouched": F.PRESAMPLE, "fresh": FRESH}
VARIANTS = {"market": dict(entry_mode=0, taker=X.TAKER, maker=X.TAKER, maker_targets=False),
            "limit": dict(entry_mode=1, lim_off=0.0, lim_bars=1, maker_targets=True)}


def stats(tr, period):
    r = tr["r"]
    out = dict(total=float(r.sum()), n=int(r.size), fee=float(tr["fee_r"].sum()))
    if r.size:
        eq = np.cumsum(r)
        out["dd"] = float((np.maximum.accumulate(np.maximum(eq, 0.0)) - eq).max())
        out["weeks_pos"] = float(F.week_resample(tr, period)) if period != FRESH else None
        out["fill_rate"] = (1 - tr["n_unfilled"] / tr["n_limit"]) if tr.get("n_limit") else None
    return out


def run(res_dir):
    ctx = {"search": sweep.load_context(start=sweep.LOAD_START, end=F.SEARCH[1], sec_start=F.SEARCH[0]),
           "untouched": sweep.load_context(start=F.PRE_LOAD, end=F.PRESAMPLE[1], sec_start=F.PRESAMPLE[0]),
           "fresh": sweep.load_context(start=sweep.LOAD_START, end=FRESH[1], sec_start=FRESH[0])}
    out = []
    for tf in space.CHART_TFS:
        name = make_pine.TF_NAME[tf]
        fin = json.load(open(os.path.join(res_dir, f"final_{tf}m.json")))
        hold = json.load(open(os.path.join(res_dir, f"holdout_{tf}m.json")))
        row = dict(tf=tf, name=name, verdict=fin["verdict"], pick={}, group={})
        for per, (a, b) in PERIODS.items():
            ft, fund = ctx[per]
            start = fin["eval"].get("pre_from", a) if per == "untouched" else a
            for vn, kw in VARIANTS.items():
                p = space.normalize(fin["setting"])
                tr = X.trades_x(ft, fund, tf, p, start, b, **kw)
                row["pick"][f"{per}|{vn}"] = stats(tr, (start, b))
                tots = []
                for c in hold["candidates"]:
                    t2 = X.trades_x(ft, fund, tf, space.normalize(c["setting"]), a, b, **kw)
                    tots.append(float(t2["r"].sum()))
                tots = np.array(tots)
                row["group"][f"{per}|{vn}"] = dict(mean=float(tots.mean()), share_positive=float((tots > 0).mean()), n=len(tots))
        out.append(row)
        pk, gp = row["pick"], row["group"]
        print(f"{name:>4} {fin['verdict']:<16}" + " | ".join(
            f"{per}: pick {pk[per + '|market']['total']:+6.1f} -> {pk[per + '|limit']['total']:+6.1f}R "
            f"({pk[per + '|limit']['n']} tr), group {gp[per + '|market']['mean']:+6.1f} -> {gp[per + '|limit']['mean']:+6.1f}R"
            for per in PERIODS), flush=True)
    json.dump(out, open(os.path.join(res_dir, "exec_picks.json"), "w"), indent=1)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results"))
