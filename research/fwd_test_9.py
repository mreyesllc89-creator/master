#!/usr/bin/env python3
"""
Forward test of the nine combinations of the 2026 results page (its first nine rows: BTC M2 ATR at entry, M10 EMA, M5
candle lows / highs, M5 higher-timeframe candle, Gold M10 ATR at entry, BTC M10 swing pivots, M5 SMA, M3 candle lows /
highs, M2 Parabolic SAR; 32 setups), to 15 Dec 2026, with more realistic costs and an account simulation in money.

Periods (entry time, server clock = New York + 7 h):
  unseen  16 May - 13 Nov 2026: the months the nine were picked out on (the page's figures, reproduced here: BTC exactly;
          gold exactly to 31 Oct, 1 - 13 Nov within 0.013R in all, from the VT spread's November median, see tick_replay.py)
  forward 14 Nov - 15 Dec 2026: new data, used for no choice at all: the test

Replay outputs (tick_replay.py run <dir> fwd <cells> all), one directory per BTC spread:
  btc10, btc20, btc30   BTC with a 10, 20 and 30 USD spread (TICK_BTC_HALF 5, 10, 15, checked in the files); models vt and
                        vt_stress
  gold                  gold, models vt (VT Markets' spread scaled by Dukascopy's, 0.60 USD commission per ounce),
                        duk_raw (Dukascopy's own bid and ask) and vt_stress
Cost scenarios (R per trade, tick replay):
  BTC  base = 10 USD spread (the earlier figures); spread20, spread30; stressed = 20 USD spread + one minute late + 3 USD
       worse fills on entries and stop / market exits + 2 USD commission per BTC; realistic = 20 USD spread + an assumed
       overnight charge of SWAP_BTC a year on the position's value, both sides, every server midnight held
  Gold base = VT costs; dukascopy = Dukascopy's own spreads; stressed = vt_stress (one minute late, 0.10 slippage, 0.67
       commission per ounce); realistic = VT costs + an assumed SWAP_GOLD a year, both sides, three nights on Wednesdays
Account (realistic costs): one hedging account, every preset its own EA with one position, sized as the EA does: lots =
floor(equity x RiskPercent / (1R in USD per lot), 0.01), cut a step at a time while the new margin exceeds 95% of the free
margin, skipped under 0.01 lot (SkipIfBelowMinLot); equity = deposit + closed trades + open positions marked at the last
minute's close; margin = lots x contract x price / leverage; contract 1 BTC per lot (assumed) and 1 ounce per lot (VT
XAUUSD-ECNc as the account owner reported it). A trade's result in USD = its R x lots x 1R per lot. Drawdown on the equity
marked every minute (BTC: Binance one-minute closes; gold: Dukascopy minute mid). A skipped trade leaves its preset busy in
the replay's trade list (in a live account it could take a later signal): figures with skips are approximate.

Usage (repository root, LOMA_SCRATCH and BTC_REF_ZIPS as for the replay):
  python3 research/fwd_test_9.py <btc10_dir> <btc20_dir> <btc30_dir> <gold_dir>
  -> research/results/tick/forward2026/{summary.json, combos.csv, account_curves.json, forward2026.json, account2026.json,
     context2026.json}
"""
import glob, json, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
OUT = os.path.join(ROOT, "research", "results", "tick", "forward2026")
NINE = [("BTCUSD", "M2", "atr"), ("BTCUSD", "M10", "ema"), ("BTCUSD", "M5", "candles"), ("BTCUSD", "M5", "htfcandle"),
        ("XAUUSD", "M10", "atr"), ("BTCUSD", "M10", "pivots"), ("BTCUSD", "M5", "sma"), ("BTCUSD", "M3", "candles"), ("BTCUSD", "M2", "psar")]
NAME = {"atr": "ATR at entry", "ema": "EMA", "candles": "candle lows / highs", "htfcandle": "higher-timeframe candle", "pivots": "swing pivots",
        "sma": "SMA", "psar": "Parabolic SAR"}
