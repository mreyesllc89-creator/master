#!/usr/bin/env python3
"""
Does HumpWarmupBars rebuild the same state? A test of one input against the others.

After every start (attach, terminal restart, changed input) the EA rebuilds its hump state by replaying the last
HumpWarmupBars closed trigger bars (3000 in every preset). While it runs without a break it keeps the state of all bars seen.
The two agree when the big hump that anchors the trend lies inside the replay. With a TrendMaxBars that never lets the trend
lapse (100000) it can lie outside: a freshly started EA then stands on 'LINEAL' (no trend) and trades nothing until the next
big hump.

For every zero-cross of the test months the state machine of hump_engine.signals is run twice: over the whole series, and over
the last N bars only, ending at that bar (the MACD and the Stochastic are the terminal's, computed over the full history in both).
Counted: signals of the running EA that a freshly started one does not give, and signals only the fresh one gives. The
higher-timeframe filter and the trading hours are left out: they do not depend on the warm-up.

Usage (environment as for tick_replay.py; LOMA_SCRATCH, NUMBA_CACHE_DIR):
  HUMP_SYMBOL=BTCUSD python3 research/warmup_check.py <btcusd_picks.json> <folder of BTC one-minute zips> <out.json> [from] [N,N,...]
  HUMP_SYMBOL=XAUUSD python3 research/warmup_check.py <xauusd_picks.json> span <out.json> [from] [N,N,...]
"""
import json, os, sys, time
import numba as nb, numpy as np, pandas as pd

