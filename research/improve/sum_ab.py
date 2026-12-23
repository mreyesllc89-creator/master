"""Averages with 95% intervals: calendar months resampled for all markets together (settings and markets share their months)."""
import glob, os, sys, json, numpy as np, pandas as pd
import core as K
RNG = np.random.default_rng(5)
GROUP = {**{s: "metals" for s in ("XAUUSD", "XAGUSD")}, **{s: "energy" for s in ("WTICOUSD", "BCOUSD")}, **{s: "indices" for s in ("SPX500USD", "NAS100USD", "US30USD", "DE30EUR", "UK100GBP", "JP225USD")}}


def load(kind, base, tf, syms=None):
    out = []
    for f in sorted(glob.glob(f"{K.HERE}/res/ab_*_{base}_{tf}.npz")):
        s = os.path.basename(f).split("_")[1]
        if syms and s not in syms: continue
        a = np.load(f)[kind]; d = pd.DataFrame(a, columns=["set", "te", "tx", "side", "r", "risk"] + (["ctl"] if kind == "free" else [])); d["sym"] = s; out.append(d)
    d = pd.concat(out); d["month"] = d.te.values.astype("datetime64[ms]").astype("datetime64[M]").astype(int); d["year"] = 1970 + d.month // 12
    return d


def ci(d, col, reps=4000):
    """Mean of col over all trades and its 95% interval, months resampled."""
    d = d[d[col] == d[col]]; g = d.groupby("month")[col].agg(["sum", "count"]).values
    i = RNG.integers(len(g), size=(reps, len(g))); b = g[i, 0].sum(1) / g[i, 1].sum(1)
    return d[col].mean(), *np.percentile(b, [2.5, 97.5])


def line(name, net, free):
    m, a, b = ci(net, "r"); f, fa, fb = ci(free, "r"); free = free.assign(diff=free.r - free.ctl); q, qa, qb = ci(free, "diff"); c = np.nanmean(free.ctl)
    y = net.groupby("year").r.agg(["mean", "count"]); y = y[y["count"] >= 200]; x = net[net.r > 0].r.sum() / -net[net.r < 0].r.sum()
    print(f"{name:22s} {len(net):8d} trades  before costs {f:+.3f} [{fa:+.3f} {fb:+.3f}]  random time {c:+.3f}  signal minus random {q:+.3f} [{qa:+.3f} {qb:+.3f}]  after costs {m:+.3f} [{a:+.3f} {b:+.3f}] PF {x:.2f}  years > 0: {(y['mean'] > 0).sum()}/{len(y)}")
    return dict(name=name, trades=len(net), before=[f, fa, fb], random=float(c), minus_random=[q, qa, qb], after=[m, a, b], pf=x, years_pos=int((y["mean"] > 0).sum()), years=len(y))


if __name__ == "__main__":
    res = []
    for tf in ("H4", "D1"):
        n, f = load("net", "H1", tf), load("free", "H1", tf); res.append(line(f"{tf}, all {n.sym.nunique()} markets", n, f))
        first = res[-1]
        for d in (n, f): d["group"] = d.sym.map(lambda s: GROUP.get(s, "coins" if s.endswith("USDT") else "currencies"))
        for g in ("currencies", "metals", "energy", "indices", "coins"): res.append(line(f"{tf} {g}", n[n.group == g], f[f.group == g]))
        s = n.groupby("sym").r.mean(); first["markets"], first["markets_above_zero"] = len(s), int((s > 0).sum()); print(f"   {tf}: markets above zero after costs {(s > 0).sum()} of {len(s)}: " + ", ".join(f"{k} {v:+.3f}" for k, v in s[s > 0].items()))
    for sym in ("BTCUSDT", "XAUUSD"):
        for tf in ("M5", "M10", "M15", "M30", "H1", "H2", "H4", "D1"):
            if os.path.exists(f"{K.HERE}/res/ab_{sym}_M1_{tf}.npz"): res.append(line(f"{sym} {tf}", load("net", "M1", tf, [sym]), load("free", "M1", tf, [sym])))
    json.dump(res, open(f"{K.HERE}/res/ab.json", "w"), indent=1, default=float)
