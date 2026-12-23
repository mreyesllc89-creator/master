"""N1 to N5: gains with 95% intervals (the same months drawn for both sides), years better, and the level reached."""
import json, os, sys, numpy as np
import core as K
from run_n import VAR
V = {v: i for i, v in enumerate(VAR)}; T5 = ("M5", "M10", "M15", "M30", "H1"); T7 = ("M2", "M3") + T5
GROUPS = {"new": (("Bitcoin and Ethereum 2017 to 2019", ("BTCUSDT", "ETHUSDT")), ("Bitcoin 2017 to 2019", ("BTCUSDT",)), ("Ethereum 2017 to 2019", ("ETHUSDT",)), ("Gold 2006 to 2018", ("XAUUSD",))),
          "used": (("Bitcoin 2020 to 2026", ("BTCUSDT",)), ("Ethereum 2020 to 2026", ("ETHUSDT",)), ("Gold 2019 to 2026", ("XAUUSD",)))}
f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"


def get(syms, per, tfs, v):
    """Months x (trades, sum, gains, losses, cost share), added over markets, charts and variants."""
    P = [np.load(f"{K.HERE}/res/n_{s}_{per}_{t}.npz") for s in syms for t in tfs]; m0 = min(int(p["m0"]) for p in P); m1 = max(int(p["m0"]) + p["A"].shape[1] for p in P); X = np.zeros((m1 - m0, 5))
    for p in P:
        for q in v: a = p["A"][V[q]]; k = int(p["m0"]) - m0; X[k:k + len(a)] += a
    if per == "new": X = X[:(2020 - 1970) * 12 - m0]               # the two hours of 1 January 2020 (server time) belong to the later years
    return X, m0


def level(X, reps=4000):
    w = np.random.default_rng(5).integers(len(X), size=(reps, len(X))); b = X[w, 1].sum(1) / X[w, 0].sum(1); return [float(X[:, 1].sum() / X[:, 0].sum()), *map(float, np.percentile(b, [2.5, 97.5]))]


def gain(A, B, m0, reps=4000):
    w = np.random.default_rng(5).integers(len(A), size=(reps, len(A))); r = lambda X: X[w, 1].sum(1) / np.maximum(X[w, 0].sum(1), 1); y = 1970 + (m0 + np.arange(len(A))) // 12; d = []
    for k in np.unique(y):
        a, b = A[y == k].sum(0), B[y == k].sum(0)
        if a[0] >= 100 and b[0] >= 100: d.append(a[1] / a[0] - b[1] / b[0])
    return [float(A[:, 1].sum() / A[:, 0].sum() - B[:, 1].sum() / B[:, 0].sum()), *map(float, np.percentile(r(A) - r(B), [2.5, 97.5]))], int((np.array(d) > 0).sum()), len(d)


if __name__ == "__main__":
    res = []
    for per in ("new", "used"):
        for name, syms in GROUPS[per]:
            if not all(os.path.exists(f"{K.HERE}/res/n_{s}_{per}_{t}.npz") for s in syms for t in T7): print("not complete:", name); continue
            print("==", name); L = {}
            for t in T7: X, m0 = get(syms, per, (t,), ("as it is",)); Z, _ = get(syms, per, (t,), ("as it is, no costs",)); E, _ = get(syms, per, (t,), ("trailing exit",)); L[t] = dict(trades=int(X[:, 0].sum()), after=level(X), before=level(Z)[0], pf=float(X[:, 2].sum() / X[:, 3].sum()), cost_share=float(X[:, 4].sum() / X[:, 0].sum()), trailing=level(E), trailing_pf=float(E[:, 2].sum() / E[:, 3].sum()))
            print("   charts: " + " | ".join(f"{t} {L[t]['after'][0]:+.3f} (no costs {L[t]['before']:+.3f}, cost {100 * L[t]['cost_share']:.0f}% of the stop)" for t in T7))
            C = [("N1 H1 instead of M5", ("H1",), ("as it is",), ("M5",), ("as it is",)), ("N2 cost rule", T5, ("cost rule",), T5, ("as it is",)), ("N3 higher-timeframe filter on", T5, ("filter step 1", "filter step 2"), T5, ("filter off",)), ("N4 trailing exit", T5, ("trailing exit",), T5, ("as it is",)), ("N5 H1, cost rule and filter", ("H1",), ("cost rule and filter",), ("M5",), ("as it is",)),
                 ("(not planned) trailing exit on H1", ("H1",), ("trailing exit",), ("H1",), ("as it is",)), ("(not planned) M15 to H1 instead of M2 to M10", ("M15", "M30", "H1"), ("as it is",), ("M2", "M3", "M5", "M10"), ("as it is",))]
            for nm, ta, va, tb, vb in C:
                A, m0 = get(syms, per, ta, va); B, _ = get(syms, per, tb, vb); g, y, n = gain(A, B, m0); lv = level(A); x = dict(name=name, period=per, change=nm, gain=g, years_better=y, years=n, without=level(B), with_=lv, pf=float(A[:, 2].sum() / A[:, 3].sum()), trades_kept=float(A[:, 0].sum() / B[:, 0].sum())); res.append(x)
                print(f"   {nm:44s} gain {f(g)} better in {y}/{n} years | from {x['without'][0]:+.3f} to {f(lv)} PF {x['pf']:.2f}")
            res.append(dict(name=name, period=per, charts=L))
    json.dump(res, open(f"{K.HERE}/res/n.json", "w"), indent=1)
