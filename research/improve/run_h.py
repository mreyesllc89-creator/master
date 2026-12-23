"""H: five textbook entries on the same 27 markets, H4 and D1, usual numbers, same costs. Stops checked on the chart's own bars (only a stop is in the market: no
order inside the bar matters), all other exits at the next open."""
import sys, json, numpy as np, pandas as pd, numba as nb, multiprocessing as mp, os
import core as K
from run_ce import boot, month


@nb.njit(cache=True)
def walk(o, h, l, c, atr, day, go, out_l, out_s, k, half, rate, reverse):
    """go: +1/-1 = enter at the next open (0 none). out_l / out_s: leave a long / short at the next open. k: first stop in ATR. One position at a time."""
    n = len(o); res = np.empty((n, 6)); m = 0; pos = 0; ent = sl = risk = 0.0; e = 0; px0 = 0.0
    for i in range(n - 1):
        j = i + 1
        if pos != 0:                                                  # bar i closed: exit rule, then the stop on bar j
            leave = (out_l[i] if pos > 0 else out_s[i]) or (reverse and go[i] == -pos)
            px = np.nan
            if leave: px = o[j] - pos * px0 * half
            else:
                if (o[j] - pos * px0 * half - sl) * pos <= 0: px = o[j] - pos * px0 * half
                elif ((l[j] if pos > 0 else h[j]) - pos * px0 * half - sl) * pos <= 0: px = sl
            if px == px:
                r = (px - ent) * pos / risk - px0 * rate / 365.0 * (day[j] - day[e]) / risk
                res[m, 0] = e; res[m, 1] = j; res[m, 2] = pos; res[m, 3] = r; res[m, 4] = risk / px0; res[m, 5] = 0; m += 1; pos = 0
                if not leave: continue
        if pos == 0 and go[i] != 0 and atr[i] == atr[i]:
            pos = go[i]; e = j; px0 = o[j]; ent = px0 + pos * px0 * half; risk = k * atr[i]; sl = ent - pos * risk
            if ((l[j] if pos > 0 else h[j]) - pos * px0 * half - sl) * pos <= 0:
                res[m, 0] = e; res[m, 1] = j; res[m, 2] = pos; res[m, 3] = (sl - ent) * pos / risk; res[m, 4] = risk / px0; res[m, 5] = 1; m += 1; pos = 0
    return res[:m]


def rules(t, tf):
    c, h, l = t.close, t.high, t.low; pc = c.shift(1); tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1); atr = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values
    F = np.zeros(len(t), bool)
    for n, x in ((20, 10), (55, 20)):
        up, dn = c > h.shift(1).rolling(n).max(), c < l.shift(1).rolling(n).min()
        yield f"breakout {n}", np.where(up, 1, np.where(dn, -1, 0)), (c < l.shift(1).rolling(x).min()).values, (c > h.shift(1).rolling(x).max()).values, 2.0, False, atr
    d = np.sign(K.B.ema(c, 50) - K.B.ema(c, 200)); d.iloc[:200] = 0; g = np.where((d != d.shift(1)) & (d.shift(1) != 0), d, 0)
    yield "EMA 50/200 cross", g, F, F, 3.0, True, atr
    if tf == "D1":
        s = np.sign(c - c.shift(252 if t.index.dayofweek.max() < 5 else 365)); mo = pd.Series(t.index.month, index=t.index); last = (mo != mo.shift(-1)).values
        yield "12-month momentum", np.where(last, s.fillna(0), 0), last, last, 3.0, False, atr
    u = c.diff(); a, b = u.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-u.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); rsi = 100 * a / (a + b); m200, m5 = c.rolling(200).mean(), c.rolling(5).mean()
    yield "RSI(2) pullback", np.where((rsi < 10) & (c > m200), 1, np.where((rsi > 90) & (c < m200), -1, 0)), (c > m5).values, (c < m5).values, 3.0, False, atr


def job(a):
    sym, tf = a; bps, rate = K.COST[sym]; b = K.coin(sym, "1h", K.HERE + "/bin") if sym.endswith("USDT") else K.oanda(sym); t = K.B.resample(b, tf); ms = t.index.values.astype("datetime64[ms]").astype(np.int64); out = []
    for name, go, xl, xs, k, rev, atr in rules(t, tf):
        for free in (0, 1):
            r = walk(t.open.values, t.high.values, t.low.values, t.close.values, atr, ms // 86400000, np.nan_to_num(go).astype(np.int64), xl, xs, k, 0.0 if free else bps * K.BPS / 2, 0.0 if free else rate, rev)
            out.append(pd.DataFrame(dict(sym=sym, tf=tf, rule=name, free=free, te=ms[r[:, 0].astype(int)], tx=ms[r[:, 1].astype(int)], side=r[:, 2], r=r[:, 3], risk=r[:, 4])))
    return pd.concat(out)


if __name__ == "__main__":
    with mp.get_context("spawn").Pool(3) as p: d = pd.concat(p.map(job, [(s, tf) for s in K.COST for tf in ("H4", "D1")]))
    d.to_pickle(f"{K.HERE}/res/h.pkl"); d["year"] = d.te.values.astype("datetime64[ms]").astype("datetime64[Y]").astype(int) + 1970; res = []
    for (tf, rule), g in d.groupby(["tf", "rule"]):
        n, f = g[g.free == 0], g[g.free == 1]; m, inv = np.unique(month(n.te.values), return_inverse=True); rng = np.random.default_rng(3); i = rng.integers(len(m), size=(8000, len(m)))
        s, k = np.bincount(inv, n.r.values), np.bincount(inv); bb = s[i].sum(1) / k[i].sum(1); y = n.groupby("year").r.mean(); z = n.groupby("sym").r.mean(); pf = n.r[n.r > 0].sum() / -n.r[n.r < 0].sum()
        res.append(dict(tf=tf, rule=rule, trades=len(n), before=float(f.r.mean()), after=float(n.r.mean()), lo=float(np.percentile(bb, .25)), hi=float(np.percentile(bb, 99.75)), pf=float(pf), years_pos=int((y > 0).sum()), years=len(y), markets_pos=int((z > 0).sum()), markets=len(z)))
        x = res[-1]; print(f"{tf} {rule:18s} {x['trades']:6d} trades before {x['before']:+.3f} after {x['after']:+.3f} [{x['lo']:+.3f} {x['hi']:+.3f}] (99.5%) PF {pf:.2f} years {x['years_pos']}/{x['years']} markets {x['markets_pos']}/{x['markets']}")
    json.dump(res, open(f"{K.HERE}/res/h.json", "w"), indent=1)
