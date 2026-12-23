"""Every signal of the 400 settings once (standard exit: stop at the pullback's extreme and 0.1 ATR, target 2R), and the facts about it. usage: sig.py <SYM> [placebo]"""
import sys, os, collections, numpy as np, pandas as pd, zlib
import core as K, run_g as G
S = K.settings(400)


def m1(sym): return pd.read_pickle(f"{K.HERE}/{dict(BTCUSDT='btc_m1', XAUUSD='xau_m1').get(sym, sym + '_m1')}.pkl")


def signals(mk, sym, tf, placebo=False):
    votes, ref = collections.Counter(), {}
    for p in S:
        for r in mk.signals(tf, p): k = (int(r[0]), int(r[1])); votes[k] += 1; ref[k] = r[2] + r[1] * p["buf"] * r[4]
    d = mk.tf(tf); keys = sorted(votes); i = np.array([k[0] for k in keys]); s = np.array([k[1] for k in keys], float); v = np.array([votes[k] for k in keys]); a = d["atr"][i]; e = d["row"][i]; sl = np.array([ref[k] for k in keys]) - s * 0.1 * a
    if placebo:                                                        # the same sides, stops in ATR and votes at random bars
        rng = np.random.default_rng(zlib.crc32(f"{sym}{tf}".encode())); mult = (mk.o[e] - sl) * s / a; pool = np.flatnonzero((d["row"] >= 0) & (d["atr"] == d["atr"]) & (np.arange(len(d["row"])) > 300))
        j = np.sort(rng.choice(pool, size=len(i), replace=False)); q = rng.permutation(len(i)); s, v, mult = s[q], v[q], mult[q]; i = j; a = d["atr"][i]; e = d["row"][i]; sl = mk.o[e] - s * mult * a
    z = np.zeros(len(e), np.int64); R = {}
    for free in (False, True):
        t = K.sim(e, s, sl, sl, mk.o, mk.h, mk.l, mk.c, mk.day, 0.0 if free else mk.bps * K.BPS / 2, 0.0 if free else mk.rate, 1, 2.0, 0.0, 0.0, 0.0, 0.5, 0, 0.0, z)
        r = np.full(len(e), np.nan); x = np.full(len(e), -1, np.int64); r[t[:, 0].astype(int)] = t[:, 3]; x[t[:, 0].astype(int)] = mk.ms[t[:, 2].astype(int)]; R[free] = (r, x)
    np.savez_compressed(f"{K.HERE}/res/sig_{sym}{'_placebo' if placebo else ''}_{tf}.npz", bar=i, side=s, sl=sl, atr=a, votes=v, te=mk.ms[e], tx=R[False][1], after=R[False][0], before=R[True][0], entry=mk.o[e])


def main(sym, placebo):
    mk = K.Mk(m1(sym), *K.COST[sym]); tag = sym + ("_placebo" if placebo else "")
    for tf in G.TFS: signals(mk, sym, tf, placebo)
    out = dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), GOLD=K.oanda("XAUUSD")) if sym.endswith("USDT") else dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), SILVER=K.oanda("XAGUSD"), BTC=K.coin("BTCUSDT", "1h", K.HERE + "/bin"))
    d = pd.concat([G.facts(tag, tf, mk, out) for tf in G.TFS]).reset_index(drop=True); d.to_pickle(f"{K.HERE}/res/facts_{tag}.pkl"); print(tag, len(d), f"before {d.before.mean():+.3f} after {d.after.mean():+.3f}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], len(sys.argv) > 2)