SWAP_BTC, SWAP_GOLD = 0.20, 0.06          # assumed overnight charges a year (the broker's own figures are in MT5's symbol specification)
CONTRACT = {"BTCUSD": 1.0, "XAUUSD": 1.0}
DEPOSIT, MIN_LOT, LOT_STEP = 10_000.0, 0.01, 0.01
LEVERAGE = {"broker": {"BTCUSD": 100.0, "XAUUSD": 100.0}, "mid": {"BTCUSD": 20.0, "XAUUSD": 100.0},
            "retail_eu_au": {"BTCUSD": 2.0, "XAUUSD": 20.0}}
ENGINE_NAMES = np.array(["1m", "tick", "1m_raw"], dtype=object)
FWD_START_MS = {"BTCUSD": int(pd.Timestamp("2026-11-14 02:00").value // 10**6), "XAUUSD": int(pd.Timestamp("2026-11-14 00:00").value // 10**6)}


def pf(r):
    r = np.asarray(r, float)
    w = r[r > 0].sum(); l = -r[r < 0].sum()
    return float(w / l) if l > 0 else (float("inf") if w > 0 else float("nan"))


def load(d, sym, half=None):
    rows = []
    for fn in sorted(os.listdir(d)):
        if not ((fn.startswith(sym.lower() + "_fwd_w") or fn.startswith(sym.lower() + "_fwdq_w")) and fn.endswith("_trades.npz")):
            continue
        z = np.load(os.path.join(d, fn), allow_pickle=False)
        if half is not None:
            assert "half_spread" in z.files and abs(float(z["half_spread"]) - half) < 1e-9, (d, fn, half)
        keys = np.array([str(k) for k in z["keys"]], dtype=object); mods = np.array([str(k) for k in z["models"]], dtype=object)
        pers = np.array([str(k) for k in z["periods"]] + ["none"], dtype=object)
        per = z["period"].astype(int); per[per < 0] = len(pers) - 1
        rows.append(pd.DataFrame(dict(key=keys[z["key"]], model=mods[z["model"]], engine=ENGINE_NAMES[z["engine"]], entry_ms=z["entry_ms"],
                                      exit_ms=z["exit_ms"], side=z["side"], r=z["r"], reason=z["reason"], period=pers[per],
                                      entry_px=z["entry_px"], exit_px=z["exit_px"], risk=z["risk"])))
    assert rows, f"no fwd trades files in {d}"
    t = pd.concat(rows, ignore_index=True)
    t = t[t.engine == "tick"].copy()
    assert not t.duplicated(["key", "model", "entry_ms"]).any(), "a trade twice"
    t["cell"] = t.key.str.rsplit(":", n=1).str[0]
    t["symbol"] = sym
    return t


def nights(entry_ms, exit_ms, triple_wed):
    """Server midnights between entry and exit (a position open at 00:00 pays one night; triple_wed: the night into
    Thursday counts three times and weekend nights none, as for metals and currencies)."""
    out = np.zeros(len(entry_ms))
    for i, (a, b) in enumerate(zip(entry_ms, exit_ms)):
        days = pd.date_range(pd.Timestamp(a, unit="ms").normalize() + pd.Timedelta(days=1), pd.Timestamp(b, unit="ms"), freq="D")
        out[i] = sum(3 if (triple_wed and d.dayofweek == 3) else (0 if (triple_wed and d.dayofweek in (5, 6)) else 1) for d in days)
    return out


def with_swap(t, rate, triple_wed):
    n = nights(t.entry_ms.values, t.exit_ms.values, triple_wed)
    cost = t.entry_px.values * rate / 365.0 * n / t.risk.values           # in R: the charge per unit over 1R per unit
    out = t.copy(); out["r"] = t.r.values - cost; out["nights"] = n
    return out


def stats(r):
    r = np.asarray(r, float)
    return dict(trades=int(len(r)), pf=pf(r), net_r=float(r.sum()), win_pct=float(100 * (r > 0).mean()) if len(r) else None,
                avg_r=float(r.mean()) if len(r) else None)


# ----------------------------------------------------------------------------- prices for marking open positions
def minute_closes(lo_ms, hi_ms):
    """Server-time minute closes of BTC (Binance one-minute zips, BTC_REF_ZIPS) and gold (Dukascopy tick mid, the last of
    each minute), from lo_ms to hi_ms."""
    import tick_data as D
    import hump_tf_recal as R
    b = D.btc_minutes_from_zips(os.environ["BTC_REF_ZIPS"])["close"]
    b = b[(b.index >= pd.Timestamp(lo_ms, unit="ms")) & (b.index <= pd.Timestamp(hi_ms, unit="ms"))]
    parts = []
    for fn in sorted(glob.glob(os.path.join(D.TICK_DIR, "gold", "XAUUSD_*.npz"))):
        z = np.load(fn)
        if not len(z["t"]):
            continue
        mid = (z["bid"].astype(np.float64) + z["ask"].astype(np.float64)) / 2 / float(z["divisor"])
        tt = pd.to_datetime(z["t"], unit="ms")
        parts.append(pd.Series(mid, index=tt).groupby(tt.floor("min")).last())
    g = pd.concat(parts).sort_index()
    g = g[~g.index.duplicated()]
    g.index = R.utc_to_server(g.index)
    g = g[~g.index.duplicated()]
    g = g[(g.index >= pd.Timestamp(lo_ms, unit="ms") - pd.Timedelta(days=3)) & (g.index <= pd.Timestamp(hi_ms, unit="ms"))]
    return Marks({"BTCUSD": b, "XAUUSD": g})


class Marks:
    """Price of a symbol at the close of the last minute that ended at or before a time (carried over gaps)."""

    def __init__(self, series):
        self.t = {k: v.index.values.astype("datetime64[ms]").astype(np.int64) for k, v in series.items()}   # minute starts
        self.p = {k: v.values.astype(np.float64) for k, v in series.items()}

    def at(self, sym, ms):
        i = np.searchsorted(self.t[sym], ms - 60_000, side="right") - 1
        return self.p[sym][max(i, 0)]

    def many(self, sym, ms):
        i = np.searchsorted(self.t[sym], np.asarray(ms) - 60_000, side="right") - 1
        return self.p[sym][np.clip(i, 0, None)]


def account(trades, risk_pct, lev, marks, deposit=DEPOSIT):
    """One hedging account running every preset (see the docstring)."""
    t = trades.sort_values(["entry_ms", "key"]).reset_index(drop=True)
    closed, open_pos, taken = [], [], []
    skip_min = skip_margin = cut = 0
    peak_notional = 0.0; low_margin_level = float("inf")
    for row in t.itertuples():
        open_pos = [p for p in open_pos if p["exit_ms"] > row.entry_ms]
        bal = deposit + sum(u for (x, u) in closed if x <= row.entry_ms)
        unreal = sum(p["side"] * (marks.at(p["symbol"], row.entry_ms) - p["entry_px"]) * p["lots"] * CONTRACT[p["symbol"]] for p in open_pos)
        equity = bal + unreal
        used = sum(p["lots"] * CONTRACT[p["symbol"]] * marks.at(p["symbol"], row.entry_ms) / lev[p["symbol"]] for p in open_pos)
        risk_lot = row.risk * CONTRACT[row.symbol]
        lots = np.floor(equity * risk_pct / 100.0 / risk_lot / LOT_STEP + 1e-9) * LOT_STEP
        if lots < MIN_LOT - 1e-12:
            skip_min += 1; continue
        need = lambda L: L * CONTRACT[row.symbol] * row.entry_px / lev[row.symbol]
        free = equity - used
        was = lots
        while lots >= MIN_LOT - 1e-12 and need(lots) > 0.95 * free:
            lots = round(lots - LOT_STEP, 8)
        if lots < MIN_LOT - 1e-12:
            skip_margin += 1; continue
        cut += int(lots < was - 1e-12)
        u = row.r * lots * risk_lot
        closed.append((row.exit_ms, u))
        p = dict(exit_ms=row.exit_ms, entry_ms=row.entry_ms, side=row.side, entry_px=row.entry_px, lots=lots, symbol=row.symbol, usd=u)
        open_pos.append(p); taken.append(p)
        notional = sum(q["lots"] * CONTRACT[q["symbol"]] * q["entry_px"] for q in open_pos)
        peak_notional = max(peak_notional, notional / max(equity, 1e-9))
        low_margin_level = min(low_margin_level, equity / (used + need(lots)) * 100)
    seq = sorted((p["exit_ms"], p["usd"]) for p in taken)
    bal_curve = deposit + np.cumsum([u for _, u in seq])
    closed_curve = np.concatenate([[deposit], bal_curve])
    closed_dd = float(((np.maximum.accumulate(closed_curve) - closed_curve) / np.maximum.accumulate(closed_curve)).max() * 100)
    # equity at every minute: closed results to that minute plus the open positions at the minute's close
    lo = min(p["entry_ms"] for p in taken); hi = max(p["exit_ms"] for p in taken)
    grid = np.arange(lo - lo % 60_000 + 60_000, hi + 120_000, 60_000, dtype=np.int64)          # minute ends
    exits = np.array([x for x, _ in seq], dtype=np.int64); cum = np.cumsum([u for _, u in seq])
    k = np.searchsorted(exits, grid, side="right") - 1
    eq = deposit + np.where(k >= 0, cum[np.clip(k, 0, None)], 0.0)
    for p in taken:
        a, b = np.searchsorted(grid, p["entry_ms"], side="right"), np.searchsorted(grid, p["exit_ms"], side="left")
        if b > a:
            eq[a:b] += p["side"] * (marks.many(p["symbol"], grid[a:b]) - p["entry_px"]) * p["lots"] * CONTRACT[p["symbol"]]
    peak = np.maximum.accumulate(np.concatenate([[deposit], eq]))[1:]
    eq_dd = float(((peak - eq) / peak).max() * 100)
    return dict(deposit=deposit, risk_pct=risk_pct, leverage=lev, trades=len(taken), skipped_min_lot=skip_min, skipped_margin=skip_margin,
                cut_for_margin=cut, end_balance=float(closed_curve[-1]), return_pct=float((closed_curve[-1] / deposit - 1) * 100),
                max_drawdown_equity_pct=eq_dd, max_drawdown_closed_pct=closed_dd, lowest_equity=float(eq.min()),
                peak_exposure_x_equity=float(peak_notional), lowest_margin_level_pct=float(low_margin_level),
                curve=[dict(exit_ms=int(x), balance=float(b)) for (x, _), b in zip(seq, bal_curve)])


def day_bootstrap(t, reps=5000, seed=7):
    """Profit factor of the trades with their entry days resampled (5% and 95%), and without the three best days."""
    day = pd.to_datetime(t.entry_ms, unit="ms").dt.floor("D")
    g = [x.r.values for _, x in t.groupby(day)]
    rng = np.random.default_rng(seed)
    pfs = np.array([pf(np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])) for _ in range(reps)])
    net = t.groupby(day).r.sum().sort_values(ascending=False)
    rest = t[~day.isin(net.index[:3])].r.values
    return dict(days=len(g), pf_p05=float(np.nanpercentile(pfs, 5)), pf_p95=float(np.nanpercentile(pfs, 95)),
                share_below_1_3=float((pfs < 1.3).mean()), pf_without_best_3_days=pf(rest), net_without_best_3_days=float(rest.sum()),
                best_3_days=[str(d.date()) for d in net.index[:3]])


