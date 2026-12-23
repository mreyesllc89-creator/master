"""How the exit of P goes into the EA's inputs: "no target" (99R in the tests) against a far target of 20R. For a sell whose stop is 5% of the price or more even that target lies below zero:
the share of such trades, and the average without them. usage: far.py"""
import json, numpy as np, multiprocessing as mp
import core as K, run_n as N


def one(a):
    sym, per = a; mk = K.Mk(N.minutes(sym, per), *K.COST[sym]); o = {}
    for rr in (99.0, 20.0):
        R = []
        for p in K.settings(N.N):
            sg = mk.signals("H1", p)
            if len(sg): t, _ = K.trades(mk, "H1", dict(p, tp_mode=1, tp_rr=rr, trail_start=1.0, trail_dist=1.0), sg=sg); R.append(np.column_stack([t[:, 3], t[:, 4] / mk.o[t[:, 1].astype(int)], sg[t[:, 0].astype(int), 1]]))
        R = np.vstack(R); o[rr] = R
    z = o[99.0]; w = (z[:, 2] < 0) & (z[:, 1] >= .05)
    return a, float(z[:, 0].mean()), float(o[20.0][:, 0].mean()), float((z[:, 0] > 20).mean()), float(z[:, 1].max()), len(z), float(w.mean()), float(z[~w, 0].mean())


if __name__ == "__main__":
    with mp.get_context("spawn").Pool(4) as p:
        r = p.map(one, [("BTCUSDT", "used"), ("XAUUSD", "used"), ("BTCUSDT", "new"), ("XAUUSD", "new"), ("ETHUSDT", "used"), ("ETHUSDT", "new")])
    for a, x, y, s, m, n, w, q in r: print(f"{a[0]} {a[1]:4s} H1 {n} trades: no target {x:+.4f}R, target 20R {y:+.4f}R, trades beyond 20R {100 * s:.2f}%, widest stop {100 * m:.1f}% of the price; sells with a stop of 5% or more {100 * w:.1f}% of all trades, average without them {q:+.4f}R")
    json.dump([dict(market=a[0], period=a[1], no_target=x, target_20R=y, beyond_20R=s, widest_stop=m, trades=n, sells_with_target_below_zero=w, average_without_them=q) for a, x, y, s, m, n, w, q in r], open(f"{K.HERE}/res/far_target.json", "w"), indent=1)
