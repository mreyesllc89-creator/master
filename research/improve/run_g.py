"""G: can a learning filter tell the good Loma signals from the bad ones? Facts known at the signal, all earlier years for training, the next year for the test."""
import sys, json, time, numpy as np, pandas as pd, multiprocessing as mp, os
os.environ["OMP_NUM_THREADS"] = "2"
import core as K
from run_ab import load
from run_ce import boot, month
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
TFS = ("M5", "M10", "M15", "M30", "H1")


def wilder(t, n=14):
    pc = t.close.shift(1); tr = pd.concat([t.high - t.low, (t.high - pc).abs(), (t.low - pc).abs()], axis=1).max(axis=1); return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def last(known, val, at):
    """val of the last bar whose close time (known) is not after at."""
    k = np.searchsorted(known, at, side="right") - 1; out = np.full(len(at), np.nan); ok = k >= 0; out[ok] = val[k[ok]]; return out


def facts(sym, tf, mk, outside):
    z = np.load(f"{K.HERE}/res/sig_{sym}_{tf}.npz"); i, s, te = z["bar"], z["side"], z["te"]; t = mk.tf(tf)["t"]; a = mk.tf(tf)["atr"]; c, o, h, l = (t[k].values for k in ("close", "open", "high", "low")); A = a[i]; X = {}
    X["side"], X["votes"], X["stop_atr"], X["tf"] = s, z["votes"], np.abs(z["entry"] - z["sl"]) / A, np.full(len(i), K.TFMIN[tf]); X["cost_r"] = mk.o[np.searchsorted(mk.ms, te)] * mk.bps * 1e-4 / np.abs(z["entry"] - z["sl"])
    ix = pd.DatetimeIndex(te.astype("datetime64[ms]")); X["hour"], X["weekday"] = ix.hour.values + ix.minute.values / 60, ix.dayofweek.values
    X["body"], X["range"], X["place"] = (c - o)[i] * s / A, (h - l)[i] / A, np.where(s > 0, (c - l)[i], (h - c)[i]) / np.maximum((h - l)[i], 1e-9)
    for n in (1, 3, 6, 12, 24, 48, 96): X[f"ret{n}"] = (c[i] - c[np.maximum(i - n, 0)]) * s / A
    aa = pd.Series(a); X["atr_100"], X["atr_bps"], X["atr_rank"] = (aa / aa.rolling(100).mean()).values[i], a[i] / c[i] * 1e4, aa.rolling(500).rank(pct=True).values[i]
    m = (K.B.ema(t.close, 12) - K.B.ema(t.close, 26)).values; X["macd"], X["macd_1"], X["macd_3"] = m[i] * s / A, (m[i] - m[i - 1]) * s / A, (m[i] - m[i - 3]) * s / A
    st = K.B.stoch(t, 14, 1, 7)[0].values[i]; X["stoch"] = np.where(s > 0, st, 100 - st); u = t.close.diff(); up, dn = u.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-u.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean(); rs = (100 * up / (up + dn)).values[i]; X["rsi"] = np.where(s > 0, rs, 100 - rs)
    for n in (50, 200): X[f"ema{n}"] = (c - K.B.ema(t.close, n).values)[i] * s / A
    sg = np.sign(m); ch = np.r_[0, np.flatnonzero(np.diff(sg) != 0) + 1]; k = np.searchsorted(ch, i, side="right") - 1; X["hump_bars"] = ch[k] - ch[np.maximum(k - 1, 0)]
    for f in ("H1", "H4", "D1"):
        if K.TFMIN[f] <= K.TFMIN[tf]: X[f + "_ema50"] = X[f + "_slope"] = np.full(len(i), np.nan); continue
        hb = K.B.resample(mk.b, f); kn = (hb.index + pd.Timedelta(minutes=K.TFMIN[f])).values.astype("datetime64[ms]").astype(np.int64); ha = wilder(hb).values; e = K.B.ema(hb.close, 50)
        X[f + "_ema50"] = last(kn, ((hb.close - e).values / ha), te) * s; X[f + "_slope"] = last(kn, ((e - e.shift(5)).values / ha), te) * s
        if f == "D1":
            for n in (1, 5, 20): X[f"day_ret{n}"] = last(kn, ((hb.close - hb.close.shift(n)).values / ha), te) * s
            dh, dl, da = last(kn, hb.high.values, te), last(kn, hb.low.values, te), last(kn, ha, te); p = (z["entry"] - dl) / np.maximum(dh - dl, 1e-9); X["in_prev_day"] = np.where(s > 0, p, 1 - p)
            day = te // 86400000; j = np.searchsorted(mk.ms, day * 86400000); X["from_open"] = (z["entry"] - mk.o[j]) * s / da; g = pd.Series(mk.day); hi = pd.Series(mk.h).groupby(g).cummax().values; lo = pd.Series(mk.l).groupby(g).cummin().values
            r = np.searchsorted(mk.ms, te) - 1; same = mk.day[r] == day; X["day_range"] = np.where(same, hi[r] - lo[r], 0) / da
    for name, b in outside.items():
        lc = np.log(b.close); v = lc.diff().rolling(480).std(); kn = (b.index + pd.Timedelta(hours=1)).values.astype("datetime64[ms]").astype(np.int64)
        for n in (4, 24, 120): X[f"{name}_{n}h"] = last(kn, ((lc - lc.shift(n)) / (v * n ** .5)).values, te) * s
    X = pd.DataFrame(X); X["te"], X["tx"], X["after"], X["before"], X["chart"] = te, z["tx"], z["after"], z["before"], tf; return X[z["after"] == z["after"]]


