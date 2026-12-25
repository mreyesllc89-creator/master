"""Loma signals (the EA's rules, hump_engine.signals) on any market and chart; own exit simulation with stop buffer and smallest stop in ATR."""
import os, sys, random, glob, io, zipfile, lzma
os.environ.setdefault("HUMP_SYMBOL", "BTCUSD"); os.environ.setdefault("HUMP_SPACE", "2")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, numba as nb
import hump_engine as H, xlzc_backtest as B
#: folder with the downloaded prices and the results (res/); large, never in git
HERE = os.environ.get("LOMA_IMPROVE") or sys.exit("set LOMA_IMPROVE to a working folder outside the repository")
TFMIN = B.TF_MIN
BPS = 1e-4
#: round-trip cost in basis points of the price (spread + commission), overnight charge per year. Set before the runs.
COST = dict(BTCUSDT=(2.86, .20), ETHUSDT=(6, .20), BNBUSDT=(12, .20), XRPUSDT=(15, .20), LTCUSDT=(15, .20), ADAUSDT=(15, .20), SOLUSDT=(12, .20), DOGEUSDT=(15, .20),
            XAUUSD=(3, .06), XAGUSD=(10, .06), WTICOUSD=(5, .06), BCOUSD=(5, .06),
            SPX500USD=(1.5, .06), NAS100USD=(1.5, .06), US30USD=(1.5, .06), DE30EUR=(1.5, .06), JP225USD=(3, .06), UK100GBP=(2, .06),
            EURUSD=(1, .03), GBPUSD=(1.2, .03), USDJPY=(1.2, .03), AUDUSD=(1.6, .03), USDCAD=(1.4, .03), USDCHF=(1.6, .03), EURJPY=(1.6, .03), GBPJPY=(2, .03), NZDUSD=(2, .03))


def server(ix):
    return ix.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)


def coin(sym, tf, folder):
    parts = []
    for z in sorted(glob.glob(f"{folder}/{sym}-{tf}-*.zip")):
        with zipfile.ZipFile(z) as f:
            d = pd.read_csv(io.BytesIO(f.read(f.namelist()[0])), header=None, usecols=range(6), dtype=str)
        d = d[d[0].str.isdigit()].astype(float); t = d[0].astype("int64")
        parts.append(pd.DataFrame(dict(open=d[1].values, high=d[2].values, low=d[3].values, close=d[4].values, v=d[5].values), index=pd.to_datetime(np.where(t > 1e14, t // 1000, t), unit="ms")))
    d = pd.concat(parts); d = d[d.v > 0]; d.index = server(d.index)
    return d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]]


def oanda(sym, tf="60"):
    d = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{HERE}/oanda/{sym}_{tf}_*.parquet"))])
    d.index = server(pd.DatetimeIndex(pd.to_datetime(d.time.values, unit="s"))); d = d[d.index.dayofweek < 5]
    return d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]].astype(float)


def btc_m1():
    import tick_data as D
    f = f"{HERE}/btc_1m"; os.makedirs(f, exist_ok=True)
    for z in glob.glob(f"{HERE}/bin/BTCUSDT-1m-*.zip"):
        if not os.path.lexists(f"{f}/{os.path.basename(z)}"): os.symlink(z, f"{f}/{os.path.basename(z)}")
    return D.btc_minutes_from_zips(f)


GRID = dict(big_mult=[1.0, 1.25, 1.5, 2.0, 2.5, 3.0], hist=[10, 20, 40], big_min_bars=[3, 5, 8, 12], stoch_req=[1, 0], pb_min_bars=[1, 2, 3, 4, 6],
            pb_max_ratio=[0.25, 0.4, 0.6, 0.8, 1.0, 1.5], break_ratio=[0.6, 0.8, 1.0, 1.5, 99.0], max_signals=[1, 2, 3, 99], trend_max_bars=[40, 80, 120, 240, 100000],
            macd=[(12, 26), (8, 17), (10, 22), (16, 35)], stoch_k=[5, 7, 10, 14], stoch_lv=[(20, 80), (25, 75), (15, 85)], htf_step=[0, 1, 2], htf_ema=[20, 50, 100, 200],
            buf=[0.05, 0.1, 0.2, 0.3], min_risk=[0.1, 0.3, 0.5, 1.0], tp_mode=[0, 1], tp_rr=[1.0, 1.5, 2.0, 3.0], anticip=[0.0, 0.1, 0.2, 0.35], min_rr=[0.3, 0.6, 0.8, 1.0],
            trail_start=[0.0, 0.5, 1.0, 1.5], trail_dist=[0.3, 0.5, 1.0])
