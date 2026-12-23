"""M: the filter on slower charts. usage: run_m.py facts <M1|M2> | run_m.py walk <M1|M2>"""
import os, sys, json, glob, time; os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np, pandas as pd, multiprocessing as mp
import core as K, run_g as G, sig as SG, filt as F
from run_ab import load
from run_ce import boot, month
f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"


def gold_long():
    d = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{K.HERE}/oanda_old/XAUUSD_1_*.parquet")) + sorted(glob.glob(f"{K.HERE}/oanda/XAUUSD_1_*.parquet"))]); d.index = K.server(pd.DatetimeIndex(pd.to_datetime(d.time.values, unit="s"))); d = d[d.index.dayofweek < 5]
    return d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]].astype(float)


def facts(a):
    kind, sym, tfs = a; mk = K.Mk(gold_long() if kind == "M2" else load(sym, "H1"), *K.COST[sym]); out = []
    for tf in tfs: SG.signals(mk, f"{kind}{sym}", tf); out.append(G.facts(f"{kind}{sym}", tf, mk, {}).assign(sym=sym))
    return pd.concat(out)


def year(a):
    kind, y = a; d = pd.read_pickle(f"{K.HERE}/res/facts_{kind}.pkl"); X = [c for c in d.columns if c not in F.NOT + ("year", "sym")]; s = int(pd.Timestamp(f"{y}-01-01").value // 10**6); t, u = d[(d.tx < s) & (d.te < s)], d[d.year == y]
    g = F.HGB(**F.BASE).fit(t[X], t.after.values.clip(-3, 3)); p = g.predict(u[X]); return u.assign(f=p, keep=p > np.quantile(g.predict(t[X]), .7))[["te", "tx", "after", "before", "chart", "sym", "year", "side", "f", "keep"]]


def single(q):
    """One position at a time per market and chart."""
    out = []
    for _, g in q.sort_values("te").groupby(["sym", "chart"]):
        free = 0; k = np.zeros(len(g), bool)
        for i, (te, tx) in enumerate(zip(g.te.values, g.tx.values)):
            if te >= free: k[i] = True; free = tx + 1
        out.append(g[k])
    return pd.concat(out)


if __name__ == "__main__":
    kind = sys.argv[2]; t0 = time.time()
    if sys.argv[1] == "facts":
        jobs = [("M2", "XAUUSD", (tf,)) for tf in ("H1", "H2", "H4")] if kind == "M2" else [("M1", s, ("H2", "H4")) for s in K.COST]
        with mp.get_context("spawn").Pool(3 if kind == "M1" else 2) as p: d = pd.concat(p.map(facts, jobs, chunksize=1)).reset_index(drop=True)
        d["year"] = 1970 + month(d.te.values) // 12; d.to_pickle(f"{K.HERE}/res/facts_{kind}.pkl"); print(kind, len(d), "signals", f"before {d.before.mean():+.3f} after {d.after.mean():+.3f}", d.year.min(), d.year.max(), f"({time.time() - t0:.0f}s)")
    else:
        with mp.get_context("spawn").Pool(3) as p: q = pd.concat(p.map(year, [(kind, y) for y in range(2013 if kind == "M1" else 2010, 2027)], chunksize=1)).reset_index(drop=True)
        q.to_pickle(f"{K.HERE}/res/walk_{kind}.pkl"); m = month(q.te.values); w = q.keep.values; R = dict(kind=kind, signals=len(q), kept=int(w.sum()), all_before=boot(m, q.before.values), all_after=boot(m, q.after.values), kept_before=boot(m[w], q.before.values[w]), kept_after=boot(m[w], q.after.values[w]), minus_rest_before=boot(m, q.before.values, w), minus_rest_after=boot(m, q.after.values, w))
        print(f"== {kind}: {len(q)} signals, kept {100 * w.mean():.0f}% | all before {f(R['all_before'])} after {f(R['all_after'])} | kept before {f(R['kept_before'])} after {f(R['kept_after'])} | kept minus rest before {f(R['minus_rest_before'])} after {f(R['minus_rest_after'])}")
        for nm, x in (("no filter", single(q)), ("learning filter", single(q[q.keep]))):
            y = x.groupby("year").after.mean(); z = x.groupby("sym").after.mean(); r = x.after; R[nm] = dict(trades=len(x), after=boot(month(x.te.values), r.values), before=boot(month(x.te.values), x.before.values), pf=float(r[r > 0].sum() / -r[r < 0].sum()), by_year={int(k): round(float(v), 3) for k, v in y.items()}, by_market={k: round(float(v), 3) for k, v in z.items()}, by_chart={k: round(float(v), 3) for k, v in x.groupby("chart").after.mean().items()}, by_side={int(k): round(float(v), 3) for k, v in x.groupby("side").after.mean().items()})
            v = R[nm]; print(f"   one position at a time, {nm}: {len(x)} trades, before {f(v['before'])}, after {f(v['after'])}, PF {v['pf']:.2f}, years above zero {(y > 0).sum()}/{len(y)}, markets {(z > 0).sum()}/{len(z)}, charts {v['by_chart']}, sides {v['by_side']}\n      years {v['by_year']}")
        json.dump(R, open(f"{K.HERE}/res/m_{kind}.json", "w"), indent=1); print(f"({time.time() - t0:.0f}s)")
