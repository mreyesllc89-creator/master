"""L: the EA's own inputs: average R of the random settings by the value of each input (Bitcoin and gold, M5 to H1, all years)."""
import numpy as np, pandas as pd, json
import core as K
from run_ce import boot, month
S = pd.DataFrame(K.settings(400)); print(S.columns.tolist())
for sym in ("BTCUSDT", "XAUUSD"):
    P = []
    for tf in ("M5", "M10", "M15", "M30", "H1"):
        z = np.load(f"{K.HERE}/res/ab_{sym}_M1_{tf}.npz")
        for k, nm in (("net", "after"), ("free", "before")):
            a = z[k]; P.append(pd.DataFrame(dict(n=a[:, 0].astype(int), te=a[:, 1], r=a[:, 4], cost=nm, tf=tf)))
    d = pd.concat(P)
    for c in [c for c in S.columns if S[c].map(str).nunique() <= 8]:
        v = d.n.map(S[c].map(str)); g = d.groupby([v, "cost"]).r.agg(["mean", "size"]).unstack(); m = g["mean"]
        if m["before"].max() - m["before"].min() > .03 or c.lower().startswith("htf"): print(sym, c, {k: (round(m.before[k], 3), round(m.after[k], 3)) for k in m.index})