HTF = dict(M1=("M15", "H1"), M2=("M15", "H1"), M3=("M30", "H4"), M5=("H1", "H4"), M10=("H1", "H4"), M15=("H4", "D1"), M30=("H4", "D1"), H1=("H4", "D1"), H2=("D1", None), H4=("D1", None), D1=(None, None))


def settings(n=400, seed=None):
    rng = random.Random(seed or os.environ.get("LOMA_SEED") or "loma-improve-2026-12-23")        # LOMA_SEED: another draw of settings for a repeat (REPEAT.md)
    return [{k: rng.choice(v) for k, v in GRID.items()} for _ in range(n)]


class Mk:
    def __init__(self, bars, bps, rate):
        self.b = bars; self.t = bars.index.values; self.ms = bars.index.values.astype("datetime64[ms]").astype(np.int64)
        self.o, self.h, self.l, self.c = (bars[k].values.astype(float) for k in ("open", "high", "low", "close"))
        self.day = self.ms // 86400000; self.bps, self.rate = bps, rate; self.T = {}

    def tf(self, name):
        if name not in self.T:
            t = B.resample(self.b, name); nxt = t.index.values + np.timedelta64(TFMIN[name], "m")
            row = np.searchsorted(self.t, nxt); ok = row < len(self.t)
            lim = np.timedelta64(max(TFMIN[name], 4320 if name in ("H4", "D1") else TFMIN[name]), "m")          # slow charts: the next bar may be after the weekend
            gap = np.where(ok, self.t[np.clip(row, 0, len(self.t) - 1)] - nxt, np.timedelta64(10**9, "m")); row = np.where(ok & (gap <= lim), row, -1)
            pc = t.close.shift(1); tr = pd.concat([t.high - t.low, (t.high - pc).abs(), (t.low - pc).abs()], axis=1).max(axis=1)
            self.T[name] = dict(t=t, row=row.astype(np.int64), atr=tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values, macd={}, stk={}, bias={})
        return self.T[name]

    def bias(self, name, htf, n):
        d = self.tf(name)
        if (htf, n) not in d["bias"]:
            hb = B.resample(self.b, htf); b = np.sign(hb.close - B.ema(hb.close, n)); b.index = b.index + pd.Timedelta(minutes=TFMIN[htf])
            d["bias"][(htf, n)] = b.reindex(d["t"].index + pd.Timedelta(minutes=TFMIN[name]), method="ffill").fillna(0).values
        return d["bias"][(htf, n)]

    def signals(self, name, p):
        """bar, side, stop reference with buffer, target reference, ATR of the signal bar; the smallest-stop rule is applied at the next open."""
        d = self.tf(name)
        if p["macd"] not in d["macd"]:
            m = (B.ema(d["t"].close, p["macd"][0]) - B.ema(d["t"].close, p["macd"][1])).values.copy(); m[:max(60, 2 * p["macd"][1])] = np.nan; d["macd"][p["macd"]] = m
        if p["stoch_k"] not in d["stk"]:
            d["stk"][p["stoch_k"]] = B.stoch(d["t"], p["stoch_k"], 1, 7)[0].values.astype(float)
        s = H.signals(d["t"].high.values, d["t"].low.values, d["macd"][p["macd"]], d["stk"][p["stoch_k"]], p["big_mult"], p["hist"], p["big_min_bars"], p["stoch_req"], p["pb_min_bars"],
                      p["pb_max_ratio"], p["break_ratio"], p["max_signals"], p["trend_max_bars"], 0, 0, 1, float(p["stoch_lv"][0]), float(p["stoch_lv"][1]))
        if not len(s): return np.zeros((0, 6))
        i = s[:, 0].astype(np.int64); a = d["atr"][i]; htf = HTF[name][p["htf_step"] - 1] if p["htf_step"] else None
        k = (d["row"][i] >= 0) & (a == a)
        if htf: k &= self.bias(name, htf, p["htf_ema"])[i] == s[:, 1]
        s, i, a = s[k], i[k], a[k]; e = d["row"][i]; sl = s[:, 2] - s[:, 1] * p["buf"] * a
        k = (self.o[e] - sl) * s[:, 1] >= p["min_risk"] * a
        return np.column_stack([i, s[:, 1], sl, s[:, 3], a, e])[k]


