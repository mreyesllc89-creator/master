#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
forward_check.py - reconcile a forward test with its backtest, order by order.

Three views of the same live window are lined up:

  B  the backtest, recalculated AFTER the window (Strategy Tester list of trades)
  L  what the strategy decided while it was live: the webhook log written by
     webhook_log.py and/or the Guard rows of a chart export (Update 2)
  F  what the exchange really filled (trade / fill history CSV)

and the P&L gap between the backtest and the account is split into its causes:
slippage, fees beyond the backtest's assumption, decisions that were not
executed, fills that no decision explains, and a residual.

Subcommands:
  reconcile  --backtest TRADES.csv [--live-log tv.jsonl] [--chart chart.csv]
             [--fills fills.csv] ... (this file)
  expect     what the next N trades should look like if the backtest is right
             (forward_check/expectation.py)

Standard library only (Python >= 3.8). The loaders of lookahead_check.py in the
same repository are reused. Nothing here runs TradingView: the tool reads
exports and logs.

Exit codes (both subcommands): 0 = TRACKS / USABLE, 1 = EARLY or warnings,
2 = DIVERGES / NO EDGE, 3 = input error (message on stderr starting with
"Input error:").
"""

import argparse
import datetime as _dt
import json
import math
import os
import re
import sys
from collections import Counter, OrderedDict

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
try:
    from lookahead_check import lookahead_check as lac
except ImportError:
    lac = None

try:
    import zoneinfo as _zoneinfo
except ImportError:          # Python 3.8
    _zoneinfo = None

TOOL = "forward_check reconcile"
VERSION = "1.0"
SEV_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}
EX_LIMIT = 20            # unmatched examples kept per list
ORDER_ROWS = 200         # rows of the Orders table in the markdown
MIN_SAMPLE = 20          # matched orders before the verdict stops being EARLY
_EPOCH0 = _dt.datetime(1970, 1, 1)
_UTC = _dt.timezone.utc
_LAC_MISSING = ("lookahead_check/lookahead_check.py must sit next to forward_check/ "
                "(same repository)")


class InputError(Exception):
    """Bad or unreadable input: reported on stderr, exit code 3."""


def _need_lac():
    if lac is None:
        raise InputError(_LAC_MISSING)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def to_num(v, decimal_comma=False):
    _need_lac()
    return lac.to_num(v, decimal_comma)


def fnum(x, nd=4):
    """Short text of a number for the report."""
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return str(x)
    if not isinstance(x, float) or not math.isfinite(x):
        return str(x) if not isinstance(x, float) else "n/a"
    if x == 0:
        return "0"
    if abs(x) >= 1:
        s = ("%." + str(nd) + "f") % x
        return s.rstrip("0").rstrip(".") if "." in s else s
    s = ("%." + str(max(nd, 6)) + "f") % x
    s = s.rstrip("0").rstrip(".")
    return s if s not in ("", "-0", "0") else "%.3g" % x


def fmt_pct(x, nd=1):
    return "n/a" if x is None else ("%." + str(nd) + "f%%") % (100.0 * x)


def ratio(a, b):
    return None if not b else a / float(b)


def mean(vals):
    return sum(vals) / float(len(vals)) if vals else None


def median(vals):
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def percentile(vals, p):
    """Linear-interpolated percentile (p in 0..1) or None."""
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return None
    if n == 1:
        return s[0]
    k = (n - 1) * p
    f = int(math.floor(k))
    c = min(f + 1, n - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def rnd(x, nd=6):
    if x is None or isinstance(x, bool):
        return x
    if isinstance(x, float):
        return round(x, nd) if math.isfinite(x) else None
    return x


def iso_utc(t):
    """UTC ISO text of epoch seconds, e.g. 2026-12-16T23:40:03Z."""
    if t is None:
        return None
    d = _EPOCH0 + _dt.timedelta(seconds=round(float(t)))
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def human_utc(t):
    if t is None:
        return "n/a"
    d = _EPOCH0 + _dt.timedelta(seconds=round(float(t)))
    return d.strftime("%Y-%m-%d %H:%M:%S") + " UTC"


def human_tf(tf):
    tf = int(round(tf))
    if tf % 86400 == 0:
        return "%dD" % (tf // 86400)
    if tf % 3600 == 0:
        return "%dh" % (tf // 3600)
    if tf % 60 == 0:
        return "%dm" % (tf // 60)
    return "%ds" % tf


def floor_bar(t, tf):
    """Open time (UTC s) of the bar that holds t: floored to the TF grid from
    midnight UTC (odd TFs that do not divide a day use this rule too)."""
    return math.floor(float(t) / tf) * tf


def exec_time_of(bar_open, tf, fill_mode):
    return bar_open + tf if fill_mode == "close" else bar_open


def sign(x):
    return 1 if x > 0 else -1 if x < 0 else 0


def prices_within(a, b, tick, ticks=1.0):
    """True when two prices are equal within `ticks` ticks (or exactly, allowing
    float noise, when no tick is known). Unknown prices count as equal."""
    if a is None or b is None:
        return True
    if tick:
        return abs(a - b) <= ticks * tick * (1.0 + 1e-9) + 1e-12
    return abs(a - b) <= 1e-9 * max(abs(a), abs(b), 1.0)


def clean_json(o):
    """JSON-safe copy: no NaN/inf, no datetime objects."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return OrderedDict((str(k), clean_json(v)) for k, v in o.items())
    if isinstance(o, (list, tuple)):
        return [clean_json(v) for v in o]
    if isinstance(o, _dt.datetime):
        return o.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(o, (str, int, bool)) or o is None:
        return o
    return str(o)


# --------------------------------------------------------------------------
# clocks
# --------------------------------------------------------------------------
_OFF_RE = re.compile(r"^(?:UTC|GMT)?\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?$", re.I)


def parse_offset(text):
    """Seconds east of UTC from '+HH:MM', '-0500', 'UTC+8', 'Z'; None if not an offset."""
    t = str(text).strip()
    if t.upper() in ("Z", "UTC", "GMT", "+0", "-0", "0"):
        return 0
    m = _OFF_RE.match(t)
    if not m:
        return None
    h = int(m.group(2))
    mi = int(m.group(3) or 0)
    if h > 14 or mi > 59:
        return None
    s = h * 3600 + mi * 60
    return -s if m.group(1) == "-" else s


