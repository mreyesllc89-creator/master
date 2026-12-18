#!/usr/bin/env python3
"""
Account simulation of the 32 presets of the nine forward-tested combinations (fwd_test_9.py): all of them on ONE hedging
account, the guide's account case: $10,000, RiskPercent 0.5 on every preset (--risk sets another), leverage 1:100 on BTC
and gold, the realistic cost scenario (BTC: 20 USD spread + an assumed 20% a year overnight charge; gold: VT Markets' costs
+ an assumed 6% a year, triple on Wednesdays). Every preset is its own EA with one position; lots are sized as the EA does
(see fwd_test_9.py).

Two runs on the tick replay's trades (server time = New York + 7 h):
  forward       14 Nov - 15 Dec 2026, the new month: starts at $10,000 on 14 Nov
  since_16_may  16 May - 15 Dec 2026: the months the nine were picked on, then the new month: starts at $10,000 on 16 May

Steps
  1. fwd_test_9.account() on each run. Its figures must equal summary.json (fwd_test_9.py's output) to 1e-9. summary.json
     holds RiskPercent 0.1 and 0.5; for any other --risk this comparison is skipped and step 2 is the only agreement check.
  2. detail(): a copy of that function that also keeps every position taken and the equity marked every minute; asserted to
     give the same figures as account().
  3. breakdown(): by month, combination, symbol and day; the deepest drops (peak, trough, recovery); the worst and best
     positions, each as ONE record (its dollars, R and share of the equity at entry belong together); entries shared by
     several presets; weekends; for the 16 May run, the new month inside it. The month, combination and entry totals are
     asserted to add up to the end balance.
  4. results.json, positions_<run>.csv (every position taken) and the chart (matplotlib; skipped if it is not installed).

Usage (repository root; LOMA_SCRATCH and BTC_REF_ZIPS as for the replay, see fwd_test_9.py):
  python3 research/account_nine.py <btc20_dir> <gold_dir> [out_dir] [--risk PCT]
    btc20_dir, gold_dir  the replay's output directories fwd_test_9.py was run on (BTC with the 20 USD spread; gold)
    out_dir              default research/results/tick/forward2026/account_nine for --risk 0.5, else
                         research/results/tick/forward2026/account_nine_risk<PCT>pct
    --risk PCT           RiskPercent of every preset (default 0.5)
  -> out_dir/results.json, positions_forward.csv, positions_since_16_may.csv, account_10000_<PCT>pct_1to100.png

A simulation, not a broker statement: prices are Binance (BTC) and Dukascopy (gold), the overnight charges are assumptions,
the BTC contract (1 BTC per lot) is an assumption. A skipped trade (under 0.01 lot, or margin) would leave its preset busy in
the replay's trade list, so the figures of a run with skips are approximate: the script prints a warning, and when the skips
make the two runs take different trades in the new month it leaves out the "new month two ways" comparison (and the chart's
footer line about it). At --risk 0.5 and 1 none was skipped and none cut for margin.
"""
import json, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
import fwd_test_9 as F

