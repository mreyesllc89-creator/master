#!/usr/bin/env python3
"""
Do the EA's entry rules and the backtests' entry rules give the same signals? The EA's ProcessBar(), RingMedian() and
TrendAlive() written out again in Python from XAUUSD_Loma_TrendPullback.mq5 alone, run next to hump_engine.signals() (the
backtests' rules) with the settings of every preset file, on BTC bars of the preset's trigger timeframe. Compared for every
signal: the bar, the direction, the stop reference and the target reference. The higher-timeframe filter, the trading hours
and the exits are not part of this check. The gold presets run on the BTC bars too: the rules do not know the market.

Usage (repository root): python3 research/hump_port_check.py <folder of BTC one-minute zips, BTCUSDT-1m-YYYY-MM.zip> <out.json> [first month] [last month]
"""
import csv, io, json, os, sys, zipfile
import numba as nb, numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
import hump_engine as HE

TF = {"1": 1, "2": 2, "3": 3, "5": 5, "10": 10, "15": 15, "30": 30, "16385": 60}


@nb.njit(cache=False)
def ea_signals(hi, lo, macd, stoch, history, multiplier, big_bars, need_stoch, stoch_low, stoch_high, trend_break, max_signals, trend_max,
               pb_bars, pb_ratio, skip_big, direction):
    """ProcessBar() bar by bar; direction 0 both, 1 sell only, 2 buy only. Rows: bar, side, SL reference, TP reference."""
    out = np.empty((len(macd) // 2 + 8, 4)); m = 0
    peaks = np.zeros(history); pk_n = pk_i = 0
    cs = c_n = 0; c_peak = 0.0; c_hi = -np.inf; c_lo = np.inf; s_min = 101.0; s_max = -1.0
    has_neg = has_pos = False; neg_lo = pos_hi = 0.0
    trend = 0; anchor = 0.0; anchor_bar = -1; used = 0
    for i in range(len(macd)):
        v = macd[i]
        if v != v:
            continue
        s = 1 if v >= 0.0 else -1
        if cs == 0:
            cs = s
        if s != cs:
            med = np.median(peaks[:min(pk_n, history)]) if pk_n >= 5 else 0.0
            big = pk_n >= 5 and c_peak >= multiplier * med and c_n >= big_bars
            if big and need_stoch:
                big = s_min <= stoch_low if cs < 0 else s_max >= stoch_high
            alive = trend != 0 and used < max_signals and i - anchor_bar <= trend_max and not (skip_big and big)
            fits = c_n >= pb_bars and c_peak <= pb_ratio * anchor
            if alive and fits and trend == -1 and cs > 0 and direction != 2 and has_neg:
                out[m, 0], out[m, 1], out[m, 2], out[m, 3] = i, -1, max(c_hi, hi[i]), neg_lo; m += 1; used += 1
            if alive and fits and trend == 1 and cs < 0 and direction != 1 and has_pos:
                out[m, 0], out[m, 1], out[m, 2], out[m, 3] = i, 1, min(c_lo, lo[i]), pos_hi; m += 1; used += 1
            if big:
                trend = cs; anchor = c_peak; anchor_bar = i - 1; used = 0
            elif trend != 0 and cs == -trend and c_peak >= trend_break * anchor:
                trend = 0
            if cs < 0:
                neg_lo = c_lo; has_neg = True
            else:
                pos_hi = c_hi; has_pos = True
            peaks[pk_i] = c_peak; pk_i = (pk_i + 1) % history; pk_n += 1
            cs = s; c_n = 0; c_peak = 0.0; c_hi = -np.inf; c_lo = np.inf; s_min = 101.0; s_max = -1.0
        c_n += 1; c_peak = max(c_peak, abs(v)); c_hi = max(c_hi, hi[i]); c_lo = min(c_lo, lo[i])
        if stoch[i] == stoch[i]:
            s_min = min(s_min, stoch[i]); s_max = max(s_max, stoch[i])
        if trend != 0 and cs == -trend and c_peak >= trend_break * anchor:
            trend = 0
    return out[:m]


def minutes(folder, first, last):
    parts = []
    for month in pd.period_range(first, last, freq="M"):
        with zipfile.ZipFile(os.path.join(folder, f"BTCUSDT-1m-{month}.zip")) as z:
            d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None, dtype=str)
        d = d[d[0].str.isdigit()].iloc[:, :5].astype(float); d.columns = ["t", "open", "high", "low", "close"]
        d["t"] = np.where(d.t > 1e14, d.t // 1000, d.t); parts.append(d)
    d = pd.concat(parts)
    d.index = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)   # server clock
    return d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]]


def main(folder, out, first="2026-01", last="2026-11"):
    m1 = minutes(folder, first, last); bars = {}; res = []
    on = lambda r, k: r[k].lower() in ("true", "1")
    for r in csv.DictReader(open(os.path.join(ROOT, "research", "results", "input_review", "presets", "preset_settings.csv"), encoding="utf-8")):
        tf = TF[r["TriggerTimeframe"]]
        if tf not in bars:
            bars[tf] = m1.resample(f"{tf}min").agg(dict(open="first", high="max", low="min", close="last")).dropna()
        b = bars[tf]; c = b.close; hi, lo = b.high.values, b.low.values
        macd = (c.ewm(span=int(r["MACD_Fast"]), adjust=False).mean() - c.ewm(span=int(r["MACD_Slow"]), adjust=False).mean()).values.copy(); macd[:200] = np.nan
        k = int(r["Stoch_K"]); top, low = b.high.rolling(k).max(), b.low.rolling(k).min()
        stoch = (100 * (c - low) / (top - low)).where(top > low, 100.0).where(top.notna()).values
        f = lambda n: float(r[n]); direction = int(r["TradeDirection"])
        a = ea_signals(hi, lo, macd, stoch, int(r["BigHumpHistory"]), f("BigHumpMultiplier"), int(r["BigHumpMinBars"]), on(r, "RequireStochLevel"), f("StochLow"),
                       f("StochHigh"), f("TrendBreakRatio"), int(r["MaxSignalsPerBigHump"]), int(r["TrendMaxBars"]), int(r["PullbackMinBars"]),
                       f("PullbackMaxRatio"), on(r, "SkipBigPullback"), direction)
        e = HE.signals(hi, lo, macd, stoch, f("BigHumpMultiplier"), int(r["BigHumpHistory"]), int(r["BigHumpMinBars"]), int(on(r, "RequireStochLevel")),
                       int(r["PullbackMinBars"]), f("PullbackMaxRatio"), f("TrendBreakRatio"), int(r["MaxSignalsPerBigHump"]), int(r["TrendMaxBars"]),
                       {0: 0, 1: -1, 2: 1}[direction], 0, int(on(r, "SkipBigPullback")), f("StochLow"), f("StochHigh"))
        res.append(dict(file=r["file"], signals=len(a), same=bool(len(a) == len(e) and np.array_equal(a, e[:, :4]))))
    d = dict(bars=f"BTCUSDT one-minute, {first} to {last}", presets=len(res), presets_that_differ=sum(not x["same"] for x in res), signals=sum(x["signals"] for x in res),
             fewest_signals=min(x["signals"] for x in res), rows=res)
    json.dump(d, open(out, "w"), indent=1); print({k: v for k, v in d.items() if k != "rows"})


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:5])
