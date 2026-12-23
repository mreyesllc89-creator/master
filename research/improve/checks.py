"""Checks of the simulation and the prices: against the project's engine, minutes against hours, two sources of gold and Bitcoin."""
import numpy as np, pandas as pd
import core as K
H = K.H; b, g = pd.read_pickle(f"{K.HERE}/btc_m1.pkl"), pd.read_pickle(f"{K.HERE}/xau_m1.pkl"); x = b[b.index >= "2025-06-01"]; m, m2 = K.Mk(x, 2.86, 0.0), H.Market(m1=x, half_spread=np.zeros(len(x))); tot = diff = 0; worst = 0.0
for q in K.settings(60):
    p = dict(q, buf=0.0, min_risk=0.0, htf_step=0); same = {k: p[k] for k in ("big_mult", "hist", "big_min_bars", "stoch_req", "pb_min_bars", "pb_max_ratio", "break_ratio", "max_signals", "trend_max_bars", "stoch_k", "tp_mode", "tp_rr", "anticip", "trail_start", "trail_dist")}
    for tf in ("M10", "H1"):
        a, _ = K.trades(m, tf, p, free=True); d = m2.run(dict(same, tf=tf, macd_fast=p["macd"][0], macd_slow=p["macd"][1], stoch_lo=p["stoch_lv"][0], stoch_hi=p["stoch_lv"][1], buf=0.0, min_risk=1e-9, min_rr=p["min_rr"] if p["tp_mode"] == 0 else 0.0, skip_big_pb=1, max_spread=1e9))
        k = min(len(a), len(d)); tot += len(d); diff += abs(len(a) - len(d)) + int((a[:k, 1] != d.entry_row.values[:k]).sum()); worst = max(worst, np.abs(a[:k, 3] - d.r.values[:k]).max() if k else 0)
print(f"against hump_engine: {tot} trades, {diff} different entries (trades still open at the end of the prices), largest difference {worst:.2g}R")
h = b.resample("60min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); M, Q = K.Mk(b, 2.86, .2), K.Mk(h, 2.86, .2)
for tf in ("H4", "D1"):
    a, c = (np.vstack([K.trades(z, tf, p)[0] for p in K.settings(120)]) for z in (M, Q)); print(f"Bitcoin {tf}: on minutes {len(a)} trades {a[:, 3].mean():+.4f}R, on hours {len(c)} trades {c[:, 3].mean():+.4f}R")
c = K.coin("BTCUSDT", "1h", K.HERE + "/bin").join(h, rsuffix="_m", how="inner"); print(f"Bitcoin hours against minutes: {len(c)} bars, largest difference {100 * (c.close / c.close_m - 1).abs().max():.4f}%")
c = pd.concat([K.oanda("XAUUSD").close, g.resample("60min").agg({"close": "last"}).dropna().close], axis=1, keys=["a", "b"], sort=True).dropna(); print(f"gold hours against minutes: {len(c)} bars, within 0.05 USD {100 * ((c.a - c.b).abs() <= .05).mean():.2f}%")