@nb.njit(cache=True)
def sim(e0, side, sl0, tpref, o, h, l, c, day, half, rate, tp_mode, rr, anticip, min_rr, ts, td, one, off, wait):
    """one=1: one position at a time (the EA). half: half the round-trip cost as a share of the price. off > 0: limit entry that much of the risk better,
    valid for wait[k] base bars. Pessimistic: stop before target inside a bar. Returns signal number, entry row, exit row, net R, risk."""
    n = len(o); out = np.empty((len(e0), 5)); m = 0; busy = -1
    for k in range(len(e0)):
        e = e0[k]; s = side[k]
        if e < 0 or e >= n or (one == 1 and e <= busy): continue
        px0 = o[e]; hs = px0 * half; ent = px0 + s * hs; sl = sl0[k] - s * hs; risk = (ent - sl) * s
        if not risk > 0: continue
        tp = ent + s * rr * risk if tp_mode == 1 else tpref[k] - anticip * (tpref[k] - ent) - s * hs
        if (tp - ent) * s < min_rr * risk: continue
        j = e
        if off > 0:                                                    # buy limit: the ask has to fall through it
            lim = ent - s * off * risk; got = False
            while j < n and j < e + wait[k]:
                worst = (l[j] if s > 0 else h[j]) + s * hs
                if (worst - lim) * s < 0: got = True; break
                best = (h[j] if s > 0 else l[j]) - s * hs
                if (best - tp) * s >= 0: break                         # target reached without us: the order is withdrawn
                j += 1
            if not got: continue
            op = o[j] + s * hs; ent = op if (op - lim) * s < 0 else lim; risk = (ent - sl) * s
            if not risk > 0: continue
            if tp_mode == 1: tp = ent + s * rr * risk
        en = j; stop = sl; px = np.nan
        while j < n:
            ex_o = o[j] - s * hs; ad = (l[j] if s > 0 else h[j]) - s * hs; fa = (h[j] if s > 0 else l[j]) - s * hs; cl = c[j] - s * hs
            if j > en and (ex_o - stop) * s <= 0: px = ex_o; break
            if (ad - stop) * s <= 0: px = stop; break
            if (fa - tp) * s >= 0 and not (off > 0 and j == en): px = ex_o if (j > en and (ex_o - tp) * s > 0) else tp; break
            if ts > 0 and (fa - ent) * s >= ts * risk and not (off > 0 and j == en):
                cand = fa - s * td * risk
                if (cand - stop) * s > 0:
                    stop = cand
                    if (cl - stop) * s <= 0: px = stop; break
            j += 1
        if px != px:                                                   # still open at the end of the data: not counted; it blocks the later signals only with one position at a time
            if one == 1: break
            continue
        r = (px - ent) * s / risk - px0 * rate / 365.0 * (day[j] - day[en]) / risk
        out[m, 0] = k; out[m, 1] = en; out[m, 2] = j; out[m, 3] = r; out[m, 4] = risk; m += 1
        busy = j
    return out[:m]


def trades(mk, name, p, free=False, one=1, sg=None, off=0.0, wait=0):
    sg = mk.signals(name, p) if sg is None else sg
    if not len(sg): return np.zeros((0, 5)), sg
    e = sg[:, 5].astype(np.int64)
    w = np.full(len(e), int(wait), np.int64)
    return sim(e, sg[:, 1], sg[:, 2], sg[:, 3], mk.o, mk.h, mk.l, mk.c, mk.day, 0.0 if free else mk.bps * BPS / 2, 0.0 if free else mk.rate, p["tp_mode"], p["tp_rr"], p["anticip"],
               p["min_rr"] if p["tp_mode"] == 0 else 0.0, p["trail_start"], p["trail_dist"], one, off, w), sg
