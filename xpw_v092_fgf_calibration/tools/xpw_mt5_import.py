"""Convert MetaTrader 5 history exports into the calibration's 1-minute format.

Export in MT5 (any account on your broker, demo is fine):
  View > Symbols (Ctrl+U) > pick the symbol, e.g. XAUUSD-ECNc
    Ticks tab: set the dates, Request, then Export Ticks   (best: real bid/ask of every tick)
    Bars tab:  choose M1, set the dates, Request, then Export Bars   (smaller: one spread value per minute)

Usage:
  python3 xpw_mt5_import.py XAUUSD XAUUSD-ECNc_ticks.csv [XAUUSD-ECNc_M1.csv ...] [--tick 0.01] [--point 0.01]

Several files may be given; where tick data and bar data cover the same minute, the tick data is used.
Writes, under data/broker/ (or $XPW_BROKER_DIR):
  <SYMBOL>_1m.npz        server-clock minute times, MID-price OHLC, spread in price units
  <SYMBOL>_import.json   what was imported, coverage and spread statistics
  <SYMBOL>_spec.json     created if missing: fill it in from MT5 Market Watch > right-click > Specification

Prices are stored as mid prices (bid + spread/2), so the backtest's half-spread on each side reproduces
the broker's bid and ask exactly: a buy fills at the ask, a sell at the bid.
"""
import argparse, json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BROKER_DIR = os.environ.get("XPW_BROKER_DIR") or os.path.join(HERE, "..", "data", "broker")
FORMATS = ("%Y.%m.%d %H:%M:%S.%f", "%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S",
           "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M")


def sniff(path):
    """Encoding and delimiter of an MT5 export (UTF-16 with BOM or UTF-8; tab, comma or semicolon)."""
    with open(path, "rb") as f:
        head = f.read(4096)
    if head.startswith(b"\xff\xfe") or head.startswith(b"\xfe\xff"):
        enc = "utf-16"
    elif len(head) > 1 and head[1:2] == b"\x00":
        enc = "utf-16-le"
    else:
        enc = "utf-8-sig"
    first = head.decode(enc, errors="ignore").lstrip("\ufeff").splitlines()[0]
    delim = max(("\t", ",", ";"), key=first.count)
    return enc, delim


def norm(col):
    return col.strip().strip("<>").strip().lower()


