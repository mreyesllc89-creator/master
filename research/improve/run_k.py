"""K: the filter with one position at a time per chart and other spreads. usage: run_k.py <SYM> [seed of the model, 1 = as planned]"""
import sys, json, numpy as np, pandas as pd
import core as K, filt as F
from sig import m1
from run_ce import boot, month
sym = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; tag = sym + (f"_seed{seed}" if seed != 1 else ""); d = F.get(sym).reset_index(drop=True); q = F.walk(F.get("BTCUSDT") if sym != "XAUUSD" and sym != "BTCUSDT" else d, d, seed=seed); q["plain"] = (q.H1_ema50.fillna(q.ema50) > 0) & (q.H4_ema50 > 0); q["all"] = True
mk = K.Mk(m1(sym), *K.COST[sym]); L = {}
for tf in ("M5", "M10", "M15", "M30", "H1"):
    z = np.load(f"{K.HERE}/res/sig_{sym}_{tf}.npz"); e = np.searchsorted(mk.ms, z["te"])
    for name, k, ra in (("20", 1, mk.rate), ("10", .5, mk.rate), ("5", .25, mk.rate), ("none", 0, 0.0)):
        t = K.sim(e, z["side"], z["sl"], z["sl"], mk.o, mk.h, mk.l, mk.c, mk.day, k * mk.bps * K.BPS / 2, ra, 1, 2.0, 0.0, 0.0, 0.0, 0.5, 0, 0.0, np.zeros(len(e), np.int64)); i = t[:, 0].astype(int)
        L[(tf, name)] = {(int(a), int(b)): (r, int(x)) for a, b, r, x in zip(z["te"][i], z["side"][i], t[:, 3], mk.ms[t[:, 2].astype(int)])}
f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; res = []; ALL = {}
for rule, col in (("no filter", "all"), ("plain trend rule", "plain"), ("learning filter", "keep")):
    for cost in ("none", "5", "10", "20"):
        rows = []
        for tf, g in q[q[col]].sort_values("te").groupby("chart"):
            free = 0; M = L[(tf, cost)]
            for te, s in zip(g.te.values, g.side.values):
                if te < free: continue
                v = M.get((int(te), int(s)))
                if v is None: continue
                rows.append((te, v[0], tf)); free = v[1] + 1
        t = pd.DataFrame(rows, columns=["te", "r", "chart"]).sort_values("te"); ALL[(rule, cost)] = t; y = t.groupby(1970 + month(t.te.values) // 12).r; cum = t.r.cumsum(); x = dict(sym=sym, rule=rule, spread=cost, trades=len(t), mean=boot(month(t.te.values), t.r.values), pf=float(t.r[t.r > 0].sum() / -t.r[t.r < 0].sum()), total=float(t.r.sum()), drawdown=float((cum.cummax() - cum).max()), by_year={int(a): round(float(b), 3) for a, b in y.mean().items()}, by_chart={a: round(float(b), 3) for a, b in t.groupby("chart").r.mean().items()}); res.append(x)
        print(f"{sym} {rule:17s} spread {cost:4s} {x['trades']:6d} trades {f(x['mean'])} PF {x['pf']:.2f} total {x['total']:+.0f}R, worst fall {x['drawdown']:.0f}R, years {list(x['by_year'].values())} charts {x['by_chart']}", flush=True)
def diff(a, b, reps=4000):
    """Mean of a minus mean of b, the same months drawn for both."""
    ma, mb = month(a.te.values), month(b.te.values); M = np.unique(np.r_[ma, mb]); ia, ib = np.searchsorted(M, ma), np.searchsorted(M, mb); n = len(M); w = np.random.default_rng(5).integers(n, size=(reps, n)); c = lambda i, x=None: np.bincount(i, x, n)[w].sum(1)
    d = c(ia, a.r.values) / c(ia) - c(ib, b.r.values) / c(ib); return [float(a.r.mean() - b.r.mean()), *map(float, np.percentile(d, [2.5, 97.5]))]
for cost in ("none", "5", "10", "20"):
    for rule in ("plain trend rule", "learning filter"): x = dict(sym=sym, rule=rule + " minus no filter", spread=cost, diff=diff(ALL[(rule, cost)], ALL[("no filter", cost)])); res.append(x); print(f"{sym} spread {cost:4s} {x['rule']:34s} {f(x['diff'])}")
pd.concat([t.assign(rule=k[0], spread=k[1]) for k, t in ALL.items()]).to_pickle(f"{K.HERE}/res/k_{tag}.pkl")
json.dump(res, open(f"{K.HERE}/res/k_{tag}.json", "w"), indent=1)
