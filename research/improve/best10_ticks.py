"""The ten presets in 2026 on finer prices with the EA's order handling (hump_tick.simulate_tick: stops and targets on the cent, the trailing on every tick, the spread at entry in the stop of a sell).
usage: best10_ticks.py BTCUSD [half spread in USD, default 10] [weekdays]   Binance one-second prices       best10_ticks.py XAUUSD   Dukascopy's ticks at VT Markets' costs (spread 0.15 USD, 0.60 USD commission per ounce)
       weekdays: Bitcoin at a broker that shows no prices on Saturday and Sunday (bars, signals and stops from the weekday prices only)
       until=2026-12-27: prices up to the start of that day (UTC) instead of 16 December; every result then goes to files of its own (..._until_2026-12-27), the published ones stay
       best10_ticks.py months FOLDER [_raw]   gold month files for TICK_DIR out of a public copy of Dukascopy's ticks (XAUUSD-2026-MM-*.parquet of huggingface.co/datasets/CarlosSilva1/xauusd-ticks); _raw: Dukascopy's own hourly files to compare it with
TICK_DIR = folder with btc/ and gold/ month files (tick_download.py); LOMA_IMPROVE as for best10.py. The ten come from picks.json and are compared with trades_2026_*.csv of best10.py check (both in research/results/best10); the gold run also needs best10.py pool pre first (it writes second_XAUUSD.json).
Every run also stores each signal's own trade, as if the preset were free, and the minute closes in LOMA_IMPROVE/res/best10_signals_*.npz for account_best10.py."""
import json, lzma, os, sys, time, numpy as np, pandas as pd


def months(folder, raw=None):
    """one month file per month; every hour that Dukascopy itself gave out (raw) must be the same tick for tick"""
    import collections, pyarrow.parquet as pq
    seen = collections.Counter(); names = sorted(f for f in os.listdir(folder) if f.endswith(".parquet"))
    for m in dict.fromkeys(f[7:14] for f in names):
        d = pd.concat([pq.read_table(f"{folder}/{f}", columns=["timestamp", "bid_price", "ask_price"]).to_pandas() for f in names if f[7:14] == m]); t = d.timestamp.values.astype("datetime64[ms]").astype(np.int64); bid, ask = (np.round(d[c].values * 1000).astype(np.int32) for c in ("bid_price", "ask_price")); assert (np.diff(t) >= 0).all()
        for f in sorted(q for q in os.listdir(raw) if q.startswith(m) and q.endswith(".bi5")) if raw else []:
            h = pd.Timestamp(f"{f[:10]} {f[11:13]}:00").value // 10**6; i, j = np.searchsorted(t, [h, h + 3600000]); b = open(f"{raw}/{f}", "rb").read(); x = np.frombuffer(lzma.decompress(b), dtype=">i4").reshape(-1, 5) if b else np.zeros((0, 5), int)
            same = j - i == len(x) and (t[i:j] - h == x[:, 0]).all() and (ask[i:j] == x[:, 1]).all() and (bid[i:j] == x[:, 2]).all(); seen["the same" if same else "different"] += 1; seen["ticks compared"] += len(x)
        np.savez_compressed(f"{os.environ['TICK_DIR']}/gold/XAUUSD_{m}.npz", t=t, bid=bid, ask=ask); print(m, len(t), "ticks,", "hours compared with Dukascopy's own files so far:", dict(seen), flush=True)


if sys.argv[1] == "months": months(*sys.argv[2:]); sys.exit()
WEEKDAYS = "weekdays" in sys.argv; UNTIL = next((v[6:] for v in sys.argv if v.startswith("until=")), None); sys.argv = [v for v in sys.argv if v != "weekdays" and not v.startswith("until=")]; SYMBOL = sys.argv[1]; os.environ["HUMP_SYMBOL"] = SYMBOL
import best10 as Z
import core as K, tick_data as D, hump_tick as T
OUT = Z.OUT; HALF = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0; BTC = SYMBOL == "BTCUSD"; COMM = 0.0 if BTC else 0.60; t0 = time.time()
FIRST, LAST = pd.Timestamp("2026-01-01"), pd.Timestamp(UNTIL or "2026-12-16") + pd.Timedelta(hours=2 if BTC else 0)

