"""A and B: every setting on one market and chart. Trades with costs, trades without costs, and for each trade without costs four trades opened at random
times of the whole history with the same side, stop (in ATR), target (in R) and trailing. (First version: the same year. That let hindsight in: sells are
frequent in years that fall, and a random sell of such a year gains. Changed before the results were summed up.) usage: run_ab.py <job,job,...> <workers>; job = MARKET:base:TF"""
import sys, time, os, zlib, warnings, numpy as np, pandas as pd, multiprocessing as mp
import core as K
N = 400; DRAWS = 4
warnings.filterwarnings("ignore", message="Mean of empty slice")


def load(sym, base):
    if base == "M1": return pd.read_pickle(f"{K.HERE}/{'btc_m1' if sym == 'BTCUSDT' else 'xau_m1'}.pkl")
    return K.coin(sym, "1h", K.HERE + "/bin") if sym.endswith("USDT") else K.oanda(sym)


def control(mk, tf, p, tr, sg, rng):
    """R of the control trades, one row per trade: mean of DRAWS."""
    d = mk.tf(tf); ok = (d["row"] >= 0) & (d["atr"] == d["atr"]); k = tr[:, 0].astype(np.int64); s = sg[k]; e = tr[:, 1].astype(np.int64)
    ent = mk.o[e]; mult = (ent - s[:, 2]) * s[:, 1] / s[:, 4]
    rr = np.full(len(k), p["tp_rr"]) if p["tp_mode"] == 1 else ((s[:, 3] - p["anticip"] * (s[:, 3] - ent)) - ent) * s[:, 1] / ((ent - s[:, 2]) * s[:, 1])
    out = np.full((len(k), DRAWS), np.nan)
    pool = np.flatnonzero(ok)
    for q in range(DRAWS):
        i = pool[rng.integers(len(pool), size=len(k))]; er = d["row"][i]; en = mk.o[er]; sl = en - s[:, 1] * mult * d["atr"][i]
        for u in np.unique(rr.round(6)) if p["tp_mode"] == 1 else [None]:
            if u is None:                                              # the previous-hump target: as a target price, no other rule
                a = K.sim(er, s[:, 1], sl, en + s[:, 1] * rr * mult * d["atr"][i], mk.o, mk.h, mk.l, mk.c, mk.day, 0.0, 0.0, 0, 1.0, 0.0, 0.0, p["trail_start"], p["trail_dist"], 0, 0.0, np.zeros(len(er), np.int64))
            else:
                a = K.sim(er, s[:, 1], sl, sl, mk.o, mk.h, mk.l, mk.c, mk.day, 0.0, 0.0, 1, float(u), 0.0, 0.0, p["trail_start"], p["trail_dist"], 0, 0.0, np.zeros(len(er), np.int64))
            out[a[:, 0].astype(np.int64), q] = a[:, 3]
    return np.nanmean(out, axis=1) if len(out) else np.zeros(0)


def job(j):
    sym, base, tf = j.split(":"); t0 = time.time(); fn = f"{K.HERE}/res/ab_{sym}_{base}_{tf}.npz"
    bps, rate = K.COST[sym]; mk = K.Mk(load(sym, base), bps, rate); rng = np.random.default_rng(zlib.crc32(j.encode()))
    net, free = [], []
    for n, p in enumerate(K.settings(N)):
        sg = mk.signals(tf, p)
        if not len(sg): continue
        a, _ = K.trades(mk, tf, p, sg=sg); f, _ = K.trades(mk, tf, p, free=True, sg=sg)
        if len(a): net.append(np.column_stack([np.full(len(a), n), mk.ms[a[:, 1].astype(int)], mk.ms[a[:, 2].astype(int)], sg[a[:, 0].astype(int), 1], a[:, 3], a[:, 4] / mk.o[a[:, 1].astype(int)]]))
        if len(f): free.append(np.column_stack([np.full(len(f), n), mk.ms[f[:, 1].astype(int)], mk.ms[f[:, 2].astype(int)], sg[f[:, 0].astype(int), 1], f[:, 3], f[:, 4] / mk.o[f[:, 1].astype(int)], control(mk, tf, p, f, sg, rng)]))
    net, free = (np.vstack(x) if x else np.zeros((0, w)) for x, w in ((net, 6), (free, 7)))
    np.savez_compressed(fn, net=net, free=free)
    return f"{j}: {len(net)} trades, net {net[:, 4].mean() if len(net) else np.nan:+.3f}R, before costs {free[:, 4].mean() if len(free) else np.nan:+.3f}R, random time {np.nanmean(free[:, 6]) if len(free) else np.nan:+.3f}R ({time.time() - t0:.0f}s)"


if __name__ == "__main__":
    jobs = sys.argv[1].split(","); w = int(sys.argv[2])
    with mp.get_context("spawn").Pool(w, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(job, jobs): print(r, flush=True)