def jnum(x, nd=6):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), nd)


def main(btc10, btc20, btc30, gold):
    os.makedirs(OUT, exist_ok=True)
    b10, b20, b30 = load(btc10, "BTCUSD", 5.0), load(btc20, "BTCUSD", 10.0), load(btc30, "BTCUSD", 15.0)
    g = load(gold, "XAUUSD")
    scen = {
        "BTCUSD": {"base": b10[b10.model == "vt"], "spread20": b20[b20.model == "vt"], "spread30": b30[b30.model == "vt"],
                   "stressed": b20[b20.model == "vt_stress"], "realistic": with_swap(b20[b20.model == "vt"], SWAP_BTC, False)},
        "XAUUSD": {"base": g[g.model == "vt"], "dukascopy": g[g.model == "duk_raw"], "stressed": g[g.model == "vt_stress"],
                   "realistic": with_swap(g[g.model == "vt"], SWAP_GOLD, True)}}
    rows = []
    for sym, tf, kind in NINE:
        cell = f"{tf}:{kind}"
        label = f"{'BTC' if sym == 'BTCUSD' else 'Gold'} {tf} {NAME[kind]}"
        for sc, t in scen[sym].items():
            tc = t[t.cell == cell]
            for per in ("unseen", "forward"):
                rows.append(dict(symbol=sym, tf=tf, trailing=kind, label=label, scenario=sc, period=per, setups=int(tc.key.nunique()),
                                 **stats(tc[tc.period == per].r.values)))
    combos = pd.DataFrame(rows)
    combos.to_csv(os.path.join(OUT, "combos.csv"), index=False, float_format="%.4f")
    together = []
    for sc in ("base", "stressed", "realistic"):
        t = pd.concat([scen["BTCUSD"][sc], scen["XAUUSD"][sc]])
        for per in ("unseen", "forward"):
            together.append(dict(scenario=sc, period=per, **stats(t[t.period == per].r.values)))
    tg = {(x["scenario"], x["period"]): x for x in together}
    real = pd.concat([scen["BTCUSD"]["realistic"], scen["XAUUSD"]["realistic"]])
    fwd_real = real[real.period == "forward"]
    sides = {}
    for sc in ("base", "realistic"):
        f = pd.concat([scen["BTCUSD"][sc], scen["XAUUSD"][sc]]); f = f[f.period == "forward"]
        bf = f[f.symbol == "BTCUSD"]
        sides[sc] = dict(btc_sells=stats(bf[bf.side < 0].r.values), btc_buys=stats(bf[bf.side > 0].r.values),
                         all_sells=stats(f[f.side < 0].r.values), all_buys=stats(f[f.side > 0].r.values))
    wk = {}
    for name, t in (("spread10", scen["BTCUSD"]["base"]), ("spread20", scen["BTCUSD"]["spread20"]), ("spread30", scen["BTCUSD"]["spread30"])):
        for per in ("unseen", "forward"):
            x = t[t.period == per]; dow = pd.to_datetime(x.entry_ms, unit="ms").dt.dayofweek
            wk[f"{name}_{per}"] = dict(weekend=stats(x[dow >= 5].r.values), weekday=stats(x[dow < 5].r.values))
    nights_share = {f"{sym}_{per}": float((scen[sym]["realistic"][scen[sym]["realistic"].period == per].nights > 0).mean())
                    for sym in scen for per in ("unseen", "forward")}
    boot = day_bootstrap(fwd_real)
    distinct = int(fwd_real.drop_duplicates(["symbol", "entry_ms", "side"]).shape[0])
    marks = minute_closes(int(pd.Timestamp("2026-05-01").value // 10**6), int(pd.Timestamp("2026-12-16 03:00").value // 10**6))

    def move(sym):
        s = pd.Series(marks.p[sym], index=marks.t[sym]); s = s[s.index >= FWD_START_MS[sym]]
        return dict(start=float(s.iloc[0]), end=float(s.iloc[-1]), low=float(s.min()), high=float(s.max()),
                    change_pct=float((s.iloc[-1] / s.iloc[0] - 1) * 100))
    markets = dict(btc=move("BTCUSD"), gold=move("XAUUSD"))
    acct = {}
    for name, part in (("forward", fwd_real), ("since_16_may", real[real.period.isin(["unseen", "forward"])])):
        for rp in (0.5, 0.1):
            for lv in LEVERAGE:
                acct[f"{name}_{rp}_{lv}"] = account(part, rp, LEVERAGE[lv], marks)
    summary = dict(periods={"unseen": "16 May - 13 Nov 2026 (the months the nine were picked out on)",
                            "forward": "14 Nov - 15 Dec 2026 (new data, used for no choice)"},
                   assumptions=dict(swap_btc_per_year=SWAP_BTC, swap_gold_per_year=SWAP_GOLD, deposit=DEPOSIT, contract=CONTRACT,
                                    min_lot=MIN_LOT, leverage=LEVERAGE,
                                    note="Spread, swap, contract and leverage are assumptions: check the broker's MT5 symbol specification."),
                   together=together, sides=sides, weekday_weekend_btc=wk, nights_share=nights_share, forward_day_bootstrap=boot,
                   forward_distinct_entries=distinct, markets=markets,
                   account={k: {kk: vv for kk, vv in v.items() if kk != "curve"} for k, v in acct.items()})
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=1, default=float)
    json.dump({k: v["curve"] for k, v in acct.items()}, open(os.path.join(OUT, "account_curves.json"), "w"))
    page_data(combos, acct, summary, tg)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    print(pd.DataFrame(together).round(3).to_string(index=False))
    for k, v in summary["account"].items():
        print(k, {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "leverage"})
    for k in ("sides", "weekday_weekend_btc", "nights_share", "forward_day_bootstrap", "forward_distinct_entries", "markets"):
        print(k, json.dumps(summary[k], default=float)[:1400])


def page_data(combos, acct, summary, tg):
    """The forward month's data files of the 2026 results page (JSON {rows, meta}, this script's text in meta)."""
    src = open(os.path.abspath(__file__)).read()
    meta = [dict(label="fwd_test_9.py", value=src, type="code", lang="python"),
            dict(label="Input", value="Tick replay of the nine combinations' setups (tick_replay.py run <dir> fwd), BTC at 10, 20 and 30 USD "
                                      "spreads (Binance one-second prices), gold at VT costs (Dukascopy ticks); Binance one-minute closes and "
                                      "Dukascopy minute mids to mark open positions"),
            dict(label="Periods", value="forward = 14 Nov - 15 Dec 2026 (new data, used for no choice); 2026 = 16 May - 13 Nov 2026 (the months "
                                        "the nine were picked out on); server time, by entry"),
            dict(label="Assumed costs", value=f"Realistic: BTC 20 USD spread and an overnight charge of {SWAP_BTC:.0%} a year, both sides, every "
                                              f"night; gold VT costs and {SWAP_GOLD:.0%} a year, three nights on Wednesdays. Not the broker's "
                                              "own figures, which are in MT5's symbol specification.")]
    get = lambda sym, tf, k, sc, per: combos[(combos.symbol == sym) & (combos.tf == tf) & (combos.trailing == k) & (combos.scenario == sc) & (combos.period == per)].iloc[0]
    nl = lambda x: bool(x.trades > 0 and np.isinf(x.pf))
    rows = []
    for i, (sym, tf, k) in enumerate(NINE):
        b, r, st, u = get(sym, tf, k, "base", "forward"), get(sym, tf, k, "realistic", "forward"), get(sym, tf, k, "stressed", "forward"), get(sym, tf, k, "base", "unseen")
        ur = get(sym, tf, k, "realistic", "unseen")
        w = get(sym, tf, k, "spread30", "forward") if sym == "BTCUSD" else get(sym, tf, k, "dukascopy", "forward")
        rows.append(dict(combo=f"{sym}_{tf}_{k}", label=b.label, order=i + 1, symbol=sym, tf=tf, trailing=k, setups=int(b.setups),
                         trades=int(b.trades), pf=jnum(b.pf), pf_no_loss=nl(b), net_r=jnum(b.net_r, 4), win_pct=jnum(b.win_pct, 4),
                         real_trades=int(r.trades), real_pf=jnum(r.pf), real_pf_no_loss=nl(r), real_net_r=jnum(r.net_r, 4),
                         stress_pf=jnum(st.pf), stress_pf_no_loss=nl(st), stress_net_r=jnum(st.net_r, 4),
                         wide_pf=jnum(w.pf), wide_pf_no_loss=nl(w), wide_label=("BTC 30 USD spread" if sym == "BTCUSD" else "Dukascopy's spreads"),
                         picked_on_pf=jnum(u.pf), picked_on_trades=int(u.trades), picked_on_real_pf=jnum(ur.pf)))
    accrows = []
    for name, lab in (("forward", "14 Nov - 15 Dec 2026 (the new month)"), ("since_16_may", "16 May - 15 Dec 2026 (mostly the months the nine were picked on)")):
        for rp in (0.5, 0.1):
            a, lo, mid = acct[f"{name}_{rp}_broker"], acct[f"{name}_{rp}_retail_eu_au"], acct[f"{name}_{rp}_mid"]
            accrows.append(dict(case=f"{name}_{rp}", period=lab, risk_pct=rp, deposit=a["deposit"], end_balance=jnum(a["end_balance"], 2),
                                return_pct=jnum(a["return_pct"], 4), max_drawdown_equity_pct=jnum(a["max_drawdown_equity_pct"], 4),
                                max_drawdown_closed_pct=jnum(a["max_drawdown_closed_pct"], 4), lowest_equity=jnum(a["lowest_equity"], 2),
                                trades=a["trades"], skipped=a["skipped_min_lot"] + a["skipped_margin"], cut_for_margin=a["cut_for_margin"],
                                peak_exposure_x_equity=jnum(a["peak_exposure_x_equity"], 4), lowest_margin_level_pct=jnum(a["lowest_margin_level_pct"], 2),
                                retail_return_pct=jnum(lo["return_pct"], 4), retail_trades=lo["trades"], retail_skipped=lo["skipped_min_lot"] + lo["skipped_margin"],
                                retail_cut=lo["cut_for_margin"], mid_return_pct=jnum(mid["return_pct"], 4)))
    s, m, wk, bt = summary["sides"], summary["markets"], summary["weekday_weekend_btc"], summary["forward_day_bootstrap"]
    ctxrow = dict(btc_start=jnum(m["btc"]["start"], 2), btc_end=jnum(m["btc"]["end"], 2), btc_low=jnum(m["btc"]["low"], 2),
                  btc_change_pct=jnum(m["btc"]["change_pct"], 4), gold_start=jnum(m["gold"]["start"], 2), gold_end=jnum(m["gold"]["end"], 2),
                  gold_low=jnum(m["gold"]["low"], 2), gold_change_pct=jnum(m["gold"]["change_pct"], 4),
                  sells_trades=s["realistic"]["all_sells"]["trades"], sells_net_r=jnum(s["realistic"]["all_sells"]["net_r"], 4),
                  sells_pf=jnum(s["realistic"]["all_sells"]["pf"]), buys_trades=s["realistic"]["all_buys"]["trades"],
                  buys_net_r=jnum(s["realistic"]["all_buys"]["net_r"], 4), buys_pf=jnum(s["realistic"]["all_buys"]["pf"]),
                  wkend_trades=wk["spread20_forward"]["weekend"]["trades"], wkend_net_r=jnum(wk["spread20_forward"]["weekend"]["net_r"], 4),
                  wkend_pf=jnum(wk["spread20_forward"]["weekend"]["pf"]), wkday_trades=wk["spread20_forward"]["weekday"]["trades"],
                  wkday_net_r=jnum(wk["spread20_forward"]["weekday"]["net_r"], 4), wkday_pf=jnum(wk["spread20_forward"]["weekday"]["pf"]),
                  wkday_2026_pf=jnum(wk["spread20_unseen"]["weekday"]["pf"]), wkend_2026_pf=jnum(wk["spread20_unseen"]["weekend"]["pf"]),
                  boot_days=bt["days"], boot_pf_p05=jnum(bt["pf_p05"]), boot_pf_p95=jnum(bt["pf_p95"]),
                  pf_without_best_3_days=jnum(bt["pf_without_best_3_days"]), distinct_entries=summary["forward_distinct_entries"],
                  all_trades=tg[("base", "forward")]["trades"], all_pf=jnum(tg[("base", "forward")]["pf"]), all_net_r=jnum(tg[("base", "forward")]["net_r"], 4),
                  all_real_trades=tg[("realistic", "forward")]["trades"], all_real_pf=jnum(tg[("realistic", "forward")]["pf"]),
                  all_real_net_r=jnum(tg[("realistic", "forward")]["net_r"], 4), all_stress_pf=jnum(tg[("stressed", "forward")]["pf"]),
                  all_2026_pf=jnum(tg[("base", "unseen")]["pf"]), all_2026_trades=tg[("base", "unseen")]["trades"],
                  btc_nights_forward=jnum(summary["nights_share"]["BTCUSD_forward"], 4))
    for name, rws in (("forward2026", rows), ("account2026", accrows), ("context2026", [ctxrow])):
        json.dump(dict(rows=rws, meta=meta), open(os.path.join(OUT, f"{name}.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main(*sys.argv[1:5])
