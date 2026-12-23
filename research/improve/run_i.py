"""I: exits and costs on the same signals. usage: run_i.py <SYM,...> <workers>"""
import sys, json, numpy as np, pandas as pd, multiprocessing as mp
import core as K
from sig import m1
from run_ce import boot, month
EX = {"target 2R, no trailing": (2.0, 0.0, 0.5), "target 1R": (1.0, 0.0, 0.5), "target 1.5R": (1.5, 0.0, 0.5), "target 3R": (3.0, 0.0, 0.5), "target 5R": (5.0, 0.0, 0.5),
      "2R, trailing from 0.5R at 0.5R": (2.0, 0.5, 0.5), "2R, trailing from 1R at 0.3R": (2.0, 1.0, 0.3), "2R, trailing from 1R at 0.5R": (2.0, 1.0, 0.5), "2R, trailing from 1R at 1R": (2.0, 1.0, 1.0), "3R, trailing from 1R at 1R": (3.0, 1.0, 1.0), "no target, trailing from 1R at 1R": (99.0, 1.0, 1.0)}
def job(sym):
    mk = K.Mk(m1(sym), *K.COST[sym]); out = []
    for tf in ("M5", "M10", "M15", "M30", "H1"):
        z = np.load(f"{K.HERE}/res/sig_{sym}_{tf}.npz"); e = np.searchsorted(mk.ms, z["te"]); n0 = np.zeros(len(e), np.int64); m = month(z["te"])
        def go(rr, ts, td, half, rate):
            t = K.sim(e, z["side"], z["sl"], z["sl"], mk.o, mk.h, mk.l, mk.c, mk.day, half, rate, 1, rr, 0.0, 0.0, ts, td, 0, 0.0, n0); r = np.full(len(e), np.nan); r[t[:, 0].astype(int)] = t[:, 3]; return r
        h = mk.bps * K.BPS / 2
        for k, (rr, ts, td) in EX.items():
            for c, (hh, ra) in dict(before=(0.0, 0.0), after=(h, mk.rate)).items(): out.append(pd.DataFrame(dict(sym=sym, tf=tf, what=k, cost=c, m=m, r=go(rr, ts, td, hh, ra))))
        for k, (hh, ra) in {"spread 20": (h, 0.2), "spread 10": (h / 2, 0.2), "spread 5": (h / 4, 0.2), "spread 20, no overnight charge": (h, 0.0), "spread 10, no overnight charge": (h / 2, 0.0)}.items(): out.append(pd.DataFrame(dict(sym=sym, tf=tf, what=k, cost="ladder", m=m, r=go(2.0, 0.0, 0.5, hh, ra))))
    d = pd.concat(out); return d[d.r == d.r]
if __name__ == "__main__":
    S = sys.argv[1].split(",")
    with mp.get_context("spawn").Pool(int(sys.argv[2])) as p: d = pd.concat(p.map(job, S))
    f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; pf = lambda r: r[r > 0].sum() / -r[r < 0].sum(); res = []
    for name, g in [("Bitcoin", d[d.sym == "BTCUSDT"]), ("four other coins", d[d.sym.isin(["ETHUSDT", "BNBUSDT", "XRPUSDT", "SOLUSDT"])]), ("Gold", d[d.sym == "XAUUSD"])]:
        if not len(g): continue
        print("==", name); base = g[(g.what == "target 2R, no trailing") & (g.cost == "before")]
        for k in EX:
            b, a = (g[(g.what == k) & (g.cost == c)] for c in ("before", "after")); x = dict(name=name, exit=k, before=boot(b.m.values, b.r.values), after=boot(a.m.values, a.r.values), pf=float(pf(a.r))); res.append(x); print(f"  {k:36s} before {f(x['before'])}  after {f(x['after'])}  PF {x['pf']:.2f}")
        for k in ("spread 20", "spread 10", "spread 5", "spread 20, no overnight charge", "spread 10, no overnight charge"):
            a = g[(g.what == k) & (g.cost == "ladder")]; x = dict(name=name, cost=k, after=boot(a.m.values, a.r.values), pf=float(pf(a.r)), by_tf={t: float(v) for t, v in a.groupby("tf").r.mean().items()}); res.append(x)
            if name == "Bitcoin": print(f"  {k:36s} after {f(x['after'])}  PF {x['pf']:.2f}  " + " ".join(f"{t} {x['by_tf'][t]:+.3f}" for t in ("M5", "M10", "M15", "M30", "H1")))
    json.dump(res, open(f"{K.HERE}/res/exits_costs.json", "w"), indent=1)
