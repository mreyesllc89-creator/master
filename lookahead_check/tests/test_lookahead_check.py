"""Black-box tests for lookahead_check.py.

The tool is exercised only through its command line and its JSON output
(spec v1.0). Every fixture is generated synthetically inside the tests into a
temporary directory; no data files are read. Standard library only (openpyxl is
used for the single XLSX test, which is skipped when it is not installed).

Run from the repository root:
    python3 -m unittest discover -s lookahead_check/tests -v
"""

import csv
import itertools
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.normpath(os.path.join(HERE, os.pardir, "lookahead_check.py"))

TZ = timezone(timedelta(hours=-5))           # chart printed with -05:00 offset
START = int(datetime(2026, 12, 1, 0, 0, tzinfo=TZ).timestamp())
INTERVAL = 600                               # 10-minute candles
TIMEOUT = 300
SEVERITIES = ("FAIL", "WARN", "INFO")
SEV_RANK = {"FAIL": 0, "WARN": 1, "INFO": 2}
EXIT_FOR_VERDICT = {"FAIL": 2, "WARN": 1, "PASS": 0}
CLASSES = ("binary", "counter", "price_level", "empty", "other")

S3_QTY = "S3 quantity (entry on this bar)"
S3_RISK = "S3 risk at the stop, % of equity"

OLD_TRADES_HEADER = [
    "Trade #", "Type", "Signal", "Date/Time", "Price USD", "Contracts",
    "Profit USD", "Profit %", "Cum. Profit USD", "Cum. Profit %",
    "Run-up USD", "Run-up %", "Drawdown USD", "Drawdown %",
]
NEW_TRADES_HEADER = [
    "Trade #", "Type", "Date/Time", "Signal", "Price USDT",
    "Position size (qty)", "Position size (value)", "Net P&L USDT", "Net P&L %",
    "Run-up USDT", "Run-up %", "Drawdown USDT", "Drawdown %",
    "Cumulative P&L USDT", "Cumulative P&L %",
]

_file_counter = itertools.count()


# --------------------------------------------------------------------------
# Small formatting helpers
# --------------------------------------------------------------------------

def _q(x, dec):
    """Round to `dec` decimals through the decimal string (exact CSV round trip)."""
    return float("%.*f" % (dec, x))


def fmt_iso(t):
    return datetime.fromtimestamp(t, TZ).isoformat()        # 2026-12-01T00:00:00-05:00


def fmt_wall(t):
    return datetime.fromtimestamp(t, TZ).strftime("%Y-%m-%d %H:%M")


def cell(v, missing_token=""):
    if v is None:
        return missing_token
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    return repr(float(v))


def sma(values, n):
    out = [None] * len(values)
    for i in range(n - 1, len(values)):
        window = values[i - n + 1:i + 1]
        if any(v is None for v in window):
            continue
        out[i] = sum(window) / n
    return out


def cv(values):
    m = sum(values) / len(values)
    var = sum((v - m) ** 2 for v in values) / len(values)
    return math.sqrt(var) / m


# --------------------------------------------------------------------------
# Synthetic market data
# --------------------------------------------------------------------------

def make_bars(n, seed=1, start_price=90000.0, dec=1, base_range=120.0,
              const_range=None, t0=START):
    """Random-walk OHLC with continuous opens (open == previous close)."""
    rng = random.Random(seed)
    tick = 10.0 ** -dec
    bars = []
    prev = _q(start_price, dec)
    for i in range(n):
        o = prev
        if const_range is not None:
            body = rng.uniform(-0.4, 0.4) * const_range
            c = _q(o + body, dec)
            wick = (const_range - abs(c - o)) / 2.0
            h = _q(max(o, c) + wick, dec)
            l = _q(min(o, c) - wick, dec)
        else:
            scale = base_range * rng.uniform(0.3, 2.0)
            c = _q(o + rng.gauss(0.0, 0.35 * scale), dec)
            h = _q(max(o, c) + tick + abs(rng.gauss(0.0, 0.3 * scale)), dec)
            l = _q(min(o, c) - tick - abs(rng.gauss(0.0, 0.3 * scale)), dec)
        bars.append({"t": t0 + i * INTERVAL, "o": o, "h": h, "l": l, "c": c})
        prev = c
    return bars


def write_chart(path, bars, cols=(), dec=1, time_fmt="iso",
                ohlc_names=("open", "high", "low", "close"), reverse=False,
                missing=("",), header=None):
    """Write a TradingView-like 'Export chart data' CSV."""
    if header is None:
        header = ["time"] + list(ohlc_names) + [name for name, _ in cols]
    rows = []
    for i, b in enumerate(bars):
        t = fmt_iso(b["t"]) if time_fmt == "iso" else str(int(b["t"]))
        row = [t] + ["%.*f" % (dec, b[k]) for k in ("o", "h", "l", "c")]
        for j, (_name, vals) in enumerate(cols):
            row.append(cell(vals[i], missing[(i + j) % len(missing)]))
        rows.append(row)
    if reverse:
        rows.reverse()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path


def atr_series(bars, length=14):
    """TradingView ta.atr: RMA seeded with the SMA of the first `length` TRs."""
    tr = []
    for i, b in enumerate(bars):
        if i == 0:
            tr.append(b["h"] - b["l"])
        else:
            pc = bars[i - 1]["c"]
            tr.append(max(b["h"] - b["l"], abs(b["h"] - pc), abs(b["l"] - pc)))
    atr = [None] * len(bars)
    atr[length - 1] = sum(tr[:length]) / length
    for i in range(length, len(bars)):
        atr[i] = (atr[i - 1] * (length - 1) + tr[i]) / length
    return atr


def converged_row(length=14):
    return length - 1 + int(math.ceil(math.log(1e-7) / math.log((length - 1) / float(length))))


# --------------------------------------------------------------------------
# Fixture builders
# --------------------------------------------------------------------------

def honest_columns(bars):
    n = len(bars)
    closes = [b["c"] for b in bars]
    ranges = [b["h"] - b["l"] for b in bars]
    sig = [1 if i % 10 == 3 else 0 for i in range(n)]
    cnt, k = [], 0
    for s in sig:
        k += s
        cnt.append(k)
    sma20 = sma(closes, 20)
    avg_rng = sma(ranges, 20)
    upper = [None if s is None else s + 2.0 * r for s, r in zip(sma20, avg_rng)]
    lower = [None if s is None else s - 2.0 * r for s, r in zip(sma20, avg_rng)]
    prev_close = [None] + closes[:-1]
    osc = [round(50.0 + 20.0 * math.sin(i / 5.0) + 5.0 * math.cos(i / 3.0), 6) for i in range(n)]
    empty = [None] * n
    return [
        ("Buy signal", sig),
        ("Signals so far", cnt),
        ("SMA 20", sma20),
        ("Upper band", upper),
        ("Lower band", lower),
        ("Prev close", prev_close),
        ("Oscillator", osc),
        ("Unused plot", empty),
    ]


def behaviour_fixture(n=1000, seed=5):
    """Binary column 0 for the first 400 rows, then ~6 % events; a counter that
    starts counting at row 405; a constant-rate control column."""
    bars = make_bars(n, seed)
    buy = [0] * n
    for i in range(402, n - 1, 17):
        buy[i] = 1
    cnt, k = [], 0
    for i in range(n):
        if i >= 405 and (i - 405) % 15 == 0 and i < n - 1:
            k += 1
        cnt.append(k)
    flag = [1 if i % 10 == 3 else 0 for i in range(n)]
    cols = [("FGF buy allowed", buy), ("FGD triggers", cnt), ("Session flag", flag)]
    return bars, cols


def build_s3(n=600, seed=11, hidden=True, frozen=True, r=240,
             risk_frac=0.0005, step=0.001, atr_len=14):
    """Simulate the user's risk-sized S3 plots.

    qty = floor(E*0.0005/ATR/0.001)*0.001, risk % = 100*qty*ATR/E; equity is
    marked to market while a position is held. Four long brackets have their
    SL/TP plotted; with frozen=True their width is 4*ATR[r] (r converged),
    else 4*ATR at each entry. With hidden=True a position of size k*0.001 is
    held on rows 420..489 while all SL/TP plots are empty.
    """
    bars = make_bars(n, seed)
    c = [b["c"] for b in bars]
    atr = atr_series(bars, atr_len)
    brackets = [(250, 269), (290, 309), (330, 349), (370, 389)]
    segs = [(s, e, True) for s, e in brackets]
    if hidden:
        segs.append((420, 489, False))
    starts = {s: (e, shown) for s, e, shown in segs}
    ends = {e for _s, e, _shown in segs}
    eq, pos = 10000.0, 0.0
    E = [None] * n
    qty = [None] * n
    risk = [None] * n
    lsl = [None] * n
    ltp = [None] * n
    sizes = {}
    for i in range(n):
        if i > 0 and pos:
            eq += pos * (c[i] - c[i - 1])
        E[i] = eq
        if atr[i] is not None:
            k = int(math.floor(eq * risk_frac / atr[i] / step + 1e-9))
            q = float("%.3f" % (k * step))
            qty[i] = q
            risk[i] = 100.0 * q * atr[i] / eq
        if i in starts:
            e, shown = starts[i]
            pos = qty[i]
            sizes[i] = pos
            if shown:
                w = 4.0 * (atr[r] if frozen else atr[i])
                sl = c[i] - w / 4.0
                tp = c[i] + 3.0 * w / 4.0
                for j in range(i, e + 1):
                    lsl[j] = sl
                    ltp[j] = tp
        if i in ends:
            pos = 0.0
    cols = [
        (S3_QTY, qty), (S3_RISK, risk),
        ("Long SL", lsl), ("Long TP", ltp),
        ("Short SL", [None] * n), ("Short TP", [None] * n),
    ]
    info = {"E": E, "atr": atr, "sizes": sizes, "r": r,
            "c_row": converged_row(atr_len), "hidden": (420, 489)}
    return bars, cols, info


