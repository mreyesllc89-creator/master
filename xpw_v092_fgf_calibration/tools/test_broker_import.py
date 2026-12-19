"""Tests for the MT5 import and the broker data source, on synthetic MT5-format files.
Run: python3 test_broker_import.py   (uses a temporary data/broker folder; touches nothing else)"""
import json, os, random, sys, tempfile
import numpy as np

TMP = os.environ.get("XPW_TEST_DIR") or tempfile.mkdtemp(prefix="xpw_broker_test_")
os.environ["XPW_BROKER_DIR"] = TMP
import xpw_mt5_import as I, xpw_data, xpw_run as R

rng = np.random.default_rng(7)
T0 = 1_700_000_000 // 86400 * 86400          # a midnight, server clock
TICK = 0.01


def synth_ticks(t_start, days):
    """Random-walk bid/ask ticks on trading hours (Mon-Fri, 01:00-23:59), spread 15-40 ticks."""
    ts, bids, asks = [], [], []
    t = t_start; bid = 2000.0
    while t < t_start + days * 86400:
        dow = ((t // 86400) + 4) % 7; hour = (t % 86400) // 3600
        if dow in (5, 6) or hour == 0:
            t += 60; continue
        for _ in range(int(rng.integers(1, 6))):
            bid = round(bid + float(rng.normal(0, 0.15)), 2)
            spr = round(float(rng.integers(15, 41)) * TICK, 2)
            ts.append(t + int(rng.integers(0, 60)) + 0.001 * int(rng.integers(0, 1000))); bids.append(bid); asks.append(round(bid + spr, 2))
        t += 60
    order = np.argsort(ts, kind="stable")
    return np.array(ts)[order], np.array(bids)[order], np.array(asks)[order]


def write_ticks(path, ts, bids, asks, enc):
    lines = ["<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>"]
    pb = pa = None
    for t, b, a in zip(ts, bids, asks):
        s = int(t); ms = int(round((t - s) * 1000))
        d = np.datetime64(s, "s").astype(object)
        fb = "" if b == pb else f"{b:.2f}"; fa = "" if a == pa else f"{a:.2f}"      # MT5 leaves unchanged sides blank
        lines.append(f"{d:%Y.%m.%d}\t{d:%H:%M:%S}.{ms:03d}\t{fb}\t{fa}\t\t\t6")
        pb, pa = b, a
    data = "\r\n".join(lines) + "\r\n"
    open(path, "wb").write((b"\xff\xfe" + data.encode("utf-16-le")) if enc == "utf-16" else data.encode("utf-8"))


def truth_minutes(ts, bids, asks):
    m = (ts.astype(np.int64) // 60) * 60
    out = {}
    for k in np.unique(m):
        s = m == k
        b = bids[s]; a = asks[s]
        out[int(k)] = (b[0], b.max(), b.min(), b[-1], float((a - b).mean()))
    return out


def write_bars(path, truth, keys):
    lines = ["<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>"]
    for k in keys:
        o, h, l, c, sp = truth[k]
        d = np.datetime64(k, "s").astype(object)
        lines.append(f"{d:%Y.%m.%d}\t{d:%H:%M:%S}\t{o:.2f}\t{h:.2f}\t{l:.2f}\t{c:.2f}\t10\t0\t{int(round(sp / TICK))}")
    open(path, "wb").write(b"\xff\xfe" + ("\r\n".join(lines) + "\r\n").encode("utf-16-le"))


checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        print("FAIL:", msg); sys.exit(1)


# 1) ticks (UTF-8) for days 7..20, bars (UTF-16) for days 0..10 (overlap 7..10: ticks must win)
ts, bids, asks = synth_ticks(T0 + 7 * 86400, 14)
tt = truth_minutes(ts, bids, asks)
ts0, b0, a0 = synth_ticks(T0, 11)
tb = truth_minutes(ts0, b0, a0)
write_ticks(os.path.join(TMP, "ticks.csv"), ts, bids, asks, "utf-8")
write_bars(os.path.join(TMP, "bars.csv"), tb, sorted(tb))
I.main(["XAUUSD", os.path.join(TMP, "ticks.csv"), os.path.join(TMP, "bars.csv"), "--point", "0.01"])
z = np.load(os.path.join(TMP, "XAUUSD_1m.npz"))
t, o, h, l, c, sp = (z[k] for k in ("t", "o", "h", "l", "c", "spread"))
check(np.all(np.diff(t) > 0), "times strictly increasing")
expect = dict(tb); expect.update(tt)                      # tick minutes replace bar minutes
check(len(t) == len(expect), f"minute count {len(t)} vs {len(expect)}")
err = 0.0
for i, k in enumerate(t):
    eo, eh, el, ec, es = expect[int(k)]
    if int(k) in tb and int(k) not in tt:
        es = round(es / TICK) * TICK                       # bars carry the spread rounded to points
    half = es / 2
    err = max(err, abs(o[i] - (eo + half)), abs(h[i] - (eh + half)), abs(l[i] - (el + half)), abs(c[i] - (ec + half)), abs(sp[i] - es))
check(err < 1e-9, f"OHLC/spread mismatch {err}")
info = json.load(open(os.path.join(TMP, "XAUUSD_import.json")))
check(info["minutes_from_ticks"] == len(tt) and info["minutes_from_bars"] == len(expect) - len(tt), "merge counts")
check(abs(info["tick_size"] - 0.01) < 1e-12, f"inferred tick {info['tick_size']}")
spec = json.load(open(os.path.join(TMP, "XAUUSD_spec.json")))
check(spec["contract_size"] is None and spec["tick_size"] == 0.01, "spec template written")

# 2) UTF-16 tick export with chunking across chunk borders gives the same minutes
write_ticks(os.path.join(TMP, "ticks16.csv"), ts, bids, asks, "utf-16")
p8 = I.import_ticks(os.path.join(TMP, "ticks.csv"), chunksize=10**9)
p16 = I.import_ticks(os.path.join(TMP, "ticks16.csv"), chunksize=777)
check(all(np.allclose(p8[k], p16[k], rtol=0, atol=1e-12) for k in ("t", "o", "h", "l", "c", "spread")), "UTF-16 + chunked import equals UTF-8 import")

# 3) broker spec -> costs: 7 USD per lot round trip, 100 oz contract -> 0.07 USD per 0.01 lot = 7 ticks of 0.01
spec.update(contract_size=100, commission_per_lot_round_trip=7.0, account_currency="USD", symbol_on_broker="XAUUSD-ECNc")
json.dump(spec, open(os.path.join(TMP, "XAUUSD_spec.json"), "w"))
s = R.broker_spec("XAUUSD")
check(abs(s["usd_per_unit"] - 1.0) < 1e-12 and abs(s["commPts"] * s["tick"] * s["usd_per_unit"] - 0.07) < 1e-12, f"commission conversion {s}")
spec.update(account_currency="USC", commission_per_lot_round_trip=700.0)
json.dump(spec, open(os.path.join(TMP, "XAUUSD_spec.json"), "w"))
check(abs(R.broker_spec("XAUUSD")["commPts"] - 7.0) < 1e-9, "cent account commission")

# 4) end-to-end on the broker source: runs, spread really is the broker's, and costs cut profit
mk = R.Market("XAUUSD", source="broker")
check(mk.offset == 0 and np.allclose(mk.msp * s["tick"], sp), "broker spread per minute reaches the engine")
import xpw_search2 as S
prng = random.Random(3); ran = 0; worse = 0; traded = 0
for si, style in enumerate(S.STYLES):
    for d, _ in S.DIRS:
        p = S.sample(prng, "XAUUSD", 5, style, d, False)
        r1 = mk.run(p); r0 = mk.run(p, cost_mult=0.0); r2 = mk.run(p, cost_mult=2.0)
        ran += 1
        if r1["n"]:
            traded += 1
            if r2["pnl"].sum() <= r1["pnl"].sum() + 1e-9 or r1["n"] != r2["n"]: worse += 1
            # every trade with costs is exactly entry spread/2 + exit spread/2 + commission worse when paths match
            if r0["n"] == r1["n"] and np.array_equal(r0["entry_i"], r1["entry_i"]) and np.array_equal(r0["exit_i"], r1["exit_i"]) and np.array_equal(r0["reason"], r1["reason"]):
                check(np.all(r0["pnl"] - r1["pnl"] >= mk.spec["commPts"] * mk.spec["tick"] - 1e-9), "costs never improve a trade")
check(traded >= 5, f"only {traded} of {ran} configurations traded on the synthetic data")
check(worse == traded, f"doubling costs must not help: {worse}/{traded}")
print(f"OK: {checks} checks, {ran} configurations run on the broker source ({traded} traded)")
