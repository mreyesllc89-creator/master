"""Describes the trades of P by side: buys and sells on H1, H2 and H4 with the trailing exit. No new variant. usage: sides.py"""
import json, numpy as np, multiprocessing as mp
import core as K, run_n as N
from sum_n import level, f


def one(a):
    sym, per, tf = a; mk = K.Mk(N.minutes(sym, per), *K.COST[sym]); mo = mk.ms.astype("datetime64[ms]").astype("datetime64[M]").astype(int); m0 = int(mo.min()); X = np.zeros((2, 2, int(mo.max()) - m0 + 1, 5))
    for p in K.settings(N.N):
        sg = mk.signals(tf, p)
        if not len(sg): continue
        for v, q in enumerate((p, dict(p, tp_mode=1, tp_rr=99.0, trail_start=1.0, trail_dist=1.0))):
            t, _ = K.trades(mk, tf, q, sg=sg); s = sg[t[:, 0].astype(np.int64), 1]; m = mo[t[:, 1].astype(np.int64)] - m0
            for k, side in enumerate((1, -1)):
                w = s == side
                for c, y in ((0, np.ones(w.sum())), (1, t[w, 3])): X[v, k, :, c] += np.bincount(m[w], y, X.shape[2])
    return a, X


if __name__ == "__main__":
    J = [(s, p, t) for s in ("BTCUSDT", "XAUUSD") for p in ("new", "used") for t in ("H1", "H2", "H4")]; res = []
    with mp.get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
        for (s, p, t), X in pool.imap(one, J):
            for v, e in enumerate(("own exits", "trailing exit")):
                x = {k: level(X[v, i]) for i, k in enumerate(("buys", "sells"))}; share = float(X[v, 0, :, 0].sum() / X[v, :, :, 0].sum()); res.append(dict(market=s, period=p, chart=t, exit=e, share_buys=share, **x)); print(f"{s} {p:4s} {t} {e:13s} buys {f(x['buys'])} sells {f(x['sells'])} share of buys {100 * share:.0f}%", flush=True)
    json.dump(res, open(f"{K.HERE}/res/sides.json", "w"), indent=1)