def parse_time(df):
    """Seconds since 1970 on the broker's server clock (MT5 exports carry no time zone)."""
    s = (df["date"].astype(str) + " " + df["time"].astype(str)) if "time" in df.columns else df["date"].astype(str)
    s = s.str.strip()
    for fmt in FORMATS:
        try:
            dtv = pd.to_datetime(s, format=fmt)
            return ((dtv - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).to_numpy(np.int64)
        except (ValueError, TypeError):
            continue
    raise ValueError(f"unrecognised date/time format, e.g. {s.iloc[0]!r}")


def kind_of(cols):
    if {"bid", "ask"} <= set(cols): return "ticks"
    if {"open", "high", "low", "close"} <= set(cols): return "bars"
    raise ValueError(f"not an MT5 bars or ticks export: columns {cols}")


def read_chunks(path, chunksize):
    enc, delim = sniff(path)
    reader = pd.read_csv(path, sep=delim, encoding=enc, dtype=str, chunksize=chunksize, keep_default_na=False)
    for df in reader:
        df.columns = [norm(c) for c in df.columns]
        yield df


def to_num(series):
    return pd.to_numeric(series.str.strip().replace("", np.nan), errors="coerce").to_numpy(np.float64)


def import_ticks(path, chunksize=2_000_000):
    """Tick export -> per-minute bid OHLC, mean spread, tick count. Blank bid/ask cells mean 'unchanged'."""
    parts = []; last_bid = np.nan; last_ask = np.nan; n_rows = 0
    for df in read_chunks(path, chunksize):
        n_rows += len(df)
        t = parse_time(df)
        bid = pd.Series(to_num(df["bid"])); ask = pd.Series(to_num(df["ask"]))
        if np.isnan(bid.iloc[0]) and not np.isnan(last_bid): bid.iloc[0] = last_bid
        if np.isnan(ask.iloc[0]) and not np.isnan(last_ask): ask.iloc[0] = last_ask
        bid = bid.ffill().to_numpy(); ask = ask.ffill().to_numpy()
        last_bid, last_ask = bid[-1], ask[-1]
        ok = ~np.isnan(bid) & ~np.isnan(ask) & (ask >= bid)
        t, bid, ask = t[ok], bid[ok], ask[ok]
        g = pd.DataFrame({"m": t // 60 * 60, "t": t, "bid": bid, "spr": ask - bid})
        a = g.groupby("m", sort=True).agg(o=("bid", "first"), h=("bid", "max"), l=("bid", "min"), c=("bid", "last"),
                                         ssum=("spr", "sum"), n=("spr", "size"), t0=("t", "min"))
        parts.append(a)
    a = pd.concat(parts).reset_index()
    a = a.groupby("m", sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), ssum=("ssum", "sum"), n=("n", "sum"))
    return dict(t=a.index.to_numpy(np.int64), o=a["o"].to_numpy(), h=a["h"].to_numpy(), l=a["l"].to_numpy(), c=a["c"].to_numpy(),
                spread=(a["ssum"] / a["n"]).to_numpy(), kind="ticks", rows=n_rows)


def import_bars(path, point):
    """M1 bar export -> bid OHLC and the bar's spread (MT5 stores one spread value per bar, in points)."""
    df = pd.concat(list(read_chunks(path, 5_000_000)))
    t = parse_time(df)
    o, h, l, c = (to_num(df[k]) for k in ("open", "high", "low", "close"))
    if "spread" not in df.columns:
        raise ValueError(f"{path}: bar export has no <SPREAD> column")
    if point is None:
        raise ValueError("bar exports give the spread in points: pass --point (the symbol's Point, e.g. 0.01)")
    spread = to_num(df["spread"]) * point
    step = np.diff(np.sort(np.unique(t)))
    if len(step) and np.median(step) != 60:
        raise ValueError(f"{path}: bars are {int(np.median(step))} s apart; export M1 bars")
    order = np.argsort(t, kind="stable")
    return dict(t=t[order], o=o[order], h=h[order], l=l[order], c=c[order], spread=spread[order], kind="bars", rows=len(df))


def infer_tick(prices):
    """Smallest price step present in the data, rounded to a power of ten."""
    p = np.unique(np.round(prices[np.isfinite(prices)][:2_000_000], 8))
    d = np.diff(p)
    d = d[d > 1e-9]
    if not len(d): return None
    return float(10 ** np.round(np.log10(d.min())))


def merge(parts):
    """Tick-derived minutes win over bar minutes for the same minute."""
    parts = sorted(parts, key=lambda p: 0 if p["kind"] == "ticks" else 1)
    keys = ("t", "o", "h", "l", "c", "spread")
    cat = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    src = np.concatenate([np.full(len(p["t"]), 0 if p["kind"] == "ticks" else 1, np.int8) for p in parts])
    order = np.lexsort((src, cat["t"]))
    cat = {k: v[order] for k, v in cat.items()}; src = src[order]
    keep = np.ones(len(cat["t"]), bool); keep[1:] = cat["t"][1:] != cat["t"][:-1]
    return {k: v[keep] for k, v in cat.items()}, src[keep]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("symbol", choices=["XAUUSD", "BTCUSD"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--tick", type=float, help="trade tick size (default: from the spec file, else inferred from the prices)")
    ap.add_argument("--point", type=float, help="the symbol's Point, needed for bar exports (default: from the spec file, else the tick size)")
    a = ap.parse_args(argv)
    os.makedirs(BROKER_DIR, exist_ok=True)
    spec_path = os.path.join(BROKER_DIR, f"{a.symbol}_spec.json")
    spec = json.load(open(spec_path)) if os.path.exists(spec_path) else {}
    point = a.point or spec.get("point") or a.tick or spec.get("tick_size")
    parts = []
    for f in a.files:
        enc, delim = sniff(f)
        cols = [norm(c) for c in pd.read_csv(f, sep=delim, encoding=enc, nrows=0).columns]
        k = kind_of(cols)
        p = import_ticks(f) if k == "ticks" else import_bars(f, point)
        p["file"] = os.path.basename(f); parts.append(p)
        print(f"{p['file']}: {k}, {p['rows']:,} rows -> {len(p['t']):,} minutes", flush=True)
    tick = a.tick or spec.get("tick_size") or infer_tick(np.concatenate([p["c"] for p in parts]))
    m, src = merge(parts)
    bad = (m["h"] < np.maximum(m["o"], m["c"]) - 1e-9) | (m["l"] > np.minimum(m["o"], m["c"]) + 1e-9) | (m["spread"] < 0)
    if bad.any():
        raise ValueError(f"{int(bad.sum())} minutes fail OHLC/spread sanity checks, e.g. t={int(m['t'][bad][0])}")
    half = m["spread"] / 2.0
    out = dict(t=m["t"], o=m["o"] + half, h=m["h"] + half, l=m["l"] + half, c=m["c"] + half, spread=m["spread"])
    np.savez(os.path.join(BROKER_DIR, f"{a.symbol}_1m.npz"), **out)
    gaps = np.diff(m["t"])
    sp_ticks = m["spread"] / tick
    fmt = lambda s: pd.Timestamp(int(s), unit="s").strftime("%Y-%m-%d %H:%M")
    info = dict(symbol=a.symbol, files=[dict(file=p["file"], kind=p["kind"], rows=int(p["rows"]), minutes=int(len(p["t"]))) for p in parts],
                minutes=int(len(m["t"])), minutes_from_ticks=int((src == 0).sum()), minutes_from_bars=int((src == 1).sum()),
                first=fmt(m["t"][0]), last=fmt(m["t"][-1]), clock="broker server time", tick_size=tick, point=point,
                spread_ticks=dict(median=float(np.median(sp_ticks)), p90=float(np.percentile(sp_ticks, 90)), max=float(sp_ticks.max())),
                gaps_over_1_hour=int((gaps > 3600).sum()), longest_gap_hours=round(float(gaps.max()) / 3600, 1) if len(gaps) else 0.0)
    json.dump(info, open(os.path.join(BROKER_DIR, f"{a.symbol}_import.json"), "w"), indent=2)
    if not spec:
        tmpl = dict(symbol_on_broker=None, tick_size=tick, point=point, contract_size=None, commission_per_lot_round_trip=None,
                    commission_percent_round_trip=0.0, account_currency=None, stops_level_points=None, swap_long=None, swap_short=None,
                    how_to_fill="MT5 Market Watch > right-click the symbol > Specification. contract_size: units per 1.0 lot "
                                "(gold usually 100, BTC usually 1). commission: per 1.0 lot, open plus close, in the account currency. "
                                "account_currency: USD, or USC for a cent account. Swaps are recorded but not yet modeled.")
        json.dump(tmpl, open(spec_path, "w"), indent=2)
        print("wrote", spec_path, "- fill in contract_size, commission_per_lot_round_trip and account_currency")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