def build_trades(bars, kinds, qty=0.05, dec=1, start=25):
    """Build trades on `bars`. Sides alternate long/short.

    kinds: 'honest'     entry at the candle open, exit at a later open
           'loss_open'  entry at open, exit at a later open with a loss
           'win_open'   entry at open, exit at a later open with a gain
           'extreme'    long entry at the exact low / short at the exact high,
                        exit at the next open (profitable)
           'same_loss'  entry at open, exit inside the same candle (losing)
           'same_win'   entry at open, exit inside the same candle (winning), as a
                        bar-close strategy whose target fills on the fill candle
           'open_tick'  entry one tick away from the open (in the trade's
                        unfavourable direction), exit at a later open
    """
    tick = 10.0 ** -dec
    n = len(bars)
    trades = []
    i = start
    for t, kind in enumerate(kinds):
        side = "long" if t % 2 == 0 else "short"
        d = 1 if side == "long" else -1
        while True:
            if i >= n - 40:
                raise RuntimeError("fixture ran out of candles")
            b = bars[i]
            if kind == "extreme":
                if side == "long":
                    ep = b["l"]
                    ok = b["o"] - b["l"] >= 10 * tick and b["c"] - b["l"] >= 60.0
                else:
                    ep = b["h"]
                    ok = b["h"] - b["o"] >= 10 * tick and b["h"] - b["c"] >= 60.0
                if not ok:
                    i += 1
                    continue
                x = bars[i + 1]
                tr = {"side": side, "et": b["t"], "ep": ep, "xt": x["t"], "xp": x["o"]}
                i += 3
                break
            if kind == "same_win":
                if side == "long":
                    xp = _q((b["o"] + b["h"]) / 2.0, dec)
                    ok = xp - b["o"] >= 3 * tick and b["h"] - xp >= 3 * tick
                else:
                    xp = _q((b["o"] + b["l"]) / 2.0, dec)
                    ok = b["o"] - xp >= 3 * tick and xp - b["l"] >= 3 * tick
                ok = ok and abs(xp - b["c"]) >= 3 * tick
                if not ok:
                    i += 1
                    continue
                tr = {"side": side, "et": b["t"], "ep": b["o"],
                      "xt": b["t"] + INTERVAL // 2, "xp": xp}
                i += 2
                break
            if kind == "same_loss":
                if side == "long":
                    xp = _q((b["o"] + b["l"]) / 2.0, dec)
                    ok = b["o"] - xp >= 3 * tick and xp - b["l"] >= 3 * tick
                else:
                    xp = _q((b["o"] + b["h"]) / 2.0, dec)
                    ok = xp - b["o"] >= 3 * tick and b["h"] - xp >= 3 * tick
                ok = ok and abs(xp - b["c"]) >= 3 * tick
                if not ok:
                    i += 1
                    continue
                tr = {"side": side, "et": b["t"], "ep": b["o"],
                      "xt": b["t"] + INTERVAL // 2, "xp": xp}
                i += 2
                break
            # entries at (or one tick from) the open
            ep = b["o"]
            if kind == "open_tick":
                ep = _q(b["o"] + d * tick, dec)
                ok = (b["h"] - b["o"] >= 10 * tick and b["o"] - b["l"] >= 10 * tick
                      and abs(b["c"] - ep) >= 3 * tick)
                if not ok:
                    i += 1
                    continue
            j = None
            if kind in ("honest", "open_tick"):
                j = i + 3 + (t % 6)
            elif kind in ("loss_open", "win_open"):
                for jj in range(i + 2, i + 30):
                    pnl = d * (bars[jj]["o"] - ep)
                    if kind == "win_open" and pnl >= 5.0:
                        j = jj
                        break
                    if kind == "loss_open" and -30.0 <= pnl <= -5.0:
                        j = jj
                        break
                if j is None:
                    i += 1
                    continue
            else:
                raise ValueError(kind)
            x = bars[j]
            tr = {"side": side, "et": b["t"], "ep": ep, "xt": x["t"], "xp": x["o"]}
            i = j + 2
            break
        tr["qty"] = qty
        tr["kind"] = kind
        tr["profit"] = round(d * (tr["xp"] - tr["ep"]) * qty, 2)
        trades.append(tr)
    return trades


def _trade_rows(trades, layout, dec=1):
    per_trade = []
    cum = 0.0
    for k, tr in enumerate(trades, 1):
        side = tr["side"]
        profit = round(tr["profit"], 2)
        cum = round(cum + profit, 2)
        value = round(tr["ep"] * tr["qty"], 2)
        pct = round(100.0 * profit / value, 2)
        runup = round(max(profit, 0.0) + 1.0, 2)
        dd = round(min(profit, 0.0) - 1.0, 2)
        entry_sig = "Long" if side == "long" else "Short"
        if tr.get("open"):
            exit_sig = "Open"
        else:
            exit_sig = "Close L" if side == "long" else "Close S"
        recs = []
        for typ, sig, t, p in (("Entry " + side, entry_sig, tr["et"], tr["ep"]),
                               ("Exit " + side, exit_sig, tr["xt"], tr["xp"])):
            price = "%.*f" % (dec, p)
            if layout == "old":
                recs.append([k, typ, sig, fmt_wall(t), price, "%g" % tr["qty"],
                             "%.2f" % profit, "%.2f" % pct, "%.2f" % cum, "0.00",
                             "%.2f" % runup, "0.00", "%.2f" % dd, "0.00"])
            else:
                recs.append([k, typ, fmt_wall(t), sig, price, "%g" % tr["qty"],
                             "%.2f" % value, "%.2f" % profit, "%.2f" % pct,
                             "%.2f" % runup, "0.00", "%.2f" % dd, "0.00",
                             "%.2f" % cum, "0.00"])
        per_trade.append(recs)
    rows = []
    if layout == "old":
        # newest trade first, exit row before entry row
        for entry, exit_ in reversed(per_trade):
            rows += [exit_, entry]
    else:
        for entry, exit_ in per_trade:
            rows += [entry, exit_]
    return rows


def write_trades_csv(path, trades, layout="new", dec=1):
    header = OLD_TRADES_HEADER if layout == "old" else NEW_TRADES_HEADER
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(_trade_rows(trades, layout, dec))
    return path


def _num_or_str(v):
    if isinstance(v, int):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def write_trades_xlsx(path, trades, dec=1):
    import openpyxl  # noqa: F401  (optional dependency)
    wb = openpyxl.Workbook()
    perf = wb.active
    perf.title = "Performance"
    perf.append(["Metric", "All", "Long", "Short"])
    perf.append(["Net profit", 1.0, 0.5, 0.5])
    ws = wb.create_sheet("List of trades")
    ws.append(NEW_TRADES_HEADER)
    for row in _trade_rows(trades, "new", dec):
        out = []
        for idx, v in enumerate(row):
            if idx in (1, 2, 3):        # Type, Date/Time (string), Signal
                out.append(v)
            else:
                out.append(_num_or_str(v))
        ws.append(out)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Pine fixtures
# --------------------------------------------------------------------------

PINE_CLEAN = """//@version=5
strategy("Clean", overlay=true, use_bar_magnifier=true, calc_on_every_tick=false)
fast = ta.sma(close, 10)
slow = ta.sma(close, 30)
if ta.crossover(fast, slow)
    strategy.entry("L", strategy.long)
if ta.crossunder(fast, slow)
    strategy.close("L")
"""

PINE_TIMENOW = PINE_CLEAN + "age = (timenow - time) / 60000\nplot(age)\n"

PINE_LOOKAHEAD = """//@version=5
strategy("Leak test", overlay=true, use_bar_magnifier=true)
htf = request.security(syminfo.tickerid, "60", close, lookahead = barmerge.lookahead_on)
if close > htf
    strategy.entry("L", strategy.long)
"""

PINE_LOOKAHEAD_MULTI = """//@version=5
strategy("Leak test 2", overlay=true, use_bar_magnifier=true)
a = request.security(syminfo.tickerid, "240", high, lookahead=barmerge.lookahead_on)
b = request.security(syminfo.tickerid, "D",
     ta.ema(close, 20), lookahead = barmerge.lookahead_on)
plot(a)
plot(b)
"""

PINE_HEAD = '//@version=5\nstrategy("T", overlay=true, use_bar_magnifier=true)\n'


# --------------------------------------------------------------------------
# Report inspection helpers
# --------------------------------------------------------------------------

def _reject_constant(name):
    raise ValueError("JSON contains non-standard constant %s" % name)


def _walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            for item in _walk(v, (path + "." + str(k)) if path else str(k)):
                yield item
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            for item in _walk(v, path):
                yield item
    else:
        yield path, obj


_NUM_RE = re.compile(r"[-+]?\d+(\.\d+)?([eE][-+]?\d+)?")


def numbers_in(obj, path_regex=None):
    out = []
    for p, v in _walk(obj):
        if path_regex is not None and not re.search(path_regex, p, re.I):
            continue
        if v is None or isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            out.append(float(v))
        elif isinstance(v, str) and _NUM_RE.fullmatch(v.strip()):
            out.append(float(v.strip()))
    return out


def ints_in(obj, path_regex=None):
    return {int(x) for x in numbers_in(obj, path_regex) if math.isfinite(x) and x == int(x)}


def strings_in(obj):
    return [v for _p, v in _walk(obj) if isinstance(v, str)]


def finding_text(f):
    return " ".join([str(f.get("title", "")), str(f.get("detail", "")),
                     json.dumps(f.get("evidence"), ensure_ascii=False)])


def mentions(f, name):
    """True when finding `f` is about column `name` ("Signal" does not match
    "Signal #2"; a column label like "FGD triggers (increments)" matches
    "FGD triggers")."""
    pat = re.compile(re.escape(name) + r"(?! #\d)")
    col = f.get("column")
    if col:
        return pat.match(col) is not None
    return pat.search(finding_text(f)) is not None


def column_classes(evidence, names):
    """Extract {column name: class} from a COLUMNS evidence object of any
    reasonable shape (name->class, class->[names], [{name:..., class:...}])."""
    names = set(names)
    found = {}

    def norm(v):
        return v.strip().lower().replace(" ", "_").replace("-", "_") if isinstance(v, str) else v

    def visit(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in names:
                    if isinstance(v, str) and norm(v) in CLASSES:
                        found.setdefault(k, norm(v))
                    elif isinstance(v, dict):
                        for vv in v.values():
                            if isinstance(vv, str) and norm(vv) in CLASSES:
                                found.setdefault(k, norm(vv))
                                break
                if norm(k) in CLASSES and isinstance(v, (list, tuple)):
                    for item in v:
                        if isinstance(item, str) and item in names:
                            found.setdefault(item, norm(k))
                        elif isinstance(item, dict):
                            for vv in item.values():
                                if isinstance(vv, str) and vv in names:
                                    found.setdefault(vv, norm(k))
            strs = [v for v in o.values() if isinstance(v, str)]
            nm = [v for v in strs if v in names]
            cl = [norm(v) for v in strs if norm(v) in CLASSES]
            if len(nm) == 1 and len(cl) == 1:
                found.setdefault(nm[0], cl[0])
            for v in o.values():
                visit(v)
        elif isinstance(o, (list, tuple)):
            for v in o:
                visit(v)

    visit(evidence)
    return found


def _plain(text):
    return re.sub(r"[*_`\\]", "", text)


_VERDICT_RE = re.compile(r"\b(FAIL|WARN|PASS)\s*:|[Vv]erdict\W{0,6}(FAIL|WARN|PASS)\b")


# --------------------------------------------------------------------------
# Base test case
# --------------------------------------------------------------------------

class ToolTestCase(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.assertTrue(os.path.isfile(TOOL), "tool not found at %s" % TOOL)
        self.tmp = tempfile.mkdtemp(prefix="lookahead_check_test_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    # -- files ------------------------------------------------------------
    def path(self, name):
        return os.path.join(self.tmp, name)

    def pine(self, name, text):
        p = self.path(name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    # -- running ------------------------------------------------------------
    def run_cli(self, args, quiet=True, json_out=True):
        args = list(args)
        jpath = None
        if json_out:
            jpath = self.path("out_%d.json" % next(_file_counter))
            args += ["--json", jpath]
        if quiet:
            args.append("--quiet")
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, TOOL] + args, cwd=self.tmp,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, timeout=TIMEOUT, env=env)
        return proc, jpath

    def run_ok(self, args, quiet=True):
        """Run the tool expecting a normal analysis (exit 0/1/2) and return the
        validated JSON report and the process."""
        proc, jpath = self.run_cli(args, quiet=quiet)
        self.assertIn(proc.returncode, (0, 1, 2),
                      "unexpected exit %s\nstderr:\n%s" % (proc.returncode, proc.stderr))
        self.assertTrue(os.path.isfile(jpath), "--json file not written; stderr:\n%s" % proc.stderr)
        with open(jpath, encoding="utf-8") as f:
            raw = f.read()
        self.last_json_text = raw
        report = json.loads(raw, parse_constant=_reject_constant)
        self.check_schema(report, proc.returncode)
        return report, proc

    def run_input_error(self, args):
        proc, _ = self.run_cli(args)
        self.assertEqual(proc.returncode, 3,
                         "expected input-error exit 3, got %s\nstdout:\n%s\nstderr:\n%s"
                         % (proc.returncode, proc.stdout[-2000:], proc.stderr[-2000:]))
        self.assertTrue(proc.stderr.strip(), "input error must print a message on stderr")
        return proc

    # -- schema ---------------------------------------------------------------
    def check_schema(self, report, returncode):
        self.assertIsInstance(report, dict)
        for key in ("tool", "version", "inputs", "verdict", "counts", "findings", "not_checked"):
            self.assertIn(key, report)
        self.assertEqual(report["tool"], "lookahead_check")
        self.assertEqual(report["version"], "1.0")
        self.assertIsInstance(report["inputs"], dict)
        self.assertIn(report["verdict"], ("FAIL", "WARN", "PASS"))
        self.assertIsInstance(report["not_checked"], list)
        self.assertIsInstance(report["findings"], list)
        counts = report["counts"]
        self.assertIsInstance(counts, dict)
        actual = {s: 0 for s in SEVERITIES}
        prev_rank = -1
        for f in report["findings"]:
            self.assertIsInstance(f, dict)
            for key in ("id", "severity", "title", "detail", "evidence"):
                self.assertIn(key, f, "finding misses %r: %r" % (key, f))
            self.assertRegex(f["id"], r"^[A-Z][A-Z0-9_]*$")
            self.assertIn(f["severity"], SEVERITIES)
            self.assertIsInstance(f["title"], str)
            self.assertTrue(f["title"].strip())
            self.assertNotIn("\n", f["title"].strip(), "title must be one line")
            self.assertIsInstance(f["detail"], str)
            self.assertTrue(f["detail"].strip())
            self.assertIsInstance(f["evidence"], dict)
            if "column" in f and f["column"] is not None:
                self.assertIsInstance(f["column"], str)
            rank = SEV_RANK[f["severity"]]
            self.assertGreaterEqual(rank, prev_rank, "findings must be sorted FAIL, WARN, INFO")
            prev_rank = rank
            actual[f["severity"]] += 1
        for s in SEVERITIES:
            self.assertIn(s, counts)
            self.assertEqual(counts[s], actual[s], "counts[%s] does not match findings" % s)
        expected_verdict = "FAIL" if actual["FAIL"] else ("WARN" if actual["WARN"] else "PASS")
        self.assertEqual(report["verdict"], expected_verdict)
        self.assertEqual(returncode, EXIT_FOR_VERDICT[expected_verdict],
                         "exit code must be 2 for FAIL, 1 for WARN, 0 otherwise")
        json.dumps(report, allow_nan=False)  # serializable, no NaN/Infinity

    # -- finding helpers -------------------------------------------------------
    @staticmethod
    def summary(report):
        return "\n".join("%s %s [%s] %s" % (f["severity"], f["id"], f.get("column") or "", f["title"])
                         for f in report["findings"])

    def findings(self, report, fid, column=None, severity=None):
        out = [f for f in report["findings"] if f["id"] == fid]
        if column is not None:
            out = [f for f in out if mentions(f, column)]
        if severity is not None:
            out = [f for f in out if f["severity"] == severity]
        return out

    def assertHas(self, report, fid, severity=None, column=None):
        got = self.findings(report, fid, column=column)
        self.assertTrue(got, "expected %s%s; findings were:\n%s"
                        % (fid, " for column %r" % column if column else "", self.summary(report)))
        if severity is not None:
            self.assertTrue(any(f["severity"] == severity for f in got),
                            "expected %s with severity %s; findings were:\n%s"
                            % (fid, severity, self.summary(report)))
            got = [f for f in got if f["severity"] == severity]
        return got

    def assertHasNot(self, report, fid, column=None, severity=None):
        got = self.findings(report, fid, column=column, severity=severity)
        self.assertFalse(got, "did not expect %s%s%s; findings were:\n%s"
                         % (fid, " for column %r" % column if column else "",
                            " (%s)" % severity if severity else "", self.summary(report)))

    def assertNoFail(self, report):
        fails = [f["id"] for f in report["findings"] if f["severity"] == "FAIL"]
        self.assertEqual(fails, [], "unexpected FAIL findings:\n%s" % self.summary(report))


# ==========================================================================
# CLI contract, exit codes, JSON and Markdown
# ==========================================================================

class TestCliContract(ToolTestCase):

    def test_missing_chart_file_exits_3(self):
        self.run_input_error(["--chart", self.path("does_not_exist.csv")])

    def test_missing_trades_file_exits_3(self):
        self.run_input_error(["--trades", self.path("does_not_exist.csv")])

    def test_missing_pine_file_exits_3(self):
        self.run_input_error(["--pine", self.path("does_not_exist.pine")])

    def test_chart_without_low_column_exits_3(self):
        p = self.path("no_low.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("time,open,high,close,Plot\n")
            for i in range(30):
                f.write("%s,100.0,101.0,100.5,1\n" % fmt_iso(START + i * INTERVAL))
        self.run_input_error(["--chart", p])

    def test_chart_without_time_column_exits_3(self):
        p = self.path("no_time.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("open,high,low,close\n")
            for _ in range(30):
                f.write("100.0,101.0,99.0,100.5\n")
        self.run_input_error(["--chart", p])

    def test_empty_chart_file_exits_3(self):
        p = self.path("empty.csv")
        open(p, "w").close()
        self.run_input_error(["--chart", p])

    def test_unparsable_trades_header_exits_3_and_prints_header(self):
        p = self.path("weird_trades.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("foo_col,bar_col,baz_col\n1,2,3\n4,5,6\n")
        proc = self.run_input_error(["--trades", p])
        both = proc.stderr + proc.stdout
        self.assertIn("foo_col", both, "the header found must be printed so the user can send it")
        self.assertIn("baz_col", both)

    def test_no_input_is_an_error(self):
        proc, _ = self.run_cli([])
        self.assertIn(proc.returncode, (2, 3))
        self.assertTrue(proc.stderr.strip())

    def test_chart_after_requires_chart(self):
        b = write_chart(self.path("b.csv"), make_bars(60, seed=2))
        clean = self.pine("clean.pine", PINE_CLEAN)
        proc, _ = self.run_cli(["--chart-after", b, "--pine", clean])
        self.assertIn(proc.returncode, (2, 3), "a clean run would exit 0; the misuse must be refused")
        self.assertTrue(proc.stderr.strip())

    def test_exit_code_0_and_pass_for_clean_pine(self):
        report, proc = self.run_ok(["--pine", self.pine("clean.pine", PINE_CLEAN)])
        self.assertEqual(proc.returncode, 0, self.summary(report))
        self.assertEqual(report["verdict"], "PASS")
        self.assertHas(report, "PROPERTIES_CHECKLIST", "INFO")

    def test_exit_code_1_for_warn_only(self):
        report, proc = self.run_ok(["--pine", self.pine("timenow.pine", PINE_TIMENOW)])
        self.assertEqual(proc.returncode, 1, self.summary(report))
        self.assertEqual(report["verdict"], "WARN")

    def test_exit_code_2_for_fail(self):
        report, proc = self.run_ok(["--pine", self.pine("leak.pine", PINE_LOOKAHEAD)])
        self.assertEqual(proc.returncode, 2, self.summary(report))
        self.assertEqual(report["verdict"], "FAIL")

    def test_json_schema_inputs_and_no_nan(self):
        bars = make_bars(300, seed=3)
        chart = write_chart(self.path("honest_nan.csv"), bars, honest_columns(bars),
                            missing=("", "NaN", "nan"))
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertIn("honest_nan.csv", json.dumps(report["inputs"]))
        self.assertTrue(report["not_checked"], "no trades/second export given -> not_checked must list it")
        # the JSON text itself must not contain NaN/Infinity tokens (null instead)
        self.assertNotRegex(self.last_json_text, r"(?<![\"\w])(NaN|-?Infinity)(?![\"\w])")
        cf = self.assertHas(report, "COLUMNS", "INFO")
        self.assertIn("Unused plot", finding_text(cf[0]))

    def test_markdown_out_starts_with_matching_verdict(self):
        cases = [("PASS", PINE_CLEAN), ("WARN", PINE_TIMENOW), ("FAIL", PINE_LOOKAHEAD)]
        for verdict, text in cases:
            with self.subTest(verdict=verdict):
                md = self.path("report_%s.md" % verdict)
                report, proc = self.run_ok(["--pine", self.pine("v_%s.pine" % verdict, text),
                                            "--out", md], quiet=False)
                self.assertEqual(report["verdict"], verdict)
                self.assertTrue(os.path.isfile(md), "--out must write the Markdown report")
                with open(md, encoding="utf-8") as f:
                    content = f.read()
                plain = _plain(content)
                m = _VERDICT_RE.search(plain)
                self.assertIsNotNone(m, "no verdict line in report:\n%s" % content[:600])
                self.assertEqual(m.group(1) or m.group(2), verdict)
                lines_before = [ln for ln in plain[:m.start()].splitlines() if ln.strip()]
                self.assertLessEqual(len(lines_before), 3,
                                     "verdict must come first (after the title)")
                # the report is also printed on stdout when not --quiet
                self.assertIn(content.strip()[:300], proc.stdout)

    def test_quiet_suppresses_stdout_report(self):
        md = self.path("quiet.md")
        report, proc = self.run_ok(["--pine", self.pine("leak.pine", PINE_LOOKAHEAD), "--out", md])
        with open(md, encoding="utf-8") as f:
            content = f.read()
        self.assertTrue(content.strip())
        self.assertNotIn(content.strip()[:200], proc.stdout)
        self.assertIsNone(_VERDICT_RE.search(_plain(proc.stdout)))

    def test_report_groups_fail_warn_info_and_lists_not_checked(self):
        bars = make_bars(300, seed=3)
        chart = write_chart(self.path("honest.csv"), bars, honest_columns(bars))
        pine = self.pine("mixed.pine", PINE_LOOKAHEAD + "age = (timenow - time) / 60000\nplot(age)\n")
        md = self.path("mixed.md")
        report, _ = self.run_ok(["--chart", chart, "--pine", pine, "--tick", "0.1", "--out", md])
        self.assertEqual(report["verdict"], "FAIL")
        with open(md, encoding="utf-8") as f:
            content = _plain(f.read())
        firsts = {}
        for sev in SEVERITIES:
            fs = [f for f in report["findings"] if f["severity"] == sev]
            self.assertTrue(fs, "fixture should produce %s findings:\n%s" % (sev, self.summary(report)))
            title = _plain(fs[0]["title"]).strip()
            pos = content.find(title)
            self.assertGreaterEqual(pos, 0, "title %r not found in report" % title)
            firsts[sev] = pos
        self.assertLess(firsts["FAIL"], firsts["WARN"])
        self.assertLess(firsts["WARN"], firsts["INFO"])
        self.assertIn("not checked", content.lower())

    def test_properties_checklist_always_present(self):
        bars = make_bars(200, seed=4)
        chart = write_chart(self.path("c.csv"), bars, honest_columns(bars))
        trades = write_trades_csv(self.path("t.csv"),
                                  build_trades(make_bars(800, seed=31), ["honest"] * 12))
        for label, args in (("chart", ["--chart", chart]),
                            ("pine", ["--pine", self.pine("c.pine", PINE_CLEAN)]),
                            ("trades", ["--trades", trades])):
            with self.subTest(input=label):
                report, _ = self.run_ok(args + ["--tick", "0.1"])
                fs = self.assertHas(report, "PROPERTIES_CHECKLIST", "INFO")
                self.assertIn("on bar close", finding_text(fs[0]).lower())


# ==========================================================================
# Chart export parsing and data checks
# ==========================================================================

class TestChartParsing(ToolTestCase):

    def test_iso_and_unix_times_give_same_findings(self):
        bars, cols = behaviour_fixture()
        iso = write_chart(self.path("iso.csv"), bars, cols)
        unix = write_chart(self.path("unix.csv"), bars, cols, time_fmt="unix",
                           ohlc_names=("Open", "High", "Low", "Close"))
        r_iso, _ = self.run_ok(["--chart", iso, "--tick", "0.1"])
        r_unix, _ = self.run_ok(["--chart", unix, "--tick", "0.1"])
        for r in (r_iso, r_unix):
            ds = self.assertHas(r, "DATA_SUMMARY", "INFO")
            self.assertIn(len(bars), ints_in(ds[0]["evidence"]), "row count missing from DATA_SUMMARY")
            self.assertHasNot(r, "DATA_GAPS")
            self.assertHasNot(r, "DATA_DUPLICATE_TIMES")

        def key(r):
            return sorted((f["id"], f["severity"], f.get("column") or "")
                          for f in r["findings"] if f["severity"] != "INFO")
        self.assertEqual(key(r_iso), key(r_unix))
        self.assertHas(r_unix, "BEHAVIOUR_CHANGE", column="FGF buy allowed")

    def test_quoted_header_with_comma_and_duplicate_names(self):
        bars, _ = behaviour_fixture()
        n = len(bars)
        closes = [b["c"] for b in bars]
        level = [closes[i] if i % 10 < 8 else closes[i] + 7.0 + (i % 5) for i in range(n)]
        sig1 = [1 if i % 10 == 3 else 0 for i in range(n)]
        sig2 = [0] * n
        for i in range(402, n - 1, 17):
            sig2[i] = 1
        cols = [("1m P, filter", level), ("Signal", sig1), ("Signal", sig2)]
        chart = write_chart(self.path("dup.csv"), bars, cols)
        with open(chart, encoding="utf-8") as f:
            self.assertIn('"1m P, filter"', f.readline())
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        cols_f = self.assertHas(report, "COLUMNS", "INFO")
        text = finding_text(cols_f[0])
        self.assertIn("1m P, filter", text)
        self.assertIn("Signal #2", text)
        self.assertHas(report, "LEVEL_EQUALS_CLOSE", "WARN", column="1m P, filter")
        self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column="Signal #2")
        bad = [f for f in self.findings(report, "BEHAVIOUR_CHANGE") if f.get("column") == "Signal"]
        self.assertFalse(bad, "the constant-rate first 'Signal' column must not be flagged")

    def test_rows_out_of_order_are_sorted(self):
        bars, cols = behaviour_fixture()
        chart = write_chart(self.path("reversed.csv"), bars, cols, reverse=True)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHas(report, "BEHAVIOUR_CHANGE", column="FGF buy allowed")
        self.assertHasNot(report, "DATA_GAPS")
        self.assertHasNot(report, "DATA_DUPLICATE_TIMES")
        ds = self.assertHas(report, "DATA_SUMMARY", "INFO")
        self.assertIn(len(bars), ints_in(ds[0]["evidence"]))

    def test_data_summary_auto_tick_from_ohlc_decimals(self):
        bars = make_bars(150, seed=8, start_price=2650.0, dec=2, base_range=3.0)
        chart = write_chart(self.path("xau.csv"), bars, dec=2)
        report, _ = self.run_ok(["--chart", chart])
        ds = self.assertHas(report, "DATA_SUMMARY", "INFO")
        ev = ds[0]["evidence"]
        self.assertIn(150, ints_in(ev))
        ticks = numbers_in(ev, r"tick")
        self.assertTrue(ticks, "DATA_SUMMARY evidence should report the tick used: %r" % ev)
        self.assertTrue(any(abs(t - 0.01) < 1e-9 for t in ticks), "tick should be 0.01, got %r" % ticks)

    def test_explicit_tick_is_used(self):
        bars = make_bars(150, seed=8)
        chart = write_chart(self.path("btc.csv"), bars)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.5"])
        ds = self.assertHas(report, "DATA_SUMMARY", "INFO")
        ticks = numbers_in(ds[0]["evidence"], r"tick")
        self.assertTrue(any(abs(t - 0.5) < 1e-9 for t in ticks), "tick should be 0.5, got %r" % ticks)

    def test_data_gaps_warn(self):
        bars = make_bars(300, seed=9)
        kept = [b for i, b in enumerate(bars) if i not in (100, 101, 102, 200)]
        chart = write_chart(self.path("gaps.csv"), kept)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHas(report, "DATA_GAPS", "WARN")
        self.assertHasNot(report, "DATA_DUPLICATE_TIMES")

    def test_data_duplicate_times_warn(self):
        bars = make_bars(300, seed=9)
        dup = bars[:150] + [dict(bars[149])] + bars[150:]
        chart = write_chart(self.path("dups.csv"), dup)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHas(report, "DATA_DUPLICATE_TIMES", "WARN")

    def test_last_row_excluded_info(self):
        bars = make_bars(200, seed=10)
        chart = write_chart(self.path("c.csv"), bars, honest_columns(bars))
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHas(report, "DATA_LAST_ROW_EXCLUDED", "INFO")

    def test_columns_classification(self):
        bars = make_bars(500, seed=3)
        cols = honest_columns(bars)
        chart = write_chart(self.path("c.csv"), bars, cols, missing=("", "NaN", "nan"))
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        cf = self.assertHas(report, "COLUMNS", "INFO")
        names = [name for name, _ in cols]
        classes = column_classes(cf[0]["evidence"], names)
        expected = {"Buy signal": "binary", "Signals so far": "counter", "SMA 20": "price_level",
                    "Prev close": "price_level", "Oscillator": "other", "Unused plot": "empty"}
        for name, cls in expected.items():
            self.assertEqual(classes.get(name), cls,
                             "column %r should be %s; COLUMNS evidence: %s"
                             % (name, cls, json.dumps(cf[0]["evidence"])[:1500]))


# ==========================================================================
# Single-export checks: honest chart, behaviour change, levels, spreads
# ==========================================================================

class TestHonestChart(ToolTestCase):

    def test_honest_chart_has_no_fail(self):
        bars = make_bars(500, seed=3)
        chart = write_chart(self.path("honest.csv"), bars, honest_columns(bars))
        report, proc = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertIn(proc.returncode, (0, 1))
        self.assertNoFail(report)
        self.assertHasNot(report, "BEHAVIOUR_CHANGE")
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE")
        self.assertHasNot(report, "FROZEN_SPREAD")
        self.assertHasNot(report, "DATA_GAPS")
        self.assertHasNot(report, "DATA_DUPLICATE_TIMES")
        self.assertFalse([f for f in report["findings"] if f["id"].startswith("S3_")],
                         "S3 profile must only run when the S3 columns exist")
        self.assertHas(report, "DATA_SUMMARY", "INFO")
        self.assertHas(report, "COLUMNS", "INFO")
        self.assertHas(report, "PROPERTIES_CHECKLIST", "INFO")
        self.assertTrue(report["not_checked"])


class TestBehaviourChange(ToolTestCase):

    def test_behaviour_change_detected_near_split(self):
        bars, cols = behaviour_fixture()
        chart = write_chart(self.path("bc.csv"), bars, cols)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        for col in ("FGF buy allowed", "FGD triggers"):
            with self.subTest(column=col):
                fs = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column=col)
                near = [v for v in ints_in(fs[0]["evidence"]) if 380 <= v <= 420]
                self.assertTrue(near, "split row near 400 expected in evidence: %s"
                                % json.dumps(fs[0]["evidence"])[:1500])
        self.assertHasNot(report, "BEHAVIOUR_CHANGE", column="Session flag")

    def test_live_from_at_change_is_reported(self):
        bars, cols = behaviour_fixture()
        chart = write_chart(self.path("bc.csv"), bars, cols)
        live = fmt_wall(bars[400]["t"])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1", "--live-from", live])
        fs = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column="FGF buy allowed")
        dump = json.dumps(fs[0]["evidence"])
        self.assertTrue("live" in dump.lower() or live in dump,
                        "the --live-from split should be reported in the evidence: %s" % dump[:1500])
        self.assertHasNot(report, "BEHAVIOUR_CHANGE", column="Session flag")

    def test_live_from_split_reported_when_scan_is_not_significant(self):
        # 5 events after row 400 of 532 rows: the best scanned split has a raw
        # p ~ 7.7e-4, i.e. ~0.38 after Bonferroni (not significant), while the
        # --live-from split alone has p ~ 8.6e-4 < 0.01.
        bars = make_bars(532, seed=12)
        sell = [0] * 532
        for i in (403, 428, 453, 478, 503):
            sell[i] = 1
        flag = [1 if i % 10 == 3 else 0 for i in range(532)]
        chart = write_chart(self.path("live_only.csv"), bars,
                            [("FGF sell allowed", sell), ("Session flag", flag)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "BEHAVIOUR_CHANGE", column="FGF sell allowed")
        live = fmt_wall(bars[400]["t"])
        report2, _ = self.run_ok(["--chart", chart, "--tick", "0.1", "--live-from", live])
        self.assertHas(report2, "BEHAVIOUR_CHANGE", "WARN", column="FGF sell allowed")
        self.assertHasNot(report2, "BEHAVIOUR_CHANGE", column="Session flag")


class TestLevelsAndSpreads(ToolTestCase):

    def test_level_equals_close_thresholds(self):
        n = 300
        bars = make_bars(n, seed=13)
        c = [b["c"] for b in bars]
        eq70 = [c[i] if i % 10 < 7 else c[i] + 5.0 + (i % 7) for i in range(n)]
        eq30 = [c[i] if i % 10 < 3 else c[i] - 6.0 - (i % 5) for i in range(n)]
        sparse = [None] * n
        for i in range(50, 68):                       # 18 non-missing rows, 12 equal
            sparse[i] = c[i] if i % 3 != 0 else c[i] + 8.0
        half_tick = ["%.2f" % (c[i] + 0.04) if i % 10 < 7 else "%.2f" % (c[i] + 9.0) for i in range(n)]
        one_tick = ["%.1f" % (c[i] + 0.1) if i % 10 < 7 else "%.1f" % (c[i] + 13.0) for i in range(n)]
        cols = [("1m P", eq70), ("Level 30pct", eq30), ("Level sparse", sparse),
                ("Level half tick", half_tick), ("Level one tick", one_tick)]
        chart = write_chart(self.path("lvl.csv"), bars, cols, missing=("", "NaN", "nan"))
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHas(report, "LEVEL_EQUALS_CLOSE", "WARN", column="1m P")
        self.assertHas(report, "LEVEL_EQUALS_CLOSE", "WARN", column="Level half tick")
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE", column="Level 30pct")
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE", column="Level sparse")
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE", column="Level one tick")

    def _bracket_columns(self, bars, width_fn):
        n = len(bars)
        stop = [None] * n
        target = [None] * n
        for s, e in ((40, 49), (100, 109), (160, 169), (220, 229)):
            w = width_fn(s)
            for j in range(s, e + 1):
                stop[j] = bars[s]["c"] - w / 4.0
                target[j] = bars[s]["c"] + 3.0 * w / 4.0
        rows = [j for j in range(n) if stop[j] is not None]
        return [("Stop line", stop), ("Target line", target)], rows

    def test_frozen_spread_detected(self):
        bars = make_bars(300, seed=14)
        cols, rows = self._bracket_columns(bars, lambda s: 400.0)
        self.assertGreater(cv([bars[j]["h"] - bars[j]["l"] for j in rows]), 0.25)
        chart = write_chart(self.path("frozen.csv"), bars, cols)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        fs = self.assertHas(report, "FROZEN_SPREAD", "WARN")
        text = " ".join(finding_text(f) for f in fs)
        self.assertIn("Stop line", text)
        self.assertIn("Target line", text)

    def test_frozen_spread_not_reported_when_spread_follows_range(self):
        bars = make_bars(300, seed=14)
        cols, _rows = self._bracket_columns(bars, lambda s: 4.0 * (bars[s]["h"] - bars[s]["l"]))
        chart = write_chart(self.path("follow.csv"), bars, cols)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "FROZEN_SPREAD")

    def test_frozen_spread_not_reported_when_range_is_constant(self):
        bars = make_bars(300, seed=15, const_range=100.0)
        cols, rows = self._bracket_columns(bars, lambda s: 400.0)
        self.assertLess(cv([bars[j]["h"] - bars[j]["l"] for j in rows]), 0.05)
        chart = write_chart(self.path("const.csv"), bars, cols)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "FROZEN_SPREAD")


# ==========================================================================
# S3 profile (risk-sized scripts)
# ==========================================================================

class TestS3Profile(ToolTestCase):

    def test_s3_hidden_position_and_frozen_atr(self):
        bars, cols, info = build_s3(hidden=True, frozen=True)
        atr, r, c_row = info["atr"], info["r"], info["c_row"]
        self.assertEqual(c_row, 231)
        others = [i for i in range(c_row, len(bars)) if i != r and abs(atr[i] - atr[r]) < 1e-4 * atr[r]]
        self.assertEqual(others, [], "fixture precondition: ATR[r] must be unique")
        chart = write_chart(self.path("s3.csv"), bars, cols)
        report, proc = self.run_ok(["--chart", chart, "--tick", "0.1", "--atr-len", "14",
                                    "--sl-mult", "1", "--tp-mult", "3", "--qty-step", "0.001"])
        self.assertEqual(proc.returncode, 2)

        hp = self.assertHas(report, "S3_HIDDEN_POSITION", "FAIL")
        ev = hp[0]["evidence"]
        size = info["sizes"][420]
        self.assertTrue(any(abs(v - size) <= 0.02 * size for v in numbers_in(ev)),
                        "implied size %.3f expected in evidence: %s" % (size, json.dumps(ev)[:1500]))
        lo, hi = info["hidden"]
        self.assertTrue(any(lo < v <= hi for v in ints_in(ev)),
                        "example rows inside the hidden segment expected: %s" % json.dumps(ev)[:1500])

        fa = self.assertHas(report, "S3_FROZEN_ATR", "WARN")
        self.assertIn(r, ints_in(fa[0]["evidence"]),
                      "the row whose ATR matches the frozen width (%d) must be reported: %s"
                      % (r, json.dumps(fa[0]["evidence"])[:1500]))
        self.assertHas(report, "S3_EQUITY", "INFO")

    def test_s3_equity_values(self):
        bars, cols, info = build_s3(hidden=True, frozen=True)
        chart = write_chart(self.path("s3.csv"), bars, cols)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        eq = self.assertHas(report, "S3_EQUITY", "INFO")
        nums = numbers_in(eq[0]["evidence"])
        E, c_row = info["E"], info["c_row"]
        conv = E[c_row:-1]
        for label, value in (("first converged", E[c_row]), ("max", max(conv)), ("min", min(conv))):
            self.assertTrue(any(abs(v - value) <= 0.51 for v in nums),
                            "%s equity %.2f expected in S3_EQUITY evidence: %s"
                            % (label, value, json.dumps(eq[0]["evidence"])[:1500]))

    def test_s3_honest_profile_has_no_hidden_position_or_frozen_atr(self):
        bars, cols, _info = build_s3(hidden=False, frozen=False)
        chart = write_chart(self.path("s3_ok.csv"), bars, cols)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHas(report, "S3_EQUITY", "INFO")
        self.assertHasNot(report, "S3_HIDDEN_POSITION")
        self.assertHasNot(report, "S3_FROZEN_ATR")
        self.assertNoFail(report)


# ==========================================================================
# Two exports (repaint comparison)
# ==========================================================================

class TestRepaintCompare(ToolTestCase):

    def _exports(self, mutate=None, a_range=(0, 300), b_range=(50, 350)):
        bars = make_bars(350, seed=21)
        closes = [b["c"] for b in bars]
        buy = [1 if i % 9 == 4 else 0 for i in range(350)]
        osc = [round(50.0 + 20.0 * math.sin(i / 7.0), 6) for i in range(350)]
        lvl = sma(closes, 20)
        a0, a1 = a_range
        b0, b1 = b_range
        a_bars = [dict(b) for b in bars[a0:a1]]
        a_buy, a_osc, a_lvl = buy[a0:a1], osc[a0:a1], lvl[a0:a1]
        # the last candle of the first export was still forming
        last = a_bars[-1]
        last["c"] = _q(last["c"] + 37.0, 1)
        last["h"] = max(last["h"], last["c"])
        a_buy[-1] = 1 - a_buy[-1]
        a_osc[-1] = a_osc[-1] + 5.0
        if mutate:
            mutate(a0, a_buy, a_osc)
        names = ("FGF buy allowed", "Oscillator", "Level")
        a = write_chart(self.path("before.csv"), a_bars, list(zip(names, (a_buy, a_osc, a_lvl))))
        b = write_chart(self.path("after.csv"), bars[b0:b1],
                        list(zip(names, (buy[b0:b1], osc[b0:b1], lvl[b0:b1]))))
        return a, b

    def test_identical_except_last_row_has_no_fail(self):
        a, b = self._exports()
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        self.assertNoFail(report)
        rc = self.assertHas(report, "REPAINT_COMPARE", "INFO")
        # rows 50..298 overlap once the last row of each export is dropped
        self.assertTrue(249 in ints_in(rc[0]["evidence"]) or "249" in rc[0]["title"],
                        "expected 249 overlapping candles: %s" % finding_text(rc[0])[:1500])
        self.assertHas(report, "DATA_LAST_ROW_EXCLUDED", "INFO")

    def _live_mutation(self, a0, a_buy, a_osc):
        for row in (260, 275, 290):          # live showed 1, history recalculated to 0
            self.assertEqual(a_buy[row - a0], 0)
            a_buy[row - a0] = 1

    def test_binary_column_differs_is_fail(self):
        # the exports start at different times (rows 0 and 50), so --live-from is
        # needed: history-in-both rows just before it match, live rows differ
        a, b = self._exports(self._live_mutation)
        live = fmt_wall(make_bars(350, seed=21)[250]["t"])
        report, proc = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1",
                                    "--live-from", live])
        self.assertEqual(proc.returncode, 2)
        rc = self.assertHas(report, "REPAINT_COMPARE", "FAIL")
        self.assertIn("FGF buy allowed", finding_text(rc[0]))

    def test_binary_column_differs_same_start_is_fail_without_live_from(self):
        a, b = self._exports(self._live_mutation, a_range=(0, 300), b_range=(0, 350))
        report, proc = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        self.assertEqual(proc.returncode, 2)
        self.assertHas(report, "REPAINT_COMPARE", "FAIL")

    def test_binary_column_differs_moved_start_without_live_from_is_warn(self):
        a, b = self._exports(self._live_mutation)
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        rc = self.assertHas(report, "REPAINT_COMPARE", "WARN")
        self.assertIn("--live-from", rc[0]["detail"])
        self.assertHasNot(report, "REPAINT_COMPARE", severity="FAIL")

    def test_other_column_differs_is_warn(self):
        def mutate(a0, a_buy, a_osc):
            for row in (120, 200, 250):
                a_osc[row - a0] = a_osc[row - a0] + 3.5
        a, b = self._exports(mutate)
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        rc = self.assertHas(report, "REPAINT_COMPARE", "WARN")
        self.assertIn("Oscillator", finding_text(rc[0]))
        self.assertHasNot(report, "REPAINT_COMPARE", severity="FAIL")

    def test_no_overlap_is_info(self):
        a, b = self._exports(a_range=(0, 150), b_range=(200, 350))
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        self.assertHas(report, "REPAINT_COMPARE", "INFO")
        self.assertHasNot(report, "REPAINT_COMPARE", severity="FAIL")
        self.assertHasNot(report, "REPAINT_COMPARE", severity="WARN")


# ==========================================================================
# Trades export
# ==========================================================================

class TestTrades(ToolTestCase):

    def chart(self, seed=31, n=800):
        bars = make_bars(n, seed=seed)
        sig = [1 if i % 10 == 3 else 0 for i in range(n)]
        path = write_chart(self.path("chart_%d.csv" % seed), bars, [("Buy signal", sig)])
        return bars, path

    def suspect_kinds(self):
        return ["extreme" if t % 5 in (0, 2) else "loss_open" for t in range(30)]

    def test_honest_trades_old_layout(self):
        bars, chart = self.chart()
        trades = build_trades(bars, ["honest"] * 30)
        tpath = write_trades_csv(self.path("old.csv"), trades, layout="old")
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        for fid in ("FILLS_AT_EXTREMES", "PROFIT_FROM_SUSPECT_FILLS", "FILLS_OUTSIDE_RANGE",
                    "FILLS_MID_CANDLE", "SAME_CANDLE_ROUND_TRIPS"):
            self.assertHasNot(report, fid)
        ts = self.assertHas(report, "TRADES_SUMMARY", "INFO")
        self.assertIn(30, ints_in(ts[0]["evidence"]))

    def test_honest_trades_new_layout_with_open_trade(self):
        bars, chart = self.chart()
        trades = build_trades(bars, ["honest"] * 30)
        last = bars[-1]
        entry_bar = bars[-6]
        trades.append({"side": "long", "et": entry_bar["t"], "ep": entry_bar["o"],
                       "xt": last["t"], "xp": last["c"], "qty": 0.05, "open": True,
                       "kind": "open", "profit": round((last["c"] - entry_bar["o"]) * 0.05, 2)})
        tpath = write_trades_csv(self.path("new.csv"), trades, layout="new")
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        for fid in ("FILLS_AT_EXTREMES", "FILLS_OUTSIDE_RANGE", "FILLS_MID_CANDLE",
                    "SAME_CANDLE_ROUND_TRIPS"):
            self.assertHasNot(report, fid)
        self.assertHas(report, "TRADES_SUMMARY", "INFO")

    def test_entries_at_extremes_fail_in_both_layouts(self):
        bars, chart = self.chart()
        trades = build_trades(bars, self.suspect_kinds())
        suspect = sum(t["profit"] for t in trades if t["kind"] == "extreme")
        rest = sum(t["profit"] for t in trades if t["kind"] != "extreme")
        self.assertGreater(suspect + rest, 0, "fixture precondition: net profit > 0")
        self.assertLess(rest, 0, "fixture precondition: net without suspect trades <= 0")
        self.assertTrue(all(t["profit"] <= 0 for t in trades if t["kind"] != "extreme"))
        for layout in ("old", "new"):
            with self.subTest(layout=layout):
                tpath = write_trades_csv(self.path("susp_%s.csv" % layout), trades, layout=layout)
                report, proc = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
                self.assertEqual(proc.returncode, 2)
                self.assertHas(report, "FILLS_AT_EXTREMES", "FAIL")
                self.assertHas(report, "PROFIT_FROM_SUSPECT_FILLS", "FAIL")
                self.assertHasNot(report, "FILLS_OUTSIDE_RANGE")
                self.assertHasNot(report, "SAME_CANDLE_ROUND_TRIPS")
                self.assertHasNot(report, "FILLS_MID_CANDLE")

    def test_same_candle_round_trips_warn(self):
        bars, chart = self.chart()
        kinds = ["same_loss" if t % 5 in (0, 2) else "win_open" for t in range(30)]
        trades = build_trades(bars, kinds)
        self.assertTrue(all(t["profit"] < 0 for t in trades if t["kind"] == "same_loss"))
        self.assertTrue(all(t["profit"] > 0 for t in trades if t["kind"] == "win_open"))
        tpath = write_trades_csv(self.path("same.csv"), trades, layout="new")
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertHas(report, "SAME_CANDLE_ROUND_TRIPS", "WARN")
        # the same-candle trades all lose, so they cannot be the source of the profit
        self.assertHasNot(report, "PROFIT_FROM_SUSPECT_FILLS")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")
        self.assertHasNot(report, "FILLS_OUTSIDE_RANGE")

    def test_fills_outside_range_price_offset(self):
        bars, chart = self.chart()
        trades = build_trades(bars, ["honest"] * 20)
        for t in trades:
            t["ep"] += 1000.0
            t["xp"] += 1000.0
        tpath = write_trades_csv(self.path("offset.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertHas(report, "FILLS_OUTSIDE_RANGE", "WARN")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")

    def test_fills_with_no_candle(self):
        bars, chart = self.chart()
        trades = build_trades(bars, ["honest"] * 20)
        for t in trades:
            t["et"] += 30 * 86400
            t["xt"] += 30 * 86400
        tpath = write_trades_csv(self.path("late.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertHas(report, "FILLS_OUTSIDE_RANGE", "WARN")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")

    def test_slip_ticks_sets_the_open_tolerance(self):
        bars, chart = self.chart()
        trades = build_trades(bars, ["open_tick"] * 20)
        tpath = write_trades_csv(self.path("tick.csv"), trades)
        # default --slip-ticks 1: |price-open| = 1 tick <= 1.5 ticks -> at the open
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertHasNot(report, "FILLS_MID_CANDLE")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")
        # --slip-ticks 0: tolerance 0.5 tick -> mid-candle entries
        report0, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1",
                                  "--slip-ticks", "0"])
        self.assertHas(report0, "FILLS_MID_CANDLE", "WARN")
        self.assertHasNot(report0, "FILLS_AT_EXTREMES")

    def test_trades_only_without_chart(self):
        bars, _chart = self.chart()
        trades = build_trades(bars, self.suspect_kinds())
        tpath = write_trades_csv(self.path("only.csv"), trades)
        report, _ = self.run_ok(["--trades", tpath])
        ts = self.assertHas(report, "TRADES_SUMMARY", "INFO")
        self.assertIn(30, ints_in(ts[0]["evidence"]))
        for fid in ("FILLS_AT_EXTREMES", "FILLS_MID_CANDLE", "FILLS_OUTSIDE_RANGE"):
            self.assertHasNot(report, fid)
        self.assertTrue(report["not_checked"])

    def test_xlsx_trades(self):
        try:
            import openpyxl  # noqa: F401
        except ImportError:
            self.skipTest("openpyxl not installed")
        bars, chart = self.chart()
        trades = build_trades(bars, self.suspect_kinds())
        xpath = write_trades_xlsx(self.path("trades.xlsx"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", xpath, "--tick", "0.1"])
        ts = self.assertHas(report, "TRADES_SUMMARY", "INFO")
        self.assertIn(30, ints_in(ts[0]["evidence"]))
        self.assertHas(report, "FILLS_AT_EXTREMES", "FAIL")
        self.assertHas(report, "PROFIT_FROM_SUSPECT_FILLS", "FAIL")


# ==========================================================================
# Pine static scan
# ==========================================================================

class TestPine(ToolTestCase):

    def scan(self, text, name="s.pine"):
        report, _ = self.run_ok(["--pine", self.pine(name, text)])
        return report

    def test_lookahead_on_without_offset_fails(self):
        report = self.scan(PINE_LOOKAHEAD)
        fs = self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
        self.assertIn(3, ints_in(fs[0]["evidence"]), "1-based line number 3 expected")
        self.assertIn("request.security", finding_text(fs[0]))

    def test_lookahead_multiline_and_multiple_calls(self):
        report = self.scan(PINE_LOOKAHEAD_MULTI)
        fs = self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
        lines = set()
        for f in fs:
            lines |= ints_in(f["evidence"])
        self.assertIn(3, lines)
        self.assertTrue(4 in lines or 5 in lines, "the multi-line call (lines 4-5) must be found")

    def test_lookahead_variants(self):
        variants = {
            "positional": PINE_HEAD + 'h = request.security(syminfo.tickerid, "60", close, '
                                      'barmerge.gaps_off, barmerge.lookahead_on)\nplot(h)\n',
            "lookahead_true": PINE_HEAD + 'h = request.security(syminfo.tickerid, "60", close, '
                                          'lookahead=true)\nplot(h)\n',
            "old_security": '//@version=3\nstrategy("Old", overlay=true)\n'
                            'h = security(tickerid, "60", close, lookahead=barmerge.lookahead_on)\nplot(h)\n',
        }
        for name, text in variants.items():
            with self.subTest(variant=name):
                report = self.scan(text, name + ".pine")
                fs = self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
                self.assertIn(3, ints_in(fs[0]["evidence"]))

    def test_lookahead_with_history_offset_not_flagged(self):
        variants = {
            "close1": PINE_HEAD + 'd = request.security(syminfo.tickerid, "D", close[1], '
                                  'lookahead = barmerge.lookahead_on)\nplot(d)\n',
            "tuple": PINE_HEAD + '[h1, l1] = request.security(syminfo.tickerid, "D", [high[1], low[1]], '
                                 'lookahead = barmerge.lookahead_on)\nplot(h1)\n',
            "close2": PINE_HEAD + 'd = request.security(syminfo.tickerid, "240", close[2], '
                                  'lookahead=barmerge.lookahead_on)\nplot(d)\n',
        }
        for name, text in variants.items():
            with self.subTest(variant=name):
                report = self.scan(text, name + ".pine")
                self.assertHasNot(report, "PINE_LOOKAHEAD_NO_OFFSET")
                self.assertHasNot(report, "PINE_HTF_REPAINT")

    def test_lookahead_through_user_function(self):
        no_offset = PINE_HEAD + "rawClose() => close\n" \
            'a = request.security(syminfo.tickerid, "60", rawClose(), lookahead = barmerge.lookahead_on)\nplot(a)\n'
        report = self.scan(no_offset, "fn_raw.pine")
        self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET")       # FAIL, or WARN when unsure
        with_offset = PINE_HEAD + "prevClose() => close[1]\n" \
            'a = request.security(syminfo.tickerid, "60", prevClose(), lookahead = barmerge.lookahead_on)\nplot(a)\n'
        report2 = self.scan(with_offset, "fn_prev.pine")
        self.assertHasNot(report2, "PINE_LOOKAHEAD_NO_OFFSET", severity="FAIL")

    def test_commented_code_does_not_trigger(self):
        text = (PINE_HEAD
                + '// htf = request.security(syminfo.tickerid, "60", close, lookahead = barmerge.lookahead_on)\n'
                + 'x = ta.sma(close, 10) // was request.security(syminfo.tickerid, "60", close, '
                  'lookahead = barmerge.lookahead_on)\n'
                + '// timenow is not used, nor calc_on_every_tick=true\n'
                + 'plot(x)\n')
        report = self.scan(text)
        for fid in ("PINE_LOOKAHEAD_NO_OFFSET", "PINE_HTF_REPAINT", "PINE_TIMENOW", "PINE_LOWER_TF"):
            self.assertHasNot(report, fid)
        self.assertHasNot(report, "PINE_CALC_FLAGS", severity="WARN")

    def test_double_slash_inside_string_is_not_a_comment(self):
        text = PINE_HEAD + ('h = request.security(input.symbol("BINANCE:BTCUSDT", "Pair // main"), "60", '
                            'close, lookahead = barmerge.lookahead_on)\nplot(h)\n')
        report = self.scan(text)
        self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")

    def test_calc_flags_warn(self):
        variants = {
            "every_tick": '//@version=5\nstrategy("Tick", overlay=true, calc_on_every_tick=true)\nplot(close)\n',
            "order_fills_multiline": '//@version=5\nstrategy("Fills", overlay=true,\n'
                                     '     calc_on_order_fills = true)\nplot(close)\n',
        }
        for name, text in variants.items():
            with self.subTest(variant=name):
                report = self.scan(text, name + ".pine")
                self.assertHas(report, "PINE_CALC_FLAGS", "WARN")

    def test_clean_strategy_has_no_calc_flags_warning(self):
        report = self.scan(PINE_CLEAN)
        self.assertHasNot(report, "PINE_CALC_FLAGS", severity="WARN")
        self.assertHasNot(report, "PINE_CALC_FLAGS", severity="FAIL")

    def test_lower_timeframe_requests_warn(self):
        variants = {
            "security_lower_tf": PINE_HEAD + 'ltf = request.security_lower_tf(syminfo.tickerid, "1", close)\n'
                                             'plot(array.size(ltf))\n',
            "input_default_1m": PINE_HEAD + 'fgfTf = input.timeframe("1", "Filter timeframe")\n'
                                            'dir1 = request.security(syminfo.tickerid, fgfTf, close > open ? 1 : -1)\n'
                                            'plot(dir1)\n',
            "literal_seconds": PINE_HEAD + 's5 = request.security(syminfo.tickerid, "5S", close)\nplot(s5)\n',
        }
        for name, text in variants.items():
            with self.subTest(variant=name):
                report = self.scan(text, name + ".pine")
                self.assertHas(report, "PINE_LOWER_TF", "WARN")

    def test_htf_without_lookahead_or_offset_may_repaint(self):
        report = self.scan(PINE_HEAD + 'd = request.security(syminfo.tickerid, "D", close)\nplot(d)\n')
        self.assertHas(report, "PINE_HTF_REPAINT", "WARN")
        self.assertHasNot(report, "PINE_LOOKAHEAD_NO_OFFSET")

    def test_chart_timeframe_requests_not_flagged_as_htf_repaint(self):
        text = (PINE_HEAD
                + 'p = request.security(syminfo.tickerid, timeframe.period, close)\n'
                + 'q = request.security(syminfo.tickerid, "", close)\nplot(p + q)\n')
        report = self.scan(text)
        self.assertHasNot(report, "PINE_HTF_REPAINT")

    def test_timenow_warn(self):
        report = self.scan(PINE_TIMENOW)
        fs = self.assertHas(report, "PINE_TIMENOW", "WARN")
        line_no = PINE_TIMENOW.splitlines().index("age = (timenow - time) / 60000") + 1
        self.assertIn(line_no, ints_in(fs[0]["evidence"]))

    def test_realtime_branch_info(self):
        text = PINE_HEAD + "varip int ticks = 0\nif barstate.isrealtime\n    ticks += 1\nplot(ticks)\n"
        report = self.scan(text)
        self.assertHas(report, "PINE_REALTIME_BRANCH", "INFO")

    def test_long_code_line_is_trimmed(self):
        pad = " + ".join(["0.0 * open"] * 40)
        line = ('htf = request.security(syminfo.tickerid, "60", close, lookahead = barmerge.lookahead_on) + '
                + pad)
        self.assertGreater(len(line), 300)
        report = self.scan(PINE_HEAD + line + "\nplot(htf)\n")
        fs = self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
        long_strings = [s for f in fs for s in strings_in(f["evidence"]) if len(s) > 165]
        self.assertEqual(long_strings, [], "code lines in evidence must be trimmed to 160 characters")
        self.assertIn("request.security", finding_text(fs[0]))


# ==========================================================================
# Integration additions (checks added or narrowed after the first build)
# ==========================================================================

class TestIntegrationAdditions(ToolTestCase):

    # -- behaviour change: buy/sell permission pair tested together ---------
    def test_buy_sell_pair_is_tested_together(self):
        # The user's real case: 0 permissions at 456 historical closes, then
        # 5 sells and 1 buy. Neither side alone survives the split scan; the
        # pair does (adjusted p ~ 0.003).
        n = 532
        bars = make_bars(n, seed=21)
        buy = [0] * n
        sell = [0] * n
        buy[507] = 1
        for i in (456, 461, 490, 494, 514):
            sell[i] = 1
        flag = [1 if i % 10 == 3 else 0 for i in range(n)]
        chart = write_chart(self.path("pair.csv"), bars,
                            [("FGF buy allowed", buy), ("FGF sell allowed", sell), ("Session flag", flag)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "BEHAVIOUR_CHANGE", column="FGF buy allowed")
        self.assertHasNot(report, "BEHAVIOUR_CHANGE", column="FGF sell allowed")
        self.assertHasNot(report, "BEHAVIOUR_CHANGE", column="Session flag")
        pair = [f for f in report["findings"] if f["id"] == "BEHAVIOUR_CHANGE"
                and "FGF buy allowed" in finding_text(f) and "FGF sell allowed" in finding_text(f)]
        self.assertEqual(len(pair), 1, self.summary(report))
        self.assertEqual(pair[0]["severity"], "WARN")
        self.assertIn(6, ints_in(pair[0]["evidence"]), "6 events expected in the evidence")
        self.assertTrue([v for v in ints_in(pair[0]["evidence"]) if 440 <= v <= 470])

    def test_pair_not_reported_when_one_side_never_fires(self):
        n = 600
        bars = make_bars(n, seed=22)
        buy = [0] * n
        sell = [1 if i >= 450 else 0 for i in range(n)]
        chart = write_chart(self.path("pair0.csv"), bars, [("Zone buy", buy), ("Zone sell", sell)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        fs = [f for f in report["findings"] if f["id"] == "BEHAVIOUR_CHANGE"]
        self.assertEqual(len(fs), 1, self.summary(report))
        self.assertEqual(fs[0].get("column"), "Zone sell")

    # -- COLUMNS: plots that start late -------------------------------------
    def test_columns_start_late_listed(self):
        n = 400
        bars = make_bars(n, seed=23)
        late = [None] * 100 + [round(50 + 10 * math.sin(i / 4.0), 4) for i in range(100, n)]
        sparse = [None] * n
        for i in range(150, n, 25):
            sparse[i] = bars[i]["c"] - 300.0
        chart = write_chart(self.path("late.csv"), bars, [("1s AMVI", late), ("Long SL", sparse)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        cf = self.assertHas(report, "COLUMNS", "INFO")
        ev = cf[0]["evidence"]
        self.assertIn("start_late", ev, json.dumps(ev)[:1500])
        self.assertIn("1s AMVI", ev["start_late"])
        self.assertIn(100, ints_in(ev["start_late"]["1s AMVI"]))
        self.assertNotIn("Long SL", ev["start_late"], "sparse plots start late by design")

    # -- trades: same-candle bracket fills are WARN, not FAIL ---------------
    def test_same_candle_bracket_profit_is_warn_not_fail(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        kinds = ["same_win" if k % 5 in (0, 3) else "loss_open" for k in range(30)]
        trades = build_trades(bars, kinds)
        tpath = write_trades_csv(self.path("t.csv"), trades)
        report, proc = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        self.assertEqual(proc.returncode, 1)
        self.assertHas(report, "SAME_CANDLE_ROUND_TRIPS", "WARN")
        self.assertHas(report, "PROFIT_FROM_SUSPECT_FILLS", "WARN")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")

    def test_few_same_candle_winners_are_not_suspect(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        kinds = ["same_win" if k in (3, 11, 19, 27) else ("win_open" if k % 2 else "loss_open")
                 for k in range(30)]
        trades = build_trades(bars, kinds)
        tpath = write_trades_csv(self.path("t.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        self.assertHasNot(report, "SAME_CANDLE_ROUND_TRIPS")
        self.assertHasNot(report, "PROFIT_FROM_SUSPECT_FILLS")

    # -- Pine: compound expressions, chart timeframe, parameters ------------
    def scan(self, text, name="s.pine"):
        report, _ = self.run_ok(["--pine", self.pine(name, text)])
        return report

    def test_compound_expression_needs_every_operand_shifted(self):
        leaks = {
            "change": "close - close[1]",
            "compare": "close > open[1]",
            "range": "high - low[1]",
            "builtin_mixed": "math.max(high[1], close)",
            "atr": "ta.atr(14)",
        }
        for name, expr in leaks.items():
            with self.subTest(leak=name):
                report = self.scan(PINE_HEAD + 'x = request.security(syminfo.tickerid, "D", %s, '
                                   'lookahead = barmerge.lookahead_on)\nplot(x)\n' % expr, name + ".pine")
                self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
        safe = {
            "mid": "(high[1] + low[1]) / 2",
            "open_ok": "close[1] > open",
            "sma_of_shifted": "ta.sma(close[1], 20)",
            "ternary": "close[1] > close[2] ? 1 : -1",
            "nz_exp": "nz(close[1], 0) + 1e-5",
        }
        for name, expr in safe.items():
            with self.subTest(safe=name):
                report = self.scan(PINE_HEAD + 'x = request.security(syminfo.tickerid, "D", %s, '
                                   'lookahead = barmerge.lookahead_on)\nplot(x)\n' % expr, name + ".pine")
                self.assertHasNot(report, "PINE_LOOKAHEAD_NO_OFFSET")

    def test_chart_timeframe_lookahead_not_flagged(self):
        text = (PINE_HEAD
                + 'p = request.security(syminfo.tickerid, timeframe.period, close, lookahead = barmerge.lookahead_on)\n'
                + 'q = request.security(ticker.heikinashi(syminfo.tickerid), "", close, '
                  'lookahead = barmerge.lookahead_on)\nplot(p + q)\n')
        report = self.scan(text)
        self.assertHasNot(report, "PINE_LOOKAHEAD_NO_OFFSET")
        self.assertHasNot(report, "PINE_HTF_REPAINT")

    def test_function_parameter_traced_to_call_sites(self):
        ok = (PINE_HEAD + "f(src) =>\n"
              '    request.security(syminfo.tickerid, "D", src, lookahead = barmerge.lookahead_on)\n'
              "a = f(close[1])\nplot(a)\n")
        self.assertHasNot(self.scan(ok, "param_ok.pine"), "PINE_LOOKAHEAD_NO_OFFSET")
        leak = (PINE_HEAD + "g(src) =>\n"
                '    request.security(syminfo.tickerid, "W", src, lookahead = barmerge.lookahead_on)\n'
                "b = g(close)\nplot(b)\n")
        report = self.scan(leak, "param_leak.pine")
        fs = self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
        self.assertIn(4, ints_in(fs[0]["evidence"]))



# ==========================================================================
# Regression tests for the adversarial review (one or more per fix)
# ==========================================================================

def extreme_entry_trades(bars, n, mode="fav", offset_ticks=0, dec=1, start=30, step=7, qty=0.05):
    """n trades, sides alternating long/short, each entering at its candle's
    low or high and exiting at the next candle's open.

    mode 'fav':   long at the low, short at the high (the candle's best price)
    mode 'unfav': long at the high, short at the low (the worst price)
    offset_ticks moves the entry that many ticks inside the candle (slippage).
    The candle's open and close are kept >= 10 ticks away from the entry."""
    tick = 10.0 ** -dec
    out = []
    i, k = start, 0
    while len(out) < n:
        if i >= len(bars) - 3:
            raise RuntimeError("fixture ran out of candles")
        b = bars[i]
        side = "long" if k % 2 == 0 else "short"
        at_low = (side == "long") == (mode == "fav")
        if at_low:
            ep = _q(b["l"] + offset_ticks * tick, dec)
            ok = b["o"] - ep >= 10 * tick and b["c"] - ep >= 10 * tick
        else:
            ep = _q(b["h"] - offset_ticks * tick, dec)
            ok = ep - b["o"] >= 10 * tick and ep - b["c"] >= 10 * tick
        if not ok:
            i += 1
            continue
        x = bars[i + 1]
        d = 1 if side == "long" else -1
        out.append({"side": side, "et": b["t"], "ep": ep, "xt": x["t"], "xp": x["o"], "qty": qty,
                    "kind": "extreme", "profit": round(d * (x["o"] - ep) * qty, 2)})
        i += step
        k += 1
    return out


def write_trades_fmt(path, trades, cellfmt=lambda c, idx: c, delim=","):
    """New-layout list of trades whose numeric cells (price onwards) pass
    through cellfmt(cell_text, column_index)."""
    rows = _trade_rows(trades, "new")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=delim)
        w.writerow(NEW_TRADES_HEADER)
        for r in rows:
            w.writerow([str(c) for c in r[:4]] + [cellfmt(str(c), j) for j, c in enumerate(r[4:], 4)])
    return path


class TestReviewRegressions(ToolTestCase):

    def scan(self, text, name="s.pine"):
        report, _ = self.run_ok(["--pine", self.pine(name, text)])
        return report

    # -- #1 input.source / v4 input(close) are price series, not constants ----
    def test_input_source_default_close_with_lookahead_fails(self):
        v5 = (PINE_HEAD + 'src = input.source(close, "Source")\n'
              'htf = request.security(syminfo.tickerid, "D", src, lookahead = barmerge.lookahead_on)\n'
              'plot(htf)\n')
        v4 = ('//@version=4\nstrategy("T", overlay=true)\n'
              'src = input(close, title="Source", type=input.source)\n'
              'htf = security(syminfo.tickerid, "D", src, lookahead = barmerge.lookahead_on)\nplot(htf)\n')
        for name, text in (("v5", v5), ("v4", v4)):
            with self.subTest(version=name):
                fs = self.assertHas(self.scan(text, name + ".pine"), "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
                self.assertIn(4, ints_in(fs[0]["evidence"]))
        safe = (PINE_HEAD + 'src = input.source(close, "Source")\nlen = input.int(14, "Length")\n'
                'htf = request.security(syminfo.tickerid, "D", ta.sma(src[1], len), '
                'lookahead = barmerge.lookahead_on)\nplot(htf)\n')
        self.assertHasNot(self.scan(safe, "safe.pine"), "PINE_LOOKAHEAD_NO_OFFSET")

    # -- #2 a timeframe input that defaults to "" (the chart) -----------------
    def test_timeframe_input_defaulting_to_chart_is_warned(self):
        on = (PINE_HEAD + 'htfTf = input.timeframe("", "Higher timeframe")\n'
              'htf = request.security(syminfo.tickerid, htfTf, close, lookahead = barmerge.lookahead_on)\n'
              'plot(htf)\n')
        report = self.scan(on, "on.pine")
        fs = self.assertHas(report, "PINE_LOOKAHEAD_NO_OFFSET", "WARN")
        self.assertHasNot(report, "PINE_LOOKAHEAD_NO_OFFSET", severity="FAIL")
        self.assertIn("input", fs[0]["title"].lower())
        off = (PINE_HEAD + 'htfTf = input.timeframe("", "Higher timeframe")\n'
               'htf = request.security(syminfo.tickerid, htfTf, close)\nplot(htf)\n')
        fs2 = self.assertHas(self.scan(off, "off.pine"), "PINE_HTF_REPAINT", "WARN")
        self.assertIn("input", finding_text(fs2[0]).lower())

    # -- #3 a single limit fill at the low is not a FAIL ---------------------
    def test_one_limit_fill_at_the_low_is_not_a_fail(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        trades = build_trades(bars, ["win_open" if k % 2 else "loss_open" for k in range(20)])
        last = max(t["xt"] for t in trades)
        first = next(i for i, b in enumerate(bars) if b["t"] > last) + 2
        cands = [j for j in range(first, len(bars) - 6)
                 if bars[j]["o"] - bars[j]["l"] >= 1.0 and bars[j]["c"] - bars[j]["l"] >= 1.0]
        j = max(cands, key=lambda j: bars[j + 4]["o"] - bars[j]["l"])
        gain = round((bars[j + 4]["o"] - bars[j]["l"]) * 0.05, 2)
        self.assertGreater(gain, 0)
        gross = sum(t["profit"] for t in trades if t["profit"] > 0)
        self.assertGreaterEqual(gain, gross, "fixture: the limit trade carries >= 50% of gross profit")
        trades.append({"side": "long", "et": bars[j]["t"], "ep": bars[j]["l"], "xt": bars[j + 4]["t"],
                       "xp": bars[j + 4]["o"], "qty": 0.05, "kind": "limit", "profit": gain})
        tpath = write_trades_csv(self.path("t.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        self.assertHasNot(report, "PROFIT_FROM_SUSPECT_FILLS")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")

    def test_entry_at_a_close_that_is_the_high_counts_as_close(self):
        # process_orders_on_close breakout: long entries at the close of candles
        # that closed at their own high are fills at the close, not cheats
        bars = make_bars(800, seed=41)
        idx = list(range(30, 30 + 20 * 15, 15))
        for i in idx:
            b = bars[i]
            b["c"] = b["h"] = _q(max(b["o"], b["c"]) + 30.0, 1)
        trades = []
        for k, i in enumerate(idx):
            x = bars[i + 5]
            trades.append({"side": "long", "et": bars[i]["t"], "ep": bars[i]["c"], "xt": x["t"],
                           "xp": x["c"], "qty": 0.05, "kind": "poc",
                           "profit": round(abs(x["c"] - bars[i]["c"]) * 0.05 + 1.0, 2)})
        chart = write_chart(self.path("c.csv"), bars)
        tpath = write_trades_csv(self.path("t.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        self.assertHasNot(report, "FILLS_AT_EXTREMES")
        mid = self.assertHas(report, "FILLS_MID_CANDLE", "WARN")
        self.assertIn(20, ints_in(mid[0]["evidence"]))

    # -- #4 fills at the worst extreme are WARN, not FAIL --------------------
    def test_entries_at_the_worst_extreme_are_warn(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        trades = extreme_entry_trades(bars, 30, mode="unfav")
        tpath = write_trades_csv(self.path("t.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertNoFail(report)
        fs = self.assertHas(report, "FILLS_AT_EXTREMES", "WARN")
        self.assertEqual(fs[0]["evidence"]["favourable_side"], 0)
        self.assertEqual(fs[0]["evidence"]["entries_at_extreme"], 30)
        # the favourable mirror image is still a FAIL
        fav = write_trades_csv(self.path("f.csv"), extreme_entry_trades(bars, 30, mode="fav"))
        report2, _ = self.run_ok(["--chart", chart, "--trades", fav, "--tick", "0.1"])
        fs2 = self.assertHas(report2, "FILLS_AT_EXTREMES", "FAIL")
        self.assertEqual(fs2[0]["evidence"]["favourable_side"], 30)
        self.assertHas(report2, "PROFIT_FROM_SUSPECT_FILLS", "FAIL")

    # -- #5 prices with currency codes or decimal commas, unreadable prices ---
    def test_prices_with_currency_code_or_decimal_comma_are_read(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        trades = extreme_entry_trades(bars, 30, mode="fav")
        variants = {
            "currency": (lambda c, j: c + " USDT" if j in (4, 6, 7, 9, 11, 13) and c else c, ","),
            "decimal_comma": (lambda c, j: c.replace(".", ","), ";"),
        }
        for name, (fmt, delim) in variants.items():
            with self.subTest(variant=name):
                tpath = write_trades_fmt(self.path("t_%s.csv" % name), trades, fmt, delim)
                report, proc = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
                self.assertEqual(proc.returncode, 2, self.summary(report))
                self.assertHas(report, "FILLS_AT_EXTREMES", "FAIL")
                self.assertHas(report, "PROFIT_FROM_SUSPECT_FILLS", "FAIL")

    def test_unreadable_prices_are_an_input_error(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        trades = extreme_entry_trades(bars, 30, mode="fav")
        tpath = write_trades_fmt(self.path("t.csv"), trades, lambda c, j: "approx " + c if j == 4 else c)
        proc = self.run_input_error(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertIn("approx", proc.stderr)
        self.assertIn("price", proc.stderr.lower())

    def test_unreadable_profit_column_is_named_in_not_checked(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        trades = build_trades(bars, ["honest"] * 12)
        tpath = write_trades_fmt(self.path("t.csv"), trades, lambda c, j: "see report" if j == 7 else c)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        text = " ".join(report["not_checked"])
        self.assertIn("could not be read", text)
        self.assertNotIn("has no profit column", text)

    # -- #6 fills at the extreme shifted by Properties slippage ----------------
    def test_constant_slippage_from_the_extreme_is_flagged(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        trades = extreme_entry_trades(bars, 30, mode="fav", offset_ticks=3)
        tpath = write_trades_csv(self.path("t.csv"), trades)
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        fs = self.assertHas(report, "FILLS_AT_EXTREMES", "WARN")
        self.assertIn("--slip-ticks 3", finding_text(fs[0]))
        report3, proc3 = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1",
                                      "--slip-ticks", "3"])
        self.assertEqual(proc3.returncode, 2)
        self.assertHas(report3, "FILLS_AT_EXTREMES", "FAIL")
        # honest open fills one tick off the open are not affected
        honest = write_trades_csv(self.path("h.csv"), build_trades(bars, ["open_tick"] * 20))
        report4, _ = self.run_ok(["--chart", chart, "--trades", honest, "--tick", "0.1", "--slip-ticks", "0"])
        self.assertHasNot(report4, "FILLS_AT_EXTREMES")

    # -- #7 state (regime) columns are tested on their switches on -----------
    def test_regime_state_column_is_not_a_behaviour_change(self):
        for seed in range(1, 9):
            with self.subTest(seed=seed):
                bars = make_bars(800, seed=seed)
                c = [b["c"] for b in bars]
                m = sma(c, 100)
                reg = [None if m[i] is None else (1 if c[i] > m[i] else 0) for i in range(800)]
                chart = write_chart(self.path("r%d.csv" % seed), bars, [("Bull regime", reg)])
                report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
                self.assertHasNot(report, "BEHAVIOUR_CHANGE")
        bars = make_bars(600, seed=7)
        blocks = [1 if 100 <= i < 180 or 300 <= i < 380 or 500 <= i < 560 else 0 for i in range(600)]
        chart = write_chart(self.path("blocks.csv"), bars, [("In uptrend", blocks)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "BEHAVIOUR_CHANGE")

    def test_one_time_switch_is_still_reported(self):
        bars = make_bars(600, seed=7)
        latch = [1 if i >= 461 else 0 for i in range(600)]
        chart = write_chart(self.path("latch.csv"), bars, [("Triggers in SELL ZONE", latch)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        fs = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column="Triggers in SELL ZONE")
        self.assertEqual(fs[0]["evidence"]["one_time_switch_row"], 461)
        self.assertIn("switched from 0 to 1", fs[0]["title"])

    # -- #8 repaint compare when only the start of history moved -------------
    def test_moved_history_start_with_path_dependent_plot_is_warn(self):
        bars = make_bars(600, seed=9)
        sig = [1 if (i * 7919) % 13 == 0 else 0 for i in range(600)]

        def in_position(start):
            st, out = 0, []
            for i in range(600):
                if i < start:
                    out.append(None)
                    continue
                if sig[i]:
                    st = 1 - st
                out.append(st)
            return out
        a = write_chart(self.path("a.csv"), bars[0:400],
                        [("Signal", sig[0:400]), ("In position", in_position(0)[0:400])])
        b = write_chart(self.path("b.csv"), bars[3:420],
                        [("Signal", sig[3:420]), ("In position", in_position(3)[3:420])])
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1",
                                 "--live-from", fmt_wall(bars[390]["t"])])
        rc = self.assertHas(report, "REPAINT_COMPARE", "WARN")
        self.assertHasNot(report, "REPAINT_COMPARE", severity="FAIL")
        self.assertGreater(rc[0]["evidence"]["differences_on_history_rows"], 0)

    # -- #9 exports of different timeframes or symbols -----------------------
    def test_exports_of_different_timeframes_are_not_compared(self):
        b5 = make_bars(1200, seed=12)
        for i, b in enumerate(b5):
            b["t"] = START + i * 300
        b10 = []
        for i in range(0, 1200, 2):
            x, y = b5[i], b5[i + 1]
            b10.append({"t": x["t"], "o": x["o"], "h": max(x["h"], y["h"]), "l": min(x["l"], y["l"]),
                        "c": y["c"]})
        a = write_chart(self.path("a5.csv"), b5, [("Buy", [1 if i % 7 == 0 else 0 for i in range(1200)])])
        b = write_chart(self.path("b10.csv"), b10, [("Buy", [1 if i % 5 == 0 else 0 for i in range(600)])])
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        self.assertHas(report, "REPAINT_COMPARE", "INFO")
        self.assertHasNot(report, "REPAINT_COMPARE", severity="FAIL")
        self.assertHasNot(report, "REPAINT_COMPARE", severity="WARN")
        self.assertTrue(any("different timeframes" in x for x in report["not_checked"]))

    def test_exports_with_different_prices_are_warn_not_fail(self):
        bars = make_bars(300, seed=21)
        sig = [1 if i % 9 == 4 else 0 for i in range(300)]
        other = [dict(b, o=b["o"] + 50.0, h=b["h"] + 50.0, l=b["l"] + 50.0, c=b["c"] + 50.0) for b in bars]
        sig2 = [1 if i % 9 == 5 else 0 for i in range(300)]
        a = write_chart(self.path("a.csv"), bars, [("Buy", sig)])
        b = write_chart(self.path("b.csv"), other, [("Buy", sig2)])
        report, _ = self.run_ok(["--chart", a, "--chart-after", b, "--tick", "0.1"])
        rc = self.assertHas(report, "REPAINT_COMPARE", "WARN")
        self.assertIn("same chart", rc[0]["title"])
        self.assertHasNot(report, "REPAINT_COMPARE", severity="FAIL")

    # -- #10 session markets: recurring overnight gaps -------------------------
    def test_stock_session_gaps_are_not_warned(self):
        times = []
        day = datetime(2026, 11, 2, tzinfo=TZ)
        while len(times) < 30 * 39:
            if day.weekday() < 5:
                t = day.replace(hour=9, minute=30)
                times += [int((t + timedelta(minutes=10 * k)).timestamp()) for k in range(39)]
            day += timedelta(days=1)
        bars = make_bars(len(times), seed=4, start_price=200.0, dec=2, base_range=0.4)
        for b, t in zip(bars, times):
            b["t"] = t
        report, _ = self.run_ok(["--chart", write_chart(self.path("s.csv"), bars, dec=2)])
        self.assertHas(report, "DATA_GAPS", "INFO")
        self.assertHasNot(report, "DATA_GAPS", severity="WARN")
        holed = bars[:100] + bars[103:]          # 3 candles missing mid-session
        report2, _ = self.run_ok(["--chart", write_chart(self.path("h.csv"), holed, dec=2)])
        fs = self.assertHas(report2, "DATA_GAPS", "WARN")
        self.assertEqual(fs[0]["evidence"]["irregular_gaps"], 1)
        self.assertEqual(fs[0]["evidence"]["missing_candles_in_irregular_gaps"], 3)

    # -- #11 a plot of the close itself -----------------------------------------
    def test_plot_of_the_close_is_not_level_equals_close(self):
        bars = make_bars(800, seed=3)
        sparse = [None] * 800
        for i in range(100, 700, 20):              # 30 sparse values, all equal to the close
            sparse[i] = bars[i]["c"]
        chart = write_chart(self.path("c.csv"), bars, [("Price", [b["c"] for b in bars]),
                                                        ("1m L", sparse)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE", column="Price")
        self.assertHas(report, "LEVEL_EQUALS_CLOSE", "WARN", column="1m L")

    # -- #12 fixed-distance stops; S3 pairs reported once --------------------
    def test_frozen_spread_hedges_and_is_folded_into_s3(self):
        bars = make_bars(300, seed=14)
        n = len(bars)
        stop, target = [None] * n, [None] * n
        for s0, e in ((40, 49), (100, 109), (160, 169), (220, 229)):
            for j in range(s0, e + 1):
                stop[j] = bars[s0]["c"] - 100.0
                target[j] = bars[s0]["c"] + 300.0
        chart = write_chart(self.path("f.csv"), bars, [("Stop line", stop), ("Target line", target)])
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        fs = self.assertHas(report, "FROZEN_SPREAD", "WARN")
        self.assertIn("fixed-distance", fs[0]["detail"])
        s3bars, cols, info = build_s3(hidden=True, frozen=True)
        s3 = write_chart(self.path("s3.csv"), s3bars, cols)
        report2, _ = self.run_ok(["--chart", s3, "--tick", "0.1"])
        fa = self.assertHas(report2, "S3_FROZEN_ATR", "WARN")
        self.assertIn("width", fa[0]["title"])
        self.assertHasNot(report2, "FROZEN_SPREAD")

    # -- #13 values known when the higher-timeframe candle opens ---------------
    def test_bar_index_and_calendar_values_with_lookahead_are_safe(self):
        text = (PINE_HEAD
                + 'a = request.security(syminfo.tickerid, "D", bar_index, lookahead = barmerge.lookahead_on)\n'
                + 'b = request.security(syminfo.tickerid, "W", dayofweek, lookahead = barmerge.lookahead_on)\n'
                + 'c = request.security(syminfo.tickerid, "D", time_tradingday, lookahead = barmerge.lookahead_on)\n'
                + 'plot(a + b + c)\n')
        self.assertHasNot(self.scan(text), "PINE_LOOKAHEAD_NO_OFFSET")

    # -- #14 every assignment of a variable counts -----------------------------
    def test_reassigned_variable_is_followed(self):
        leak = (PINE_HEAD + "x = close[1]\nif barstate.isconfirmed\n    x := close\n"
                'htf = request.security(syminfo.tickerid, "D", x, lookahead = barmerge.lookahead_on)\nplot(htf)\n')
        self.assertHas(self.scan(leak, "leak.pine"), "PINE_LOOKAHEAD_NO_OFFSET", "FAIL")
        safe = (PINE_HEAD + "x = close[1]\nx := high[1]\nvar n = 0\nn := n + 1\n"
                'htf = request.security(syminfo.tickerid, "D", x + n, lookahead = barmerge.lookahead_on)\nplot(htf)\n')
        self.assertHasNot(self.scan(safe, "safe.pine"), "PINE_LOOKAHEAD_NO_OFFSET")

    # -- #15 words inside string literals --------------------------------------
    def test_timenow_and_calls_inside_strings_are_ignored(self):
        text = (PINE_HEAD + 'label.new(bar_index, high, "tip: request.security(syminfo.tickerid, \\"D\\", '
                'close, lookahead=barmerge.lookahead_on) and timenow and barstate.isrealtime")\nplot(close)\n')
        report = self.scan(text)
        for fid in ("PINE_TIMENOW", "PINE_LOOKAHEAD_NO_OFFSET", "PINE_HTF_REPAINT", "PINE_REALTIME_BRANCH"):
            self.assertHasNot(report, fid)

    # -- #16 / #17 / #18 wording -------------------------------------------------
    def test_calc_flag_wording_separates_live_and_history(self):
        tick = self.scan('//@version=5\nstrategy("T", overlay=true, calc_on_every_tick=true)\nplot(close)\n', "t.pine")
        fs = self.assertHas(tick, "PINE_CALC_FLAGS", "WARN")
        self.assertIn("does not change the historical calculation", fs[0]["detail"])
        fills = self.scan('//@version=5\nstrategy("T", overlay=true, calc_on_order_fills=true)\nplot(close)\n', "f.pine")
        fs2 = self.assertHas(fills, "PINE_CALC_FLAGS", "WARN")
        self.assertIn("in-candle prices", fs2[0]["detail"])
        pc = self.assertHas(tick, "PROPERTIES_CHECKLIST", "INFO")
        self.assertNotIn("current TradingView window", pc[0]["detail"])
        self.assertIn("On realtime bar tick", pc[0]["detail"])

    def test_mid_candle_wording_and_hedged_fail_verdict(self):
        bars = make_bars(800, seed=31)
        chart = write_chart(self.path("c.csv"), bars)
        tpath = write_trades_csv(self.path("t.csv"), build_trades(bars, ["open_tick"] * 20))
        report, _ = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1", "--slip-ticks", "0"])
        fs = self.assertHas(report, "FILLS_MID_CANDLE", "WARN")
        self.assertIn("can differ", fs[0]["detail"])
        self.assertNotIn("will differ", fs[0]["detail"])
        self.assertIn("Stop and limit", fs[0]["detail"])
        md = self.path("r.md")
        self.run_ok(["--pine", self.pine("leak.pine", PINE_LOOKAHEAD), "--out", md])
        with open(md, encoding="utf-8") as f:
            self.assertIn("most likely", f.read().split("\n\n")[1])

    # -- #19 the repeated hour when clocks go back ---------------------------
    def test_fills_in_the_repeated_dst_hour_find_their_candle(self):
        try:
            from zoneinfo import ZoneInfo
            ny = ZoneInfo("America/New_York")
        except Exception:
            self.skipTest("zoneinfo / tz database not available")
        t0 = int(datetime(2026, 10, 31, 12, 0, tzinfo=ny).timestamp())
        bars = make_bars(400, seed=2, t0=t0)
        rep = [j for j, b in enumerate(bars) if datetime.fromtimestamp(b["t"], ny).strftime("%m-%d %H") == "11-01 01"]
        self.assertEqual(len(rep), 12, "fixture: 6 candles in each copy of the repeated hour")
        path = self.path("dst.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "open", "high", "low", "close"])
            for b in bars:
                w.writerow([datetime.fromtimestamp(b["t"], ny).isoformat()]
                           + ["%.1f" % b[k] for k in ("o", "h", "l", "c")])
        trades = []
        picks = [j for j in rep[:5]] + list(range(20, 380, 12))
        for k, j in enumerate(picks):
            b, x = bars[j], bars[j + 1]
            side = "long" if k % 2 == 0 else "short"
            ep = b["l"] if side == "long" else b["h"]
            d = 1 if side == "long" else -1
            trades.append((side, b["t"], ep, x["t"], x["o"], round(d * (x["o"] - ep) * 0.05, 2)))
        tpath = self.path("dst_trades.csv")
        wall = lambda t: datetime.fromtimestamp(t, ny).strftime("%Y-%m-%d %H:%M")
        with open(tpath, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Trade #", "Type", "Date/Time", "Signal", "Price USD", "Contracts", "Profit USD"])
            for k, (side, et, ep, xt, xp, pr) in enumerate(trades, 1):
                w.writerow([k, "Entry " + side, wall(et), side, "%.1f" % ep, "0.05", "%.2f" % pr])
                w.writerow([k, "Exit " + side, wall(xt), "Close", "%.1f" % xp, "0.05", "%.2f" % pr])
        report, _ = self.run_ok(["--chart", path, "--trades", tpath, "--tick", "0.1"])
        self.assertHasNot(report, "FILLS_OUTSIDE_RANGE")
        self.assertHas(report, "FILLS_AT_EXTREMES", "FAIL")

    # -- #20 duplicate plot titles never drop a column ------------------------
    def test_duplicate_titles_never_drop_a_column(self):
        bars = make_bars(60, seed=2)
        path = self.path("dup.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "open", "high", "low", "close", "Plot", "Plot", "Plot #2"])
            for i, b in enumerate(bars):
                w.writerow([fmt_iso(b["t"])] + ["%.1f" % b[k] for k in ("o", "h", "l", "c")]
                           + ["%.2f" % (1.5 + i), "%.2f" % (2.5 + i), "%.2f" % (3.5 + 2 * i)])
        report, _ = self.run_ok(["--chart", path, "--tick", "0.1"])
        cf = self.assertHas(report, "COLUMNS", "INFO")
        names = set(cf[0]["evidence"]["other"]) | set(cf[0]["evidence"]["counter"])
        self.assertEqual(names, {"Plot", "Plot #2", "Plot #3"})


# ==========================================================================
# Guard rows (the Data Window rows of the strategies' live-safe guard, Update 2)
# ==========================================================================

GUARD_LIVE = "Guard: calculated live (1 = yes)"
GUARD_RUNS = "Guard: calculations of this candle"
GUARD_RUNS_BD = GUARD_RUNS + " (recalculates after fills by design)"
GUARD_ENTRY = "Guard: entry price of the last trade opened this candle"
GUARD_ENTRY_BD = GUARD_ENTRY + " (fills at the signal close by design)"
GUARD_EXIT = "Guard: exit price of the last trade closed this candle"
GUARD_POS = "Guard: position size"
GUARD_EQUITY = "Guard: equity"
GUARD_ALL = (GUARD_LIVE, GUARD_RUNS, GUARD_ENTRY, GUARD_EXIT, GUARD_POS, GUARD_EQUITY)


def guard_trades(bars, kinds, hold=3, start=30, step=12, qty=0.05, dec=1):
    """Trades as the Guard rows show them. kinds: one of
         'open'    entry at the candle's open (market order filled at the next open)
         'close'   entry at the candle's close (process_orders_on_close)
         'best'    long at the exact low / short at the exact high
         'mid'     inside the candle, away from open, high, low and close
         'outside' above the candle's high
         'same'    entry at the open and exit inside the same candle (position 0 at its close)
    Sides alternate long/short. Each trade but 'same' exits at the open `hold`
    candles later. Returns (entries, exits, position, equity, trades) where the
    lists have one value per candle and trades is in build_trades format."""
    tick = 10.0 ** -dec
    n = len(bars)
    entries, exits = [None] * n, [None] * n
    pos = [0.0] * n
    equity = [10000.0] * n
    eq = 10000.0
    out = []
    i = start
    for k, kind in enumerate(kinds):
        side = "long" if k % 2 == 0 else "short"
        d = 1 if side == "long" else -1
        while True:
            if i >= n - hold - 3:
                raise RuntimeError("fixture ran out of candles")
            b = bars[i]
            o, h, l, c = b["o"], b["h"], b["l"], b["c"]
            ok = True
            if kind in ("open", "same"):
                ep = o
                if kind == "same":
                    ok = abs(c - o) >= 3 * tick
            elif kind == "close":
                ep = c
                ok = abs(c - o) >= 3 * tick
            elif kind == "best":
                ep = l if side == "long" else h
                ok = (o - ep >= 10 * tick and c - ep >= 10 * tick) if side == "long" else \
                     (ep - o >= 10 * tick and ep - c >= 10 * tick)
            elif kind == "mid":
                ep = _q((o + c) / 2.0, dec)
                ok = min(abs(ep - o), abs(ep - c), abs(ep - h), abs(ep - l)) >= 3 * tick
            elif kind == "outside":
                ep = _q(h + 50 * tick, dec)
            else:
                raise ValueError(kind)
            if ok:
                break
            i += 1
        entries[i] = ep
        if kind == "same":
            xp = c
            exits[i] = xp
            xi = i
        else:
            xi = i + hold
            xp = bars[xi]["o"]
            for j in range(i, xi):
                pos[j] = d * qty
            exits[xi] = xp
        eq = round(eq + d * (xp - ep) * qty, 2)
        for j in range(xi, n):
            equity[j] = eq
        out.append({"side": side, "et": b["t"], "ep": ep, "xt": bars[xi]["t"], "xp": xp, "qty": qty,
                    "kind": kind, "profit": round(d * (xp - ep) * qty, 2)})
        i = xi + step
    return entries, exits, pos, equity, out


def guard_columns(bars, live_from=None, runs=None, live_runs=1, trades=None, equity=None,
                  close_by_design=False, rerun_by_design=False,
                  include=("live", "runs", "entry", "exit", "position", "equity")):
    """The Guard rows of a chart export. live_from: first row calculated live
    (None: every row history). runs: calculations per candle (default 1 on
    history, live_runs on live rows). trades: a guard_trades() result."""
    n = len(bars)
    live = [1 if (live_from is not None and i >= live_from) else 0 for i in range(n)]
    if runs is None:
        runs = [live_runs if live[i] else 1 for i in range(n)]
    if trades is None:
        entries, exits, pos, eq = [None] * n, [None] * n, [0.0] * n, [10000.0] * n
    else:
        entries, exits, pos, eq = trades[0], trades[1], trades[2], trades[3]
    if equity is not None:
        eq = equity
    titles = {"live": GUARD_LIVE, "runs": GUARD_RUNS_BD if rerun_by_design else GUARD_RUNS,
              "entry": GUARD_ENTRY_BD if close_by_design else GUARD_ENTRY, "exit": GUARD_EXIT,
              "position": GUARD_POS, "equity": GUARD_EQUITY}
    series = {"live": live, "runs": runs, "entry": entries, "exit": exits, "position": pos, "equity": eq}
    return [(titles[r], series[r]) for r in include]


class TestGuardRows(ToolTestCase):

    def chart(self, name, bars, extra_cols=(), **kw):
        return write_chart(self.path(name), bars, list(extra_cols) + guard_columns(bars, **kw))

    @staticmethod
    def sources(report, fid):
        return sorted(f["evidence"].get("source") for f in report["findings"] if f["id"] == fid)

    def not_checked_matching(self, report, pattern):
        return [x for x in report["not_checked"] if re.search(pattern, x, re.I)]

    # -- (a) GUARD_SUMMARY -------------------------------------------------------
    def test_guard_summary_lists_rows_and_reads_by_design_flags(self):
        bars = make_bars(300, seed=41)
        chart = self.chart("g.csv", bars, live_from=250)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        gs = self.assertHas(report, "GUARD_SUMMARY", "INFO")
        ev = gs[0]["evidence"]
        self.assertIs(ev["fills_at_signal_close_by_design"], False)
        self.assertIs(ev["recalculates_after_fills_by_design"], False)
        self.assertEqual(set(ev["rows_present"].values()), set(GUARD_ALL))
        self.assertEqual(ev["rows_missing"], [])
        self.assertIn("6 of 6", gs[0]["title"])
        cf = self.assertHas(report, "COLUMNS", "INFO")
        self.assertEqual(set(cf[0]["evidence"]["guard"]), set(GUARD_ALL))
        for kind in ("binary", "counter", "price_level", "other"):
            self.assertFalse(set(cf[0]["evidence"][kind]) & set(GUARD_ALL),
                             "Guard rows must not be classified as %s" % kind)
        # the live flag switches once and stays: not a BEHAVIOUR_CHANGE
        self.assertHasNot(report, "BEHAVIOUR_CHANGE")
        self.assertFalse(self.not_checked_matching(report, r"^Guard rows"))

    def test_guard_summary_by_design_variants_and_partial_set(self):
        bars = make_bars(300, seed=41)
        chart = self.chart("g_bd.csv", bars, live_from=250, close_by_design=True, rerun_by_design=True)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        ev = self.assertHas(report, "GUARD_SUMMARY", "INFO")[0]["evidence"]
        self.assertIs(ev["fills_at_signal_close_by_design"], True)
        self.assertIs(ev["recalculates_after_fills_by_design"], True)
        self.assertEqual(ev["rows_present"]["entry"], GUARD_ENTRY_BD)
        self.assertEqual(ev["rows_present"]["runs"], GUARD_RUNS_BD)
        # plot budget: only the first three rows of the priority list
        chart3 = self.chart("g_part.csv", bars, live_from=250, include=("live", "runs", "entry"))
        report3, _ = self.run_ok(["--chart", chart3, "--tick", "0.1"])
        gs = self.assertHas(report3, "GUARD_SUMMARY", "INFO")[0]
        self.assertIn("3 of 6", gs["title"])
        self.assertEqual(set(gs["evidence"]["rows_missing"]), {GUARD_EXIT, GUARD_POS, GUARD_EQUITY})
        self.assertHasNot(report3, "GUARD_EQUITY")
        self.assertTrue(self.not_checked_matching(report3, "GUARD_HIDDEN_POSITION"))

    def test_no_guard_rows_is_listed_under_not_checked(self):
        bars = make_bars(300, seed=3)
        chart = write_chart(self.path("plain.csv"), bars, honest_columns(bars))
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        for fid in ("GUARD_SUMMARY", "GUARD_LIVE_SPLIT", "GUARD_MULTI_CALC", "GUARD_FILLS",
                    "GUARD_EQUITY", "GUARD_HIDDEN_POSITION", "GUARD_LIVE_TICKS"):
            self.assertHasNot(report, fid)
        nc = self.not_checked_matching(report, r"^Guard rows")
        self.assertTrue(nc)
        self.assertIn("GVLiveV2", nc[0])

    # -- (b) automatic live split ------------------------------------------------
    def test_live_split_from_guard_rows_replaces_live_from(self):
        bars, cols = behaviour_fixture(1000, seed=5)      # 'FGF buy allowed' fires from row 402 on
        chart = self.chart("live.csv", bars, cols, live_from=402)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        ls = self.assertHas(report, "GUARD_LIVE_SPLIT", "INFO")[0]
        self.assertEqual(ls["evidence"]["first_live_row"], 402)
        self.assertEqual(ls["evidence"]["first_live_time"], fmt_wall(bars[402]["t"]))
        self.assertEqual(ls["evidence"]["live_rows"], 1000 - 402)
        self.assertEqual(ls["evidence"]["split_used"], GUARD_LIVE)
        bc = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column="FGF buy allowed")[0]
        self.assertEqual(bc["evidence"]["live_from"]["split_row"], 402)
        self.assertEqual(bc["evidence"]["live_from"]["split_time"], fmt_wall(bars[402]["t"]))
        self.assertLess(bc["evidence"]["live_from"]["p"], 0.01)
        self.assertIn("Guard", bc["detail"])
        self.assertNotIn("--live-from time you gave", bc["detail"])
        ds = self.assertHas(report, "DATA_SUMMARY", "INFO")[0]
        self.assertEqual(ds["evidence"]["live_split_row"], 402)
        self.assertEqual(ds["evidence"]["live_split_source"], GUARD_LIVE)
        self.assertEqual(report["inputs"]["live_split_source"], GUARD_LIVE)
        self.assertIsNone(report["inputs"]["live_from"])
        self.assertFalse(self.not_checked_matching(report, r"^Live split at a known time"))

    def test_live_column_without_live_rows_does_not_split(self):
        bars, cols = behaviour_fixture(1000, seed=5)
        chart = self.chart("hist.csv", bars, cols, live_from=None)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        ls = self.assertHas(report, "GUARD_LIVE_SPLIT", "INFO")[0]
        self.assertEqual(ls["evidence"]["live_rows"], 0)
        self.assertIn("history", ls["title"])
        self.assertNotIn("first_live_row", ls["evidence"])
        bc = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column="FGF buy allowed")[0]
        self.assertNotIn("live_from", bc["evidence"])          # only the scan split was tested
        self.assertIn("scan", bc["evidence"])
        self.assertTrue(self.not_checked_matching(report, r"^Live split at a known time"))
        self.assertNotIn("live_split_row", self.assertHas(report, "DATA_SUMMARY")[0]["evidence"])
        self.assertIsNone(report["inputs"]["live_split_source"])

    def test_live_from_disagreeing_with_guard_rows_is_noted_and_used(self):
        bars, cols = behaviour_fixture(1000, seed=5)
        chart = self.chart("dis.csv", bars, cols, live_from=402)
        # --live-from 48 candles after the Guard split
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1", "--live-from", fmt_wall(bars[450]["t"])])
        ls = self.assertHas(report, "GUARD_LIVE_SPLIT", "INFO")[0]
        self.assertIn("disagree", ls["title"])
        self.assertEqual(ls["evidence"]["first_live_row"], 402)
        self.assertEqual(ls["evidence"]["live_from_row"], 450)
        self.assertEqual(ls["evidence"]["candles_apart"], 48)
        self.assertEqual(ls["evidence"]["split_used"], "--live-from")
        bc = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column="FGF buy allowed")[0]
        self.assertEqual(bc["evidence"]["live_from"]["split_row"], 450)
        self.assertEqual(report["inputs"]["live_split_source"], "--live-from")
        # within 2 candles: agreement, no disagreement note
        report2, _ = self.run_ok(["--chart", chart, "--tick", "0.1", "--live-from", fmt_wall(bars[403]["t"])])
        ls2 = self.assertHas(report2, "GUARD_LIVE_SPLIT", "INFO")[0]
        self.assertNotIn("disagree", ls2["title"])
        self.assertIn("agree", ls2["title"])
        self.assertEqual(ls2["evidence"]["candles_apart"], 1)
        self.assertEqual(ls2["evidence"]["split_used"], "--live-from")

    # -- (c) GUARD_MULTI_CALC / GUARD_LIVE_TICKS --------------------------------
    def test_multi_calc_on_history_is_fail_and_live_ticks_are_info(self):
        n = 600
        bars = make_bars(n, seed=43)
        runs = [7 if i >= 500 else 1 for i in range(n)]
        for i in range(100, 160, 2):
            runs[i] = 2
        runs[130] = 4
        chart = self.chart("multi.csv", bars, live_from=500, runs=runs)
        report, proc = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertEqual(proc.returncode, 2)
        mc = self.assertHas(report, "GUARD_MULTI_CALC", "FAIL")[0]
        ev = mc["evidence"]
        self.assertEqual(ev["rows_flagged"], 30)
        self.assertEqual(ev["history_rows_checked"], 500)
        self.assertAlmostEqual(ev["share_of_history_rows"], 30 / 500.0)
        self.assertEqual(ev["first_time"], fmt_wall(bars[100]["t"]))
        self.assertEqual(ev["last_time"], fmt_wall(bars[158]["t"]))
        self.assertEqual(ev["max_calculations"], 4)
        self.assertEqual(ev["histogram_calculations_per_history_candle"], {"1": 470, "2": 29, "4": 1})
        self.assertIn("On history bar tick", mc["detail"])
        self.assertIn("On order fill", mc["detail"])
        lt = self.assertHas(report, "GUARD_LIVE_TICKS", "INFO")[0]
        self.assertEqual(lt["evidence"]["live_rows"], 99)        # rows 500..598, last row excluded
        self.assertAlmostEqual(lt["evidence"]["average_calculations_per_live_candle"], 7.0)
        self.assertIn("7.0", lt["title"])
        self.assertIn("On realtime bar tick", lt["detail"])
        # honest: once per candle everywhere
        chart_ok = self.chart("once.csv", bars, live_from=500)
        report_ok, _ = self.run_ok(["--chart", chart_ok, "--tick", "0.1"])
        self.assertHasNot(report_ok, "GUARD_MULTI_CALC")
        self.assertIn("once", self.assertHas(report_ok, "GUARD_LIVE_TICKS", "INFO")[0]["title"])

    def test_multi_calc_by_design_allows_one_rerun_on_fill_candles(self):
        n = 700
        bars = make_bars(n, seed=44)
        tr = guard_trades(bars, ["open"] * 20, hold=3, step=12)
        entry_rows = [i for i, v in enumerate(tr[0]) if v is not None]
        exit_rows = [i for i, v in enumerate(tr[1]) if v is not None]
        runs = [1] * n
        for i in entry_rows + exit_rows:
            runs[i] = 2                       # the recalculation after the fill
        for i in entry_rows[:2]:
            runs[i] = 3                       # more than one rerun on a fill candle
        no_fill = [i for i in range(400, 460, 5) if tr[0][i] is None and tr[1][i] is None][:12]
        self.assertEqual(len(no_fill), 12)
        for i in no_fill:
            runs[i] = 2                       # rerun without a fill
        chart_bd = self.chart("bd.csv", bars, live_from=650, runs=runs, trades=tr, rerun_by_design=True)
        report, _ = self.run_ok(["--chart", chart_bd, "--tick", "0.1"])
        mc = self.assertHas(report, "GUARD_MULTI_CALC", "FAIL")[0]
        self.assertEqual(mc["evidence"]["rows_flagged"], 14)
        self.assertEqual(mc["evidence"]["rows_allowed_as_fill_recalculation"],
                         len(entry_rows) + len(exit_rows) - 2)
        self.assertIs(mc["evidence"]["recalculates_after_fills_by_design"], True)
        self.assertIn("by design", mc["detail"])
        # the same data without the by-design title: every rerun counts
        chart_plain = self.chart("plain_runs.csv", bars, live_from=650, runs=runs, trades=tr)
        report2, _ = self.run_ok(["--chart", chart_plain, "--tick", "0.1"])
        self.assertEqual(self.assertHas(report2, "GUARD_MULTI_CALC", "FAIL")[0]["evidence"]["rows_flagged"],
                         14 + len(entry_rows) + len(exit_rows) - 2)
        # by design with reruns only on fill candles: nothing to flag
        runs_ok = [2 if (tr[0][i] is not None or tr[1][i] is not None) else 1 for i in range(n)]
        chart_ok = self.chart("bd_ok.csv", bars, live_from=650, runs=runs_ok, trades=tr, rerun_by_design=True)
        report3, _ = self.run_ok(["--chart", chart_ok, "--tick", "0.1"])
        self.assertHasNot(report3, "GUARD_MULTI_CALC")

    # -- (d) fill checks from the Guard rows -------------------------------------
    def test_guard_entries_at_best_price_fail_without_trades_export(self):
        bars = make_bars(800, seed=45)
        tr = guard_trades(bars, ["best"] * 30)
        chart = self.chart("best.csv", bars, live_from=780, trades=tr)
        report, proc = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertEqual(proc.returncode, 2)
        fe = self.assertHas(report, "FILLS_AT_EXTREMES", "FAIL")[0]
        self.assertEqual(fe["evidence"]["source"], "guard rows")
        self.assertEqual(fe["evidence"]["favourable_side"], 30)
        self.assertEqual(fe["evidence"]["entries_checked"], 30)
        gf = self.assertHas(report, "GUARD_FILLS", "INFO")[0]
        self.assertEqual(gf["evidence"]["entries"], 30)
        self.assertEqual(gf["evidence"]["exits"], 30)
        self.assertEqual(gf["evidence"]["entries_at_best_price"], 30)
        self.assertHasNot(report, "PROFIT_FROM_SUSPECT_FILLS")
        self.assertHasNot(report, "TRADES_SUMMARY")
        self.assertHasNot(report, "FILLS_MID_CANDLE")
        self.assertHasNot(report, "FILLS_OUTSIDE_RANGE")
        self.assertTrue(self.not_checked_matching(report, "PROFIT_FROM_SUSPECT_FILLS"))
        self.assertFalse(self.not_checked_matching(report, r"^Fill checks \(exact high/low fills"))

    def test_guard_honest_entries_at_the_open_are_clean(self):
        bars = make_bars(800, seed=46)
        tr = guard_trades(bars, ["open"] * 30)
        chart = self.chart("open.csv", bars, live_from=780, trades=tr)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertNoFail(report)
        for fid in ("FILLS_AT_EXTREMES", "FILLS_MID_CANDLE", "FILLS_OUTSIDE_RANGE",
                    "SAME_CANDLE_ROUND_TRIPS", "GUARD_HIDDEN_POSITION", "GUARD_MULTI_CALC"):
            self.assertHasNot(report, fid)
        gf = self.assertHas(report, "GUARD_FILLS", "INFO")[0]
        self.assertEqual(gf["evidence"]["entries_by_fill_class"], {"at_open": 30})
        # the Guard rows are not price levels: no LEVEL_EQUALS_CLOSE / FROZEN_SPREAD on them
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE")
        self.assertHasNot(report, "FROZEN_SPREAD")

    def test_guard_entries_at_the_close_by_design_are_not_mid_candle(self):
        bars = make_bars(800, seed=47)
        tr = guard_trades(bars, ["close"] * 30)
        chart_bd = self.chart("close_bd.csv", bars, live_from=780, trades=tr, close_by_design=True)
        report, _ = self.run_ok(["--chart", chart_bd, "--tick", "0.1"])
        self.assertHasNot(report, "FILLS_MID_CANDLE")
        self.assertHasNot(report, "FILLS_AT_EXTREMES")
        gf = self.assertHas(report, "GUARD_FILLS", "INFO")[0]
        self.assertEqual(gf["evidence"]["entries_by_fill_class"], {"at_close": 30})
        self.assertIn("by design", gf["evidence"]["entries_at_close_note"])
        self.assertIn("30", gf["evidence"]["entries_at_close_note"])
        # a level equal to the close on every entry row must not be LEVEL_EQUALS_CLOSE
        self.assertHasNot(report, "LEVEL_EQUALS_CLOSE")
        # without the by-design title an entry at the close is a mid-candle fill
        chart_plain = self.chart("close_plain.csv", bars, live_from=780, trades=tr)
        report2, _ = self.run_ok(["--chart", chart_plain, "--tick", "0.1"])
        mc = self.assertHas(report2, "FILLS_MID_CANDLE", "WARN")[0]
        self.assertEqual(mc["evidence"]["source"], "guard rows")
        self.assertEqual(mc["evidence"]["entries_at_close"], 30)
        self.assertNotIn("entries_at_close_note", mc["evidence"])

    def test_guard_fills_outside_the_candle_range(self):
        bars = make_bars(800, seed=48)
        tr = guard_trades(bars, ["outside"] * 20)
        chart = self.chart("out.csv", bars, live_from=780, trades=tr)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        fo = self.assertHas(report, "FILLS_OUTSIDE_RANGE", "WARN")[0]
        self.assertEqual(fo["evidence"]["source"], "guard rows")
        self.assertEqual(fo["evidence"]["outside_range"], 20)
        self.assertIn("same export", fo["detail"])
        self.assertHasNot(report, "FILLS_AT_EXTREMES")

    def test_guard_same_candle_round_trips(self):
        bars = make_bars(900, seed=49)
        kinds = ["same" if t % 7 in (0, 2, 4) else "open" for t in range(35)]
        tr = guard_trades(bars, kinds, step=10)
        n_same = kinds.count("same")
        chart = self.chart("same.csv", bars, live_from=880, trades=tr)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        sc = self.assertHas(report, "SAME_CANDLE_ROUND_TRIPS", "WARN")[0]
        self.assertEqual(sc["evidence"]["source"], "guard rows")
        self.assertEqual(sc["evidence"]["same_candle"], n_same)
        self.assertEqual(sc["evidence"]["trades_checked"], 35)
        self.assertIn("position size 0", sc["evidence"]["method"])
        gf = self.assertHas(report, "GUARD_FILLS", "INFO")[0]
        self.assertEqual(gf["evidence"]["same_candle_round_trips"], n_same)
        self.assertEqual(gf["evidence"]["entries_with_unknown_side"], n_same)
        self.assertHasNot(report, "PROFIT_FROM_SUSPECT_FILLS")
        # without the position row, entry and exit on one row is enough
        chart2 = self.chart("same_nopos.csv", bars, live_from=880, trades=tr,
                            include=("live", "runs", "entry", "exit", "equity"))
        report2, _ = self.run_ok(["--chart", chart2, "--tick", "0.1"])
        sc2 = self.assertHas(report2, "SAME_CANDLE_ROUND_TRIPS", "WARN")[0]
        self.assertEqual(sc2["evidence"]["same_candle"], n_same)
        self.assertNotIn("position size", sc2["evidence"]["method"])

    def test_guard_rows_and_trades_export_both_run_and_are_compared(self):
        bars = make_bars(800, seed=45)
        tr = guard_trades(bars, ["best"] * 30)
        chart = self.chart("both.csv", bars, live_from=780, trades=tr)
        tpath = write_trades_csv(self.path("both_trades.csv"), tr[4], layout="new")
        report, proc = self.run_ok(["--chart", chart, "--trades", tpath, "--tick", "0.1"])
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(self.sources(report, "FILLS_AT_EXTREMES"), ["guard rows", "trades export"])
        self.assertHas(report, "PROFIT_FROM_SUSPECT_FILLS", "FAIL")       # from the trades export
        self.assertHas(report, "TRADES_SUMMARY", "INFO")
        cmp_ = self.assertHas(report, "GUARD_VS_TRADES", "INFO")[0]
        self.assertEqual(cmp_["evidence"]["trades_export_in_chart_period"]["entries"], 30)
        self.assertEqual(cmp_["evidence"]["guard_rows"]["entries"], 30)
        self.assertEqual(cmp_["evidence"]["trades_export_in_chart_period"]["exits"], 30)
        self.assertEqual(cmp_["evidence"]["guard_rows"]["exits"], 30)
        self.assertIs(cmp_["evidence"]["counts_agree"], True)
        self.assertIn("agree", cmp_["title"])
        self.assertFalse(self.not_checked_matching(report, "PROFIT_FROM_SUSPECT_FILLS"))

    def test_guard_entries_only_live_are_a_behaviour_change(self):
        n = 1000
        bars = make_bars(n, seed=50)
        tr = guard_trades(bars, ["open"] * 22, start=705, step=10)
        chart = self.chart("live_only.csv", bars, live_from=700, trades=tr)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        bc = self.assertHas(report, "BEHAVIOUR_CHANGE", "WARN", column=GUARD_ENTRY)[0]
        self.assertEqual(bc["evidence"]["live_from"]["split_row"], 700)
        self.assertEqual(bc["evidence"]["live_from"]["events_before"], 0)
        self.assertEqual(bc["evidence"]["live_from"]["events_after"], 22)
        self.assertIn("opens trades", bc["detail"])

    # -- (e) GUARD_HIDDEN_POSITION ----------------------------------------------
    def hidden_fixture(self, name, sl_until, with_sl_cols=True):
        n = 600
        bars = make_bars(n, seed=51)
        tr = guard_trades(bars, ["open"], hold=300, start=100)     # long held on rows 100..399
        lsl = [None] * n
        ssl = [None] * n
        for i in range(100, sl_until):
            lsl[i] = bars[100]["o"] - 150.0
        cols = [("Long SL", lsl), ("Short SL", ssl)] if with_sl_cols else []
        chart = self.chart(name, bars, cols, live_from=500, trades=tr)
        return bars, chart

    def test_guard_hidden_position_warn(self):
        bars, chart = self.hidden_fixture("hidden.csv", sl_until=150)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        hp = self.assertHas(report, "GUARD_HIDDEN_POSITION", "WARN")[0]
        ev = hp["evidence"]
        self.assertEqual(ev["rows_with_hidden_position"], 250)
        self.assertEqual(ev["history_rows_with_position"], 300)
        self.assertEqual(ev["first_time"], fmt_wall(bars[150]["t"]))
        self.assertEqual(ev["last_time"], fmt_wall(bars[399]["t"]))
        self.assertEqual(ev["stop_level_columns_checked"], ["Long SL"])
        self.assertEqual(ev["position_sizes"][0]["size"], 0.05)
        self.assertIn("no stop", hp["title"])
        self.assertHasNot(report, "S3_HIDDEN_POSITION")

    def test_guard_hidden_position_not_reported_when_stop_is_shown_or_absent(self):
        _bars, chart = self.hidden_fixture("shown.csv", sl_until=400)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        self.assertHasNot(report, "GUARD_HIDDEN_POSITION")
        _bars, chart2 = self.hidden_fixture("nosl.csv", sl_until=150, with_sl_cols=False)
        report2, _ = self.run_ok(["--chart", chart2, "--tick", "0.1"])
        self.assertHasNot(report2, "GUARD_HIDDEN_POSITION")
        self.assertTrue(self.not_checked_matching(report2, "GUARD_HIDDEN_POSITION.*stop-level"))

    # -- (f) GUARD_EQUITY --------------------------------------------------------
    def test_guard_equity_info(self):
        n = 400
        bars = make_bars(n, seed=52)
        equity = [10000.0] * n
        for i in range(100, 200):
            equity[i] = 10500.0
        for i in range(200, 300):
            equity[i] = 10100.0
        for i in range(300, n):
            equity[i] = 10800.0
        chart = self.chart("eq.csv", bars, live_from=250, equity=equity)
        report, _ = self.run_ok(["--chart", chart, "--tick", "0.1"])
        ge = self.assertHas(report, "GUARD_EQUITY", "INFO")[0]
        ev = ge["evidence"]
        self.assertEqual(ev["equity_first"], 10000.0)
        self.assertEqual(ev["equity_last"], 10800.0)
        self.assertEqual(ev["change"], 800.0)
        self.assertEqual(ev["max_drawdown"], 400.0)
        self.assertAlmostEqual(ev["max_drawdown_share"], 400.0 / 10500.0)
        self.assertEqual(ev["max_drawdown_from"], fmt_wall(bars[100]["t"]))
        self.assertEqual(ev["max_drawdown_to"], fmt_wall(bars[200]["t"]))
        self.assertEqual(ev["live_split_row"], 250)
        self.assertEqual(ev["change_before_live"], 100.0)
        self.assertEqual(ev["change_after_live"], 700.0)
        self.assertIn("10000", ge["title"])
        self.assertIn("10800", ge["title"])
        self.assertIn("400", ge["title"])

    # -- two exports: the live and runs rows differ by design -------------------
    def test_repaint_compare_skips_live_and_runs_rows(self):
        bars = make_bars(400, seed=53)
        tr = guard_trades(bars, ["open"] * 10)
        first = self.chart("rp1.csv", bars, live_from=300, live_runs=6, trades=tr)
        second = self.chart("rp2.csv", bars, live_from=None, trades=tr)
        report, _ = self.run_ok(["--chart", first, "--chart-after", second, "--tick", "0.1"])
        rc = self.assertHas(report, "REPAINT_COMPARE", "INFO")[0]
        self.assertIn("match", rc["title"])
        self.assertEqual(set(rc["evidence"]["columns_not_compared_by_design"]), {GUARD_LIVE, GUARD_RUNS})
        # an entry shown live that is gone after the reload is repainting
        tr2 = guard_trades(bars, ["open"] * 9)
        third = self.chart("rp3.csv", bars, live_from=None, trades=tr2)
        report2, _ = self.run_ok(["--chart", first, "--chart-after", third, "--tick", "0.1"])
        rc2 = self.assertHas(report2, "REPAINT_COMPARE", "FAIL")[0]
        self.assertIn(GUARD_ENTRY, rc2["evidence"]["differences_per_column"])

if __name__ == "__main__":
    unittest.main()