def offset_text(seconds):
    s = int(round(seconds))
    sgn = "-" if s < 0 else "+"
    s = abs(s)
    return "%s%02d:%02d" % (sgn, s // 3600, (s % 3600) // 60)


class Clock(object):
    """A wall clock: a fixed UTC offset or an IANA zone (DST-aware)."""

    def __init__(self, name, offset=None, zone=None, source="given"):
        self.name = name
        self.offset = offset
        self.zone = zone
        self.source = source

    def epoch(self, naive):
        """UTC epoch seconds of a naive wall-clock datetime (an aware one is
        converted with its own offset)."""
        if naive.tzinfo is not None:
            return naive.timestamp()
        if self.zone is not None:
            return naive.replace(tzinfo=self.zone).timestamp()
        return (naive - _EPOCH0).total_seconds() - self.offset

    def offset_at(self, epoch):
        if self.zone is not None:
            d = _dt.datetime.fromtimestamp(epoch, _UTC).astimezone(self.zone)
            return d.utcoffset().total_seconds()
        return self.offset

    def label(self):
        if self.zone is not None:
            return "%s (IANA zone, daylight saving handled)" % self.name
        return "UTC" if self.offset == 0 else "UTC%s" % offset_text(self.offset)


def make_clock(text, flag):
    off = parse_offset(text)
    if off is not None:
        return Clock(offset_text(off), offset=off)
    if _zoneinfo is not None:
        try:
            return Clock(str(text).strip(), zone=_zoneinfo.ZoneInfo(str(text).strip()))
        except Exception:
            pass
        raise InputError("cannot read %s %r: use an IANA name such as America/New_York or an offset "
                         "such as -05:00" % (flag, text))
    raise InputError("cannot read %s %r: this Python has no zoneinfo, so give an offset such as -05:00"
                     % (flag, text))


UTC_CLOCK = Clock("UTC", offset=0, source="default")

# common zones used to warn when a FIXED offset spans a daylight-saving change
_DST_ZONES = (
    "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles",
    "America/Toronto", "America/Halifax", "America/Anchorage", "America/Mexico_City",
    "America/Sao_Paulo", "America/Santiago", "Europe/London", "Europe/Lisbon", "Europe/Berlin",
    "Europe/Paris", "Europe/Madrid", "Europe/Rome", "Europe/Amsterdam", "Europe/Zurich",
    "Europe/Warsaw", "Europe/Athens", "Europe/Kiev", "Europe/Helsinki", "Asia/Jerusalem",
    "Asia/Tehran", "Australia/Sydney", "Australia/Melbourne", "Australia/Adelaide",
    "Pacific/Auckland",
)


def dst_note(clock, ws, we):
    """Text about daylight saving inside the window, or None."""
    if _zoneinfo is None or ws is None or we is None:
        return None
    if clock.zone is not None:
        o1, o2 = clock.offset_at(ws), clock.offset_at(we)
        if o1 != o2:
            return ("the window spans a daylight-saving change in %s (UTC%s to UTC%s); the zone "
                    "handles it" % (clock.name, offset_text(o1), offset_text(o2)))
        return None
    hits = []
    for name in _DST_ZONES:
        try:
            z = _zoneinfo.ZoneInfo(name)
        except Exception:
            continue
        o1 = _dt.datetime.fromtimestamp(ws, _UTC).astimezone(z).utcoffset().total_seconds()
        o2 = _dt.datetime.fromtimestamp(we, _UTC).astimezone(z).utcoffset().total_seconds()
        if o1 != o2 and clock.offset in (o1, o2):
            hits.append(name)
    if hits:
        return ("a fixed offset cannot follow a daylight-saving change, and the window spans one in "
                "zones that use UTC%s (e.g. %s): if the chart's zone is one of them, give "
                "--backtest-tz with that IANA name" % (offset_text(clock.offset), ", ".join(hits[:3])))
    return None


def parse_utc_text(v):
    """Epoch seconds of a UTC ISO text ('2026-12-16T23:40:00Z'), a text with an
    offset, a naive text taken as UTC, or an epoch number (s or ms); None if unreadable."""
    _need_lac()
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        f = float(v)
        return f / 1000.0 if abs(f) > 1e11 else f
    t = str(v).strip()
    if not t:
        return None
    if re.match(r"^-?\d+(\.\d+)?$", t):
        f = float(t)
        return f / 1000.0 if abs(f) > 1e11 else f
    d = lac.parse_dt(t)
    if d is None:
        return None
    if d.tzinfo is not None:
        return d.timestamp()
    return (d - _EPOCH0).total_seconds()


_UTC_SUFFIX_RE = re.compile(r"\s*\(?(UTC|GMT)\)?\s*$", re.I)


def parse_wall_text(v, clock):
    """Epoch seconds of a time text in the given clock (an offset or 'Z' in the
    text wins; a trailing 'UTC'/'GMT' word means UTC); epoch numbers are taken
    as UTC."""
    _need_lac()
    if v is None:
        return None
    t = str(v).strip()
    if not t:
        return None
    if re.match(r"^-?\d+(\.\d+)?$", t):
        f = float(t)
        return f / 1000.0 if abs(f) > 1e11 else f
    m = _UTC_SUFFIX_RE.search(t)
    if m and len(t) > m.start():
        t = t[:m.start()].strip()
        clock = UTC_CLOCK
    d = lac.parse_dt(t)
    if d is None:
        return None
    return clock.epoch(d)


def parse_tv_interval(text):
    """TradingView {{interval}} text to seconds: '10' (minutes), '240', 'D', 'W', '30S'."""
    if text is None:
        return None
    t = str(text).strip().upper()
    if not t:
        return None
    m = re.match(r"^(\d+)?\s*([SHDWM])?$", t)
    if not m:
        return None
    n = int(m.group(1)) if m.group(1) else 1
    unit = m.group(2)
    if unit is None:
        return n * 60
    return n * {"S": 1, "H": 3600, "D": 86400, "W": 604800, "M": 2592000}[unit]


# --------------------------------------------------------------------------
# order events
# --------------------------------------------------------------------------
_STOP_RE = re.compile(r"(?<![a-z])sl(?![a-z])|stop", re.I)
_TARGET_RE = re.compile(r"(?<![a-z])tp(?![a-z])|target|take", re.I)
_SIGNAL_RE = re.compile(r"close|exit|signal|rev", re.I)


def classify_exit(signal, type_text=None):
    """'stop' | 'target' | 'signal' | 'other' from an exit's signal text (the
    order id / comment), falling back to the row's type text."""
    for t in (signal, type_text):
        t = (t or "").strip()
        if not t:
            continue
        if _STOP_RE.search(t):
            return "stop"
        if _TARGET_RE.search(t):
            return "target"
        if _SIGNAL_RE.search(t):
            return "signal"
        return "other"
    return "other"


def make_event(view, kind, side, bar_open, exec_time, price, qty, fired=None, trade_refs=None,
               exit_kind=None, raw=None):
    return {"view": view, "kind": kind, "side": side, "bar_open": bar_open, "exec_time": exec_time,
            "fired": fired, "price": price, "qty": qty, "trade_refs": list(trade_refs or []),
            "exit_kind": exit_kind, "raw": raw if raw is not None else {}}


def event_json(e, tick=None):
    d = OrderedDict()
    d["view"] = e["view"]
    d["kind"] = e["kind"]
    d["side"] = e["side"]
    d["bar_open"] = iso_utc(e["bar_open"])
    d["exec_time"] = iso_utc(e["exec_time"])
    if e.get("fired") is not None:
        d["fired"] = iso_utc(e["fired"])
    d["price"] = rnd(e["price"], 8)
    d["qty"] = rnd(e["qty"], 8)
    if e.get("exit_kind"):
        d["exit_kind"] = e["exit_kind"]
    if e.get("trade_refs"):
        d["trades"] = [str(x) for x in e["trade_refs"]]
    for k in ("fee", "pnl", "direction"):
        if e.get(k) is not None:
            d[k] = rnd(e[k], 8) if not isinstance(e[k], str) else e[k]
    return d


def event_text(e):
    """One line for an unmatched list."""
    bits = [human_utc(e["exec_time"] if e["exec_time"] is not None else e["bar_open"]),
            e["kind"] or "?", e["side"] or "?"]
    if e.get("price") is not None:
        bits.append("@ " + fnum(e["price"], 8))
    if e.get("qty") is not None:
        bits.append("qty " + fnum(e["qty"], 8))
    if e.get("exit_kind"):
        bits.append("(" + e["exit_kind"] + ")")
    if e.get("trade_refs"):
        bits.append("trade " + "/".join(str(x) for x in e["trade_refs"]))
    return " ".join(bits)


# ---- B: the backtest ------------------------------------------------------
def b_fill_epoch(fill, clock):
    t = fill.get("time")
    if t is None:
        return None
    return clock.epoch(t)


def build_b_events(trades, clock, tf, fill_mode, tick=None):
    """Order events of the backtest's trades (all of them; the window filter
    comes later). Rows of one ORDER (several trades exited or entered by one
    order on the same bar: pyramiding, split trades) are merged first, then
    reversals (exit + opposite entry on one bar at the same price)."""
    evs = []
    skipped = Counter()
    for ti, tr in enumerate(trades):
        direction = tr.get("side")
        for role, fill in (("entry", tr.get("entry")), ("exit", tr.get("exit"))):
            if fill is None:
                continue
            if role == "exit" and (tr.get("open") or (fill.get("signal") or "").strip().lower() == "open"):
                continue
            if fill.get("time") is None:
                skipped["fills without a time"] += 1
                continue
            if fill.get("price") is None:
                skipped["fills without a price"] += 1
                continue
            d = direction or fill.get("side")
            if d not in ("long", "short"):
                skipped["fills whose direction (long/short) is unreadable"] += 1
                continue
            buy = (d == "long") == (role == "entry")
            t = b_fill_epoch(fill, clock)
            bar = floor_bar(t, tf)
            qty = fill.get("qty") if fill.get("qty") is not None else tr.get("qty")
            ev = make_event("B", role, "buy" if buy else "sell", bar, exec_time_of(bar, tf, fill_mode),
                            fill["price"], abs(qty) if qty is not None else None,
                            trade_refs=[tr.get("num")],
                            exit_kind=classify_exit(fill.get("signal"), fill.get("type")) if role == "exit" else None,
                            raw={"time": fill.get("time_raw"), "signal": fill.get("signal"),
                                 "type": fill.get("type")})
            ev["direction"] = d
            ev["trade_idx"] = ti
            ev["opens"] = [ti] if role == "entry" else []
            ev["closes"] = [ti] if role == "exit" else []
            ev["signal"] = (fill.get("signal") or "").strip()
            evs.append(ev)
    evs.sort(key=lambda e: (e["bar_open"], 0 if e["kind"] == "exit" else 1, e.get("trade_idx") or 0))
    evs = merge_same_order(evs)
    return merge_reversals(evs, tick=tick), skipped


def merge_same_order(evs):
    """Rows of the list of trades that belong to ONE order: the same bar, buy/sell
    side, kind, direction and signal text (a close_all over two pyramided
    entries, or one entry split into several trades for partial exits).
    TradingView sends one alert and the exchange fills one order for them, so
    they become one event: qty summed, price quantity-weighted, every trade kept."""
    groups = OrderedDict()
    for e in evs:
        key = (e["bar_open"], e["side"], e["kind"], e.get("direction"), (e.get("signal") or "").lower())
        groups.setdefault(key, []).append(e)
    out = []
    for g in groups.values():
        if len(g) == 1:
            out.append(g[0])
            continue
        e0 = g[0]
        qtys = [x["qty"] for x in g]
        q = sum(qtys) if all(x is not None for x in qtys) else None
        if q and all(x["price"] is not None for x in g):
            price = sum(x["price"] * x["qty"] for x in g) / q
        else:
            price = e0["price"]
        r = make_event(e0["view"], e0["kind"], e0["side"], e0["bar_open"], e0["exec_time"], price, q,
                       fired=e0.get("fired"), trade_refs=[t for x in g for t in x["trade_refs"]],
                       exit_kind=e0.get("exit_kind"),
                       raw={"orders_merged": len(g), "signal": e0.get("signal"),
                            "trades": [OrderedDict([("trade", "/".join(str(t) for t in x["trade_refs"])),
                                                    ("price", x["price"]), ("qty", x["qty"])]) for x in g]})
        r["direction"] = e0.get("direction")
        r["trade_idx"] = e0.get("trade_idx")
        r["opens"] = [t for x in g for t in x.get("opens", [])]
        r["closes"] = [t for x in g for t in x.get("closes", [])]
        r["signal"] = e0.get("signal")
        r["n_orders_merged"] = len(g)
        out.append(r)
    out.sort(key=lambda e: (e["bar_open"], 0 if e["kind"] == "exit" else 1, e.get("trade_idx") or 0))
    return out


def merge_reversals(evs, same_bar=True, gap=0.0, tick=None):
    """Merge an exit and an entry of the SAME buy/sell side that close one
    direction and open the other into one 'reverse' event (TradingView's
    reversal with pyramiding 0: one order of double quantity).
    same_bar=True (backtest rows): the two share the bar, their prices are equal
    within one tick (TradingView fills both legs of a reversal at one price) and,
    when both carry a signal text, the exit's text is the entry's id (TradingView
    labels the reversed trade's exit with the new entry's id). A stop exit and a
    new opposite entry on the same bar at different prices are two orders and
    stay two events.
    same_bar=False (exchange fills): the two are within `gap` seconds and their
    prices differ by at most 3 ticks or 0.25 bp (one order filled in two rows,
    Bitget style); two separate orders seconds apart at different prices stay
    two events. The merged price is quantity-weighted."""
    used = set()
    out = []
    n = len(evs)
    for i, e in enumerate(evs):
        if i in used:
            continue
        if e["kind"] != "exit":
            out.append(e)
            continue
        partner = None
        for j in range(i + 1, n):
            f = evs[j]
            if j in used or f["kind"] != "entry" or f["side"] != e["side"]:
                continue
            if same_bar:
                if f["bar_open"] != e["bar_open"]:
                    if f["bar_open"] > e["bar_open"]:
                        break
                    continue
                if e.get("trade_idx") is not None and f.get("trade_idx") == e.get("trade_idx"):
                    continue
                if e.get("direction") and f.get("direction") and e["direction"] == f["direction"]:
                    continue
                if not prices_within(e["price"], f["price"], tick, 1.0):
                    continue
                se, sf = (e.get("signal") or "").strip().lower(), (f.get("signal") or "").strip().lower()
                if se and sf and se != sf:
                    continue
            else:
                dt_ = (f["exec_time"] or 0) - (e["exec_time"] or 0)
                if dt_ > gap:
                    break
                if dt_ < -gap:
                    continue
                if e["price"] is not None and f["price"] is not None:
                    tol = max(3.0 * (tick or 0.0), 2.5e-5 * max(abs(e["price"]), abs(f["price"])))
                    if abs(e["price"] - f["price"]) > tol:
                        continue
            partner = j
            break
        if partner is None:
            out.append(e)
            continue
        f = evs[partner]
        used.add(partner)
        q = None
        if e["qty"] is not None and f["qty"] is not None:
            q = e["qty"] + f["qty"]
        elif e["qty"] is not None or f["qty"] is not None:
            q = (e["qty"] or 0) * 2 if f["qty"] is None else f["qty"] * 2
        price = f["price"] if f["price"] is not None else e["price"]
        if not same_bar and e["price"] is not None and f["price"] is not None and e["qty"] and f["qty"]:
            price = (e["price"] * e["qty"] + f["price"] * f["qty"]) / (e["qty"] + f["qty"])
        ex_t = f["exec_time"] if f["exec_time"] is not None else e["exec_time"]
        if not same_bar and e["exec_time"] is not None and f["exec_time"] is not None:
            ex_t = min(e["exec_time"], f["exec_time"])      # the order began filling with its first leg
        r = make_event(e["view"], "reverse", f["side"], f["bar_open"], ex_t, price, q,
                       fired=f.get("fired") if f.get("fired") is not None else e.get("fired"),
                       trade_refs=list(e["trade_refs"]) + list(f["trade_refs"]),
                       exit_kind=None, raw={"exit": e["raw"], "entry": f["raw"]})
        r["direction"] = f.get("direction")
        r["trade_idx"] = f.get("trade_idx")
        r["opens"] = list(f.get("opens", []))
        r["closes"] = list(e.get("closes", []))
        r["signal"] = f.get("signal")
        if e.get("n_orders_merged") or f.get("n_orders_merged"):
            r["n_orders_merged"] = (e.get("n_orders_merged") or 1) + (f.get("n_orders_merged") or 1)
        r["merged_reversal"] = True
        for k in ("fee", "pnl", "realized_calc"):
            if e.get(k) is not None or f.get(k) is not None:
                r[k] = (e.get(k) or 0.0) + (f.get(k) or 0.0)
        if e.get("n_rows") or f.get("n_rows"):
            r["n_rows"] = (e.get("n_rows") or 1) + (f.get("n_rows") or 1)
        out.append(r)
    out.sort(key=lambda x: (x["bar_open"], x["exec_time"] if x["exec_time"] is not None else 0))
    return out


# ---- L: the webhook log -------------------------------------------------------
def load_webhook(path):
    """(records, skipped) of a JSON-lines file written by webhook_log.py. Each
    record is (wrapper dict, alert body dict); a line that is itself an alert
    body (has an 'action' key) is accepted too."""
    _need_lac()
    text = lac.read_text(path)
    recs = []
    skipped = Counter()
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            rec = json.loads(s)
        except ValueError:
            skipped["lines that are not JSON"] += 1
            continue
        if not isinstance(rec, dict):
            skipped["lines that are not a JSON object"] += 1
            continue
        body = rec.get("body")
        if isinstance(body, dict):
            recs.append((rec, body))
        elif "action" in rec and "body" not in rec:
            recs.append(({}, rec))
        elif "raw" in rec:
            skipped["alerts whose text was not JSON (raw)"] += 1
        else:
            skipped["lines without an alert body"] += 1
    return recs, skipped


def _norm_pos(v):
    t = str(v or "").strip().lower()
    if t in ("long", "short", "flat"):
        return t
    return None


def kind_from_positions(prev, pos):
    if prev is None or pos is None:
        if pos == "flat":
            return "exit"
        if pos in ("long", "short") and prev is None:
            return None
        return None
    if prev == "flat" and pos in ("long", "short"):
        return "entry"
    if prev in ("long", "short") and pos == "flat":
        return "exit"
    if prev in ("long", "short") and pos in ("long", "short") and prev != pos:
        return "reverse"
    if prev == pos and prev in ("long", "short"):
        return "entry"            # adds to a position (pyramiding) or partial exit
    return None


def build_l_webhook_events(recs, tf, fill_mode, symbol=None):
    """Order events of the webhook alerts (one alert = one order fill in the
    broker emulator). Alerts of other tickers are skipped when --symbol is
    given. Returns (events, skipped, intervals Counter, tickers Counter)."""
    evs = []
    skipped = Counter()
    intervals = Counter()
    tickers = Counter()
    seen = []
    for rec, body in recs:
        ticker = str(body.get("ticker") or "").strip()
        if ticker:
            tickers[ticker] += 1
        if symbol and ticker and str(symbol).lower() not in ticker.lower():
            skipped["alerts of other tickers (--symbol %s)" % symbol] += 1
            continue
        if body.get("interval") not in (None, ""):
            intervals[str(body.get("interval")).strip()] += 1
        action = str(body.get("action") or "").strip().lower()
        side = "buy" if action in ("buy", "long") else "sell" if action in ("sell", "short") else None
        if side is None:
            skipped["alerts without a buy/sell action"] += 1
            continue
        bt = parse_utc_text(body.get("bar_time"))
        fired = parse_utc_text(body.get("fired"))
        if fired is None:
            fired = parse_utc_text(rec.get("received"))
        if bt is None and fired is None:
            skipped["alerts without a readable bar_time or fired time"] += 1
            continue
        qty = to_num(body.get("contracts"))
        price = to_num(body.get("price"))
        prev, pos = _norm_pos(body.get("prev_position")), _norm_pos(body.get("position"))
        kind = kind_from_positions(prev, pos)
        if kind == "entry" and prev == pos:
            # same direction before and after: a partial exit shrinks the size
            ps, cs = to_num(body.get("prev_position_size")), to_num(body.get("position_size"))
            if ps is not None and cs is not None and abs(cs) < abs(ps):
                kind = "exit"
        if bt is not None:
            bar = floor_bar(bt, tf)
        else:
            bar = floor_bar(fired - (tf if fill_mode == "close" else 0), tf)
        exec_time = fired if fired is not None else exec_time_of(bar, tf, fill_mode)
        # a duplicate alert (TradingView can fire twice) repeats the whole body:
        # the position sizes before and after are the same too. Two separate
        # orders on one bar (pyramiding) move the position size on.
        key = (ticker.lower(), bar, side, kind, qty, price, to_num(body.get("position_size")),
               to_num(body.get("prev_position_size")))
        dup = False
        for k2, t2 in seen:
            if k2 == key and abs((fired or exec_time) - t2) <= max(600.0, tf):
                dup = True
                break
        if dup:
            skipped["duplicate alerts (same bar, side, quantity, price and position sizes within one bar)"] += 1
            continue
        seen.append((key, fired or exec_time))
        text = " ".join(str(body.get(k) or "") for k in ("id", "comment"))
        ev = make_event("L", kind, side, bar, exec_time, price, abs(qty) if qty is not None else None,
                        fired=fired, exit_kind=classify_exit(text) if kind == "exit" else None,
                        raw={"id": body.get("id"), "comment": body.get("comment"),
                             "position": body.get("position"), "prev_position": body.get("prev_position"),
                             "bar_time": body.get("bar_time"), "fired": body.get("fired"),
                             "ticker": body.get("ticker"), "price_text": body.get("price")})
        ev["source"] = "webhook"
        ev["signal"] = str(body.get("id") or "").strip()
        evs.append(ev)
    evs.sort(key=lambda e: (e["bar_open"], e["exec_time"] if e["exec_time"] is not None else 0))
    evs = merge_same_live_orders(evs)
    return evs, skipped, intervals, tickers


def merge_same_live_orders(evs):
    """Alerts of the same ticker, bar, side, kind and order id are the legs of
    one order (pyramiding exits with one id, an entry filled by TradingView in
    several orders): one event, qty summed, price quantity-weighted, earliest
    fired."""
    groups = OrderedDict()
    for e in evs:
        key = (str(e["raw"].get("ticker") or "").lower(), e["bar_open"], e["side"], e["kind"],
               (e.get("signal") or "").lower())
        groups.setdefault(key, []).append(e)
    out = []
    for g in groups.values():
        if len(g) == 1:
            out.append(g[0])
            continue
        e0 = g[0]
        qtys = [x["qty"] for x in g]
        q = sum(qtys) if all(x is not None for x in qtys) else None
        price = (sum(x["price"] * x["qty"] for x in g) / q
                 if q and all(x["price"] is not None for x in g) else e0["price"])
        fired = min([x["fired"] for x in g if x.get("fired") is not None] or [None])
        r = make_event("L", e0["kind"], e0["side"], e0["bar_open"],
                       fired if fired is not None else e0["exec_time"], price, q, fired=fired,
                       exit_kind=e0.get("exit_kind"),
                       raw={"alerts_merged": len(g), "id": e0["raw"].get("id"), "ticker": e0["raw"].get("ticker"),
                            "legs": [OrderedDict([("price", x["price"]), ("qty", x["qty"]),
                                                  ("fired", x["raw"].get("fired"))]) for x in g]})
        r["source"] = "webhook"
        r["signal"] = e0.get("signal")
        r["n_orders_merged"] = len(g)
        out.append(r)
    out.sort(key=lambda e: (e["bar_open"], e["exec_time"] if e["exec_time"] is not None else 0))
    return out


# ---- L: the Guard rows of a chart export --------------------------------------------
def chart_epoch(ch, i, clock):
    """UTC epoch of candle i: the export's own offset when it has one, else the
    backtest clock (the export is in the chart's zone)."""
    if ch.time_kind in ("iso_offset", "unix"):
        return ch.epoch[i]
    return clock.epoch(ch.wall[i])


def build_l_chart_events(ch, guard, clock, tf, fill_mode, tick=None):
    """Order events read from the Guard rows of live candles (section 2.2).
    Quantities: an entry's is the change of the position size (a pyramiding
    add from 1 to 2 contracts is an order of 1), an exit's the size closed."""
    live_col = guard.col("live")
    ecol, xcol, pcol = guard.col("entry"), guard.col("exit"), guard.col("position")
    if live_col is None:
        raise InputError("chart export %s has no '%s' row, so live candles cannot be told from "
                         "history (export the chart with the Update 2 strategy on it)"
                         % (ch.path, lac.GUARD_LIVE_TITLE))
    if ecol is None and xcol is None:
        raise InputError("chart export %s has no Guard entry/exit price rows" % ch.path)
    live = ch.cols[live_col]
    E = ch.cols[ecol] if ecol else [None] * ch.n
    X = ch.cols[xcol] if xcol else [None] * ch.n
    P = ch.cols[pcol] if pcol else None
    evs = []
    n_live = 0
    for i in range(ch.n):
        if live[i] is None or live[i] < 0.5:
            continue
        n_live += 1
        ep, xp = E[i], X[i]
        if ep is None and xp is None:
            continue
        pos = (P[i] if P is not None and P[i] is not None else 0.0)
        prev = (P[i - 1] if P is not None and i > 0 and P[i - 1] is not None else 0.0)
        t = chart_epoch(ch, i, clock)
        bar = floor_bar(t, tf)
        ex = exec_time_of(bar, tf, fill_mode)
        raw = {"row": i, "time": ch.raw_time[i], "position_after": pos, "position_before": prev}
        flipped = prev != 0 and pos != 0 and sign(prev) != sign(pos)
        if ep is not None and xp is not None and flipped and prices_within(ep, xp, tick, 1.0):
            # one reversal order: the exit and the entry at one price
            ev = make_event("L", "reverse", "buy" if pos > 0 else "sell", bar, ex, ep,
                            abs(prev) + abs(pos), exit_kind=None, raw=raw)
            ev["source"] = "chart"
            evs.append(ev)
            continue
        if xp is not None:
            side = "sell" if prev > 0 else "buy" if prev < 0 else None
            if prev and pos and not flipped and abs(pos) < abs(prev):
                q = abs(prev) - abs(pos)          # partial exit
            else:
                q = abs(prev) if prev else None
            ev = make_event("L", "exit", side, bar, ex, xp, q, raw=raw)
            ev["source"] = "chart"
            evs.append(ev)
        if ep is not None:
            side = "buy" if pos > 0 else "sell" if pos < 0 else None
            if pos and prev and not flipped and abs(pos) > abs(prev):
                q = abs(pos) - abs(prev)          # pyramiding add
            else:
                q = abs(pos) if pos else None
            ev = make_event("L", "entry", side, bar, ex, ep, q, raw=raw)
            ev["source"] = "chart"
            evs.append(ev)
    evs.sort(key=lambda e: (e["bar_open"], 0 if e["kind"] == "exit" else 1))
    return evs, n_live


# ---- F: the exchange fills ---------------------------------------------------------
_FILL_KEYS = ("time", "symbol", "side", "price", "qty", "fee", "pnl", "order_id")


def _rx(p):
    return re.compile(p, re.I)


def _pick(header, rx, prefer=(), exclude=None, avoid=None):
    cands = [i for i, h in enumerate(header)
             if h and rx.search(h) and not (exclude is not None and exclude.search(h))]
    if not cands:
        return None
    for p in prefer:
        for i in cands:
            if p.search(header[i]):
                return i
    if avoid is not None:
        good = [i for i in cands if not avoid.search(header[i])]
        if good:
            return good[0]
    return cands[0]


def _pick_all(header, rx, prefer=(), exclude=None, avoid=None):
    """Every matching column, best first (the order _pick would try them in)."""
    cands = [i for i, h in enumerate(header)
             if h and rx.search(h) and not (exclude is not None and exclude.search(h))]
    out = []
    for p in prefer:
        for i in cands:
            if p.search(header[i]) and i not in out:
                out.append(i)
    if avoid is not None:
        out += [i for i in cands if i not in out and not avoid.search(header[i])]
    out += [i for i in cands if i not in out]
    return out


def _numeric_share(rows, i, dc=False, limit=300):
    """Share of the non-empty cells of column i (first `limit` rows) that read as numbers."""
    n = k = 0
    for r in rows[:limit]:
        if i >= len(r):
            continue
        c = str(r[i]).strip()
        if not c:
            continue
        n += 1
        if to_num(c, dc) is not None:
            k += 1
    return (k / float(n)) if n else 0.0


def auto_map_fills(header, rows=(), dc=False):
    """Column index per key (section 2.3), by header text; missing keys absent.
    The price and quantity columns must hold numbers on most rows (a Bybit
    'Contracts' column holds the symbol): the first candidate that does wins."""
    m = OrderedDict()
    m["time"] = _pick(header, _rx(r"time|date"), prefer=(_rx(r"utc"),),
                      avoid=_rx(r"update|modif|cancel|expir"))
    m["symbol"] = _pick(header, _rx(r"symbol|pair|futures|contract|instrument|market"),
                        prefer=(_rx(r"symbol|pair|instrument|market"), _rx(r"futures|contract(?!s)")),
                        exclude=_rx(r"contracts|value|notional|size|qty|quantity"))
    m["side"] = _pick(header, _rx(r"side|direction|type"),
                      prefer=(_rx(r"^\s*(side|direction)\s*$"), _rx(r"direction"), _rx(r"side")),
                      exclude=_rx(r"position\s*side|order\s*type|type\s*of\s*order|margin|time"))
    price_c = _pick_all(header, _rx(r"price"),
                        prefer=(_rx(r"avg|average|fill|exec|deal|trade"),),
                        avoid=_rx(r"trigger|order\s*price|mark|index|limit|stop"))
    qty_c = _pick_all(header, _rx(r"qty|quantity|amount|filled|size|contracts|volume"),
                      prefer=(_rx(r"qty|quantity"), _rx(r"filled"), _rx(r"size"), _rx(r"contracts"),
                              _rx(r"amount|volume")),
                      exclude=_rx(r"value|notional|usdt|total|quote|usd\b|\$|%|cum|order\s*qty|orig|price"))
    for key, cands in (("price", price_c), ("qty", qty_c)):
        chosen = None
        if rows:
            for i in cands:
                if _numeric_share(rows, i, dc) >= 0.5:
                    chosen = i
                    break
        if chosen is None and cands:
            chosen = cands[0]
        m[key] = chosen
    if m["symbol"] is None and rows:
        # Bybit-style: 'Contracts' holds the symbol (text, not numbers)
        for i, h in enumerate(header):
            if h and re.search(r"contracts", h, re.I) and i != m.get("qty") and _numeric_share(rows, i, dc) < 0.5:
                m["symbol"] = i
                break
    m["fee"] = _pick(header, _rx(r"fee|commission"),
                     exclude=_rx(r"asset|currency|coin|rate|%|token|type"))
    m["pnl"] = _pick(header, _rx(r"realized|realised|pnl|p&l|profit"),
                     exclude=_rx(r"%|percent|rate|unreal"))
    m["order_id"] = _pick(header, _rx(r"order.?id"), exclude=_rx(r"client|parent"))
    return OrderedDict((k, v) for k, v in m.items() if v is not None)


def parse_fills_map(text, header):
    """--fills-map 'time=Date(UTC),qty=Quantity' to {key: index}."""
    out = OrderedDict()
    if not text:
        return out
    low = [h.strip().lower() for h in header]
    for part in str(text).split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise InputError("--fills-map: each item is key=Header; got %r" % part)
        k, h = part.split("=", 1)
        k = k.strip().lower()
        if k not in _FILL_KEYS:
            raise InputError("--fills-map: unknown key %r (use one of %s)" % (k, ", ".join(_FILL_KEYS)))
        hl = h.strip().lower()
        if hl not in low:
            raise InputError("--fills-map: no column %r in the fills file. Header found: %s"
                             % (h.strip(), ", ".join(header)))
        out[k] = low.index(hl)
    return out


_SIDE_WORDS = (
    # (regex, buy/sell, position effect)
    (_rx(r"open\s*long|buy\s*(to\s*)?open|long\s*open"), "buy", "entry"),
    (_rx(r"close\s*short|buy\s*(to\s*)?close|short\s*close|cover"), "buy", "exit"),
    (_rx(r"open\s*short|sell\s*(to\s*)?open|short\s*open"), "sell", "entry"),
    (_rx(r"close\s*long|sell\s*(to\s*)?close|long\s*close"), "sell", "exit"),
)


def parse_side(text):
    """(buy|sell|None, entry|exit|None) from a side/direction cell."""
    t = str(text or "").strip().lower()
    if not t:
        return None, None
    for rx, side, eff in _SIDE_WORDS:
        if rx.search(t):
            return side, eff
    if re.search(r"\bbuy\b|\blong\b|\bbid\b", t):
        return "buy", None
    if re.search(r"\bsell\b|\bshort\b|\bask\b", t):
        return "sell", None
    if t in ("b", "l"):
        return "buy", None
    if t in ("s",):
        return "sell", None
    return None, None


def _header_row(rows):
    for i, r in enumerate(rows[:30]):
        cells = [str(c).strip() for c in r]
        if sum(1 for c in cells if c) >= 3:
            return i, cells
    return None, None


def load_fills(path, fills_map_text, symbol, clock_f, group_seconds, reversal_gap=5.0, tick=None):
    """Order fills of an exchange trade-history CSV: (events, info). Rows are
    fills; partial fills of one order are grouped; a close + open of the same
    side within `reversal_gap` seconds at one price becomes one 'reverse' event;
    the position effect comes from the side words, else a non-zero pnl (a
    closing fill), else from running the position (a zero pnl proves nothing:
    a scratch trade closes at 0)."""
    _need_lac()
    rows, delim = lac.read_csv(path)
    dc = delim == ";"
    hi, header = _header_row(rows)
    if header is None:
        raise InputError("cannot find a header row in the fills file %s" % path)
    data = rows[hi + 1:]
    m = auto_map_fills(header, data, dc)
    m.update(parse_fills_map(fills_map_text, header))
    missing = [k for k in ("time", "side", "price", "qty") if k not in m]
    if missing:
        raise InputError("cannot read the fills file %s: no %s column. Header found: %s. Name the "
                         "columns with --fills-map key=Header (keys: %s)"
                         % (path, "/".join(missing), ", ".join(header), ", ".join(_FILL_KEYS)))
    symbol_note = None
    if symbol and "symbol" not in m:
        symbol_note = ("--symbol %s ignored for the fills: the file has no symbol column (every row was "
                       "kept)" % symbol)
        symbol = None
    tick_hint = tick

    def cell(r, k):
        i = m.get(k)
        if i is None or i >= len(r):
            return None
        return r[i]

    fills = []
    skipped = Counter()
    symbols = Counter()
    for rn, r in enumerate(data):
        if not any(str(c).strip() for c in r):
            continue
        sym = str(cell(r, "symbol") or "").strip()
        if sym:
            symbols[sym] += 1
        if symbol and symbol.lower() not in sym.lower():
            skipped["rows of other symbols (--symbol %s)" % symbol] += 1
            continue
        t = parse_wall_text(cell(r, "time"), clock_f)
        if t is None:
            skipped["rows with an unreadable time"] += 1
            continue
        side, effect = parse_side(cell(r, "side"))
        if side is None:
            skipped["rows with an unreadable side"] += 1
            continue
        price = to_num(cell(r, "price"), dc)
        qty = to_num(cell(r, "qty"), dc)
        if price is None or qty is None or qty == 0:
            skipped["rows without a price or quantity"] += 1
            continue
        fee = to_num(cell(r, "fee"), dc) if "fee" in m else None
        pnl = to_num(cell(r, "pnl"), dc) if "pnl" in m else None
        oid = str(cell(r, "order_id") or "").strip() if "order_id" in m else ""
        fills.append({"t": t, "side": side, "effect": effect, "price": price, "qty": abs(qty),
                      "fee": abs(fee) if fee is not None else None, "pnl": pnl, "oid": oid,
                      "row": rn + hi + 2, "time_raw": cell(r, "time"), "side_raw": cell(r, "side"),
                      "price_raw": str(cell(r, "price")).strip()})
    if not fills:
        raise InputError("no usable fills in %s (%s). Header found: %s; columns used: %s. If a column was "
                         "taken for the wrong thing, name them with --fills-map key=Header (keys: %s)"
                         % (path, "; ".join("%d %s" % (v, k) for k, v in skipped.items()) or "empty",
                            ", ".join(header), ", ".join("%s=%s" % (k, header[i]) for k, i in m.items()),
                            ", ".join(_FILL_KEYS)))
    fills.sort(key=lambda f: f["t"])

    # partial fills -> order fills (a closing fill carries a realized P&L, an
    # opening one does not: rows that differ in that are two orders)
    orders = []
    for f in fills:
        g = orders[-1] if orders else None
        same = (g is not None and g["side"] == f["side"] and g["effect"] == f["effect"]
                and f["t"] - g["t_last"] <= group_seconds
                and (not g["oid"] or not f["oid"] or g["oid"] == f["oid"]))
        if same and "pnl" in m and g["pnl"] is not None and f["pnl"] is not None:
            if (g["pnl_first"] != 0) != (f["pnl"] != 0):
                same = False
        if same:
            q = g["qty"] + f["qty"]
            g["price"] = (g["price"] * g["qty"] + f["price"] * f["qty"]) / q
            g["qty"] = q
            g["t_last"] = f["t"]
            g["n_rows"] += 1
            if f["fee"] is not None:
                g["fee"] = (g["fee"] or 0.0) + f["fee"]
            if f["pnl"] is not None:
                g["pnl"] = (g["pnl"] or 0.0) + f["pnl"]
            g["oid"] = g["oid"] or f["oid"]
        else:
            g = dict(f)
            g["t_last"] = f["t"]
            g["n_rows"] = 1
            g["pnl_first"] = f["pnl"]
            orders.append(g)

    # position effect and realized P&L by position accounting
    pos = 0.0
    avg = None
    first = orders[0]
    note = None
    closing_first = first["effect"] == "exit" or (first["effect"] is None and (first["pnl"] or 0) != 0)
    if closing_first:
        pos = -first["qty"] if first["side"] == "buy" else first["qty"]
        avg = first["price"]
        note = ("the first fill closes a position opened before the file starts; the position "
                "accounting starts from that size")
    has_pnl = "pnl" in m
    for o in orders:
        sq = o["qty"] if o["side"] == "buy" else -o["qty"]
        new = pos + sq
        if o["effect"] is not None:
            kind = o["effect"]
            if kind == "entry" and pos != 0 and sign(new) not in (0, sign(pos)):
                kind = "reverse"
        elif has_pnl and o["pnl"] is not None and o["pnl"] != 0:
            kind = "reverse" if (pos != 0 and abs(sq) > abs(pos) + 1e-12) else "exit"
        else:
            # no side words and no realized P&L (or exactly 0, which a breakeven
            # exit also has): the running position decides
            if pos == 0:
                kind = "entry"
            elif sign(new) == sign(pos) and abs(new) > abs(pos):
                kind = "entry"
            elif new == 0 or sign(new) == sign(pos):
                kind = "exit"
            else:
                kind = "reverse"
        realized = 0.0
        if pos != 0 and sign(sq) != sign(pos) and avg is not None:
            closed = min(abs(sq), abs(pos))
            realized = (o["price"] - avg) * closed * sign(pos)
        if pos == 0 or sign(new) != sign(pos):
            avg = o["price"] if new != 0 else None
        elif abs(new) > abs(pos):
            avg = (avg * abs(pos) + o["price"] * abs(sq)) / abs(new) if avg is not None else o["price"]
        pos = new
        o["kind"] = kind
        o["realized_calc"] = realized

    evs = []
    for o in orders:
        ev = make_event("F", o["kind"], o["side"], floor_bar(o["t"], 60), o["t"], o["price"], o["qty"],
                        raw={"row": o["row"], "time": o["time_raw"], "side": o["side_raw"],
                             "order_id": o["oid"] or None})
        ev["fee"] = o["fee"]
        ev["pnl"] = o["pnl"]
        ev["realized_calc"] = o["realized_calc"]
        ev["n_rows"] = o["n_rows"]
        evs.append(ev)
    # the exchange's own price step, from the rows' text (a backtest of round
    # prices alone would suggest a far coarser step)
    tick_f = lac.estimate_tick([f["price_raw"] for f in fills])
    tick = min([x for x in (tick_hint, tick_f) if x]) if (tick_hint or tick_f) else None
    n_before = len(evs)
    evs = merge_reversals(evs, same_bar=False, gap=max(float(reversal_gap), 2.0 * group_seconds), tick=tick)
    info = OrderedDict([
        ("path", path), ("header", header), ("columns", OrderedDict((k, header[i]) for k, i in m.items())),
        ("rows", len(data)), ("fills", len(fills)), ("orders", len(evs)),
        ("partial_fill_groups", sum(1 for o in orders if o["n_rows"] > 1)),
        ("reversals_merged", n_before - len(evs)),
        ("skipped", OrderedDict(skipped)), ("symbols", OrderedDict(symbols.most_common(10))),
        ("symbol_note", symbol_note),
        ("has_fee", "fee" in m), ("has_pnl", has_pnl), ("decimal_comma", dc),
        ("position_note", note), ("end_position", pos), ("tick_f", tick_f),
        ("price_texts", [f["price_raw"] for f in fills])])
    return evs, info


# --------------------------------------------------------------------------
# matching
# --------------------------------------------------------------------------
def kind_penalty(k1, k2):
    """0 same kind, 1 compatible (a reverse against an entry/exit, or an unknown
    kind), None incompatible."""
    if k1 is None or k2 is None:
        return 1
    if k1 == k2:
        return 0
    if "reverse" in (k1, k2):
        return 1
    return None


def _dprice(a, b):
    if a.get("price") is None or b.get("price") is None:
        return float("inf")
    return abs(a["price"] - b["price"])


def cand_bl(b, l, tf):
    if l["side"] is not None and b["side"] != l["side"]:
        return None
    kp = kind_penalty(b["kind"], l["kind"])
    if kp is None:
        return None
    d = abs(l["bar_open"] - b["bar_open"])
    if d > tf / 2.0:
        return None
    return (kp, d, _dprice(b, l))


def cand_bl_one_off(b, l, tf):
    """Second pass: the same, one bar away (never the same bar)."""
    if l["side"] is not None and b["side"] != l["side"]:
        return None
    kp = kind_penalty(b["kind"], l["kind"])
    if kp is None:
        return None
    d = abs(l["bar_open"] - b["bar_open"])
    if d <= tf / 2.0 or d > 1.5 * tf:
        return None
    return (kp, d, _dprice(b, l))


def _f_window(ref_time, tf, before):
    return ref_time - before, ref_time + max(180.0, float(tf))


def cand_lf(l, f, tf):
    if l["side"] is not None and f["side"] != l["side"]:
        return None
    kp = kind_penalty(l["kind"], f["kind"])
    if kp is None:
        return None
    if l.get("fired") is not None:
        lo, hi = _f_window(l["fired"], tf, 5.0)
        ref = l["fired"]
    elif l.get("exec_time") is not None:
        lo, hi = _f_window(l["exec_time"], tf, 60.0)
        ref = l["exec_time"]
        if l.get("source") == "chart" and l["kind"] == "exit" and l.get("bar_open") is not None:
            # the chart cannot tell a stop from a signal exit, and a stop fills
            # anywhere inside its bar, not at the bar's expected fill time
            lo = min(lo, l["bar_open"] - 60.0)
    else:
        return None
    if not (lo <= f["exec_time"] <= hi):
        return None
    if l.get("qty") is not None and f.get("qty") is not None and l["qty"] > 0:
        if abs(f["qty"] - l["qty"]) > 0.5 * l["qty"]:
            return None
    return (kp, abs(f["exec_time"] - ref), _dprice(l, f))


def cand_bf(b, f, tf):
    if b["side"] != f["side"]:
        return None
    kp = kind_penalty(b["kind"], f["kind"])
    if kp is None:
        return None
    lo, hi = _f_window(b["exec_time"], tf, 60.0)
    if b.get("exit_kind") in ("stop", "target") and b.get("bar_open") is not None:
        # a stop or limit exit fills inside its bar (intrabar), not at the
        # bar's close where a fill-at-close strategy's orders are expected
        lo = min(lo, b["bar_open"] - 60.0)
    if not (lo <= f["exec_time"] <= hi):
        return None
    return (kp, abs(f["exec_time"] - b["exec_time"]), _dprice(b, f))


def match_one_to_one(A, B, cand):
    """Greedy one-to-one matching by the candidate key (lower is closer).
    Returns {index in A: index in B}."""
    pairs = []
    for i, a in enumerate(A):
        for j, b in enumerate(B):
            k = cand(a, b)
            if k is not None:
                pairs.append((k, i, j))
    pairs.sort()
    ua, ub, out = set(), set(), {}
    for k, i, j in pairs:
        if i in ua or j in ub:
            continue
        ua.add(i)
        ub.add(j)
        out[i] = j
    return out



def slippage_of(ref, f):
    """Price slippage, positive = worse for the trader."""
    if ref.get("price") is None or f.get("price") is None:
        return None
    if f["side"] == "buy":
        return f["price"] - ref["price"]
    return ref["price"] - f["price"]


# --------------------------------------------------------------------------
# inference: time frame, fill mode, clock offset
# --------------------------------------------------------------------------
def infer_tf(opts_tf, intervals, ch, trades):
    """(tf seconds, source text)."""
    if opts_tf is not None:
        if opts_tf <= 0:
            raise InputError("--tf must be a positive number of minutes")
        return float(opts_tf) * 60.0, "given with --tf"
    if intervals:
        txt, _n = intervals.most_common(1)[0]
        sec = parse_tv_interval(txt)
        if sec:
            return float(sec), "the webhook alerts' interval field (%r)" % txt
    if ch is not None and ch.interval:
        return float(ch.interval), "the chart export's candle spacing"
    if trades:
        times = []
        for tr in trades:
            for f in (tr.get("entry"), tr.get("exit")):
                if f and f.get("time") is not None:
                    times.append(int(round((f["time"] - _EPOCH0).total_seconds())))
        times = sorted(set(times))
        g = 0
        for a, b in zip(times, times[1:]):
            g = math.gcd(g, b - a)
        if g >= 60:
            return float(g), ("the greatest common divisor of the backtest's fill times (%s; check it "
                              "and give --tf if wrong)" % human_tf(g))
    raise InputError("cannot work out the chart time frame: give --tf MINUTES")


def infer_fill_mode(opts_mode, guard, l_events, tf):
    """(mode, source text, note or None)."""
    if opts_mode in ("close", "next-open"):
        return opts_mode, "given with --fill-mode", None
    if guard is not None and guard.close_by_design:
        return "close", "the Guard entry row's title says 'fills at the signal close by design'", None
    deltas = [e["fired"] - e["bar_open"] for e in l_events
              if e.get("source") == "webhook" and e.get("fired") is not None and e.get("bar_open") is not None]
    if deltas:
        md = median(deltas)
        if 0.75 * tf <= md <= 1.25 * tf:
            return "close", ("the webhook alerts fire about one bar after the bar's open time "
                             "(median %s s): orders fill at the signal bar's close" % fnum(md)), None
        if 0 <= md <= 0.25 * tf:
            return "next-open", ("the webhook alerts fire at the bar's open time (median %s s): orders "
                                 "fill at the next bar's open" % fnum(md)), None
        return "next-open", "default", ("the webhook alerts fire a median %s s after the bar's open time, "
                                        "which fits neither fill mode; next-open was assumed (give "
                                        "--fill-mode)" % fnum(md))
    if guard is not None:
        return "next-open", "default (the Guard entry row does not say 'fills at the signal close')", None
    return "next-open", "default (no webhook timing and no Guard rows to tell)", None


def _anchor_time(a):
    return a["fired"] if a.get("fired") is not None else a.get("exec_time")


def count_matches(evs, anchors, cand):
    """Number of backtest events with at least one candidate in the anchor view."""
    n = 0
    for b in evs:
        for a in anchors:
            if cand(b, a) is not None:
                n += 1
                break
    return n


def match_distance(evs, anchors, cand):
    """Sum over the backtest events of the time distance to their closest
    candidate's fired / fill time (only computed to break a tie)."""
    dist = 0.0
    for b in evs:
        best = None
        for a in anchors:
            if cand(b, a) is None:
                continue
            ta = _anchor_time(a)
            d = abs(ta - b["exec_time"]) if (ta is not None and b.get("exec_time") is not None) else 0.0
            if best is None or d < best:
                best = d
        if best is not None:
            dist += best
    return dist


def grid_hits(trades, clock, tf):
    """How many backtest fill times fall exactly on the TF grid under this
    clock. TradingView's trade times are bar times, and the bars of a
    round-the-clock market sit on the UTC grid: the right offset puts them
    there, an offset half an hour or an hour out does not."""
    n = 0
    for tr in trades:
        for f in (tr.get("entry"), tr.get("exit")):
            if f and f.get("time") is not None:
                t = clock.epoch(f["time"])
                if abs(t - round(t / tf) * tf) < 1.0:
                    n += 1
    return n


def _cand_for(anchor_view, tf):
    if anchor_view == "L":
        return lambda b, l: cand_bl(b, l, tf)
    return lambda b, f: cand_bf(b, f, tf)


def scan_offset(trades, tf, modes, anchors, anchor_view, tick=None):
    """Try every half-hour offset from -12:00 to +14:00 (and each fill mode in
    `modes`) and count the backtest orders with a candidate of the same side in
    the anchor view. Offsets with the same best count (on a chart of one hour
    or more every half hour inside the bar lines the orders up equally) are
    told apart by (a) the most backtest times exactly on the bar grid, (b) a
    whole-hour offset, (c) the smallest total distance between the anchor times
    and the expected fill times; a tie that survives all three is an input
    error. Returns an OrderedDict with offset (s), matches, mode_counts,
    runner_up (offset, matches), ranked [(offset, matches)], tie (or None)."""
    cand = _cand_for(anchor_view, tf)
    stats = {}                      # (offset, mode) -> matches
    for k in range(-24, 29):
        off = k * 1800
        clock = Clock(offset_text(off), offset=off, source="auto")
        for mode in modes:
            evs, _sk = build_b_events(trades, clock, tf, mode, tick)
            stats[(off, mode)] = count_matches(evs, anchors, cand)
    by_off = {}
    for (off, mode), n in stats.items():
        by_off[off] = max(by_off.get(off, 0), n)
    ranked = sorted(by_off.items(), key=lambda kv: (-kv[1], abs(kv[0])))
    best_n = ranked[0][1]
    top = ["UTC%s: %d" % (offset_text(o), n) for o, n in ranked[:5]]
    view_name = "live" if anchor_view == "L" else "fills"
    if best_n == 0:
        raise InputError("cannot work out the backtest's time zone: no offset lines the backtest's orders "
                         "up with the %s events (best candidates %s). Give --backtest-tz (the chart's "
                         "zone, e.g. America/New_York or -05:00) and check --tf / --fill-mode"
                         % (view_name, ", ".join(top)))
    if best_n < 3:
        raise InputError("cannot work out the backtest's time zone: the best offset UTC%s matches only %d "
                         "order(s) (top candidates %s). Give --backtest-tz"
                         % (offset_text(ranked[0][0]), best_n, ", ".join(top)))
    tied = [o for o, n in ranked if n == best_n]
    cands = list(tied)
    rules = []
    if len(cands) > 1:
        grid = dict((o, grid_hits(trades, Clock(offset_text(o), offset=o), tf)) for o in cands)
        mx = max(grid.values())
        keep = [o for o in cands if grid[o] == mx]
        if len(keep) < len(cands):
            rules.append("the most backtest times exactly on the %s bar grid (%s: %d; the others at most %d)"
                         % (human_tf(tf), ", ".join("UTC" + offset_text(o) for o in keep), mx,
                            max(grid[o] for o in cands if o not in keep)))
            cands = keep
    if len(cands) > 1:
        keep = [o for o in cands if o % 3600 == 0]
        if keep and len(keep) < len(cands):
            rules.append("a whole-hour offset preferred over a half-hour one")
            cands = keep
    if len(cands) > 1:
        dist = {}
        for o in cands:
            clock = Clock(offset_text(o), offset=o, source="auto")
            ds = []
            for mode in modes:
                if stats[(o, mode)] == best_n:
                    evs, _sk = build_b_events(trades, clock, tf, mode, tick)
                    ds.append(match_distance(evs, anchors, cand))
            dist[o] = min(ds)
        mn = min(dist.values())
        keep = [o for o in cands if dist[o] <= mn + 1e-6]
        if len(keep) < len(cands):
            rules.append("the smallest total distance between the %s times and the backtest's expected fill "
                         "times" % ("alerts' fired" if anchor_view == "L" else "fill"))
            cands = keep
    if len(cands) > 1:
        desc = []
        for o in cands:
            ms = [mode for (off, mode), n in stats.items() if off == o and n == best_n]
            how = ""
            if len(modes) > 1:
                how = " (orders filling at the %s)" % (
                    "bar close" if ms == ["close"] else "next bar's open" if ms == ["next-open"]
                    else "bar close or at the next bar's open")
            desc.append("UTC%s%s" % (offset_text(o), how))
        raise InputError("cannot work out the backtest's time zone: %s explain the %s equally well "
                         "(%d matches each; top candidates %s). Give --backtest-tz (the chart's zone)%s"
                         % (" and ".join(desc), "live decisions" if anchor_view == "L" else "fills", best_n, ", ".join(top),
                            " or --fill-mode" if len(modes) > 1 else ""))
    best_off = cands[0]
    mode_counts = OrderedDict((mode, stats[(best_off, mode)]) for mode in modes)
    runner = next(((o, n) for o, n in ranked if o != best_off), (None, 0))
    tie = None
    if len(tied) > 1:
        tie = OrderedDict([("tied_offsets", ["UTC" + offset_text(o) for o in tied]),
                           ("matches_each", best_n), ("broken_by", "; then ".join(rules))])
    return OrderedDict([("offset", best_off), ("matches", best_n), ("mode_counts", mode_counts),
                        ("runner_up", runner), ("ranked", ranked), ("tie", tie)])


def scan_dst_zones(trades, tf, mode, anchors, anchor_view, off, n_fixed, tick, t_lo, t_hi):
    """When the window spans a daylight-saving change in zones that use the
    fixed offset found, try those IANA zones; returns (zone name, matches,
    equivalent zones, [(zone, matches)]) when one lines up MORE orders than the
    fixed offset, else None."""
    if _zoneinfo is None or t_lo is None or t_hi is None:
        return None
    hits = []
    for name in _DST_ZONES:
        try:
            z = _zoneinfo.ZoneInfo(name)
        except Exception:
            continue
        o1 = _dt.datetime.fromtimestamp(t_lo, _UTC).astimezone(z).utcoffset().total_seconds()
        o2 = _dt.datetime.fromtimestamp(t_hi, _UTC).astimezone(z).utcoffset().total_seconds()
        if o1 != o2 and off in (o1, o2):
            hits.append((name, z))
    if not hits:
        return None
    cand = _cand_for(anchor_view, tf)
    results = []
    for name, z in hits:
        evs, _sk = build_b_events(trades, Clock(name, zone=z, source="auto"), tf, mode, tick)
        n = count_matches(evs, anchors, cand)
        results.append((n, 0.0, name))
    results.sort(key=lambda r: (-r[0], r[1], r[2]))
    n, _d, name = results[0]
    if n > n_fixed:
        equiv = [r[2] for r in results[1:] if r[0] == n]
        return name, n, equiv, [(r[2], r[0]) for r in results]
    return None


# --------------------------------------------------------------------------
# findings
# --------------------------------------------------------------------------
class Findings(object):
    def __init__(self):
        self.items = []
        self.not_checked = []
        self.next_steps = []

    def add(self, fid, sev, summary, detail, evidence=None):
        d = OrderedDict()
        d["id"] = fid
        d["severity"] = sev
        d["summary"] = summary
        d["detail"] = detail
        d["evidence"] = evidence if evidence is not None else OrderedDict()
        self.items.append(d)
        return d

    def get(self, fid):
        for d in self.items:
            if d["id"] == fid:
                return d
        return None

    def sev(self, fid):
        d = self.get(fid)
        return d["severity"] if d else None

    def nc(self, text):
        if text not in self.not_checked:
            self.not_checked.append(text)

    def nxt(self, text):
        if text not in self.next_steps:
            self.next_steps.append(text)

    def nxt_first(self, text):
        if text in self.next_steps:
            self.next_steps.remove(text)
        self.next_steps.insert(0, text)

    def sorted_items(self):
        return sorted(self.items, key=lambda d: SEV_ORDER[d["severity"]])

    def counts(self):
        c = OrderedDict([("FAIL", 0), ("WARN", 0), ("INFO", 0)])
        for d in self.items:
            c[d["severity"]] += 1
        return c


def _in_window(t, ws, we):
    return t is not None and ws <= t <= we


def stats_block(vals, budget=None):
    """count/mean/median/p75/p90/worst(/share worse than budget) of a list."""
    d = OrderedDict()
    d["count"] = len(vals)
    if not vals:
        return d
    d["mean"] = rnd(mean(vals), 4)
    d["median"] = rnd(median(vals), 4)
    d["p75"] = rnd(percentile(vals, 0.75), 4)
    d["p90"] = rnd(percentile(vals, 0.90), 4)
    d["worst"] = rnd(max(vals), 4)
    d["best"] = rnd(min(vals), 4)
    if budget is not None:
        d["share_worse_than_budget"] = rnd(sum(1 for v in vals if v > budget) / float(len(vals)), 4)
    return d


# --------------------------------------------------------------------------
# the reconciliation
# --------------------------------------------------------------------------
def _parse_window(texts):
    if not texts:
        return None
    if len(texts) != 2:
        raise InputError('--window takes two values: START END, UTC "YYYY-MM-DD HH:MM"')
    out = []
    for i, t in enumerate(texts):
        d = lac.parse_dt(t)
        if d is None:
            raise InputError('cannot read --window value %r; use UTC "YYYY-MM-DD HH:MM"' % t)
        e = d.timestamp() if d.tzinfo is not None else (d - _EPOCH0).total_seconds()
        if i == 1 and len(str(t).strip()) <= 10:
            e += 86400 - 1            # a bare date as the end means the whole day
        out.append(e)
    if out[1] < out[0]:
        raise InputError("--window END is before START")
    return out[0], out[1]


def load_views(opts):
    """Read every input file and work out tf, fill mode and the clocks.
    Returns the state dict used by reconcile_state()."""
    _need_lac()
    st = {"opts": opts}
    for pth in (opts.backtest, opts.live_log, opts.chart, opts.fills, opts.full_backtest):
        if pth and not os.path.isfile(pth):
            raise InputError("file not found: %s" % pth)
    if not (opts.live_log or opts.chart or opts.fills):
        raise InputError("give at least one live view: --live-log (webhook log), --chart (chart export "
                         "with Guard rows) or --fills (exchange fills)")
    if opts.slip_budget_ticks is not None and opts.slip_budget_ticks < 0:
        raise InputError("--slip-budget-ticks must be 0 or more")
    for name in ("fee_pct", "backtest_fee_pct"):
        v = getattr(opts, name)
        if v is not None and (v < 0 or v > 10):
            raise InputError("--%s is a percentage per side (e.g. 0.05); got %s" % (name.replace("_", "-"), v))
    if opts.tick is not None and opts.tick <= 0:
        raise InputError("--tick must be positive")
    if opts.group_fills_seconds is None or opts.group_fills_seconds < 0:
        raise InputError("--group-fills-seconds must be 0 or more")

    try:
        trades, binfo = lac.load_trades(opts.backtest)
    except lac.InputError as e:
        raise InputError(str(e))
    st["trades"], st["binfo"] = trades, binfo
    # the backtest's price texts (as exported): part of the tick estimate, and
    # alone the check that the live prices are not finer than the backtest's
    b_price_texts = []
    for tr in trades:
        for f in (tr.get("entry"), tr.get("exit")):
            if f and f.get("price_raw") not in (None, ""):
                b_price_texts.append(f["price_raw"])
    tick_b = lac.estimate_tick(b_price_texts)
    st["tick_b"] = tick_b

    recs, wh_skipped, intervals = [], Counter(), Counter()
    if opts.live_log:
        try:
            recs, wh_skipped = load_webhook(opts.live_log)
        except lac.InputError as e:
            raise InputError(str(e))
        if not recs:
            raise InputError("no alerts with a JSON body in %s (%s)"
                             % (opts.live_log, "; ".join("%d %s" % (v, k) for k, v in wh_skipped.items()) or "empty"))
        for _rec, body in recs:
            if body.get("interval") not in (None, ""):
                intervals[str(body.get("interval")).strip()] += 1
    st["webhook_recs"], st["webhook_skipped"] = recs, wh_skipped
    l_price_texts = []
    for _rec, body in recs:
        tk = str(body.get("ticker") or "")
        if opts.symbol and tk and str(opts.symbol).lower() not in tk.lower():
            continue
        if body.get("price") not in (None, ""):
            l_price_texts.append(str(body.get("price")))
    tick_hint = float(opts.tick) if opts.tick else lac.estimate_tick(b_price_texts + l_price_texts)

    ch = guard = None
    if opts.chart:
        try:
            ch = lac.load_chart(opts.chart)
        except lac.InputError as e:
            raise InputError(str(e))
        guard = lac.find_guard_rows(ch)
        if not guard:
            raise InputError("chart export %s has no 'Guard: ...' rows (Update 2); without them the live "
                             "decisions cannot be read from the chart. Use --live-log instead" % opts.chart)
    st["chart"], st["guard"] = ch, guard

    clock_f = make_clock(opts.fills_tz, "--fills-tz") if opts.fills_tz else UTC_CLOCK
    st["clock_f"] = clock_f
    f_events, finfo = [], None
    if opts.fills:
        if opts.reversal_gap_seconds is None or opts.reversal_gap_seconds < 0:
            raise InputError("--reversal-gap-seconds must be 0 or more")
        try:
            f_events, finfo = load_fills(opts.fills, opts.fills_map, opts.symbol, clock_f,
                                         float(opts.group_fills_seconds),
                                         reversal_gap=float(opts.reversal_gap_seconds), tick=tick_hint)
        except lac.InputError as e:
            raise InputError(str(e))
    st["f_all"], st["finfo"] = f_events, finfo

    # tick: from the price TEXT of every view (the backtest's export cells, the
    # alerts' price strings, the fills file's rows, the Guard price rows), never
    # from computed averages such as a grouped partial fill. Known before any
    # event is built: it tells a reversal at one price from a stop + new entry
    # at two
    raw = list(b_price_texts) + l_price_texts
    if finfo is not None:
        raw += finfo["price_texts"]
    if ch is not None:
        for role in ("entry", "exit"):
            c = guard.col(role)
            if c:
                raw += [repr(float(v)) for v in ch.cols[c] if v is not None]
    tick_note = None
    if opts.tick:
        tick, tick_src = float(opts.tick), "given with --tick"
    else:
        tick = lac.estimate_tick(raw)
        tick_src = "estimated from the price decimals of all views (give --tick if wrong)"
        if tick and tick_b and tick < tick_b * (1.0 - 1e-9):
            tick_note = ("the live prices show finer steps (%s) than the backtest's (%s): a different symbol, "
                         "averaged fill prices, or the exchange's own tick; slippage in ticks is counted in "
                         "steps of %s - give --tick %s to use the backtest's" % (fnum(tick, 10), fnum(tick_b, 10),
                                                                                  fnum(tick, 10), fnum(tick_b, 10)))
    st["tick"], st["tick_src"], st["tick_note"] = tick, tick_src, tick_note

    tf, tf_src = infer_tf(opts.tf, intervals, ch, trades)
    st["tf"], st["tf_src"] = tf, tf_src

    # webhook events (provisional fill mode only matters for alerts without bar_time)
    l_web, l_web_skipped, tickers = [], Counter(), Counter()
    if recs:
        l_web, l_web_skipped, _iv, tickers = build_l_webhook_events(recs, tf, "next-open", opts.symbol)
        if not l_web and opts.symbol:
            raise InputError("no alert in %s is for a ticker containing %r (--symbol); tickers seen: %s"
                             % (opts.live_log, opts.symbol, ", ".join(tickers) or "none"))
    fill_mode, fm_src, fm_note = infer_fill_mode(opts.fill_mode, guard, l_web, tf)
    if recs and fill_mode == "close":
        l_web, l_web_skipped, _iv, tickers = build_l_webhook_events(recs, tf, fill_mode, opts.symbol)
    st["fill_mode"], st["fill_mode_src"], st["fill_mode_note"] = fill_mode, fm_src, fm_note
    st["l_web"], st["l_web_skipped"], st["tickers"] = l_web, l_web_skipped, tickers

    # the backtest's clock
    offset_info = None
    if opts.backtest_tz:
        clock_b = make_clock(opts.backtest_tz, "--backtest-tz")
        clock_b.source = "given with --backtest-tz"
    else:
        anchors, anchor_view = list(l_web), "L"
        if ch is not None and ch.time_kind in ("iso_offset", "unix"):
            evs_c, _nl = build_l_chart_events(ch, guard, UTC_CLOCK, tf, fill_mode, tick)
            anchors += evs_c
        if not anchors:
            if f_events:
                anchors, anchor_view = f_events, "F"
            else:
                raise InputError("cannot work out the backtest's time zone: the chart export's times carry "
                                 "no UTC offset and there is no webhook log or fills file to line the "
                                 "backtest up with. Give --backtest-tz (the chart's zone)")
        undecided = fm_src.startswith("default") and anchor_view == "F"
        modes = ["close", "next-open"] if undecided else [fill_mode]
        scan = scan_offset(trades, tf, modes, anchors, anchor_view, tick)
        off, n_best, runner, ranked, mode_counts = (scan["offset"], scan["matches"], scan["runner_up"],
                                                    scan["ranked"], scan["mode_counts"])
        if undecided and mode_counts["close"] != mode_counts["next-open"]:
            # without live decisions the fills' timing against the bars tells the fill mode
            fill_mode = "close" if mode_counts["close"] > mode_counts["next-open"] else "next-open"
            fm_src = ("the fills' timing against the backtest's bars: %s lines up %d orders, %s %d"
                      % ("close", mode_counts["close"], "next-open", mode_counts["next-open"]))
            fm_note = None
            st["fill_mode"], st["fill_mode_src"], st["fill_mode_note"] = fill_mode, fm_src, fm_note
        clock_b = Clock(offset_text(off), offset=off, source="auto")
        offset_info = OrderedDict([
            ("offset", "UTC" + offset_text(off)), ("matches", n_best),
            ("runner_up", OrderedDict([("offset", "UTC" + offset_text(runner[0]) if runner[0] is not None else "none"),
                                       ("matches", runner[1])])),
            ("anchor_view", "live decisions" if anchor_view == "L" else "fills"),
            ("top_candidates", ["UTC%s: %d" % (offset_text(o), n) for o, n in ranked[:5]])])
        if scan["tie"]:
            offset_info["tie"] = scan["tie"]
        # a fixed offset cannot follow a daylight-saving change: when the anchors
        # span one in zones that use this offset, try those zones
        ts = []
        for a in anchors:
            ts += [x for x in (a.get("bar_open"), a.get("exec_time"), a.get("fired")) if x is not None]
        zone = scan_dst_zones(trades, tf, fill_mode, anchors, anchor_view, off, n_best, tick,
                              min(ts) - tf if ts else None, max(ts) + tf if ts else None)
        if zone is not None:
            name, n_zone, equiv, all_zones = zone
            clock_b = Clock(name, zone=_zoneinfo.ZoneInfo(name), source="auto")
            offset_info["zone"] = name
            offset_info["zone_matches"] = n_zone
            offset_info["fixed_offset_matches"] = n_best
            offset_info["equivalent_zones"] = equiv
            offset_info["zones_tried"] = ["%s: %d" % (z, n) for z, n in all_zones]
            offset_info["matches"] = n_zone
    st["clock_b"], st["offset_info"] = clock_b, offset_info

    b_all, b_skipped = build_b_events(trades, clock_b, tf, fill_mode, tick)
    st["b_all"], st["b_skipped"] = b_all, b_skipped
    l_chart, n_live, n_chart_dup = [], None, 0
    if ch is not None:
        l_chart, n_live = build_l_chart_events(ch, guard, clock_b, tf, fill_mode, tick)
        if l_web:
            # both live sources describe the same chart: a candle's order that the
            # webhook log already holds is one decision, not two (the alert is
            # kept: it carries the firing time)
            keep = []
            for c in l_chart:
                dup = any(w["bar_open"] == c["bar_open"] and w["side"] == c["side"]
                          and kind_penalty(w["kind"], c["kind"]) is not None for w in l_web)
                if dup:
                    n_chart_dup += 1
                else:
                    keep.append(c)
            l_chart = keep
    st["l_chart"], st["n_live_candles"], st["n_chart_dup"] = l_chart, n_live, n_chart_dup
    l_all = sorted(l_web + l_chart, key=lambda e: (e["bar_open"], e["exec_time"] if e["exec_time"] is not None else 0))
    st["l_all"] = l_all

    # window
    win = _parse_window(opts.window)
    if win:
        ws, we = win
        win_src = "given with --window"
    else:
        ts = []
        for e in l_all:
            ts += [x for x in (e["bar_open"], e["exec_time"], e.get("fired")) if x is not None]
        src_view = "the live decisions"
        if not ts:
            ts = [e["exec_time"] for e in f_events]
            src_view = "the fills"
        # snapped to the bar grid: a fill seconds after a bar's close must not
        # push that bar's open out of the window
        ws, we = floor_bar(min(ts), tf) - tf, floor_bar(max(ts), tf) + 2 * tf
        win_src = "first to last event of %s, one bar either side" % src_view
    st["ws"], st["we"], st["win_src"] = ws, we, win_src
    return st


def reconcile_state(st):
    """Window filter, matching and the three chains. Adds to st."""
    ws, we, tf = st["ws"], st["we"], st["tf"]
    B = [e for e in st["b_all"] if _in_window(e["bar_open"], ws, we)]
    L = [e for e in st["l_all"] if _in_window(e["bar_open"], ws, we) or _in_window(e["exec_time"], ws, we)]
    F = [e for e in st["f_all"] if _in_window(e["exec_time"], ws, we)]
    st["B"], st["L"], st["F"] = B, L, F
    has_l, has_f = bool(st["l_all"]), st["finfo"] is not None
    st["has_l"], st["has_f"] = has_l, has_f
    if not B and not L and not F:
        raise InputError("the window %s to %s holds no order from any view (check --window, --backtest-tz "
                         "and --tf)" % (human_utc(ws), human_utc(we)))

    BL = match_one_to_one(B, L, lambda b, l: cand_bl(b, l, tf)) if L else {}
    # second pass: backtest orders and live decisions still unmatched that sit
    # exactly one bar apart. A convention shift (fill mode, the alert's {{time}}
    # meaning the signal bar) puts EVERY decision one bar off at the same price;
    # that is counted as matched and flagged. A few scattered ones are
    # decisions made on another bar: reported, not counted.
    one_off = {}
    systematic = False
    if L:
        ub = [i for i in range(len(B)) if i not in BL]
        taken = set(BL.values())
        ul = [j for j in range(len(L)) if j not in taken]
        m1 = match_one_to_one([B[i] for i in ub], [L[j] for j in ul], lambda b, l: cand_bl_one_off(b, l, tf))
        one_off = dict((ub[i], ul[j]) for i, j in m1.items())
        if one_off:
            signs = set(sign(L[j]["bar_open"] - B[i]["bar_open"]) for i, j in one_off.items())
            tk = st["tick"]
            dp = [abs(L[j]["price"] - B[i]["price"]) / tk for i, j in one_off.items()
                  if tk and L[j].get("price") is not None and B[i].get("price") is not None]
            systematic = (len(one_off) >= 3 and len(one_off) >= 0.8 * (len(BL) + len(one_off))
                          and len(signs) == 1 and (not dp or median(dp) <= 1.0))
            if systematic:
                BL = dict(BL)
                BL.update(one_off)
    st["one_bar_off"], st["one_bar_off_systematic"] = one_off, systematic
    LF = match_one_to_one(L, F, lambda l, f: cand_lf(l, f, tf)) if (L and F) else {}
    BF = match_one_to_one(B, F, lambda b, f: cand_bf(b, f, tf)) if F else {}
    b_of_l = dict((j, i) for i, j in BL.items())
    claimed = set(LF.values())
    f_of_b, f_ref = {}, {}
    for i in range(len(B)):
        j = BL.get(i)
        if j is not None and j in LF:
            f_of_b[i] = LF[j]
            f_ref[i] = "L"
    for i in range(len(B)):
        if i in f_of_b:
            continue
        k = BF.get(i)
        if k is not None and k not in claimed:
            f_of_b[i] = k
            f_ref[i] = "B"
            claimed.add(k)
    st.update({"BL": BL, "LF": LF, "BF": BF, "b_of_l": b_of_l, "f_of_b": f_of_b, "f_ref": f_ref})
    st["f_only"] = [k for k in range(len(F)) if k not in claimed]
    st["l_only"] = [j for j in range(len(L)) if j not in b_of_l]
    st["l_unexecuted"] = [j for j in range(len(L)) if j not in LF] if has_f else []
    st["b_no_l"] = [i for i in range(len(B)) if i not in BL]
    st["b_not_executed"] = [i for i in range(len(B)) if i not in f_of_b] if has_f else []

    # slippage pairs and latencies
    pairs = []
    tick = st["tick"]
    for j, k in LF.items():
        l, f = L[j], F[k]
        b = B[b_of_l[j]] if j in b_of_l else None
        slip = slippage_of(l, f)
        pairs.append({"ref_view": "L", "ref": l, "f": f, "b": b, "l": l, "slip": slip,
                      "kind": (b or l)["kind"], "exit_kind": (b or {}).get("exit_kind") or l.get("exit_kind"),
                      "qty": f.get("qty"), "latency": (f["exec_time"] - l["fired"]) if l.get("fired") is not None else None})
    for i, k in f_of_b.items():
        if f_ref[i] != "B":
            continue
        b, f = B[i], F[k]
        pairs.append({"ref_view": "B", "ref": b, "f": f, "b": b, "l": None, "slip": slippage_of(b, f),
                      "kind": b["kind"], "exit_kind": b.get("exit_kind"), "qty": f.get("qty"), "latency": None})
    for p in pairs:
        p["ticks"] = (p["slip"] / tick) if (p["slip"] is not None and tick) else None
        p["bps"] = (p["slip"] / p["ref"]["price"] * 1e4) if (p["slip"] is not None and p["ref"].get("price")) else None
        p["currency"] = (p["slip"] * p["qty"]) if (p["slip"] is not None and p["qty"] is not None) else None
    pairs.sort(key=lambda p: p["f"]["exec_time"])
    st["pairs"] = pairs
    st["latencies"] = [p["latency"] for p in pairs if p["latency"] is not None]

    # B trades in the window (an event may open or close several trades: one
    # order over pyramided or split trades)
    tr_in = OrderedDict()
    for e in B:
        for ti in e.get("opens") or []:
            tr_in.setdefault(ti, {"entry_ev": None, "exit_ev": None})["entry_ev"] = e
        for ti in e.get("closes") or []:
            tr_in.setdefault(ti, {"entry_ev": None, "exit_ev": None})["exit_ev"] = e
    exec_ids = set(id(B[i]) for i in f_of_b)
    trades = st["trades"]
    closed_in, open_in, not_exec_trades, open_live_trades, open_both_trades = [], [], [], [], []
    for ti, d in tr_in.items():
        tr = trades[ti]
        d["trade"] = tr
        d["closed_in_window"] = d["exit_ev"] is not None and not tr.get("open")
        d["entry_executed"] = d["entry_ev"] is None or id(d["entry_ev"]) in exec_ids
        d["exit_executed"] = d["exit_ev"] is None or id(d["exit_ev"]) in exec_ids
        if d["closed_in_window"]:
            closed_in.append(ti)
            if st["has_f"]:
                if not d["entry_executed"]:
                    not_exec_trades.append(ti)          # nothing of this trade happened live
                elif not d["exit_executed"]:
                    open_live_trades.append(ti)         # entered live, still open: exit not executed
        else:
            open_in.append(ti)
            if st["has_f"] and d["entry_ev"] is not None and d["entry_executed"]:
                open_both_trades.append(ti)         # open at the window's end in both views
    st["trades_in"], st["closed_in"], st["open_in"] = tr_in, closed_in, open_in
    st["not_exec_trades"], st["open_live_trades"] = not_exec_trades, open_live_trades
    st["open_both_trades"] = open_both_trades
    return st


def _list(evs, idxs, limit=EX_LIMIT):
    return [event_text(evs[i]) for i in idxs[:limit]]


def _sev_rate(rate, hi=0.9, lo=0.7):
    if rate is None:
        return "FAIL"
    return "INFO" if rate >= hi else "WARN" if rate >= lo else "FAIL"


def compute_findings(st):
    """All FWD_* findings, the orders table, the P&L block and the verdict."""
    opts = st["opts"]
    res = Findings()
    B, L, F = st["B"], st["L"], st["F"]
    tf, tick = st["tf"], st["tick"]
    has_l, has_f = st["has_l"], st["has_f"]
    budget = float(opts.slip_budget_ticks)
    binfo, finfo = st["binfo"], st["finfo"]

    # ---- FWD_INPUTS -------------------------------------------------------
    ev = OrderedDict()
    ev["backtest"] = OrderedDict([
        ("file", opts.backtest), ("trades", len(st["trades"])),
        ("closed_trades", sum(1 for t in st["trades"] if not t.get("open"))),
        ("columns", binfo.get("columns")), ("decimal_comma", binfo.get("decimal_comma")),
        ("skipped", OrderedDict(st["b_skipped"]) or "none"),
        ("clock", st["clock_b"].label() + " (" + st["clock_b"].source + ")")])
    if opts.live_log:
        ev["live_log"] = OrderedDict([
            ("file", opts.live_log), ("alerts_read", len(st["webhook_recs"])), ("orders", len(st["l_web"])),
            ("orders_merged_from_several_alerts", sum(1 for e in st["l_web"] if e.get("n_orders_merged"))),
            ("skipped", OrderedDict(list(st["webhook_skipped"].items()) + list(st["l_web_skipped"].items())) or "none"),
            ("tickers", OrderedDict(st["tickers"].most_common(10)) or "none in the alerts"),
            ("clock", "UTC (bar_time / fired of the alert)")])
        if len(st["tickers"]) > 1 and not opts.symbol:
            ev["live_log"]["note"] = ("the log holds alerts for %d tickers; all were used - give --symbol to keep "
                                      "the backtest's" % len(st["tickers"]))
            res.nxt("the webhook log holds alerts for %d tickers (%s): give --symbol with the backtest's ticker so "
                    "the other strategies' alerts do not count as live decisions"
                    % (len(st["tickers"]), ", ".join(t for t, _n in st["tickers"].most_common(5))))
    if opts.chart:
        g = st["guard"]
        ev["chart"] = OrderedDict([
            ("file", opts.chart), ("candles", st["chart"].n), ("live_candles", st["n_live_candles"]),
            ("orders", len(st["l_chart"])), ("orders_also_in_webhook_log", st.get("n_chart_dup", 0)),
            ("guard_rows", g.names()), ("close_by_design", g.close_by_design),
            ("clock", "the export's own UTC offsets" if st["chart"].time_kind in ("iso_offset", "unix")
             else st["clock_b"].label() + " (same as the backtest)")])
    if finfo is not None:
        ev["fills"] = OrderedDict([
            ("file", finfo["path"]), ("rows", finfo["rows"]), ("fills", finfo["fills"]),
            ("orders", finfo["orders"]), ("partial_fill_groups", finfo["partial_fill_groups"]),
            ("reversals_merged_from_close_plus_open", finfo["reversals_merged"]),
            ("reversal_gap_seconds", opts.reversal_gap_seconds),
            ("columns", finfo["columns"]), ("skipped", finfo["skipped"] or "none"),
            ("symbols", finfo["symbols"] or "no symbol column"),
            ("clock", st["clock_f"].label() + (" (--fills-tz)" if opts.fills_tz else " (default; offsets in the file win)")),
            ("position_note", finfo.get("position_note") or "none")])
        if finfo.get("symbol_note"):
            ev["fills"]["symbol_note"] = finfo["symbol_note"]
    ev["tick"] = OrderedDict([("value", tick), ("source", st["tick_src"])])
    if st.get("tick_note"):
        ev["tick"]["note"] = st["tick_note"]
        ev["tick"]["backtest_only_estimate"] = st.get("tick_b")
    ev["tf"] = OrderedDict([("seconds", tf), ("text", human_tf(tf)), ("source", st["tf_src"])])
    ev["fill_mode"] = OrderedDict([("mode", st["fill_mode"]), ("source", st["fill_mode_src"])])
    if st["fill_mode_note"]:
        ev["fill_mode"]["note"] = st["fill_mode_note"]
    views = ["B %d trades" % len(st["trades"])]
    if has_l:
        views.append("L %d live orders" % len(st["l_all"]))
    if has_f:
        views.append("F %d order fills" % len(st["f_all"]))
    res.add("FWD_INPUTS", "INFO", "Inputs read: " + ", ".join(views),
            "What was read, how the columns were mapped and what was skipped. Check the mapped fills "
            "columns and the tick, time frame and fill mode: every number below depends on them.", ev)

    # ---- FWD_WINDOW --------------------------------------------------------
    ws, we = st["ws"], st["we"]
    ev = OrderedDict([
        ("start_utc", iso_utc(ws)), ("end_utc", iso_utc(we)), ("source", st["win_src"]),
        ("days", rnd((we - ws) / 86400.0, 2)),
        ("events", OrderedDict([("B", len(B)), ("L", len(L)), ("F", len(F))])),
        ("backtest_trades_in_window", OrderedDict([
            ("closed", len(st["closed_in"])), ("open_or_closing_after_window", len(st["open_in"]))]))])
    res.add("FWD_WINDOW", "INFO", "Window %s to %s: %d backtest orders, %d live decisions, %d fills"
            % (human_utc(ws), human_utc(we), len(B), len(L), len(F)),
            "Only orders inside this window take part. Backtest trades count as closed in the window "
            "when their exit bar lies inside it.", ev)

    # ---- FWD_TIME_OFFSET ---------------------------------------------------
    clock_b = st["clock_b"]
    note = dst_note(clock_b, ws, we)
    ev = OrderedDict([("backtest_clock", clock_b.label()), ("source", clock_b.source)])
    if st["offset_info"]:
        ev.update(st["offset_info"])
    if note:
        ev["daylight_saving"] = note
    oi = st["offset_info"]
    if oi and oi.get("zone"):
        summary = ("Backtest clock %s found automatically: %d orders line up (the best fixed offset %s only %d: "
                   "the window spans a daylight-saving change)"
                   % (oi["zone"], oi["zone_matches"], oi["offset"], oi["fixed_offset_matches"]))
        if oi.get("equivalent_zones"):
            summary += "; %s line(s) up the same" % ", ".join(oi["equivalent_zones"][:3])
    elif oi:
        summary = ("Backtest clock %s found automatically: %d orders line up (runner-up %s with %d)"
                   % (oi["offset"], oi["matches"], oi["runner_up"]["offset"], oi["runner_up"]["matches"]))
        if oi.get("tie"):
            summary += "; %d offsets tied, told apart by %s" % (len(oi["tie"]["tied_offsets"]), oi["tie"]["broken_by"])
    else:
        summary = "Backtest clock %s (given)" % clock_b.label()
    res.add("FWD_TIME_OFFSET", "INFO", summary,
            "TradingView exports times in the chart's time zone at minute precision; the live log and "
            "the exchange are in UTC. Every time below is UTC. If the offset looks wrong, give "
            "--backtest-tz." + (" " + note if note else ""), ev)

    # ---- FWD_DECISIONS (B <-> L) ---------------------------------------------
    BL = st["BL"]
    if has_l:
        n_b, n_l, matched = len(B), len(L), len(BL)
        l_only = st["l_only"]
        rate_b = ratio(matched, n_b)
        lonly_rate = ratio(len(l_only), n_b) if n_b else (1.0 if l_only else 0.0)
        if n_b == 0:
            sev = "FAIL" if n_l else "INFO"
        elif rate_b >= 0.9 and lonly_rate <= 0.1:
            sev = "INFO"
        elif rate_b >= 0.7 and lonly_rate <= 0.25:
            sev = "WARN"
        else:
            sev = "FAIL"
        dticks = []
        dbars = Counter()
        for i, j in BL.items():
            b, l = B[i], L[j]
            if b.get("price") is not None and l.get("price") is not None and tick:
                dticks.append((l["price"] - b["price"]) / tick)
            dbars[int(round((l["bar_open"] - b["bar_open"]) / tf))] += 1
        absd = [abs(x) for x in dticks]
        one_off, systematic = st["one_bar_off"], st["one_bar_off_systematic"]
        n_off = len(one_off)
        ev = OrderedDict([
            ("backtest_orders", n_b), ("live_orders", n_l), ("matched", matched),
            ("matched_same_bar", matched - (n_off if systematic else 0)),
            ("matched_one_bar_off", n_off if systematic else 0),
            ("one_bar_off_pairs_not_counted", 0 if systematic else n_off),
            ("match_rate_of_backtest", rnd(rate_b, 4)), ("match_rate_of_live", rnd(ratio(matched, n_l), 4)),
            ("backtest_only", len(st["b_no_l"])), ("live_only", len(l_only)),
            ("live_only_share_of_backtest", rnd(lonly_rate, 4)),
            ("price_difference_ticks_live_minus_backtest", OrderedDict([
                ("median", rnd(median(dticks), 3)), ("p90_abs", rnd(percentile(absd, 0.9), 3)),
                ("max_abs", rnd(max(absd), 3) if absd else None)])),
            ("bar_offset_histogram", OrderedDict(("%+d bars" % k, v) for k, v in sorted(dbars.items()))),
            ("backtest_orders_without_live_decision", _list(B, st["b_no_l"])),
            ("live_decisions_not_in_backtest", _list(L, l_only))])
        summary = ("%s of the backtest's orders were also decided live (%d of %d); %d live decision(s) are "
                   "not in the backtest" % (fmt_pct(rate_b), matched, n_b, len(l_only)))
        if one_off:
            ev["one_bar_off_examples"] = ["B %s <-> L %s" % (event_text(B[i]), event_text(L[j]))
                                          for i, j in list(one_off.items())[:EX_LIMIT]]
            if systematic:
                summary += ("; %d of them one bar off at the same price (a convention shift: check --fill-mode "
                            "and what the alert's {{time}} means)" % n_off)
                res.nxt("%d live decisions sit one bar off the backtest at the same price: the fill mode or the "
                        "alert's {{time}} convention differs (signal bar vs fill bar); run again with "
                        "--fill-mode %s" % (n_off, "next-open" if st["fill_mode"] == "close" else "close"))
            else:
                summary += "; %d backtest order(s) have a live decision one bar off (not counted as matched)" % n_off
        if sev != "INFO" and note and clock_b.zone is None:
            summary += "; the window spans a daylight-saving change and the backtest clock is a fixed offset"
            res.nxt_first("the window spans a daylight-saving change and the backtest's clock is a fixed offset "
                          "(%s): give --backtest-tz with the chart's IANA zone (e.g. America/New_York) and run "
                          "again before reading anything into the decision mismatch" % clock_b.label())
        res.add("FWD_DECISIONS", sev, summary,
                "A backtest order with no live decision on the same bar, or a live decision the recalculated "
                "backtest does not show, means the script did not see the same thing live and on history: "
                "repainting, calculation inside the candle, a different data feed, or an alert created "
                "later than the window. Run lookahead_check with --pine on the chart export when this is "
                "not INFO.", ev)
        if st["b_no_l"]:
            res.nxt("%d backtest order(s) have no live decision: the recalculated backtest sees orders the "
                    "live script never sent (repaint, data feed, or the alert missed them); run lookahead_check "
                    "on the chart export with --pine" % len(st["b_no_l"]))
        if l_only:
            res.nxt("%d order(s) the live script decided are absent from the backtest: run lookahead_check on "
                    "the chart export with --pine (repaint / intrabar calculation / feed)" % len(l_only))
    else:
        res.nc("Decision fidelity (FWD_DECISIONS): not measured (no live log or chart); give --live-log "
               "(webhook log) or --chart (export with Guard rows) next time")

    # ---- FWD_EXECUTION ---------------------------------------------------------
    if has_f:
        if has_l:
            decisions, executed = len(L), len(st["LF"])
            unexec = st["l_unexecuted"]
            lst = _list(L, unexec)
            basis = "live decisions (L) against fills (F)"
        else:
            decisions, executed = len(B), len(st["f_of_b"])
            unexec = st["b_not_executed"]
            lst = _list(B, unexec)
            basis = "backtest orders (B) against fills (F); decision fidelity was not measured"
        rate = ratio(executed, decisions)
        sev = _sev_rate(rate) if decisions else "INFO"
        ev = OrderedDict([
            ("basis", basis), ("decisions", decisions), ("executed", executed),
            ("executed_rate", rnd(rate, 4)), ("not_executed", len(unexec)),
            ("not_executed_list", lst)])
        if has_l:
            ev["backtest_orders_without_fill"] = len(st["b_not_executed"])
            ev["fills_matched_to_backtest_only"] = sum(1 for v in st["f_ref"].values() if v == "B")
        res.add("FWD_EXECUTION", sev, "%s of the decisions were executed (%d of %d); %d not executed"
                % (fmt_pct(rate), executed, decisions, len(unexec)),
                "A decision without a fill within the matching window means the order never reached the "
                "exchange or was rejected: webhook not delivered, bridge down, minimum order size, "
                "reduce-only rejection, insufficient margin.", ev)
        if unexec:
            res.nxt("%d decision(s) were not executed: check the alert's webhook log, the bridge and the "
                    "exchange's minimum order size / rejections" % len(unexec))
    else:
        res.nc("Execution, slippage, latency, fees and the P&L gap (FWD_EXECUTION, FWD_SLIPPAGE, "
               "FWD_LATENCY, FWD_FEES, FWD_PNL): no --fills file (export the exchange's trade history)")

    # ---- FWD_UNEXPLAINED_FILLS -------------------------------------------------
    if has_f:
        f_only = st["f_only"]
        n_f = len(F)
        share = ratio(len(f_only), n_f) if n_f else 0.0
        sev = "INFO" if not f_only else "WARN" if share <= 0.10 else "FAIL"
        ev = OrderedDict([("fills", n_f), ("unexplained", len(f_only)), ("share", rnd(share, 4)),
                          ("unexplained_list", _list(F, f_only))])
        res.add("FWD_UNEXPLAINED_FILLS", sev, "%d fill(s) that no decision explains (%s of %d)"
                % (len(f_only), fmt_pct(share), n_f),
                "Fills with no backtest order and no live decision near them: manual trades, another "
                "strategy or alert on the same account, an alert that fired twice, or a mismatch of "
                "clocks. They are in the account's P&L but not in the backtest's.", ev)
        if f_only:
            res.nxt("%d fill(s) no decision explains: look for manual trades, a second strategy or alert on "
                    "the account, or an alert that fired twice (the webhook log shows duplicates)" % len(f_only))

    # ---- FWD_SLIPPAGE ----------------------------------------------------------
    pairs = [p for p in st["pairs"] if p["slip"] is not None]
    slip_currency = None
    median_ticks = None
    if has_f and pairs and tick:
        allt = [p["ticks"] for p in pairs]
        median_ticks = median(allt)
        p90 = percentile(allt, 0.9)
        if median_ticks <= budget and p90 <= 3 * budget:
            sev = "INFO"
        elif median_ticks <= 2 * budget:
            sev = "WARN"
        else:
            sev = "FAIL"
        by_kind = OrderedDict()
        for kind in ("entry", "exit", "reverse"):
            v = [p["ticks"] for p in pairs if p["kind"] == kind]
            if v:
                by_kind[kind] = stats_block(v, budget)
        by_exit = OrderedDict()
        for xk in ("stop", "target", "signal", "other"):
            v = [p["ticks"] for p in pairs if p["kind"] == "exit" and p["exit_kind"] == xk]
            if v:
                by_exit[xk] = stats_block(v, budget)
        cur = [p["currency"] for p in pairs if p["currency"] is not None]
        slip_currency = sum(cur) if cur else None
        bps = [p["bps"] for p in pairs if p["bps"] is not None]
        refs = Counter(p["ref_view"] for p in pairs)
        ev = OrderedDict([
            ("budget_ticks", budget), ("tick", tick),
            ("reference", "live decision price (L) for %d fills, backtest price (B) for %d"
             % (refs.get("L", 0), refs.get("B", 0))),
            ("sign", "positive = worse for the trader (buy filled higher / sell filled lower)"),
            ("overall_ticks", stats_block(allt, budget)),
            ("by_order_kind_ticks", by_kind), ("exits_by_kind_ticks", by_exit),
            ("overall_bps", stats_block(bps)),
            ("currency_total", rnd(slip_currency, 6)),
            ("fills_without_quantity", sum(1 for p in pairs if p["currency"] is None))])
        res.add("FWD_SLIPPAGE", sev, "Median slippage %s ticks (p90 %s, worst %s) over %d fills; budget %s"
                % (fnum(median_ticks, 2), fnum(p90, 2), fnum(max(allt), 2), len(allt), fnum(budget, 2)),
                "Slippage is the fill price against the price the decision was made at (the live "
                "decision's price when known, else the backtest's). Stops slip most; entries at market "
                "next. Feed it back into expect with --slippage-ticks.", ev)
        fee_hint = ""
    elif has_f and not pairs:
        res.nc("Slippage (FWD_SLIPPAGE): no decision could be matched to a fill, so nothing to measure")
    elif has_f and not tick:
        res.nc("Slippage in ticks (FWD_SLIPPAGE): the tick could not be estimated; give --tick")
    st["median_ticks"] = median_ticks
    st["slip_currency"] = slip_currency

    # ---- FWD_LATENCY -----------------------------------------------------------
    lats = st["latencies"]
    if has_f and lats:
        p90 = percentile(lats, 0.9)
        sev = "WARN" if p90 > tf / 2.0 else "INFO"
        ev = OrderedDict([("count", len(lats)), ("median_s", rnd(median(lats), 3)), ("p90_s", rnd(p90, 3)),
                          ("max_s", rnd(max(lats), 3)), ("min_s", rnd(min(lats), 3)),
                          ("half_bar_s", tf / 2.0),
                          ("note", "measured from the alert's fired time to the exchange fill; TradingView's "
                                   "own alert delay is included, the bar-close to fired time is not")])
        res.add("FWD_LATENCY", sev, "Alert-to-fill latency: median %s s, p90 %s s, max %s s"
                % (fnum(median(lats), 2), fnum(p90, 2), fnum(max(lats), 2)),
                "Seconds between the alert firing and the exchange fill. When the 90th percentile is more "
                "than half a bar, fills land far from the moment the price was decided on; slippage then "
                "grows with volatility.", ev)
        if sev == "WARN":
            res.nxt("latency p90 %s s is over half a bar: move the bridge closer to the exchange or use a "
                    "faster webhook path" % fnum(p90, 1))
    elif has_f and has_l and not any(e.get("fired") is not None for e in L):
        res.nc("Latency (FWD_LATENCY): the chart export has candle precision only; latency needs the "
               "webhook log's fired times (--live-log)")
    elif has_f:
        res.nc("Latency (FWD_LATENCY): needs the webhook log's fired times (--live-log) and the fills")

    # ---- FWD_FEES ----------------------------------------------------------------
    fees_f = None
    fee_rate_pct = None
    fee_src = None
    if has_f:
        notional = sum(e["price"] * e["qty"] for e in F if e.get("price") is not None and e.get("qty") is not None)
        if finfo["has_fee"] and any(e.get("fee") is not None for e in F):
            fees_f = sum(e["fee"] or 0.0 for e in F)
            fee_src = "the fills file's fee column (%s)" % finfo["columns"].get("fee")
        elif opts.fee_pct is not None:
            fees_f = opts.fee_pct / 100.0 * notional
            fee_src = "assumed from --fee-pct %s%% of the filled notional" % fnum(opts.fee_pct, 4)
        if fees_f is not None:
            fee_rate_pct = 100.0 * fees_f / notional if notional else None
            sev = "INFO"
            comp = OrderedDict()
            if opts.backtest_fee_pct is not None:
                comp["backtest_commission_pct"] = opts.backtest_fee_pct
                if opts.backtest_fee_pct <= 0:
                    comp["note"] = "the backtest assumed no commission"
                    sev = "WARN"
                elif fee_rate_pct is not None:
                    r = fee_rate_pct / opts.backtest_fee_pct
                    comp["paid_over_assumed"] = rnd(r, 3)
                    if r > 1.5:
                        sev = "WARN"
            else:
                comp["note"] = "give --backtest-fee-pct (the Commission of the backtest) to compare"
            ev = OrderedDict([
                ("source", fee_src), ("fees_total", rnd(fees_f, 6)), ("filled_notional", rnd(notional, 4)),
                ("fee_rate_pct_per_side", rnd(fee_rate_pct, 5)),
                ("fee_rate_bps_per_side", rnd(fee_rate_pct * 100.0, 3) if fee_rate_pct is not None else None),
                ("fills", len(F)), ("comparison", comp)])
            res.add("FWD_FEES", sev, "Fees paid %s (%s%% of notional per side)%s"
                    % (fnum(fees_f, 4), fnum(fee_rate_pct, 4),
                       (" vs %s%% assumed by the backtest" % fnum(opts.backtest_fee_pct, 4))
                       if opts.backtest_fee_pct is not None else ""),
                    "What the exchange charged against what the backtest's Commission setting assumed. "
                    "A backtest with no commission, or with less than you pay, overstates the edge by the "
                    "difference on every fill.", ev)
            if sev == "WARN":
                res.nxt("the fee you pay (%s%% per side) is above the backtest's commission assumption%s: set "
                        "Commission = %s%% in the strategy's Properties and re-run the backtest"
                        % (fnum(fee_rate_pct, 4),
                           " (none)" if (opts.backtest_fee_pct or 0) <= 0 else " (%s%%)" % fnum(opts.backtest_fee_pct, 4),
                           fnum(fee_rate_pct, 4)))
        else:
            res.nc("Fees (FWD_FEES): the fills file has no fee column; give --fee-pct (your taker fee per side)")
    st["fees_f"], st["fee_rate_pct"] = fees_f, fee_rate_pct

    # ---- FWD_PNL -------------------------------------------------------------------
    pnl = OrderedDict()
    if has_f:
        trades = st["trades"]
        closed = st["closed_in"]
        b_profits = [trades[ti]["profit"] for ti in closed if trades[ti].get("profit") is not None]
        b_net = sum(b_profits)
        b_abs = sum(abs(x) for x in b_profits)
        if finfo["has_pnl"] and any(e.get("pnl") is not None for e in F):
            f_gross = sum(e["pnl"] or 0.0 for e in F)
            f_src = "the fills file's realized P&L column (%s)" % finfo["columns"].get("pnl")
            per_fill = lambda e: e.get("pnl")
        else:
            f_gross = sum(e.get("realized_calc") or 0.0 for e in F)
            f_src = "position accounting over the fills (no realized P&L column)"
            per_fill = lambda e: e.get("realized_calc")
        incl = str(opts.pnl_includes_fees).lower() == "yes"
        notional_of = lambda e: (e["price"] * e["qty"]
                                 if e.get("price") is not None and e.get("qty") is not None else 0.0)
        fees_known = fees_f is not None
        fee_note = None
        fees_unknown = False
        fees_for_pnl = fees_f
        fee_of = None
        if fees_known:
            if finfo["has_fee"] and any(e.get("fee") is not None for e in F):
                fee_of = lambda e: e.get("fee") or 0.0
            else:
                fee_of = lambda e: (opts.fee_pct or 0.0) / 100.0 * notional_of(e)
        elif not incl and opts.backtest_fee_pct is not None:
            # no fee column and no --fee-pct: the account's P&L would be gross
            # against the backtest's net. Assume the live fee equals the
            # backtest's commission so the rest of the split still means something.
            rate = opts.backtest_fee_pct / 100.0
            fee_of = lambda e: rate * notional_of(e)
            fees_for_pnl = sum(fee_of(e) for e in F)
            fee_note = ("fees not read (no fee column in the fills file, no --fee-pct): assumed equal to the "
                        "backtest's commission, %s%% of each fill's notional (%s in all); give --fee-pct to "
                        "use the fee you really pay" % (fnum(opts.backtest_fee_pct, 4), fnum(fees_for_pnl, 4)))
        elif not incl:
            fees_unknown = True
        fee_sub = 0.0 if incl else (fees_for_pnl or 0.0)
        f_net = f_gross - fee_sub
        gap = f_net - b_net
        rows = OrderedDict()
        slip_row = -slip_currency if slip_currency is not None else None
        rows["slippage"] = slip_row
        fo = st["f_only"]
        fo_set = set(fo)
        exec_b = [B[i] for i in st["f_of_b"]]
        fees_explained = fees_unexplained = fee_assumed_b = None
        if fee_of is not None and not (incl and not fees_known):
            # fees of the fills a decision explains, against what the backtest
            # assumed on the orders that were executed (like with like: the
            # unexplained fills' fees sit in their own row, a not-executed
            # order's assumed fee is inside its trade's backtest profit)
            fees_explained = sum(fee_of(F[k]) for k in range(len(F)) if k not in fo_set)
            fees_unexplained = (fees_for_pnl or 0.0) - fees_explained
            b_notional_exec = sum(notional_of(e) for e in exec_b)
            fee_assumed_b = (opts.backtest_fee_pct or 0.0) / 100.0 * b_notional_exec
            rows["fees_beyond_assumption"] = -(fees_explained - fee_assumed_b)
        else:
            rows["fees_beyond_assumption"] = None
        ne = st["not_exec_trades"]
        rows["not_executed"] = -sum(trades[ti]["profit"] or 0.0 for ti in ne) if ne else 0.0
        # trades the backtest closed whose exit was not executed: entered live,
        # still open at the window's end. Live has not realized the backtest's
        # gross profit and has not paid the exit commission the backtest
        # charged; the entry's fee is in the fees row and its slippage in the
        # slippage row (both unrealized live), so they are taken back here.
        ol = st["open_live_trades"]
        bt_rate = (opts.backtest_fee_pct or 0.0) / 100.0
        slip_per_unit = {}
        for p in st["pairs"]:
            if p["b"] is not None and p["slip"] is not None:
                slip_per_unit[id(p["b"])] = p["slip"]
        open_row = 0.0
        open_detail = []
        for ti in ol:
            tr = trades[ti]
            d = st["trades_in"][ti]
            en, ex = tr.get("entry") or {}, tr.get("exit") or {}
            q = tr.get("qty") if tr.get("qty") is not None else (en.get("qty") or 0.0)
            c_e = bt_rate * en["price"] * q if en.get("price") is not None else 0.0
            s_e = slip_per_unit.get(id(d["entry_ev"]), 0.0) * q if d["entry_ev"] is not None else 0.0
            val = -(tr.get("profit") or 0.0) - c_e + s_e
            open_row += val
            open_detail.append(OrderedDict([
                ("trade", str(tr.get("num"))), ("backtest_profit", rnd(tr.get("profit"), 6)),
                ("backtest_entry_commission_taken_back", rnd(c_e, 6)),
                ("entry_slippage_already_in_slippage_row", rnd(s_e, 6)), ("row", rnd(val, 6))]))
        rows["open_live"] = open_row if ol else 0.0
        # trades open at the window's end in BOTH views (the backtest has not
        # closed them either): live has paid the entry's fee and slippage, but
        # the trade's result is in neither net yet. The backtest's entry
        # commission (charged to the trade only when it closes) and the entry
        # slippage already counted in the slippage row are taken back here.
        ob = st.get("open_both_trades") or []
        both_row = 0.0
        both_detail = []
        for ti in ob:
            tr = trades[ti]
            d = st["trades_in"][ti]
            en = tr.get("entry") or {}
            q = tr.get("qty") if tr.get("qty") is not None else (en.get("qty") or 0.0)
            c_e = bt_rate * en["price"] * q if en.get("price") is not None else 0.0
            s_e = slip_per_unit.get(id(d["entry_ev"]), 0.0) * q
            both_row += -c_e + s_e
            both_detail.append(OrderedDict([
                ("trade", str(tr.get("num"))), ("backtest_entry_commission_taken_back", rnd(c_e, 6)),
                ("entry_slippage_already_in_slippage_row", rnd(s_e, 6)), ("row", rnd(-c_e + s_e, 6))]))
        rows["open_in_both"] = both_row if ob else 0.0
        if fo:
            vals = [per_fill(F[k]) for k in fo]
            if all(v is not None for v in vals):
                rows["unexplained_fills"] = sum(vals) - (0.0 if (incl or fees_unexplained is None) else fees_unexplained)
            else:
                rows["unexplained_fills"] = None
        else:
            rows["unexplained_fills"] = 0.0
        explained = sum(v for v in rows.values() if v is not None)
        rows["residual"] = gap - explained
        shares = OrderedDict((k, rnd(ratio(v, gap), 4) if (v is not None and gap) else None) for k, v in rows.items())
        thr_info = max(2.0 * abs(slip_row or 0.0), 0.05 * b_abs)
        if abs(gap) <= thr_info:
            sev = "INFO"
        elif abs(gap) <= 0.25 * b_abs:
            sev = "WARN"
        else:
            sev = "FAIL"
        if fees_unknown and sev == "FAIL":
            sev = "WARN"             # not comparable: the account's P&L is gross, the backtest's net
        biggest = max(((k, v) for k, v in rows.items() if v is not None), key=lambda kv: abs(kv[1]),
                      default=(None, None))[0]
        qb = [e["qty"] for e in B if e.get("qty")]
        qf = [e["qty"] for e in F if e.get("qty")]
        size_ratio = ratio(median(qf), median(qb)) if qb and qf else None
        pnl = OrderedDict([
            ("backtest_net", rnd(b_net, 10)), ("backtest_closed_trades", len(closed)),
            ("backtest_abs_profit_sum", rnd(b_abs, 10)),
            ("fills_realized_gross", rnd(f_gross, 10)), ("fills_fees_subtracted", rnd(fee_sub, 10)),
            ("fills_realized_net", rnd(f_net, 10)), ("fills_source", f_src),
            ("pnl_includes_fees", "yes" if incl else "no"),
            ("gap_fills_minus_backtest", rnd(gap, 10)),
            ("rows", OrderedDict((k, rnd(v, 10)) for k, v in rows.items())),
            ("shares_of_gap", shares),
            ("fees_on_explained_fills", rnd(fees_explained, 6)),
            ("fees_on_unexplained_fills", rnd(fees_unexplained, 6)),
            ("fee_assumed_by_backtest_on_executed_orders", rnd(fee_assumed_b, 6)),
            ("not_executed_trades", [str(trades[ti].get("num")) for ti in ne]),
            ("open_live_trades", open_detail),
            ("open_in_both_trades", both_detail),
            ("biggest_row", biggest),
            ("thresholds", OrderedDict([("info_abs_gap_max", rnd(thr_info, 6)), ("warn_abs_gap_max", rnd(0.25 * b_abs, 6))])),
            ("size_ratio_fills_over_backtest", rnd(size_ratio, 4))])
        if rows["unexplained_fills"] is None:
            pnl["note_unexplained"] = "not separable: the unexplained fills have no realized P&L value"
        if fee_note:
            pnl["fee_note"] = fee_note
        if fees_unknown:
            pnl["note_fees"] = ("not comparable: the fills file has no fee column and no --fee-pct was given, so "
                                "the account's P&L is gross while the backtest's is net of commission; the gap "
                                "holds the unmeasured fees and the severity is capped at WARN. Give --fee-pct "
                                "(your taker fee per side) or --backtest-fee-pct (the backtest's Commission)")
        detail = ("Backtest net P&L of the trades closed in the window against the account's realized P&L "
                  "(%s%s), and the gap split into its causes; the residual is what the measured causes do "
                  "not explain (different position sizes, partial exits, funding, a position still open at "
                  "the window's end that the backtest closed differently)." % (f_src, "" if incl else ", fees subtracted"))
        if ol:
            detail += (" %d trade(s) the backtest closed are still open live (exit not executed): their row "
                       "takes back the backtest's profit (%s) and its entry commission, and the entry slippage "
                       "already counted in the slippage row." % (len(ol), fnum(sum(trades[ti].get("profit") or 0.0 for ti in ol), 4)))
        if ob:
            detail += (" %d trade(s) are open at the window's end in both views: their row takes back the "
                       "entry commission the backtest charges only when the trade closes, and the entry "
                       "slippage already counted in the slippage row." % len(ob))
        if fee_note:
            detail += " " + fee_note + "."
        if fees_unknown:
            detail += " " + pnl["note_fees"] + "."
        if size_ratio is not None and abs(size_ratio - 1.0) > 0.1:
            detail += (" The live size is %sx the backtest's: the currency gap is dominated by the size "
                       "difference; compare in %% or trade the backtest's size." % fnum(size_ratio, 2))
        summary = "P&L gap %s (fills %s vs backtest %s); biggest cause: %s" % (
            fnum(gap, 4), fnum(f_net, 4), fnum(b_net, 4), biggest or "n/a")
        if fees_unknown:
            summary += " (fees unknown: not comparable, capped at WARN)"
        res.add("FWD_PNL", sev, summary, detail, pnl)
        st["pnl_biggest"] = biggest
        if fees_unknown and sev != "INFO":
            res.nxt("the P&L gap (%s) cannot be split: the fills file has no fee column; give --fee-pct (your "
                    "taker fee per side) or --backtest-fee-pct (the backtest's Commission) and run again" % fnum(gap, 2))
        elif sev != "INFO":
            res.nxt("the P&L gap (%s) is mostly '%s': fix that cause first, then run the window again"
                    % (fnum(gap, 2), biggest))
    st["pnl"] = pnl

    # ---- FWD_SAMPLE --------------------------------------------------------------------
    n_sample = len(st["pairs"]) if has_f else len(BL)
    basis = "orders matched to a fill" if has_f else "backtest orders matched to a live decision"
    ev = OrderedDict([("matched_orders", n_sample), ("needed", MIN_SAMPLE),
                      ("more_needed", max(0, MIN_SAMPLE - n_sample)), ("basis", basis)])
    res.add("FWD_SAMPLE", "INFO", "%d matched orders%s" % (
        n_sample, "" if n_sample >= MIN_SAMPLE else " - EARLY: %d more needed before percentiles mean much"
        % (MIN_SAMPLE - n_sample)),
        "Medians and 90th percentiles over fewer than %d fills move a lot with one more fill; keep the "
        "forward test running until at least %d matched orders before acting on the verdict." % (MIN_SAMPLE, MIN_SAMPLE), ev)
    if n_sample < MIN_SAMPLE:
        res.nxt("keep the forward test running until at least %d matched orders (now %d), then run reconcile "
                "again" % (MIN_SAMPLE, n_sample))

    # ---- verdict ------------------------------------------------------------------------
    fails, warns = [], []
    s = res.sev("FWD_DECISIONS")
    if s == "FAIL":
        fails.append("decisions")
    elif s == "WARN":
        warns.append("decisions")
    se, ss = res.sev("FWD_EXECUTION"), res.sev("FWD_SLIPPAGE")
    if "FAIL" in (se, ss):
        fails.append("execution")
    elif se == "WARN":
        warns.append("execution")
    # (slippage WARN - median within twice the budget - does not stop TRACKS either)
    s = res.sev("FWD_UNEXPLAINED_FILLS")
    if s == "FAIL":
        fails.append("fills no decision explains")
    # (a WARN here, a few unexplained fills, does not stop TRACKS; it stays in the table)
    s = res.sev("FWD_PNL")
    if s == "FAIL":
        fails.append("P&L (biggest cause: %s)" % (st.get("pnl_biggest") or "n/a"))
    elif s == "WARN":
        warns.append("P&L")
    if fails:
        verdict = "DIVERGES: " + "; ".join(fails)
    elif warns:
        verdict = "TRACKS with warnings: " + "; ".join(warns)
    else:
        verdict = "TRACKS"
    early = n_sample < MIN_SAMPLE
    if early:
        verdict = "EARLY: %s (%d matched orders, %d more needed)" % (verdict, n_sample, MIN_SAMPLE - n_sample)
    exit_code = 2 if fails else 1 if (early or warns) else 0
    st["verdict"], st["exit_code"], st["early"] = verdict, exit_code, early
    res.add("FWD_VERDICT", "FAIL" if fails else "WARN" if (early or warns) else "INFO", verdict,
            "TRACKS: the live window behaves like the backtest in what was measured. DIVERGES: at least "
            "one FAIL above names the cause. EARLY: fewer than %d matched orders, so wait before acting. "
            "Exit code %d." % (MIN_SAMPLE, exit_code),
            OrderedDict([("verdict", verdict), ("exit_code", exit_code), ("fail_causes", fails),
                         ("warnings", warns), ("early", early), ("matched_orders", n_sample)]))

    # ---- not checked / next steps ---------------------------------------------------
    if has_l and not has_f:
        res.nxt("export the exchange's trade history for the window and give it with --fills: execution, "
                "slippage, fees and the P&L gap were not measured")
    if median_ticks is not None and not opts.full_backtest:
        cmd = "--slippage-ticks %s --tick %s" % (fnum(median_ticks, 2), fnum(tick, 8))
        if fee_rate_pct is not None:
            cmd += " --fee-pct %s" % fnum(fee_rate_pct, 4)
        if opts.backtest_fee_pct is not None:
            cmd += " --backtest-fee-pct %s" % fnum(opts.backtest_fee_pct, 4)
        res.nxt("median slippage %s ticks%s: re-run expect on the full backtest with %s to see whether "
                "the edge survives (or give --full-backtest FULL.csv to this command)"
                % (fnum(median_ticks, 2), (" and fees %s%% per side" % fnum(fee_rate_pct, 4)) if fee_rate_pct is not None else "", cmd))
    if not fails and not early:
        res.nxt("the live window tracks the backtest so far: compare the live P&L with the tripwire from "
                "expect at the same trade count, and keep the window growing")
    for filler in (
            "before trusting the backtest's side of this comparison, run lookahead_check on the chart "
            "export and the list of trades (with --pine): a backtest that looks ahead reconciles badly "
            "for reasons no exchange can fix",
            "run expect on the full backtest to know how many trades the forward test needs and where its "
            "tripwire lies, then judge the live P&L against that, not against a feeling",
            "run reconcile again every week with the exchange's fills for the whole window: the "
            "decomposition is only as good as the window is long"):
        if len(res.next_steps) >= 3:
            break
        res.nxt(filler)
    res.nc("TradingView itself: the tool reads exports and logs; it does not see the Properties dialog, "
           "the alert settings or the exchange's order book")
    res.nc("Whether the backtest is honest (look-ahead, intrabar calculation): run lookahead_check on the "
           "chart export and the list of trades first")
    res.nc("Funding payments, liquidation fees and data-feed differences between the chart's exchange and "
           "the traded exchange: not in any input read here")
    return res


# --------------------------------------------------------------------------
# orders table
# --------------------------------------------------------------------------
def order_rows(st):
    B, L, F = st["B"], st["L"], st["F"]
    BL, f_of_b, f_ref = st["BL"], st["f_of_b"], st["f_ref"]
    tick = st["tick"]
    has_l, has_f = st["has_l"], st["has_f"]
    rows = []
    for i, b in enumerate(B):
        j = BL.get(i)
        k = f_of_b.get(i)
        l = L[j] if j is not None else None
        f = F[k] if k is not None else None
        slip_t = lat = None
        ref_view = None
        if f is not None:
            ref_view = f_ref.get(i)
            ref = l if (ref_view == "L" and l is not None) else b
            s = slippage_of(ref, f)
            slip_t = (s / tick) if (s is not None and tick) else None
            if l is not None and l.get("fired") is not None and ref_view == "L":
                lat = f["exec_time"] - l["fired"]
        if has_l and has_f:
            if l is not None and f is not None:
                status = "executed"
            elif l is not None:
                status = "decided live, not executed"
            elif f is not None:
                status = "executed, no live decision logged"
            else:
                status = "no live decision, not executed"
        elif has_l:
            status = "decided live" if l is not None else "no live decision"
        else:
            status = "executed" if f is not None else "not executed"
        r = OrderedDict([
            ("bar_open_utc", iso_utc(b["bar_open"])), ("expected_exec_utc", iso_utc(b["exec_time"])),
            ("kind", b["kind"]), ("side", b["side"]), ("exit_kind", b.get("exit_kind")),
            ("trades", [str(x) for x in b["trade_refs"]]),
            ("backtest_price", rnd(b["price"], 8)), ("backtest_qty", rnd(b["qty"], 8)),
            ("live_price", rnd(l["price"], 8) if l is not None else None),
            ("live_bar_open_utc", iso_utc(l["bar_open"]) if l is not None else None),
            ("fill_price", rnd(f["price"], 8) if f is not None else None),
            ("fill_qty", rnd(f["qty"], 8) if f is not None else None),
            ("fill_time_utc", iso_utc(f["exec_time"]) if f is not None else None),
            ("slippage_ticks", rnd(slip_t, 3)), ("slippage_reference", ref_view),
            ("latency_s", rnd(lat, 3)), ("status", status)])
        rows.append(r)
    return rows


# --------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------
def _md_cell(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return fnum(v, 4)
    return str(v).replace("|", "/")


def render_markdown(st, res, orders, reestimate=None):
    opts = st["opts"]
    L_ = ["# Forward-test reconciliation - %s" % st["verdict"], ""]
    b_line = "- B backtest: %s (%d trades, %d closed in the window, %d orders in the window)" % (
        opts.backtest, len(st["trades"]), len(st["closed_in"]), len(st["B"]))
    L_ += ["Inputs:", b_line]
    if opts.live_log:
        L_.append("- L live log: %s (%d alerts read, %d orders, %d in the window)"
                  % (opts.live_log, len(st["webhook_recs"]), len(st["l_web"]),
                     sum(1 for e in st["L"] if e.get("source") == "webhook")))
    if opts.chart:
        L_.append("- L chart (Guard rows): %s (%s live candles, %d orders, %d in the window)"
                  % (opts.chart, st["n_live_candles"], len(st["l_chart"]),
                     sum(1 for e in st["L"] if e.get("source") == "chart")))
    if not st["has_l"]:
        L_.append("- L live decisions: none given (decision fidelity not measured)")
    if st["finfo"] is not None:
        fi = st["finfo"]
        L_.append("- F fills: %s (%d rows, %d fills, %d order fills, %d in the window)"
                  % (fi["path"], fi["rows"], fi["fills"], fi["orders"], len(st["F"])))
    else:
        L_.append("- F fills: none given (execution, slippage, fees and P&L not measured)")
    L_.append("")
    L_.append("Window: %s to %s (%s). Time frame %s (%s). Fill mode %s (%s). Backtest clock %s (%s); "
              "fills clock %s. Tick %s (%s)."
              % (human_utc(st["ws"]), human_utc(st["we"]), st["win_src"], human_tf(st["tf"]), st["tf_src"],
                 st["fill_mode"], st["fill_mode_src"], st["clock_b"].label(), st["clock_b"].source,
                 st["clock_f"].label(), fnum(st["tick"], 8), st["tick_src"]))
    L_.append("")
    c = res.counts()
    L_ += ["## Findings", "", "%d FAIL, %d WARN, %d INFO." % (c["FAIL"], c["WARN"], c["INFO"]), "",
           "| id | severity | summary |", "|---|---|---|"]
    items = res.sorted_items()
    for d in items:
        L_.append("| `%s` | %s | %s |" % (d["id"], d["severity"], _md_cell(d["summary"])))
    L_.append("")
    for d in items:
        L_.append("### %s (%s) - %s" % (d["id"], d["severity"], d["summary"]))
        L_ += ["", "**What it means / what to do:** " + d["detail"], ""]
        evl = lac.render_evidence(d["evidence"]) if lac else []
        if evl:
            L_ += ["Evidence:"] + evl + [""]
    # orders
    L_ += ["## Orders", ""]
    if not orders:
        L_ += ["No backtest order falls inside the window.", ""]
    else:
        L_ += ["One row per backtest order in the window (times UTC; slippage against the live decision's "
               "price when it was logged, else the backtest's; positive = worse).", "",
               "| bar open (UTC) | kind | side | B price | L price | F price | slip ticks | latency s | status |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in orders[:ORDER_ROWS]:
            L_.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                r["bar_open_utc"].replace("T", " ").rstrip("Z"), r["kind"] + ((" (" + r["exit_kind"] + ")") if r.get("exit_kind") and r["kind"] == "exit" else ""),
                r["side"], _md_cell(r["backtest_price"]), _md_cell(r["live_price"]), _md_cell(r["fill_price"]),
                _md_cell(r["slippage_ticks"]), _md_cell(r["latency_s"]), r["status"]))
        if len(orders) > ORDER_ROWS:
            L_.append("")
            L_.append("... %d more rows (all of them are in the JSON report)." % (len(orders) - ORDER_ROWS))
        L_.append("")
        lo, fo = st["l_only"], st["f_only"]
        if lo:
            L_ += ["Live decisions with no backtest order (%d):" % len(lo)] + \
                  ["- " + t for t in _list(st["L"], lo)] + [""]
        if fo:
            L_ += ["Fills no decision explains (%d):" % len(fo)] + \
                  ["- " + t for t in _list(st["F"], fo)] + [""]
    # pnl
    L_ += ["## P&L over the window", ""]
    pnl = st.get("pnl") or {}
    if not pnl:
        L_ += ["Not computed: no --fills file.", ""]
    else:
        L_ += ["| item | value |", "|---|---|",
               "| backtest net (%d trades closed in the window) | %s |" % (pnl["backtest_closed_trades"], fnum(pnl["backtest_net"], 4)),
               "| fills realized, gross (%s) | %s |" % (pnl["fills_source"], fnum(pnl["fills_realized_gross"], 4)),
               "| fees subtracted | %s |" % fnum(pnl["fills_fees_subtracted"], 4),
               "| fills realized, net | %s |" % fnum(pnl["fills_realized_net"], 4),
               "| **gap (fills - backtest)** | **%s** |" % fnum(pnl["gap_fills_minus_backtest"], 4), "",
               "| cause | currency | share of gap |", "|---|---|---|"]
        names = OrderedDict([("slippage", "slippage"), ("fees_beyond_assumption", "fees beyond the backtest's assumption"),
                             ("not_executed", "decisions not executed (backtest profit never realized)"),
                             ("open_live", "still open live at the window's end (exit not executed: backtest profit "
                                           "not realized yet, its exit commission not paid)"),
                             ("open_in_both", "open at the window's end in both views (entry fee paid live, the "
                                              "trade's result in neither P&L yet)"),
                             ("unexplained_fills", "fills no decision explains"), ("residual", "residual")])
        for k, label in names.items():
            v = pnl["rows"].get(k)
            sh = pnl["shares_of_gap"].get(k)
            L_.append("| %s | %s | %s |" % (label, "not separable" if (v is None and k == "unexplained_fills")
                                          else ("not measured" if v is None else fnum(v, 4)),
                                          fmt_pct(sh) if sh is not None else ""))
        L_.append("")
        for key in ("fee_note", "note_fees", "note_unexplained"):
            if pnl.get(key):
                L_ += [pnl[key] + ".", ""]
        if pnl.get("size_ratio_fills_over_backtest") is not None:
            L_.append("Live size over backtest size (median quantity): %s." % fnum(pnl["size_ratio_fills_over_backtest"], 3))
            L_.append("")
    L_ += ["## Not checked", ""] + ["- " + x for x in res.not_checked] + [""]
    L_ += ["## What to do next", ""] + ["- " + x for x in res.next_steps[:6]] + [""]
    if reestimate is not None:
        L_ += ["## Re-estimate with the measured costs", "",
               "`expect` run on %s with --slippage-ticks %s%s (verdict: %s)." % (
                   opts.full_backtest, fnum(st.get("median_ticks") or 0.0, 2),
                   (" --fee-pct %s" % fnum(st["fee_rate_pct"], 4)) if st.get("fee_rate_pct") is not None else "",
                   reestimate["verdict"]), ""]
        body = reestimate["markdown"]
        body = "\n".join(("#" + ln) if ln.startswith("#") else ln for ln in body.splitlines())
        L_ += [body, ""]
    L_.append("This tool reads exports and logs; it does not run TradingView or the exchange, and it says "
              "nothing about whether the strategy is profitable beyond the window it was given.")
    return "\n".join(L_) + "\n"


def build_doc(st, res, orders, reestimate=None):
    opts = st["opts"]
    inputs = OrderedDict([
        ("backtest", opts.backtest), ("live_log", opts.live_log), ("chart", opts.chart), ("fills", opts.fills),
        ("fills_map", opts.fills_map), ("symbol", opts.symbol), ("tf_seconds", st["tf"]), ("tf_source", st["tf_src"]),
        ("tick", st["tick"]), ("tick_source", st["tick_src"]), ("fill_mode", st["fill_mode"]),
        ("fill_mode_source", st["fill_mode_src"]), ("backtest_clock", st["clock_b"].label()),
        ("backtest_clock_source", st["clock_b"].source), ("fills_clock", st["clock_f"].label()),
        ("slip_budget_ticks", opts.slip_budget_ticks), ("fee_pct", opts.fee_pct),
        ("backtest_fee_pct", opts.backtest_fee_pct), ("pnl_includes_fees", opts.pnl_includes_fees),
        ("group_fills_seconds", opts.group_fills_seconds), ("reversal_gap_seconds", opts.reversal_gap_seconds),
        ("full_backtest", opts.full_backtest)])
    window = OrderedDict([("start_utc", iso_utc(st["ws"])), ("end_utc", iso_utc(st["we"])), ("source", st["win_src"]),
                          ("events", OrderedDict([("B", len(st["B"])), ("L", len(st["L"])), ("F", len(st["F"]))]))])
    findings = []
    for d in res.sorted_items():
        findings.append(OrderedDict([("id", d["id"]), ("severity", d["severity"]), ("summary", d["summary"]),
                                     ("detail", d["detail"]), ("evidence", d["evidence"])]))
    doc = OrderedDict([
        ("tool", TOOL), ("version", VERSION), ("verdict", st["verdict"]), ("exit_code", st["exit_code"]),
        ("inputs", inputs), ("window", window), ("counts", res.counts()), ("findings", findings),
        ("orders", orders),
        ("orders_unmatched", OrderedDict([
            ("live_only", [event_json(st["L"][j]) for j in st["l_only"]]),
            ("fills_only", [event_json(st["F"][k]) for k in st["f_only"]])])),
        ("pnl", st.get("pnl") or OrderedDict()), ("not_checked", res.not_checked),
        ("next", res.next_steps[:6])])
    if reestimate is not None:
        doc["reestimate"] = reestimate["report"]
    return clean_json(doc)


def run_full_backtest(st):
    opts = st["opts"]
    try:
        sys.path.insert(0, _HERE)
        import expectation
    except ImportError:
        raise InputError("--full-backtest needs forward_check/expectation.py next to forward_check.py")
    try:
        trades, _info = lac.load_trades(opts.full_backtest)
    except lac.InputError as e:
        raise InputError(str(e))
    try:
        return expectation.run_expectation(
            trades, slippage_ticks=st.get("median_ticks") or 0.0, tick=st["tick"],
            fee_pct=st.get("fee_rate_pct"), backtest_fee_pct=opts.backtest_fee_pct,
            title="Re-estimate with the measured costs")
    except Exception as e:  # expectation's own input errors
        if e.__class__.__name__ == "InputError":
            raise InputError("--full-backtest: %s" % e)
        raise


def run_reconcile(opts):
    st = load_views(opts)
    reconcile_state(st)
    res = compute_findings(st)
    orders = order_rows(st)
    reestimate = None
    if opts.full_backtest:
        reestimate = run_full_backtest(st)
        if st.get("median_ticks") is None:
            res.nc("Re-estimate: no slippage could be measured, so the full backtest was re-estimated with "
                   "0 ticks of slippage")
    md = render_markdown(st, res, orders, reestimate)
    doc = build_doc(st, res, orders, reestimate)
    return st, res, md, doc


# --------------------------------------------------------------------------
# command line
# --------------------------------------------------------------------------
class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("Input error: %s\n" % message)
        sys.exit(3)


USAGE = """usage: forward_check.py <subcommand> [options]

subcommands:
  reconcile   line up the backtest (recalculated after the window), the live decisions
              (webhook log / Guard rows) and the exchange's fills, order by order
  expect      what the next N trades should look like if the backtest is right
              (bootstrap band, tripwire, minimum trades)

Run 'forward_check.py reconcile --help' or 'forward_check.py expect --help'.
Exit codes: 0 TRACKS/USABLE, 1 EARLY/WARN, 2 DIVERGES/NO EDGE, 3 input error.
"""


def build_reconcile_parser():
    p = _Parser(prog="forward_check.py reconcile",
                description="Reconcile a forward test with its backtest, order by order: the backtest "
                            "recalculated after the window (B), what the strategy decided live (L: webhook "
                            "log and/or chart export with Guard rows) and what the exchange filled (F). "
                            "All times in the report are UTC.")
    g = p.add_argument_group("inputs")
    g.add_argument("--backtest", required=True,
                   help="Strategy Tester list of trades (CSV or XLSX), exported AFTER the window (view B)")
    g.add_argument("--live-log", dest="live_log",
                   help="JSON lines written by webhook_log.py: the alerts the live strategy sent (view L)")
    g.add_argument("--chart", help="chart export with the Guard rows, taken after the window (view L, "
                                   "candle precision)")
    g.add_argument("--fills", help="exchange trade / fill history CSV (view F)")
    g.add_argument("--fills-map", dest="fills_map",
                   help="override the fills columns: key=Header,... with keys time, symbol, side, price, "
                        "qty, fee, pnl, order_id")
    g.add_argument("--symbol", help="keep only fills whose symbol, and alerts whose ticker, contain this text")
    g.add_argument("--group-fills-seconds", dest="group_fills_seconds", type=float, default=2.0,
                   help="partial fills of one order within this many seconds are one fill (default 2)")
    g.add_argument("--reversal-gap-seconds", dest="reversal_gap_seconds", type=float, default=5.0,
                   help="a closing fill and an opening fill of the same side within this many seconds at "
                        "one price (within 3 ticks) are one reversal order (default 5)")
    g.add_argument("--full-backtest", dest="full_backtest",
                   help="full list of trades: run 'expect' on it with the measured slippage and fees at "
                        "the end of the report")
    g = p.add_argument_group("time")
    g.add_argument("--tf", type=float, help="chart time frame in minutes (default: inferred from the alerts' "
                                            "interval, the chart spacing or the backtest's time gaps)")
    g.add_argument("--backtest-tz", dest="backtest_tz",
                   help="the chart's time zone: IANA name (America/New_York) or offset (-05:00, written "
                        "--backtest-tz=-05:00 in some shells); default: found automatically by lining "
                        "the orders up")
    g.add_argument("--fills-tz", dest="fills_tz",
                   help="zone of the fills file's times when they carry no offset (default UTC); same forms")
    g.add_argument("--fill-mode", dest="fill_mode", choices=("auto", "close", "next-open"), default="auto",
                   help="when an order fills: at the signal bar's close (process_orders_on_close) or at "
                        "the next bar's open (default auto: Guard title, then webhook timing)")
    g.add_argument("--window", nargs=2, metavar=("START", "END"),
                   help='UTC "YYYY-MM-DD HH:MM" bounds (default: first to last live event, one bar either side)')
    g = p.add_argument_group("costs and thresholds")
    g.add_argument("--tick", type=float, help="price tick (default: estimated from the prices)")
    g.add_argument("--slip-budget-ticks", dest="slip_budget_ticks", type=float, default=2.0,
                   help="slippage per fill the plan allows, in ticks (default 2)")
    g.add_argument("--fee-pct", dest="fee_pct", type=float,
                   help="the taker fee you pay per side in %% (used when the fills file has no fee column)")
    g.add_argument("--backtest-fee-pct", dest="backtest_fee_pct", type=float,
                   help="the Commission %% the backtest was run with (default: not compared)")
    g.add_argument("--pnl-includes-fees", dest="pnl_includes_fees", choices=("yes", "no"), default="no",
                   help="whether the fills file's realized P&L already includes fees (default no)")
    g = p.add_argument_group("output")
    g.add_argument("--json", dest="json_out", help="write the JSON report to this file")
    g.add_argument("--out", help="write the Markdown report to this file (default: stdout)")
    g.add_argument("--quiet", action="store_true", help="print only the verdict line")
    return p


def _write_outputs(opts, md, doc):
    try:
        if opts.json_out:
            with open(opts.json_out, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=2, allow_nan=False)
                f.write("\n")
        if opts.out:
            with open(opts.out, "w", encoding="utf-8") as f:
                f.write(md)
    except OSError as e:
        raise InputError("cannot write output: %s" % e)


def _join_negative_offsets(argv):
    """'--backtest-tz -05:00' -> '--backtest-tz=-05:00' (argparse reads a value
    that starts with '-' as an option otherwise)."""
    out = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--backtest-tz", "--fills-tz") and i + 1 < len(argv) and argv[i + 1].startswith("-") \
                and parse_offset(argv[i + 1]) is not None:
            out.append("%s=%s" % (a, argv[i + 1]))
            i += 2
            continue
        out.append(a)
        i += 1
    return out


def main_reconcile(argv):
    opts = build_reconcile_parser().parse_args(_join_negative_offsets(list(argv)))
    try:
        st, res, md, doc = run_reconcile(opts)
        _write_outputs(opts, md, doc)
    except InputError as e:
        sys.stderr.write("Input error: %s\n" % e)
        return 3
    if opts.quiet:
        sys.stdout.write(md.splitlines()[0].replace("# Forward-test reconciliation - ", "") + "\n")
    elif not opts.out:
        sys.stdout.write(md)
    return st["exit_code"]


def main_expect(argv):
    try:
        sys.path.insert(0, _HERE)
        import expectation
    except ImportError:
        sys.stderr.write("Input error: forward_check/expectation.py is missing next to forward_check.py\n")
        return 3
    return expectation.main(list(argv), prog="forward_check.py expect")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        sys.stderr.write(USAGE)
        sys.stderr.write("Input error: give a subcommand: reconcile or expect\n")
        return 3
    cmd = argv[0]
    if cmd in ("-h", "--help", "help"):
        sys.stdout.write(USAGE)
        return 0
    if cmd == "reconcile":
        return main_reconcile(argv[1:])
    if cmd == "expect":
        return main_expect(argv[1:])
    sys.stderr.write(USAGE)
    sys.stderr.write("Input error: unknown subcommand %r (use reconcile or expect)\n" % cmd)
    return 3


if __name__ == "__main__":
    sys.exit(main())
