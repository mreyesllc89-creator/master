#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
expectation.py - what a forward test should look like if the backtest is right.

Reads the Strategy Tester "List of trades" export of the FULL backtest (CSV or
XLSX, through lookahead_check.load_trades) and answers, before a forward test:

  * what range of results is consistent with the backtest over the next N
    trades (a seeded bootstrap band: total P&L, drawdown, win rate, streaks)
  * the TRIPWIRE: the cumulative P&L below which, after k trades, the backtest
    is not describing live (5th percentile; 1 in 20 false alarms)
  * the RUIN LINE: how low the path may dip if the backtest is right
  * the MINIMUM TRADES before a positive result means more than luck
  * optionally a reality HAIRCUT: slippage in ticks and the taker fee you pay,
    minus the commission the backtest already charged

It is `forward_check.py expect`; it can also be run on its own:

  python3 forward_check/expectation.py --backtest FULL_TRADES.csv
      [--since YYYY-MM-DD] [--until YYYY-MM-DD]
      [--forward-trades N | --forward-days D] [--slippage-ticks S --tick T]
      [--fee-pct F] [--backtest-fee-pct B] [--block K] [--resamples 10000]
      [--seed 1] [--risk-unit CURRENCY|PCT] [--json OUT.json] [--out REPORT.md]
      [--quiet]

Exit code: 0 USABLE, 1 WEAK, 2 NO EDGE, 3 input error ("Input error: ..." on
stderr). Standard library only, deterministic for a given --seed. Nothing here
runs TradingView; it reads an export.

