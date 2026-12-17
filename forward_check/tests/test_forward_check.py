"""Tests for forward_check.py (reconcile and the command line).

Everything is synthetic: a ground truth of ~40 trades on a 10-minute grid with
reversals, stops, targets and signal exits is generated inside the test's temp
dir, and from it (a) a TradingView-style list of trades (times in a zone at
UTC-5, minute precision, fills at the bar close), (b) a webhook JSON-lines log,
(c) a Binance-style fills CSV with designed slippage, partial fills, one order
not executed and one fill nobody decided, (d) a Bitget-style fills CSV with
"Open long / Close short" directions, (e) a chart export with the Guard rows.
The tool is exercised through its command line and its JSON output.

Run from the repository root:
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s forward_check/tests -v
"""

import contextlib
import csv
import itertools
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

try:
    import zoneinfo as _zoneinfo
except ImportError:                 # Python 3.8
    _zoneinfo = None
try:
    import openpyxl as _openpyxl
except ImportError:                 # not required: the XLSX test is skipped without it
    _openpyxl = None

HERE = os.path.dirname(os.path.abspath(__file__))
FWD_DIR = os.path.normpath(os.path.join(HERE, os.pardir))
TOOL = os.path.join(FWD_DIR, "forward_check.py")
EXPECTATION = os.path.join(FWD_DIR, "expectation.py")
TIMEOUT = 300

TF = 600                                                  # 10-minute candles
START_UTC = int(datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc).timestamp())
CHART_TZ = timezone(timedelta(hours=-5))                  # the chart's zone (UTC-5)
TICK = 0.1
EXIT_CYCLE = ("signal", "stop", "reverse", "target")
DEFAULT_SLIP = {"entry": 2, "reverse": 2, "stop": 3, "signal": 1, "target": 1}   # ticks, adverse

NEW_TRADES_HEADER = [
    "Trade #", "Type", "Date/Time", "Signal", "Price USDT",
    "Position size (qty)", "Position size (value)", "Net P&L USDT", "Net P&L %",
    "Run-up USDT", "Run-up %", "Drawdown USDT", "Drawdown %",
    "Cumulative P&L USDT", "Cumulative P&L %",
]
GUARD_LIVE = "Guard: calculated live (1 = yes)"
GUARD_RUNS = "Guard: calculations of this candle"
GUARD_ENTRY_BD = "Guard: entry price of the last trade opened this candle (fills at the signal close by design)"
GUARD_EXIT = "Guard: exit price of the last trade closed this candle"
GUARD_POS = "Guard: position size"
GUARD_EQUITY = "Guard: equity"

_file_counter = itertools.count()


# --------------------------------------------------------------------------
# formatting helpers
# --------------------------------------------------------------------------
def _q(x, dec=1):
    return float("%.*f" % (dec, x))


def wall_chart(t):
    """Minute-precision wall clock of the chart's zone (TradingView list of trades)."""
    return datetime.fromtimestamp(t, CHART_TZ).strftime("%Y-%m-%d %H:%M")


def iso_chart(t):
    return datetime.fromtimestamp(t, CHART_TZ).isoformat()          # 2026-12-01T00:00:00-05:00


def utc_iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_text(t, offset_h=0):
    tz = timezone(timedelta(hours=offset_h))
    return datetime.fromtimestamp(t, tz).strftime("%Y-%m-%d %H:%M:%S")


def num(x, dec=4, decimal_comma=False):
    s = "%.*f" % (dec, x)
    return s.replace(".", ",") if decimal_comma else s


# --------------------------------------------------------------------------
# synthetic market and ground truth
# --------------------------------------------------------------------------
def make_bars(n, seed=7, start_price=90000.0, dec=1, step=60.0):
    rng = random.Random(seed)
    bars = []
    prev = _q(start_price, dec)
    for i in range(n):
        o = prev
        c = _q(o + rng.gauss(0.0, step), dec)
        h = _q(max(o, c) + abs(rng.gauss(0.0, 0.4 * step)) + 0.1, dec)
        l = _q(min(o, c) - abs(rng.gauss(0.0, 0.4 * step)) - 0.1, dec)
        bars.append({"t": START_UTC + i * TF, "o": o, "h": h, "l": l, "c": c})
        prev = c
    return bars


def _set_close(bars, i, price):
    b = bars[i]
    b["c"] = price
    b["h"] = max(b["h"], price)
    b["l"] = min(b["l"], price)
    if i + 1 < len(bars):
        nb = bars[i + 1]
        nb["o"] = price
        nb["h"] = max(nb["h"], price)
        nb["l"] = min(nb["l"], price)


def ground_truth(n_trades=40, history=5, seed=7, qty=0.05, dec=1, bt_fee_pct=0.05, small_last=True):
    """Trades at bar closes (process_orders_on_close). Sides alternate; the exit
    kind cycles signal / stop / reverse / target; a 'reverse' exit shares its bar
    with the next trade's entry. The first `history` trades are before the live
    window. Returns a dict with bars, trades and the ORDER EVENTS (reversals
    merged, as TradingView and the broker emulator see them)."""
    total = n_trades + history
    bars = make_bars(40 + total * 9, seed=seed, dec=dec)
    trades = []
    i = 20
    for k in range(total):
        side = "long" if k % 2 == 0 else "short"
        kind = EXIT_CYCLE[k % 4]
        if k == total - 1 and kind == "reverse":
            kind = "signal"
        hold = 2 + (k * 3) % 5
        tr = {"num": k + 1, "side": side, "ei": i, "xi": i + hold, "qty": qty, "exit_kind": kind,
              "live": k >= history}
        trades.append(tr)
        i = tr["xi"] if kind == "reverse" else tr["xi"] + 1 + (k % 3)
    if small_last:
        last = trades[-1]
        d = 1 if last["side"] == "long" else -1
        _set_close(bars, last["xi"], _q(bars[last["ei"]]["c"] + d * 2 * TICK, dec))
    for tr in trades:
        tr["d"] = 1 if tr["side"] == "long" else -1
        tr["entry_id"] = "Long" if tr["d"] > 0 else "Short"
    for k, tr in enumerate(trades):
        d = tr["d"]
        tr["ep"] = bars[tr["ei"]]["c"]
        tr["xp"] = bars[tr["xi"]]["c"]
        tr["raw"] = d * (tr["xp"] - tr["ep"]) * qty
        tr["fee_b"] = bt_fee_pct / 100.0 * (tr["ep"] + tr["xp"]) * qty
        tr["profit"] = round(tr["raw"] - tr["fee_b"], 4)
        tr["exit_id"] = {"stop": "Long SL" if d > 0 else "Short SL", "signal": "Close L" if d > 0 else "Close S",
                         "target": "Long TP" if d > 0 else "Short TP",
                         "reverse": trades[k + 1]["entry_id"] if k + 1 < total else "Close"}[tr["exit_kind"]]
    events = []
    for k, tr in enumerate(trades):
        prev_rev = k > 0 and trades[k - 1]["exit_kind"] == "reverse"
        if not prev_rev:
            events.append({"kind": "entry", "side": "buy" if tr["d"] > 0 else "sell", "bar": tr["ei"],
                           "price": tr["ep"], "qty": qty, "exit_kind": None, "opens": k, "closes": None,
                           "live": tr["live"], "id": tr["entry_id"], "pos_after": tr["d"] * qty, "pos_before": 0.0})
        if tr["exit_kind"] == "reverse":
            nxt = trades[k + 1]
            events.append({"kind": "reverse", "side": "buy" if nxt["d"] > 0 else "sell", "bar": tr["xi"],
                           "price": tr["xp"], "qty": 2 * qty, "exit_kind": "reverse", "opens": k + 1, "closes": k,
                           "live": tr["live"], "id": nxt["entry_id"], "pos_after": nxt["d"] * qty,
                           "pos_before": tr["d"] * qty})
        else:
            events.append({"kind": "exit", "side": "sell" if tr["d"] > 0 else "buy", "bar": tr["xi"],
                           "price": tr["xp"], "qty": qty, "exit_kind": tr["exit_kind"], "opens": None, "closes": k,
                           "live": tr["live"], "id": tr["exit_id"], "pos_after": 0.0, "pos_before": tr["d"] * qty})
    live_events = [e for e in events if e["live"]]
    gt = {"bars": bars, "trades": trades, "events": events, "live_events": live_events, "qty": qty,
          "bt_fee_pct": bt_fee_pct, "history": history, "live_start_bar": trades[history]["ei"] - 1}
    # designed gaps: the last live exit is never executed; one manual fill nobody decided
    gt["not_executed"] = live_events[-1]
    manual_after = None
    for tr in trades[history:]:
        if tr["side"] == "long" and tr["exit_kind"] in ("signal", "stop", "target"):
            manual_after = tr
            break
    gt["manual_fill_time"] = bars[manual_after["xi"]]["t"] + TF + 200 if manual_after else None
    return gt


def bar_time(gt, e):
    return gt["bars"][e["bar"]]["t"]


def fired_time(gt, e):
    return bar_time(gt, e) + TF + 3


def slipped_price(e, slip_ticks):
    """Fill price after an adverse slip (buy higher, sell lower)."""
    k = slip_ticks[e["kind"] if e["kind"] != "exit" else e["exit_kind"]] if isinstance(slip_ticks, dict) else slip_ticks
    return _q(e["price"] + (k * TICK if e["side"] == "buy" else -k * TICK))


# --------------------------------------------------------------------------
# (a) the TradingView list of trades
# --------------------------------------------------------------------------
def write_backtest(path, gt, delimiter=",", decimal_comma=False, open_last=False):
    dc = decimal_comma
    rows = []
    cum = 0.0
    for tr in gt["trades"]:
        cum += tr["profit"]
        value = tr["ep"] * tr["qty"]
        pct = 100.0 * tr["profit"] / value
        entry = [tr["num"], "Entry " + tr["side"], wall_chart(gt["bars"][tr["ei"]]["t"]), tr["entry_id"],
                 num(tr["ep"], 1, dc), num(tr["qty"], 2, dc), num(value, 2, dc), num(tr["profit"], 4, dc),
                 num(pct, 2, dc), "0", "0", "0", "0", num(cum, 4, dc), "0"]
        if open_last and tr is gt["trades"][-1]:
            exit_ = [tr["num"], "Exit " + tr["side"], "", "Open", "", num(tr["qty"], 2, dc), num(value, 2, dc),
                     "", "", "0", "0", "0", "0", num(cum, 4, dc), "0"]
        else:
            exit_ = [tr["num"], "Exit " + tr["side"], wall_chart(gt["bars"][tr["xi"]]["t"]), tr["exit_id"],
                     num(tr["xp"], 1, dc), num(tr["qty"], 2, dc), num(value, 2, dc), num(tr["profit"], 4, dc),
                     num(pct, 2, dc), "0", "0", "0", "0", num(cum, 4, dc), "0"]
        rows += [entry, exit_]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=delimiter)
        w.writerow(NEW_TRADES_HEADER)
        w.writerows(rows)
    return path


