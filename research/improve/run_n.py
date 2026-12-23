"""N1 to N5: does each change also help in years that no test has used? usage: run_n.py jobs <MARKET:new|used:TF,...> <workers>  (one file of monthly sums per job)
new = Bitcoin and Ethereum 2017 to 2019, gold 2006 to 2018; used = the years of tests A to M."""
import sys, os, glob, time, numpy as np, pandas as pd, multiprocessing as mp
import core as K
N = 400; CAP = 0.10
FILE = {("BTCUSDT", "used"): "btc_m1", ("ETHUSDT", "used"): "ETHUSDT_m1", ("XAUUSD", "used"): "xau_m1", ("BTCUSDT", "new"): "BTCUSDT_2017_m1", ("ETHUSDT", "new"): "ETHUSDT_2017_m1", ("XAUUSD", "new"): "xau_2006_m1", **{(s, "used"): s + "_m1" for s in ("BNBUSDT", "XRPUSDT", "SOLUSDT", "XAGUSD", "WTICOUSD", "EURUSD", "GBPUSD", "USDJPY", "NAS100USD", "SPX500USD", "DE30EUR")}}
VAR = ("as it is", "cost rule", "filter off", "filter step 1", "filter step 2", "trailing exit", "cost rule and filter", "as it is, no costs")


def minutes(sym, per):
    f = f"{K.HERE}/{FILE[(sym, per)]}.pkl"
    if not os.path.exists(f):                                          # gold 2006 to 2018 and the eight other markets of P3
        d = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{K.HERE}/{'oanda_old' if per == 'new' else 'oanda_m1'}/{sym}_1_*.parquet"))]); d.index = K.server(pd.DatetimeIndex(pd.to_datetime(d.time.values, unit="s"))); d = d[(d.index.dayofweek < 5) & (d.index < ("2019-01-01" if per == "new" else "2027-01-01"))]
        d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]].astype(float).to_pickle(f"{f}.{os.getpid()}"); os.replace(f"{f}.{os.getpid()}", f)
    return pd.read_pickle(f)


def job(j):
    sym, per, tf = j.split(":"); t0 = time.time(); bps, rate = K.COST[sym]; mk = K.Mk(minutes(sym, per), bps, rate); M0 = 1970 * 12; mo = (mk.ms.astype("datetime64[ms]").astype("datetime64[M]").astype(int)); m0, m1 = int(mo.min()), int(mo.max()) + 1
    A = np.zeros((len(VAR), m1 - m0, 5)); P = np.zeros((len(VAR), N, 4))  # by month: trades, sum of R, gains, losses, sum of cost / stop distance; by setting: the first four

    def add(v, p, sg, free=False):
        if not len(sg): return
        t, _ = K.trades(mk, tf, p, free=free, sg=sg)
        if not len(t): return
        m = mo[t[:, 1].astype(np.int64)] - m0; r = t[:, 3]; c = share(sg)[t[:, 0].astype(np.int64)]
        for q, w in enumerate((np.ones(len(r)), r, np.maximum(r, 0), np.maximum(-r, 0), c)): A[v, :, q] += np.bincount(m, w, m1 - m0)
        P[v, n] = len(r), r.sum(), np.maximum(r, 0).sum(), np.maximum(-r, 0).sum()

    def share(sg):                                                     # round-trip cost as a share of the distance from the entry price to the stop
        px = mk.o[sg[:, 5].astype(np.int64)]; return px * bps * K.BPS / np.abs(px - sg[:, 2])
    for n, p in enumerate(K.settings(N)):
        raw = mk.signals(tf, dict(p, htf_step=0))
        if not len(raw): continue
        i = raw[:, 0].astype(np.int64); S = {0: raw}
        for h in (1, 2): x = K.HTF[tf][h - 1]; S[h] = raw[mk.bias(tf, x, p["htf_ema"])[i] == raw[:, 1]] if x else raw
        own = p["htf_step"]; sg = S[own]; cap = lambda z: z[share(z) <= CAP] if len(z) else z
        add(0, p, sg); add(1, p, cap(sg)); add(2, p, S[0]); add(3, p, S[1]); add(4, p, S[2]); add(5, dict(p, tp_mode=1, tp_rr=99.0, trail_start=1.0, trail_dist=1.0), sg); add(6, p, cap(S[own or 1])); add(7, p, sg, True)
    np.savez_compressed(f"{K.HERE}/res/n_{sym}_{per}_{tf}.npz", A=A, P=P, m0=m0)
    f = lambda v: f"{A[v, :, 1].sum() / max(A[v, :, 0].sum(), 1):+.3f}"
    return f"{j}: {int(A[0, :, 0].sum())} trades, cost {100 * A[0, :, 4].sum() / A[0, :, 0].sum():.0f}% of the stop, " + ", ".join(f"{VAR[v]} {f(v)}" for v in range(len(VAR))) + f" ({time.time() - t0:.0f}s)"


if __name__ == "__main__":
    with mp.get_context("spawn").Pool(int(sys.argv[3]), maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(job, sys.argv[2].split(",")): print(r, flush=True)
