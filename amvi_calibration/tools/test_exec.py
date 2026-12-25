"""Checks of amvi_exec.simulate_x.

1. With entry_mode = 0 and no gate it must give exactly amvi_engine.simulate's trades: random
   settings of the search on several chart timeframes, second-by-second walk.
2. Hand-computed limit-entry and gate scenarios on 1-minute chart bars (as in test_orders.py).
Run: python test_exec.py [n_settings_per_chart]
"""
import json
import os
import sys

import numpy as np

import amvi_engine as E
import amvi_exec as X
import space
import sweep

TICK = 0.1
HERE = os.path.dirname(os.path.abspath(__file__))


def sim(bars_ohlc, trig, zone, atr=2.0, **kw):
    b = np.array(bars_ohlc, dtype=np.float64)
    n = b.shape[0]
    t = np.arange(n, dtype=np.int64) * 60_000
    o, h, l, c = (np.ascontiguousarray(b[:, k]) for k in range(4))
    i0 = np.arange(n, dtype=np.int64)
    tr = np.zeros(n, np.bool_)
    zn = np.zeros(n, np.int8)
    for k in trig:
        tr[k] = True
    for k, v in zone.items():
        zn[k] = v
    vc = np.zeros(n, np.bool_)
    a = np.full(n, float(atr))
    p = dict(inverted=False, sl=1.0, tp=0.0, use_trail=False, trail_act=1.5, trail_off=1.0, use_vol_exit=False,
             max_bars=0, wait=0, fee=0.0, slip_ticks=1.0, entry_mode=1, lim_off=0.0, lim_bars=1, min_atr_pct=0.0)
    p.update(kw)
    out = X.simulate_x(t, o, c, i0, i0 + 1, a, t, o, h, l, c, tr, zn, vc,
                       p["inverted"], p["sl"], p["tp"], p["use_trail"], p["trail_act"], p["trail_off"], p["use_vol_exit"],
                       p["max_bars"], p["wait"], p["fee"], p["slip_ticks"], TICK, 0, n, 60_000,
                       *E.NO_SECONDS, False, p["entry_mode"], p["lim_off"], p["lim_bars"], p["min_atr_pct"],
                       p.get("tp_ticks", 1 if p["entry_mode"] == 1 else 0))
    keys = ("entry_t", "exit_t", "dir", "entry_px", "exit_px", "risk", "r", "why", "sig_bar")
    d = dict(zip(keys, out[:9]))
    d["n_limit"], d["n_unfilled"], d["n_gated"] = out[9], out[10], out[11]
    return d


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def test_limit_fills_on_trade_through():
    # signal at bar 1's close 100: limit buy at 100.0; bar 2 trades down to 99.9 -> filled at 100.0
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100),
            (100.2, 100.6, 99.9, 100.3),
            (100.3, 100.5, 97.5, 98.0)]          # stop 98.0 (fill 100 - 2): reached at 98 -> 97.9 with 1 tick
    t = sim(bars, trig=[1], zone={1: 1})
    assert t["r"].size == 1 and t["entry_t"][0] == 2 * 60_000 and close(t["entry_px"][0], 100.0)
    assert t["why"][0] == E.X_STOP and close(t["exit_px"][0], 97.9) and t["n_limit"] == 1 and t["n_unfilled"] == 0


def test_limit_touch_is_not_a_fill():
    # the low only touches 100.0 (no trade below it): not filled, cancelled after one bar
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100),
            (100.2, 100.6, 100.0, 100.3),
            (100.3, 100.5, 99.0, 99.5)]          # would fill here, but the order has expired
    t = sim(bars, trig=[1], zone={1: 1})
    assert t["r"].size == 0 and t["n_limit"] == 1 and t["n_unfilled"] == 1


def test_limit_valid_two_bars_and_offset():
    # offset 0.25 ATR = 0.5 below the close 100 -> limit 99.5, valid 2 bars; filled in the 2nd bar
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100),
            (100.2, 100.6, 99.6, 100.3),         # low 99.6: no
            (100.3, 100.5, 99.3, 99.8),          # low 99.3 < 99.4: filled at 99.5
            (99.8, 104.0, 99.7, 103.5)]          # target 2 ATR = 103.5: reached, filled at 103.5
    t = sim(bars, trig=[1], zone={1: 1}, lim_off=0.25, lim_bars=2, tp=2.0)
    assert t["r"].size == 1 and t["entry_t"][0] == 3 * 60_000 and close(t["entry_px"][0], 99.5)
    assert t["why"][0] == E.X_TP and close(t["exit_px"][0], 103.5) and close(t["r"][0], 2.0)


def test_short_limit_rounds_away_from_market():
    # short at close 100.03 (off the tick grid), offset 0: limit rounded up to 100.1
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100.03),
            (100.0, 100.15, 99.8, 100.0),        # high 100.15 < 100.2: no fill
            (100.0, 100.25, 99.8, 100.0)]
    t = sim(bars, trig=[1], zone={1: -1})
    assert t["r"].size == 0 and t["n_unfilled"] == 1
    t = sim(bars, trig=[1], zone={1: -1}, lim_bars=2)
    assert t["r"].size == 1 and close(t["entry_px"][0], 100.1) and t["dir"][0] == -1