old = Z.minutes(SYMBOL); TAG = f"{SYMBOL}{'' if not BTC or HALF == 10 else f'_{2 * HALF:.0f}'}{'_weekdays' if WEEKDAYS else ''}{f'_until_{UNTIL}' if UNTIL else ''}"; assert BTC or not WEEKDAYS
if BTC:
    ref = old[(old.index >= FIRST) & (old.index < LAST)]; sec = D.load_btc(FIRST, LAST, ref); bars, st, en = D.btc_m1(sec); m1 = bars / D.BTC_DIV; same = (m1.values.round(2) == ref.reindex(m1.index).values.round(2)).all(1)
    print(f"{len(m1)} minutes from {len(sec.t)} seconds, {int(same.sum())} equal to the one-minute bars", flush=True)
    if WEEKDAYS: old = old[old.index.dayofweek < 5]; k = m1.index.dayofweek < 5; m1, st, en = m1[k], st[k], en[k]
    stream = T.second_stream(sec, st, en, HALF, D.BTC_DIV, 0); hour = Z.Hour(SYMBOL, bars=pd.concat([old[old.index < FIRST], m1]))
else:
    have = [m for m in D.gold_months_available() if m >= "2026"]; print("gold ticks of", have, flush=True); assert have == [f"2026-{q:02d}" for q in range(1, 13)]; parts = []; off = 0; at, ab, aa, q0, q1 = [], [], [], [], []
    for m in have:                                                     # month by month: VT's quotes on the cent, the spread scaled by Dukascopy's own (tick_replay.GoldSpan.quotes)
        z = np.load(f"{D.TICK_DIR}/gold/XAUUSD_{m}.npz"); t = z["t"]; srv = (D.utc_to_server_s(t // 1000) - t // 1000) * 1000 + t
        k = D._keep_first_ms(srv) & (srv < LAST.value // 10**6) & (srv >= FIRST.value // 10**6); srv = srv[k]; b, a = z["bid"][k].astype(np.int64), z["ask"][k].astype(np.int64)
        spr = (a - b).astype(float); mid = (a + b) / 2000.0; half = D.VT_HALF * spr / np.median(spr); bid = np.round(mid - half, 2); ask = np.round(bid + np.maximum(np.round(2 * half, 2), 0.01), 2); s, mi = D._groups(srv // 60000); e = np.r_[s[1:], len(srv)]
        parts.append(pd.DataFrame(dict(open=mid[s], high=np.maximum.reduceat(mid, s), low=np.minimum.reduceat(mid, s), close=mid[e - 1]), index=pd.to_datetime(mi * 60000, unit="ms"))); at.append(srv); ab.append(bid); aa.append(ask); q0.append(s + off); q1.append(e + off); off += len(srv)
    m1 = pd.concat(parts); FIRST = m1.index[0]; assert m1.index.is_monotonic_increasing and not m1.index.duplicated().any()
    stream = T.tick_stream(np.concatenate(at), np.concatenate(ab), np.concatenate(aa), np.concatenate(q0), np.concatenate(q1)); hour = Z.Hour(SYMBOL, bars=pd.concat([old[old.index < FIRST], m1]))
go = int(np.searchsorted(hour.t, np.datetime64(FIRST))); assert (hour.t[go:] == m1.index.values).all(); print(f"prices ready ({time.time() - t0:.0f}s)", flush=True)

Z.setup(); d = json.load(open(f"{OUT}/picks.json")); RP = Z.SYM[SYMBOL]["ref"]; rate = hour.rate; rows = []; res = []; alone = []
for a in d["markets"][SYMBOL]["picks"]:
    p = Z.P[a["index"]]; x = a["inputs"]; i, side, ref = hour.raw(p); e = hour.er[i] - go; k = e >= 0; i, side, ref, e = i[k], side[k], ref[k], e[k]; sg = np.zeros((len(i), 6)); sg[:, 0] = i; sg[:, 1] = side; er = e.copy()
    for q in range(len(i)):                                            # BuildTradePlan's distances: points x bid / ReferencePrice at the first tick of the new bar
        _, bid, ask = stream.quote(stream.rq0[e[q]], int(side[q])); ps = bid / RP; hs = 0.5 * (ask - bid); sg[q, 2] = ref[q] - side[q] * x["SL_Buffer_Points"] * 0.01 * ps
        risk = ask - T._round_near(sg[q, 2] - hs, 0.01) if side[q] > 0 else T._round_near(sg[q, 2] + hs, 0.01) - bid
        if not (risk > 0 and risk / 0.01 >= x["MinSL_Points"] * ps and risk / 0.01 <= x["MaxSL_Points"] * ps): er[q] = -1
    z = np.zeros(1); play = lambda sg, er: T.simulate_tick(sg, er, stream.rq0, stream.rq1, stream.bar_bh, stream.bar_al, stream.mode, *stream.arr, 0, 1440, 0.0, 0.0, 1.0, 1, float(x["TP_RR"]), float(x["TrailStartR"]), float(x["TrailDistanceR"]), x["MaxSpread_Points"] * 0.01, 0.0, 1e18, 0.0, COMM, 0,
                                         0, -1, 0, 0, 1, np.zeros(len(m1), np.int64), z, z, z, x["TrailStep_Points"] * 0.01, 0.01, 0.01, 0.0, 0, 1, 1, 1, -1, 0, 1)
    t, own = (pd.DataFrame(r, columns=T.COLS) for r in (play(sg, er), np.concatenate([play(sg[q:q + 1], er[q:q + 1]) for q in np.where(er >= 0)[0]])))
    for u, to in ((t, rows), (own, alone)): days = u.exit_ms // 86400000 - u.entry_ms // 86400000; u["net"] = u.r - u.entry_px * rate / 365.0 * days / u.risk; u["no"] = a["no"]; to.append(u)
    _, _, y = hour.trades(p, x, go, usd=HALF if BTC else 0.375); ye = y[:, 1].astype(np.int64) - go; both = np.intersect1d(ye, t.entry_row.astype(int)); yr = dict(zip(ye, y[:, 3])); tr = dict(zip(t.entry_row.astype(int), t.net)); gap = np.array([tr[q] - yr[q] for q in both])
    f = lambda v: f"{len(v)} trades {v.mean():+.3f} PF {np.maximum(v, 0).sum() / np.maximum(-v, 0).sum():.2f}"
    res.append(dict(no=a["no"], ticks=Z.record(t.net.values), minutes=Z.record(y[:, 3]), same_entry=int(len(both)), mean_gap=round(float(gap.mean()), 4), widest_gap=round(float(np.abs(gap).max()), 3))); print(a["no"], "ticks", f(t.net.values), "| minutes, same costs", f(y[:, 3]), "| same entry", len(both), "ticks minus minutes", gap.mean().round(4), "widest", np.abs(gap).max().round(3), flush=True)
X = pd.concat(rows); g = X.net.values; mo = X.entry_ms.values.astype("int64").astype("datetime64[ms]").astype("datetime64[M]").astype(int); o = np.argsort(X.exit_ms.values, kind="stable")
five = dict(**Z.record(g), interval=Z.interval(mo, g), drop=Z.drop(g[o]), months={str(np.datetime64(int(q), "M")): round(float(g[mo == q].sum()), 1) for q in np.unique(mo)}); print("five", five, f"({time.time() - t0:.0f}s)")
w = X.sort_values(["entry_ms", "no"]); five["against_the_list"] = Z.match(SYMBOL, pd.DataFrame(dict(preset=w.no.values, entry=pd.to_datetime(w.entry_ms.values.astype("int64"), unit="ms"), side=np.where(w.side > 0, "buy", "sell"), result_R=w.net.values))); print("against the list", five["against_the_list"])
json.dump(dict(first=str(m1.index[0]), last=str(m1.index[-1]), costs=f"{2 * HALF:.0f} USD spread, 20% a year overnight" if BTC else "VT Markets: spread 0.15 USD, 0.60 USD commission per ounce, 6% a year overnight", five=five, picks=res), open(f"{OUT}/ticks_{TAG}.json", "w"), indent=1)
s = lambda v: pd.to_datetime(v.astype("int64"), unit="ms").dt.strftime("%Y-%m-%d %H:%M:%S")
pd.DataFrame(dict(preset=w.no, entry=s(w.entry_ms), side=np.where(w.side > 0, "buy", "sell"), entry_price=w.entry_px.round(2), first_stop=w.sl0.round(2), exit=s(w.exit_ms), exit_price=w.exit_px.round(2), result_R=w.net.round(3), ended=w.reason.map({1: "stop", 2: "target", 7: "still open"}))).to_csv(f"{OUT}/ticks_2026_{TAG}.csv", index=False)
W = pd.concat(alone, ignore_index=True); np.savez_compressed(f"{K.HERE}/res/best10_signals_{TAG}.npz", minute=m1.index.values.astype("datetime64[m]").astype(np.int64), close=m1.close.values, half=HALF if BTC else D.VT_HALF, commission=COMM, rate=rate, **{c: W[c].values for c in ("no", "side", "entry_ms", "exit_ms", "entry_q", "exit_q", "entry_px", "exit_px", "sl0", "risk", "r", "net", "reason")}); print(len(W), "signals with their own trade stored for account_best10.py")
if not BTC: R = dict(prices="Dukascopy, one minute (made from the ticks)", **Z.again(hour, SYMBOL)); json.dump(R, open(f"{OUT}/second_{TAG}.json", "w"), indent=1); [print(k, v) for k, v in R.items()]      # the second price source in the one-minute test, costs of best10.py check