# --------------------------------------------------------------------------
# (b) the webhook log
# --------------------------------------------------------------------------
def _pos_word(x):
    return "long" if x > 0 else "short" if x < 0 else "flat"


def alert_body(gt, e):
    return {"ticker": "BTCUSDT.P", "exchange": "BITGET", "interval": "10", "action": e["side"],
            "contracts": "%g" % e["qty"], "price": "%.1f" % e["price"], "id": e["id"], "comment": "",
            "position": _pos_word(e["pos_after"]), "position_size": "%g" % abs(e["pos_after"]),
            "prev_position": _pos_word(e["pos_before"]), "prev_position_size": "%g" % abs(e["pos_before"]),
            "bar_time": utc_iso(bar_time(gt, e)), "fired": utc_iso(fired_time(gt, e)), "close": "%.1f" % e["price"]}


def write_webhook(path, gt, drop=0, duplicate=True, raw_line=True, limit=None):
    """drop: leave out this many live events (spread over the log)."""
    evs = list(gt["live_events"])
    if limit:
        evs = evs[:limit]
    if drop:
        step = len(evs) / float(drop)
        drop_idx = set(int(round((j + 0.5) * step)) for j in range(drop))    # never the first or last
        evs = [e for j, e in enumerate(evs) if j not in drop_idx]
    lines = []
    for j, e in enumerate(evs):
        rec = {"received": utc_iso(fired_time(gt, e) + 1), "remote": "52.89.214.238", "body": alert_body(gt, e)}
        lines.append(json.dumps(rec))
        if duplicate and j == 1:
            rec2 = dict(rec)
            rec2["received"] = utc_iso(fired_time(gt, e) + 2)
            lines.append(json.dumps(rec2))
        if raw_line and j == 2:
            lines.append(json.dumps({"received": utc_iso(fired_time(gt, e) + 30), "remote": "1.2.3.4",
                                     "raw": "hello, not json"}))
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path, evs


