#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lookahead_check.py - does a TradingView strategy backtest use prices or
information that cannot exist live?

It reads what TradingView lets you export and looks for the usual signs of
look-ahead, of calculation inside historical candles on made-up prices, of
repainting, and of a strategy that behaves differently on history and live:

  * a chart export ("Export chart data", CSV) with the strategy's plots;
    the "Guard: ..." rows of the Update 2 strategies (calculated live,
    calculations per candle, entry/exit price, position size, equity) are
    read when present: they give the history/live split without --live-from
    and the fill checks without the list of trades
  * optionally a second chart export taken after reloading the page
  * optionally the Strategy Tester "List of trades" export (CSV or XLSX)
  * optionally the Pine source (.pine)

Standard library only (Python >= 3.9). openpyxl is used only to read .xlsx.

Usage:
  python3 lookahead_check.py --chart A.csv [--chart-after B.csv]
      [--trades T.csv|T.xlsx] [--pine S.pine] [--live-from "YYYY-MM-DD HH:MM"]
      [--tick 0.1] [--slip-ticks 1] [--qty-step 0.001] [--atr-len 14]
      [--sl-mult 1] [--tp-mult 3] [--json out.json] [--out report.md] [--quiet]

Exit code: 2 if any FAIL finding, 1 if any WARN (no FAIL), 0 otherwise,
3 on input errors (missing file, unreadable CSV, missing columns).
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as _dt
import io
import json
import math
import os
import re
import sys
from collections import Counter, OrderedDict
from decimal import Decimal, InvalidOperation

TOOL = "lookahead_check"
VERSION = "1.0"
SEV_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}
MISSING_TEXT = {"", "nan", "none", "null", "n/a", "na"}
MIN_SIDE = 20          # rows on each side of a behaviour-change split
P_LIMIT = 0.01         # significance level for behaviour changes
EX_LIMIT = 10          # examples kept in evidence lists


class InputError(Exception):
    """Bad or unreadable input: reported on stderr, exit code 3."""


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
_THOUSANDS = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$")
_DEC_COMMA = re.compile(r"^-?\d+,\d+$")
_CURRENCY_TAIL = re.compile(r"(?<=\d)\s*[A-Za-z]{3,5}$")
_CURRENCY_HEAD = re.compile("^(-?)\\s*[$€£¥]\\s*")


def clean_num_text(v, decimal_comma=False):
    """Text of a number cell made readable by float(), or None if missing."""
    t = str(v).strip()
    if t.lower() in MISSING_TEXT:
        return None
    t = t.replace("−", "-")
    for sp in (" ", " ", " ", " "):
        t = t.replace(sp, "")
    t = _CURRENCY_HEAD.sub(r"\1", t)
    t = _CURRENCY_TAIL.sub("", t)
    if decimal_comma and "," in t and ("." not in t or t.rfind(",") > t.rfind(".")):
        t = t.replace(".", "").replace(",", ".")          # 89914,5 or 89.914,5
    elif _THOUSANDS.match(t):
        t = t.replace(",", "")
    elif _DEC_COMMA.match(t):
        t = t.replace(",", ".")                           # 89914,5
    return t


def to_num(v, decimal_comma=False):
    """Number or None (empty, NaN, text). Accepts a trailing currency code
    ("89914.5 USD"), a leading currency sign, thousands separators, and a
    decimal comma ("89914,5"; with decimal_comma=True also "89.914,5")."""
    if v is None:
        return None
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        f = float(v)
        return f if math.isfinite(f) else None
    t = clean_num_text(v, decimal_comma)
    if t is None:
        return None
    try:
        f = float(t)
    except ValueError:
        return None
    return f if math.isfinite(f) else None


def fmt_num(x, nd=6):
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return str(x)
    if not isinstance(x, float):
        return str(x)
    if not math.isfinite(x):
        return "n/a"
    if x == 0:
        return "0"
    if abs(x) >= 1:
        s = ("%." + str(nd) + "f") % x
        return s.rstrip("0").rstrip(".") if "." in s else s
    return "%.6g" % x


def fmt_pct(x):
    return "n/a" if x is None else "%.1f%%" % (100.0 * x)


def fmt_p(p):
    if p is None:
        return "n/a"
    if p < 1e-4:
        return "%.1e" % p
    return "%.4f" % p


def fmt_wall(d):
    if d is None:
        return None
    s = d.strftime("%Y-%m-%d %H:%M")
    if d.second:
        s += ":%02d" % d.second
    return s


