"""Look-ahead test: the price history is cut at the entry (only the entry's opening price is kept), signals and facts are rebuilt from that and compared. usage: cut.py <SYM> <n per chart> <seed>"""
import sys, os, collections, numpy as np, pandas as pd
import core as K, run_g as G
from sig import m1, S
sym, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); b = m1(sym)[["open", "high", "low", "close"]]; F = pd.read_pickle(f"{K.HERE}/res/facts_{sym}.pkl"); rng = np.random.default_rng(seed); ms = b.index.values.astype("datetime64[ms]").astype(np.int64)
out = dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), GOLD=K.oanda("XAUUSD")) if sym != "XAUUSD" else dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), SILVER=K.oanda("XAGUSD"), BTC=K.coin("BTCUSDT", "1h", K.HERE + "/bin"))
bad = 0; done = 0; worst = 0.0
for tf in G.TFS:
    g = F[(F.chart == tf) & (F.te > ms[0] + 200 * 86400000)]; g = g.iloc[rng.choice(len(g), n, replace=False)]
    for _, r in g.iterrows():
        te = int(r.te); j = int(np.searchsorted(ms, te)); x = b.iloc[max(0, j - 700000):j + 1].copy(); x.iloc[-1] = x.open.iloc[-1]                  # nothing after the opening price of the entry minute
        mk = K.Mk(x, *K.COST[sym]); d = mk.tf(tf); i = int(np.flatnonzero(d["row"] == len(x) - 1)[-1]); v = 0; ref = None
        for p in S:
            for q in mk.signals(tf, p):
                if int(q[0]) == i and int(q[1]) == int(r.side): v += 1; ref = q[2] + q[1] * p["buf"] * q[4]
        if ref is None: print("signal not found", tf, te); bad += 1; continue
        a = d["atr"][i]; tag = f"CUT{sym}{seed}"; np.savez(f"{K.HERE}/res/sig_{tag}_{tf}.npz", bar=np.array([i]), side=np.array([r.side]), sl=np.array([ref - r.side * .1 * a]), atr=np.array([a]), votes=np.array([v]), te=np.array([te]), tx=np.array([te]), after=np.zeros(1), before=np.zeros(1), entry=np.array([x.open.iloc[-1]]))
        f = G.facts(tag, tf, mk, {k: o[o.index + pd.Timedelta(hours=1) <= pd.Timestamp(te, unit="ms")] for k, o in out.items()}).iloc[0]; os.remove(f"{K.HERE}/res/sig_{tag}_{tf}.npz"); done += 1
        for c in F.columns:
            if c in ("tx", "after", "before", "chart"): continue
            u, w = float(r[c]), float(f[c]); e = 0 if (u != u and w != w) else abs(u - w) / max(1, abs(u)); worst = max(worst, e if e == e else 9)
            if not e < 1e-3: bad += 1; print("DIFFERENT", tf, te, c, u, w)
print(f"{sym}: {done} signals rebuilt from the past only, {len(F.columns) - 4} facts each, {bad} different, largest relative difference {worst:.1e}")