# --------------------------------------------------------------------------
# (c) Binance-style fills, (d) Bitget-style fills
# --------------------------------------------------------------------------
def fills_truth(gt, slip=None, skip_not_executed=True, manual=True, partial=True,
                latencies=(3, 3, 2, 3, 5), fee_pct=0.05, extra_manual=0):
    """The exchange's fills as (time, side, price, qty, fee, realized) tuples,
    partial fills as separate rows. Realized profit excludes fees (Binance)."""
    slip = DEFAULT_SLIP if slip is None else slip
    rows = []
    entry_fill = {}            # trade index -> fill price of its entry
    partial_done = False
    for j, e in enumerate(gt["live_events"]):
        if skip_not_executed and e is gt["not_executed"]:
            continue
        t = fired_time(gt, e) + latencies[j % len(latencies)]
        price = slipped_price(e, slip)
        realized = 0.0
        if e["closes"] is not None:
            tr = gt["trades"][e["closes"]]
            ep = entry_fill.get(e["closes"], tr["ep"])
            realized = tr["d"] * (price - ep) * tr["qty"]
        if e["opens"] is not None:
            entry_fill[e["opens"]] = price
        if partial and not partial_done and e["kind"] == "entry":
            partial_done = True
            q1, q2 = _q(0.4 * e["qty"], 3), _q(0.6 * e["qty"], 3)
            p1, p2 = _q(price - 3 * TICK), _q(price + 2 * TICK)      # weighted mean = price
            rows.append((t, e, p1, q1, fee_pct / 100.0 * p1 * q1, 0.0))
            rows.append((t + 1, e, p2, q2, fee_pct / 100.0 * p2 * q2, 0.0))
            continue
        rows.append((t, e, price, e["qty"], fee_pct / 100.0 * price * e["qty"], realized))
    if manual and gt["manual_fill_time"]:
        mt = gt["manual_fill_time"]
        mp = _q(gt["bars"][(mt - START_UTC) // TF]["o"] + 5 * TICK)
        rows.append((mt, {"side": "buy", "kind": "manual"}, mp, 0.01, fee_pct / 100.0 * mp * 0.01, 0.0))
        for k in range(extra_manual):           # more trades nobody decided, 30 s apart
            side = "sell" if k % 2 == 0 else "buy"
            rows.append((mt + 30 * (k + 1), {"side": side, "kind": "manual"}, mp, 0.01,
                         fee_pct / 100.0 * mp * 0.01, 0.0))
    rows.sort(key=lambda r: r[0])
    return rows


def write_binance_fills(path, gt, **kw):
    rows = fills_truth(gt, **kw)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Date(UTC)", "Symbol", "Side", "Price", "Quantity", "Amount", "Fee", "Realized Profit"])
        for t, e, price, qty, fee, realized in rows:
            w.writerow([utc_text(t), "BTCUSDT", e["side"].upper(), "%.1f" % price, "%g" % qty,
                        "%.4f" % (price * qty), "%.8f" % fee, "%.8f" % realized])
    return path, rows


def write_bitget_fills(path, gt, offset_h=8, **kw):
    """Bitget-style: 'Open long' / 'Close long' / 'Open short' / 'Close short';
    a reversal is two rows one second apart; no realized P&L column; local time."""
    kw.setdefault("manual", False)
    kw.setdefault("skip_not_executed", False)
    rows = fills_truth(gt, **kw)
    out = []
    for t, e, price, qty, fee, realized in rows:
        if e["kind"] == "reverse":
            half = qty / 2.0
            close_dir = "Close short" if e["side"] == "buy" else "Close long"
            open_dir = "Open long" if e["side"] == "buy" else "Open short"
            out.append([utc_text(t, offset_h), "BTCUSDT", close_dir, "%.1f" % price, "%g" % half, "%.8f" % (fee / 2)])
            out.append([utc_text(t + 1, offset_h), "BTCUSDT", open_dir, "%.1f" % price, "%g" % half, "%.8f" % (fee / 2)])
        else:
            if e["kind"] == "entry":
                d = "Open long" if e["side"] == "buy" else "Open short"
            elif e["kind"] == "exit":
                d = "Close short" if e["side"] == "buy" else "Close long"
            else:
                d = "Open long"
            out.append([utc_text(t, offset_h), "BTCUSDT", d, "%.1f" % price, "%g" % qty, "%.8f" % fee])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Order time", "Futures", "Direction", "Filled price", "Filled", "Fee"])
        w.writerows(out)
    return path, rows


def write_mapped_fills(path, gt, **kw):
    """Odd headers that only --fills-map can resolve."""
    rows = fills_truth(gt, **kw)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ts", "dir", "px", "sz", "comm", "realized"])
        for t, e, price, qty, fee, realized in rows:
            w.writerow([str(int(t) * 1000), "B" if e["side"] == "buy" else "S", "%.1f" % price, "%g" % qty,
                        "%.8f" % fee, "%.8f" % realized])
    return path, rows


# --------------------------------------------------------------------------
# (e) the chart export with the Guard rows
# --------------------------------------------------------------------------
def write_guard_chart(path, gt, naive=False):
    """naive=True writes the chart's wall clock without a UTC offset (as some
    exports do): the tool then needs --backtest-tz or another live source."""
    bars = gt["bars"]
    n = len(bars)
    entries, exits = [None] * n, [None] * n
    pos = [0.0] * n
    for e in gt["events"]:
        if e["kind"] in ("entry", "reverse"):
            entries[e["bar"]] = e["price"]
        if e["kind"] in ("exit", "reverse"):
            exits[e["bar"]] = e["price"]
    for tr in gt["trades"]:
        for j in range(tr["ei"], tr["xi"]):
            pos[j] = tr["d"] * tr["qty"]
    equity = 10000.0
    eq = [equity] * n
    by_exit = {}
    for tr in gt["trades"]:
        by_exit[tr["xi"]] = by_exit.get(tr["xi"], 0.0) + tr["profit"]
    for j in range(n):
        equity += by_exit.get(j, 0.0)
        eq[j] = round(equity, 4)
    header = ["time", "open", "high", "low", "close", GUARD_LIVE, GUARD_RUNS, GUARD_ENTRY_BD, GUARD_EXIT,
              GUARD_POS, GUARD_EQUITY]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for j, b in enumerate(bars):
            w.writerow([wall_chart(b["t"]) if naive else iso_chart(b["t"]),
                        "%.1f" % b["o"], "%.1f" % b["h"], "%.1f" % b["l"], "%.1f" % b["c"],
                        "1" if j >= gt["live_start_bar"] else "0", "1",
                        "" if entries[j] is None else "%.1f" % entries[j],
                        "" if exits[j] is None else "%.1f" % exits[j],
                        "%g" % pos[j], "%.4f" % eq[j]])
    return path


@contextlib.contextmanager
def patched_globals(**kw):
    """Temporarily change the generator's module constants (TF, START_UTC, CHART_TZ)."""
    g = globals()
    old = dict((k, g[k]) for k in kw)
    g.update(kw)
    try:
        yield
    finally:
        g.update(old)


def rewrite_webhook(path, fn):
    """Apply fn(record dict) -> record dict | None to every JSON line (None drops it)."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            try:
                rec = json.loads(s)
            except ValueError:
                out.append(s)
                continue
            rec = fn(rec)
            if rec is not None:
                out.append(json.dumps(rec))
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return path


def set_interval(path, text):
    def fn(rec):
        if isinstance(rec.get("body"), dict):
            rec["body"]["interval"] = text
        return rec
    return rewrite_webhook(path, fn)


BINANCE_HEADER = ["Date(UTC)", "Symbol", "Side", "Price", "Quantity", "Amount", "Fee", "Realized Profit"]


def _binance_row(t, side, price, qty, fee, realized, symbol="BTCUSDT"):
    return [utc_text(t), symbol, side.upper(), "%.1f" % price, "%g" % qty, "%.4f" % (price * qty),
            "%.8f" % fee, "%.8f" % realized]


# --------------------------------------------------------------------------
# two scenarios from the adversarial review: pyramided trades exited by ONE
# order, and a stop exit plus a new opposite entry on one bar at two prices
# --------------------------------------------------------------------------
def _tv_rows(num, side, et, ep, xt, xp, entry_id, exit_id, qty, prof, cum):
    val = "%.2f" % (ep * qty)
    return [[num, "Entry " + side, wall_chart(et), entry_id, "%.1f" % ep, "%g" % qty, val, "%.4f" % prof,
             "0", "0", "0", "0", "0", "%.4f" % cum, "0"],
            [num, "Exit " + side, wall_chart(xt), exit_id, "%.1f" % xp, "%g" % qty, val, "%.4f" % prof,
             "0", "0", "0", "0", "0", "%.4f" % cum, "0"]]


def _alert(bar_t, action, contracts, price, id_, prev, pos, prev_size, size, fired_delay=3):
    return {"received": utc_iso(bar_t + TF + fired_delay + 1), "remote": "52.89.214.238",
            "body": {"ticker": "BTCUSDT.P", "exchange": "BITGET", "interval": "10", "action": action,
                     "contracts": contracts, "price": "%.1f" % price, "id": id_, "comment": "",
                     "position": pos, "position_size": size, "prev_position": prev, "prev_position_size": prev_size,
                     "bar_time": utc_iso(bar_t), "fired": utc_iso(bar_t + TF + fired_delay), "close": "%.1f" % price}}


def write_pyramiding_fixture(d, cycles=12, fee=0.0005):
    """Two long entries (pyramiding 2) closed together by one close_all order on
    one bar: the list of trades has two exit rows, TradingView sends ONE alert
    (contracts 2) and the exchange fills ONE order (qty 2). Returns
    (backtest, webhook, fills) paths. Backtest net per the list of trades."""
    rows, alerts, fills = [], [], []
    num, cum, price = 0, 0.0, 90000.0
    for cyc in range(cycles):
        base = START_UTC + cyc * 30 * TF
        e1, e2, x = base + 2 * TF, base + 5 * TF, base + 12 * TF
        p1, p2, px = price + 10 * cyc, price + 10 * cyc + 3.0, price + 10 * cyc + 20.0
        for e, pe in ((e1, p1), (e2, p2)):
            num += 1
            prof = round((px - pe) - fee * (pe + px), 4)
            cum += prof
            rows += _tv_rows(num, "long", e, pe, x, px, "Long", "Close", 1.0, prof, cum)
        alerts.append(_alert(e1, "buy", "1", p1, "Long", "flat", "long", "0", "1"))
        alerts.append(_alert(e2, "buy", "1", p2, "Long", "long", "long", "1", "2"))
        alerts.append(_alert(x, "sell", "2", px, "Close", "long", "flat", "2", "0"))
        fills.append((e1 + TF + 6, "BUY", p1 + 0.2, 1.0, 0.0))
        fills.append((e2 + TF + 6, "BUY", p2 + 0.2, 1.0, 0.0))
        fills.append((x + TF + 6, "SELL", px - 0.3, 2.0, (px - 0.3) * 2 - (p1 + 0.2) - (p2 + 0.2)))
    return _write_scenario(d, rows, alerts, fills, fee)


def write_stop_plus_entry_fixture(d, cycles=12, fee=0.0005):
    """Trade A (long) is stopped out intrabar at the stop price and trade B
    (short) is entered at the same bar's close at another price: two orders,
    two alerts, two fills, NOT a TradingView reversal."""
    rows, alerts, fills = [], [], []
    num, cum = 0, 0.0
    for cyc in range(cycles):
        base = START_UTC + cyc * 30 * TF
        e1, x1, x2 = base + 2 * TF, base + 8 * TF, base + 14 * TF
        pe1 = 90000.0 + 10 * cyc
        psl, pe2, px2 = pe1 - 50.0, pe1 - 30.0, pe1 - 50.0
        num += 1
        profA = round((psl - pe1) - fee * (pe1 + psl), 4)
        cum += profA
        rows += _tv_rows(num, "long", e1, pe1, x1, psl, "Long", "Long SL", 1.0, profA, cum)
        num += 1
        profB = round((pe2 - px2) - fee * (pe2 + px2), 4)
        cum += profB
        rows += _tv_rows(num, "short", x1, pe2, x2, px2, "Short", "Close S", 1.0, profB, cum)
        alerts.append(_alert(e1, "buy", "1", pe1, "Long", "flat", "long", "0", "1"))
        alerts.append(_alert(x1, "sell", "1", psl, "Long SL", "long", "flat", "1", "0"))
        alerts.append(_alert(x1, "sell", "1", pe2, "Short", "flat", "short", "0", "1"))
        alerts.append(_alert(x2, "buy", "1", px2, "Close S", "short", "flat", "1", "0"))
        fills.append((e1 + TF + 6, "BUY", pe1 + 0.2, 1.0, 0.0))
        fills.append((x1 + TF + 6, "SELL", psl - 0.3, 1.0, (psl - 0.3) - (pe1 + 0.2)))
        fills.append((x1 + TF + 8, "SELL", pe2 - 0.2, 1.0, 0.0))
        fills.append((x2 + TF + 6, "BUY", px2 + 0.1, 1.0, (pe2 - 0.2) - (px2 + 0.1)))
    return _write_scenario(d, rows, alerts, fills, fee)


def _write_scenario(d, rows, alerts, fills, fee):
    bt = os.path.join(d, "trades.csv")
    with open(bt, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(NEW_TRADES_HEADER)
        w.writerows(rows)
    wh = os.path.join(d, "tv.jsonl")
    with open(wh, "w", newline="", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(a) for a in alerts) + "\n")
    fl = os.path.join(d, "fills.csv")
    with open(fl, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(BINANCE_HEADER)
        for t, s, p, q, r in fills:
            w.writerow(_binance_row(t, s, p, q, fee * p * q, r))
    return bt, wh, fl


# --------------------------------------------------------------------------
# base test case
# --------------------------------------------------------------------------
def _reject_constant(name):
    raise ValueError("non-finite number in JSON: %s" % name)


class ForwardCheckTestCase(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.assertTrue(os.path.isfile(TOOL), "tool not found at %s" % TOOL)
        self.tmp = tempfile.mkdtemp(prefix="forward_check_test_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def path(self, name):
        return os.path.join(self.tmp, name)

    def fixtures(self, gt=None, fills_kw=None, webhook_kw=None, backtest_kw=None):
        gt = gt or ground_truth()
        fx = {"gt": gt}
        fx["backtest"] = write_backtest(self.path("trades.csv"), gt, **(backtest_kw or {}))
        fx["webhook"], fx["l_events"] = write_webhook(self.path("tv.jsonl"), gt, **(webhook_kw or {}))
        fx["fills"], fx["f_rows"] = write_binance_fills(self.path("fills.csv"), gt, **(fills_kw or {}))
        return fx

    def run_cli(self, args, quiet=True, json_out=True):
        args = list(args)
        jpath = None
        if json_out:
            jpath = self.path("out_%d.json" % next(_file_counter))
            args += ["--json", jpath]
        if quiet:
            args.append("--quiet")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable, "-I", "-B", TOOL] + args, cwd=self.tmp, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True, timeout=TIMEOUT, env=env)
        return proc, jpath

    def reconcile(self, fx, extra=(), live="webhook", fills=True, quiet=True):
        args = ["reconcile", "--backtest", fx["backtest"]]
        if live == "webhook":
            args += ["--live-log", fx["webhook"]]
        elif live == "chart":
            args += ["--chart", fx["chart"]]
        if fills:
            args += ["--fills", fx["fills"]]
        args += ["--backtest-fee-pct", "0.05"] + list(extra)
        proc, jpath = self.run_cli(args, quiet=quiet)
        self.assertIn(proc.returncode, (0, 1, 2), "unexpected exit %s\nstdout:\n%s\nstderr:\n%s"
                      % (proc.returncode, proc.stdout[-2000:], proc.stderr[-3000:]))
        with open(jpath, encoding="utf-8") as f:
            report = json.loads(f.read(), parse_constant=_reject_constant)
        self.check_schema(report, proc.returncode)
        return report, proc

    def run_input_error(self, args):
        proc, _ = self.run_cli(args)
        self.assertEqual(proc.returncode, 3, "expected exit 3, got %s\nstdout:\n%s\nstderr:\n%s"
                         % (proc.returncode, proc.stdout[-2000:], proc.stderr[-2000:]))
        self.assertIn("Input error:", proc.stderr)
        return proc

    def check_schema(self, report, returncode):
        for key in ("tool", "version", "verdict", "exit_code", "inputs", "window", "findings", "orders",
                    "pnl", "not_checked", "next"):
            self.assertIn(key, report)
        self.assertEqual(report["tool"], "forward_check reconcile")
        self.assertEqual(report["version"], "1.0")
        self.assertEqual(report["exit_code"], returncode)
        self.assertIsInstance(report["findings"], list)
        for f in report["findings"]:
            for key in ("id", "severity", "summary", "evidence"):
                self.assertIn(key, f)
            self.assertRegex(f["id"], r"^FWD_[A-Z_]+$")
            self.assertIn(f["severity"], ("FAIL", "WARN", "INFO"))
            self.assertIsInstance(f["evidence"], dict)
        self.assertTrue(3 <= len(report["next"]) <= 6, report["next"])
        self.assertTrue(report["not_checked"])

    def finding(self, report, fid, sev=None):
        hits = [f for f in report["findings"] if f["id"] == fid]
        self.assertEqual(len(hits), 1, "expected one %s finding, found %d" % (fid, len(hits)))
        if sev is not None:
            self.assertEqual(hits[0]["severity"], sev, "%s: %s" % (fid, json.dumps(hits[0]["evidence"])[:800]))
        return hits[0]

    def assertNoFinding(self, report, fid):
        self.assertEqual([f for f in report["findings"] if f["id"] == fid], [])


# --------------------------------------------------------------------------
# the reconciliation
# --------------------------------------------------------------------------
class TestReconcileTracks(ForwardCheckTestCase):

    def test_tracks_verdict_exit_0_and_designed_gaps(self):
        fx = self.fixtures()
        gt = fx["gt"]
        n_live = len(gt["live_events"])
        report, proc = self.reconcile(fx)
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertEqual(proc.returncode, 0)
        off = self.finding(report, "FWD_TIME_OFFSET", "INFO")["evidence"]
        self.assertEqual(off["offset"], "UTC-05:00")
        self.assertEqual(off["matches"], n_live)
        self.assertLess(off["runner_up"]["matches"], n_live)
        dec = self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]
        self.assertEqual(dec["backtest_orders"], n_live)
        self.assertEqual(dec["matched"], n_live)
        self.assertEqual(dec["live_only"], 0)
        self.assertEqual(dec["match_rate_of_backtest"], 1)
        ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
        self.assertEqual(ex["decisions"], n_live)
        self.assertEqual(ex["executed"], n_live - 1)
        self.assertEqual(len(ex["not_executed_list"]), 1)
        ne_time = utc_text(fired_time(gt, gt["not_executed"]))
        self.assertIn(ne_time, ex["not_executed_list"][0])
        self.assertIn("exit sell", ex["not_executed_list"][0])
        un = self.finding(report, "FWD_UNEXPLAINED_FILLS", "WARN")["evidence"]
        self.assertEqual(un["unexplained"], 1)
        self.assertIn(utc_text(gt["manual_fill_time"]), un["unexplained_list"][0])
        self.assertIn("qty 0.01", un["unexplained_list"][0])
        lat = self.finding(report, "FWD_LATENCY", "INFO")["evidence"]
        self.assertEqual(lat["median_s"], 3)
        self.assertEqual(lat["max_s"], 5)
        sample = self.finding(report, "FWD_SAMPLE", "INFO")["evidence"]
        self.assertEqual(sample["matched_orders"], n_live - 1)
        self.assertGreaterEqual(sample["matched_orders"], 20)

    def test_slippage_medians_per_class_as_designed(self):
        fx = self.fixtures()
        report, _ = self.reconcile(fx)
        sl = self.finding(report, "FWD_SLIPPAGE", "INFO")["evidence"]
        self.assertAlmostEqual(sl["overall_ticks"]["median"], 2.0, places=5)
        kinds = sl["by_order_kind_ticks"]
        self.assertAlmostEqual(kinds["entry"]["median"], 2.0, places=5)
        self.assertAlmostEqual(kinds["reverse"]["median"], 2.0, places=5)
        exits = sl["exits_by_kind_ticks"]
        self.assertAlmostEqual(exits["stop"]["median"], 3.0, places=5)
        self.assertAlmostEqual(exits["signal"]["median"], 1.0, places=5)
        self.assertAlmostEqual(exits["target"]["median"], 1.0, places=5)
        self.assertAlmostEqual(exits["stop"]["worst"], 3.0, places=5)
        self.assertEqual(exits["stop"]["share_worse_than_budget"], 1)
        self.assertEqual(sl["overall_ticks"]["count"], len(fx["gt"]["live_events"]) - 1)
        self.assertGreater(sl["overall_bps"]["median"], 0)
        # the partial fill was grouped: one order, weighted price = designed price
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]
        self.assertEqual(inputs["fills"]["partial_fill_groups"], 1)
        self.assertEqual(inputs["fills"]["orders"], inputs["fills"]["fills"] - 1)
        self.assertEqual(inputs["live_log"]["skipped"]["alerts whose text was not JSON (raw)"], 1)
        self.assertEqual(sum(v for k, v in inputs["live_log"]["skipped"].items() if "duplicate" in k), 1)
        self.assertEqual(inputs["fill_mode"]["mode"], "close")
        self.assertEqual(inputs["tf"]["seconds"], TF)
        self.assertEqual(inputs["tick"]["value"], TICK)

    def test_pnl_rows_sum_to_gap(self):
        fx = self.fixtures()
        gt = fx["gt"]
        report, _ = self.reconcile(fx)
        pnl = self.finding(report, "FWD_PNL", "INFO")["evidence"]
        rows = pnl["rows"]
        total = sum(v for v in rows.values() if v is not None)
        self.assertAlmostEqual(total, pnl["gap_fills_minus_backtest"], places=6)
        self.assertAlmostEqual(pnl["gap_fills_minus_backtest"], pnl["fills_realized_net"] - pnl["backtest_net"], places=6)
        live_profit = sum(tr["profit"] for tr in gt["trades"] if tr["live"])
        self.assertAlmostEqual(pnl["backtest_net"], live_profit, places=4)
        self.assertEqual(pnl["backtest_closed_trades"], sum(1 for tr in gt["trades"] if tr["live"]))
        designed_realized = sum(r[5] for r in fx["f_rows"])
        self.assertAlmostEqual(pnl["fills_realized_gross"], designed_realized, places=4)
        self.assertIn("realized P&L column", pnl["fills_source"])
        # the last live exit was not executed: that trade was entered live and is
        # still open, so it sits in its own row, not in "not executed"
        last = gt["trades"][-1]
        self.assertEqual(pnl["not_executed_trades"], [])
        self.assertEqual(rows["not_executed"], 0)
        self.assertEqual([t["trade"] for t in pnl["open_live_trades"]], [str(last["num"])])
        entry_commission = 0.0005 * last["ep"] * last["qty"]
        entry_slip = DEFAULT_SLIP["entry"] * TICK * last["qty"]
        self.assertAlmostEqual(rows["open_live"], -last["profit"] - entry_commission + entry_slip, places=4)
        # with every cause measured the residual is only the export's rounding of
        # the backtest profits (4 decimals); it was -2.27 before the open-live row
        self.assertLess(abs(rows["residual"]), 0.001)
        self.assertLess(rows["slippage"], 0)
        self.assertEqual(report["pnl"]["rows"], rows)
        fees = self.finding(report, "FWD_FEES", "INFO")["evidence"]
        self.assertAlmostEqual(fees["fee_rate_pct_per_side"], 0.05, places=4)
        self.assertAlmostEqual(fees["comparison"]["paid_over_assumed"], 1.0, places=2)

    def test_orders_table_one_row_per_backtest_order(self):
        fx = self.fixtures()
        n_live = len(fx["gt"]["live_events"])
        report, _ = self.reconcile(fx)
        orders = report["orders"]
        self.assertEqual(len(orders), n_live)
        statuses = [o["status"] for o in orders]
        self.assertEqual(statuses.count("executed"), n_live - 1)
        self.assertEqual(statuses.count("decided live, not executed"), 1)
        self.assertEqual(orders[-1]["status"], "decided live, not executed")
        kinds = [o["kind"] for o in orders]
        self.assertIn("reverse", kinds)
        self.assertEqual(sum(1 for o in orders if o["slippage_reference"] == "L"), n_live - 1)
        for o in orders[:-1]:
            self.assertIsNotNone(o["fill_price"])
            self.assertIsNotNone(o["latency_s"])
        self.assertEqual(report["window"]["events"], {"B": n_live, "L": n_live, "F": n_live})


class TestReconcileDiverges(ForwardCheckTestCase):

    def test_execution_divergence_with_8_ticks_slippage(self):
        fx = self.fixtures(fills_kw={"slip": 8})
        report, proc = self.reconcile(fx)
        self.assertTrue(report["verdict"].startswith("DIVERGES: execution"), report["verdict"])
        self.assertEqual(proc.returncode, 2)
        sl = self.finding(report, "FWD_SLIPPAGE", "FAIL")["evidence"]
        self.assertAlmostEqual(sl["overall_ticks"]["median"], 8.0, places=5)
        self.finding(report, "FWD_DECISIONS", "INFO")

    def test_early_with_10_trades(self):
        gt = ground_truth(n_trades=10, history=0)
        fx = self.fixtures(gt=gt)
        report, proc = self.reconcile(fx)
        self.assertTrue(report["verdict"].startswith("EARLY:"), report["verdict"])
        self.assertEqual(proc.returncode, 1)
        sample = self.finding(report, "FWD_SAMPLE", "INFO")["evidence"]
        self.assertLess(sample["matched_orders"], 20)
        self.assertEqual(sample["more_needed"], 20 - sample["matched_orders"])
        self.assertTrue(any("20" in x for x in report["next"]))

    def test_decision_divergence_when_the_live_log_misses_30_percent(self):
        gt = ground_truth()
        n = len(gt["live_events"])
        drop = int(0.3 * n) + 1
        fx = self.fixtures(gt=gt, webhook_kw={"drop": drop})
        report, proc = self.reconcile(fx)
        self.assertTrue(report["verdict"].startswith("DIVERGES: decisions"), report["verdict"])
        self.assertEqual(proc.returncode, 2)
        dec = self.finding(report, "FWD_DECISIONS", "FAIL")["evidence"]
        self.assertEqual(dec["matched"], n - drop)
        self.assertEqual(dec["backtest_only"], drop)
        self.assertLess(dec["match_rate_of_backtest"], 0.7)
        self.assertEqual(len(dec["backtest_orders_without_live_decision"]), min(drop, 20))
        # the fills of the dropped decisions still match the backtest directly: not unexplained
        ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
        self.assertEqual(ex["fills_matched_to_backtest_only"], drop)
        self.assertEqual(self.finding(report, "FWD_UNEXPLAINED_FILLS")["evidence"]["unexplained"], 1)
        self.assertTrue(any("lookahead_check" in x for x in report["next"]))

    def test_many_unexplained_fills_fail(self):
        fx = self.fixtures(fills_kw={"extra_manual": 12})
        report, proc = self.reconcile(fx)
        self.assertIn("fills no decision explains", report["verdict"])
        self.assertTrue(report["verdict"].startswith("DIVERGES:"))
        self.assertEqual(proc.returncode, 2)
        un = self.finding(report, "FWD_UNEXPLAINED_FILLS", "FAIL")["evidence"]
        self.assertEqual(un["unexplained"], 13)
        self.assertEqual(len(report["orders_unmatched"]["fills_only"]), 13)


class TestReconcileSources(ForwardCheckTestCase):

    def test_bitget_directions_reversals_and_fills_tz(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"], rows = write_bitget_fills(self.path("bitget.csv"), gt, offset_h=8)
        n_live = len(gt["live_events"])
        report, proc = self.reconcile(fx, extra=["--fills-tz", "+08:00"])
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]["fills"]
        self.assertEqual(inputs["columns"]["side"], "Direction")
        self.assertEqual(inputs["columns"]["price"], "Filled price")
        self.assertEqual(inputs["columns"]["qty"], "Filled")
        self.assertNotIn("pnl", inputs["columns"])
        self.assertEqual(inputs["orders"], n_live)            # reversal rows merged into one order
        ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
        self.assertEqual(ex["executed"], n_live)
        self.assertEqual(self.finding(report, "FWD_UNEXPLAINED_FILLS", "INFO")["evidence"]["unexplained"], 0)
        pnl = self.finding(report, "FWD_PNL")["evidence"]
        self.assertIn("position accounting", pnl["fills_source"])
        self.assertAlmostEqual(pnl["fills_realized_gross"], sum(r[5] for r in rows), places=4)
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertEqual(proc.returncode, 0)

    def test_guard_chart_as_the_live_source(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["chart"] = write_guard_chart(self.path("chart.csv"), gt)
        n_live = len(gt["live_events"])
        report, proc = self.reconcile(fx, live="chart")
        self.assertEqual(report["verdict"], "TRACKS")
        off = self.finding(report, "FWD_TIME_OFFSET")["evidence"]
        self.assertEqual(off["offset"], "UTC-05:00")
        dec = self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]
        self.assertEqual(dec["matched"], n_live)
        self.assertEqual(dec["live_only"], 0)
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]
        self.assertTrue(inputs["chart"]["close_by_design"])
        self.assertIn("Guard", inputs["fill_mode"]["source"])
        self.assertEqual(inputs["fill_mode"]["mode"], "close")
        self.assertNoFinding(report, "FWD_LATENCY")
        self.assertTrue(any(x.startswith("Latency") for x in report["not_checked"]))
        ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
        self.assertEqual(ex["executed"], n_live - 1)
        sl = self.finding(report, "FWD_SLIPPAGE", "INFO")["evidence"]
        self.assertAlmostEqual(sl["exits_by_kind_ticks"]["stop"]["median"], 3.0, places=5)

    def test_fills_map_override(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"], _rows = write_mapped_fills(self.path("odd.csv"), gt)
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--live-log", fx["webhook"],
                                     "--fills", fx["fills"]])
        self.assertIn("--fills-map", proc.stderr)
        report, _ = self.reconcile(fx, extra=["--fills-map", "time=ts,side=dir,price=px,qty=sz,fee=comm,pnl=realized"])
        cols = self.finding(report, "FWD_INPUTS")["evidence"]["fills"]["columns"]
        self.assertEqual(cols, {"time": "ts", "side": "dir", "price": "px", "qty": "sz", "fee": "comm", "pnl": "realized"})
        self.assertEqual(self.finding(report, "FWD_EXECUTION")["evidence"]["executed"], len(gt["live_events"]) - 1)
        self.assertEqual(self.finding(report, "FWD_LATENCY")["evidence"]["median_s"], 3)
        self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"],
                              "--fills-map", "time=nosuch"])
        self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"],
                              "--fills-map", "colour=px"])

    def test_semicolon_decimal_comma_backtest(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt, backtest_kw={"delimiter": ";", "decimal_comma": True})
        report, _ = self.reconcile(fx)
        self.assertEqual(report["verdict"], "TRACKS")
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]["backtest"]
        self.assertTrue(inputs["decimal_comma"])
        self.assertEqual(self.finding(report, "FWD_DECISIONS")["evidence"]["matched"], len(gt["live_events"]))
        pnl = self.finding(report, "FWD_PNL")["evidence"]
        self.assertAlmostEqual(pnl["backtest_net"], sum(tr["profit"] for tr in gt["trades"] if tr["live"]), places=4)

    def test_missing_live_source_is_not_measured(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        report, proc = self.reconcile(fx, live=None)
        self.assertNoFinding(report, "FWD_DECISIONS")
        self.assertNoFinding(report, "FWD_LATENCY")
        self.assertTrue(any(x.startswith("Decision fidelity") and "not measured" in x for x in report["not_checked"]))
        ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
        self.assertIn("backtest orders (B)", ex["basis"])
        self.assertEqual(ex["executed"], len(gt["live_events"]) - 1)
        self.assertEqual(self.finding(report, "FWD_TIME_OFFSET")["evidence"]["anchor_view"], "fills")
        self.assertEqual(self.finding(report, "FWD_TIME_OFFSET")["evidence"]["offset"], "UTC-05:00")
        sl = self.finding(report, "FWD_SLIPPAGE")["evidence"]
        self.assertIn("backtest price (B) for %d" % (len(gt["live_events"]) - 1), sl["reference"])
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertEqual(proc.returncode, 0)
        self.assertTrue(any("--live-log" in x for x in report["not_checked"]))

    def test_missing_fills_reconciles_decisions_only(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        report, proc = self.reconcile(fx, fills=False)
        self.finding(report, "FWD_DECISIONS", "INFO")
        for fid in ("FWD_EXECUTION", "FWD_SLIPPAGE", "FWD_FEES", "FWD_PNL", "FWD_LATENCY", "FWD_UNEXPLAINED_FILLS"):
            self.assertNoFinding(report, fid)
        self.assertTrue(any("--fills" in x for x in report["not_checked"]))
        self.assertEqual(report["pnl"], {})
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertEqual(proc.returncode, 0)

    def test_backtest_tz_given_as_iana_and_offset(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        for tz in ("America/New_York", "-05:00", "UTC-5"):
            report, _ = self.reconcile(fx, extra=["--backtest-tz", tz])
            off = self.finding(report, "FWD_TIME_OFFSET")["evidence"]
            self.assertIn("given", off["source"])
            self.assertEqual(self.finding(report, "FWD_DECISIONS")["evidence"]["matched"], len(gt["live_events"]))
        report, _ = self.reconcile(fx, extra=["--backtest-tz", "+01:00"])
        self.assertTrue(report["verdict"].startswith("DIVERGES"), report["verdict"])

    def test_window_flag_and_open_trade_at_the_end(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt, backtest_kw={"open_last": True})
        mid = gt["bars"][gt["trades"][gt["history"] + 20]["ei"]]["t"]
        start = utc_text(gt["bars"][gt["live_start_bar"]]["t"])[:16]
        end = utc_text(mid)[:16]
        report, _ = self.reconcile(fx, extra=["--window", start, end])
        win = self.finding(report, "FWD_WINDOW")["evidence"]
        self.assertEqual(win["source"], "given with --window")
        self.assertLess(win["events"]["B"], len(gt["live_events"]))
        self.assertGreater(win["events"]["B"], 10)
        self.assertEqual(win["events"]["B"], win["events"]["L"])
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]["backtest"]
        self.assertEqual(inputs["closed_trades"], len(gt["trades"]) - 1)
        self.assertEqual(self.finding(report, "FWD_DECISIONS")["evidence"]["live_only"], 0)


class TestReconcileErrors(ForwardCheckTestCase):

    def test_bad_inputs_exit_3(self):
        fx = self.fixtures()
        proc = self.run_input_error(["reconcile", "--backtest", self.path("missing.csv"), "--fills", fx["fills"]])
        self.assertIn("not found", proc.stderr)
        garbage = self.path("garbage.csv")
        with open(garbage, "w", encoding="utf-8") as f:
            f.write("a,b,c\n1,2,3\n")
        self.run_input_error(["reconcile", "--backtest", garbage, "--fills", fx["fills"]])
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"]])
        self.assertIn("--fills", proc.stderr)
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"],
                                     "--window", "2026-12-05 00:00", "2026-12-01 00:00"])
        self.assertIn("--window", proc.stderr)
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"],
                                     "--window", "2027-06-01 00:00", "2027-06-02 00:00", "--backtest-tz", "-05:00"])
        self.assertIn("window", proc.stderr)
        self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"], "--backtest-tz", "Mars/Olympus"])
        empty = self.path("empty.csv")
        open(empty, "w").close()
        self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", empty])
        proc, _ = self.run_cli(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"], "--tf", "-3"],
                               json_out=False)
        self.assertEqual(proc.returncode, 3)

    def test_offset_scan_needs_three_matches(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt, webhook_kw={"limit": 2, "duplicate": False, "raw_line": False})
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--live-log", fx["webhook"]])
        self.assertIn("--backtest-tz", proc.stderr)
        report, _ = self.reconcile(fx, fills=False, extra=["--backtest-tz", "-05:00"])
        self.assertTrue(report["verdict"].startswith("EARLY"))

    def test_no_or_unknown_subcommand(self):
        proc, _ = self.run_cli([], json_out=False, quiet=False)
        self.assertEqual(proc.returncode, 3)
        self.assertIn("Input error:", proc.stderr)
        proc, _ = self.run_cli(["frobnicate"], json_out=False, quiet=False)
        self.assertEqual(proc.returncode, 3)
        proc, _ = self.run_cli(["--help"], json_out=False, quiet=False)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("reconcile", proc.stdout)
        self.assertIn("expect", proc.stdout)


# --------------------------------------------------------------------------
# command line: outputs, quiet, expect dispatch, --full-backtest
# --------------------------------------------------------------------------
class TestCli(ForwardCheckTestCase):

    def test_json_out_markdown_and_quiet(self):
        fx = self.fixtures()
        md_path = self.path("report.md")
        args = ["reconcile", "--backtest", fx["backtest"], "--live-log", fx["webhook"], "--fills", fx["fills"],
                "--backtest-fee-pct", "0.05", "--out", md_path]
        proc, jpath = self.run_cli(args, quiet=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with open(jpath, encoding="utf-8") as f:
            report = json.loads(f.read(), parse_constant=_reject_constant)
        self.assertEqual(proc.stdout.strip().splitlines(), [report["verdict"]])
        with open(md_path, encoding="utf-8") as f:
            md = f.read()
        self.assertTrue(md.startswith("# Forward-test reconciliation - %s" % report["verdict"]))
        for head in ("## Findings", "## Orders", "## P&L over the window", "## Not checked", "## What to do next"):
            self.assertIn(head, md)
        self.assertIn("| `FWD_SLIPPAGE` |", md)
        self.assertIn("| bar open (UTC) |", md)
        self.assertNotIn("NaN", md)
        # without --out and --quiet the markdown goes to stdout
        proc2, _ = self.run_cli(args[:-2], quiet=False, json_out=False)
        self.assertEqual(proc2.returncode, 0)
        self.assertTrue(proc2.stdout.startswith("# Forward-test reconciliation - "))
        self.assertIn("## What to do next", proc2.stdout)

    def test_every_time_in_json_is_utc_iso(self):
        fx = self.fixtures()
        report, _ = self.reconcile(fx)
        self.assertRegex(report["window"]["start_utc"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        for o in report["orders"]:
            self.assertRegex(o["bar_open_utc"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        first = report["orders"][0]
        self.assertEqual(first["bar_open_utc"], utc_iso(bar_time(fx["gt"], fx["gt"]["live_events"][0])))

    @unittest.skipUnless(os.path.isfile(EXPECTATION), "forward_check/expectation.py not present yet")
    def test_expect_dispatches_to_expectation(self):
        fx = self.fixtures()
        proc, jpath = self.run_cli(["expect", "--backtest", fx["backtest"], "--resamples", "300", "--seed", "1"])
        self.assertIn(proc.returncode, (0, 1, 2), proc.stderr)
        with open(jpath, encoding="utf-8") as f:
            report = json.loads(f.read(), parse_constant=_reject_constant)
        self.assertEqual(report["tool"], "forward_check expect")
        self.assertEqual(proc.stdout.strip().count("\n"), 0)       # --quiet: one line
        proc2, _ = self.run_cli(["expect", "--backtest", self.path("missing.csv")], json_out=False)
        self.assertEqual(proc2.returncode, 3)
        self.assertIn("Input error:", proc2.stderr)

    @unittest.skipUnless(os.path.isfile(EXPECTATION), "forward_check/expectation.py not present yet")
    def test_full_backtest_appends_the_reestimate(self):
        fx = self.fixtures()
        md_path = self.path("full.md")
        report, proc = self.reconcile(fx, extra=["--full-backtest", fx["backtest"], "--out", md_path])
        self.assertIn("reestimate", report)
        self.assertEqual(report["reestimate"]["tool"], "forward_check expect")
        self.assertIn("verdict", report["reestimate"])
        with open(md_path, encoding="utf-8") as f:
            md = f.read()
        self.assertIn("## Re-estimate with the measured costs", md)
        self.assertIn("--slippage-ticks 2", md)
        self.assertEqual(report["verdict"], "TRACKS")       # the re-estimate does not change the verdict


# --------------------------------------------------------------------------
# regressions from the adversarial review (items 1-16)
# --------------------------------------------------------------------------
class TestReviewRegressions(ForwardCheckTestCase):

    # item 1: offset auto-detection on charts of 30 minutes and more ------------------
    def test_hourly_and_4h_charts_offset_found_by_the_grid_rule(self):
        for tf_min in (60, 240):
            with patched_globals(TF=tf_min * 60):
                gt = ground_truth()
                fx = self.fixtures(gt=gt)
                set_interval(fx["webhook"], str(tf_min))
                report, proc = self.reconcile(fx)
                self.assertEqual(report["verdict"], "TRACKS", (tf_min, report["verdict"]))
                off = self.finding(report, "FWD_TIME_OFFSET", "INFO")["evidence"]
                self.assertEqual(off["offset"], "UTC-05:00")
                self.assertEqual(off["matches"], len(gt["live_events"]))
                self.assertIn("UTC-05:30", off["tie"]["tied_offsets"])
                self.assertIn("bar grid", off["tie"]["broken_by"])
                self.assertEqual(self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]["matched"],
                                 len(gt["live_events"]))

    def test_30m_chart_fills_only_prefers_the_whole_hour(self):
        with patched_globals(TF=1800):
            gt = ground_truth()
            fx = self.fixtures(gt=gt)
            report, _ = self.reconcile(fx, live=None, extra=["--tf", "30"])
            off = self.finding(report, "FWD_TIME_OFFSET", "INFO")["evidence"]
            self.assertEqual(off["offset"], "UTC-05:00")
            self.assertEqual(off["anchor_view"], "fills")
            self.assertIn("whole-hour", off["tie"]["broken_by"])
            self.assertEqual(report["verdict"], "TRACKS")

    def test_hourly_chart_fills_only_is_a_real_tie_unless_the_fill_mode_is_given(self):
        with patched_globals(TF=3600):
            gt = ground_truth()
            fx = self.fixtures(gt=gt)
            # fills at the bar close under UTC-05:00 or at the next open under UTC-06:00: the same fills
            proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"], "--tf", "60"])
            self.assertIn("--fill-mode", proc.stderr)
            self.assertIn("UTC-05:00", proc.stderr)
            self.assertIn("UTC-06:00", proc.stderr)
            report, _ = self.reconcile(fx, live=None, extra=["--tf", "60", "--fill-mode", "close"])
            self.assertEqual(self.finding(report, "FWD_TIME_OFFSET")["evidence"]["offset"], "UTC-05:00")
            self.assertEqual(report["verdict"], "TRACKS")

    # item 2: the tick must come from price text, never from a grouped average ---------
    def test_partial_fill_with_off_grid_average_keeps_the_tick(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt, fills_kw={"partial": False})
        rows = fx["f_rows"]
        out = []
        done = False
        for t, e, price, qty, fee, realized in rows:
            if not done and e.get("kind") == "entry":
                done = True
                # 0.015 @ p-0.1 and 0.035 @ p+0.1: weighted mean p+0.04, off the 0.1 grid
                for q, pp in ((0.015, price - 0.1), (0.035, price + 0.1)):
                    out.append(_binance_row(t, e["side"], round(pp, 1), q, 0.0005 * pp * q, 0.0))
                continue
            out.append(_binance_row(t, e["side"], price, qty, fee, realized))
        with open(fx["fills"], "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(BINANCE_HEADER)
            w.writerows(out)
        report, _ = self.reconcile(fx)
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]
        self.assertEqual(inputs["tick"]["value"], TICK)
        self.assertEqual(inputs["fills"]["partial_fill_groups"], 1)
        sl = self.finding(report, "FWD_SLIPPAGE", "INFO")["evidence"]
        self.assertAlmostEqual(sl["overall_ticks"]["median"], 2.0, places=5)
        self.assertEqual(report["verdict"], "TRACKS")

    def test_tick_note_when_live_prices_are_finer_than_the_backtest(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        with open(fx["fills"], encoding="utf-8") as f:
            lines = f.read().splitlines()
        parts = lines[5].split(",")
        parts[3] = parts[3] + "5"                       # one fill at a half-tick price
        lines[5] = ",".join(parts)
        with open(fx["fills"], "w", newline="", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        report, _ = self.reconcile(fx)
        tick = self.finding(report, "FWD_INPUTS")["evidence"]["tick"]
        self.assertEqual(tick["value"], 0.05)
        self.assertEqual(tick["backtest_only_estimate"], TICK)
        self.assertIn("finer", tick["note"])
        report2, _ = self.reconcile(fx, extra=["--tick", str(TICK)])
        tick2 = self.finding(report2, "FWD_INPUTS")["evidence"]["tick"]
        self.assertEqual(tick2["value"], TICK)
        self.assertEqual(tick2["source"], "given with --tick")

    # item 3: pyramided / split trades exited by one order ----------------------------
    def test_pyramided_trades_closed_by_one_order_are_one_backtest_order(self):
        bt, wh, fl = write_pyramiding_fixture(self.tmp)
        fx = {"backtest": bt, "webhook": wh, "fills": fl}
        report, proc = self.reconcile(fx)
        self.assertEqual(report["verdict"], "TRACKS", report["verdict"])
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(report["window"]["events"], {"B": 36, "L": 36, "F": 36})
        dec = self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]
        self.assertEqual((dec["matched"], dec["backtest_only"], dec["live_only"]), (36, 0, 0))
        self.assertEqual(self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]["executed"], 36)
        pnl = self.finding(report, "FWD_PNL", "INFO")["evidence"]
        self.assertEqual(pnl["not_executed_trades"], [])
        self.assertEqual(pnl["backtest_closed_trades"], 24)
        self.assertLess(abs(pnl["rows"]["residual"]), 0.01)
        merged = [o for o in report["orders"] if len(o["trades"]) == 2]
        self.assertEqual(len(merged), 12)
        self.assertTrue(all(o["kind"] == "exit" and o["backtest_qty"] == 2 for o in merged))

    # item 4: a stop exit and a new opposite entry on one bar are two orders ----------
    def test_stop_exit_plus_new_entry_on_one_bar_is_not_a_reversal(self):
        bt, wh, fl = write_stop_plus_entry_fixture(self.tmp)
        fx = {"backtest": bt, "webhook": wh, "fills": fl}
        report, proc = self.reconcile(fx)
        self.assertEqual(report["verdict"], "TRACKS", report["verdict"])
        self.assertEqual(report["window"]["events"], {"B": 48, "L": 48, "F": 48})
        self.assertEqual(sorted(set(o["kind"] for o in report["orders"])), ["entry", "exit"])
        self.assertEqual(self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]["live_only"], 0)
        self.assertEqual(self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]["executed"], 48)
        sl = self.finding(report, "FWD_SLIPPAGE", "INFO")["evidence"]
        self.assertAlmostEqual(sl["by_order_kind_ticks"]["exit"]["median"], 2.0, places=5)
        self.assertEqual(self.finding(report, "FWD_INPUTS")["evidence"]["fills"]["reversals_merged_from_close_plus_open"], 0)
        # the fixture's true reversals (exit and entry at one price) still merge
        gt = ground_truth()
        fx2 = self.fixtures(gt=gt)
        report2, _ = self.reconcile(fx2)
        self.assertEqual(sum(1 for o in report2["orders"] if o["kind"] == "reverse"), 10)
        self.assertNotIn("reverse (", self._markdown(fx2))

    def _markdown(self, fx):
        md_path = self.path("md_%d.md" % next(_file_counter))
        self.reconcile(fx, extra=["--out", md_path])
        with open(md_path, encoding="utf-8") as f:
            return f.read()

    # item 5: a closing fill with realized P&L exactly 0 is still a close --------------
    def test_zero_realized_closing_fill_is_an_exit(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        with open(fx["fills"], encoding="utf-8") as f:
            lines = f.read().splitlines()
        hit = next(i for i, r in enumerate(fx["f_rows"]) if r[1].get("kind") == "exit" and r[5] != 0)
        parts = lines[hit + 1].split(",")
        parts[-1] = "0.00000000"
        lines[hit + 1] = ",".join(parts)
        with open(fx["fills"], "w", newline="", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        report, _ = self.reconcile(fx)
        n_live = len(gt["live_events"])
        ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
        self.assertEqual(ex["executed"], n_live - 1)
        self.assertEqual(len(ex["not_executed_list"]), 1)
        self.assertEqual(self.finding(report, "FWD_UNEXPLAINED_FILLS")["evidence"]["unexplained"], 1)
        self.assertEqual(report["verdict"], "TRACKS")

    # item 6: a fills file without a fee column ---------------------------------------
    def _fills_without_fee_column(self, gt):
        path = self.path("fills_nofee.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Date(UTC)", "Symbol", "Side", "Price", "Quantity", "Realized Profit"])
            for t, e, price, qty, fee, realized in fills_truth(gt):
                w.writerow([utc_text(t), "BTCUSDT", e["side"].upper(), "%.1f" % price, "%g" % qty, "%.8f" % realized])
        return path

    def test_no_fee_column_with_fee_pct(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._fills_without_fee_column(gt)
        report, proc = self.reconcile(fx, extra=["--fee-pct", "0.06"])
        fees = self.finding(report, "FWD_FEES", "INFO")["evidence"]
        self.assertIn("--fee-pct", fees["source"])
        self.assertAlmostEqual(fees["fee_rate_pct_per_side"], 0.06, places=6)
        pnl = self.finding(report, "FWD_PNL", "WARN")["evidence"]
        self.assertEqual(pnl["biggest_row"], "fees_beyond_assumption")
        self.assertLess(pnl["rows"]["fees_beyond_assumption"], -30)
        self.assertLess(abs(pnl["rows"]["residual"]), 0.001)
        self.assertEqual(proc.returncode, 1)

    def test_no_fee_column_without_fee_pct_assumes_the_backtest_commission(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._fills_without_fee_column(gt)
        report, proc = self.reconcile(fx)                      # --backtest-fee-pct 0.05 is in reconcile()
        self.assertNoFinding(report, "FWD_FEES")
        self.assertTrue(any("--fee-pct" in x for x in report["not_checked"]))
        pnl = self.finding(report, "FWD_PNL", "INFO")["evidence"]
        self.assertIn("assumed equal to the backtest's commission", pnl["fee_note"])
        self.assertGreater(pnl["fills_fees_subtracted"], 170)
        self.assertIsNotNone(pnl["rows"]["fees_beyond_assumption"])
        self.assertLess(abs(pnl["rows"]["residual"]), 0.001)
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertEqual(proc.returncode, 0)

    def test_no_fee_column_and_no_fee_assumption_caps_pnl_at_warn(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._fills_without_fee_column(gt)
        args = ["reconcile", "--backtest", fx["backtest"], "--live-log", fx["webhook"], "--fills", fx["fills"]]
        proc, jpath = self.run_cli(args)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        with open(jpath, encoding="utf-8") as f:
            report = json.loads(f.read(), parse_constant=_reject_constant)
        pnl = self.finding(report, "FWD_PNL", "WARN")["evidence"]
        self.assertIn("not comparable", pnl["note_fees"])
        self.assertGreater(abs(pnl["gap_fills_minus_backtest"]), 150)       # the unmeasured fees
        self.assertEqual(pnl["fills_fees_subtracted"], 0)
        self.assertIsNone(pnl["rows"]["fees_beyond_assumption"])
        self.assertFalse(report["verdict"].startswith("DIVERGES"), report["verdict"])
        self.assertTrue(any("--fee-pct" in x for x in report["next"]))

    # item 7: a window across a daylight-saving change ---------------------------------
    @unittest.skipUnless(_zoneinfo is not None, "zoneinfo not available")
    def test_dst_window_finds_the_iana_zone_automatically(self):
        start = int(datetime(2026, 10, 28, 0, 0, tzinfo=timezone.utc).timestamp())
        with patched_globals(TF=1800, START_UTC=start, CHART_TZ=_zoneinfo.ZoneInfo("America/New_York")):
            gt = ground_truth()
            fx = self.fixtures(gt=gt)
            set_interval(fx["webhook"], "30")
            fx["chart"] = write_guard_chart(self.path("chart.csv"), gt)
            n_live = len(gt["live_events"])
            for live in ("webhook", "chart"):
                report, _ = self.reconcile(fx, live=live, extra=["--tf", "30"])
                off = self.finding(report, "FWD_TIME_OFFSET", "INFO")["evidence"]
                self.assertEqual(off["zone"], "America/New_York", off)
                self.assertEqual(off["zone_matches"], n_live)
                self.assertLess(off["fixed_offset_matches"], n_live)
                self.assertIn("daylight", off["daylight_saving"])
                self.assertEqual(self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]["matched"], n_live)
                self.assertEqual(report["verdict"], "TRACKS")
            # a fixed offset given by hand across the change: the hint is in the finding and the first next step
            report, _ = self.reconcile(fx, extra=["--tf", "30", "--backtest-tz", "-04:00"])
            dec = self.finding(report, "FWD_DECISIONS")
            self.assertNotEqual(dec["severity"], "INFO")
            self.assertIn("daylight-saving", dec["summary"])
            self.assertIn("daylight-saving", report["next"][0])

    # item 8: --symbol also selects the alerts ----------------------------------------
    def test_symbol_filters_the_webhook_log_by_ticker(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt, webhook_kw={"duplicate": False, "raw_line": False})
        extra = []
        with open(fx["webhook"], encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
        for ln in lines[::3]:
            rec = json.loads(ln)
            rec["body"].update({"ticker": "ETHUSDT.P", "price": "3000.5", "contracts": "0.5"})
            extra.append(json.dumps(rec))
        with open(fx["webhook"], "w", newline="", encoding="utf-8") as f:
            f.write("\n".join(lines + extra) + "\n")
        report, _ = self.reconcile(fx)
        self.finding(report, "FWD_DECISIONS", "FAIL")
        live = self.finding(report, "FWD_INPUTS")["evidence"]["live_log"]
        self.assertEqual(set(live["tickers"]), {"BTCUSDT.P", "ETHUSDT.P"})
        self.assertIn("--symbol", live["note"])
        self.assertTrue(any("--symbol" in x and "ETHUSDT.P" in x for x in report["next"]))
        report, _ = self.reconcile(fx, extra=["--symbol", "BTCUSDT"])
        self.assertEqual(report["verdict"], "TRACKS")
        live = self.finding(report, "FWD_INPUTS")["evidence"]["live_log"]
        self.assertEqual(live["skipped"]["alerts of other tickers (--symbol BTCUSDT)"], len(extra))
        self.assertEqual(self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]["live_only"], 0)
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--live-log", fx["webhook"],
                                     "--symbol", "SOLUSDT"])
        self.assertIn("ticker", proc.stderr)

    # items 9-11: exchange CSV oddities -------------------------------------------------
    def _odd_fills(self, gt, name, header, fn):
        path = self.path(name)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            for r in fills_truth(gt):
                w.writerow(fn(*r))
        return path

    def test_time_with_utc_suffix_and_extra_columns(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._odd_fills(
            gt, "a.csv", ["Date(UTC)", "Symbol", "Side", "Position Side", "Order Type", "Price", "Quantity",
                          "Amount", "Fee", "Fee Asset", "Realized Profit", "Quote Asset", "Order ID"],
            lambda t, e, p, q, fee, r: [utc_text(t) + " UTC", "BTCUSDT", e["side"].upper(), "BOTH", "MARKET",
                                        "%.1f" % p, "%g" % q, "%.4f" % (p * q), "%.8f" % fee, "USDT",
                                        "%.8f" % r, "USDT", "123"])
        report, _ = self.reconcile(fx)
        cols = self.finding(report, "FWD_INPUTS")["evidence"]["fills"]["columns"]
        self.assertEqual(cols["side"], "Side")
        self.assertEqual(cols["qty"], "Quantity")
        self.assertEqual(cols["fee"], "Fee")
        self.assertEqual(self.finding(report, "FWD_LATENCY")["evidence"]["median_s"], 3)
        self.assertEqual(report["verdict"], "TRACKS")

    def test_bybit_header_contracts_is_the_symbol(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._odd_fills(
            gt, "c.csv", ["Time(UTC)", "Contracts", "Direction", "Order Type", "Filled Price", "Filled Qty",
                          "Filled Value", "Fee Rate", "Trading Fee", "Closed P&L", "Order ID"],
            lambda t, e, p, q, fee, r: [utc_text(t), "BTCUSDT", "Buy" if e["side"] == "buy" else "Sell", "Market",
                                        "%.1f" % p, "%g" % q, "%.4f" % (p * q), "0.00055", "%.8f" % fee,
                                        "%.8f" % r, "abc"])
        report, _ = self.reconcile(fx, extra=["--symbol", "BTC"])
        cols = self.finding(report, "FWD_INPUTS")["evidence"]["fills"]["columns"]
        self.assertEqual(cols, {"time": "Time(UTC)", "symbol": "Contracts", "side": "Direction",
                                "price": "Filled Price", "qty": "Filled Qty", "fee": "Trading Fee",
                                "pnl": "Closed P&L", "order_id": "Order ID"})
        self.assertEqual(report["verdict"], "TRACKS")
        # a header nothing can map still says how to fix it
        bad = self._odd_fills(gt, "bad.csv", ["when", "what", "px", "n"],
                              lambda t, e, p, q, fee, r: [utc_text(t), e["side"], "%.1f" % p, "%g" % q])
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", bad])
        self.assertIn("--fills-map", proc.stderr)

    def test_symbol_without_a_symbol_column_is_ignored_with_a_note(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._odd_fills(
            gt, "d.csv", ["Date(UTC)", "Side", "Price", "Quantity", "Fee", "Realized Profit"],
            lambda t, e, p, q, fee, r: [utc_text(t), e["side"].upper(), "%.1f" % p, "%g" % q, "%.8f" % fee, "%.8f" % r])
        report, _ = self.reconcile(fx, extra=["--symbol", "BTCUSDT"])
        fills = self.finding(report, "FWD_INPUTS")["evidence"]["fills"]
        self.assertIn("ignored", fills["symbol_note"])
        self.assertEqual(fills["fills"], len(fills_truth(gt)))
        self.assertEqual(report["verdict"], "TRACKS")

    # item 14: decisions one bar off ---------------------------------------------------
    def test_systematic_one_bar_shift_is_matched_and_flagged(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt, webhook_kw={"duplicate": False, "raw_line": False})

        def shift(rec):
            b = rec["body"]
            t = datetime.strptime(b["bar_time"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            b["bar_time"] = utc_iso(int(t.timestamp()) - TF)         # {{time}} = the signal bar
            return rec

        rewrite_webhook(fx["webhook"], shift)
        n_live = len(gt["live_events"])
        report, _ = self.reconcile(fx, extra=["--backtest-tz", "-05:00", "--fill-mode", "close"])
        dec = self.finding(report, "FWD_DECISIONS", "INFO")
        ev = dec["evidence"]
        self.assertEqual(ev["matched"], n_live)
        self.assertEqual(ev["matched_one_bar_off"], n_live)
        self.assertEqual(ev["matched_same_bar"], 0)
        self.assertEqual(ev["bar_offset_histogram"], {"-1 bars": n_live})
        self.assertIn("one bar off", dec["summary"])
        self.assertTrue(any("{{time}}" in x for x in report["next"]))
        self.assertEqual(self.finding(report, "FWD_EXECUTION")["evidence"]["executed"], n_live - 1)
        # a few scattered one-bar-off decisions are NOT matched, only reported
        fx2 = self.fixtures(gt=gt, webhook_kw={"duplicate": False, "raw_line": False})
        counter = {"n": 0}

        def shift_two(rec):
            counter["n"] += 1
            return shift(rec) if counter["n"] in (5, 9) else rec

        rewrite_webhook(fx2["webhook"], shift_two)
        report2, _ = self.reconcile(fx2, extra=["--backtest-tz", "-05:00"])
        ev2 = self.finding(report2, "FWD_DECISIONS", "INFO")["evidence"]
        self.assertEqual(ev2["matched"], n_live - 2)
        self.assertEqual(ev2["one_bar_off_pairs_not_counted"], 2)
        self.assertEqual(len(ev2["one_bar_off_examples"]), 2)
        self.assertEqual(ev2["backtest_only"], 2)

    # item 15: chart quantities with pyramiding ---------------------------------------------
    def test_chart_entry_quantity_is_the_position_change(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["chart"] = write_guard_chart(self.path("chart.csv"), gt)
        # double the position on the bar after each live entry: an add of qty, not 2 qty
        with open(fx["chart"], newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        hdr = rows[0]
        ie, ip = hdr.index(GUARD_ENTRY_BD), hdr.index(GUARD_POS)
        adds = 0
        for j in range(1, len(rows) - 1):
            if rows[j][ie] and not rows[j + 1][ie] and float(rows[j][ip]) != 0 and rows[j][hdr.index(GUARD_LIVE)] == "1":
                k = j + 1
                if float(rows[k][ip]) == float(rows[j][ip]) and not rows[k][hdr.index(GUARD_EXIT)]:
                    rows[k][ie] = rows[k][4]
                    rows[k][ip] = "%g" % (2 * float(rows[j][ip]))
                    adds += 1
                    if adds == 3:
                        break
        with open(fx["chart"], "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
        self.assertEqual(adds, 3)
        report, _ = self.reconcile(fx, live="chart", fills=False, extra=["--backtest-tz", "-05:00"])
        qtys = [e["qty"] for e in report["orders_unmatched"]["live_only"]]
        self.assertEqual(len(qtys), 3)
        self.assertTrue(all(abs(q - gt["qty"]) < 1e-9 for q in qtys), qtys)

    # item 16: the fills' reversal merge gap is a flag and is reported ----------------------
    def test_reversal_gap_flag_and_count(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"], _rows = write_bitget_fills(self.path("bitget.csv"), gt, offset_h=8)
        report, _ = self.reconcile(fx, extra=["--fills-tz", "+08:00"])
        fills = self.finding(report, "FWD_INPUTS")["evidence"]["fills"]
        self.assertEqual(fills["reversals_merged_from_close_plus_open"], 10)
        self.assertEqual(fills["reversal_gap_seconds"], 5.0)
        self.assertEqual(report["inputs"]["reversal_gap_seconds"], 5.0)
        report2, _ = self.reconcile(fx, extra=["--fills-tz", "+08:00", "--reversal-gap-seconds", "0",
                                              "--group-fills-seconds", "0"])
        fills2 = self.finding(report2, "FWD_INPUTS")["evidence"]["fills"]
        self.assertEqual(fills2["reversals_merged_from_close_plus_open"], 0)
        self.assertEqual(fills2["partial_fill_groups"], 0)            # --group-fills-seconds 0 splits that pair too
        self.assertEqual(fills2["orders"], fills["orders"] + 10 + 1)
        self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--fills", fx["fills"],
                              "--reversal-gap-seconds", "-1"])

    # flags the first suite never exercised ------------------------------------------------
    def test_fill_mode_tick_pnl_includes_fees_and_group_seconds_flags(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        report, _ = self.reconcile(fx, extra=["--fill-mode", "close", "--tick", "0.5", "--pnl-includes-fees", "yes",
                                             "--group-fills-seconds", "0"])
        inputs = self.finding(report, "FWD_INPUTS")["evidence"]
        self.assertEqual(inputs["fill_mode"], {"mode": "close", "source": "given with --fill-mode"})
        self.assertEqual(inputs["tick"], {"value": 0.5, "source": "given with --tick"})
        self.assertEqual(inputs["fills"]["partial_fill_groups"], 0)
        self.assertEqual(inputs["fills"]["orders"], inputs["fills"]["fills"])
        sl = self.finding(report, "FWD_SLIPPAGE")["evidence"]
        self.assertAlmostEqual(sl["overall_ticks"]["median"], 0.4, places=6)
        pnl = self.finding(report, "FWD_PNL")["evidence"]
        self.assertEqual(pnl["pnl_includes_fees"], "yes")
        self.assertEqual(pnl["fills_fees_subtracted"], 0)
        self.assertEqual(pnl["fills_realized_net"], pnl["fills_realized_gross"])
        self.assertEqual(report["inputs"]["group_fills_seconds"], 0.0)
        report2, _ = self.reconcile(fx, extra=["--fill-mode", "next-open"])
        self.assertEqual(self.finding(report2, "FWD_INPUTS")["evidence"]["fill_mode"]["mode"], "next-open")
        self.assertEqual(self.finding(report2, "FWD_DECISIONS", "INFO")["evidence"]["matched"], len(gt["live_events"]))

    def test_naive_time_chart_needs_the_zone(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["chart"] = write_guard_chart(self.path("chart_naive.csv"), gt, naive=True)
        proc = self.run_input_error(["reconcile", "--backtest", fx["backtest"], "--chart", fx["chart"]])
        self.assertIn("--backtest-tz", proc.stderr)
        report, _ = self.reconcile(fx, live="chart", fills=False, extra=["--backtest-tz", "-05:00"])
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertIn("same as the backtest", self.finding(report, "FWD_INPUTS")["evidence"]["chart"]["clock"])
        self.assertEqual(self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]["matched"], len(gt["live_events"]))
        # with the fills as the anchor the offset is found even for a naive chart
        report2, _ = self.reconcile(fx, live="chart")
        self.assertEqual(self.finding(report2, "FWD_TIME_OFFSET")["evidence"]["offset"], "UTC-05:00")
        self.assertEqual(report2["verdict"], "TRACKS")

    @unittest.skipUnless(_openpyxl is not None, "openpyxl not installed")
    def test_xlsx_backtest(self):
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        wb = _openpyxl.Workbook()
        ws = wb.active
        ws.title = "List of trades"
        with open(fx["backtest"], newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        ws.append(rows[0])
        for r in rows[1:]:
            out = []
            for i, c in enumerate(r):
                if i == 2 and c:
                    out.append(datetime.strptime(c, "%Y-%m-%d %H:%M"))
                else:
                    try:
                        out.append(float(c) if "." in c else int(c))
                    except ValueError:
                        out.append(c)
            ws.append(out)
        fx["backtest"] = self.path("trades.xlsx")
        wb.save(fx["backtest"])
        report, proc = self.reconcile(fx)
        self.assertEqual(report["verdict"], "TRACKS")
        self.assertEqual(self.finding(report, "FWD_INPUTS")["evidence"]["tick"]["value"], TICK)
        self.assertEqual(self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]["matched"], len(gt["live_events"]))
        self.assertAlmostEqual(self.finding(report, "FWD_SLIPPAGE")["evidence"]["overall_ticks"]["median"], 2.0, places=5)


class TestFinisherRegressions(ForwardCheckTestCase):
    """Found by the independent end-to-end scenario run before the commit."""

    def _write_binance_rows(self, path, rows):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Date(UTC)", "Symbol", "Side", "Price", "Quantity", "Amount", "Fee", "Realized Profit"])
            for t, e, price, qty, fee, realized in rows:
                w.writerow([utc_text(t), "BTCUSDT", e["side"].upper(), "%.1f" % price, "%g" % qty,
                            "%.4f" % (price * qty), "%.8f" % fee, "%.8f" % realized])
        return path

    def test_stop_and_target_fills_inside_the_bar_match_without_a_firing_time(self):
        # a stop (or a limit target) fills when the price crosses it, inside its
        # bar; only the market orders of a fill-at-close strategy fill at the
        # close. Without the webhook's firing time (chart export as L, or fills
        # only) the matching window must start at the bar's open, not its close:
        # before the fix every stop was "not executed" plus an "unexplained fill"
        gt = ground_truth()
        rows = []
        n_shift = 0
        for t, e, price, qty, fee, realized in fills_truth(gt):
            if e["kind"] == "exit" and e.get("exit_kind") in ("stop", "target"):
                t -= 500                              # 497 s before the bar's close
                n_shift += 1
            rows.append((t, e, price, qty, fee, realized))
        rows.sort(key=lambda r: r[0])
        self.assertGreater(n_shift, 10)
        fx = self.fixtures(gt=gt)
        fx["fills"] = self._write_binance_rows(self.path("fills_intrabar.csv"), rows)
        fx["chart"] = write_guard_chart(self.path("chart.csv"), gt)
        n_live = len(gt["live_events"])
        for live in ("chart", None):
            report, _proc = self.reconcile(fx, live=live)
            ex = self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]
            self.assertEqual(ex["executed"], n_live - 1, (live, ex["not_executed_list"]))
            # with fills only, the window comes from the fills, so the never-filled
            # last exit's bar lies outside it
            self.assertEqual(ex["not_executed"], 1 if live == "chart" else 0, (live, ex["not_executed_list"]))
            un = self.finding(report, "FWD_UNEXPLAINED_FILLS", "WARN")["evidence"]
            self.assertEqual(un["unexplained"], 1, (live, un["unexplained_list"]))
            sl = self.finding(report, "FWD_SLIPPAGE", "INFO")["evidence"]
            self.assertEqual(sl["exits_by_kind_ticks"]["stop"]["median"], DEFAULT_SLIP["stop"])
            self.assertEqual(sl["exits_by_kind_ticks"]["target"]["median"], DEFAULT_SLIP["target"])
            self.assertEqual(report["verdict"], "TRACKS", (live, report["verdict"]))

    def test_webhook_log_and_chart_together_count_each_decision_once(self):
        # both L sources describe the same chart: before the fix their events were
        # simply concatenated, so every decision was "not in the backtest" once
        # and "not executed" once (DIVERGES: decisions; execution)
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["chart"] = write_guard_chart(self.path("chart.csv"), gt)
        n_live = len(gt["live_events"])
        proc, jpath = self.run_cli(["reconcile", "--backtest", fx["backtest"], "--live-log", fx["webhook"],
                                    "--chart", fx["chart"], "--fills", fx["fills"], "--backtest-fee-pct", "0.05"])
        self.assertEqual(proc.returncode, 0, proc.stdout[-500:] + proc.stderr[-2000:])
        with open(jpath, encoding="utf-8") as f:
            report = json.loads(f.read(), parse_constant=_reject_constant)
        self.check_schema(report, proc.returncode)
        self.assertEqual(report["verdict"], "TRACKS")
        dec = self.finding(report, "FWD_DECISIONS", "INFO")["evidence"]
        self.assertEqual((dec["matched"], dec["live_only"], dec["live_orders"]), (n_live, 0, n_live))
        chart = self.finding(report, "FWD_INPUTS")["evidence"]["chart"]
        self.assertEqual(chart["orders_also_in_webhook_log"], n_live)
        self.assertEqual(chart["orders"], 0)
        self.assertEqual(self.finding(report, "FWD_EXECUTION", "INFO")["evidence"]["decisions"], n_live)
        # the alert is the one kept, so the latency is still measured
        self.assertEqual(self.finding(report, "FWD_LATENCY", "INFO")["evidence"]["median_s"], 3)

    def test_exchange_reversal_in_two_rows_takes_its_first_legs_time(self):
        # Bitget writes a reversal as a close row and an open row one second
        # apart; the order began filling with the first row, so the latency is
        # measured to it (one second too long before the fix)
        gt = ground_truth()
        fx = self.fixtures(gt=gt)
        fx["fills"], _rows = write_bitget_fills(self.path("bitget.csv"), gt, offset_h=8)
        report, _ = self.reconcile(fx, extra=["--fills-tz", "+08:00"])
        lat = self.finding(report, "FWD_LATENCY", "INFO")["evidence"]
        self.assertEqual(lat["max_s"], 5)                 # the designed latencies cycle 3, 3, 2, 3, 5
        self.assertEqual(lat["median_s"], 3)
        rev = [o for o in report["orders"] if o["kind"] == "reverse" and o["latency_s"] is not None]
        self.assertTrue(rev)
        for o in rev:
            self.assertIn(o["latency_s"], (2, 3, 5), o)

    def test_trade_open_in_both_views_has_its_own_row_and_the_residual_is_rounding(self):
        # the last trade is open in the export (exit row "Open") and its entry was
        # filled live: the entry fee and slippage are paid, the trade's result is
        # in neither P&L yet. Before the fix that sat in the residual
        gt = ground_truth()
        fx = self.fixtures(gt=gt, backtest_kw={"open_last": True})
        report, _ = self.reconcile(fx)
        pnl = self.finding(report, "FWD_PNL")["evidence"]
        last = gt["trades"][-1]
        self.assertEqual([t["trade"] for t in pnl["open_in_both_trades"]], [str(last["num"])])
        entry_commission = 0.0005 * last["ep"] * last["qty"]
        entry_slip = DEFAULT_SLIP["entry"] * TICK * last["qty"]
        self.assertAlmostEqual(pnl["rows"]["open_in_both"], -entry_commission + entry_slip, places=6)
        self.assertEqual(pnl["open_live_trades"], [])
        self.assertLess(abs(pnl["rows"]["residual"]), 0.001)
        total = sum(v for v in pnl["rows"].values() if v is not None)
        self.assertAlmostEqual(total, pnl["gap_fills_minus_backtest"], places=6)
        self.assertEqual(report["pnl"]["rows"], pnl["rows"])


if __name__ == "__main__":
    unittest.main()