os.environ.setdefault("HUMP_SPACE", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


@nb.njit(cache=True)
def last_signal(hi, lo, macd, stk, a, b, big_mult, hist, big_min_bars, stoch_req, pb_min_bars, pb_max_ratio, break_ratio, max_signals,
                trend_max_bars, sides, skip_big_pb, stoch_lo, stoch_hi, skip, peaks):
    """The EA's ProcessBar over the bars a .. b (the first 'skip' without a MACD value); (side, sl reference, age of the anchor
    hump in bars, bars since a) of a signal on bar b, side 0 without one."""
    pk_n = 0; pk_i = 0
    cs = 0; c_n = 0; c_peak = 0.0; c_hi = -1e300; c_lo = 1e300; c_smin = 101.0; c_smax = -1.0
    has_neg = False; has_pos = False
    trend = 0; anchor_peak = 0.0; anchor_bar = -1; used = 0
    side = 0; ref = 0.0; age = -1
    for i in range(a, b + 1):
        side = 0
        v = macd[i]
        if v != v or i < a + skip:
            continue
        s = 1 if v >= 0 else -1
        if cs == 0:
            cs = s
        if s != cs:
            med = np.median(peaks[:min(pk_n, hist)]) if pk_n >= 5 else 0.0
            big = pk_n >= 5 and c_peak >= big_mult * med and c_n >= big_min_bars
            if big and stoch_req == 1:
                big = (c_smin <= stoch_lo) if cs < 0 else (c_smax >= stoch_hi)
            alive = trend != 0 and used < max_signals and (i - anchor_bar) <= trend_max_bars
            if skip_big_pb == 1 and big:
                alive = False
            if alive and trend == -1 and cs > 0 and (sides == 0 or sides == -1) and c_n >= pb_min_bars and c_peak <= pb_max_ratio * anchor_peak and has_neg:
                side = -1; ref = max(c_hi, hi[i]); age = i - anchor_bar; used += 1
            if alive and trend == 1 and cs < 0 and (sides == 0 or sides == 1) and c_n >= pb_min_bars and c_peak <= pb_max_ratio * anchor_peak and has_pos:
                side = 1; ref = min(c_lo, lo[i]); age = i - anchor_bar; used += 1
            if big:
                trend = cs; anchor_peak = c_peak; anchor_bar = i - 1; used = 0
            elif trend != 0 and cs == -trend and c_peak >= break_ratio * anchor_peak:
                trend = 0
            if cs < 0: has_neg = True
            else: has_pos = True
            peaks[pk_i] = c_peak; pk_i = (pk_i + 1) % hist; pk_n += 1
            cs = s; c_n = 0; c_peak = 0.0; c_hi = -1e300; c_lo = 1e300; c_smin = 101.0; c_smax = -1.0
        c_n += 1
        x = abs(v)
        if x > c_peak: c_peak = x
        if hi[i] > c_hi: c_hi = hi[i]
        if lo[i] < c_lo: c_lo = lo[i]
        sv = stk[i]
        if sv == sv:
            if sv < c_smin: c_smin = sv
            if sv > c_smax: c_smax = sv
        if trend != 0 and cs == -trend and c_peak >= break_ratio * anchor_peak:
            trend = 0
    return side, ref, age


@nb.njit(cache=True, parallel=True)
def fresh(cross, n_back, hi, lo, macd, stk, big_mult, hist, big_min_bars, stoch_req, pb_min_bars, pb_max_ratio, break_ratio, max_signals, trend_max_bars,
          sides, skip_big_pb, stoch_lo, stoch_hi):
    out = np.zeros((len(cross), 3))
    for k in nb.prange(len(cross)):
        b = cross[k]
        a = max(0, b - n_back + 1)
        s, r, g = last_signal(hi, lo, macd, stk, a, b, big_mult, hist, big_min_bars, stoch_req, pb_min_bars, pb_max_ratio, break_ratio, max_signals,
                              trend_max_bars, sides, skip_big_pb, stoch_lo, stoch_hi, 0, np.zeros(hist))
        out[k, 0] = s; out[k, 1] = r; out[k, 2] = g
    return out


def main(picks, data, out, start="2026-01-01", ns="3000"):
    t0 = time.time()
    import hump_engine as H, hump_trail2 as T2, tick_replay as T
    if T.SYM == "BTCUSD":
        import tick_data as D
        bars = D.btc_minutes_from_zips(data); bars = bars[bars.index < pd.Timestamp("2026-12-16 02:00")]
        mk = T2.MarketY(m1=bars, half_spread=np.full(len(bars), 10.0))
    else:
        sp = T.GoldSpan("fwd"); mk = T2.MarketY(m1=sp.bars, half_spread=sp.facts["vt"]["hs"])
    res = []
    for q in [q for c in json.load(open(picks))["cells"] for q in c["picks"]]:
        c = dict(H.DEFAULT); c.update(T.engine_cfg(q["params"], {}))
        hi, lo, macd, stk, row, bias, atr = mk.tf(c["tf"], int(c["macd_fast"]), int(c["macd_slow"]), int(c["stoch_k"]))
        arg = (c["big_mult"], int(c["hist"]), int(c["big_min_bars"]), int(c["stoch_req"]), int(c["pb_min_bars"]), c["pb_max_ratio"], c["break_ratio"],
               int(c["max_signals"]), int(c["trend_max_bars"]), int(c["sides"]))
        full = H.signals(hi, lo, macd, stk, *arg, 0, int(c["skip_big_pb"]), c["stoch_lo"], c["stoch_hi"])
        t = mk._tf[c["tf"]]["t"].index
        i0 = int(np.searchsorted(t.values, np.datetime64(start)))
        sgn = np.where(macd >= 0, 1, -1)
        cross = np.where(sgn[1:] != sgn[:-1])[0] + 1; cross = cross[cross >= i0].astype(np.int64)
        fs = {int(r[0]): (int(r[1]), r[2]) for r in full if r[0] >= i0}
        d = dict(preset=q["key"], trend_max_bars=int(c["trend_max_bars"]), big_mult=float(c["big_mult"]), signals=len(fs), crosses=int(len(cross)))
        for n in [int(x) for x in ns.split(",")]:
            f = fresh(cross, n, hi, lo, macd, stk, *arg, int(c["skip_big_pb"]), c["stoch_lo"], c["stoch_hi"])
            sh = {int(b): (int(s), r) for b, (s, r, g) in zip(cross, f) if s != 0}
            d[f"missed_{n}"] = sum(1 for b, v in fs.items() if sh.get(b) != v); d[f"extra_{n}"] = sum(1 for b in sh if b not in fs)
        whole = fresh(cross[:: max(1, len(cross) // 40)], 10 ** 9, hi, lo, macd, stk, *arg, int(c["skip_big_pb"]), c["stoch_lo"], c["stoch_hi"])
        for b, (s, r, g) in zip(cross[:: max(1, len(cross) // 40)], whole):           # the copy above equals hump_engine.signals
            assert (fs.get(int(b), (0, 0.0))[0] == int(s)), (q["key"], b)
        d["days_3000_bars"] = round(3000 * float(c["tf"][1:]) / 1440, 1)
        res.append(d)
        if any(d[k] for k in d if k.startswith(("missed", "extra"))):
            print(d, flush=True)
    json.dump(dict(start=start, presets=res), open(out, "w"), indent=1)
    print(f"{len(res)} presets, {sum(any(d[k] for k in d if k.startswith(('missed', 'extra'))) for d in res)} with a difference ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:6])
