"""J: what the filter looks at. Fifths of a fact (cut on 2020-2021), mean R before costs, Bitcoin 2022-2026, and the same sign on the other coins."""
import numpy as np, pandas as pd
import core as K, filt as F
b = F.get("BTCUSDT"); o = pd.concat([F.get(s) for s in ("ETHUSDT", "BNBUSDT", "XRPUSDT", "SOLUSDT")]); rows = []
for c in [c for c in b.columns if c not in F.NOT + ("year",)]:
    cut = np.nanquantile(b[c][b.year <= 2021], [.2, .4, .6, .8]); g = lambda d: np.searchsorted(cut, d[c].values)
    if len(np.unique(cut)) < 4: continue
    x, y, z = b[b.year <= 2021], b[b.year >= 2022], o[o.year >= 2022]; T = [d.groupby(g(d)).before.mean().reindex(range(5)).values for d in (x, y, z)]; yr = y.assign(q=g(y)).pivot_table(index="year", columns="q", values="before")
    rows.append((c, T[0][4] - T[0][0], T[1][4] - T[1][0], T[2][4] - T[2][0], int((np.sign((yr[4] - yr[0]).values) == np.sign(T[1][4] - T[1][0])).sum()), T[1], cut))
rows.sort(key=lambda r: -abs(r[2])); print("fact            top-bottom 2020-21 | Bitcoin 2022-26 | coins 2022-26 | years same sign | fifths Bitcoin 2022-26")
for r in rows[:22]: print(f"{r[0]:14s} {r[1]:+.3f} | {r[2]:+.3f} | {r[3]:+.3f} | {r[4]}/5 | {np.round(r[5], 3).tolist()} cuts {np.round(r[6], 2).tolist()}")
