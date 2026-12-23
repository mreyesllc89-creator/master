"""Checks of the learning filter. usage: filt.py <job,job,...> <workers>"""
import os, sys, json, time; os.environ["OMP_NUM_THREADS"] = os.environ.get("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd, multiprocessing as mp
import core as K
from run_ce import boot, month
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
BASE = dict(max_depth=3, max_iter=300, learning_rate=.03, min_samples_leaf=200, random_state=1); NOT = ("te", "tx", "after", "before", "chart")
GROUPS = dict(cost=["cost_r", "stop_atr", "atr_bps"], clock=["hour", "weekday"], outside=[f"{n}_{h}h" for n in ("EURUSD", "NAS100", "GOLD") for h in (4, 24, 120)], higher=[f"{f}_{k}" for f in ("H1", "H4", "D1") for k in ("ema50", "slope")] + ["day_ret1", "day_ret5", "day_ret20", "in_prev_day", "from_open", "day_range"],
              chart=["body", "range", "place"] + [f"ret{n}" for n in (1, 3, 6, 12, 24, 48, 96)] + ["atr_100", "atr_rank", "macd", "macd_1", "macd_3", "stoch", "rsi", "ema50", "ema200", "hump_bars"], signal=["side", "votes", "tf"])


def get(tag): d = pd.read_pickle(f"{K.HERE}/res/facts_{tag}.pkl"); d["year"] = 1970 + month(d.te.values) // 12; return d


def walk(tr, te, par=None, drop=(), only=None, scramble=False, seed=1, target="after"):
    """Train on every year before y (trades closed before it), forecast year y of te. Returns the test rows with forecast and keep (above the 70% point of the training forecasts)."""
    F = [c for c in tr.columns if c not in NOT + ("year",) and c not in drop and (only is None or c in only)]; out = []; rng = np.random.default_rng(seed)
    for y in range(max(2022, te.year.min() + (2 if tr is te else 0)), 2027):
        a = int(pd.Timestamp(f"{y}-01-01").value // 10**6); t = tr[(tr.tx < a) & (tr.te < a)]; u = te[te.year == y]; T = t[target].values.clip(-3, 3)
        if scramble:
            m = month(t.te.values); T = T.copy()
            for v in np.unique(m): k = np.flatnonzero(m == v); T[k] = T[rng.permutation(k)]
        g = HGB(**{**BASE, "random_state": seed, **(par or {})}).fit(t[F], T); p = g.predict(u[F]); out.append(u.assign(f=p, keep=p > np.quantile(g.predict(t[F]), .7)))
    return pd.concat(out)


def summary(q):
    m, w = month(q.te.values), q.keep.values; r = dict(signals=len(q), kept=int(w.sum()), all_before=boot(m, q.before.values), all_after=boot(m, q.after.values), before=boot(m[w], q.before.values[w]), after=boot(m[w], q.after.values[w]), skill_before=boot(m, q.before.values, w), skill_after=boot(m, q.after.values, w),
                                                by_year={int(k): round(float(v), 3) for k, v in q[w].groupby("year").after.mean().items()}, by_chart={k: round(float(v), 3) for k, v in q[w].groupby("chart").after.mean().items()}); return r


JOBS = {}
for s in ("ETHUSDT", "BNBUSDT", "XRPUSDT", "SOLUSDT"):
    JOBS[f"G1 {s} trained on Bitcoin"] = lambda s=s: walk(get("BTCUSDT"), get(s))
    JOBS[f"G1 {s} trained on itself"] = lambda s=s: (lambda d: walk(d, d))(get(s))
JOBS["G2 random moments"] = lambda: (lambda d: walk(d, d))(get("BTCUSDT_placebo"))
JOBS["G2 trained on signals, used on random moments"] = lambda: walk(get("BTCUSDT"), get("BTCUSDT_placebo"))
for n in (1, 2, 3): JOBS[f"G3 scrambled {n}"] = lambda n=n: (lambda d: walk(d, d, scramble=True, seed=n))(get("BTCUSDT"))
JOBS["G4 as planned"] = lambda: (lambda d: walk(d, d))(get("BTCUSDT"))
for n, p in dict(depth2=dict(max_depth=2), depth4=dict(max_depth=4), depth6=dict(max_depth=6), trees150=dict(max_iter=150), trees600=dict(max_iter=600), leaf1000=dict(min_samples_leaf=1000)).items(): JOBS[f"G4 {n}"] = lambda p=p: (lambda d: walk(d, d, par=p))(get("BTCUSDT"))
for n in (2, 3, 4): JOBS[f"G4 seed {n}"] = lambda n=n: (lambda d: walk(d, d, seed=n))(get("BTCUSDT"))
for g in GROUPS:
    JOBS[f"G5 without {g}"] = lambda g=g: (lambda d: walk(d, d, drop=GROUPS[g]))(get("BTCUSDT")); JOBS[f"G5 only {g}"] = lambda g=g: (lambda d: walk(d, d, only=GROUPS[g]))(get("BTCUSDT"))


def do(n): t = time.time(); r = summary(JOBS[n]()); r["name"] = n; r["sec"] = time.time() - t; return r


if __name__ == "__main__":
    want = [n for n in JOBS if any(n.startswith(x) for x in sys.argv[1].split(","))]; f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; res = []
    with mp.get_context("spawn").Pool(int(sys.argv[2])) as pool:
        for r in pool.imap(do, want, chunksize=1):
            res.append(r); print(f"{r['name']:46s} keeps {100 * r['kept'] / r['signals']:3.0f}%  all before {r['all_before'][0]:+.3f} after {r['all_after'][0]:+.3f} | kept before {f(r['before'])} after {f(r['after'])} | skill before costs {f(r['skill_before'])} | years {list(r['by_year'].values())}", flush=True)
    fn = f"{K.HERE}/res/filter.json"; old = {x["name"]: x for x in json.load(open(fn))} if os.path.exists(fn) else {}; old.update({r["name"]: r for r in res}); json.dump(list(old.values()), open(fn, "w"), indent=1)