def main(sym):
    t0 = time.time(); mk = K.Mk(load(sym, "M1"), *K.COST[sym]); out = {}
    if sym == "BTCUSDT": out = dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), GOLD=K.oanda("XAUUSD"))
    else: out = dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), SILVER=K.oanda("XAGUSD"), BTC=K.coin("BTCUSDT", "1h", K.HERE + "/bin"))
    d = pd.concat([facts(sym, tf, mk, out) for tf in TFS]).reset_index(drop=True); F = [c for c in d.columns if c not in ("te", "tx", "after", "before", "chart")]; yr = 1970 + month(d.te.values) // 12; y0 = yr.min(); res = []
    d["gb"] = d["ridge"] = np.nan; d["gb_keep"] = d["ridge_keep"] = False
    for y in range(y0 + 2, yr.max() + 1):
        a = int(pd.Timestamp(f"{y}-01-01").value // 10**6); tr, ts = (d.tx.values < a) & (d.te.values < a), yr == y; T = d.after.values[tr].clip(-3, 3)
        g = HistGradientBoostingRegressor(max_depth=3, max_iter=300, learning_rate=.03, min_samples_leaf=200, random_state=1).fit(d.loc[tr, F], T); p0, p1 = g.predict(d.loc[tr, F]), g.predict(d.loc[ts, F]); d.loc[ts, "gb"] = p1; d.loc[ts, "gb_keep"] = p1 > np.quantile(p0, .7)
        med, sd, mean = d.loc[tr, F].median(), d.loc[tr, F].std().replace(0, 1), d.loc[tr, F].mean(); Z = lambda q: ((d.loc[q, F].fillna(med) - mean) / sd).clip(-5, 5).values; r = Ridge(alpha=1000.0).fit(Z(tr), T); p0, p1 = r.predict(Z(tr)), r.predict(Z(ts)); d.loc[ts, "ridge"] = p1; d.loc[ts, "ridge_keep"] = p1 > np.quantile(p0, .7)
    d["year"] = yr; q = d[d.gb == d.gb]; m = month(q.te.values); f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; R = dict(sym=sym, facts=len(F), signals=len(q), all_after=boot(m, q.after.values), all_before=boot(m, q.before.values)); print(f"== {sym}: {len(q)} test signals {y0 + 2}-{yr.max()}, {len(F)} facts ({time.time() - t0:.0f}s); all: before {f(R['all_before'])}, after {f(R['all_after'])}")
    for k in ("gb", "ridge"):
        w = q[k + "_keep"].values; rk = q.groupby(["year", "chart"])[k].rank(pct=True).values; R[k] = dict(kept=int(w.sum()), after=boot(m[w], q.after.values[w]), before=boot(m[w], q.before.values[w]), minus_rest=boot(m, q.after.values, w), rank_corr=float(q[k].corr(q.after, method="spearman")),
                 best10=boot(m[rk > .9], q.after.values[rk > .9]), by_year={int(y): float(v) for y, v in q[w].groupby("year").after.mean().items()}, by_chart={c: float(v) for c, v in q[w].groupby("chart").after.mean().items()})
        x = R[k]; print(f"  {k}: keeps {x['kept']} ({100 * w.mean():.0f}%), before {f(x['before'])}, after {f(x['after'])}, kept minus rest {f(x['minus_rest'])}, rank correlation {x['rank_corr']:+.3f}, best tenth after {f(x['best10'])}\n     by year {({k: round(v, 3) for k, v in x['by_year'].items()})}\n     by chart {({k: round(v, 3) for k, v in x['by_chart'].items()})}", flush=True)
    d.to_pickle(f"{K.HERE}/res/g_{sym}.pkl"); json.dump(R, open(f"{K.HERE}/res/g_{sym}.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