def human_interval(sec):
    if sec is None:
        return "unknown"
    sec = int(round(sec))
    if sec % 86400 == 0:
        return "%dD" % (sec // 86400)
    if sec % 3600 == 0:
        return "%dh" % (sec // 3600)
    if sec % 60 == 0:
        return "%dm" % (sec // 60)
    return "%ds" % sec


def median(vals):
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def mean_std(vals):
    n = len(vals)
    if n == 0:
        return None, None
    m = sum(vals) / n
    var = sum((v - m) ** 2 for v in vals) / n
    return m, math.sqrt(var)


def clean_json(o):
    """Make evidence JSON-serialisable: no NaN/inf, datetimes as text."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return OrderedDict((str(k), clean_json(v)) for k, v in o.items())
    if isinstance(o, (list, tuple)):
        return [clean_json(v) for v in o]
    if isinstance(o, _dt.datetime):
        return fmt_wall(o)
    if isinstance(o, (str, int, bool)) or o is None:
        return o
    return str(o)


# --------------------------------------------------------------------------
# time parsing
# --------------------------------------------------------------------------
_UNIX_RE = re.compile(r"^-?\d+(\.\d+)?$")
_OFFSET_NOCOLON = re.compile(r"(T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?[+-]\d{2})(\d{2})$")
_FRAC_RE = re.compile(r"\.(\d+)")
_EPOCH0 = _dt.datetime(1970, 1, 1)
_DT_FORMATS = (
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M",
    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M",
    "%b %d, %Y, %H:%M", "%b %d, %Y %H:%M", "%d %b %Y %H:%M", "%Y-%m-%d",
)


def parse_dt(v):
    """datetime (naive or aware) from text, or None."""
    if v is None:
        return None
    if isinstance(v, _dt.datetime):
        return v
    if isinstance(v, _dt.date):
        return _dt.datetime(v.year, v.month, v.day)
    t = str(v).strip()
    if not t:
        return None
    t2 = t[:-1] + "+00:00" if t.endswith("Z") else t
    t2 = _OFFSET_NOCOLON.sub(r"\1:\2", t2)

    def _frac(m):  # Python 3.9 accepts only 3 or 6 fraction digits
        d = m.group(1)
        return "." + (d + "000000")[:6]
    t3 = _FRAC_RE.sub(_frac, t2, count=1) if re.search(r":\d{2}\.\d", t2) else t2
    for cand in (t2, t3):
        try:
            return _dt.datetime.fromisoformat(cand)
        except ValueError:
            pass
    for f in _DT_FORMATS:
        try:
            return _dt.datetime.strptime(t, f)
        except ValueError:
            pass
    return None


def parse_chart_time(text):
    """(epoch seconds, wall-clock naive datetime, kind) of a chart 'time' cell."""
    s = str(text).strip()
    if _UNIX_RE.match(s):
        v = float(s)
        if abs(v) > 1e11:      # milliseconds
            v /= 1000.0
        wall = _EPOCH0 + _dt.timedelta(seconds=v)
        return v, wall, "unix"
    d = parse_dt(s)
    if d is None:
        return None
    if d.tzinfo is not None:
        return d.timestamp(), d.replace(tzinfo=None), "iso_offset"
    return (d - _EPOCH0).total_seconds(), d, "iso_naive"


# --------------------------------------------------------------------------
# file reading
# --------------------------------------------------------------------------
def read_text(path):
    if not os.path.isfile(path):
        raise InputError("file not found: %s" % path)
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        raise InputError("cannot read %s: %s" % (path, e))
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            if enc == "utf-16" and not raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
                continue
            return text
        except UnicodeDecodeError:
            continue
    raise InputError("cannot decode %s as text" % path)


def read_csv(path):
    """(rows, delimiter) of a CSV file; the delimiter is guessed from the header."""
    text = read_text(path)
    first = text.split("\n", 1)[0]
    delim = ","
    if first.count(";") > first.count(",") and first.count(";") > 0:
        delim = ";"
    elif first.count("\t") > first.count(",") and first.count("\t") > 0:
        delim = "\t"
    try:
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    except csv.Error as e:
        raise InputError("cannot parse CSV %s: %s" % (path, e))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise InputError("%s is empty" % path)
    return rows, delim


# --------------------------------------------------------------------------
# chart export
# --------------------------------------------------------------------------
class Chart(object):
    pass


def unique_names(names):
    """Make repeated plot titles unique by suffixing " #2", " #3", ... A suffix
    that is already another column's title is skipped, so no column is lost."""
    originals = set(names)
    used = set()
    out = []
    for n in names:
        name = n
        if name in used:
            k = 2
            while ("%s #%d" % (n, k)) in used or ("%s #%d" % (n, k)) in originals:
                k += 1
            name = "%s #%d" % (n, k)
        used.add(name)
        out.append(name)
    return out


def load_chart(path):
    rows, delim = read_csv(path)
    dc = delim == ";"           # an Excel re-save in a decimal-comma locale
    header = [h.strip() for h in rows[0]]
    low = [h.lower() for h in header]
    if "time" not in low:
        raise InputError("chart export %s: no 'time' column. Header found: %s"
                         % (path, ", ".join(header[:12])))
    ti = low.index("time")
    idx = {}
    for name in ("open", "high", "low", "close"):
        if name not in low:
            raise InputError("chart export %s: no '%s' column. Header found: %s"
                             % (path, name, ", ".join(header[:12])))
        idx[name] = low.index(name)
    fixed = {ti} | set(idx.values())
    plot_idx = [i for i in range(len(header)) if i not in fixed]
    plot_names = unique_names([header[i] or ("column %d" % (i + 1)) for i in plot_idx])

    recs = []
    dropped_no_price = 0
    kinds = Counter()
    offsets = Counter()
    for rn, r in enumerate(rows[1:]):
        if len(r) <= ti or not r[ti].strip():
            continue
        tp = parse_chart_time(r[ti])
        if tp is None:
            raise InputError("chart export %s: cannot read time %r on data row %d"
                             % (path, r[ti], rn + 1))
        cell = lambda i: r[i].strip() if i < len(r) else ""
        o, h, l, c = (to_num(cell(idx[k]), dc) for k in ("open", "high", "low", "close"))
        if None in (o, h, l, c):
            dropped_no_price += 1
            continue
        kinds[tp[2]] += 1
        m = re.search(r"([+-]\d{2}:?\d{2}|Z)$", r[ti].strip())
        if m:
            offsets[m.group(1)] += 1
        recs.append((tp[0], tp[1], r[ti].strip(), o, h, l, c,
                     [cell(idx[k]) for k in ("open", "high", "low", "close")],
                     [to_num(cell(i), dc) for i in plot_idx]))
    if len(recs) < 2:
        raise InputError("chart export %s: need at least 2 candles with open/high/low/close" % path)
    order = sorted(range(len(recs)), key=lambda i: recs[i][0])
    seen = set()
    dups = []
    kept = []
    for i in order:
        e = recs[i][0]
        if e in seen:
            dups.append(recs[i][2])
            continue
        seen.add(e)
        kept.append(recs[i])
    ch = Chart()
    ch.path = path
    ch.n = len(kept)
    ch.epoch = [r[0] for r in kept]
    ch.wall = [r[1] for r in kept]
    ch.raw_time = [r[2] for r in kept]
    ch.O = [r[3] for r in kept]
    ch.H = [r[4] for r in kept]
    ch.L = [r[5] for r in kept]
    ch.C = [r[6] for r in kept]
    ch.raw_prices = [s for r in kept for s in r[7]]
    ch.cols = OrderedDict()
    for j, name in enumerate(plot_names):
        ch.cols[name] = [r[8][j] for r in kept]
    ch.duplicates = dups
    ch.dropped_no_price = dropped_no_price
    ch.time_kind = kinds.most_common(1)[0][0] if kinds else "unknown"
    ch.utc_offsets = [k for k, _ in offsets.most_common()]
    ch.was_unsorted = order != sorted(order)
    diffs = [ch.epoch[i + 1] - ch.epoch[i] for i in range(ch.n - 1)]
    pos = [round(d, 3) for d in diffs if d > 0]
    ch.interval = Counter(pos).most_common(1)[0][0] if pos else None
    if not ch.interval:
        raise InputError("chart export %s: cannot work out the bar interval" % path)
    walls = sorted((w, i) for i, w in enumerate(ch.wall))
    ch.wall_sorted = [w for w, _ in walls]
    ch.wall_sorted_idx = [i for _, i in walls]
    ch.lo_price = min(ch.L)
    ch.hi_price = max(ch.H)
    return ch


def candles_of(ch, t):
    """Rows whose candle contains time t (open <= t < open+interval). A naive
    wall-clock time can match two rows in the hour that repeats when the clocks
    go back (daylight saving time ends); an aware time matches at most one."""
    if t is None:
        return []
    if t.tzinfo is not None:
        e = t.timestamp()
        k = bisect.bisect_right(ch.epoch, e) - 1
        if k >= 0 and e < ch.epoch[k] + ch.interval:
            return [k]
        return []
    step = _dt.timedelta(seconds=ch.interval)
    j = bisect.bisect_right(ch.wall_sorted, t) - 1
    out = []
    while j >= 0 and t < ch.wall_sorted[j] + step:
        out.append(ch.wall_sorted_idx[j])
        j -= 1
    return sorted(out)


def first_live_row(ch, live):
    """First row whose candle closes after the live-from time (that candle was
    finished in real time)."""
    step = _dt.timedelta(seconds=ch.interval)
    for i in range(ch.n):
        if live.tzinfo is not None:
            if ch.epoch[i] + ch.interval > live.timestamp():
                return i
        elif ch.wall[i] + step > live:
            return i
    return None


def estimate_tick(raw_values):
    decs = []
    vals = []
    for s in raw_values:
        if s is None:
            continue
        t = clean_num_text(s) if isinstance(s, str) else repr(float(s))
        if not t:
            continue
        try:
            d = Decimal(t)
        except InvalidOperation:
            continue
        if not d.is_finite():
            continue
        exp = d.normalize().as_tuple().exponent
        nd = max(0, -exp) if isinstance(exp, int) else 0
        if nd > 10:          # float noise such as 2650.1000000000004
            continue
        decs.append(nd)
        vals.append(d)
    if not decs:
        return None
    d = max(decs)
    scale = Decimal(10) ** d
    ints = [int((v * scale).to_integral_value()) for v in vals[:20000]]
    g = 0
    base = ints[0]
    for x in ints[1:]:
        g = math.gcd(g, abs(x - base))
        if g == 1:
            break
    if g == 0 or len(ints) < 20:
        g = 1
    return float(Decimal(g) / scale)


# --------------------------------------------------------------------------
# trades export
# --------------------------------------------------------------------------
_COL_PATTERNS = OrderedDict([
    ("num", re.compile(r"trade\s*#|^#$|trade no", re.I)),
    ("type", re.compile(r"^type$", re.I)),
    ("time", re.compile(r"date|time", re.I)),
    ("price", re.compile(r"^price", re.I)),
    ("profit", re.compile(r"^(net )?(p&l|profit)(?! %)", re.I)),
    ("signal", re.compile(r"signal", re.I)),
])
_QTY_STRONG = re.compile(r"contracts|qty|quantity", re.I)
_QTY_WEAK = re.compile(r"position size.*qty|size", re.I)


def map_trade_columns(header):
    m = {}
    for key, rx in _COL_PATTERNS.items():
        for i, h in enumerate(header):
            if h and rx.search(h.strip()):
                if key == "profit" and "%" in h:
                    continue
                m[key] = i
                break
    for i, h in enumerate(header):
        if h and _QTY_STRONG.search(h) and "value" not in h.lower():
            m["qty"] = i
            break
    if "qty" not in m:
        for i, h in enumerate(header):
            if h and _QTY_WEAK.search(h) and "value" not in h.lower():
                m["qty"] = i
                break
    return m


def _xlsx_sheets(path):
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        raise InputError("reading .xlsx needs openpyxl (pip install openpyxl); "
                         "or export the list of trades as CSV")
    import openpyxl
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as e:  # openpyxl raises many types
        raise InputError("cannot open %s: %s" % (path, e))
    out = OrderedDict()
    for ws in wb.worksheets:
        rows = []
        for r in ws.iter_rows(values_only=True):
            if r is None:
                continue
            rows.append(list(r))
        out[ws.title] = rows
    try:
        wb.close()
    except Exception:
        pass
    return out


def _first_header_row(rows):
    for i, r in enumerate(rows[:30]):
        cells = [("" if c is None else str(c)).strip() for c in r]
        if sum(1 for c in cells if c) >= 3:
            return i, cells
    return None, None


def load_trades(path):
    props = []
    sheet_name = None
    dc = False
    if path.lower().endswith((".xlsx", ".xlsm")):
        if not os.path.isfile(path):
            raise InputError("file not found: %s" % path)
        sheets = _xlsx_sheets(path)
        if not sheets:
            raise InputError("%s has no sheets" % path)
        names = list(sheets.keys())
        order = [n for n in names if "list of trades" in n.lower()]
        order += [n for n in names if "trade" in n.lower() and n not in order]
        order += [n for n in names if n not in order]
        chosen = None
        for n in order:
            hi, hdr = _first_header_row(sheets[n])
            if hdr is None:
                continue
            mm = map_trade_columns(hdr)
            if all(k in mm for k in ("type", "time", "price")):
                chosen = (n, hi, hdr)
                break
        if chosen is None:
            n = order[0]
            hi, hdr = _first_header_row(sheets[n])
            raise InputError("cannot find the list of trades in %s (sheet %r). Header found: %s"
                             % (path, n, ", ".join(hdr or [])))
        sheet_name, hi, header = chosen
        data = sheets[sheet_name][hi + 1:]
        for n in names:
            if "propert" in n.lower():
                for r in sheets[n]:
                    cells = [str(c).strip() for c in r if c is not None and str(c).strip()]
                    if len(cells) >= 2 and re.search(
                            r"recalc|tick|order fill|magnif|detali|bar close|process|"
                            r"slippage|commission|fill|execution|delay", " ".join(cells), re.I):
                        props.append(" : ".join(cells[:3])[:200])
    else:
        rows, delim = read_csv(path)
        dc = delim == ";"       # an Excel re-save in a decimal-comma locale
        hi, header = _first_header_row(rows)
        if header is None:
            raise InputError("cannot find a header row in %s" % path)
        data = rows[hi + 1:]
    m = map_trade_columns(header)
    missing = [k for k in ("type", "time", "price") if k not in m]
    if missing:
        raise InputError("cannot read the list of trades in %s: no %s column. Header found: %s"
                         % (path, "/".join(missing), ", ".join(str(h) for h in header)))

    def cell(r, k):
        i = m.get(k)
        if i is None or i >= len(r):
            return None
        return r[i]

    fills = []
    for rn, r in enumerate(data):
        if not any(c is not None and str(c).strip() for c in r):
            continue
        typ = str(cell(r, "type") or "").strip()
        if not typ:
            continue
        tl = typ.lower()
        role = "entry" if "entry" in tl else "exit" if "exit" in tl else None
        side = "long" if "long" in tl or "buy" in tl else "short" if "short" in tl or "sell" in tl else None
        sig = str(cell(r, "signal") or "").strip()
        traw = cell(r, "time")
        t = parse_dt(traw)
        price_raw = cell(r, "price")
        fills.append({
            "row": rn, "num": cell(r, "num"), "type": typ, "role": role, "side": side,
            "signal": sig, "time": t, "time_raw": traw,
            "price": to_num(price_raw, dc), "price_raw": price_raw,
            "qty": to_num(cell(r, "qty"), dc), "profit": to_num(cell(r, "profit"), dc),
            "profit_raw": cell(r, "profit"),
        })
    if not fills:
        raise InputError("no trades found in %s. Header found: %s" % (path, ", ".join(str(h) for h in header)))
    hdr_text = ", ".join(str(h) for h in header)
    bad = [f for f in fills if f["time"] is None and f["signal"].lower() != "open"]
    if bad and len(bad) > len(fills) // 2:
        raise InputError("cannot read the trade times in %s (e.g. %r). Header found: %s"
                         % (path, bad[0]["time_raw"], hdr_text))
    # prices: an unreadable price must not turn into a silent PASS
    priced = [f for f in fills if f["signal"].lower() != "open"]
    nop = [f for f in priced if f["price"] is None]
    if priced and len(nop) > 0.5 * len(priced):
        ex = next((f["price_raw"] for f in nop if f["price_raw"] not in (None, "")), None)
        raise InputError("cannot read the fill prices in %s (column %r, e.g. %r). Export the list of "
                         "trades again as CSV with plain numbers, or send this header: %s"
                         % (path, str(header[m["price"]]), ex, hdr_text))

    # group into trades
    groups = OrderedDict()
    if "num" in m:
        for f in fills:
            key = str(f["num"]).strip()
            n = to_num(key)
            key = str(int(n)) if n is not None and n == int(n) else key
            groups.setdefault(key, []).append(f)
    else:
        cur = []
        k = 0
        for f in fills:
            cur.append(f)
            if len(cur) == 2:
                groups[str(k)] = cur
                cur = []
                k += 1
        if cur:
            groups[str(k)] = cur
    trades = []
    for key, fs in groups.items():
        entry = next((f for f in fs if f["role"] == "entry"), None)
        exit_ = next((f for f in fs if f["role"] == "exit"), None)
        if entry is None and exit_ is None:
            # "Long"/"Short" with separate rows: earlier = entry
            fs2 = sorted(fs, key=lambda f: (f["time"] is None, f["time"] or _EPOCH0))
            entry = fs2[0]
            exit_ = fs2[1] if len(fs2) > 1 else None
        side = (entry or exit_)["side"] or (exit_ or entry)["side"]
        is_open = exit_ is None or exit_["signal"].lower() == "open" or exit_["time"] is None
        profit = None
        if exit_ is not None and exit_["profit"] is not None:
            profit = exit_["profit"]
        elif entry is not None:
            profit = entry["profit"]
        qty = (entry or {}).get("qty") if entry else None
        if qty is None and exit_ is not None:
            qty = exit_["qty"]
        trades.append({
            "num": key, "side": side, "entry": entry, "exit": exit_, "open": is_open,
            "profit": profit, "qty": qty,
        })
    prof_bad = [f["profit_raw"] for f in fills if f["profit"] is None
                and f["profit_raw"] is not None and str(f["profit_raw"]).strip() != ""]
    info = {"path": path, "sheet": sheet_name,
            "columns": OrderedDict((k, str(header[i])) for k, i in m.items()),
            "properties_rows": props, "profit_column": "profit" in m,
            "profit_example": prof_bad[0] if prof_bad else None,
            "decimal_comma": dc}
    return trades, info


# --------------------------------------------------------------------------
# findings
# --------------------------------------------------------------------------
class Findings(object):
    def __init__(self):
        self.items = []
        self.not_checked = []

    def add(self, fid, sev, title, detail, evidence=None, column=None):
        d = OrderedDict()
        d["id"] = fid
        d["severity"] = sev
        d["title"] = title
        d["detail"] = detail
        if column is not None:
            d["column"] = column
        d["evidence"] = evidence if evidence is not None else OrderedDict()
        self.items.append(d)
        return d

    def nc(self, text):
        if text not in self.not_checked:
            self.not_checked.append(text)

    def sorted_items(self):
        return sorted(self.items, key=lambda d: SEV_ORDER[d["severity"]])

    def counts(self):
        c = OrderedDict([("FAIL", 0), ("WARN", 0), ("INFO", 0)])
        for d in self.items:
            c[d["severity"]] += 1
        return c

    def verdict(self):
        c = self.counts()
        return "FAIL" if c["FAIL"] else "WARN" if c["WARN"] else "PASS"


# --------------------------------------------------------------------------
# statistics: hypergeometric split test
# --------------------------------------------------------------------------
class LogFact(object):
    def __init__(self, n):
        self.lf = [0.0] * (n + 2)
        for i in range(2, n + 2):
            self.lf[i] = self.lf[i - 1] + math.log(i)

    def lc(self, n, k):
        if k < 0 or k > n:
            return -math.inf
        return self.lf[n] - self.lf[k] - self.lf[n - k]


def hyper_tail(N, K, n, x, lower, lf):
    """P(X <= x) if lower else P(X >= x), X ~ Hypergeometric(N, K, n)."""
    lo = max(0, n - (N - K))
    hi = min(n, K)
    if lower and x >= hi:
        return 1.0
    if not lower and x <= lo:
        return 1.0
    base = lf.lc(N, n)
    total = 0.0
    j = x
    step = -1 if lower else 1
    last = None
    while lo <= j <= hi:
        t = math.exp(lf.lc(K, j) + lf.lc(N - K, n - j) - base)
        total += t
        if last is not None and t < last and t < total * 1e-17:
            break
        last = t
        j += step
    return min(1.0, total)


def split_p(N, K, k, x, lf):
    """One-sided tail of x events among the first k of N rows (K events)."""
    mean = K * k / float(N)
    return hyper_tail(N, K, k, x, x < mean, lf)


def scan_split(ev, lf):
    N = len(ev)
    K = sum(ev)
    if N < 2 * MIN_SIDE or K == 0 or K == N:
        return None
    cum = [0]
    for e in ev:
        cum.append(cum[-1] + e)
    M = N - 2 * MIN_SIDE + 1
    best = None
    for k in range(MIN_SIDE, N - MIN_SIDE + 1):
        x = cum[k]
        mean = K * k / float(N)
        var = K * (N - K) * k * (N - k) / float(N * N * (N - 1)) if N > 1 else 0
        if var > 0 and abs(x - mean) < math.sqrt(var):
            continue
        p = split_p(N, K, k, x, lf)
        if best is None or p < best[0]:
            best = (p, k, x)
    if best is None:
        return {"k": None, "p": 1.0, "p_adj": 1.0, "M": M, "K": K, "N": N}
    p, k, x = best
    return {"k": k, "x": x, "p": p, "p_adj": min(1.0, p * M), "M": M, "K": K, "N": N}


# --------------------------------------------------------------------------
# chart checks
# --------------------------------------------------------------------------
def classify_columns(ch, guard=None):
    span = ch.hi_price - ch.lo_price
    pad = 0.05 * span if span > 0 else 0.05 * abs(ch.hi_price)
    lo, hi = ch.lo_price - pad, ch.hi_price + pad
    classes = OrderedDict()
    guard_names = set(guard.names()) if guard else set()
    for name, vals in ch.cols.items():
        if name in guard_names:
            classes[name] = "guard"      # read by the Guard checks, not by the generic tests
            continue
        nm = [v for v in vals if v is not None]
        if not nm:
            classes[name] = "empty"
            continue
        if all(v == 0.0 or v == 1.0 for v in nm):
            classes[name] = "binary"
            continue
        integer = all(abs(v - round(v)) < 1e-9 for v in nm)
        nondec = all(b >= a for a, b in zip(nm, nm[1:]))
        if integer and nondec and len(set(nm)) >= 2:
            classes[name] = "counter"
            continue
        med = median(nm)
        classes[name] = "price_level" if lo <= med <= hi else "other"
    return classes


def gap_kind(ch, i, diff):
    """'weekend', 'daily' (recurring break) or 'irregular' for the gap before row i."""
    a, b = ch.wall[i - 1], ch.wall[i]
    if 86400 <= diff <= 4 * 86400:
        d = a.date()
        while d <= b.date():
            if d.weekday() >= 5:
                return "weekend"
            d += _dt.timedelta(days=1)
    return None


def check_data(ch, tick, tick_src, live, res, live_row=None, live_source=None):
    n = ch.n
    ev = OrderedDict()
    ev["rows"] = n
    ev["first_time"] = fmt_wall(ch.wall[0])
    ev["last_time"] = fmt_wall(ch.wall[-1])
    ev["bar_interval_seconds"] = ch.interval
    ev["bar_interval"] = human_interval(ch.interval)
    ev["tick"] = tick
    ev["tick_source"] = tick_src
    ev["time_format"] = ch.time_kind
    if ch.utc_offsets:
        ev["utc_offsets_in_export"] = ch.utc_offsets[:3]
    ev["plot_columns"] = len(ch.cols)
    if ch.dropped_no_price:
        ev["rows_without_prices_ignored"] = ch.dropped_no_price
    if ch.was_unsorted:
        ev["note"] = "rows were not in time order; they were sorted"
    if live is not None:
        ev["live_from"] = fmt_wall(live.replace(tzinfo=None)) if live.tzinfo else fmt_wall(live)
    if live_row is not None:
        ev["live_split_row"] = live_row
        ev["live_split_time"] = fmt_wall(ch.wall[live_row])
        ev["live_split_source"] = live_source
    tz_note = ""
    if ch.time_kind == "unix":
        tz_note = (" Times in this export are UNIX seconds and are shown in UTC; "
                   "--live-from and trade times are read as UTC too.")
    res.add("DATA_SUMMARY", "INFO",
            "Chart export: %d candles of %s from %s to %s"
            % (n, human_interval(ch.interval), ev["first_time"], ev["last_time"]),
            "Basic facts about the chart export. The tick (smallest price step) used for "
            "price comparisons is %s (%s); if it is wrong, pass --tick.%s"
            % (fmt_num(tick) if tick else "unknown", tick_src, tz_note), ev)

    # gaps
    gaps = []
    for i in range(1, n):
        d = ch.epoch[i] - ch.epoch[i - 1]
        if d > ch.interval * 1.0001:
            gaps.append((i, d))
    if gaps:
        # a break that starts and ends at the same times of day again and again
        # (overnight session close, daily maintenance) is the market's schedule,
        # whatever its length
        keyc = Counter((ch.wall[i - 1].time(), ch.wall[i].time()) for i, d in gaps)
        kinds = []
        for i, d in gaps:
            k = gap_kind(ch, i, d)
            if k is None:
                k = "daily" if keyc[(ch.wall[i - 1].time(), ch.wall[i].time())] >= 3 else "irregular"
            kinds.append(k)
        irregular = [g for g, k in zip(gaps, kinds) if k == "irregular"]
        missing = sum(int(round(d / ch.interval)) - 1 for _, d in irregular)
        exs = []
        order = [x for x in zip(gaps, kinds) if x[1] == "irregular"] + \
                [x for x in zip(gaps, kinds) if x[1] != "irregular"]
        for (i, d), k in order[:EX_LIMIT]:
            exs.append(OrderedDict([("after_row", i - 1), ("from", fmt_wall(ch.wall[i - 1])),
                                    ("to", fmt_wall(ch.wall[i])),
                                    ("missing_candles", int(round(d / ch.interval)) - 1),
                                    ("kind", k)]))
        ev = OrderedDict([("gaps", len(gaps)), ("irregular_gaps", len(irregular)),
                          ("missing_candles_in_irregular_gaps", missing),
                          ("weekend_gaps", kinds.count("weekend")),
                          ("recurring_session_gaps", kinds.count("daily")),
                          ("examples", exs)])
        sev = "WARN" if irregular else "INFO"
        if irregular:
            title = ("%d gaps in the candle times, %d not explained by weekends or session breaks "
                     "(%d missing candles in those)" % (len(gaps), len(irregular), missing))
        else:
            title = ("%d gaps in the candle times, all weekends or recurring session breaks"
                     % len(gaps))
        res.add("DATA_GAPS", sev, title,
                "Some candles are missing between rows. Market closures (weekends, the overnight or "
                "daily break of a session market) are normal: a break that starts and ends at the same "
                "times of day at least 3 times counts as a session break. Gaps in the middle of a "
                "trading session mean the export is incomplete, so checks around them are less "
                "reliable. Export again with the full history loaded if this is not expected. A "
                "holiday on a session market can also show up here.", ev)
    if ch.duplicates:
        res.add("DATA_DUPLICATE_TIMES", "WARN",
                "%d candles appear more than once with the same time" % len(ch.duplicates),
                "The export repeats some times; only the first copy of each was used. Export again "
                "if this is not expected (two charts merged, or the time column is not the candle time).",
                OrderedDict([("duplicates", len(ch.duplicates)),
                             ("examples", ch.duplicates[:EX_LIMIT])]))
    res.add("DATA_LAST_ROW_EXCLUDED", "INFO",
            "The last candle (%s) was left out of the history/live comparisons" % fmt_wall(ch.wall[-1]),
            "The last row of an export is often a candle that had not closed yet, so its values "
            "are not final. It is left out of the behaviour-change tests and the two-export "
            "comparison, and still used elsewhere.",
            OrderedDict([("row", n - 1), ("time", fmt_wall(ch.wall[-1]))]))


def check_columns(ch, classes, res):
    cnt = Counter(classes.values())
    groups = OrderedDict()
    for k in ("binary", "counter", "price_level", "empty", "other"):
        groups[k] = [c for c, v in classes.items() if v == k]
    if cnt["guard"]:
        groups["guard"] = [c for c, v in classes.items() if v == "guard"]
    # plots with no value on the first rows (e.g. seconds data TradingView keeps
    # only for a short history): older history ran without them
    late = OrderedDict()
    for name, kind in classes.items():
        if kind in ("empty", "guard"):
            continue
        vals = ch.cols[name]
        first = next(i for i, v in enumerate(vals) if v is not None)
        dense = sum(1 for v in vals[first:] if v is not None) >= 0.9 * (ch.n - first)
        if first >= 10 and dense:      # sparse plots (stops, markers) start late by design
            late[name] = OrderedDict([("first_row_with_value", first),
                                      ("first_time_with_value", fmt_wall(ch.wall[first]))])
    extra = ""
    if late:
        groups["start_late"] = late
        extra = (" %d plot(s) have no value on the first rows of the export (listed under start_late). "
                 "That is either an indicator still warming up, or data TradingView keeps only for a "
                 "short history (seconds timeframes in particular). In the second case older history "
                 "ran without that input, so the strategy may behave differently there than on recent "
                 "candles and live." % len(late))
    title = ("Plot columns: %d on/off, %d counters, %d price levels, %d empty, %d other"
             % (cnt["binary"], cnt["counter"], cnt["price_level"], cnt["empty"], cnt["other"]))
    if cnt["guard"]:
        title += ", %d Guard rows" % cnt["guard"]
        extra += (" The %d 'Guard: ...' columns are the Data Window rows of the strategy's live-safe "
                  "guard (Update 2); they are read by the Guard checks and left out of the generic "
                  "on/off, counter and price-level tests." % cnt["guard"])
    res.add("COLUMNS", "INFO", title,
            "How each plot column of the export was read. On/off columns (only 0 and 1) and "
            "counters (a running count) are tested for a change of behaviour; price levels are "
            "compared with the candle prices; 'other' columns are only used in the two-export "
            "comparison." + extra, groups)


_DIR_WORDS = {"buy": "sell", "sell": "buy", "long": "short", "short": "long",
              "bull": "bear", "bear": "bull", "bullish": "bearish", "bearish": "bullish"}
_DIR_RE = re.compile(r"\b(buy|sell|long|short|bullish|bearish|bull|bear)\b", re.I)


def direction_pairs(classes):
    """Pairs of on/off columns whose names differ only by buy/sell, long/short or
    bull/bear (e.g. 'FGF buy allowed' / 'FGF sell allowed')."""
    keyed = OrderedDict()
    for name, kind in classes.items():
        if kind != "binary":
            continue
        words = _DIR_RE.findall(name)
        if len(words) != 1:
            continue
        key = _DIR_RE.sub("\x00", name).lower()
        keyed.setdefault(key, []).append((name, words[0].lower()))
    pairs = []
    for key, members in keyed.items():
        if len(members) == 2 and _DIR_WORDS.get(members[0][1]) == members[1][1]:
            (a, wa), (b, wb) = members
            label = _DIR_RE.sub(lambda m: "%s/%s" % (m.group(0), _DIR_WORDS[m.group(0).lower()]), a, 1)
            pairs.append((a, b, label + " (either side)"))
    return pairs


def _state(vals, N):
    return [1 if (v is not None and v >= 0.5) else 0 for v in vals[:N]]


def _onsets(st):
    """1 on rows where an on/off series turns on (0 -> 1). A state such as a
    trend filter stays on for many rows in a row, so its rows are not
    independent events; its switches on are. For one-row signals both are the
    same. Row 0 is never an onset (the row before it is unknown)."""
    return [0] + [1 if st[i] and not st[i - 1] else 0 for i in range(1, len(st))]


def check_behaviour(ch, classes, live_row, live_label, res, guard=None, live_source=None):
    N = ch.n - 1  # last row excluded
    if N < 2:
        return
    lf = LogFact(N + 2)
    tested = 0
    # (label, kind, events, offset, what, state or None, member columns)
    series = []
    for name, kind in classes.items():
        vals = ch.cols[name]
        if kind == "binary":
            st = _state(vals, N)
            series.append((name, kind, _onsets(st), 0, "rows where it turns from 0 to 1", st, None))
        elif kind == "counter":
            ev = []
            for i in range(1, N):
                a, b = vals[i - 1], vals[i]
                ev.append(1 if (a is not None and b is not None and b - a > 0) else 0)
            series.append((name, kind, ev, 1, "rows where the count goes up", None, None))
        elif kind == "guard" and guard is not None and name == guard.col("entry"):
            # the Guard entry-price row: a value means a trade was opened on that candle
            ev = [1 if v is not None else 0 for v in vals[:N]]
            series.append((name, "guard entries", ev, 0,
                           "rows where a trade was opened (an entry price is shown)", None, None))
    # buy/sell permission pairs are also tested together: a filter that only ever
    # opens live may show too few events per side to be significant alone
    for a, b, label in direction_pairs(classes):
        sa, sb = _state(ch.cols[a], N), _state(ch.cols[b], N)
        st = [max(x, y) for x, y in zip(sa, sb)]
        series.append((label, "binary pair (either column is 1)", _onsets(st), 0,
                       "rows where '%s' or '%s' turns from 0 to 1" % (a, b), st, (a, b)))
    reported = set()
    for name, kind, ev, offset, what, st, members in series:
        if len(ev) < 2:
            continue
        switch = None
        if st is not None:
            chg = [i for i in range(1, len(st)) if st[i] != st[i - 1]]
            if len(chg) == 1 and MIN_SIDE <= chg[0] <= len(st) - MIN_SIDE:
                switch = chg[0]
        K = sum(ev)
        if (K == 0 or K == len(ev)) and switch is None:
            continue
        tested += 1
        sc = scan_split(ev, lf) if len(ev) >= 2 * MIN_SIDE and 0 < K < len(ev) else None
        lv = None
        if live_row is not None and 0 < K < len(ev):
            k = live_row - offset
            nn = len(ev)
            if 5 <= k <= nn - 5:
                x = sum(ev[:k])
                p = split_p(nn, K, k, x, LogFact(nn + 2) if nn + 2 > len(lf.lf) else lf)
                lv = OrderedDict([
                    ("split_row", live_row), ("split_time", live_label),
                    ("rows_before", k), ("events_before", x),
                    ("rate_before", x / float(k)),
                    ("rows_after", nn - k), ("events_after", K - x),
                    ("rate_after", (K - x) / float(nn - k)), ("p", p)])
        scan_sig = sc is not None and sc.get("k") is not None and sc["p_adj"] < P_LIMIT
        live_sig = lv is not None and lv["p"] < P_LIMIT
        if not (scan_sig or live_sig or switch is not None):
            continue
        if members is not None and (all(m in reported for m in members) or
                                    min(sum(1 for v in ch.cols[m][:N] if v is not None and v >= 0.5)
                                        for m in members) == 0):
            continue     # both sides already reported, or one side never fires (nothing to add)
        evd = OrderedDict([("column", name), ("kind", kind), ("tested", what),
                           ("rows_tested", len(ev)), ("events", K)])
        if members is not None:
            evd["columns_combined"] = list(members)
        if sc is not None and sc.get("k") is not None:
            k, x = sc["k"], sc["x"]
            nn = len(ev)
            evd["scan"] = OrderedDict([
                ("split_row", k + offset), ("split_time", fmt_wall(ch.wall[k + offset])),
                ("rows_before", k), ("events_before", x), ("rate_before", x / float(k)),
                ("rows_after", nn - k), ("events_after", K - x),
                ("rate_after", (K - x) / float(nn - k)),
                ("p_min", sc["p"]), ("splits_tried", sc["M"]), ("p_adjusted", sc["p_adj"]),
                ("significant", scan_sig)])
        if lv is not None:
            evd["live_from"] = lv
        if switch is not None and not (scan_sig or live_sig):
            on = st[switch] == 1
            # one switch is a single event: the rate tests above say nothing about it
            evd.pop("scan", None)
            evd.pop("live_from", None)
            evd["tested"] = "the on/off state: it changed exactly once"
            evd["one_time_switch_row"] = switch
            evd["one_time_switch_time"] = fmt_wall(ch.wall[switch])
            evd["switched_to"] = 1 if on else 0
            evd["rows_before_switch"] = switch
            evd["rows_after_switch"] = len(st) - switch
            if live_row is not None:
                evd["switch_row_minus_live_from_row"] = switch - live_row
            when = fmt_wall(ch.wall[switch])
            title = ("'%s' switched from %d to %d at %s and stayed %d (%d on all %d candles before)"
                     % (name, 0 if on else 1, 1 if on else 0, when, 1 if on else 0, 0 if on else 1, switch))
            detail = ("This on/off plot changed once, at %s, and never changed back. A slow state (for "
                      "example a long trend filter) can do that for market reasons. A value that latches "
                      "and never resets can also mean a variable got stuck, for example one set during an "
                      "in-candle run, or that history and live were calculated differently. Compare %s with "
                      "when the chart was last loaded (pass it with --live-from) and with other findings at "
                      "the same time." % (when, when))
            res.add("BEHAVIOUR_CHANGE", "WARN", title, detail, evd, column=name)
            reported.add(name)
            continue
        if live_sig:
            use = lv
            when = lv["split_time"]
            pshow = lv["p"]
            how = ("at the first candle the Guard rows mark as calculated live"
                   if live_source == GUARD_LIVE_TITLE else "at the --live-from time")
        else:
            use = evd["scan"]
            when = use["split_time"]
            pshow = use["p_adjusted"]
            how = "at the most surprising split (adjusted for trying %d splits)" % sc["M"]
        title = ("'%s' behaves differently from %s on: %s of candles before, %s after"
                 % (name, when, fmt_pct(use["rate_before"]), fmt_pct(use["rate_after"])))
        if members is not None:
            title = ("'%s' and '%s' together behave differently from %s on: %d of %d candles before, "
                     "%d of %d after" % (members[0], members[1], when, use["events_before"],
                                         use["rows_before"], use["events_after"], use["rows_after"]))
        if switch is not None:
            evd["one_time_switch_row"] = switch
            evd["one_time_switch_time"] = fmt_wall(ch.wall[switch])
        unit = ("count goes up" if kind == "counter" else "strategy opens trades" if kind == "guard entries"
                else "plot turns on (from 0 to 1)")
        detail = ("This %s at a very different rate from %s on (%s; chance of a split this "
                  "uneven by luck p = %s). A strategy that runs the same way on history and live "
                  "should not change its behaviour at the moment the chart went live. If %s is close "
                  "to when you last loaded or refreshed the chart, history was most likely calculated "
                  "differently from live, and the backtest does not show what the strategy does live. "
                  % (unit, when, how, fmt_p(pshow), when))
        if live_sig and live_source == GUARD_LIVE_TITLE:
            detail += ("This split is the first candle calculated live according to the strategy's "
                       "Guard rows (no --live-from needed).")
        elif live_sig:
            detail += "This split is the --live-from time you gave."
        else:
            detail += "When was the chart last loaded? Pass that time with --live-from to test it directly."
        if members is not None:
            detail = ("The buy side and the sell side are counted together here, because each side "
                      "alone fires too rarely to be sure. " + detail)
        res.add("BEHAVIOUR_CHANGE", "WARN", title, detail, evd, column=name)
        reported.add(name)
    return tested


def check_level_close(ch, classes, tick, res):
    if not tick:
        res.nc("Levels equal to the close / frozen stop distances: no tick size (pass --tick)")
        return
    for name, kind in classes.items():
        if kind != "price_level":
            continue
        vals = ch.cols[name]
        nm = [(i, v) for i, v in enumerate(vals) if v is not None]
        eq = [(i, v) for i, v in nm if abs(v - ch.C[i]) <= tick / 2.0 + 1e-12]
        if len(nm) >= 0.9 * ch.n and len(eq) >= 0.99 * len(nm):
            continue        # a plot of the close itself (e.g. plot(close)), not a level
        if len(nm) and len(eq) >= 20 and len(eq) >= 0.5 * len(nm):
            exs = [OrderedDict([("row", i), ("time", fmt_wall(ch.wall[i])), ("value", v),
                                ("close", ch.C[i])]) for i, v in eq[:5]]
            res.add("LEVEL_EQUALS_CLOSE", "WARN",
                    "'%s' equals the candle's own close on %d of %d rows (%s)"
                    % (name, len(eq), len(nm), fmt_pct(len(eq) / float(len(nm)))),
                    "This level is built from the same candle's close. A decision taken at the "
                    "close that compares the price with this level compares the close with "
                    "itself, so it cannot give a direction at the close. If the script also runs "
                    "inside candles (live with 'On realtime bar tick', on history with 'On history bar "
                    "tick' or after fills with 'On order fill'), those runs see a different answer than "
                    "the close, so live and history disagree. "
                    "Compare price with a level from an earlier, closed candle instead.",
                    OrderedDict([("column", name), ("rows_with_value", len(nm)),
                                 ("rows_equal_to_close", len(eq)),
                                 ("share", len(eq) / float(len(nm))), ("examples", exs)]),
                    column=name)


def check_frozen_spread(ch, classes, tick, res, skip_pairs=()):
    if not tick:
        return
    skip = set(frozenset(p) for p in skip_pairs)
    tol = tick / 2.0 + 1e-9
    levels = [c for c, k in classes.items() if k == "price_level"]
    present = {c: [i for i, v in enumerate(ch.cols[c]) if v is not None] for c in levels}
    pairs = []
    for ai in range(len(levels)):
        a = levels[ai]
        va = ch.cols[a]
        sa = set(present[a])
        for b in levels[ai + 1:]:
            if frozenset((a, b)) in skip:
                continue        # reported as S3_FROZEN_ATR with the ATR it was frozen at
            vb = ch.cols[b]
            rows = [i for i in present[b] if i in sa]
            if len(rows) < 5:
                continue
            lo = hi = None
            ok = True
            for i in rows:
                d = vb[i] - va[i]
                lo = d if lo is None or d < lo else lo
                hi = d if hi is None or d > hi else hi
                if hi - lo > tol:
                    ok = False
                    break
            if not ok:
                continue
            spread = (lo + hi) / 2.0
            if abs(spread) <= tol:      # the same value, not a distance
                continue
            if len(set(va[i] for i in rows)) < 3 or len(set(vb[i] for i in rows)) < 3:
                continue
            rng = [ch.H[i] - ch.L[i] for i in rows]
            m, s = mean_std(rng)
            cv = s / m if m else 0.0
            if cv <= 0.2:
                continue
            pairs.append(OrderedDict([
                ("columns", [a, b]), ("spread", abs(spread)), ("rows", len(rows)),
                ("first_row", rows[0]), ("first_time", fmt_wall(ch.wall[rows[0]])),
                ("last_row", rows[-1]), ("last_time", fmt_wall(ch.wall[rows[-1]])),
                ("distinct_values", [len(set(va[i] for i in rows)), len(set(vb[i] for i in rows))]),
                ("candle_range_min", min(rng)), ("candle_range_max", max(rng)),
                ("candle_range_cv", cv), ("example_rows", rows[:EX_LIMIT])]))
    if pairs:
        names = "; ".join("%s / %s = %s" % (p["columns"][0], p["columns"][1], fmt_num(p["spread"]))
                          for p in pairs[:4])
        res.add("FROZEN_SPREAD", "WARN",
                "Stop/target distance does not change with volatility: %s" % names,
                "The distance between these levels is exactly the same on every row where both "
                "are shown, while the candle size changes a lot. A stop or target meant to follow "
                "volatility (for example ATR) should move with it. A constant distance can mean "
                "a value was saved once, on one earlier candle, and reused ever since. It is fine if "
                "the script uses fixed-distance stops and targets by design (for example 200 points).",
                OrderedDict([("pairs", pairs)]))


def find_col(ch, name):
    for c in ch.cols:
        if c.strip().lower() == name.lower():
            return c
    return None


def rebuild_atr(ch, n):
    tr = [ch.H[0] - ch.L[0]]
    for i in range(1, ch.n):
        pc = ch.C[i - 1]
        tr.append(max(ch.H[i] - ch.L[i], abs(ch.H[i] - pc), abs(ch.L[i] - pc)))
    atr = [None] * ch.n
    if n < 1 or ch.n < n:
        return atr
    atr[n - 1] = sum(tr[:n]) / float(n)
    for i in range(n, ch.n):
        atr[i] = (atr[i - 1] * (n - 1) + tr[i]) / float(n)
    return atr


def check_s3(ch, opts, tick, live_row, res):
    qc = find_col(ch, "S3 quantity (entry on this bar)")
    rc = find_col(ch, "S3 risk at the stop, % of equity")
    if qc is None or rc is None:
        res.nc("S3 equity / hidden-position / frozen-ATR checks: the export has no S3 quantity and "
               "risk columns (these checks are only for the risk-sized S3 scripts)")
        return []
    n = opts.atr_len
    atr = rebuild_atr(ch, n)
    if n <= 1:
        c = max(0, n - 1)
    else:
        c = n - 1 + int(math.ceil(math.log(1e-7) / math.log((n - 1) / float(n))))
    if c >= ch.n - 2:
        res.nc("S3 checks: the export has only %d rows; ATR(%d) needs %d rows to settle"
               % (ch.n, n, c + 1))
        return []
    q, rp = ch.cols[qc], ch.cols[rc]
    E = [None] * ch.n
    for i in range(c, ch.n):
        if q[i] and rp[i] and atr[i] and q[i] > 0 and rp[i] > 0:
            E[i] = 100.0 * q[i] * opts.sl_mult * atr[i] / rp[i]
    conv = [i for i in range(c, ch.n) if E[i] is not None]
    if len(conv) < 2:
        res.nc("S3 checks: no usable quantity/risk values after the ATR warm-up")
        return []
    first, last = conv[0], conv[-1]
    imax = max(conv, key=lambda i: E[i])
    imin = min(conv, key=lambda i: E[i])
    ev = OrderedDict([
        ("atr_length", n), ("first_converged_row", c), ("first_converged_time", fmt_wall(ch.wall[c])),
        ("equity_first", E[first]), ("equity_max", E[imax]), ("equity_max_time", fmt_wall(ch.wall[imax])),
        ("equity_min", E[imin]), ("equity_min_time", fmt_wall(ch.wall[imin])),
        ("equity_last", E[last]), ("equity_last_time", fmt_wall(ch.wall[last])),
        ("change", E[last] - E[first])])
    if live_row is not None:
        before = [i for i in conv if i < live_row]
        if before and live_row > first:
            ev["live_from_row"] = live_row
            ev["change_before_live"] = E[before[-1]] - E[first]
            ev["change_after_live"] = E[last] - E[before[-1]]
            ev["hours_before_live"] = (ch.epoch[before[-1]] - ch.epoch[first]) / 3600.0
            ev["hours_after_live"] = (ch.epoch[last] - ch.epoch[before[-1]]) / 3600.0
    extra = ""
    if "change_before_live" in ev:
        extra = " Before --live-from: %s; after: %s." % (
            "%+.2f" % ev["change_before_live"], "%+.2f" % ev["change_after_live"])
    res.add("S3_EQUITY", "INFO",
            "Equity rebuilt from the S3 columns: %s -> %s (%+.2f)" % (
                fmt_num(E[first], 2), fmt_num(E[last], 2), E[last] - E[first]),
            "The strategy's equity worked out from the S3 quantity and risk columns "
            "(equity = 100 x quantity x stop multiple x ATR / risk %%, point value 1). The first %d "
            "rows are skipped because the export starts in the middle of history and ATR needs that "
            "many candles to settle. Use it to see when the backtest made or lost money.%s" % (c, extra),
            ev)

    # hidden position
    pos_cols = [x for x in (find_col(ch, "Long SL"), find_col(ch, "Short SL"),
                            find_col(ch, "Long TP"), find_col(ch, "Short TP")) if x]
    if not pos_cols:
        res.nc("S3 hidden-position check: no 'Long SL' / 'Short SL' plot columns")
    else:
        step = opts.qty_step
        tk = tick or 0.0

        def empty(i):
            return all(ch.cols[pc][i] is None for pc in pos_cols)
        marked = OrderedDict()
        prev_m = prev_i = None
        candidates = 0
        for i in range(max(c + 1, 1), ch.n):
            if not (empty(i) and empty(i - 1)) or E[i] is None or E[i - 1] is None:
                prev_m = prev_i = None
                continue
            dc = ch.C[i] - ch.C[i - 1]
            if abs(dc) < 2 * tk or dc == 0:
                continue
            candidates += 1
            p = (E[i] - E[i - 1]) / dc
            m = int(round(p / step)) if step > 0 else 0
            ok = m != 0 and abs(p - m * step) <= 0.02 * abs(m * step)
            if ok and prev_m == m and prev_i is not None and i - prev_i <= 3:
                marked[prev_i] = marked.get(prev_i, (m, None))
                marked[i] = (m, p)
            prev_m = m if ok else None
            prev_i = i
        if len(marked) >= 10:
            rows = sorted(marked)
            sizes = Counter()
            for i in rows:
                sizes[marked[i][0]] += 1
            size_list = [OrderedDict([("size", round(abs(m) * step, 10)), ("side", "long" if m > 0 else "short"),
                                      ("rows", k)]) for m, k in sizes.most_common(EX_LIMIT)]
            exs = []
            for i in rows[:EX_LIMIT]:
                exs.append(OrderedDict([
                    ("row", i), ("time", fmt_wall(ch.wall[i])),
                    ("close_change", ch.C[i] - ch.C[i - 1]),
                    ("equity_change", E[i] - E[i - 1]),
                    ("implied_size", round(marked[i][0] * step, 10))]))
            hist_rows = [i for i in rows if live_row is None or i < live_row]
            ev = OrderedDict([("rows_with_hidden_position", len(rows)),
                              ("rows_checked", candidates),
                              ("first_time", fmt_wall(ch.wall[rows[0]])),
                              ("last_time", fmt_wall(ch.wall[rows[-1]])),
                              ("implied_sizes", size_list), ("examples", exs),
                              ("plot_columns_checked", pos_cols), ("qty_step", step)])
            if live_row is not None:
                ev["rows_before_live"] = len(hist_rows)
                ev["rows_after_live"] = len(rows) - len(hist_rows)
            sz = ", ".join("%s %s" % (s["side"], fmt_num(s["size"])) for s in size_list[:3])
            res.add("S3_HIDDEN_POSITION", "FAIL",
                    "A position is open on %d candles while no stop or target is shown" % len(rows),
                    "Equity rebuilt from the S3 columns moves exactly like a held position (size %s) "
                    "on candles where the Long/Short SL and TP plots are empty. The data shows signs "
                    "that the strategy holds trades with no active stop. This is typical when the "
                    "stop's value was saved only during an in-candle run that TradingView later threw "
                    "away (on history, variables set during in-candle runs are rolled back at the "
                    "candle's close). If so, live the position would have no protection, and the "
                    "backtest result is most likely not reachable. This is worked out from the "
                    "exported numbers, not seen directly: check a few of the example candles on the "
                    "chart. Set the stop on the candle's close in the script, and use only 'On bar "
                    "close' in Properties." % sz, ev)

    # frozen ATR
    pairs = []
    for a, b in (("Long SL", "Long TP"), ("Short SL", "Short TP")):
        ca, cb = find_col(ch, a), find_col(ch, b)
        if not ca or not cb:
            continue
        rows = [i for i in range(ch.n) if ch.cols[ca][i] is not None and ch.cols[cb][i] is not None]
        if not rows:
            continue
        w = [abs(ch.cols[cb][i] - ch.cols[ca][i]) for i in rows]
        brackets = set((round(ch.cols[ca][i], 8), round(ch.cols[cb][i], 8)) for i in rows)
        tol = (tick / 2.0) if tick else 1e-6 * max(w)
        if len(brackets) >= 3 and max(w) - min(w) <= tol:
            pairs.append((a, b, rows, sum(w) / len(w), len(brackets)))
    if pairs:
        mult = opts.sl_mult + opts.tp_mult
        out = []
        frozen_rows = []
        for a, b, rows, wv, nb in pairs:
            target = wv / mult if mult else None
            matches = [i for i in range(c, ch.n)
                       if target and atr[i] is not None and abs(atr[i] - target) < 1e-6 * atr[i]]
            arows = [atr[i] for i in rows if atr[i] is not None and i >= c]
            d = OrderedDict([("columns", [a, b]), ("width", wv), ("brackets", nb), ("rows", len(rows)),
                             ("implied_atr", target),
                             ("atr_on_bracket_rows_min", min(arows) if arows else None),
                             ("atr_on_bracket_rows_max", max(arows) if arows else None),
                             ("matching_rows", [OrderedDict([("row", i), ("time", fmt_wall(ch.wall[i])),
                                                             ("atr", atr[i])]) for i in matches[:5]])])
            out.append(d)
            frozen_rows += matches
        if frozen_rows:
            fr = frozen_rows[0]
            title = ("Stops and targets use one frozen ATR from %s (ATR %s; stop-to-target width %s "
                     "on every bracket)" % (fmt_wall(ch.wall[fr]), fmt_num(atr[fr], 4),
                                            fmt_num(out[0]["width"])))
        else:
            title = ("Stops and targets keep one fixed width (%s) while ATR changes"
                     % fmt_num(out[0]["width"]))
        res.add("S3_FROZEN_ATR", "WARN", title,
                "Every stop/target bracket has the same width = (stop multiple + target multiple) x "
                "one ATR value%s, while the ATR on the candles with brackets moved between %s and %s. "
                "The stop distance was most likely saved once and reused, so it does not follow "
                "volatility. Check how the script stores the entry ATR (a 'var' set during an "
                "in-candle run, or never reset). Fine only if the script uses a fixed stop distance "
                "by design."
                % (" - the ATR of the candle at %s" % fmt_wall(ch.wall[frozen_rows[0]]) if frozen_rows else "",
                   fmt_num(out[0]["atr_on_bracket_rows_min"], 4), fmt_num(out[0]["atr_on_bracket_rows_max"], 4)),
                OrderedDict([("sl_mult", opts.sl_mult), ("tp_mult", opts.tp_mult), ("pairs", out)]))
    return [(a, b) for a, b, _r, _w, _n in pairs]


# --------------------------------------------------------------------------
# two exports
# --------------------------------------------------------------------------
def _same(a, b):
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if a == b:
        return True
    return abs(a - b) <= 1e-9 * max(abs(a), abs(b))


def check_repaint(ch, ch2, classes, res, live_row=None, guard=None):
    base = OrderedDict([("first_export", ch.path), ("second_export", ch2.path),
                        ("first_export_start", fmt_wall(ch.wall[0])),
                        ("second_export_start", fmt_wall(ch2.wall[0])),
                        ("first_export_interval", human_interval(ch.interval)),
                        ("second_export_interval", human_interval(ch2.interval))])
    how_to = ("Export the same chart (same symbol, timeframe and settings) twice: once while it is "
              "running live, and again after reloading the page.")
    if abs(ch.interval - ch2.interval) > 1e-6:
        res.add("REPAINT_COMPARE", "INFO",
                "The two exports were not compared: different timeframes (%s and %s)"
                % (human_interval(ch.interval), human_interval(ch2.interval)),
                "The two chart exports have different candle sizes, so they are not the same chart and "
                "their values cannot be compared. " + how_to, base)
        res.nc("Repaint test (two exports): the two exports have different timeframes (%s and %s)"
               % (human_interval(ch.interval), human_interval(ch2.interval)))
        return
    A = {ch.epoch[i]: i for i in range(ch.n - 1)}
    B = {ch2.epoch[i]: i for i in range(ch2.n - 1)}
    common = sorted(set(A) & set(B))
    ev = OrderedDict(base)
    ev["overlapping_rows"] = len(common)
    if not common:
        res.add("REPAINT_COMPARE", "INFO", "The two exports have no candles in common",
                "The two chart exports do not overlap in time (after leaving out the last, "
                "unfinished candle of each), so nothing could be compared. " + how_to, ev)
        return
    # the same chart has the same candles: if prices differ on many rows, the
    # exports are from different symbols, exchanges or data settings
    ohlc_diff = [t for t in common
                 if not all(_same(x[A[t]], y[B[t]]) for x, y in ((ch.O, ch2.O), (ch.H, ch2.H),
                                                                 (ch.L, ch2.L), (ch.C, ch2.C)))]
    if len(ohlc_diff) > 0.05 * len(common):
        ev["rows_with_different_prices"] = len(ohlc_diff)
        ev["examples"] = [OrderedDict([("time", fmt_wall(ch.wall[A[t]])),
                                       ("close_first", ch.C[A[t]]), ("close_second", ch2.C[B[t]])])
                          for t in ohlc_diff[:5]]
        res.add("REPAINT_COMPARE", "WARN",
                "The two exports do not look like the same chart: prices differ on %d of %d shared candles"
                % (len(ohlc_diff), len(common)),
                "The candle prices themselves differ between the two exports, so they most likely come "
                "from different symbols, exchanges or chart settings (for example extended hours or "
                "back-adjustment). Their plot values were not compared. " + how_to, ev)
        return
    cols = [("open", ch.O, ch2.O, "ohlc"), ("high", ch.H, ch2.H, "ohlc"),
            ("low", ch.L, ch2.L, "ohlc"), ("close", ch.C, ch2.C, "ohlc")]
    only_a = []
    by_design = []
    for name in ch.cols:
        if guard is not None and name in (guard.col("live"), guard.col("runs")):
            # 0 after a reload and 1 run per candle: these differ by design
            by_design.append(name)
            continue
        if name in ch2.cols:
            cols.append((name, ch.cols[name], ch2.cols[name], classes.get(name, "other")))
        else:
            only_a.append(name)
    only_b = [n for n in ch2.cols if n not in ch.cols and n not in by_design]
    per_col = Counter()
    rows_diff = set()
    rows_serious = set()
    examples = []
    kinds_diff = set()
    for t in common:
        i, j = A[t], B[t]
        for name, va, vb, kind in cols:
            if kind == "counter":   # compare the step, not the running total
                if i == 0 or j == 0:
                    continue
                a = None if va[i] is None or va[i - 1] is None else va[i] - va[i - 1]
                b = None if vb[j] is None or vb[j - 1] is None else vb[j] - vb[j - 1]
                if ch.epoch[i - 1] != ch2.epoch[j - 1]:
                    continue
            else:
                a, b = va[i], vb[j]
            if not _same(a, b):
                per_col[name] += 1
                rows_diff.add(t)
                kinds_diff.add(kind)
                if kind in ("binary", "counter", "price_level", "guard"):
                    rows_serious.add(t)
                if per_col[name] <= 3:
                    examples.append(OrderedDict([("time", fmt_wall(ch.wall[i])), ("row_first_export", i),
                                                 ("column", name), ("before", va[i] if kind != "counter" else a),
                                                 ("after", vb[j] if kind != "counter" else b)]))
    ev["columns_compared"] = len(cols)
    if by_design:
        ev["columns_not_compared_by_design"] = by_design
    if only_a:
        ev["columns_only_in_first"] = only_a[:20]
    if only_b:
        ev["columns_only_in_second"] = only_b[:20]
    same_start = ch.epoch[0] == ch2.epoch[0]
    caveat = ""
    if not same_start:
        caveat = (" Note: the two exports start at different times (%s and %s). Values that depend on "
                  "all the history before them (positions, equity, running counts, 'var' states, long "
                  "averages) can then differ for that reason alone."
                  % (fmt_wall(ch.wall[0]), fmt_wall(ch2.wall[0])))
    if not rows_diff:
        res.add("REPAINT_COMPARE", "INFO",
                "History and live values match on %d overlapping candles" % len(common),
                "Every column present in both exports has the same values on the candles they "
                "share (the last, unfinished candle of each was left out). No repainting was seen "
                "in this period." + caveat, ev)
        return
    srows = sorted(rows_diff)
    ev["rows_with_differences"] = len(srows)
    ev["first_difference_time"] = fmt_wall(ch.wall[A[srows[0]]])
    ev["last_difference_time"] = fmt_wall(ch.wall[A[srows[-1]]])
    ev["differences_per_column"] = OrderedDict(per_col.most_common(15))
    examples.sort(key=lambda d: (d["row_first_export"], d["column"]))
    ev["examples"] = examples[:EX_LIMIT]
    serious = bool(rows_serious)
    # Which candles differ: those that were history in both exports, or those
    # that were live when the first export was taken?
    clean_tail = live_diff = None
    if live_row is not None:
        hist = [t for t in common if A[t] < live_row]
        live = [t for t in common if A[t] >= live_row]
        ntail = max(MIN_SIDE, int(math.ceil(0.25 * len(hist))))
        tail = hist[-ntail:] if len(hist) >= MIN_SIDE else []
        live_diff = sum(1 for t in live if t in rows_serious)
        clean_tail = bool(tail) and not any(t in rows_serious for t in tail)
        ev["rows_history_in_both"] = len(hist)
        ev["rows_live_in_first_export"] = len(live)
        ev["differences_on_history_rows"] = sum(1 for t in hist if t in rows_serious)
        ev["differences_on_live_rows"] = live_diff
        ev["history_rows_just_before_live_checked"] = len(tail)
        ev["history_rows_just_before_live_match"] = clean_tail
    why = ""
    if not serious:
        sev = "WARN"
        why = ("Only price or 'other' columns differ, so this may be a data difference rather than "
               "a strategy problem. ")
    elif same_start:
        sev = "FAIL"
    elif live_row is not None and live_diff and clean_tail:
        sev = "FAIL"
        why = ("The two exports start at different times, but the %d candles that were history in both "
               "exports just before the live time match, while candles that were live in the first "
               "export differ: the different start does not explain this. " % ev["history_rows_just_before_live_checked"])
        caveat = ""
    else:
        sev = "WARN"
        if live_row is None:
            why = ("The two exports start at different times, so the differences may come from the "
                   "different start rather than from repainting. Pass --live-from (when the chart of the "
                   "first export was loaded) so the tool can tell candles that were live from candles that "
                   "were history in both exports. ")
        else:
            why = ("The two exports start at different times and values also differ on candles that were "
                   "history in both exports just before the live time, so the differences may come from "
                   "the different start rather than from repainting. ")
        caveat = ""
    res.add("REPAINT_COMPARE", sev,
            "Values changed after reloading: %d of %d overlapping candles differ" % (len(srows), len(common)),
            "Values the strategy showed while running live (first export) were recalculated "
            "differently from history (second export). If that is repainting, the backtest is not what "
            "live trading does: on history the script saw something it could not see live, or the other "
            "way round. %sCheck that both exports are from the same symbol, timeframe and settings. How "
            "to repeat the test: keep the chart running live for some hours, export the chart data, "
            "reload the page, export again, and pass the two files with --chart and --chart-after "
            "(and --live-from).%s" % (why, caveat), ev)


# --------------------------------------------------------------------------
# trades
# --------------------------------------------------------------------------
def classify_fill(ch, k, p, tol):
    if k is None:
        return "no_candle"
    if p is None:
        return "no_price"
    O, H, L, C = ch.O[k], ch.H[k], ch.L[k], ch.C[k]
    if abs(p - O) <= tol:
        return "at_open"
    if abs(p - C) <= tol:
        # a candle that closes at its own high or low: an entry at the close
        # (process_orders_on_close) is not an "extreme" fill
        return "at_close"
    dh, dl = abs(p - H), abs(p - L)
    if min(dh, dl) <= tol:
        return "at_high" if dh <= dl else "at_low"
    if L - tol <= p <= H + tol:
        return "mid"
    return "outside"


def _is_fav_entry(t):
    return ((t["side"] == "long" and t["entry_cls"] == "at_low")
            or (t["side"] == "short" and t["entry_cls"] == "at_high"))


def _constant_offset(ch, ents, tick, n_ent, skip_close=False):
    """Entries that all sit the same whole number of ticks from the candle's
    best price (long above the low, short below the high): fills at the extreme
    shifted by a fixed slippage. Returns (ticks, trades, considered) or None.
    skip_close: entries at the close are by design (process_orders_on_close)."""
    if not tick or tick <= 0:
        return None
    kinds = ("mid",) if skip_close else ("mid", "at_close")
    cons = [t for t in ents if t["entry_cls"] in kinds and t["side"] in ("long", "short")]
    dist = Counter()
    members = {}
    for t in cons:
        k = t["entry_k"]
        p = t["entry"]["price"]
        d = (p - ch.L[k]) / tick if t["side"] == "long" else (ch.H[k] - p) / tick
        r = int(round(d))
        if r < 1 or r > 10 or abs(d - r) > 0.02:
            continue
        dist[r] += 1
        members.setdefault(r, []).append(t)
    if not dist:
        return None
    d, c = dist.most_common(1)[0]
    if c < 10 or c < 0.2 * n_ent or c < 0.5 * len(cons):
        return None
    rng = median([(ch.H[t["entry_k"]] - ch.L[t["entry_k"]]) / tick for t in members[d]])
    if rng is None or rng < 4 * d:
        return None
    return d, members[d], len(cons)


def check_trades(trades, info, ch, opts, tick, res):
    closed = [t for t in trades if not t["open"]]
    longs = sum(1 for t in trades if t["side"] == "long")
    shorts = sum(1 for t in trades if t["side"] == "short")
    profits = [t["profit"] for t in closed if t["profit"] is not None]
    net = sum(profits) if profits else None
    times = [f["time"].replace(tzinfo=None) for t in trades for f in (t["entry"], t["exit"])
             if f and f["time"]]
    ev = OrderedDict([("trades", len(trades)), ("closed", len(closed)), ("open", len(trades) - len(closed)),
                      ("longs", longs), ("shorts", shorts), ("net_profit", net),
                      ("gross_profit", sum(p for p in profits if p > 0) if profits else None),
                      ("gross_loss", sum(p for p in profits if p < 0) if profits else None),
                      ("first_time", fmt_wall(min(times)) if times else None),
                      ("last_time", fmt_wall(max(times)) if times else None),
                      ("columns_used", info["columns"])])
    if info.get("sheet"):
        ev["sheet"] = info["sheet"]
    if info.get("decimal_comma"):
        ev["number_format"] = "semicolon-separated with decimal commas"
    if ch is None:
        res.add("TRADES_SUMMARY", "INFO",
                "List of trades: %d trades (%d long, %d short), net profit %s"
                % (len(trades), longs, shorts, fmt_num(net, 2)),
                "Basic facts about the Strategy Tester export. Net profit counts closed trades only.", ev)
        res.nc("Fill price checks (exact high/low fills, mid-candle fills, fills outside the candle): "
               "they need the chart export (--chart) for the candle prices; same-candle trades were "
               "found from equal entry and exit times only")
        for t in trades:
            for role in ("entry", "exit"):
                t[role + "_cls"] = None
                t[role + "_k"] = None
        _same_candle_and_profit(trades, closed, None, res, info, False)
        return
    tol = (opts.slip_ticks + 0.5) * tick
    span_lo = ch.wall_sorted[0]
    span_hi = ch.wall_sorted[-1] + _dt.timedelta(seconds=ch.interval)
    ambiguous = 0
    for t in trades:
        for role in ("entry", "exit"):
            f = t[role]
            t[role + "_cls"] = None
            t[role + "_k"] = None
            if f is None or (role == "exit" and t["open"]):
                continue
            tm = f["time"]
            if tm is None:
                continue
            tn = tm.replace(tzinfo=None) if tm.tzinfo is not None else tm
            if tn < span_lo:
                # the trade list usually covers more history than the chart export
                t[role + "_cls"] = "not_covered"
                continue
            if tn >= span_hi:
                # after the last exported candle: the exports do not match
                t[role + "_cls"] = "no_candle"
                continue
            cands = candles_of(ch, tm)
            k = cands[-1] if cands else None
            if len(cands) > 1:
                # the repeated hour after a clock change: keep the candle whose
                # range holds the price; if both or neither do, do not guess
                p = f["price"]
                fits = [c for c in cands if p is not None and ch.L[c] - tol <= p <= ch.H[c] + tol]
                if len(fits) != 1:
                    t[role + "_cls"] = "ambiguous_time"
                    ambiguous += 1
                    continue
                k = fits[0]
            t[role + "_k"] = k
            t[role + "_cls"] = classify_fill(ch, k, f["price"], tol)
    not_cov = sum(1 for t in trades for r in ("entry", "exit") if t.get(r + "_cls") == "not_covered")
    ev["fills_outside_chart_period"] = not_cov
    ev["price_tolerance"] = tol
    if ambiguous:
        ev["fills_in_repeated_hour_not_checked"] = ambiguous
    res.add("TRADES_SUMMARY", "INFO",
            "List of trades: %d trades (%d long, %d short), net profit %s"
            % (len(trades), longs, shorts, fmt_num(net, 2)),
            "Basic facts about the Strategy Tester export. Net profit counts closed trades only. "
            "Fill prices are compared with the candle they fall in, allowing %s price units "
            "(slippage %s ticks + half a tick). If the strategy's Properties set a slippage, pass "
            "the same number of ticks with --slip-ticks." % (fmt_num(tol), fmt_num(opts.slip_ticks)), ev)
    if not_cov:
        res.nc("%d fills are older than the first candle of the chart export and were not compared "
               "with candles (export the chart with more history to cover them)" % not_cov)
    if ambiguous:
        res.nc("%d fills fall in the hour that repeats when the clocks go back and match two candles; "
               "they were not compared with candles" % ambiguous)

    fav_ok, checked = _fill_checks(trades, ch, opts, tick, res, "trades export")
    if not_cov and checked == 0:
        res.add("FILLS_OUTSIDE_RANGE", "WARN",
                "None of the %d fills fall inside the chart export's time span" % not_cov,
                "Every trade is older than the first candle of the chart export, so no fill could be "
                "compared with its candle. Export the chart with more history loaded (scroll back "
                "before exporting), and check that both exports come from the same chart and time zone.",
                OrderedDict([("fills_before_chart_start", not_cov),
                             ("chart_first_time", fmt_wall(span_lo))]))
    _same_candle_and_profit(trades, closed, ch, res, info, fav_ok)


def _fill_checks(trades, ch, opts, tick, res, source, close_by_design=False):
    """FILLS_OUTSIDE_RANGE, FILLS_AT_EXTREMES and FILLS_MID_CANDLE for fills that
    were already matched to their candle (entry_k/entry_cls, exit_k/exit_cls).
    source is "trades export" (the Strategy Tester list) or "guard rows" (the
    strategy's own Guard entry/exit price rows). With close_by_design the
    strategy fills at the signal close (process_orders_on_close), so an entry
    at the close is expected and not a mid-candle fill.
    Returns (FILLS_AT_EXTREMES was a FAIL, number of fills checked)."""
    from_guard = source == "guard rows"
    # outside range
    bad = []
    for t in trades:
        for role in ("entry", "exit"):
            if t.get(role + "_cls") in ("outside", "no_candle"):
                f = t[role]
                k = t[role + "_k"]
                bad.append(OrderedDict([("trade", t["num"]), ("fill", role), ("time", fmt_wall(f["time"])),
                                        ("price", f["price"]), ("class", t[role + "_cls"]),
                                        ("candle_low", ch.L[k] if k is not None else None),
                                        ("candle_high", ch.H[k] if k is not None else None)]))
    checked = sum(1 for t in trades for r in ("entry", "exit")
                  if t.get(r + "_cls") not in (None, "not_covered", "no_price", "ambiguous_time"))
    if bad:
        if from_guard:
            detail = ("Some entry or exit prices in the Guard rows are not inside the high-low range of "
                      "their own candle. The price and the candle come from the same export, so this is "
                      "not a mismatch of two files: the strategy filled at a price the candle never traded "
                      "(a simulated in-candle price, a price carried over from another candle, or a plot "
                      "error). Check the example candles on the chart before trusting the other fill checks.")
        else:
            detail = ("Some trade prices are not inside the high-low range of the candle at that time, or "
                      "no candle exists at that time. Usually the chart export and the trades export come "
                      "from different charts (symbol, timeframe, or time zone). Check that both exports are "
                      "from the same chart, with the same time zone, before trusting the other fill checks.")
        res.add("FILLS_OUTSIDE_RANGE", "WARN",
                "%d of %d fills are outside their candle's price range or have no candle" % (len(bad), checked),
                detail,
                OrderedDict([("source", source), ("fills_checked", checked), ("bad_fills", len(bad)),
                             ("outside_range", sum(1 for b in bad if b["class"] == "outside")),
                             ("no_candle", sum(1 for b in bad if b["class"] == "no_candle")),
                             ("examples", bad[:EX_LIMIT])]))

    ok_cls = ("at_open", "at_high", "at_low", "at_close", "mid")
    ents = [t for t in trades if t.get("entry_cls") in ok_cls]
    n_ent = len(ents)
    ext = [t for t in ents if t["entry_cls"] in ("at_high", "at_low")]
    fav = [t for t in ext if _is_fav_entry(t)]
    unknown_side = [t for t in ext if t["side"] not in ("long", "short")]
    exits = [t for t in trades if t.get("exit_cls") in ok_cls]
    fav_exit = [t for t in exits if (t["side"] == "long" and t["exit_cls"] == "at_high")
                or (t["side"] == "short" and t["exit_cls"] == "at_low")]
    cls_count = Counter(t["entry_cls"] for t in ents)
    fav_ok = bool(n_ent and len(fav) >= 10 and len(fav) >= 0.2 * n_ent)
    ext_ok = bool(n_ent and len(ext) >= 10 and len(ext) >= 0.2 * n_ent)
    offset = _constant_offset(ch, ents, tick, n_ent, close_by_design) if n_ent else None
    if fav_ok or ext_ok or offset:
        show = fav if fav_ok else ext if ext_ok else offset[1]
        exs = []
        for t in show[:EX_LIMIT]:
            k = t["entry_k"]
            exs.append(OrderedDict([("trade", t["num"]), ("side", t["side"]),
                                    ("time", fmt_wall(t["entry"]["time"])), ("price", t["entry"]["price"]),
                                    ("candle_open", ch.O[k]), ("candle_high", ch.H[k]),
                                    ("candle_low", ch.L[k]), ("at", t["entry_cls"])]))
        evd = OrderedDict([("source", source), ("entries_checked", n_ent), ("entries_at_extreme", len(ext)),
                           ("favourable_side", len(fav)),
                           ("unfavourable_side", len(ext) - len(fav) - len(unknown_side)),
                           ("entry_classes", OrderedDict(cls_count.most_common())),
                           ("exits_checked", len(exits)),
                           ("exits_at_favourable_extreme", len(fav_exit)),
                           ("exits_at_favourable_extreme_share",
                            len(fav_exit) / float(len(exits)) if exits else None)])
        if unknown_side:
            evd["entries_at_extreme_with_unknown_side"] = len(unknown_side)
        if close_by_design:
            evd["entries_at_close_by_design"] = cls_count["at_close"]
        if offset:
            evd["entries_at_constant_offset"] = OrderedDict([
                ("ticks_from_best_price", offset[0]), ("entries", len(offset[1])),
                ("entries_inside_candle", offset[2]),
                ("suggested_option", "--slip-ticks %d" % offset[0])])
        evd["examples"] = exs
        if fav_ok:
            res.add("FILLS_AT_EXTREMES", "FAIL",
                    "%d of %d entries (%s) filled at the candle's best price: longs at the exact low, "
                    "shorts at the exact high" % (len(fav), n_ent, fmt_pct(len(fav) / float(n_ent))),
                    "A strategy that decides at the candle close fills its market orders at the next "
                    "candle's open. Buying the exact low or selling the exact high of a candle happens "
                    "when the script runs on the in-candle prices TradingView assumes on history "
                    "(Properties: 'On order fill' / 'After order is filled', 'On history bar tick'). "
                    "Live you cannot buy the exact low or sell the exact high. (A limit order resting at "
                    "that price can fill there, but live a touch does not always fill.) Treat this "
                    "backtest as most likely not reachable; re-test with only 'On bar close'.", evd)
        elif ext_ok:
            side_note = ""
            if unknown_side:
                side_note = (" For %d of them the side of the trade is unknown (the position was closed "
                             "again inside the same candle), so they could not be told favourable from "
                             "unfavourable." % len(unknown_side))
            res.add("FILLS_AT_EXTREMES", "WARN",
                    "%d of %d entries (%s) filled at the candle's exact high or low, but only %d at the "
                    "best price (long at the low, short at the high)"
                    % (len(ext), n_ent, fmt_pct(len(ext) / float(n_ent)), len(fav)),
                    "These entries are at the very top or bottom of their candle, mostly on the side "
                    "that hurts the trade (a long bought at the high, a short sold at the low). That is "
                    "not a profit cheat. It does show orders filling exactly where the price turned: "
                    "stop orders that trigger on a new high or low fill there, and so does a script that "
                    "runs on TradingView's assumed in-candle prices on history (Properties 'On order "
                    "fill' / 'On history bar tick'). Check how the strategy enters; live, such fills "
                    "usually come with slippage." + side_note, evd)
        else:
            d = offset[0]
            res.add("FILLS_AT_EXTREMES", "WARN",
                    "%d of %d entries sit exactly %d ticks from the candle's best price (long above the "
                    "low, short below the high)" % (len(offset[1]), n_ent, d),
                    "So many entries at the same small distance from the candle's low (longs) or high "
                    "(shorts) is what fills at the exact low or high look like after %d ticks of "
                    "slippage (Properties > Slippage). Fills at the exact best price of a candle happen "
                    "on TradingView's assumed in-candle prices, not live. If the strategy's Properties "
                    "use %d ticks of slippage, run the check again with --slip-ticks %d: these entries "
                    "are then counted as fills at the extreme." % (d, d, d), evd)
    midl = [t for t in ents if t["entry_cls"] == "mid"
            or (t["entry_cls"] == "at_close" and not close_by_design)]
    if n_ent and len(midl) >= 10 and len(midl) >= 0.2 * n_ent:
        exs = [OrderedDict([("trade", t["num"]), ("time", fmt_wall(t["entry"]["time"])),
                            ("price", t["entry"]["price"]), ("at", t["entry_cls"])]) for t in midl[:EX_LIMIT]]
        evd = OrderedDict([("source", source), ("entries_checked", n_ent),
                           ("entries_mid_candle", cls_count["mid"]),
                           ("entries_at_close", cls_count["at_close"]), ("examples", exs)])
        detail = ("These entries are neither at the candle's open nor at its high or low. Stop and limit "
                  "entry orders normally fill at their order price inside the candle, so that alone is "
                  "fine. Otherwise the script acts inside candles (in-candle calculation, or Bar "
                  "Magnifier). Entries exactly at the close usually mean process_orders_on_close: the "
                  "order fills at the close of the very candle that made the signal, which live always "
                  "comes with a delay. Live fills can differ.")
        if close_by_design:
            evd["entries_at_close_note"] = ("expected: this strategy fills at the signal close by design "
                                            "(process_orders_on_close), so entries at the close were not "
                                            "counted as mid-candle fills")
            detail = ("These entries are neither at the candle's open, nor at its close, nor at its high "
                      "or low. This strategy fills at the signal close by design (process_orders_on_close), "
                      "so the %d entries at the close are expected and not counted here. Stop and limit "
                      "entry orders normally fill at their order price inside the candle, so that alone is "
                      "fine. Otherwise the script acts inside candles (in-candle calculation, or Bar "
                      "Magnifier). Live fills can differ." % cls_count["at_close"])
        res.add("FILLS_MID_CANDLE", "WARN",
                "%d of %d entries (%s) filled inside the candle, not at its open"
                % (len(midl), n_ent, fmt_pct(len(midl) / float(n_ent))),
                detail, evd)
    return fav_ok, checked


def _same_candle_and_profit(trades, closed, ch, res, info, fav_reported):
    ok_cls = ("at_open", "at_high", "at_low", "at_close", "mid")
    if ch is not None:
        both = [t for t in closed if t.get("entry_k") is not None and t.get("exit_k") is not None
                and t.get("entry_cls") in ok_cls and t.get("exit_cls") in ok_cls]
        same_ids = set(id(t) for t in both if t["entry_k"] == t["exit_k"])
        method = "entry and exit fall in the same candle of the chart export"
    else:
        both = [t for t in closed if t["entry"] is not None and t["exit"] is not None
                and t["entry"]["time"] is not None and t["exit"]["time"] is not None]
        same_ids = set(id(t) for t in both if t["entry"]["time"] == t["exit"]["time"])
        method = "entry and exit have the same time (no chart export given)"
    same = [t for t in both if id(t) in same_ids]
    same_reported = bool(both and len(same) >= 10 and len(same) >= 0.2 * len(both))
    if same_reported:
        exs = [OrderedDict([("trade", t["num"]), ("time", fmt_wall(t["entry"]["time"])),
                            ("entry", t["entry"]["price"]), ("exit", t["exit"]["price"]),
                            ("profit", t["profit"])]) for t in same[:EX_LIMIT]]
        res.add("SAME_CANDLE_ROUND_TRIPS", "WARN",
                "%d of %d trades (%s) opened and closed inside the same candle"
                % (len(same), len(both), fmt_pct(len(same) / float(len(both)))),
                "When a trade opens and closes inside one candle, its result depends on the order in "
                "which TradingView assumes prices moved inside that candle (it only knows open, high, "
                "low, close). Turn on Bar Magnifier / the finest 'Bar detalization' in Properties and "
                "compare.",
                OrderedDict([("source", "trades export"), ("method", method), ("trades_checked", len(both)),
                             ("same_candle", len(same)), ("examples", exs)]))
    # profit share. Entries at the candle's best price (long at the low, short at
    # the high) are not reachable live -> FAIL, but only when they are common
    # (FILLS_AT_EXTREMES is a FAIL): one limit order that filled at the low is
    # normal. Same-candle trades are reachable (an order filled at the open and
    # its stop or target hit in that candle is normal for a bar-close strategy)
    # but their result depends on the assumed price path -> WARN, and only when
    # they are common (SAME_CANDLE_ROUND_TRIPS reported).
    withp = [t for t in closed if t["profit"] is not None]
    if not withp:
        if not closed:
            res.nc("Profit share of suspect fills: the trades export has no closed trades")
        elif not info.get("profit_column"):
            res.nc("Profit share of suspect fills: the trades export has no profit column")
        else:
            res.nc("Profit share of suspect fills: the profit column could not be read%s"
                   % (" (e.g. %r)" % info["profit_example"] if info.get("profit_example") is not None else ""))
        return
    hard = [t for t in withp if fav_reported and t.get("entry_cls") in ("at_high", "at_low")
            and _is_fav_entry(t)]
    hard_ids = set(id(t) for t in hard)
    soft = [t for t in withp if same_reported and id(t) in same_ids and id(t) not in hard_ids]
    gross = sum(t["profit"] for t in withp if t["profit"] > 0)
    netv = sum(t["profit"] for t in withp)

    def share_test(group):
        sgross = sum(t["profit"] for t in group if t["profit"] > 0)
        net_wo = netv - sum(t["profit"] for t in group)
        share = sgross / gross if gross > 0 else None
        hit = bool(group) and ((gross > 0 and sgross >= 0.5 * gross) or (netv > 0 and net_wo <= 0))
        return hit, sgross, net_wo, share

    hit, sgross, net_wo, share = share_test(hard)
    sev, susp = ("FAIL", hard) if hit else (None, None)
    if sev is None:
        hit, sgross, net_wo, share = share_test(hard + soft)
        if hit:
            sev, susp = "WARN", hard + soft
    if sev is None:
        return
    n_ext = sum(1 for t in susp if id(t) in hard_ids)
    n_same = sum(1 for t in susp if id(t) in same_ids)
    ev = OrderedDict([("suspect_trades", len(susp)),
                      ("suspect_entries_at_best_price", n_ext),
                      ("suspect_same_candle", n_same),
                      ("trades_with_profit", len(withp)),
                      ("gross_profit", gross), ("gross_profit_suspect", sgross),
                      ("share_of_gross_profit", share), ("net_profit", netv),
                      ("net_profit_without_suspect", net_wo)])
    outcome = "a loss or zero" if net_wo <= 0 else "much smaller"
    if sev == "FAIL":
        res.add("PROFIT_FROM_SUSPECT_FILLS", "FAIL",
                "Entries at the candle's best price make %s of the gross profit; net profit %s, without "
                "them %s" % (fmt_pct(share), fmt_num(netv, 2), fmt_num(net_wo, 2)),
                "Trades that bought a candle's exact low or sold its exact high carry most of this "
                "backtest's profit. Those fills are most likely not reachable live, so neither is the "
                "profit shown. Without them the result is %s." % outcome, ev)
    else:
        what = ("Entries at the candle's best price and same-candle trades" if n_ext
                else "Same-candle trades")
        res.add("PROFIT_FROM_SUSPECT_FILLS", "WARN",
                "%s make %s of the gross profit; net profit %s, without them %s"
                % (what, fmt_pct(share), fmt_num(netv, 2), fmt_num(net_wo, 2)),
                "Trades that opened and closed inside one candle carry most of this backtest's profit. "
                "Their result depends on the order in which TradingView assumes prices moved inside "
                "the candle (it only knows open, high, low, close), so live results can be quite "
                "different. Without them the result is %s. Re-test with Bar Magnifier / the finest "
                "'Bar detalization' before trusting this profit." % outcome, ev)


# --------------------------------------------------------------------------
# Guard rows: the Data Window rows of the strategies' live-safe guard (Update 2)
# --------------------------------------------------------------------------
GUARD_LIVE_TITLE = "Guard: calculated live (1 = yes)"
GUARD_RUNS_TITLE = "Guard: calculations of this candle"
GUARD_ENTRY_TITLE = "Guard: entry price of the last trade opened this candle"
GUARD_EXIT_TITLE = "Guard: exit price of the last trade closed this candle"
GUARD_POSITION_TITLE = "Guard: position size"
GUARD_EQUITY_TITLE = "Guard: equity"
GUARD_RERUN_BY_DESIGN = "recalculates after fills by design"    # suffix of the runs title
GUARD_CLOSE_BY_DESIGN = "fills at the signal close by design"   # suffix of the entry title
GUARD_TITLES = OrderedDict([
    ("live", GUARD_LIVE_TITLE), ("runs", GUARD_RUNS_TITLE), ("entry", GUARD_ENTRY_TITLE),
    ("exit", GUARD_EXIT_TITLE), ("position", GUARD_POSITION_TITLE), ("equity", GUARD_EQUITY_TITLE)])
# a title's "(...)" tail (the live row's "(1 = yes)", the two by-design suffixes)
# and the " #2" a repeated title gets in the export
_GUARD_TAIL = re.compile(r"(\s*\([^()]*\))?(\s*#\d+)?$")
_STOP_TITLE = (re.compile(r"\bSL\b"), re.compile(r"stop", re.I))
_GUARD_HIDDEN_MIN = 10


class GuardRows(object):
    """Which Guard rows the export has (role -> column title) and the by-design
    flags read from the titles."""

    def __init__(self):
        self.cols = OrderedDict()
        self.close_by_design = False    # entry title: fills at the signal close by design
        self.rerun_by_design = False    # runs title: recalculates after fills by design

    def __bool__(self):
        return bool(self.cols)
    __nonzero__ = __bool__

    def col(self, role):
        return self.cols.get(role)

    def names(self):
        return list(self.cols.values())


def find_guard_rows(ch):
    """The Guard rows of a chart export, matched by their exact titles (the
    "(... by design)" suffix and a " #2" from a repeated title are allowed)."""
    g = GuardRows()
    cores = OrderedDict((role, _GUARD_TAIL.sub("", t).lower()) for role, t in GUARD_TITLES.items())
    for name in ch.cols:
        t = re.sub(r"\s+", " ", name.strip())
        tl = t.lower()
        if not tl.startswith("guard:"):
            continue
        base = _GUARD_TAIL.sub("", t).lower()
        for role, core in cores.items():
            if role not in g.cols and base == core:
                g.cols[role] = name
                if role == "runs" and GUARD_RERUN_BY_DESIGN in tl:
                    g.rerun_by_design = True
                if role == "entry" and GUARD_CLOSE_BY_DESIGN in tl:
                    g.close_by_design = True
                break
    return g


def guard_first_live_row(ch, g):
    """(first row calculated live or None, number of live rows or None)."""
    lc = g.col("live")
    if lc is None:
        return None, None
    ones = [i for i, v in enumerate(ch.cols[lc]) if v is not None and v >= 0.5]
    return (ones[0] if ones else None), len(ones)


def guard_row_sets(ch, g):
    """(history rows, live rows) among rows 0..n-2 (the last candle may be
    unfinished), by the 'calculated live' row; all history without it."""
    lc = g.col("live")
    hist, live = [], []
    for i in range(ch.n - 1):
        v = ch.cols[lc][i] if lc is not None else None
        (live if (v is not None and v >= 0.5) else hist).append(i)
    return hist, live


def check_guard_summary(ch, g, res):
    present = OrderedDict((role, g.cols[role]) for role in GUARD_TITLES if role in g.cols)
    missing = [t for role, t in GUARD_TITLES.items() if role not in g.cols]
    flags = []
    if g.close_by_design:
        flags.append(GUARD_CLOSE_BY_DESIGN)
    if g.rerun_by_design:
        flags.append(GUARD_RERUN_BY_DESIGN)
    ev = OrderedDict([("rows_present", present), ("rows_missing", missing),
                      ("fills_at_signal_close_by_design", g.close_by_design),
                      ("recalculates_after_fills_by_design", g.rerun_by_design),
                      ("by_design_flags_read_from", "the plot titles")])
    res.add("GUARD_SUMMARY", "INFO",
            "Guard rows (Update 2): %d of %d present%s"
            % (len(present), len(GUARD_TITLES), " (%s)" % "; ".join(flags) if flags else ""),
            "The strategy's live-safe guard (Update 2) writes these rows to the Data Window: whether "
            "each candle was calculated live or as history, how many times it was calculated, the entry "
            "and exit price of trades on the candle, the position size and the equity. With them this "
            "tool splits history from live without --live-from, checks fill prices without the list of "
            "trades, and sees past candles that were calculated more than once. Rows can be missing "
            "when the script is near TradingView's plot limit (GVLiveV2 has none). The by-design flags "
            "are read from the titles: 'fills at the signal close by design' means "
            "process_orders_on_close (an entry at the close is expected, not a mid-candle fill); "
            "'recalculates after fills by design' means calc_on_order_fills (a past candle with a fill "
            "may be calculated twice).%s"
            % ("" if flags else " Neither by-design flag is set for this strategy."), ev)


def check_guard_live_split(ch, g, first, count, user_row, user_label, live_given, res):
    """GUARD_LIVE_SPLIT (INFO): what the 'calculated live' row says and how it
    was used next to --live-from (user_row is the usable --live-from row)."""
    lc = g.col("live")
    ev = OrderedDict([("column", lc), ("rows", ch.n), ("live_rows", count)])
    if first is None:
        ev["history_rows"] = ch.n
        if user_row is not None:
            used = " The --live-from time you gave was used for the split."
        elif live_given:
            used = " The --live-from time you gave is outside the export, so nothing was split."
        else:
            used = " Nothing was split."
        res.add("GUARD_LIVE_SPLIT", "INFO",
                "Guard rows: every candle of the export was calculated as history, none live",
                "The 'Guard: calculated live' row is 0 on every candle: the chart was exported right "
                "after a load or reload, before any candle had finished live, so this export has no live "
                "part to compare with history.%s For the history-vs-live tests keep the chart running "
                "live for some hours before exporting (or give the time of the last load with "
                "--live-from)." % used, ev)
        return
    ev["first_live_row"] = first
    ev["first_live_time"] = fmt_wall(ch.wall[first])
    ev["history_rows"] = first
    later_hist = sum(1 for i in range(first, ch.n) if (ch.cols[lc][i] or 0) < 0.5)
    if later_hist:
        ev["history_rows_after_first_live"] = later_hist
    if first == 0:
        res.add("GUARD_LIVE_SPLIT", "INFO",
                "Guard rows: every candle of the export was calculated live, none as history",
                "The 'Guard: calculated live' row is 1 from the first candle on, so the export has no "
                "history part to compare with live. Export with more history loaded (scroll back before "
                "exporting).", ev)
        return
    if user_row is None:
        ev["split_used"] = GUARD_LIVE_TITLE
        res.add("GUARD_LIVE_SPLIT", "INFO",
                "Live split read from the Guard rows: history up to %s, %d live candles from row %d on"
                % (fmt_wall(ch.wall[first - 1]), count, first),
                "The strategy's 'Guard: calculated live' row says which candles TradingView calculated "
                "as history (0) and which while the chart was live (1). The first live candle is used as "
                "the split for the history-vs-live tests (behaviour change, repaint comparison, S3 and "
                "Guard checks), so --live-from is not needed for this export.%s"
                % (" %d later candles are marked history again (the chart was reloaded during the live "
                   "period); the split is the first live candle." % later_hist if later_hist else ""), ev)
        return
    apart = abs(user_row - first)
    ev["live_from_row"] = user_row
    ev["live_from_time"] = user_label
    ev["candles_apart"] = apart
    ev["split_used"] = "--live-from"
    if apart > 2:
        res.add("GUARD_LIVE_SPLIT", "INFO",
                "--live-from (%s, row %d) and the Guard rows (%s, row %d) disagree on when the chart "
                "went live: %d candles apart"
                % (user_label, user_row, fmt_wall(ch.wall[first]), first, apart),
                "The time you gave with --live-from and the strategy's own 'Guard: calculated live' row "
                "do not name the same first live candle. The --live-from split was used, as you asked. "
                "The Guard row is what TradingView itself reported while calculating "
                "(barstate.isrealtime), so if you are not sure of the load time, run again without "
                "--live-from and the Guard split is used.", ev)
    else:
        res.add("GUARD_LIVE_SPLIT", "INFO",
                "--live-from agrees with the Guard rows: first live candle %s (row %d), %d candle(s) apart"
                % (fmt_wall(ch.wall[first]), first, apart),
                "The time you gave with --live-from and the strategy's 'Guard: calculated live' row name "
                "the same first live candle (within 2 candles). The --live-from split was used.", ev)


def check_guard_calcs(ch, g, hist, live, res):
    """GUARD_MULTI_CALC (FAIL): past candles calculated more than once;
    GUARD_LIVE_TICKS (INFO): how often live candles were calculated."""
    rc = g.col("runs")
    if rc is None:
        res.nc("Calculations per candle (GUARD_MULTI_CALC): the export has no 'Guard: calculations of "
               "this candle' row")
        return
    R = ch.cols[rc]
    ec, xc, pc = g.col("entry"), g.col("exit"), g.col("position")

    def fill_on(i):
        """True/False when a fill on row i can be seen, None when it cannot."""
        if ec is not None or xc is not None:
            return ((ec is not None and ch.cols[ec][i] is not None)
                    or (xc is not None and ch.cols[xc][i] is not None))
        if pc is not None and i > 0:
            a, b = ch.cols[pc][i - 1], ch.cols[pc][i]
            return a is not None and b is not None and a != b
        return None
    vals = [(i, R[i]) for i in hist if R[i] is not None]
    multi = [(i, v) for i, v in vals if v > 1]
    allowed = []
    if g.rerun_by_design:
        flagged = []
        for i, v in multi:
            if v > 2 or fill_on(i) is False:
                flagged.append((i, v))
            else:
                allowed.append((i, v))
    else:
        flagged = multi
    histogram = Counter(int(round(v)) for _, v in vals)
    if flagged:
        mx = int(round(max(v for _, v in flagged)))
        ev = OrderedDict([
            ("column", rc), ("history_rows_checked", len(vals)),
            ("rows_calculated_more_than_once", len(multi)), ("rows_flagged", len(flagged)),
            ("share_of_history_rows", len(flagged) / float(len(vals))),
            ("first_time", fmt_wall(ch.wall[flagged[0][0]])),
            ("last_time", fmt_wall(ch.wall[flagged[-1][0]])),
            ("max_calculations", mx),
            ("histogram_calculations_per_history_candle",
             OrderedDict((str(k), histogram[k]) for k in sorted(histogram))),
            ("examples", [OrderedDict([("row", i), ("time", fmt_wall(ch.wall[i])),
                                       ("calculations", int(round(v))), ("fill_on_row", fill_on(i))])
                          for i, v in flagged[:EX_LIMIT]])])
        by = ""
        if g.rerun_by_design:
            ev["recalculates_after_fills_by_design"] = True
            ev["rows_allowed_as_fill_recalculation"] = len(allowed)
            by = (" This strategy recalculates after each fill by design (calc_on_order_fills=true), so "
                  "a past candle with a fill that was calculated twice is allowed (%d such candles); only "
                  "candles calculated more than twice, or twice without a fill, are counted here. Untick "
                  "'On history bar tick' and keep 'On order fill'." % len(allowed))
        if g.col("live") is None:
            ev["note"] = ("no 'Guard: calculated live' row in the export: live candles could not be told "
                          "from history, so every candle but the last was treated as history")
        res.add("GUARD_MULTI_CALC", "FAIL",
                "%d of %d past candles were calculated more than once (up to %d times)"
                % (len(flagged), len(vals), mx),
                "On history TradingView runs a strategy once per candle, at its close; that single run is "
                "what the backtest should rest on. The 'Guard: calculations of this candle' row counted "
                "several runs on these past candles. That happens when Properties > Script execution has "
                "'On history bar tick' or 'On order fill' (older TradingView: 'Recalculate after order is "
                "filled') ticked: the script then runs again inside past candles on 4 simulated prices "
                "(open, high, low, close), can fill at the exact high or low, and values set in those "
                "runs can be rolled back, so the backtest is not what live trading does. Untick them and "
                "run the backtest again. The strategy's own setting 'Stop if a past candle is calculated "
                "more than once' would have stopped the script with an error: it was off, or the extra "
                "runs were only visible to the counter after the fact.%s" % by, ev)
    lv = [R[i] for i in live if R[i] is not None]
    if lv:
        avg = sum(lv) / float(len(lv))
        mx = int(round(max(lv)))
        ev = OrderedDict([("column", rc), ("live_rows", len(lv)),
                          ("average_calculations_per_live_candle", avg), ("max_calculations", mx),
                          ("live_rows_calculated_once", sum(1 for v in lv if v <= 1)),
                          ("last_row_excluded", True)])
        if mx > 1:
            res.add("GUARD_LIVE_TICKS", "INFO",
                    "Live ran on %.1f ticks per candle on average (history: once per candle)" % avg,
                    "Live, the script ran on several price updates per candle (Properties 'On realtime "
                    "bar tick', older 'On every tick', or calc_on_every_tick in the code). That is expected "
                    "and does not change history. With the guard's 'Send orders only at the candle close' "
                    "on, orders are still sent only at the close, as on history; with it off, live "
                    "decisions could be taken inside the candle, which the backtest never did.", ev)
        else:
            res.add("GUARD_LIVE_TICKS", "INFO",
                    "Live candles were calculated once each, as on history",
                    "The 'Guard: calculations of this candle' row is 1 on every live candle: live, the "
                    "script ran once per candle, at its close, the same way as on history.", ev)


def _guard_trade(i, side, qty):
    return {"num": "row %d" % i, "row": i, "side": side, "entry": None, "exit": None, "open": True,
            "profit": None, "qty": qty, "entry_cls": None, "entry_k": None,
            "exit_cls": None, "exit_k": None}


def check_guard_fills(ch, g, opts, tick, res, trades_given):
    """Fill checks from the Guard entry/exit price rows (FILLS_OUTSIDE_RANGE,
    FILLS_AT_EXTREMES, FILLS_MID_CANDLE, SAME_CANDLE_ROUND_TRIPS with source
    "guard rows", and the GUARD_FILLS summary). Returns the counts used for
    the comparison with the trades export, or None without entry/exit rows."""
    ec, xc, pc = g.col("entry"), g.col("exit"), g.col("position")
    if ec is None and xc is None:
        res.nc("Fill checks from the Guard rows: the export has no 'Guard: entry price' / 'Guard: exit "
               "price' rows")
        return None
    tol = (opts.slip_ticks + 0.5) * tick
    E = ch.cols[ec] if ec else [None] * ch.n
    X = ch.cols[xc] if xc else [None] * ch.n
    P = ch.cols[pc] if pc else None
    pseudo = []
    same_rows = []
    n_entry = n_exit = n_noside = 0
    for i in range(ch.n - 1):            # the last candle may be unfinished
        ep, xp = E[i], X[i]
        if ep is None and xp is None:
            continue
        pos = P[i] if P is not None else None
        prev = P[i - 1] if (P is not None and i > 0) else None
        when = ch.wall[i]
        flat = pos is None or pos == 0
        if ep is not None:
            n_entry += 1
            side = "long" if (pos or 0) > 0 else "short" if (pos or 0) < 0 else None
            if side is None:
                n_noside += 1
            t = _guard_trade(i, side, abs(pos) if pos else None)
            t["entry"] = {"price": ep, "time": when}
            t["entry_k"] = i
            t["entry_cls"] = classify_fill(ch, i, ep, tol)
            if xp is not None and flat:
                # opened and closed inside this candle
                n_exit += 1
                same_rows.append(i)
                t["exit"] = {"price": xp, "time": when}
                t["exit_k"] = i
                t["exit_cls"] = classify_fill(ch, i, xp, tol)
                t["open"] = False
                pseudo.append(t)
                continue
            pseudo.append(t)
        if xp is not None:
            # the exit of an earlier trade (with an entry on the same row: a reversal)
            n_exit += 1
            side_x = "long" if (prev or 0) > 0 else "short" if (prev or 0) < 0 else None
            tx = _guard_trade(i, side_x, abs(prev) if prev else None)
            tx["exit"] = {"price": xp, "time": when}
            tx["exit_k"] = i
            tx["exit_cls"] = classify_fill(ch, i, xp, tol)
            tx["open"] = False
            pseudo.append(tx)
    n_same = len(same_rows)
    counts = OrderedDict([("entries", n_entry), ("exits", n_exit), ("same_candle_round_trips", n_same)])
    profit_nc = ("Profit share of suspect fills (PROFIT_FROM_SUSPECT_FILLS): the Guard rows carry no "
                 "per-trade profit; give the Strategy Tester list of trades with --trades")
    if not pseudo:
        res.add("GUARD_FILLS", "INFO",
                "Guard rows: no trade was opened or closed in the exported period",
                "The Guard entry/exit price rows are empty on every candle but the last, so there are no "
                "fills to check from the chart export.%s"
                % ("" if trades_given else " Give the list of trades (--trades) if the Strategy Tester "
                   "shows trades in this period."),
                OrderedDict([("source", "guard rows"), ("entries", 0), ("exits", 0)]))
        if not trades_given:
            res.nc(profit_nc)
        return counts
    _fill_checks(pseudo, ch, opts, tick, res, "guard rows", g.close_by_design)
    ok_cls = ("at_open", "at_high", "at_low", "at_close", "mid")
    ents = [t for t in pseudo if t.get("entry_cls") in ok_cls]
    cls_count = Counter(t["entry_cls"] for t in pseudo if t.get("entry_cls"))
    n_fav = sum(1 for t in ents if _is_fav_entry(t))
    n_ext = sum(1 for t in ents if t["entry_cls"] in ("at_high", "at_low"))
    counts["entries_at_best_price"] = n_fav
    counts["entries_at_extreme"] = n_ext
    ev = OrderedDict([("source", "guard rows"), ("entries", n_entry), ("exits", n_exit),
                      ("same_candle_round_trips", n_same),
                      ("entries_by_fill_class", OrderedDict(cls_count.most_common())),
                      ("entries_at_best_price", n_fav), ("entries_with_unknown_side", n_noside),
                      ("price_tolerance", tol), ("last_row_excluded", True),
                      ("fills_at_signal_close_by_design", g.close_by_design)])
    if ec is None:
        ev["note"] = "no entry price row in the export: only exits were checked"
    if xc is None:
        ev["note"] = "no exit price row in the export: only entries were checked"
    by = ""
    if g.close_by_design:
        by = (" This strategy fills at the signal close by design (process_orders_on_close): the %d "
              "entries at the close are expected and were not counted as mid-candle fills."
              % cls_count["at_close"])
        ev["entries_at_close_note"] = ("%d entries at the close are expected (fills at the signal close "
                                       "by design) and were not counted as mid-candle fills"
                                       % cls_count["at_close"])
    res.add("GUARD_FILLS", "INFO",
            "Guard rows: %d entries and %d exits in the exported period, %d same-candle round trips"
            % (n_entry, n_exit, n_same),
            "Fill prices read from the strategy's own Guard rows (the last trade opened / closed on "
            "each candle), compared with that candle's open, high, low and close, allowing %s price "
            "units (slippage %s ticks + half a tick). The fill checks (FILLS_AT_EXTREMES, "
            "FILLS_MID_CANDLE, FILLS_OUTSIDE_RANGE, SAME_CANDLE_ROUND_TRIPS) run on these rows, so the "
            "list of trades is not needed for them; the side of an entry is read from the position size "
            "after it (unknown for a trade closed inside the same candle). The Guard rows show at most "
            "one entry and one exit per candle, leave out the last (unfinished) candle, and carry no "
            "per-trade profit, so PROFIT_FROM_SUSPECT_FILLS still needs the list of trades.%s"
            % (fmt_num(tol), fmt_num(opts.slip_ticks), by), ev)
    if n_exit and n_same >= 10 and n_same >= 0.2 * n_exit:
        exs = [OrderedDict([("row", i), ("time", fmt_wall(ch.wall[i])), ("entry", E[i]), ("exit", X[i])])
               for i in same_rows[:EX_LIMIT]]
        method = "entry and exit price both shown on the row"
        if P is not None:
            method += " and position size 0 at its close"
        res.add("SAME_CANDLE_ROUND_TRIPS", "WARN",
                "%d of %d trades (%s) opened and closed inside the same candle"
                % (n_same, n_exit, fmt_pct(n_same / float(n_exit))),
                "When a trade opens and closes inside one candle, its result depends on the order in "
                "which TradingView assumes prices moved inside that candle (it only knows open, high, "
                "low, close). Turn on Bar Magnifier / the finest 'Bar detalization' in Properties and "
                "compare. Read from the Guard rows (%s); trades = candles with an exit." % method,
                OrderedDict([("source", "guard rows"), ("method", method), ("trades_checked", n_exit),
                             ("same_candle", n_same), ("examples", exs)]))
    if not trades_given:
        res.nc(profit_nc)
    return counts


def compare_guard_and_trades(trades, counts, res):
    """GUARD_VS_TRADES (INFO): the trades export and the Guard rows side by side."""
    if trades is None or counts is None:
        return
    t_ent = sum(1 for t in trades if t.get("entry_k") is not None)
    t_exit = sum(1 for t in trades if t.get("exit_k") is not None)
    t_same = sum(1 for t in trades if t.get("entry_k") is not None and t["entry_k"] == t.get("exit_k"))
    t_fav = sum(1 for t in trades if t.get("entry_k") is not None and _is_fav_entry(t))
    tv = OrderedDict([("entries", t_ent), ("exits", t_exit), ("same_candle_round_trips", t_same),
                      ("entries_at_best_price", t_fav)])
    agree = t_ent == counts.get("entries") and t_exit == counts.get("exits")
    ev = OrderedDict([("trades_export_in_chart_period", tv), ("guard_rows", counts),
                      ("counts_agree", agree)])
    res.add("GUARD_VS_TRADES", "INFO",
            "Trades export and Guard rows %s: %d / %d entries, %d / %d exits in the chart period"
            % ("agree" if agree else "differ", t_ent, counts["entries"], t_exit, counts["exits"]),
            "The same trades seen two ways: the Strategy Tester list (fills matched to candles by their "
            "time) and the strategy's Guard rows (price of the last trade opened / closed on each "
            "candle). Small differences are normal: the Guard rows show at most one entry and one exit "
            "per candle and leave out the last candle. Large differences mean the two exports are not "
            "from the same chart, settings or time zone; trust neither fill check until that is sorted "
            "out. Both sets of fill findings are in this report, each marked with its source.", ev)


def check_guard_position(ch, g, classes, hist, live, res):
    """GUARD_HIDDEN_POSITION (WARN): a position is open on past candles while
    every stop-level plot is empty."""
    pc = g.col("position")
    if pc is None:
        res.nc("Hidden position from the Guard rows (GUARD_HIDDEN_POSITION): the export has no 'Guard: "
               "position size' row")
        return
    stop_cols = [c for c, k in classes.items()
                 if k == "price_level" and any(rx.search(c) for rx in _STOP_TITLE)]
    if not stop_cols:
        res.nc("Hidden position from the Guard rows (GUARD_HIDDEN_POSITION): the export has no "
               "stop-level plot (a price level whose title contains 'SL' or 'Stop')")
        return
    P = ch.cols[pc]

    def hidden(i):
        return P[i] is not None and P[i] != 0 and all(ch.cols[c][i] is None for c in stop_cols)
    held = [i for i in hist if P[i] is not None and P[i] != 0]
    rows = [i for i in held if hidden(i)]
    live_rows = [i for i in live if hidden(i)]
    if len(rows) < _GUARD_HIDDEN_MIN:
        return
    sizes = Counter(P[i] for i in rows)
    ev = OrderedDict([
        ("rows_with_hidden_position", len(rows)), ("history_rows_with_position", len(held)),
        ("share_of_history_rows_with_position", len(rows) / float(len(held))),
        ("first_time", fmt_wall(ch.wall[rows[0]])), ("last_time", fmt_wall(ch.wall[rows[-1]])),
        ("stop_level_columns_checked", stop_cols),
        ("position_sizes", [OrderedDict([("size", s), ("rows", k)]) for s, k in sizes.most_common(EX_LIMIT)]),
        ("live_rows_with_hidden_position", len(live_rows)),
        ("examples", [OrderedDict([("row", i), ("time", fmt_wall(ch.wall[i])), ("position_size", P[i])])
                      for i in rows[:EX_LIMIT]])])
    res.add("GUARD_HIDDEN_POSITION", "WARN",
            "A position is open on %d past candles while no stop level is shown" % len(rows),
            "The Guard row 'position size' is not 0 on these past candles, while every stop-level plot "
            "(%s) is empty there: the strategy held a trade with no stop on the chart. That is typical "
            "when the stop's value was saved only during an in-candle run that TradingView later threw "
            "away (on history, variables set during in-candle runs are rolled back at the candle's "
            "close); live, the position would then have no protection. It can also be a strategy that "
            "does not plot its stop on every candle, or that trades without a stop by design. Check an "
            "example candle on the chart. This is the Guard-row version of S3_HIDDEN_POSITION, which "
            "rebuilds the position from the S3 columns instead." % ", ".join(stop_cols[:4]), ev)


def check_guard_equity(ch, g, live_row, live_label, res):
    """GUARD_EQUITY (INFO): equity at the first and last row, the largest fall
    from a peak, and the change before and after the live split."""
    ec = g.col("equity")
    if ec is None:
        return
    E = ch.cols[ec]
    rows = [i for i in range(ch.n) if E[i] is not None]
    if len(rows) < 2:
        return
    first, last = rows[0], rows[-1]
    peak_i = first
    mdd = 0.0
    mdd_from = mdd_to = None
    for i in rows:
        if E[i] > E[peak_i]:
            peak_i = i
        dd = E[peak_i] - E[i]
        if dd > mdd:
            mdd, mdd_from, mdd_to = dd, peak_i, i
    imax = max(rows, key=lambda i: E[i])
    imin = min(rows, key=lambda i: E[i])
    change = E[last] - E[first]
    mdd_pct = (mdd / E[mdd_from]) if (mdd_from is not None and E[mdd_from]) else 0.0
    ev = OrderedDict([
        ("column", ec), ("equity_first", E[first]), ("first_time", fmt_wall(ch.wall[first])),
        ("equity_last", E[last]), ("last_time", fmt_wall(ch.wall[last])), ("change", change),
        ("change_share", change / E[first] if E[first] else None),
        ("equity_max", E[imax]), ("equity_max_time", fmt_wall(ch.wall[imax])),
        ("equity_min", E[imin]), ("equity_min_time", fmt_wall(ch.wall[imin])),
        ("max_drawdown", mdd), ("max_drawdown_share", mdd_pct),
        ("max_drawdown_from", fmt_wall(ch.wall[mdd_from]) if mdd_from is not None else None),
        ("max_drawdown_to", fmt_wall(ch.wall[mdd_to]) if mdd_to is not None else None)])
    extra = ""
    if live_row is not None:
        before = [i for i in rows if i < live_row]
        if before and live_row > first:
            b = before[-1]
            ev["live_split_row"] = live_row
            ev["live_split_time"] = live_label
            ev["change_before_live"] = E[b] - E[first]
            ev["change_after_live"] = E[last] - E[b]
            ev["hours_before_live"] = (ch.epoch[b] - ch.epoch[first]) / 3600.0
            ev["hours_after_live"] = (ch.epoch[last] - ch.epoch[b]) / 3600.0
            extra = (" Before the live split (%s): %s; after it: %s."
                     % (live_label, "%+.2f" % ev["change_before_live"], "%+.2f" % ev["change_after_live"]))
    res.add("GUARD_EQUITY", "INFO",
            "Equity from the Guard rows: %s -> %s (%+.2f), largest fall from a peak %s (%s)"
            % (fmt_num(E[first], 2), fmt_num(E[last], 2), change, fmt_num(mdd, 2), fmt_pct(mdd_pct)),
            "The strategy's equity as plotted by its Guard row (strategy.equity: initial capital plus "
            "closed and open profit) at the first and last exported candle, with the largest fall from a "
            "peak in between. Use it to see when the backtest made or lost money and whether the live "
            "part behaves like the history part.%s" % extra, ev)


# --------------------------------------------------------------------------
# Pine static scan
# --------------------------------------------------------------------------
def strip_pine_comments(text):
    out = []
    for line in text.splitlines():
        q = None
        i = 0
        cut = len(line)
        while i < len(line):
            ch = line[i]
            if q:
                if ch == "\\":
                    i += 2
                    continue
                if ch == q:
                    q = None
            elif ch in "\"'":
                q = ch
            elif ch == "/" and line[i:i + 2] == "//":
                cut = i
                break
            i += 1
        out.append(line[:cut].rstrip())
    return out


def blank_strings(text):
    """The same text with the inside of every string literal replaced by spaces
    (same length), so that words inside strings are not taken for code."""
    out = []
    for line in text.split("\n"):
        chars = list(line)
        q = None
        i = 0
        while i < len(chars):
            ch = chars[i]
            if q:
                if ch == "\\":
                    chars[i] = " "
                    if i + 1 < len(chars):
                        chars[i + 1] = " "
                    i += 2
                    continue
                if ch == q:
                    q = None
                else:
                    chars[i] = " "
            elif ch in "\"'":
                q = ch
            i += 1
        out.append("".join(chars))
    return "\n".join(out)


def match_close(s, pos):
    """Index of the bracket closing s[pos]; -1 if none (string-aware)."""
    depth = 0
    q = None
    i = pos
    while i < len(s):
        ch = s[i]
        if q:
            if ch == "\\":
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def match_open_back(s, end):
    """Index of the bracket opening s[end] (']' or ')'), scanning backwards."""
    depth = 0
    i = end
    while i >= 0:
        ch = s[i]
        if ch in ")]}":
            depth += 1
        elif ch in "([{":
            depth -= 1
            if depth == 0:
                return i
        i -= 1
    return -1


def split_top(s, sep=","):
    parts = []
    depth = 0
    q = None
    cur = []
    i = 0
    while i < len(s):
        ch = s[i]
        if q:
            cur.append(ch)
            if ch == "\\" and i + 1 < len(s):
                cur.append(s[i + 1])
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            cur.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail or parts:
        parts.append(tail)
    return parts


def split_ternary(s):
    """(cond, a, b) for a top-level 'cond ? a : b', else None."""
    depth = 0
    q = None
    qpos = None
    nest = 0
    i = 0
    while i < len(s):
        ch = s[i]
        if q:
            if ch == "\\":
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and ch == "?":
            if qpos is None:
                qpos = i
            else:
                nest += 1
        elif depth == 0 and ch == ":" and qpos is not None and s[i + 1:i + 2] != "=":
            if nest == 0:
                return s[:qpos].strip(), s[qpos + 1:i].strip(), s[i + 1:].strip()
            nest -= 1
        i += 1
    return None


def strip_parens(s):
    s = s.strip()
    while s.startswith("(") and match_close(s, 0) == len(s) - 1:
        s = s[1:-1].strip()
    return s


def norm_expr(s):
    return re.sub(r"\s+", "", strip_parens(s))


def parse_args(argtext):
    pos, named = [], OrderedDict()
    for a in split_top(argtext):
        m = re.match(r"^([A-Za-z_]\w*)\s*=(?!=)\s*(.*)$", a, re.S)
        if m:
            named[m.group(1)] = m.group(2).strip()
        else:
            pos.append(a)
    return pos, named


_GENERIC_RE = re.compile(r"<\s*(?:int|float|bool|string|color|line|label|box|table|linefill|"
                         r"polyline|chart\.point)\s*>")
_EXP_RE = re.compile(r"(?:^|[^\w.])\d+(?:\.\d*)?[eE]$")
# names whose members are constants, not prices of the requested candle
_CONST_NS = ("syminfo.", "timeframe.", "barmerge.", "barstate.", "color.", "session.", "currency.",
             "dayofweek.", "strategy.long", "strategy.short", "order.", "format.", "display.",
             "position.", "size.", "shape.", "location.", "extend.", "xloc.", "yloc.", "text.",
             "font.", "scale.", "adjustment.", "dividends.", "earnings.", "splits.",
             "math.pi", "math.e", "math.phi", "math.rphi")
# built-ins that also read the candle's own high/low/close/volume, whatever their arguments
_IMPLICIT_DATA = {"ta.atr", "ta.tr", "ta.supertrend", "ta.dmi", "ta.sar", "ta.kc", "ta.kcw", "ta.wpr",
                  "ta.vwap", "ta.vwma", "ta.mfi", "ta.obv", "ta.accdist", "ta.pvt", "ta.nvi", "ta.pvi",
                  "ta.wad", "ta.wvad", "ta.iii", "atr", "tr", "vwap", "vwma", "mfi", "sar", "wpr"}
# known when the higher-timeframe candle opens
_SAFE_SERIES = ("open", "time", "time_close", "time_tradingday", "bar_index", "dayofweek",
                "dayofmonth", "month", "year", "weekofyear", "hour", "minute", "second")


def input_default(e):
    """For an input call that returns a price series (input.source(close, ...),
    or v4 input(close, type=input.source)), the text of its default; else None."""
    m = re.match(r"^input(?:\.(\w+))?\s*\(", e)
    if not m:
        return None
    cl = match_close(e, m.end() - 1)
    if cl != len(e) - 1:
        return None
    kind = m.group(1)
    if kind not in (None, "source"):
        return None
    pos, named = parse_args(e[m.end():cl])
    dv = named.get("defval", pos[0] if pos else None)
    if dv is None:
        return None
    if kind == "source":
        return dv
    typ = named.get("type", pos[2] if len(pos) > 2 else "") or ""
    if "source" in typ or not is_constant_expr(strip_parens(dv)):
        return dv
    return None


def is_constant_expr(e):
    """True for an expression that cannot carry the requested candle's prices."""
    if not e:
        return True
    if re.match(r"^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$", e):
        return True
    if re.match(r'^"[^"]*"$|^\'[^\']*\'$', e):
        return True
    if e in ("na", "true", "false") or re.match(r"^#[0-9A-Fa-f]{6,8}$", e):
        return True
    m = re.match(r"^input(?:\.(\w+))?\s*\(", e)
    if m and match_close(e, m.end() - 1) == len(e) - 1:
        # input.source(close) and v4 input(close, type=input.source) carry a price series
        return input_default(e) is None
    if re.match(r"^[A-Za-z_][\w.]*$", e) and e.startswith(_CONST_NS):
        return True
    return False


def split_operands(s):
    """Operands of an expression split at top-level operators (+ - * / % < > = !
    ? : and/or/not). None when there is no top-level operator."""
    s = _GENERIC_RE.sub("", s)
    parts, cur = [], []
    depth = 0
    q = None
    ops = 0
    i = 0
    while i < len(s):
        ch = s[i]
        if q:
            cur.append(ch)
            if ch == "\\" and i + 1 < len(s):
                cur.append(s[i + 1])
                i += 2
                continue
            if ch == q:
                q = None
            i += 1
            continue
        if ch in "\"'":
            q = ch
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            cur.append(ch)
        elif depth == 0 and ch in "+-*/%<>=!?:":
            buf = "".join(cur)
            if ch in "+-" and _EXP_RE.search(buf):      # 1e-5
                cur.append(ch)
            else:
                parts.append(buf)
                cur = []
                ops += 1
        elif depth == 0 and (ch.isalpha() or ch == "_"):
            m = re.match(r"[A-Za-z_][\w.]*", s[i:])
            word = m.group(0)
            if word in ("and", "or", "not"):
                parts.append("".join(cur))
                cur = []
                ops += 1
            else:
                cur.append(word)
            i += len(word)
            continue
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    if not ops:
        return None
    return [p.strip() for p in parts]


_TF_RE = re.compile(r"^(\d*)([SHDWM]?)$", re.I)


def tf_seconds(v):
    if v is None or v == "chart":
        return None
    m = _TF_RE.match(v.strip())
    if not m:
        return None
    n = int(m.group(1)) if m.group(1) else 1
    u = m.group(2).upper()
    return n * {"": 60, "S": 1, "H": 3600, "D": 86400, "W": 604800, "M": 2592000}[u]


class PineScan(object):
    CALL_RE = re.compile(r"(?<![\w.])(request\.security_lower_tf|request\.security|security)\s*\(")
    FUNC_RE = re.compile(r"^(?:export\s+)?(?:method\s+)?([A-Za-z_]\w*)\s*\((.*)\)\s*=>\s*(.*)$")
    CHART_TF = {"timeframe.period", "period", "timeframe.main_period"}

    def __init__(self, path):
        self.path = path
        self.raw = read_text(path).splitlines()
        self.lines = strip_pine_comments("\n".join(self.raw))
        self.code = "\n".join(self.lines)
        self.code_ns = blank_strings(self.code)        # same positions, string contents blanked
        self.lines_ns = self.code_ns.split("\n")
        self._assign_cache = {}
        self._active = set()
        self.via_input = False
        mv = re.search(r"//\s*@version\s*=\s*(\d+)", "\n".join(self.raw[:50]))
        self.version = int(mv.group(1)) if mv else None
        self.starts = [0]
        for ln in self.lines:
            self.starts.append(self.starts[-1] + len(ln) + 1)
        self.funcs = OrderedDict()
        self._parse_funcs()

    def line_of(self, pos):
        return bisect.bisect_right(self.starts, pos) - 1   # 0-based

    def code_line(self, ln0):
        return re.sub(r"\s+", " ", self.lines[ln0].strip())[:160]

    def _parse_funcs(self):
        L = self.lines
        for i, ln in enumerate(L):
            if not ln or ln[0] in " \t":
                continue
            m = self.FUNC_RE.match(ln)
            if not m:
                continue
            name, params, rest = m.group(1), m.group(2), m.group(3).strip()
            pnames = []
            for p in split_top(params):
                p = p.split("=")[0]
                ids = re.findall(r"[A-Za-z_]\w*", p)
                if ids:
                    pnames.append(ids[-1])
            if rest:
                body = [(i, rest)]
                end = i
            else:
                body = []
                end = i
                j = i + 1
                while j < len(L):
                    if L[j].strip() and L[j][0] not in " \t":
                        break
                    if L[j].strip():
                        body.append((j, L[j].strip()))
                        end = j
                    j += 1
            ret = body[-1][1] if body else ""
            self.funcs[name] = {"name": name, "params": pnames, "start": i, "end": end,
                                "body": body, "ret": ret}

    def enclosing(self, ln0):
        for f in self.funcs.values():
            if f["start"] < ln0 <= f["end"]:
                return f
        return None

    def calls(self, regex):
        out = []
        for m in regex.finditer(self.code_ns):
            op = m.end() - 1
            cl = match_close(self.code, op)
            if cl < 0:
                continue
            out.append((m.start(), m.group(1), self.code[op + 1:cl]))
        return out

    def rhs_at(self, pos):
        """Text of an expression starting at pos, up to a newline at depth 0."""
        depth = 0
        q = None
        i = pos
        while i < len(self.code):
            ch = self.code[i]
            if q:
                if ch == "\\":
                    i += 2
                    continue
                if ch == q:
                    q = None
            elif ch in "\"'":
                q = ch
            elif ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == "\n" and depth <= 0:
                break
            i += 1
        return self.code[pos:i].strip()

    def _assignments(self, name):
        """Every 'name = ...' / 'name := ...' in the code: list of (scope, rhs)."""
        if name not in self._assign_cache:
            rx = re.compile(r"(?m)^[ \t]*(?:var\s+|varip\s+)?(?:(?:const|simple|series|input)\s+)?"
                            r"(?:(?:int|float|bool|string|color|label|line|box|table)\s+)?"
                            + re.escape(name) + r"\s*:?=(?!=)\s*")
            out = []
            for m in rx.finditer(self.code_ns):
                ln0 = self.line_of(m.start())
                out.append((self.enclosing(ln0), self.rhs_at(m.end())))
            self._assign_cache[name] = out
        return self._assign_cache[name]

    def lookup_assigns(self, name, func=None):
        """All assignments of name visible from func: [(rhs, scope)]. The ones in
        the function when it assigns the name itself, else the script-level ones
        (including those inside if/for blocks)."""
        alls = self._assignments(name)
        local = [(rhs, func) for f, rhs in alls if func is not None and f is func]
        if local:
            return local
        return [(rhs, None) for f, rhs in alls if f is None]

    def lookup_assign(self, name, func=None, with_scope=False):
        found = self.lookup_assigns(name, func)
        rhs, scope = found[0] if found else (None, None)
        return (rhs, scope) if with_scope else rhs

    def call_sites(self, fname):
        rx = re.compile(r"(?<![\w.])" + re.escape(fname) + r"\s*\(")
        out = []
        f = self.funcs.get(fname)
        for m in rx.finditer(self.code_ns):
            ln0 = self.line_of(m.start())
            if f is not None and ln0 == f["start"]:
                continue
            op = m.end() - 1
            cl = match_close(self.code, op)
            if cl < 0:
                continue
            out.append((ln0, self.code[op + 1:cl]))
        return out

    # ---- timeframe resolution: list of (value, via); value "chart" or None (unknown)
    def resolve_tf(self, expr, func=None, depth=0, via=""):
        e = strip_parens(expr)
        if depth > 5 or not e:
            return [(None, via or e)]
        t = split_ternary(e)
        if t:
            return self.resolve_tf(t[1], func, depth + 1, via) + self.resolve_tf(t[2], func, depth + 1, via)
        m = re.match(r'^"([^"]*)"$|^\'([^\']*)\'$', e)
        if m:
            v = m.group(1) if m.group(1) is not None else m.group(2)
            return [("chart" if v == "" else v, via or "literal")]
        if e in self.CHART_TF:
            return [("chart", e)]
        m = re.match(r"^input(?:\.(timeframe|string|resolution))?\s*\(", e)
        if m:
            cl = match_close(e, m.end() - 1)
            pos, named = parse_args(e[m.end():cl] if cl > 0 else "")
            dv = named.get("defval", pos[0] if pos else None)
            if dv is None:
                return [(None, via or e[:60])]
            r = self.resolve_tf(dv, func, depth + 1, (via + " " if via else "") + "(input default)")
            return r
        if re.match(r"^[A-Za-z_]\w*$", e):
            if func is not None and e in func["params"]:
                idx = func["params"].index(e)
                out = []
                for ln0, argtext in self.call_sites(func["name"]):
                    pos, named = parse_args(argtext)
                    arg = named.get(e, pos[idx] if idx < len(pos) else None)
                    if arg is None:
                        continue
                    out += self.resolve_tf(arg, self.enclosing(ln0), depth + 1,
                                           "%s(...) line %d" % (func["name"], ln0 + 1))
                return out or [(None, e)]
            out = []
            for rhs, scope in self.lookup_assigns(e, func):
                if rhs.strip() == e:
                    continue
                out += self.resolve_tf(rhs, scope, depth + 1, e if not via else via + " <- " + e)
            return out or [(None, e)]
        return [(None, via or e[:60])]

    # ---- offset classification: 'ok', 'none', 'unsure' or 'cond:<inner>'
    @staticmethod
    def _combine(sts):
        sts = ["unsure" if s.startswith("cond:") else s for s in sts]
        if "none" in sts:
            return "none"
        if "unsure" in sts:
            return "unsure"
        return "ok"

    def offset_state(self, expr, func=None, depth=0):
        e = strip_parens(expr)
        if depth > 8 or not e:
            return "unsure"
        if is_constant_expr(e):
            return "ok"
        if e.startswith("[") and match_close(e, 0) == len(e) - 1:
            return self._combine([self.offset_state(p, func, depth + 1) for p in split_top(e[1:-1])])
        ops = split_operands(e)
        if ops is not None:
            # every operand must be shifted (or be a constant): close - close[1] reads today's close
            return self._combine([self.offset_state(o, func, depth + 1)
                                  for o in ops if not is_constant_expr(strip_parens(o))])
        if e.endswith("]"):
            lb = match_open_back(e, len(e) - 1)
            if lb > 0:
                inner = e[lb + 1:-1].strip()
                prefix = e[:lb]
                if re.match(r"^\d+$", inner):
                    if int(inner) >= 1:
                        return "ok"
                    return self.offset_state(prefix, func, depth + 1)
                return "cond:" + inner
        dv = input_default(e)
        if dv is not None:
            # input.source(close): the default is what runs unless Inputs change it
            self.via_input = True
            return self.offset_state(dv, func, depth + 1)
        m = re.match(r"^([A-Za-z_][\w.]*)\s*\(", e)
        if m and match_close(e, m.end() - 1) == len(e) - 1:
            if m.group(1) in self.funcs:
                f = self.funcs[m.group(1)]
                st = self.offset_state(f["ret"], f, depth + 1)
                return "ok" if st == "ok" else "unsure"
            # built-in call: its result is shifted when all its series arguments are
            pos, named = parse_args(e[m.end():-1])
            sts = [self.offset_state(a, func, depth + 1) for a in pos + list(named.values())
                   if not is_constant_expr(strip_parens(a))]
            if not sts:          # ta.atr(14): reads the candle's own prices
                return "ok" if m.group(1).startswith("math.") else "none"
            st = self._combine(sts)
            if st == "ok" and m.group(1) in _IMPLICIT_DATA:
                return "unsure"
            return st
        if re.match(r"^[A-Za-z_]\w*$", e):
            if e in _SAFE_SERIES and self.lookup_assign(e, func) is None:
                return "ok"     # known when the higher-timeframe candle opens
            if func is not None and e in func["params"]:
                # a function parameter: look at what the call sites pass in
                idx = func["params"].index(e)
                sts = []
                for ln0, argtext in self.call_sites(func["name"]):
                    pos, named = parse_args(argtext)
                    arg = named.get(e, pos[idx] if idx < len(pos) else None)
                    if arg is not None:
                        sts.append(self.offset_state(arg, self.enclosing(ln0), depth + 1))
                return self._combine(sts) if sts else "unsure"
            if e in self._active:
                return "ok"     # x := x + 1: the other assignments of x decide
            found = [(rhs, scope) for rhs, scope in self.lookup_assigns(e, func) if rhs.strip() != e]
            if not found:
                return "none"
            # every assignment counts: x = close[1] then x := close reads today's close
            self._active.add(e)
            try:
                sts = [self.offset_state(rhs, scope, depth + 1) for rhs, scope in found]
            finally:
                self._active.discard(e)
            return self._combine(sts)
        if "[" in e:
            return "unsure"
        for fm in re.finditer(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", e):
            if fm.group(1) in self.funcs:
                return "unsure"
        return "none"

    def lookahead_state(self, text, func=None, depth=0):
        if text is None:
            return ("off", None)
        t = strip_parens(text)
        tern = split_ternary(t)
        if tern:
            return ("cond", tern)
        if "lookahead_on" in t or t == "true":
            return ("on", None)
        if "lookahead_off" in t or t == "false":
            return ("off", None)
        if re.match(r"^[A-Za-z_]\w*$", t) and depth < 4:
            rhs = self.lookup_assign(t, func)
            if rhs is not None:
                return self.lookahead_state(rhs, func, depth + 1)
        return ("unknown", None)


def _branch_on(text):
    t = strip_parens(text)
    return "lookahead_on" in t or t == "true"


def check_pine(path, chart_sec, res):
    ps = PineScan(path)
    lower_calls = []
    n_calls = 0
    for pos, name, argtext in ps.calls(PineScan.CALL_RE):
        n_calls += 1
        ln0 = ps.line_of(pos)
        func = ps.enclosing(ln0)
        args, named = parse_args(argtext)
        tf_text = named.get("timeframe", named.get("resolution", args[1] if len(args) > 1 else None))
        ex_text = named.get("expression", args[2] if len(args) > 2 else None)
        tfs = ps.resolve_tf(tf_text, func) if tf_text is not None else [(None, "?")]
        # "" from an input default is the chart's timeframe only until the user
        # picks another one in Inputs: keep it apart from a fixed "" / timeframe.period
        tfs = [("chart_input" if v == "chart" and "(input default)" in via else v, via) for v, via in tfs]
        seen = OrderedDict()
        for v, via in tfs:
            seen.setdefault((v, via), True)
        tfs = list(seen.keys())
        tf_desc = []
        for v, via in tfs:
            shown = ("unknown" if v is None else
                     "chart timeframe (input default; can be changed in Inputs)" if v == "chart_input" else v)
            tf_desc.append(OrderedDict([("value", shown), ("from", via)]))
        tfvals = [v for v, _ in tfs]
        base = OrderedDict([("line", ln0 + 1), ("code", ps.code_line(ln0)), ("call", name),
                            ("timeframe_argument", (tf_text or "")[:120]), ("timeframes", tf_desc),
                            ("expression", (ex_text or "")[:160])])

        def is_lower(v):
            if v in (None, "chart"):
                return False
            s = tf_seconds(v)
            if s is None:
                return False
            if chart_sec:
                return s < chart_sec
            return s < 3600

        def maybe_higher(v):
            if v == "chart":
                return False
            if v is None:
                return True
            s = tf_seconds(v)
            if s is None:
                return True
            if chart_sec:
                return s > chart_sec
            return not v.strip().upper().endswith("S")

        low = [v for v in tfvals if is_lower(v)]
        if name == "request.security_lower_tf" or low:
            d = OrderedDict(base)
            d["lower_timeframes"] = sorted(set(low), key=lambda v: tf_seconds(v) or 0) if low else tfvals
            lower_calls.append(d)
        if name == "request.security_lower_tf" or ex_text is None:
            continue
        la_text = named.get("lookahead", args[4] if len(args) > 4 else None)
        if la_text is None:
            for a in args[3:]:
                if "lookahead_on" in a:
                    la_text = a
        la, tern = ps.lookahead_state(la_text, func)
        v2_default = False
        if la_text is None and name == "security" and (ps.version is None or ps.version <= 2):
            la, v2_default = "on", True    # before Pine v3, security() looked ahead by default
        ps.via_input = False
        st = ps.offset_state(ex_text, func)
        from_input = ps.via_input
        branches = []     # (lookahead on?, offset ok?, note)
        lafind = None
        input_chart = bool(tfvals) and all(v in ("chart", "chart_input") for v in tfvals) \
            and "chart_input" in tfvals
        tf_note = ("when the timeframe input is set higher than the chart's (its default is the "
                   "chart's own timeframe)" if input_chart else "")
        if tfvals and all(v == "chart" for v in tfvals):
            # the chart's own timeframe: lookahead has no effect, nothing to read ahead
            la = "chart_tf"
        if la == "on":
            if st == "none" and input_chart:
                lafind = ("WARN", "the expression has no [1] offset; the timeframe comes from an input "
                                  "whose default is the chart's own timeframe, so nothing leaks with the "
                                  "default, but it reads the future on history as soon as the input is "
                                  "set to a higher timeframe")
            elif st == "none":
                lafind = ("FAIL", "the expression has no [1] (or higher) history offset")
            elif st != "ok":
                lafind = ("WARN", "a [1] offset could not be confirmed (it may be inside a function "
                                  "or conditional)")
        elif la == "cond":
            c, a, b = tern
            paired = False
            if st.startswith("cond:"):
                t2 = split_ternary(st[5:])
                if t2 and norm_expr(t2[0]) == norm_expr(c):
                    paired = True
                    for brt, off, when in ((a, t2[1], "true"), (b, t2[2], "false")):
                        okoff = bool(re.match(r"^\d+$", off.strip())) and int(off.strip()) >= 1
                        if _branch_on(brt) and not okoff:
                            lafind = ("FAIL", "when '%s' is %s the call uses lookahead_on without a "
                                              "[1] offset" % (c, when))
                        branches.append((_branch_on(brt), okoff, "when '%s' is %s" % (c, when)))
            if not paired:
                if st != "ok":
                    lafind = ("WARN", "lookahead_on is used depending on '%s' and a [1] offset could "
                                      "not be confirmed" % c)
                for brt, when in ((a, "true"), (b, "false")):
                    branches.append((_branch_on(brt), st == "ok", "when '%s' is %s" % (c, when)))
        elif la == "unknown":
            if st != "ok":
                lafind = ("WARN", "the lookahead setting could not be read and no [1] offset was confirmed")
        else:
            branches.append((False, st == "ok", ""))
        if la in ("on",):
            branches.append((True, st == "ok", ""))
        if lafind:
            sev, why = lafind
            ev = OrderedDict(base)
            ev["lookahead_argument"] = (la_text or "")[:120]
            if v2_default:
                ev["note"] = ("Pine version %s: security() without a lookahead argument looks ahead "
                              "by default (changed in Pine v3)" % (ps.version or "1 (no //@version line)"))
            ev["offset_check"] = st if not st.startswith("cond:") else "conditional offset [%s]" % st[5:]
            if from_input:
                ev["expression_note"] = ("the expression comes from a source input; its default was "
                                         "checked, the value set in your Inputs may differ")
            if sev == "FAIL":
                title = "Line %d: %s with lookahead on reads the future on history" % (ln0 + 1, name)
            elif input_chart and st == "none":
                title = ("Line %d: %s with lookahead on and no [1] reads the future once its timeframe "
                         "input is set above the chart's" % (ln0 + 1, name))
            else:
                title = "Line %d: %s with lookahead on - check the [1] offset" % (ln0 + 1, name)
            res.add("PINE_LOOKAHEAD_NO_OFFSET", sev, title,
                    "With lookahead on, a higher-timeframe value is shown on history from the first "
                    "lower candle of that period, before the period has finished: on history the "
                    "script knows the period's final value in advance. Live it cannot. It is safe only "
                    "when the expression is shifted by [1] (the last finished period), e.g. "
                    "request.security(syminfo.tickerid, \"D\", close[1], lookahead = barmerge.lookahead_on). "
                    "Here: %s." % why, ev)
        # higher-timeframe repaint
        rep = [nt for on, ok, nt in branches if not on and not ok]
        if rep and not all(v == "chart" for v in tfvals):
            hi = [v for v in tfvals if maybe_higher(v)]
            if hi:
                ev = OrderedDict(base)
                ev["may_be_higher_than_chart"] = [
                    "unknown" if v is None else "input (default: chart timeframe)" if v == "chart_input" else v
                    for v in hi]
                if tf_note and all(v == "chart_input" for v in hi):
                    rep = [r + (" and " if r else "") + tf_note for r in rep]
                if any(rep):
                    ev["condition"] = [r for r in rep if r]
                res.add("PINE_HTF_REPAINT", "WARN",
                        "Line %d: %s without lookahead and without [1] may repaint" % (ln0 + 1, name),
                        "When the requested timeframe is higher than the chart's, this value changes "
                        "during the higher-timeframe candle live, but history only shows its final "
                        "value: history and live disagree (repainting). Use expression[1] with "
                        "lookahead_on to read only finished higher-timeframe candles, or make sure "
                        "the script only uses the value after that candle has closed.%s"
                        % ((" This applies %s." % ", ".join(r for r in rep if r)) if any(rep) else ""), ev)
    if lower_calls:
        res.add("PINE_LOWER_TF", "WARN",
                "%d request.security call%s read a timeframe lower than the chart"
                % (len(lower_calls), "" if len(lower_calls) == 1 else "s"),
                "The script reads data from a timeframe below the chart's (for example 1-minute or "
                "seconds data on a 10-minute chart). On history TradingView fills that from stored "
                "lower-timeframe candles, live it builds them as ticks arrive, and with in-candle "
                "calculation the script sees only part of them: what the script sees on history and "
                "live is not the same. Timeframes shown are defaults from the code; the values set in "
                "the strategy's Inputs may differ.%s"
                % ("" if chart_sec else " The chart timeframe is unknown (no chart export), so "
                   "timeframes under 1 hour are listed."),
                OrderedDict([("chart_interval_seconds", chart_sec), ("calls", lower_calls)]))

    # strategy() flags
    sc = ps.calls(re.compile(r"(?<![\w.])(strategy)\s*\("))
    if sc:
        pos, _, argtext = sc[0]
        ln0 = ps.line_of(pos)
        _, named = parse_args(argtext)
        flags = OrderedDict((k, named.get(k)) for k in ("calc_on_every_tick", "calc_on_order_fills",
                                                       "process_orders_on_close", "use_bar_magnifier"))
        notes = []
        sev = None

        def truthy(v):
            return v is not None and v.strip().lower() != "false"

        def may(v):
            return "" if v.strip().lower() == "true" else " (depends on the value of '%s')" % v.strip()
        if truthy(flags["calc_on_every_tick"]):
            sev = "WARN"
            notes.append("calc_on_every_tick = %s: live, the script runs on every price update inside "
                         "the candle, while on history it ran once per candle at the close. It does not "
                         "change the historical calculation, but live and history then run differently%s"
                         % (flags["calc_on_every_tick"], may(flags["calc_on_every_tick"])))
        if truthy(flags["calc_on_order_fills"]):
            sev = "WARN"
            notes.append("calc_on_order_fills = %s: after an order fills, the script runs again inside "
                         "that candle; on history it then uses TradingView's assumed in-candle prices "
                         "(open, high, low, close), so it can act at prices live trading never offers%s"
                         % (flags["calc_on_order_fills"], may(flags["calc_on_order_fills"])))
        if truthy(flags["process_orders_on_close"]):
            sev = "WARN"
            notes.append("process_orders_on_close = %s: orders fill at the close price of the "
                         "signal candle; live there is always a delay%s"
                         % (flags["process_orders_on_close"], may(flags["process_orders_on_close"])))
        if not truthy(flags["use_bar_magnifier"]):
            sev = sev or "INFO"
            notes.append("use_bar_magnifier is not set: stops, targets and trailing stops are tested "
                         "on the 4-price path (open, high, low, close) unless Bar Magnifier is turned "
                         "on in Properties")
        if sev:
            res.add("PINE_CALC_FLAGS", sev,
                    "strategy() settings: %s" % "; ".join(n.split(":")[0] for n in notes),
                    "Settings in the strategy() line that change how the strategy is calculated on "
                    "history or live. "
                    + " ".join("(%d) %s." % (i + 1, n) for i, n in enumerate(notes)) +
                    " The Properties dialog can change these settings, so the code alone does not "
                    "show what your chart used; check Properties by hand.",
                    OrderedDict([("line", ln0 + 1), ("code", ps.code_line(ln0)), ("flags", flags)]))

    tn = [(i + 1, ps.code_line(i)) for i, ln in enumerate(ps.lines_ns) if re.search(r"\btimenow\b", ln)]
    if tn:
        res.add("PINE_TIMENOW", "WARN", "timenow is used on %d line%s" % (len(tn), "" if len(tn) == 1 else "s"),
                "timenow is the current clock time. On history every candle is calculated at load "
                "time with the same 'now', live it moves: logic that uses it behaves differently "
                "on history and live.",
                OrderedDict([("lines", [OrderedDict([("line", a), ("code", b)]) for a, b in tn[:30]])]))
    rb = [(i + 1, ps.code_line(i)) for i, ln in enumerate(ps.lines_ns)
          if re.search(r"\bbarstate\.(isrealtime|isnew|isconfirmed|islastconfirmedhistory)\b|\bvarip\b", ln)]
    if rb:
        res.add("PINE_REALTIME_BRANCH", "INFO",
                "Live-only code paths: barstate / varip used on %d line%s" % (len(rb), "" if len(rb) == 1 else "s"),
                "barstate.isrealtime, barstate.isnew, barstate.isconfirmed and varip can make the "
                "script behave differently live than on history (for example a branch that only runs "
                "live, or a value that survives in-candle runs only live). Not wrong by itself; read "
                "these lines if live differs from the backtest.",
                OrderedDict([("lines", [OrderedDict([("line", a), ("code", b)]) for a, b in rb[:30]])]))
    return n_calls


# --------------------------------------------------------------------------
# properties checklist
# --------------------------------------------------------------------------
def properties_checklist(res, props_rows):
    items = [
        "Script execution (older name: Recalculate): only 'On bar close' should be ticked. "
        "'On order fill' (older: 'After order is filled') runs the script again inside a candle "
        "after each fill; on history it then uses TradingView's assumed in-candle prices (open, high, "
        "low, close), so it can fill at the exact high or low. 'On history bar tick' (a newer option) "
        "as its name says runs the script inside historical candles; those in-candle prices are "
        "simulated, most likely the same 4-price path, so the same applies - check TradingView's help "
        "for your version. 'On realtime bar tick' (older: 'On every tick') does not change history: "
        "live the script then runs on every price update while history ran once per candle, so live "
        "and history behave differently.",
        "Bar detalization / Bar Magnifier: use the finest level available, so stops, targets and "
        "trailing stops are tested on real prices inside each candle instead of the 4-price guess.",
        "Order execution delay, Limit order execution, slippage and commission: these change fills. "
        "A backtest with no delay, no slippage and no commission is optimistic.",
    ]
    ev = OrderedDict([("check_by_hand", items)])
    if props_rows:
        ev["properties_sheet_rows"] = props_rows[:30]
    res.add("PROPERTIES_CHECKLIST", "INFO",
            "Check the strategy's Properties by hand",
            "Open the strategy's Settings > Properties in TradingView and check: (1) " + items[0] +
            " (2) " + items[1] + " (3) " + items[2] + " These option names are as of the TradingView "
            "version this tool was written for (late 2026) and may differ in yours; look for the "
            "closest wording.", ev)


# --------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------
def _ev_val(v, depth=0):
    """Compact one-line text for an evidence value, or None if it needs bullets."""
    if isinstance(v, float):
        return fmt_num(v)
    if isinstance(v, (list, tuple)):
        if not v:
            return "[]"
        more = " ... (%d more)" % (len(v) - EX_LIMIT) if len(v) > EX_LIMIT else ""
        if all(not isinstance(x, (dict, list, tuple)) for x in v):
            if depth == 0 and any(len(str(x)) > 80 for x in v):
                return None
            s = ", ".join(_ev_val(x, depth + 1) for x in v[:EX_LIMIT]) + more
            return s if depth == 0 else "[" + s + "]"
        if depth > 0:
            return "[" + "; ".join(_ev_val(x, depth + 1) for x in v[:5]) + \
                (" ... (%d more)" % (len(v) - 5) if len(v) > 5 else "") + "]"
        return None
    if isinstance(v, dict):
        if depth > 0 or all(not isinstance(x, (dict, list, tuple)) for x in v.values()):
            s = ", ".join("%s=%s" % (k, _ev_val(x, depth + 1)) for k, x in list(v.items())[:15])
            return s if depth <= 1 else "{" + s + "}"
        return None
    return str(v)


def render_evidence(ev):
    out = []
    for k, v in ev.items():
        s = _ev_val(v)
        if s is not None:
            out.append("- %s: %s" % (k, s[:400]))
        elif isinstance(v, (list, tuple)):
            out.append("- %s:" % k)
            for x in v[:EX_LIMIT]:
                xs = _ev_val(x, 1)
                out.append("  - %s" % (xs if xs is not None else str(x))[:400])
            if len(v) > EX_LIMIT:
                out.append("  - ... (%d more)" % (len(v) - EX_LIMIT))
        elif isinstance(v, dict):
            out.append("- %s:" % k)
            for kk, vv in list(v.items())[:15]:
                vs = _ev_val(vv, 1)
                out.append("  - %s: %s" % (kk, (vs if vs is not None else str(vv))[:400]))
    return out


VERDICT_TEXT = {
    "FAIL": "FAIL: this backtest most likely uses prices or information you cannot have live.",
    "WARN": "WARN: live results may differ from this backtest.",
    "PASS": "PASS: no sign of look-ahead in what was checked.",
}


def render_markdown(res, inputs):
    c = res.counts()
    v = res.verdict()
    L = ["# Look-ahead check report", ""]
    para = "**%s**" % VERDICT_TEXT[v]
    if v == "FAIL":
        para += (" %d finding(s) show signs of fills or values that are not reachable live, and %d more "
                 "could make live results differ. Some findings are worked out from the exported numbers "
                 "rather than seen directly; each one says how. Start with the FAIL items below; the "
                 "backtest's profit cannot be trusted until they are explained or fixed."
                 % (c["FAIL"], c["WARN"]))
    elif v == "WARN":
        para += (" Nothing proves look-ahead, but %d finding(s) show ways in which live trading can "
                 "differ from the backtest. Read them before trusting the backtest." % c["WARN"])
    else:
        para += (" This does not prove the strategy is safe or profitable; it only means these checks "
                 "found nothing.")
    if res.not_checked:
        para += " Not checked: " + "; ".join(x.split(":")[0] for x in res.not_checked[:6]) + "."
    L += [para, ""]
    L.append("Findings: %d FAIL, %d WARN, %d INFO." % (c["FAIL"], c["WARN"], c["INFO"]))
    L.append("")
    items = res.sorted_items()
    num = 0
    for sev, head in (("FAIL", "FAIL - not reachable live"), ("WARN", "WARN - live may differ"),
                      ("INFO", "INFO - for reference")):
        group = [d for d in items if d["severity"] == sev]
        if not group:
            continue
        L += ["## %s" % head, ""]
        for d in group:
            num += 1
            L.append("### %d. %s" % (num, d["title"]))
            meta = "`%s` (%s)" % (d["id"], d["severity"])
            if d.get("column"):
                meta += " - column: %s" % d["column"]
            L += [meta, "", "**What it means / what to do:** " + d["detail"], ""]
            evl = render_evidence(d["evidence"])
            if evl:
                L += ["Evidence:"] + evl + [""]
    L += ["## Not checked", ""]
    for x in res.not_checked or ["(everything that applies to the given inputs was checked)"]:
        L.append("- " + x)
    L += ["", "## Inputs", ""]
    for k, val in inputs.items():
        if val is not None:
            L.append("- %s: %s" % (k, val))
    L += ["", "Row numbers are 0-based data rows of the chart export (after sorting by time). "
          "This tool reads exports; it does not run TradingView, and it says nothing about whether "
          "a strategy is profitable.", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("%s: error: %s\n" % (self.prog, message))
        sys.exit(3)


def build_parser():
    p = _Parser(prog="lookahead_check.py",
                description="Check a TradingView strategy backtest for look-ahead, in-candle "
                            "calculation on history, repainting and history-vs-live behaviour changes.")
    p.add_argument("--chart", help="chart export CSV (Export chart data)")
    p.add_argument("--chart-after", dest="chart_after",
                   help="second chart export of the same chart, taken after reloading the page")
    p.add_argument("--trades", help="Strategy Tester list of trades (CSV or XLSX)")
    p.add_argument("--pine", help="Pine source file (.pine)")
    p.add_argument("--live-from", dest="live_from",
                   help='wall-clock time the chart went live, e.g. "2026-12-12 23:40" '
                        "(same time zone as the export's times)")
    p.add_argument("--tick", type=float, help="price tick (default: estimated from the prices)")
    p.add_argument("--slip-ticks", dest="slip_ticks", type=float, default=1.0,
                   help="slippage in ticks allowed when matching fills to prices (default 1)")
    p.add_argument("--qty-step", dest="qty_step", type=float, default=0.001,
                   help="quantity step of the symbol (default 0.001)")
    p.add_argument("--atr-len", dest="atr_len", type=int, default=14, help="ATR length (default 14)")
    p.add_argument("--sl-mult", dest="sl_mult", type=float, default=1.0, help="stop = ATR x this (default 1)")
    p.add_argument("--tp-mult", dest="tp_mult", type=float, default=3.0, help="target = ATR x this (default 3)")
    p.add_argument("--json", dest="json_out", help="write the findings as JSON to this file")
    p.add_argument("--out", help="also write the Markdown report to this file")
    p.add_argument("--quiet", action="store_true", help="do not print the report")
    return p


def run(opts):
    if not (opts.chart or opts.trades or opts.pine):
        raise InputError("give at least one of --chart, --trades, --pine")
    if opts.chart_after and not opts.chart:
        raise InputError("--chart-after needs --chart (the first export)")
    if opts.tick is not None and opts.tick <= 0:
        raise InputError("--tick must be positive")
    if opts.qty_step <= 0:
        raise InputError("--qty-step must be positive")
    if opts.atr_len < 1:
        raise InputError("--atr-len must be at least 1")
    live = None
    if opts.live_from:
        live = parse_dt(opts.live_from)
        if live is None:
            raise InputError('cannot read --live-from %r; use "YYYY-MM-DD HH:MM"' % opts.live_from)
    for pth in (opts.chart, opts.chart_after, opts.trades, opts.pine):
        if pth and not os.path.isfile(pth):
            raise InputError("file not found: %s" % pth)

    res = Findings()
    ch = load_chart(opts.chart) if opts.chart else None
    ch2 = load_chart(opts.chart_after) if opts.chart_after else None
    trades = info = None
    if opts.trades:
        trades, info = load_trades(opts.trades)

    raw = []
    if ch:
        raw += ch.raw_prices
    if trades:
        for t in trades:
            for f in (t["entry"], t["exit"]):
                if f and f["price_raw"] is not None:
                    raw.append(f["price_raw"])
    if opts.tick:
        tick, tick_src = opts.tick, "given with --tick"
    else:
        tick = estimate_tick(raw)
        tick_src = "estimated from the price decimals"

    live_row = live_label = live_source = None
    guard = None
    guard_counts = None
    if ch:
        user_row = None
        if live is not None:
            user_row = first_live_row(ch, live)
            if user_row is None or user_row == 0:
                res.nc("--live-from %s is outside the chart export, so the live split was not tested"
                       % opts.live_from)
                user_row = None
            else:
                live_row, live_label, live_source = user_row, fmt_wall(ch.wall[user_row]), "--live-from"
        # the Guard rows of the Update 2 strategies: without --live-from, the
        # first candle calculated live is the split
        guard = find_guard_rows(ch)
        g_first, g_count = guard_first_live_row(ch, guard) if guard else (None, None)
        if user_row is None and g_first is not None and g_first > 0:
            live_row, live_label, live_source = g_first, fmt_wall(ch.wall[g_first]), GUARD_LIVE_TITLE
        check_data(ch, tick, tick_src, live, res, live_row, live_source)
        classes = classify_columns(ch, guard)
        check_columns(ch, classes, res)
        if guard:
            check_guard_summary(ch, guard, res)
            if guard.col("live") is not None:
                check_guard_live_split(ch, guard, g_first, g_count, user_row,
                                       live_label if user_row is not None else None,
                                       live is not None, res)
        check_behaviour(ch, classes, live_row, live_label, res, guard, live_source)
        check_level_close(ch, classes, tick, res)
        s3_pairs = check_s3(ch, opts, tick, live_row, res)
        check_frozen_spread(ch, classes, tick, res, s3_pairs or ())
        if guard:
            hist_rows, live_rows = guard_row_sets(ch, guard)
            check_guard_calcs(ch, guard, hist_rows, live_rows, res)
            guard_counts = check_guard_fills(ch, guard, opts, tick or 0.0, res, trades is not None)
            check_guard_position(ch, guard, classes, hist_rows, live_rows, res)
            check_guard_equity(ch, guard, live_row, live_label, res)
        else:
            res.nc("Guard rows (Update 2): the export has no 'Guard: ...' columns, so the live split, "
                   "the fill prices and the calculations per candle could not be read from the chart "
                   "itself (the Update 2 strategies write them; GVLiveV2 cannot, it is at TradingView's "
                   "plot limit)")
        if live_row is None:
            if guard and guard.col("live") is not None:
                res.nc("Live split at a known time: no --live-from given and the Guard rows show no live "
                       "candle, so only the most surprising split in each on/off column was tested")
            else:
                res.nc("Live split at a known time: no --live-from given, so only the most surprising "
                       "split in each on/off column was tested")
        if ch2:
            check_repaint(ch, ch2, classes, res, live_row, guard)
        else:
            res.nc("Repaint test (two exports): no --chart-after export given")
    else:
        res.nc("Chart checks (behaviour change, levels vs close, frozen stops, S3 equity): no --chart export given")
        res.nc("Repaint test (two exports): no chart exports given")
    if trades is not None:
        check_trades(trades, info, ch, opts, tick or 0.0, res)
        compare_guard_and_trades(trades, guard_counts, res)
    elif guard_counts is None:
        res.nc("Fill checks (exact high/low fills, same-candle trades, profit from suspect fills): "
               "no --trades export given")
    if opts.pine:
        check_pine(opts.pine, ch.interval if ch else None, res)
    else:
        res.nc("Pine source scan (lookahead, lower/higher timeframe requests, timenow): no --pine file given")
    properties_checklist(res, (info or {}).get("properties_rows"))
    res.nc("TradingView itself: the tool reads exports and code; it does not run TradingView or see "
           "your Properties dialog")

    inputs = OrderedDict([
        ("chart", opts.chart), ("chart_after", opts.chart_after), ("trades", opts.trades),
        ("pine", opts.pine), ("live_from", opts.live_from), ("live_split", live_label),
        ("live_split_source", live_source), ("tick", tick), ("tick_source", tick_src),
        ("slip_ticks", opts.slip_ticks), ("qty_step", opts.qty_step), ("atr_len", opts.atr_len),
        ("sl_mult", opts.sl_mult), ("tp_mult", opts.tp_mult)])
    return res, inputs


def main(argv=None):
    opts = build_parser().parse_args(argv)
    try:
        res, inputs = run(opts)
    except InputError as e:
        sys.stderr.write("lookahead_check: %s\n" % e)
        return 3
    md = render_markdown(res, inputs)
    doc = OrderedDict([
        ("tool", TOOL), ("version", VERSION), ("inputs", inputs), ("verdict", res.verdict()),
        ("counts", res.counts()), ("findings", res.sorted_items()), ("not_checked", res.not_checked)])
    try:
        if opts.json_out:
            with open(opts.json_out, "w", encoding="utf-8") as f:
                json.dump(clean_json(doc), f, indent=2, allow_nan=False)
                f.write("\n")
        if opts.out:
            with open(opts.out, "w", encoding="utf-8") as f:
                f.write(md)
    except OSError as e:
        sys.stderr.write("lookahead_check: cannot write output: %s\n" % e)
        return 3
    if not opts.quiet:
        sys.stdout.write(md)
        if not md.endswith("\n"):
            sys.stdout.write("\n")
    v = res.verdict()
    return 2 if v == "FAIL" else 1 if v == "WARN" else 0


if __name__ == "__main__":
    sys.exit(main())