def test_reversal_closes_at_market_then_limit():
    # long filled at bar 2; at bar 3's close a short signal: the long closes at bar 4's open
    # (market, 1 tick), the short is a limit at bar 3's close 101.0 and fills in bar 4
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100),
            (100.2, 100.6, 99.9, 100.3),
            (100.3, 101.2, 100.2, 101.0),
            (101.0, 101.3, 100.5, 100.8),        # high 101.3 > 101.1: short filled at 101.0
            (100.8, 100.9, 100.0, 100.2)]
    t = sim(bars, trig=[1, 3], zone={1: 1, 3: -1}, sl=2.0)
    assert t["r"].size == 2
    assert t["why"][0] == E.X_REV and close(t["exit_px"][0], 100.9) and t["exit_t"][0] == 4 * 60_000
    assert t["dir"][1] == -1 and close(t["entry_px"][1], 101.0) and t["entry_t"][1] == 4 * 60_000


def test_time_stop_counts_from_fill_bar():
    # time stop 2 bars: filled in bar 3 (2nd bar of validity); at bar 5's close 5 - 3 = 2 -> closed
    # at the open of bar 6 (market, 1 tick), as Pine's bar_index - entry_bar_index(0) >= maxBars
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100),
            (100.2, 100.6, 100.0, 100.3),
            (100.3, 100.5, 99.8, 100.2),         # filled here at 100.0
            (100.2, 100.4, 100.1, 100.3),
            (100.3, 100.4, 100.2, 100.3),
            (100.4, 100.5, 100.3, 100.4)]
    t = sim(bars, trig=[1], zone={1: 1}, lim_bars=2, max_bars=2, sl=5.0)
    assert t["r"].size == 1 and t["entry_t"][0] == 3 * 60_000
    assert t["why"][0] == E.X_TIME and t["exit_t"][0] == 6 * 60_000 and close(t["exit_px"][0], 100.3)


def test_target_needs_a_tick_beyond():
    # limit long filled at 100.0 (ATR 2, target 1 ATR = 102.0): a high of exactly 102.0 is not a
    # fill, 102.1 is (backtest_fill_limits_assumption=1)
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100),
            (100.2, 100.6, 99.9, 100.3),
            (100.3, 102.0, 100.2, 101.5),
            (101.5, 102.1, 101.4, 101.8)]
    t = sim(bars, trig=[1], zone={1: 1}, tp=1.0, sl=5.0)
    assert t["r"].size == 1 and t["why"][0] == E.X_TP and t["exit_t"][0] == 4 * 60_000 and close(t["exit_px"][0], 102.0)
    t = sim(bars, trig=[1], zone={1: 1}, tp=1.0, sl=5.0, tp_ticks=0)
    assert t["exit_t"][0] == 3 * 60_000


def test_gate():
    # ATR 2 on price 100 = 2%: a gate of 3% stops the signal, 1% lets it through (market entry)
    bars = [(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100)]
    t = sim(bars, trig=[1], zone={1: 1}, entry_mode=0, min_atr_pct=3.0)
    assert t["r"].size == 0 and t["n_gated"] == 1
    t = sim(bars, trig=[1], zone={1: 1}, entry_mode=0, min_atr_pct=1.0)
    assert t["r"].size == 1 and t["n_gated"] == 0


def same_as_engine(n_per_chart=25):
    """entry_mode 0 against amvi_engine.run on random settings of the search."""
    ctx = sweep.load_context(start="2024-06-01", end="2025-03-01", sec_start="2024-09-01")
    ft = ctx[0]
    rng = np.random.default_rng(5)
    bad = 0
    checked = 0
    for tf in (3, 15, 60, 240):
        settings = json.load(open(os.path.join(HERE, "..", "results", "sweeps", f"sweep_{tf}m_seed1.json")))["settings"]
        for i in rng.choice(len(settings), n_per_chart, replace=False):
            p = E.P(**space.engine_params(space.normalize(settings[i])))
            a = E.run(ft, tf, p, fee=0.0, slip_ticks=1, start_ms=sweep.ms("2024-09-01"), end_ms=sweep.ms("2025-03-01"))
            b = X.run_x(ft, tf, p, entry_mode=0, fee=0.0, slip_ticks=1, start_ms=sweep.ms("2024-09-01"), end_ms=sweep.ms("2025-03-01"))
            ok = all(np.array_equal(a[k], b[k]) for k in a)
            bad += not ok
            checked += 1
    print(f"market mode against the engine: {checked - bad} of {checked} settings identical")
    return bad == 0


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 25
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in tests:
        f()
    print(f"hand-computed limit and gate scenarios: {len(tests)} of {len(tests)} pass")
    ok = same_as_engine(n)
    print("ALL PASS" if ok else "FAIL")
