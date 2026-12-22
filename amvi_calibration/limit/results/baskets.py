# Baskets of the k steadiest candidates (in the search window's own order), each member with 1/k
# of the risk: result = average of the members. Market and limit searches, three periods.
import json, os, sys
import numpy as np
sys.path.insert(0, '/workspace/master/amvi_calibration/tools')
import final_eval as F, space, sweep
FRESH = ("2026-11-01", "2026-12-21")
PER = {"search": F.SEARCH, "untouched": F.PRESAMPLE, "fresh": FRESH}
ctx = {"search": sweep.load_context(start=sweep.LOAD_START, end=F.SEARCH[1], sec_start=F.SEARCH[0]),
       "untouched": sweep.load_context(start=F.PRE_LOAD, end=F.PRESAMPLE[1], sec_start=F.PRESAMPLE[0]),
       "fresh": sweep.load_context(start=sweep.LOAD_START, end=FRESH[1], sec_start=FRESH[0])}
out = {}
TFS = tuple(int(x) for x in os.environ.get("BASKET_TFS", "5,10").split(","))
for mode, root in (("market", "/workspace/master/amvi_calibration/results"), ("limit", "/workspace/master/amvi_calibration/limit/results")):
    os.environ["AMVI_EXEC"] = mode
    for tf in TFS:
        cands = json.load(open(f"{root}/holdout_{tf}m.json"))["candidates"]
        for per, (a, b) in PER.items():
            ft, fund = ctx[per]
            trs = [F.trades_for(ft, fund, tf, space.normalize(c["setting"]), a, b, fee=F.BASE_FEE, slip=1) for c in cands]
            trs_s = [F.trades_for(ft, fund, tf, space.normalize(c["setting"]), a, b, fee=F.STRESS_FEE, slip=3) for c in cands]
            for k in (5, 10, 25):
                sel = trs[:k]
                r = np.concatenate([t["r"] for t in sel]) / k
                et = np.concatenate([t["entry_t"] for t in sel])
                xt = np.concatenate([t["exit_t"] for t in sel])
                o = np.argsort(xt, kind="stable"); eq = np.cumsum(r[o]); dd = float((np.maximum.accumulate(np.maximum(eq, 0)) - eq).max()) if r.size else 0.0
                tot = float(r.sum()); st = float(np.concatenate([t["r"] for t in trs_s[:k]]).sum() / k)
                wk = F.week_resample({"r": r, "entry_t": et}, (a, b)) if per != "fresh" and r.size else None
                pos = float(np.mean([t["r"].sum() > 0 for t in sel]))
                out[f"{mode}|{tf}|{per}|{k}"] = dict(total=tot, stress=st, dd=dd, weeks=wk, members_pos=pos, trades=int(r.size))
                print(f"{mode:6} {tf:>2}m {per:9} top {k:2}: {tot:+6.1f}R (stressed {st:+6.1f}R), drawdown {dd:4.1f}R, "
                      + (f"positive in {wk*100:5.1f}% of resamples, " if wk is not None else "") + f"{pos*100:3.0f}% of members positive, {r.size} trades in all", flush=True)
old = json.load(open("/workspace/master/amvi_calibration/limit/results/baskets.json")) if os.path.exists("/workspace/master/amvi_calibration/limit/results/baskets.json") else {}
old.update(out)
json.dump(old, open("/workspace/master/amvi_calibration/limit/results/baskets.json", "w"), indent=1)
