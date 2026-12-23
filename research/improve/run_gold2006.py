"""The lead of test A (gold on H2 and H4) on years before it: gold one-minute prices from 2006."""
import core as K, numpy as np, pandas as pd, glob, multiprocessing as mp, sys, time
from run_ce import boot, month
def part(a):
    tf, y0, y1 = a; d = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{K.HERE}/oanda_old/XAUUSD_1_*.parquet")) + sorted(glob.glob(f"{K.HERE}/oanda/XAUUSD_1_*.parquet")) if y0 <= int(p[-15:-11]) <= y1])
    d.index = K.server(pd.DatetimeIndex(pd.to_datetime(d.time.values, unit="s"))); d = d[d.index.dayofweek < 5]; d = d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]].astype(float)
    mk = K.Mk(d, *K.COST["XAUUSD"]); out = []
    for n, p in enumerate(K.settings(400)):
        sg = mk.signals(tf, p)
        for free in (0, 1):
            t, _ = K.trades(mk, tf, p, free=bool(free), sg=sg)
            if len(t): out.append(np.column_stack([np.full(len(t), n), np.full(len(t), free), mk.ms[t[:, 1].astype(int)], sg[t[:, 0].astype(int), 1], t[:, 3]]))
    return tf, np.vstack(out)
if __name__ == "__main__":
    with mp.get_context("spawn").Pool(3) as pool:
        for tf, t in pool.imap(part, [("H4", 2006, 2026), ("H2", 2006, 2026), ("H1", 2006, 2026)]):
            m = month(t[:, 2]); y = 1970 + m // 12; np.savez_compressed(f"{K.HERE}/res/gold_long_{tf}.npz", t=t)
            for a, b in ((2006, 2018), (2019, 2026), (2006, 2026)):
                f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; k = (y >= a) & (y <= b); n, r = k & (t[:, 1] == 0), k & (t[:, 1] == 1); g = pd.Series(t[n, 4]).groupby(y[n]).mean()
                print(f"gold {tf} {a}-{b}: {n.sum()} trades, before costs {f(boot(m[r], t[r, 4]))}, after {f(boot(m[n], t[n, 4]))}, PF {t[n & (t[:, 4] > 0), 4].sum() / -t[n & (t[:, 4] < 0), 4].sum():.2f}, years above zero {(g > 0).sum()}/{len(g)}, buys {t[n & (t[:, 3] > 0), 4].mean():+.3f}, sells {t[n & (t[:, 3] < 0), 4].mean():+.3f}")
            print("   by year:", " ".join(f"{int(v)}:{t[(y == v) & (t[:, 1] == 0), 4].mean():+.2f}" for v in np.unique(y)), flush=True)