DEFAULT_RISK, PROFILE = 0.5, "broker"
LEV = F.LEVERAGE[PROFILE]
DEPOSIT = F.DEPOSIT
NEW_MONTH_MS = int(pd.Timestamp("2026-11-14 00:00").value // 10**6)
REASON = {1: "stop", 2: "target", 3: "trailing close at market", 4: "maximum hold", 5: "end-of-day exit", 6: "weekend close"}
assert DEPOSIT == 10_000.0 and LEV == {"BTCUSD": 100.0, "XAUUSD": 100.0}


def ts(ms):
    return pd.Timestamp(int(ms), unit="ms")


def detail(trades, risk_pct, lev, marks, deposit=DEPOSIT):
    """fwd_test_9.account() with the taken positions (key, lots, USD, ...) and the minute-marked equity kept."""
    t = trades.sort_values(["entry_ms", "key"]).reset_index(drop=True)
    closed, open_pos, taken, skipped = [], [], [], []
    skip_min = skip_margin = cut = 0
    peak_notional = 0.0; low_margin_level = float("inf"); max_open = 0
    for row in t.itertuples():
        open_pos = [p for p in open_pos if p["exit_ms"] > row.entry_ms]
        bal = deposit + sum(u for (x, u) in closed if x <= row.entry_ms)
        unreal = sum(p["side"] * (marks.at(p["symbol"], row.entry_ms) - p["entry_px"]) * p["lots"] * F.CONTRACT[p["symbol"]] for p in open_pos)
        equity = bal + unreal
        used = sum(p["lots"] * F.CONTRACT[p["symbol"]] * marks.at(p["symbol"], row.entry_ms) / lev[p["symbol"]] for p in open_pos)
        risk_lot = row.risk * F.CONTRACT[row.symbol]
        lots = np.floor(equity * risk_pct / 100.0 / risk_lot / F.LOT_STEP + 1e-9) * F.LOT_STEP
        if lots < F.MIN_LOT - 1e-12:
            skip_min += 1; skipped.append((row.key, row.entry_ms, "min_lot")); continue
        need = lambda L: L * F.CONTRACT[row.symbol] * row.entry_px / lev[row.symbol]
        free = equity - used
        was = lots
        while lots >= F.MIN_LOT - 1e-12 and need(lots) > 0.95 * free:
            lots = round(lots - F.LOT_STEP, 8)
        if lots < F.MIN_LOT - 1e-12:
            skip_margin += 1; skipped.append((row.key, row.entry_ms, "margin")); continue
        cut += int(lots < was - 1e-12)
        u = row.r * lots * risk_lot
        closed.append((row.exit_ms, u))
        p = dict(exit_ms=row.exit_ms, entry_ms=row.entry_ms, side=row.side, entry_px=row.entry_px, lots=lots, symbol=row.symbol, usd=u,
                 key=row.key, r=row.r, risk=row.risk, reason=row.reason, period=row.period, equity_at_entry=equity,
                 cut=bool(lots < was - 1e-12))
        open_pos.append(p); taken.append(p)
        max_open = max(max_open, len(open_pos))
        notional = sum(q["lots"] * F.CONTRACT[q["symbol"]] * q["entry_px"] for q in open_pos)
        peak_notional = max(peak_notional, notional / max(equity, 1e-9))
        low_margin_level = min(low_margin_level, equity / (used + need(lots)) * 100)
    seq = sorted((p["exit_ms"], p["usd"]) for p in taken)
    bal_curve = deposit + np.cumsum([u for _, u in seq])
    closed_curve = np.concatenate([[deposit], bal_curve])
    closed_dd = float(((np.maximum.accumulate(closed_curve) - closed_curve) / np.maximum.accumulate(closed_curve)).max() * 100)
    lo = min(p["entry_ms"] for p in taken); hi = max(p["exit_ms"] for p in taken)
    grid = np.arange(lo - lo % 60_000 + 60_000, hi + 120_000, 60_000, dtype=np.int64)          # minute ends
    exits = np.array([x for x, _ in seq], dtype=np.int64); cum = np.cumsum([u for _, u in seq])
    k = np.searchsorted(exits, grid, side="right") - 1
    eq = deposit + np.where(k >= 0, cum[np.clip(k, 0, None)], 0.0)
    for p in taken:
        a, b = np.searchsorted(grid, p["entry_ms"], side="right"), np.searchsorted(grid, p["exit_ms"], side="left")
        if b > a:
            eq[a:b] += p["side"] * (marks.many(p["symbol"], grid[a:b]) - p["entry_px"]) * p["lots"] * F.CONTRACT[p["symbol"]]
    peak = np.maximum.accumulate(np.concatenate([[deposit], eq]))[1:]
    dd = (peak - eq) / peak
    head = dict(trades=len(taken), skipped_min_lot=skip_min, skipped_margin=skip_margin, cut_for_margin=cut, end_balance=float(closed_curve[-1]),
                return_pct=float((closed_curve[-1] / deposit - 1) * 100), max_drawdown_equity_pct=float(dd.max() * 100),
                max_drawdown_closed_pct=closed_dd, lowest_equity=float(eq.min()), peak_exposure_x_equity=float(peak_notional),
                lowest_margin_level_pct=float(low_margin_level))
    return head, pd.DataFrame(taken), grid, eq, peak, dd, skipped, max_open


def episodes(grid, eq, peak, dd):
    """Every fall below a running peak (the deposit is the first peak), from the peak until the minute equity is back at it;
    deepest first. peak_time is the last minute at the peak, recovered_time the first minute back at it (None: not back yet)."""
    below = ((peak - eq) > 1e-9).astype(np.int8)
    edge = np.diff(np.concatenate([[0], below, [0]]))
    out = []
    for s, e in zip(np.nonzero(edge == 1)[0], np.nonzero(edge == -1)[0]):                      # [s, e): the minutes below the peak
        i = int(s + np.argmax(dd[s:e]))
        p_val = float(peak[s])
        out.append(dict(pct=float(dd[i] * 100), usd=float(p_val - eq[i]), peak_equity=p_val, trough_equity=float(eq[i]),
                        peak_time=str(ts(grid[s - 1] if s > 0 else grid[0] - 60_000)), trough_time=str(ts(grid[i])),
                        recovered_time=str(ts(grid[e])) if e < len(grid) else None))
    return sorted(out, key=lambda x: -x["pct"])


def records(df, col, ascending, n=5):
    """The n worst (ascending) or best positions by a column, each as one record."""
    out = []
    for rank, p in enumerate(df.sort_values([col, "exit_ms"], ascending=[ascending, True]).head(n).itertuples(), 1):
        out.append(dict(rank=rank, key=p.key, symbol=p.symbol, side="long" if p.side > 0 else "short", entry_time=str(ts(p.entry_ms)),
                        exit_time=str(ts(p.exit_ms)), lots=float(p.lots), usd=float(p.usd), r=float(p.r),
                        pct_of_equity_at_entry=float(p.pct), exit=REASON.get(int(p.reason), f"code {int(p.reason)}")))
    return out


def breakdown(head, pos, grid, eq, peak, dd, skipped, max_open):
    out = dict(headline=head, max_open=int(max_open), skipped=[(k, str(ts(m)), why) for k, m, why in skipped])
    pos = pos.copy()
    pos["entry_t"] = pd.to_datetime(pos.entry_ms, unit="ms"); pos["exit_t"] = pd.to_datetime(pos.exit_ms, unit="ms")
    pos["cell"] = pos.key.str.rsplit(":", n=1).str[0]
    row_of = {(sym, f"{tf}:{kind}"): i for i, (sym, tf, kind) in enumerate(F.NINE, 1)}
    pos["row"] = [row_of[(s, c)] for s, c in zip(pos.symbol, pos.cell)]
    total = float(pos.usd.sum())
    assert abs(total - (head["end_balance"] - DEPOSIT)) < 1e-6 * abs(total) + 1e-6, (total, head["end_balance"])
    # --- by calendar month of the exit (closed results)
    month = pos.exit_t.dt.to_period("M")
    months, bal = [], DEPOSIT
    grid_t = pd.to_datetime(grid, unit="ms")
    for m, x in pos.groupby(month):
        start = bal; bal = start + float(x.usd.sum())
        last = grid_t[grid_t.to_period("M") == m]
        months.append(dict(month=str(m), trades_closed=int(len(x)), net_usd=float(x.usd.sum()), win_pct=float((x.usd > 0).mean() * 100),
                           start_balance=float(start), end_balance=float(bal), return_pct=float((bal / start - 1) * 100),
                           equity_at_month_end=float(eq[np.searchsorted(grid, int(last[-1].value // 10**6))]) if len(last) else None))
    out["months"] = months
    assert abs(months[-1]["end_balance"] - head["end_balance"]) < 1e-6
    # --- by combination (rows 1-9 of the 2026 page) and by symbol
    combos = []
    for r, (sym, tf, kind) in enumerate(F.NINE, 1):
        x = pos[pos.row == r]
        w, l = x.usd[x.usd > 0].sum(), -x.usd[x.usd < 0].sum()
        combos.append(dict(row=r, label=f"{'BTC' if sym == 'BTCUSD' else 'Gold'} {tf} {F.NAME[kind]}", trades=int(len(x)),
                           win_pct=float((x.usd > 0).mean() * 100) if len(x) else None, net_usd=float(x.usd.sum()),
                           share_of_net_pct=float(x.usd.sum() / total * 100), pf_usd=float(w / l) if l > 0 else None,
                           net_r=float(x.r.sum())))
    out["combos"] = combos
    assert abs(sum(c["net_usd"] for c in combos) - total) < 1e-6 * abs(total) + 1e-6
    out["symbols"] = {s: dict(trades=int((pos.symbol == s).sum()), net_usd=float(pos[pos.symbol == s].usd.sum()),
                              median_lots=float(pos[pos.symbol == s].lots.median()), min_lots=float(pos[pos.symbol == s].lots.min()),
                              max_lots=float(pos[pos.symbol == s].lots.max())) for s in ("BTCUSD", "XAUUSD")}
    # --- drops of the equity marked every minute: the deepest five episodes (peak, trough, back at the peak)
    eps = episodes(grid, eq, peak, dd)
    out["drawdown_episodes"] = eps[:5]
    i = int(np.argmax(dd)); p_val = float(peak[i])                         # the deepest one again, found the other way round
    pi = int(np.nonzero(eq[: i + 1] >= p_val - 1e-9)[0][-1]) if (eq[: i + 1] >= p_val - 1e-9).any() else -1
    rec = np.nonzero(eq[i:] >= p_val - 1e-9)[0]
    out["biggest_drop"] = dict(pct=float(dd[i] * 100), peak_equity=p_val, trough_equity=float(eq[i]),
                               peak_time=str(ts(grid[pi] if pi >= 0 else grid[0] - 60_000)), trough_time=str(ts(grid[i])),
                               recovered_time=str(ts(grid[i + int(rec[0])])) if len(rec) else None, usd=float(p_val - eq[i]))
    assert {k: eps[0][k] for k in out["biggest_drop"]} == out["biggest_drop"], (eps[0], out["biggest_drop"])
    # --- days (server days, equity at the last minute of each day)
    day = grid_t.floor("D")
    last_idx = pd.Series(np.arange(len(grid)), index=day).groupby(level=0).max()
    day_eq = pd.Series(eq[last_idx.values], index=last_idx.index)
    prev = day_eq.shift(1).fillna(DEPOSIT)
    chg_pct, chg_usd = (day_eq / prev - 1) * 100, day_eq - prev
    out["days"] = dict(n=int(len(day_eq)), losing=int((chg_usd < -1e-9).sum()), winning=int((chg_usd > 1e-9).sum()),
                       worst_pct=float(chg_pct.min()), worst_day=str(chg_pct.idxmin().date()), worst_usd=float(chg_usd[chg_pct.idxmin()]),
                       best_pct=float(chg_pct.max()), best_day=str(chg_pct.idxmax().date()), best_usd=float(chg_usd[chg_pct.idxmax()]))
    # --- trades; losing streak over all presets in closing order
    streak = longest = 0
    for v in pos.sort_values("exit_ms").usd.values < 0:
        streak = streak + 1 if v else 0; longest = max(longest, streak)
    w, l = pos.usd[pos.usd > 0].sum(), -pos.usd[pos.usd < 0].sum()
    out["trades"] = dict(n=int(len(pos)), win_pct=float((pos.usd > 0).mean() * 100), pf_usd=float(w / l), avg_win_usd=float(pos.usd[pos.usd > 0].mean()),
                         avg_loss_usd=float(pos.usd[pos.usd < 0].mean()), longest_losing_streak=int(longest))
    rk = pos.assign(pct=pos.usd / pos.equity_at_entry * 100)
    out["extremes"] = dict(
        note="each record is ONE position: its dollars, R and share of the equity at entry belong together; the rankings differ because the lots differ",
        worst_by_usd=records(rk, "usd", True), worst_by_r=records(rk, "r", True), worst_by_pct_of_equity=records(rk, "pct", True),
        best_by_usd=records(rk, "usd", False), best_by_r=records(rk, "r", False))
    # --- entries: the same symbol, minute and side taken by several presets at once
    g = pos.groupby(["symbol", "entry_ms", "side"]).usd.agg(["size", "sum"])
    single, shared = g[g["size"] == 1], g[g["size"] > 1]
    out["entries"] = dict(n=int(len(g)), single_preset=dict(n=int(len(single)), net_usd=float(single["sum"].sum())),
                          shared_by_several_presets=dict(n=int(len(shared)), net_usd=float(shared["sum"].sum())),
                          most_presets_in_one_entry=int(g["size"].max()))
    assert abs(single["sum"].sum() + shared["sum"].sum() - total) < 1e-6 * abs(total) + 1e-6
    assert int(single["size"].sum() + shared["size"].sum()) == len(pos)
    # --- weekends (entries on a Saturday or Sunday, server time) against weekdays
    wk = (pos.entry_t.dt.dayofweek >= 5).values
    wd = pos[wk].groupby(pos[wk].entry_t.dt.date).usd.agg(["size", "sum"]).sort_values("sum", ascending=False)
    side_of = lambda m: {s: dict(entries=int((pos[m].symbol == s).sum()), net_usd=float(pos[m][pos[m].symbol == s].usd.sum()))
                         for s in ("BTCUSD", "XAUUSD")}
    out["weekend"] = dict(entries=int(wk.sum()), share_of_trades_pct=float(wk.mean() * 100), net_usd=float(pos[wk].usd.sum()),
                          share_of_net_pct=float(pos[wk].usd.sum() / total * 100), by_symbol=side_of(wk),
                          best_days=[dict(date=str(d), entries=int(r["size"]), net_usd=float(r["sum"])) for d, r in wd.head(5).iterrows()],
                          top3_days_net_usd=float(wd["sum"].head(3).sum()))
    out["weekday"] = dict(entries=int((~wk).sum()), net_usd=float(pos[~wk].usd.sum()), by_symbol=side_of(~wk))
    assert abs(out["weekend"]["net_usd"] + out["weekday"]["net_usd"] - total) < 1e-6 * abs(total) + 1e-6
    out["start"], out["end"] = str(ts(grid[0])), str(ts(grid[-1]))
    return out, pos, day_eq


def new_month_inside(pos, grid, eq, end_balance):
    """The 14 Nov - 15 Dec trades inside the 16 May run, to put beside the separate 14 Nov run. The month's result is measured
    two ways: on the equity at 14 Nov 00:00 (the chart's new-month band: nothing is open at the end, so the end equity is the end
    balance) and on the closed balance (a position still open at 14 Nov 00:00 counts in the month it closes)."""
    assert abs(eq[-1] - end_balance) < 1e-6, (eq[-1], end_balance)
    bal = DEPOSIT + float(pos[pos.exit_ms <= NEW_MONTH_MS].usd.sum())          # the closed balance when 14 Nov starts
    k = int(np.searchsorted(grid, NEW_MONTH_MS, side="right")) - 1             # the last minute ending at or before 14 Nov 00:00
    eq0 = float(eq[k])
    new = pos[pos.period == "forward"]
    return dict(equity_before=eq0, equity_before_time=str(ts(grid[k])), result_on_equity_usd=float(end_balance - eq0),
                result_on_equity_pct=float((end_balance / eq0 - 1) * 100),
                closed_balance_before=bal, closed_result_usd=float(end_balance - bal), closed_result_pct=float((end_balance / bal - 1) * 100),
                trades_entered=int(len(new)), their_net_usd=float(new.usd.sum()),
                median_lots={s: float(new[new.symbol == s].lots.median()) for s in ("BTCUSD", "XAUUSD")},
                mean_equity_at_entry=float(new.equity_at_entry.mean()))


def draw_chart(res, curves, path):
    """Equity and drop-from-the-peak of both runs. Returns False if matplotlib is missing."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates
        import matplotlib.ticker as mticker
    except ImportError:
        print("matplotlib is not installed: chart skipped")
        return False
    INK, MUTED, LINE, RED, SHADE, FWD = "#1b2733", "#5b6b7a", "#1f5f99", "#c0392b", "#eceff2", "#dcebf8"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#b9c2cb", "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})
    dep = f"${DEPOSIT:,.0f}"
    fig, ax = plt.subplots(2, 2, figsize=(13.2, 7.6), gridspec_kw=dict(height_ratios=[3, 1.3], hspace=0.12, wspace=0.14, left=0.065, right=0.99,
                                                                      top=0.88, bottom=0.10), sharex="col")
    fwd_start = ts(NEW_MONTH_MS)

    def drop_label(ep):
        pk, tr = pd.Timestamp(ep["peak_time"]), pd.Timestamp(ep["trough_time"])
        rec = pd.Timestamp(ep["recovered_time"]) if ep["recovered_time"] else None
        if rec is not None and rec - pk < pd.Timedelta(days=1):
            return f"biggest drop {ep['pct']:.1f}%\n{pk:%d %b %H:%M} → new high {rec:%H:%M}"
        return f"biggest drop {ep['pct']:.1f}%\n{pk:%d %b} → {tr:%d %b}"

    for col, (name, title) in enumerate((("since_16_may", f"16 May – 15 Dec 2026 (starts at {dep} on 16 May)"),
                                         ("forward", f"14 Nov – 15 Dec 2026, the new month (starts at {dep} on 14 Nov)"))):
        grid, eq, dd = curves[name]
        t, dd = pd.to_datetime(grid, unit="ms"), dd * 100.0
        r = res[name]
        a, b = ax[0, col], ax[1, col]
        if name == "since_16_may":
            for x in (a, b):
                x.axvspan(t[0], fwd_start, color=SHADE, lw=0)
                x.axvspan(fwd_start, t[-1], color=FWD, lw=0)
            a.text(t[0] + (fwd_start - t[0]) / 2, 0.97, "months the nine were picked on\n(flattered by that choice)", transform=a.get_xaxis_transform(),
                   ha="center", va="top", color=MUTED, fontsize=9)
            a.text(fwd_start + (t[-1] - fwd_start) / 2, 0.16, "new\nmonth", transform=a.get_xaxis_transform(), ha="center", va="bottom",
                   color="#2b6aa3", fontsize=9)
        a.plot(t, eq, color=LINE, lw=1.1)
        a.axhline(DEPOSIT, color="#9aa7b4", lw=0.8, ls=":")
        a.set_title(title, loc="left", color=INK, fontsize=11, fontweight="bold")
        a.set_ylabel("Equity, marked every minute ($)")
        a.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
        h = r["headline"]
        a.text(0.02, 0.80 if name == "since_16_may" else 0.93,
               f"End ${h['end_balance']:,.0f}  ({h['return_pct']:+.1f}%)\n{h['trades']} trades, {h['skipped_min_lot'] + h['skipped_margin']} skipped",
               transform=a.transAxes, ha="left", va="top", color=INK, fontsize=10.5, fontweight="bold", linespacing=1.5,
               bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#c9d2da", lw=0.8))
        b.fill_between(t, 0, -dd, color=RED, alpha=0.40, lw=0)
        b.plot(t, -dd, color=RED, lw=0.6)
        b.set_ylabel("Drop from the peak (%)")
        b.set_ylim(-max(dd.max() * (1.25 if name == "since_16_may" else 1.85), 1), 0.3)
        i = int(np.argmax(dd))
        eps = r["drawdown_episodes"]
        b.annotate(drop_label(eps[0]), xy=(t[i], -dd[i]), xytext=(14, -2) if name == "since_16_may" else (22, -36), textcoords="offset points",
                   va="center", color=RED, fontsize=9, arrowprops=dict(arrowstyle="-", color=RED, lw=0.8))
        if name == "forward":                                   # the next two deepest drops of the new month, at their troughs
            for ep in eps[1:3]:
                j = int(np.argmin(np.abs((t - pd.Timestamp(ep["trough_time"])).total_seconds())))
                b.annotate(f"{ep['pct']:.1f}%", xy=(t[j], -dd[j]), xytext=(0, -11), textcoords="offset points", ha="center", va="top", color=RED, fontsize=8.5)
        b.axhline(0, color="#9aa7b4", lw=0.8)
        b.xaxis.set_major_locator(mdates.MonthLocator() if name == "since_16_may" else mdates.WeekdayLocator(byweekday=mdates.MO))
        b.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        for x in (a, b):
            x.grid(axis="y", color="#e3e8ec", lw=0.6)
            x.set_axisbelow(True)
    s = res["settings"]
    fig.suptitle(f"{s['presets']} presets on one {dep} hedging account · {s['risk_percent_per_preset']:g}% risk per preset · leverage 1:"
                 f"{s['leverage']['BTCUSD']:g} · realistic costs (tick replay, BTC at a 20 USD spread)",
                 x=0.065, y=0.975, ha="left", fontsize=12, color=INK, fontweight="bold")
    nm = res["new_month_two_ways"]
    if "lot_ratio" in nm:                                       # absent when skips made the two runs take different trades
        fig.text(0.065, 0.034, f"Left panel, new-month band: the same {nm['trades']} trades as the right panel, at about {nm['lot_ratio']:.2f} times the lot sizes "
                 f"because the account had grown to about ${round(nm['inside_16_may_run']['equity_before'], -2):,.0f} by 14 Nov "
                 f"({nm['inside_16_may_run']['result_on_equity_pct']:+.1f}% in the month).", fontsize=8.5, color=MUTED)
    fig.text(0.065, 0.008, "Simulation, not trading: Binance BTC prices and Dukascopy gold ticks, server time. Equity includes open positions at each minute's close. "
             "A different broker's prices, spreads and swaps will give different figures.", fontsize=8.5, color=MUTED)
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return True


def main(btc20_dir, gold_dir, out_dir=None, risk=DEFAULT_RISK):
    if "BTC_REF_ZIPS" not in os.environ:
        sys.exit("set BTC_REF_ZIPS (the Binance one-minute zips) as for the replay; see fwd_test_9.py")
    out_dir = out_dir or os.path.join(F.OUT, "account_nine" if risk == DEFAULT_RISK else f"account_nine_risk{risk:g}pct")
    b20 = F.load(btc20_dir, "BTCUSD", 10.0)
    g = F.load(gold_dir, "XAUUSD")
    real = pd.concat([F.with_swap(b20[b20.model == "vt"], F.SWAP_BTC, False), F.with_swap(g[g.model == "vt"], F.SWAP_GOLD, True)])
    marks = F.minute_closes(int(pd.Timestamp("2026-05-01").value // 10**6), int(pd.Timestamp("2026-12-16 03:00").value // 10**6))
    ref = json.load(open(os.path.join(F.OUT, "summary.json")))["account"]
    runs = {"forward": real[real.period == "forward"], "since_16_may": real[real.period.isin(["unseen", "forward"])]}
    res = dict(settings=dict(deposit=DEPOSIT, risk_percent_per_preset=risk, leverage=LEV, contract=F.CONTRACT, min_lot=F.MIN_LOT, lot_step=F.LOT_STEP,
                             costs="realistic: BTC 20 USD spread + 20%/yr overnight charge; gold VT costs + 6%/yr (triple Wednesday)",
                             presets=int(real.key.nunique()), server_time="New York + 7 h",
                             prices="equity marked every minute: Binance one-minute closes (BTC), Dukascopy minute mids (gold)",
                             assumptions="1 BTC per lot is assumed; 1 ounce of gold per lot is as the account owner reported (VT XAUUSD-ECNc); "
                                         "overnight charges are assumed rates"))
    assert res["settings"]["presets"] == 32, res["settings"]["presets"]
    positions, curves = {}, {}
    for name, part in runs.items():
        a = F.account(part, risk, LEV, marks)
        r = ref.get(f"{name}_{risk}_{PROFILE}")                    # summary.json holds RiskPercent 0.1 and 0.5 only
        if r is not None:
            for k in ("trades", "skipped_min_lot", "skipped_margin", "cut_for_margin"):
                assert a[k] == r[k], (name, k, a[k], r[k])
            for k in ("end_balance", "return_pct", "max_drawdown_equity_pct", "max_drawdown_closed_pct", "lowest_equity", "peak_exposure_x_equity",
                      "lowest_margin_level_pct"):
                assert abs(a[k] - r[k]) <= 1e-9 * max(1.0, abs(r[k])), (name, k, a[k], r[k])
        head, pos, grid, eq, peak, dd, skipped, max_open = detail(part, risk, LEV, marks)
        for k in head:
            assert (a[k] == head[k]) or abs(a[k] - head[k]) <= 1e-9 * max(1.0, abs(a[k])), (name, k, a[k], head[k])
        if skipped:
            print(f"WARNING {name}: {len(skipped)} trades skipped; the replay's trade list would differ in a live account, figures are approximate")
        out, pos, _ = breakdown(head, pos, grid, eq, peak, dd, skipped, max_open)
        out["matches_summary_json"] = True if r is not None else None
        res[name] = out
        positions[name], curves[name] = pos, (grid, eq, dd)
        print(name, "equals fwd_test_9.account()" + (" and summary.json" if r is not None else " (summary.json has no reference at this risk)") + ":",
              {k: (round(v, 3) if isinstance(v, float) else v) for k, v in head.items()})
    # the new month twice: on its own $10,000 and inside the 16 May run (the same trades; larger lots there because the account had grown)
    fw, lg = positions["forward"], positions["since_16_may"]
    lg_new = lg[lg.period == "forward"]
    inside = new_month_inside(lg, *curves["since_16_may"][:2], res["since_16_may"]["headline"]["end_balance"])
    assert abs(inside["their_net_usd"] - float(lg_new.usd.sum())) < 1e-9
    if sorted(zip(fw.key, fw.entry_ms)) == sorted(zip(lg_new.key, lg_new.entry_ms)):
        separate = dict(net_usd=float(fw.usd.sum()), return_pct=res["forward"]["headline"]["return_pct"],
                        median_lots={s: float(fw[fw.symbol == s].lots.median()) for s in ("BTCUSD", "XAUUSD")},
                        mean_equity_at_entry=float(fw.equity_at_entry.mean()))
        res["new_month_two_ways"] = dict(
            note="the same trades once on a fresh account on 14 Nov (separate run) and once inside the 16 May run, whose account had grown by then: "
                 "same signals, larger lots",
            trades=int(len(fw)), separate_run=separate, inside_16_may_run=inside,
            lot_ratio=float(inside["mean_equity_at_entry"] / separate["mean_equity_at_entry"]))
    else:                                                       # skips made the two runs take different trades: no like-for-like comparison
        print(f"WARNING: the new month's trades differ between the runs ({len(fw)} on its own account, {len(lg_new)} inside the 16 May run) "
              "because of skipped trades; the 'two ways' comparison is left out")
        res["new_month_two_ways"] = dict(
            note="not comparable: skipped trades (under 0.01 lot, or margin) made the two runs take different trades in the new month",
            trades_separate_run=int(len(fw)), trades_inside_16_may_run=int(len(lg_new)), inside_16_may_run=inside)
    os.makedirs(out_dir, exist_ok=True)
    for name, pos in positions.items():
        pos.to_csv(os.path.join(out_dir, f"positions_{name}.csv"), index=False, float_format="%.6f")
    json.dump(res, open(os.path.join(out_dir, "results.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("written", os.path.join(out_dir, "results.json"), "and positions_<run>.csv")
    png = os.path.join(out_dir, f"account_{DEPOSIT:.0f}_{risk:g}pct_1to{LEV['BTCUSD']:.0f}.png")
    if draw_chart(res, curves, png):
        print("written", png)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("btc20_dir")
    ap.add_argument("gold_dir")
    ap.add_argument("out_dir", nargs="?")
    ap.add_argument("--risk", type=float, default=DEFAULT_RISK, help="RiskPercent of every preset (default %(default)g)")
    args = ap.parse_args()
    assert args.risk > 0, "--risk must be positive"
    main(args.btc20_dir, args.gold_dir, args.out_dir, args.risk)