The band assumes the next trades are drawn from the same distribution as the
backtest's trades, that the backtest is honest (run lookahead_check first) and
that costs are as given. It is the floor of the uncertainty, not the ceiling.
"""
import argparse
import datetime as _dt
import json
import math
import os
import random
import re
import sys
from array import array
from collections import OrderedDict
from itertools import accumulate, groupby, islice
from operator import sub

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
try:
    from lookahead_check import lookahead_check as lac
except ImportError:  # pragma: no cover - the repository layout guarantees it
    lac = None

TOOL = "forward_check expect"
VERSION = "1.0"
PCTS = (5, 25, 50, 75, 95)
MIN_TRADES_GRID = (10, 20, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000,
                   1500, 2000, 3000, 5000)
GRID_RESAMPLES_CAP = 2000       # resamples used for the minimum-trades grid
TRIPWIRE_BUDGET = 25000000      # N x resamples values kept for the tripwire curve
BLOCK_SHARE = 5                 # a bootstrap block is at most 1/5 of the series (>= 5 distinct blocks)
MIN_PRICES_FOR_TICK = 20        # below this lookahead_check.estimate_tick falls back to the decimal place
VERDICT_EXIT = {"NO EDGE": 2, "WEAK": 1, "USABLE": 0}
SEV_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}
_TIME_RE = re.compile(r"\d{1,2}:\d{2}")

if lac is not None:
    InputError = lac.InputError
else:
    class InputError(Exception):
        """Bad or unreadable input: reported on stderr, exit code 3."""


def _need_lac():
    if lac is None:
        raise InputError("lookahead_check/lookahead_check.py must sit next to forward_check/ "
                         "(same repository)")


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def fnum(x, nd=2):
    """Number text for the report: 2 decimals for money-sized values."""
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return str(x)
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not math.isfinite(x):
        return "n/a"
    if x == 0:
        return "0"
    if abs(x) >= 1:
        s = ("%." + str(nd) + "f") % x
        return s.rstrip("0").rstrip(".") if "." in s else s
    return "%.4g" % x


def fpct(x, nd=1):
    """x is a share (0..1) -> '12.3%'."""
    if x is None or not math.isfinite(x):
        return "n/a"
    return ("%." + str(nd) + "f%%") % (100.0 * x)


def fwall(d):
    if d is None:
        return None
    s = d.strftime("%Y-%m-%d %H:%M")
    if d.second:
        s += ":%02d" % d.second
    return s


def ordinal(k):
    """1 -> '1st', 2 -> '2nd', 11 -> '11th', 23 -> '23rd'."""
    k = int(k)
    if 10 <= k % 100 <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
    return "%d%s" % (k, suf)


def plural(x, word):
    """'1 tick', '2 ticks', '0.5 ticks'."""
    return "%s %s%s" % (fnum(x), word, "" if x == 1 else "s")


def _num_sort_key(num):
    """Trade numbers sort as numbers when they parse ('9' before '10',
    '99' before '100'), otherwise as text after all numeric ones."""
    try:
        v = float(num)
        if v != v:
            raise ValueError("nan")
        return (0, v, "")
    except (TypeError, ValueError, OverflowError):
        return (1, 0.0, str(num))


def percentile(sorted_vals, p):
    """Percentile p (0..100) of an ascending list; linear interpolation
    between order statistics (Hyndman-Fan type 7, numpy's default)."""
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return float(sorted_vals[0])
    pos = (p / 100.0) * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return float(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac)


def pct_dict(vals):
    s = sorted(vals)
    return OrderedDict(("p%d" % p, percentile(s, p)) for p in PCTS)


def _naive(d):
    """Datetimes as the export's wall clock, naive (aware ones -> UTC wall)."""
    if d is None:
        return None
    if d.tzinfo is not None:
        d = d.astimezone(_dt.timezone.utc).replace(tzinfo=None)
    return d


def parse_bound(text, name, end=False):
    """--since/--until: 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM'. A date-only
    --until covers the whole day (exclusive upper bound = next midnight)."""
    if text is None:
        return None
    if isinstance(text, _dt.datetime):
        return _naive(text)
    if isinstance(text, _dt.date):
        d = _dt.datetime(text.year, text.month, text.day)
        return d + _dt.timedelta(days=1) if end else d
    _need_lac()
    d = lac.parse_dt(text)
    if d is None:
        raise InputError('cannot read %s %r; use "YYYY-MM-DD" or "YYYY-MM-DD HH:MM"' % (name, text))
    d = _naive(d)
    if end and not _TIME_RE.search(str(text)):
        d = d + _dt.timedelta(days=1)
    return d


# --------------------------------------------------------------------------
# the trade series
# --------------------------------------------------------------------------
def extract_rows(trades, since=None, until=None):
    """Closed trades with a profit and an entry time, oldest first, plus the
    counts of what was left out."""
    rows = []
    skipped = OrderedDict([("open", 0), ("no_entry_time", 0), ("no_profit", 0), ("outside_range", 0)])
    for t in trades:
        if t.get("open"):
            skipped["open"] += 1
            continue
        e = t.get("entry")
        x = t.get("exit")
        if e is None or e.get("time") is None:
            skipped["no_entry_time"] += 1
            continue
        if t.get("profit") is None:
            skipped["no_profit"] += 1
            continue
        et = _naive(e["time"])
        if (since is not None and et < since) or (until is not None and et >= until):
            skipped["outside_range"] += 1
            continue
        qty = t.get("qty")
        ep = e.get("price")
        xp = x.get("price") if x else None
        rows.append(OrderedDict([
            ("num", t.get("num")), ("side", t.get("side")), ("time", et),
            ("exit_time", _naive(x.get("time")) if x else None),
            ("entry_price", ep), ("exit_price", xp), ("qty", qty),
            ("profit", float(t["profit"])),
            ("signal", (x or {}).get("signal")),
        ]))
    # entries in the same minute (pyramiding, two entries on one candle) keep
    # TradingView's trade-number order; as text '10' would sort before '9'
    rows.sort(key=lambda r: (r["time"], _num_sort_key(r["num"])))
    for r in rows:
        q, ep = r["qty"], r["entry_price"]
        r["ret_pct"] = (r["profit"] / (q * ep) * 100.0) if (q and ep and q > 0 and ep > 0) else None
    return rows, skipped


def haircut_rows(rows, slippage_ticks, tick, fee_pct, backtest_fee_pct):
    """Per trade: slippage cost and the fee adjustment, in currency.
    slip = 2 x ticks x tick x qty (entry and exit each slip; a reversal is one
    order of double size, which costs the same as the two fills it replaces).
    Negative ticks (a measured price improvement) give a negative cost: it
    adds back. fee = (fee_pct - backtest_fee_pct)/100 x qty x (entry + exit),
    also negative when the backtest charged more than you will pay."""
    out = []
    net_fee_rate = None
    if fee_pct is not None:
        net_fee_rate = fee_pct - (backtest_fee_pct or 0.0)
    for r in rows:
        q, ep, xp = r["qty"], r["entry_price"], r["exit_price"]
        slip = fee = None
        if slippage_ticks:
            slip = 2.0 * slippage_ticks * tick * abs(q) if (q is not None and tick) else None
        if net_fee_rate is not None:
            if q is not None and ep is not None and xp is not None:
                fee = net_fee_rate / 100.0 * abs(q) * (ep + xp)
            else:
                fee = None
        out.append((slip, fee))
    return out


def _streak(flags):
    best = 0
    for k, g in groupby(flags):
        if k:
            n = len(list(g))
            if n > best:
                best = n
    return best


def path_stats(vals):
    """total, lowest point (<= 0, the path starts at 0), max drawdown."""
    cum = list(accumulate(vals))
    total = cum[-1]
    low = min(0.0, min(cum))
    peaks = accumulate(cum, max, initial=0.0)
    mdd = max(map(sub, islice(peaks, 1, None), cum))
    return total, low, mdd, cum


def series_stats(pnl, times=None):
    n = len(pnl)
    st = OrderedDict()
    st["n"] = n
    if n == 0:
        return st
    wins = [v for v in pnl if v > 0]
    losses = [v for v in pnl if v < 0]
    total, low, mdd, cum = path_stats(pnl)
    st["wins"] = len(wins)
    st["losses"] = len(losses)
    st["flat"] = n - len(wins) - len(losses)
    st["win_rate"] = len(wins) / float(n)
    st["avg_win"] = (sum(wins) / len(wins)) if wins else None
    st["avg_loss"] = (sum(losses) / len(losses)) if losses else None
    st["payoff_ratio"] = (st["avg_win"] / abs(st["avg_loss"])) if (wins and losses) else None
    st["expectancy"] = total / float(n)
    gross_loss = abs(sum(losses))
    st["profit_factor"] = (sum(wins) / gross_loss) if gross_loss > 0 else None
    st["total"] = total
    st["max_drawdown"] = mdd
    st["lowest_point"] = low
    st["longest_losing_streak"] = _streak([v < 0 for v in pnl])
    k = max(1, int(math.ceil(0.05 * n)))
    top = sorted(pnl, reverse=True)[:k]
    st["best_5pct_count"] = k
    st["best_5pct_sum"] = sum(top)
    st["best_trade"] = top[0]
    if total > 0:
        st["best_5pct_share"] = sum(top) / total
        st["best_trade_share"] = top[0] / total
    else:
        st["best_5pct_share"] = None
        st["best_trade_share"] = None
    if times:
        first, last = min(times), max(times)
        span = (last - first).total_seconds() / 86400.0
        st["first_entry"] = fwall(first)
        st["last_entry"] = fwall(last)
        st["span_days"] = span
        st["trades_per_day"] = (n / span) if span > 0 else None
    return st


# --------------------------------------------------------------------------
# bootstrap
# --------------------------------------------------------------------------
def effective_block(block, n):
    """The block length the bootstrap really uses: at most n // BLOCK_SHARE
    (one fifth of the series) and at least 1. A block at or near the series
    length leaves one or a handful of possible paths: the 'band' would be a
    copy of the backtest, P(total <= 0) and the p-value would read 0 and the
    minimum-trades grid would be an artefact, all while looking exact. With
    at most a fifth there are at least 5 whole blocks (and 4n/5 + 1 block
    starts) to shuffle."""
    if block is None or block <= 1 or n <= 1:
        return 1
    return max(1, min(int(block), n // BLOCK_SHARE))


def draw_indices(rng, n, N, block):
    """N indices into a series of n trades: plain resampling with replacement
    (block 1) or a moving-block bootstrap (blocks of `block` consecutive
    trades, non-wrapping, concatenated and cut to N). Callers pass
    effective_block(block, n); the min() below only keeps a direct call safe."""
    if block <= 1 or n <= 1:
        return rng.choices(range(n), k=N)
    block = min(block, n)
    nb = -(-N // block)
    starts = rng.choices(range(n - block + 1), k=nb)
    idx = []
    for s in starts:
        idx.extend(range(s, s + block))
    del idx[N:]
    return idx


def bootstrap_band(series_list, N, resamples, block, rng, keep_curve=True):
    """series_list: equal-length lists; the first is the one the tripwire
    curve is kept for. Returns one dict per series with the per-sample
    statistics, plus the tripwire columns (list of arrays) of the first."""
    n = len(series_list[0])
    getters = [s.__getitem__ for s in series_list]
    win_flags = [[1 if v > 0 else 0 for v in s] for s in series_list]
    loss_flags = [[v < 0 for v in s] for s in series_list]
    out = []
    for _ in series_list:
        out.append(OrderedDict([
            ("total", array("d")), ("max_drawdown", array("d")), ("win_rate", array("d")),
            ("longest_losing_streak", array("d")), ("lowest_point", array("d"))]))
    ks = list(range(1, N + 1))
    thinned = False
    if keep_curve and N * resamples > TRIPWIRE_BUDGET:
        step = int(math.ceil(N * float(resamples) / TRIPWIRE_BUDGET))
        keep = set(range(step, N + 1, step))
        keep.update([1, N] + [max(1, int(round(N * q))) for q in (0.25, 0.5, 0.75)])
        ks = sorted(keep)
        thinned = True
    kpos = [k - 1 for k in ks]
    rows = []
    for _ in range(resamples):
        idx = draw_indices(rng, n, N, block)
        for j, s in enumerate(series_list):
            vals = list(map(getters[j], idx))
            total, low, mdd, cum = path_stats(vals)
            o = out[j]
            o["total"].append(total)
            o["max_drawdown"].append(mdd)
            o["win_rate"].append(sum(map(win_flags[j].__getitem__, idx)) / float(N))
            o["longest_losing_streak"].append(_streak(map(loss_flags[j].__getitem__, idx)))
            o["lowest_point"].append(low)
            if j == 0 and keep_curve:
                rows.append(array("d", cum) if not thinned else array("d", [cum[p] for p in kpos]))
    curve = None
    if keep_curve:
        curve = []
        for j, k in enumerate(ks):
            col = sorted(row[j] for row in rows)
            curve.append(OrderedDict([("k", k), ("p5", percentile(col, 5)), ("p50", percentile(col, 50))]))
    return out, curve, thinned


def summarise_band(samples, N, hist_mdd):
    res = OrderedDict()
    for key, arr in samples.items():
        res[key] = pct_dict(arr)
    tot = samples["total"]
    res["p_total_le_0"] = sum(1 for v in tot if v <= 0) / float(len(tot))
    if hist_mdd is not None:
        dd = samples["max_drawdown"]
        res["p_drawdown_ge_historical"] = sum(1 for v in dd if v >= hist_mdd) / float(len(dd))
        res["historical_max_drawdown"] = hist_mdd
    res["n_forward"] = N
    res["resamples"] = len(tot)
    return res


def p_value_mean(series, resamples, block, rng):
    """One-sample bootstrap: share of resampled means (n trades) <= 0."""
    n = len(series)
    get = series.__getitem__
    cnt = 0
    for _ in range(resamples):
        idx = draw_indices(rng, n, n, block)
        if sum(map(get, idx)) <= 0:
            cnt += 1
    return cnt / float(resamples)


def first_stable(probs, limit=0.05):
    """Index of the first grid value from which every P(total <= 0) stays at
    or below `limit`; None when the last one is still above it. The grid is a
    Monte Carlo estimate and, with heavy losses or a block bootstrap, not
    monotone, so the first dip below 5% alone would be an artefact."""
    for j in range(len(probs)):
        if all(p <= limit for p in probs[j:]):
            return j
    return None


def min_trades_grid(series, resamples, block, rng):
    """P(total <= 0 over g trades) for every g of MIN_TRADES_GRID, from
    `resamples` paths of 5000 trades (prefix sums: one path serves every g).
    The minimum is the first grid value from which P stays <= 5%."""
    n = len(series)
    get = series.__getitem__
    L = MIN_TRADES_GRID[-1]
    counts = [0] * len(MIN_TRADES_GRID)
    for _ in range(resamples):
        idx = draw_indices(rng, n, L, block)
        cum = list(accumulate(map(get, idx)))
        for j, g in enumerate(MIN_TRADES_GRID):
            if cum[g - 1] <= 0:
                counts[j] += 1
    probs = [c / float(resamples) for c in counts]
    j = first_stable(probs)
    first = MIN_TRADES_GRID[j] if j is not None else None
    grid = [OrderedDict([("n", g), ("p_total_le_0", p)]) for g, p in zip(MIN_TRADES_GRID, probs)]
    return grid, first


# --------------------------------------------------------------------------
# the run
# --------------------------------------------------------------------------
def _check_params(forward_trades, forward_days, slippage_ticks, tick, fee_pct, backtest_fee_pct,
                  block, resamples, risk_unit):
    if forward_trades is not None and forward_trades < 1:
        raise InputError("--forward-trades must be at least 1")
    if forward_days is not None and forward_days <= 0:
        raise InputError("--forward-days must be positive")
    if slippage_ticks is None or not math.isfinite(slippage_ticks):
        raise InputError("--slippage-ticks must be a number (negative = a measured price improvement, added back)")
    if tick is not None and tick <= 0:
        raise InputError("--tick must be positive")
    if fee_pct is not None and fee_pct < 0:
        raise InputError("--fee-pct cannot be negative")
    if backtest_fee_pct is not None and backtest_fee_pct < 0:
        raise InputError("--backtest-fee-pct cannot be negative")
    if block is None or block < 1:
        raise InputError("--block must be at least 1")
    if resamples is None or resamples < 1:
        raise InputError("--resamples must be at least 1")
    if str(risk_unit).upper() not in ("CURRENCY", "PCT"):
        raise InputError("--risk-unit must be CURRENCY or PCT")


def run_expectation(trades, *, forward_trades=None, forward_days=30.0, slippage_ticks=0.0, tick=None,
                    fee_pct=None, backtest_fee_pct=None, block=1, resamples=10000, seed=1,
                    since=None, until=None, title=None, risk_unit="CURRENCY", unit=None, source=None):
    """trades: the list returned by lookahead_check.load_trades(path)[0].
    Returns dict(verdict=str, exit_code=int, findings=list, report=dict (the JSON document), markdown=str).
    Optional extras: risk_unit "CURRENCY"|"PCT", unit (the P&L currency label), source (the file read).
    forward_days None means the default 30 (ignored when forward_trades is given). A negative
    slippage_ticks (a measured price improvement) is accepted and adds back."""
    _need_lac()
    slippage_ticks = float(slippage_ticks or 0.0)
    _check_params(forward_trades, forward_days, slippage_ticks, tick, fee_pct, backtest_fee_pct,
                  block, resamples, risk_unit)
    forward_days = 30.0 if forward_days is None else float(forward_days)
    risk_unit = str(risk_unit).upper()
    since_d = parse_bound(since, "--since")
    until_d = parse_bound(until, "--until", end=True)
    if since_d is not None and until_d is not None and until_d <= since_d:
        raise InputError("--until must be after --since")
    res = lac.Findings()
    nxt = []

    rows, skipped = extract_rows(trades, since_d, until_d)
    n_rows = len(rows)
    if risk_unit == "PCT":
        kept = [r for r in rows if r["ret_pct"] is not None]
        skipped["no_qty_or_price_for_pct"] = len(rows) - len(kept)
        rows = kept
    if len(rows) < 2:
        raise InputError("need at least 2 closed trades with a profit%s; found %d (of %d trades: %s)"
                         % (" and a quantity and entry price for --risk-unit PCT" if risk_unit == "PCT" else "",
                            len(rows), len(trades),
                            ", ".join("%s %d" % (k.replace("_", " "), v) for k, v in skipped.items() if v)
                            or "nothing to skip"))
    n = len(rows)
    unit_label = "%" if risk_unit == "PCT" else (unit or "currency")
    block_eff = effective_block(block, n)      # one cap for the band, the p-value and the grid
    block_cut = block_eff != block

    # -- costs ------------------------------------------------------------
    haircut_wanted = slippage_ticks != 0 or fee_pct is not None
    tick_src = None
    n_prices = None
    if slippage_ticks != 0:
        if tick is None:
            raw = []
            for r in rows:
                for p in (r["entry_price"], r["exit_price"]):
                    if p is not None:
                        raw.append(repr(float(p)))
            n_prices = len(raw)
            tick = lac.estimate_tick(raw)
            if not tick:
                raise InputError("--slippage-ticks needs --tick (the tick could not be estimated from the prices)")
            if n_prices >= MIN_PRICES_FOR_TICK:
                tick_src = "estimated from the price decimals"
            else:
                tick_src = ("estimated from the price decimals of only %d prices (fewer than %d: may be too fine, "
                            "give --tick)" % (n_prices, MIN_PRICES_FOR_TICK))
                res.nc("Tick size: estimated from only %d prices (fewer than %d), so it is the smallest decimal "
                       "step seen, not the exchange's tick; a 0.5 tick shows as 0.1 and the slippage haircut "
                       "(%s per fill) is then 5x too small. Give --tick with the exchange's real tick (the "
                       "estimate here was %s)"
                       % (n_prices, MIN_PRICES_FOR_TICK, plural(slippage_ticks, "tick"), fnum(tick, 8)))
        else:
            tick_src = "given with --tick"
    if backtest_fee_pct is not None and fee_pct is None:
        res.nc("Fees: --backtest-fee-pct %s was given without --fee-pct (the taker fee you pay), so there is "
               "nothing to subtract and no fee haircut was applied; give both" % fnum(backtest_fee_pct, 4))
    raw_pnl = [r["ret_pct"] if risk_unit == "PCT" else r["profit"] for r in rows]
    times = [r["time"] for r in rows]
    hc_pnl = None
    hc_info = None
    if haircut_wanted:
        if not any(r["qty"] is not None for r in rows):
            raise InputError("the haircut needs the trades' quantity (--slippage-ticks/--fee-pct) and the "
                             "export has no quantity column (Position size (qty) / Contracts)")
        parts = haircut_rows(rows, slippage_ticks, tick, fee_pct, backtest_fee_pct)
        hc_pnl = []
        slip_sum = fee_sum = 0.0
        slip_missing = fee_missing = 0
        for r, p, (slip, fee) in zip(rows, raw_pnl, parts):
            cost = 0.0
            if slippage_ticks != 0:
                if slip is None:
                    slip_missing += 1
                else:
                    slip_sum += slip
                    cost += slip
            if fee_pct is not None:
                if fee is None:
                    fee_missing += 1
                else:
                    fee_sum += fee
                    cost += fee
            if risk_unit == "PCT":
                cost = cost / (r["qty"] * r["entry_price"]) * 100.0
            hc_pnl.append(p - cost)
        hc_info = OrderedDict([
            ("slippage_ticks", slippage_ticks), ("tick", tick), ("tick_source", tick_src),
            ("prices_for_tick_estimate", n_prices),
            ("fee_pct", fee_pct), ("backtest_fee_pct", backtest_fee_pct),
            ("net_fee_pct", (fee_pct - (backtest_fee_pct or 0.0)) if fee_pct is not None else None),
            ("slippage_subtracted_total", slip_sum if slippage_ticks != 0 else None),
            ("fees_subtracted_total", fee_sum if fee_pct is not None else None),
            ("subtracted_total", slip_sum + fee_sum),
            ("subtracted_per_trade", (slip_sum + fee_sum) / n),
            ("adds_back", (slip_sum + fee_sum) < 0),
            ("trades_without_qty_for_slippage", slip_missing if slippage_ticks != 0 else 0),
            ("trades_without_qty_or_prices_for_fee", fee_missing if fee_pct is not None else 0),
            ("unit", "currency" if risk_unit == "CURRENCY" else "currency, then as % of qty x entry price"),
        ])

    eff_pnl = hc_pnl if haircut_wanted else raw_pnl
    # a net adjustment below zero (negative slippage, or a backtest that charged
    # more commission than you pay) adds back: do not call that a haircut
    eff_name = "raw" if not haircut_wanted else ("after cost adjustment" if hc_info["adds_back"] else "after haircut")

    # -- stats ------------------------------------------------------------
    rng_p = random.Random("%s:pvalue" % seed)
    raw_st = series_stats(raw_pnl, times)
    raw_st["p_value_mean_gt_0"] = p_value_mean(raw_pnl, resamples, block_eff, rng_p)
    hc_st = None
    if haircut_wanted:
        hc_st = series_stats(hc_pnl, times)
        hc_st["p_value_mean_gt_0"] = p_value_mean(hc_pnl, resamples, block_eff, random.Random("%s:pvalue-hc" % seed))
    eff_st = hc_st if haircut_wanted else raw_st
    rate = raw_st.get("trades_per_day")

    # -- horizon ----------------------------------------------------------
    if forward_trades is not None:
        N = int(forward_trades)
        horizon_src = "--forward-trades"
        horizon_days = (N / rate) if rate else None
        horizon_text = ("N = %d trades (--forward-trades)%s" % (
            N, (", about %.1f days at the backtest's rate of %.2f trades per day" % (horizon_days, rate))
            if rate else "; the backtest's trade rate is unknown (all trades on the same day)"))
    else:
        if rate:
            N = max(10, int(round(forward_days * rate)))
            horizon_src = "--forward-days x trades per day"
            horizon_days = forward_days
            horizon_text = ("N = %d trades: %s days x %.2f trades per day (%d trades between %s and %s = %.1f days)%s"
                            % (N, fnum(forward_days), rate, n, raw_st["first_entry"], raw_st["last_entry"],
                               raw_st["span_days"], ", raised to the minimum of 10" if forward_days * rate < 10 else ""))
        else:
            N = 10
            horizon_src = "minimum (trade rate unknown)"
            horizon_days = None
            horizon_text = ("N = 10 trades (the minimum): the backtest's trade rate could not be computed "
                            "(all %d trades have the same entry time), so --forward-days %s could not be "
                            "turned into trades; give --forward-trades" % (n, fnum(forward_days)))

    # -- band, tripwire, minimum trades ------------------------------------
    series_list = [eff_pnl] if not haircut_wanted else [hc_pnl, raw_pnl]
    rng_b = random.Random("%s:band" % seed)
    samples, curve, thinned = bootstrap_band(series_list, N, resamples, block_eff, rng_b, keep_curve=True)
    band_eff = summarise_band(samples[0], N, eff_st["max_drawdown"])
    band_raw = summarise_band(samples[1], N, raw_st["max_drawdown"]) if haircut_wanted else band_eff
    ruin_line = band_eff["lowest_point"]["p5"]
    quarter_ks = []
    for q in (0.25, 0.5, 0.75, 1.0):
        k = max(1, int(round(N * q)))
        if k not in quarter_ks:
            quarter_ks.append(k)
    by_k = dict((c["k"], c) for c in curve)
    points = [by_k[k] for k in quarter_ks if k in by_k]

    grid_res = min(resamples, GRID_RESAMPLES_CAP)
    rng_g = random.Random("%s:grid" % seed)
    grid, min_n = min_trades_grid(eff_pnl, grid_res, block_eff, rng_g)
    min_days = (min_n / rate) if (min_n and rate) else None

    # -- findings -----------------------------------------------------------
    inputs = OrderedDict([
        ("title", title), ("backtest", source), ("trades_in_export", len(trades)), ("trades_used", n),
        ("skipped", skipped), ("since", fwall(since_d) if since_d else None),
        ("until", fwall(until_d) if until_d else None), ("risk_unit", risk_unit), ("unit", unit_label),
        ("forward_trades", forward_trades), ("forward_days", None if forward_trades is not None else forward_days),
        ("slippage_ticks", slippage_ticks), ("tick", tick), ("tick_source", tick_src),
        ("fee_pct", fee_pct), ("backtest_fee_pct", backtest_fee_pct), ("block", block),
        ("block_used", block_eff), ("resamples", resamples), ("seed", seed),
        ("clock", "the export's wall clock (the chart's time zone)"),
    ])
    skip_txt = ", ".join("%d %s" % (v, k.replace("_", " ")) for k, v in skipped.items() if v) or "none skipped"
    if haircut_wanted:
        cost_txt = []
        if slippage_ticks != 0:
            cost_txt.append("%s of slippage per fill (tick %s, %s)%s"
                            % (plural(slippage_ticks, "tick"), fnum(tick, 8), tick_src,
                               " - negative: a measured price improvement, added back" if slippage_ticks < 0 else ""))
        if fee_pct is not None:
            cost_txt.append("fee %s%% per side%s" % (fnum(fee_pct, 4),
                                                     (" minus the backtest's %s%%" % fnum(backtest_fee_pct, 4))
                                                     if backtest_fee_pct is not None else ""))
        cost_txt = "Costs: " + ", ".join(cost_txt)
    elif backtest_fee_pct is not None:
        cost_txt = ("No cost haircut: --backtest-fee-pct %s was given without --fee-pct (the taker fee you pay), "
                    "so there is nothing to subtract; give both" % fnum(backtest_fee_pct, 4))
    else:
        cost_txt = "No cost haircut asked for (--slippage-ticks/--fee-pct)"
    if block_cut:
        block_txt = (" --block %d was cut to %d: a block may be at most a fifth of the %d trades (%d // %d), so the "
                     "bootstrap still has several distinct blocks to shuffle; a block near the series length would "
                     "make the band a copy of the backtest and P(total <= 0), the p-value and the minimum-trades "
                     "grid meaningless while looking exact.%s"
                     % (block, block_eff, n, n, BLOCK_SHARE,
                        " With block 1 this is a plain bootstrap." if block_eff == 1 else ""))
        res.nc("Block bootstrap: --block %d was cut to %d (at most a fifth of %d trades). The band, the p-value "
               "and the minimum-trades grid depend on the block length; compare with --block 1 before trusting "
               "a streak-based number" % (block, block_eff, n))
    else:
        block_txt = ""
    res.add("EXP_INPUTS", "INFO", "What was read",
            "%d trades (distinct trade numbers) in the export; %d closed trades with a profit used (%s). P&L "
            "unit: %s. %s. Bootstrap: %d resamples, block %d, seed %s.%s"
            % (len(trades), n, skip_txt, unit_label, cost_txt, resamples, block_eff, seed, block_txt),
            OrderedDict([(k, v) for k, v in inputs.items() if v is not None and k != "title"]))
    if resamples < 1000:
        res.nc("Bootstrap precision: --resamples %d is low; percentiles move between seeds. Use the default 10000 "
               "for the report you keep" % resamples)

    def stats_ev(st):
        ev = OrderedDict()
        for k, v in st.items():
            ev[k] = v
        return ev

    res.add("EXP_TRADES", "INFO", "The backtest's trades (raw, %s)" % unit_label,
            "%d closed trades, win rate %s, average win %s, average loss %s, payoff ratio %s, expectancy %s per "
            "trade, profit factor %s, total %s, max drawdown %s, longest losing streak %d, %s trades per day. "
            "The best 5%% of trades (%d) hold %s of the total profit; the best single trade %s. Bootstrap "
            "p-value of 'mean > 0' = %s (share of resampled means <= 0)."
            % (n, fpct(raw_st["win_rate"]), fnum(raw_st["avg_win"]), fnum(raw_st["avg_loss"]),
               fnum(raw_st["payoff_ratio"]), fnum(raw_st["expectancy"], 4), fnum(raw_st["profit_factor"]),
               fnum(raw_st["total"]), fnum(raw_st["max_drawdown"]), raw_st["longest_losing_streak"],
               fnum(rate), raw_st["best_5pct_count"], fpct(raw_st["best_5pct_share"]),
               fpct(raw_st["best_trade_share"]), fnum(raw_st["p_value_mean_gt_0"], 4)),
            stats_ev(raw_st))

    hc_turns_negative = False
    if haircut_wanted:
        hc_turns_negative = raw_st["expectancy"] > 0 and hc_st["expectancy"] <= 0
        what = []
        if slippage_ticks != 0:
            what.append("%s x tick %s x quantity, twice per trade (entry and exit; a reversal is one order "
                        "of double size, the same cost): %s in total%s"
                        % (plural(slippage_ticks, "tick"), fnum(tick, 8), fnum(hc_info["slippage_subtracted_total"]),
                           " (negative: the measured slippage was a price improvement, so this adds back; "
                           "limit-order fills do that, market orders rarely)" if slippage_ticks < 0 else ""))
        if fee_pct is not None:
            if backtest_fee_pct is not None:
                what.append("fees at %s%% per side minus the %s%% the backtest already charged = %s%% of quantity x "
                            "(entry + exit price): %s in total%s"
                            % (fnum(fee_pct, 4), fnum(backtest_fee_pct, 4), fnum(hc_info["net_fee_pct"], 4),
                               fnum(hc_info["fees_subtracted_total"]),
                               " (negative: the backtest charged more than you will pay, so this adds back)"
                               if hc_info["net_fee_pct"] < 0 else ""))
            else:
                what.append("fees at %s%% per side of quantity x (entry + exit price): %s in total. No "
                            "--backtest-fee-pct given: if the backtest already charged a commission, fees are "
                            "counted twice here" % (fnum(fee_pct, 4), fnum(hc_info["fees_subtracted_total"])))
        miss = []
        if hc_info["trades_without_qty_for_slippage"]:
            miss.append("%d trades without a quantity got no slippage haircut" % hc_info["trades_without_qty_for_slippage"])
        if hc_info["trades_without_qty_or_prices_for_fee"]:
            miss.append("%d trades without quantity or prices got no fee haircut" % hc_info["trades_without_qty_or_prices_for_fee"])
        sev = "WARN" if (hc_turns_negative or miss) else "INFO"
        detail = ("Subtracted from every trade: " + "; ".join(what) + ". That is %s per trade on average; the "
                  "expectancy goes from %s to %s per trade and the total from %s to %s."
                  % (fnum(hc_info["subtracted_per_trade"], 4), fnum(raw_st["expectancy"], 4),
                     fnum(hc_st["expectancy"], 4), fnum(raw_st["total"]), fnum(hc_st["total"])))
        if hc_info["adds_back"]:
            detail += (" The net adjustment is negative (%s in total), so it ADDS BACK rather than cuts: the series "
                       "is labelled 'after cost adjustment', not 'after haircut'. Check the signs of what you gave."
                       % fnum(hc_info["subtracted_total"]))
        if hc_turns_negative:
            detail += " The haircut turns the expectancy negative: the edge does not survive these costs."
        if miss:
            detail += " Incomplete: " + "; ".join(miss) + ", so the haircut is optimistic."
        if risk_unit == "PCT":
            detail += " Costs were turned into % of quantity x entry price per trade."
        detail += (" %s: win rate %s (raw %s), profit factor %s (raw %s), max drawdown %s (raw %s), longest losing "
                   "streak %d (raw %d), bootstrap p-value of 'mean > 0' %s (raw %s)."
                   % ("After the haircut" if not hc_info["adds_back"] else "After the adjustment",
                      fpct(hc_st["win_rate"]), fpct(raw_st["win_rate"]), fnum(hc_st["profit_factor"]),
                      fnum(raw_st["profit_factor"]), fnum(hc_st["max_drawdown"]), fnum(raw_st["max_drawdown"]),
                      hc_st["longest_losing_streak"], raw_st["longest_losing_streak"],
                      fnum(hc_st["p_value_mean_gt_0"], 4), fnum(raw_st["p_value_mean_gt_0"], 4)))
        ev = OrderedDict(hc_info)
        ev["stats_after_haircut"] = stats_ev(hc_st)
        res.add("EXP_HAIRCUT", sev, "Reality haircut: slippage and fees" if not hc_info["adds_back"]
                else "Cost adjustment: slippage and fees (adds back)", detail, ev)
    else:
        res.nc("Costs beyond the backtest's own commission and slippage: give --slippage-ticks (with --tick) "
               "and --fee-pct (your taker fee per side) to see whether the edge survives them")

    res.add("EXP_HORIZON", "INFO", "Forward horizon", horizon_text + ".",
            OrderedDict([("n_forward", N), ("source", horizon_src), ("forward_days", forward_days),
                         ("horizon_days", horizon_days), ("trades_per_day", rate)]))

    def band_ev(b):
        ev = OrderedDict()
        for k, v in b.items():
            ev[k] = v
        return ev

    b = band_eff
    res.add("EXP_BAND", "INFO", "What to expect in the next %d trades (%s)" % (N, eff_name),
            "If the backtest is right, in 9 of 10 forward tests of %d trades the total P&L ends between %s and %s "
            "(%s); the median is %s. Max drawdown median %s, 95th percentile %s. P(total <= 0) = %s. "
            "P(drawdown >= the backtest's own %s) = %s. Win rate median %s. Longest losing streak median %s, "
            "95th percentile %s."
            % (N, fnum(b["total"]["p5"]), fnum(b["total"]["p95"]), unit_label, fnum(b["total"]["p50"]),
               fnum(b["max_drawdown"]["p50"]), fnum(b["max_drawdown"]["p95"]), fpct(b["p_total_le_0"]),
               fnum(b.get("historical_max_drawdown")), fpct(b.get("p_drawdown_ge_historical")),
               fpct(b["win_rate"]["p50"]), fnum(b["longest_losing_streak"]["p50"]),
               fnum(b["longest_losing_streak"]["p95"])),
            OrderedDict([("series", eff_name), ("band", band_ev(band_eff))] +
                        ([("band_raw", band_ev(band_raw))] if haircut_wanted else [])))

    tw_text = "; ".join("after %d trades: %s (typical %s)" % (c["k"], fnum(c["p5"]), fnum(c["p50"])) for c in points)
    res.add("EXP_TRIPWIRE", "INFO", "Tripwire and ruin line (%s)" % eff_name,
            "If after k trades your live cumulative P&L is below the tripwire, the backtest is not describing live "
            "(1 in 20 false alarms when you check once; checking at several k raises that). Tripwire %s. Ruin "
            "line: in 95%% of the paths consistent with the backtest the cumulative P&L never dips below %s %s; a "
            "live path below that is outside what the backtest predicts.%s"
            % (tw_text, fnum(ruin_line), unit_label,
               " The curve was kept at every %s trade (N x resamples is large); the quarter points are exact."
               % ordinal(max(1, int(math.ceil(N * float(resamples) / TRIPWIRE_BUDGET)))) if thinned else ""),
            OrderedDict([("series", eff_name), ("points", points), ("ruin_line_p5_lowest_point", ruin_line),
                         ("curve_length", len(curve)), ("curve_thinned", thinned)]))

    if min_n is None:
        last_p = grid[-1]["p_total_le_0"]
        mt_sev = "WARN"
        mt_text = ("Never within 5000 trades: P(total <= 0 over 5000 trades) is still %s, so no forward test of "
                   "practical length can tell this edge from luck." % fpct(last_p))
        mt_sentence = ("You would need more than 5000 trades before a positive forward result means more than luck "
                       "(P(total <= 0) is still %s at 5000): the edge is too small to prove." % fpct(last_p))
    else:
        mt_sev = "WARN" if min_n > 500 else "INFO"
        days_txt = (" (about %.0f days at %.2f trades per day)" % (min_days, rate)) if min_days is not None else ""
        mt_text = ("About %d trades%s before a positive forward result means more than luck (the first grid "
                   "value from which P(total <= 0) stays <= 5%% for every longer test; an earlier dip below 5%% "
                   "that does not hold is noise).%s" % (min_n, days_txt,
                                                            " That is more than 500 trades: a long test." if min_n > 500 else ""))
        mt_sentence = ("You need about %d trades%s before a positive forward result means more than luck."
                       % (min_n, days_txt))
    res.add("EXP_MIN_TRADES", mt_sev, "Minimum trades before a result means anything", mt_text,
            OrderedDict([("series", eff_name), ("min_trades", min_n), ("days_at_backtest_rate", min_days),
                         ("resamples_used", grid_res), ("grid", grid)]))

    conc = eff_st["best_5pct_share"]
    best1 = eff_st["best_trade_share"]
    if eff_st["total"] > 0 and ((conc is not None and conc > 0.5) or (best1 is not None and best1 > 0.25)):
        res.add("EXP_CONCENTRATION", "WARN", "The profit sits in a few trades",
                "The best 5%% of trades (%d of %d) hold %s of the total profit and the best single trade %s "
                "(%s). A few lucky or suspect candles carry the backtest: look at those trades on the chart "
                "(news candles, exact high/low fills) and run lookahead_check; a forward test will rarely "
                "repeat them."
                % (eff_st["best_5pct_count"], n, fpct(conc), fpct(best1), eff_name),
                OrderedDict([("series", eff_name), ("best_5pct_share", conc), ("best_trade_share", best1),
                             ("best_trade", eff_st["best_trade"]), ("best_5pct_sum", eff_st["best_5pct_sum"]),
                             ("total", eff_st["total"]), ("limits", "5% of trades > 50% of profit, or one trade > 25%")]))
    elif eff_st["total"] <= 0:
        res.nc("Profit concentration: the total is not positive (%s), so shares of the profit are not defined"
               % eff_name)
    if n < 100:
        res.add("EXP_SMALL_SAMPLE", "WARN", "Few trades in the backtest",
                "%d closed trades. Below 100 the win rate, the expectancy and every percentile here are rough; "
                "extend the backtest's date range (at least two market regimes) before trusting the band." % n,
                OrderedDict([("n", n), ("limit", 100)]))
    neg_which = None
    if raw_st["expectancy"] <= 0:
        neg_which = "raw"
    elif haircut_wanted and hc_st["expectancy"] <= 0:
        neg_which = eff_name
    if neg_which:
        st = raw_st if neg_which == "raw" else hc_st
        res.add("EXP_NEGATIVE", "FAIL", "No edge: the expectancy is not positive (%s)" % neg_which,
                "The backtest loses %s per trade on average (%s; total %s over %d trades). A forward test cannot "
                "make a losing system win; it can only confirm the loss. %s"
                % (fnum(abs(st["expectancy"]), 4), neg_which, fnum(st["total"]), n,
                   "Lower the costs or change the setting before testing." if neg_which != "raw" else
                   "Change the strategy or its settings before testing anything live."),
                OrderedDict([("series", neg_which), ("expectancy", st["expectancy"]), ("total", st["total"]),
                             ("raw_expectancy", raw_st["expectancy"]),
                             ("haircut_expectancy", hc_st["expectancy"] if hc_st else None)]))

    # -- verdict ------------------------------------------------------------
    counts = res.counts()
    verdict = "NO EDGE" if counts["FAIL"] else "WEAK" if counts["WARN"] else "USABLE"
    exit_code = VERDICT_EXIT[verdict]
    if verdict == "NO EDGE":
        vline = ("NO EDGE: the backtest's expectancy is not positive (%s); a forward test cannot fix that."
                 % neg_which)
    elif verdict == "WEAK":
        warn_ids = [d["id"] for d in res.items if d["severity"] == "WARN"]
        vline = ("WEAK: the backtest shows an edge (%s per trade, %s) but %s; testnet only."
                 % (fnum(eff_st["expectancy"], 4), eff_name, ", ".join(warn_ids)))
    else:
        vline = ("USABLE: expectancy %s per trade (%s) with no warning; forward-test it on a testnet, then at "
                 "small size." % (fnum(eff_st["expectancy"], 4), eff_name))

    # -- not checked, what to do next ----------------------------------------
    res.nc("Funding payments of perpetual contracts: not in the backtest and not in this band; add them from the "
           "exchange statement after the forward test")
    res.nc("Latency, partial fills, rejected orders: measured only by `forward_check.py reconcile` after the forward test")
    res.nc("Regime change: the band draws from the backtest's own trades; a market that behaves differently is outside it")
    res.nc("Position sizing: the band adds the backtest's trade P&Ls at their recorded sizes; percent sizing on a "
           "changing equity moves every figure")
    if haircut_wanted:
        res.nc("Contract multiplier: the haircut takes quantity x price as the notional; inverse or multiplier "
               "contracts need the fee and slippage scaled by hand")
    res.nc("Honesty of the backtest: not tested here; run lookahead_check on the chart export and this list of trades first")

    if verdict == "NO EDGE":
        nxt.append("Stop here: a system that loses per trade %s does not need a forward test. Change the strategy or "
                   "its settings and re-export the list of trades." % ("after the haircut" if neg_which != "raw" else "in the backtest itself"))
        if neg_which != "raw":
            nxt.append("The edge dies at %s of slippage and %s%% fees: lower the costs (limit orders, a cheaper fee "
                       "tier, a higher timeframe with fewer trades) and run `expect` again with the new figures."
                       % (plural(slippage_ticks, "tick"), fnum(fee_pct, 4) if fee_pct is not None else "0"))
    else:
        if not haircut_wanted:
            nxt.append("Run again with the costs you will really pay: --slippage-ticks 2 --tick %s --fee-pct <your taker fee "
                       "per side> --backtest-fee-pct <the commission in the backtest's Properties>, and see whether the "
                       "verdict holds." % (fnum(tick, 8) if tick else "<tick>"))
        if min_n is not None and min_n <= 5000:
            nxt.append("Plan the forward test for at least %d trades%s; stop counting days, count trades. Export the exchange "
                       "fills every week and run `forward_check.py reconcile`."
                       % (min_n, (" (about %.0f days)" % min_days) if min_days is not None else ""))
        else:
            nxt.append("Treat any positive forward result as luck: the edge is too small to prove within 5000 trades. "
                       "A forward test of this setting answers nothing; a bigger edge or lower costs would.")
        if points:
            nxt.append("Write down the tripwire: %s. Below it, stop the test and run `reconcile` to see why."
                       % "; ".join("after %d trades below %s" % (c["k"], fnum(c["p5"])) for c in points))
    if n < 100:
        nxt.append("Only %d trades: extend the backtest's date range (two market regimes at least) and re-export; "
                   "the band is rough below 100 trades." % n)
    if any(d["id"] == "EXP_CONCENTRATION" for d in res.items):
        nxt.append("%s of the profit comes from the best %d trades: open them on the chart and run lookahead_check "
                   "with the chart export and --pine; if they are real, expect the forward test not to repeat them."
                   % (fpct(conc), eff_st["best_5pct_count"]))
    if verdict != "NO EDGE":
        nxt.append("Run lookahead_check on the chart export, this list of trades and the .pine before the forward test; "
                   "a FAIL there makes every number here meaningless.")
    nxt = nxt[:6]

    report = OrderedDict([
        ("tool", TOOL), ("version", VERSION), ("verdict", verdict), ("verdict_line", vline),
        ("exit_code", exit_code), ("inputs", inputs),
        ("trades", OrderedDict([("series", eff_name), ("raw", raw_st), ("haircut", hc_st)])),
        ("haircut", hc_info),
        ("horizon", OrderedDict([("n_forward", N), ("source", horizon_src), ("horizon_days", horizon_days),
                                 ("trades_per_day", rate)])),
        ("band", OrderedDict([("series", eff_name), ("effective", band_eff),
                              ("raw", band_raw if haircut_wanted else None)])),
        ("tripwire", OrderedDict([("series", eff_name), ("points", points), ("curve", curve),
                                  ("curve_thinned", thinned), ("ruin_line", ruin_line)])),
        ("min_trades", OrderedDict([("series", eff_name), ("min_trades", min_n), ("days_at_backtest_rate", min_days),
                                    ("resamples_used", grid_res), ("grid", grid)])),
        ("counts", counts), ("findings", res.sorted_items()), ("not_checked", list(res.not_checked)),
        ("next", nxt),
    ])
    report = lac.clean_json(report)
    md = render_markdown(report, mt_sentence, title=title)
    return dict(verdict=verdict, exit_code=exit_code, findings=report["findings"], report=report, markdown=md)


# --------------------------------------------------------------------------
# markdown
# --------------------------------------------------------------------------
HONESTY = ("The band assumes that the next trades are drawn from the same distribution as the backtest's trades, "
           "that the backtest is honest (run lookahead_check first) and that costs are as given. It is the floor "
           "of the uncertainty, not the ceiling: regime change, funding, latency and size are not in it.")


def _band_table(b, unit_label, N, label):
    L = ["| Over the next %d trades (%s) | p5 | p25 | p50 (median) | p75 | p95 |" % (N, label),
         "|---|---|---|---|---|---|"]
    rows = (("Total P&L (%s)" % unit_label, "total", fnum), ("Max drawdown (%s)" % unit_label, "max_drawdown", fnum),
            ("Lowest point of the path (%s)" % unit_label, "lowest_point", fnum), ("Win rate", "win_rate", fpct),
            ("Longest losing streak (trades)", "longest_losing_streak", lambda v: fnum(v, 1)))
    for name, key, f in rows:
        L.append("| %s | %s |" % (name, " | ".join(f(b[key]["p%d" % p]) for p in PCTS)))
    return L


def render_markdown(rep, mt_sentence, title=None):
    base = 1 if title is None else 2
    h = lambda lvl, text: "%s %s" % ("#" * (base + lvl - 1), text)
    counts = rep["counts"]
    unit_label = rep["inputs"]["unit"]
    N = rep["horizon"]["n_forward"]
    eff = rep["band"]["series"]
    L = []
    if title is None:
        L += ["# Forward-test expectation — %s" % rep["verdict_line"], ""]
    else:
        L += ["**%s**" % rep["verdict_line"], ""]
    L.append("Findings: %d FAIL, %d WARN, %d INFO. %s" % (counts["FAIL"], counts["WARN"], counts["INFO"], HONESTY))
    L.append("")
    L += [h(2, "What to expect in the next %d trades" % N), ""]
    hz = next((d for d in rep["findings"] if d["id"] == "EXP_HORIZON"), None)
    if hz:
        L += [hz["detail"], ""]
    b = rep["band"]["effective"]
    L += _band_table(b, unit_label, N, eff)
    L.append("")
    L.append("Low is bad for the total and the lowest point; high is bad for the drawdown and the streak. "
             "P(total <= 0) = %s. P(max drawdown >= the backtest's own %s) = %s."
             % (fpct(b["p_total_le_0"]), fnum(b.get("historical_max_drawdown")), fpct(b.get("p_drawdown_ge_historical"))))
    if rep["band"].get("raw"):
        L.append("")
        L += _band_table(rep["band"]["raw"], unit_label, N, "raw, at the backtest's own costs")
    L.append("")
    L += [h(2, "Tripwire"), ""]
    L.append("If after k trades your live cumulative P&L is below the tripwire value, the backtest is not describing "
             "live (1 in 20 false alarms when you check once; checking at several k raises that).")
    L.append("")
    L += ["| After k trades | Tripwire: 5th percentile of cumulative P&L (%s) | Typical (median) |" % unit_label,
          "|---|---|---|"]
    for c in rep["tripwire"]["points"]:
        L.append("| %d | %s | %s |" % (c["k"], fnum(c["p5"]), fnum(c["p50"])))
    L.append("")
    L.append("Ruin line: in 95%% of the paths consistent with the backtest the cumulative P&L never dips below %s %s. "
             "A live path below that is outside what the backtest predicts. The whole curve (k = 1..%d) is in the JSON."
             % (fnum(rep["tripwire"]["ruin_line"]), unit_label, N))
    L.append("")
    L += [h(2, "Minimum trades"), "", mt_sentence, ""]
    items = sorted(rep["findings"], key=lambda d: SEV_ORDER[d["severity"]])
    L += [h(2, "Findings"), ""]
    num = 0
    for sev, head in (("FAIL", "FAIL - no edge"), ("WARN", "WARN - the edge is fragile"), ("INFO", "INFO - for reference")):
        group = [d for d in items if d["severity"] == sev]
        if not group:
            continue
        L += [h(3, head), ""]
        for d in group:
            num += 1
            L.append(h(4, "%d. %s" % (num, d["title"])))
            L += ["`%s` (%s)" % (d["id"], d["severity"]), "", "**What it means / what to do:** " + d["detail"], ""]
            ev = d.get("evidence") or {}
            ev_short = OrderedDict((k, v) for k, v in ev.items() if k not in ("grid", "curve", "stats_after_haircut"))
            evl = lac.render_evidence(ev_short) if lac else []
            if evl:
                L += ["Evidence:"] + evl + [""]
            if "grid" in ev:
                L.append("- grid (trades: P(total <= 0)): " + ", ".join(
                    "%d: %s" % (g["n"], fpct(g["p_total_le_0"])) for g in ev["grid"]))
                L.append("")
    L += [h(2, "Not checked"), ""]
    for x in rep["not_checked"] or ["(everything that applies to the given inputs was checked)"]:
        L.append("- " + x)
    L += ["", h(2, "What to do next"), ""]
    for i, x in enumerate(rep["next"], 1):
        L.append("%d. %s" % (i, x))
    L += ["", h(2, "Inputs"), ""]
    for k, v in rep["inputs"].items():
        if v is not None and k != "skipped":
            L.append("- %s: %s" % (k, fnum(v, 8) if isinstance(v, float) else v))
    sk = rep["inputs"].get("skipped") or {}
    if any(sk.values()):
        L.append("- skipped: " + ", ".join("%s %d" % (k.replace("_", " "), v) for k, v in sk.items() if v))
    L += ["", HONESTY + " Nothing here was run in TradingView; the tool reads an export, and it says nothing about "
          "whether the live feed, the alerts or the exchange behave like the backtest.", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------
# command line
# --------------------------------------------------------------------------
class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("Input error: %s\n" % message)
        sys.exit(3)


def build_parser(prog="expectation.py"):
    p = _Parser(prog=prog,
                description="What a forward test should look like if the backtest is right: bootstrap bands, "
                            "tripwire, ruin line and the minimum number of trades, from a TradingView list of "
                            "trades export (the FULL backtest). Exit code 0 USABLE, 1 WEAK, 2 NO EDGE, 3 input error.")
    p.add_argument("--backtest", required=True, help="Strategy Tester list of trades export (CSV or XLSX)")
    p.add_argument("--since", help='use trades entered on/after this date, "YYYY-MM-DD" (export clock)')
    p.add_argument("--until", help='use trades entered before the end of this date, "YYYY-MM-DD"')
    p.add_argument("--forward-trades", dest="forward_trades", type=int,
                   help="horizon N in trades (default: --forward-days x the backtest's trades per day)")
    p.add_argument("--forward-days", dest="forward_days", type=float, default=None,
                   help="horizon in days at the backtest's trade rate (default 30; at least 10 trades)")
    p.add_argument("--slippage-ticks", dest="slippage_ticks", type=float, default=0.0,
                   help="haircut: slippage per fill in ticks, applied to entry and exit (default 0 = none; a "
                        "negative value, a measured price improvement, is added back)")
    p.add_argument("--tick", type=float,
                   help="price tick for --slippage-ticks (default: estimated from the prices; with fewer than 20 "
                        "prices that estimate can be too fine, so give it)")
    p.add_argument("--fee-pct", dest="fee_pct", type=float,
                   help="haircut: the taker fee you pay per side, in percent (e.g. 0.06)")
    p.add_argument("--backtest-fee-pct", dest="backtest_fee_pct", type=float,
                   help="the commission the backtest already charged per side, in percent (subtracted from "
                        "--fee-pct; alone it does nothing)")
    p.add_argument("--block", type=int, default=1,
                   help="moving-block bootstrap block length in trades; 1 = plain (default 1); cut to a fifth of "
                        "the series when longer, and the report says so")
    p.add_argument("--resamples", type=int, default=10000, help="bootstrap resamples (default 10000; takes seconds)")
    p.add_argument("--seed", type=int, default=1, help="random seed (default 1); same seed = same report")
    p.add_argument("--risk-unit", dest="risk_unit", default="CURRENCY",
                   help="CURRENCY (the export's P&L column, default) or PCT (profit as %% of quantity x entry price)")
    p.add_argument("--json", dest="json_out", help="write the JSON report to this file")
    p.add_argument("--out", help="write the Markdown report to this file (default: print it)")
    p.add_argument("--quiet", action="store_true", help="print only the verdict line")
    return p


def _unit_from_info(info):
    try:
        col = (info or {}).get("columns", {}).get("profit")
    except AttributeError:
        return None
    if not col:
        return None
    m = re.search(r"(?:p&l|profit)\s+([A-Za-z]{2,6})\s*$", str(col), re.I)
    return m.group(1) if m else None


def _write_stdout(text):
    """Print the report even when stdout cannot encode it (a Windows console
    or a file redirect under an OEM code page): the few non-ASCII characters
    (the em dash) become '?' instead of a crash. TextIOWrapper encodes the
    whole string before writing, so nothing is half-written on the error."""
    try:
        sys.stdout.write(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        sys.stdout.write(text.encode(enc, "replace").decode(enc, "replace"))


def main(argv=None, prog="expectation.py"):
    opts = build_parser(prog).parse_args(argv)
    try:
        _need_lac()
        if not os.path.isfile(opts.backtest):
            raise InputError("file not found: %s" % opts.backtest)
        if opts.forward_trades is not None and opts.forward_days is not None:
            raise InputError("give --forward-trades or --forward-days, not both")
        trades, info = lac.load_trades(opts.backtest)
        result = run_expectation(
            trades, forward_trades=opts.forward_trades,
            forward_days=opts.forward_days,       # None = the default 30 (run_expectation applies it)
            slippage_ticks=opts.slippage_ticks, tick=opts.tick, fee_pct=opts.fee_pct,
            backtest_fee_pct=opts.backtest_fee_pct, block=opts.block, resamples=opts.resamples,
            seed=opts.seed, since=opts.since, until=opts.until, risk_unit=opts.risk_unit,
            unit=_unit_from_info(info), source=opts.backtest)
    except InputError as e:
        sys.stderr.write("Input error: %s\n" % e)
        return 3
    rep = result["report"]
    md = result["markdown"]
    try:
        if opts.json_out:
            with open(opts.json_out, "w", encoding="utf-8") as f:
                json.dump(rep, f, indent=2, allow_nan=False)
                f.write("\n")
        if opts.out:
            with open(opts.out, "w", encoding="utf-8") as f:
                f.write(md if md.endswith("\n") else md + "\n")
    except OSError as e:
        sys.stderr.write("Input error: cannot write output: %s\n" % e)
        return 3
    if opts.quiet:
        _write_stdout(rep["verdict_line"] + "\n")
    elif not opts.out:
        _write_stdout(md if md.endswith("\n") else md + "\n")
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
