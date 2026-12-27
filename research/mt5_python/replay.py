#!/usr/bin/env python3
"""Runs loma_mt5.py through 2026 on recorded prices, with the stand-in fake_mt5.py in place of MT5, and compares its trades with the backtest.

    replay.py prices            price files for the replay out of the working folders of the backtest (LOMA_IMPROVE, TICK_DIR; see research/improve/best10_ticks.py)
    replay.py run BTC,XAU [from=2026-01-01] [to=2026-12-27] [every] [risk=0.5] [name=year_all]    every: a look every half second, without skipping the moments in which nothing can happen
    replay.py same BTC,XAU from=... to=...      runs these days both ways, with and without "every", and compares every request to the broker
    replay.py rules BTC         every signal of 2026: the program's rules on the backtest's own 1-hour bars against the backtest's own signals (also XAU)
    replay.py compare [NAME]    a finished run (year_all) against research/results/best10/ticks_2026_* and research/results/best_of/seven_m30.json, for research/results/mt5_python/
LOMA_REPLAY = working folder (about 3 GB). The published results are in research/results/mt5_python/."""
import csv, json, os, sys, tempfile, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RESEARCH = os.path.dirname(HERE); WORK = os.environ["LOMA_REPLAY"]; OUT = f"{RESEARCH}/results/mt5_python"
sys.path[:0] = [HERE, f"{HERE}/program"]
import fake_mt5 as F, loma_mt5 as L
FIRST, LAST = "2026-01-01", "2026-12-27"
#: contracts of the stand-in. Gold: 1 lot = 1 ounce, 0.60 USD per ounce and round trip, 6% a year overnight; Bitcoin: 1 lot = 0.01 Bitcoin (assumed), 20% a year overnight
SPEC = dict(XAU=dict(name="XAUUSD-ECNc", trade_contract_size=1.0, commission=0.30, yearly=0.06), BTC=dict(name="BTCUSD-ECNc", trade_contract_size=0.01, yearly=0.20))


def prices():
    """Bid path and spread of every element in hundredths, and the older one-minute bid bars."""
    sys.path[:0] = [f"{RESEARCH}/improve", RESEARCH]; os.environ.setdefault("HUMP_SYMBOL", "XAUUSD")
    import best10 as Z, tick_data as D
    a, b = pd.Timestamp(FIRST), pd.Timestamp(LAST); os.makedirs(WORK, exist_ok=True)
    def save(kind, old, **k):
        for n, v in k.items(): np.save(f"{WORK}/{kind}_{n}.npy", v)
        old.astype(float).to_pickle(f"{WORK}/{kind}_old.pkl"); print(kind, len(k["t"]), "elements;", len(old), "older minutes from", old.index[0], flush=True)
    old = Z.minutes("BTCUSD"); s = D.load_btc(a, b + pd.Timedelta(hours=2), old[(old.index >= a) & (old.index < b + pd.Timedelta(hours=2))])
    save("BTC", old[old.index < a] - 10.0, t=s.t.astype(np.int64) * 1000, known=(s.t.astype(np.int64) + 1) * 1000, sp=np.full(len(s.t), 2000, np.int32), **{c: (getattr(s, c) - 1000).astype(np.int32) for c in "ohlc"}); del s
    T, B, S = [], [], []
    for m in range(1, 13):                                                     # VT Markets' quotes as best10_ticks.py makes them
        z = np.load(f"{D.TICK_DIR}/gold/XAUUSD_2026-{m:02d}.npz"); t = z["t"]; t = (D.utc_to_server_s(t // 1000) - t // 1000) * 1000 + t; k = D._keep_first_ms(t) & (t >= a.value // 10**6) & (t < b.value // 10**6)
        t = t[k]; bid, ask = z["bid"][k].astype(np.int64), z["ask"][k].astype(np.int64); spr = (ask - bid).astype(float); half = D.VT_HALF * spr / np.median(spr); x = np.round((ask + bid) / 2000.0 - half, 2)
        T.append(t); B.append(np.round(x * 100).astype(np.int32)); S.append(np.round(np.maximum(np.round(2 * half, 2), 0.01) * 100).astype(np.int32))
    t = np.concatenate(T); old = Z.minutes("XAUUSD"); f = pd.Timestamp(int(t[0]) // 60000 * 60000, unit="ms"); save("XAU", old[old.index < f] - D.VT_HALF, t=t, o=np.concatenate(B), sp=np.concatenate(S))


def rules(kind):
    """The ten 1-hour strategies on the very bars of the backtest (mid prices), so that only the rules can differ."""
    sym = "BTCUSD" if kind == "BTC" else "XAUUSD"; os.environ["HUMP_SYMBOL"] = sym; sys.path[:0] = [f"{RESEARCH}/improve", RESEARCH]; import best10 as Z
    bars = Z.minutes(sym)
    if kind == "XAU":                                                           # 2026 out of the ticks, as best10_ticks.py does it
        import tick_data as D; parts = []; a, b = (pd.Timestamp(v).value // 10**6 for v in (FIRST, LAST))
        for m in range(1, 13):
            z = np.load(f"{D.TICK_DIR}/gold/XAUUSD_2026-{m:02d}.npz"); t = z["t"]; t = (D.utc_to_server_s(t // 1000) - t // 1000) * 1000 + t; k = D._keep_first_ms(t) & (t < b) & (t >= a)
            t = t[k]; mid = (z["ask"][k].astype(np.int64) + z["bid"][k]) / 2000.0; s, minute = D._groups(t // 60000); e = np.r_[s[1:], len(t)]
            parts.append(pd.DataFrame(dict(open=mid[s], high=np.maximum.reduceat(mid, s), low=np.minimum.reduceat(mid, s), close=mid[e - 1]), index=pd.to_datetime(minute * 60000, unit="ms")))
        new = pd.concat(parts); bars = pd.concat([bars[bars.index < new.index[0]], new])
    hour = Z.Hour(sym, bars=bars); d = hour.tf("H1")["t"]; ts = d.index.values; high, low, close = (d[c].values.tolist() for c in ("high", "low", "close")); a = int(np.searchsorted(ts, np.datetime64(FIRST))) - 1
    Z.setup(); picks = json.load(open(f"{Z.OUT}/picks.json"))["markets"][sym]["picks"]; total = equal = 0
    for p in picks:
        s = L.Strategy(next(r for r in L.STRATEGIES if r["key"] == f"{'bitcoin' if kind == 'BTC' else 'gold'}_{p['no']}")); q = dict(Z.P[p["index"]]); q["htf_step"] = 0; i, side, ref = hour.raw(q); want = {int(x): (int(y), float(z)) for x, y, z in zip(i, side, ref) if x >= a}; got = {}
        for n in range(a, len(close)):
            w = slice(max(0, n + 1 - L.BARS - L.WARM), n + 1); c = close[w]; line = L.macd_line(c, s.x["MACD_Fast"], s.x["MACD_Slow"])
            if (line[-1] >= 0) == (line[-2] >= 0): continue
            h, l = high[w], low[w]; x = L.last_signal(h[-L.BARS:], l[-L.BARS:], line[-L.BARS:], L.stochastic(h, l, c, s.x["Stoch_K"])[-L.BARS:], s.x)
            if x and hour.er[n] >= 0: got[n] = x
        same = [k for k in want if k in got and got[k][0] == want[k][0] and abs(got[k][1] - want[k][1]) < 1e-9]; total += len(want); equal += len(same)
        print(f"{s.name}: {len(want)} signals in the backtest, {len(got)} by the program, {len(same)} the same", flush=True)
    print(f"all: {equal} of {total}")


def market(kind, a=FIRST, b=LAST):
    """The market for the days a..b; everything before a becomes older one-minute bars."""
    g = lambda n: np.load(f"{WORK}/{kind}_{n}.npy", mmap_mode="r"); t = g("t"); i, j = np.searchsorted(t, [pd.Timestamp(v).value // 10**6 for v in (a, b)]); j = min(j + 7300, len(t)); old = pd.read_pickle(f"{WORK}/{kind}_old.pkl")
    cut = lambda n: np.asarray(g(n)[i:j]); names = "ohlc" if kind == "BTC" else "o"
    if i > 0:
        q = np.asarray(t[:i]) // 60000; s = np.r_[0, np.flatnonzero(np.diff(q)) + 1]; e = np.r_[s[1:], i]; o, h, l, c = (np.asarray(g(n)[:i]) for n in ("ohlc" if kind == "BTC" else "oooo"))
        old = pd.concat([old, pd.DataFrame(dict(open=o[s] / 100, high=np.maximum.reduceat(h, s) / 100, low=np.minimum.reduceat(l, s) / 100, close=c[e - 1] / 100), index=pd.to_datetime(q[s] * 60000, unit="ms"))])
    p = {n: cut(n) for n in names}; o, h, l, c = (p["o"],) * 4 if kind == "XAU" else (p[n] for n in "ohlc"); t = cut("t"); return F.Market(t=t, known=t if kind == "XAU" else cut("known"), o=o, h=h, l=l, c=c, sp=cut("sp"), old=old, **SPEC[kind])


GRID = 500
def up(ms): return int(-(-ms // GRID) * GRID)


class Driver:
    """Calls the program's look(). every=True: each half second. Else only when something can happen for it: a new bar, a waiting signal, a price better than any that
    it has seen since a trade was opened, the end of one of its own waits, a trade closed by the broker, and at least once a minute; and at once after a request, because time has
    passed since it read the prices, and in the first seconds after the start. (A stop moves only on a new best price or when such a wait ends.) replay.py same checks that both ways send the same requests at the same moments."""

    def __init__(self, bot, world, every=False): self.bot, self.w, self.every, self.best, self.looks, self.errors = bot, world, every, {}, 0, []

    def next(self):
        w = self.w; now = w.now
        if self.every or self.bot.waiting or self.bot.clock.monotonic() - self.bot.since < L.SETTLE + 1: return up(now + 1)
        end = now + 60000; found = [end]
        for m in w.m.values():
            i = m.seen(now); q = int(np.searchsorted(m.t, (int(m.t[i - 1]) // 1800000 + 1) * 1800000)) if i else 0
            if q < len(m.t): found.append(int(m.known[q]))
        for no, p in w.open.items():
            m = w.m[p["symbol"]]; _, bid, ask = m.quote(now); price = round((bid if p["side"] > 0 else ask) * 100); best = self.best.get(no)
            hold = max(self.bot.pause.get(no, 0), self.bot.moved.get(no, 0))
            if hold: found += [int((v + 1.7e9) * 1000) for v in (self.bot.pause.get(no, 0), self.bot.moved.get(no, 0)) if v]; best = price if best is None else best              # the program may not move this stop freely now: what it sees meanwhile does not count
            else: best = self.best[no] = price if best is None or (price - best) * p["side"] > 0 else best
            i, j = m.seen(now), m.seen(end); q = F.first_better(m.c, m.sp, i, j, p["side"], best); found += [int(m.known[q])] if q < j else []; q = F.first_hit(m.o, m.h, m.l, m.c, m.sp, i, j, p["side"], round(p["sl"] * 100), round(p["tp"] * 100))[0]; found += [int(m.known[q])] if q >= 0 else []
        return max(up(min(found)), up(now + 1))

    def run(self, end):
        while self.w.now < end:
            before = self.w.now; self.bot.look(); self.looks += 1; self.w.advance(self.next() if self.w.now == before else up(self.w.now + 1))


SETTINGS = "risk_percent = {risk}\nreal_cent_account = 12345678\n" + "\n".join(f"{r['key']} = yes" for r in L.STRATEGIES)


def start(world, folder, mode="trade", settings=None, say=None, **k):
    lines = []
    def note(text): lines.append((world.now, text))
    with open(f"{folder}/settings.txt", "w") as f: f.write(settings or SETTINGS.format(risk=0.5))
    bot = L.Bot(world, L.read_settings(f"{folder}/settings.txt"), mode, say or note, clock=world.clock, folder=folder, terminals=k.pop("terminals", lambda: [("C:\\MT5\\terminal64.exe", False)])); bot.lines = lines; return bot


def trades(world):
    """One row per trade, from the broker's records."""
    names = {s["inputs"]["MagicNumber"] + L.OWN: s["key"] for s in L.STRATEGIES}; stop = {o.position_id: o.sl for o in world.orders if o.sl}; rows = []; iso = lambda ms: str(np.datetime64(int(ms), "ms"))[:19].replace("T", " ")
    for no, deals in world.by_position.items():
        d = deals[0]; out = [x for x in deals if x.entry]; side = 1 if d.type == 0 else -1; m = world.m[d.symbol]; risk = abs(d.price - stop[no]); per = m.spec["trade_contract_size"] * d.volume * world.money
        rows.append(dict(preset=names[d.magic], entry=iso(d.time_msc), side="buy" if side > 0 else "sell", entry_price=d.price, first_stop=stop[no], lots=d.volume, exit=iso(out[-1].time_msc) if out else "", exit_price=out[-1].price if out else np.nan,
                         move_R=round((out[-1].price - d.price) * side / risk, 3) if out else np.nan, result_R=round(sum(x.profit + x.commission + x.swap for x in deals) / (risk * per), 3) if out else np.nan, money=round(sum(x.profit + x.commission + x.swap for x in deals), 2), ended={4: "stop", 5: "target", 3: "program"}[out[-1].reason] if out else "still open"))
    return pd.DataFrame(rows, columns=None if rows else ["preset", "entry", "side", "result_R"]).sort_values(["entry", "preset"]).reset_index(drop=True)


def run(kinds, a=FIRST, b=LAST, every=False, risk=0.5, only=None):
    t0 = time.time(); w = F.FakeMT5([market(k, a, b) for k in kinds], pd.Timestamp(a).value // 10**6 + 3600000); w.now = max([w.now] + [int(m.known[0]) for m in w.m.values()]); assert w.now < pd.Timestamp(b).value // 10**6, "in this period at least one of the markets has no prices: begin on a day from Monday to Friday"; print(f"prices loaded ({time.time() - t0:.0f}s)", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        text = SETTINGS.format(risk=risk); lines = text.splitlines(); on = [r["key"] for r in L.STRATEGIES if r["market"] in kinds and (only is None or r["key"] in only)]; lines = lines[:2] + [f"{r['key']} = {'yes' if r['key'] in on else 'no'}" for r in L.STRATEGIES]
        bot = start(w, folder, settings="\n".join(lines)); d = Driver(bot, w, every); d.run(pd.Timestamp(b).value // 10**6)
    run.sent = w.sent; t = trades(w); moves = [n for n, r in w.sent if r["action"] == 6]; days = pd.Series(moves).floordiv(86400000).value_counts() if moves else pd.Series([0]); a = w.account_info()
    facts = dict(markets=kinds, from_=str(np.datetime64(w.now, "ms")), looks=d.looks, trades=len(t), orders=sum(r["action"] == 1 for _, r in w.sent), stop_changes=len(moves), most_stop_changes_on_a_day=int(days.max()), days_over_500=int((days > 500).sum()), refused=sum(1 for _, x in bot.lines if "refused" in x), balance=round(w.balance, 2), equity=a.equity, seconds=round(time.time() - t0)); print(facts, flush=True)
    return t, facts, bot.lines


def reference():
    out = []
    for word, sym in (("bitcoin", "BTCUSD"), ("gold", "XAUUSD")):
        r = pd.read_csv(f"{RESEARCH}/results/best10/ticks_2026_{sym}_until_2026-12-27.csv"); r["preset"] = word + "_" + r.preset.astype(str); out.append(r)
    p = next(p for p in json.load(open(f"{RESEARCH}/results/best_of/seven_m30.json"))["picks"] if p["preset_file"])["trades"]; out.append(pd.DataFrame([dict(preset="bitcoin_30min", entry=x[0], exit=x[1], side=x[2], result_R=x[3]) for x in p]))
    return pd.concat(out, ignore_index=True)


def match(mine, ref):
    """Pairs of the same strategy and side whose entries are at most two minutes apart."""
    pairs, left = [], list(ref.index); et = pd.to_datetime(ref.entry)
    for i, x in mine.iterrows():
        k = [j for j in left if ref.preset[j] == x.preset and ref.side[j] == x.side and abs((et[j] - pd.Timestamp(x.entry)).total_seconds()) <= 120]
        if k: pairs.append((i, k[0])); left.remove(k[0])
    return pairs, sorted(set(mine.index) - {i for i, _ in pairs}), left


def compare(name):
    """The published comparison: every trade of the run beside its twin in the backtest."""
    t = pd.read_csv(f"{WORK}/run_{name}.csv"); facts = json.load(open(f"{WORK}/run_{name}.json"))["facts"]; ref = reference(); pairs, extra, missing = match(t, ref); twin = dict(pairs)
    t["backtest_R"] = [ref.result_R[twin[i]] if i in twin else np.nan for i in t.index]; t["backtest_exit"] = [ref.exit[twin[i]] if i in twin else "" for i in t.index]; t["same_trade"] = ["yes" if i in twin else "only the program" for i in t.index]
    lost = ref.loc[missing]; more = pd.DataFrame(dict(preset=lost.preset, entry=lost.entry, side=lost.side, entry_price=lost.entry_price, first_stop=lost.first_stop, backtest_R=lost.result_R, backtest_exit=lost.exit, same_trade="only the backtest"))
    x = pd.concat([t.drop(columns="money"), more]).sort_values(["entry", "preset"]); os.makedirs(OUT, exist_ok=True); x.to_csv(f"{OUT}/replay_2026.csv", index=False)
    g = (t.result_R - t.backtest_R).dropna().abs(); d = dict(period=f"{FIRST} to {LAST}", program=L.VERSION, looks=facts["looks"], trades=len(t), backtest=len(ref), same=len(pairs), only_program=len(extra), only_backtest=len(missing), result_within_0_05R=int((g <= 0.05).sum()), result_within_0_1R=int((g <= 0.1).sum()),
             more_than_0_5R_apart=int((g > 0.5).sum()), widest_R=round(float(g.max()), 2), stop_changes=facts["stop_changes"], most_stop_changes_on_a_day=facts["most_stop_changes_on_a_day"], orders_refused=facts["refused"], still_open=int((t.ended == "still open").sum()))
    json.dump(d, open(f"{OUT}/replay_2026.json", "w"), indent=1); print(json.dumps(d, indent=1))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""; opt = dict(v.split("=") for v in sys.argv[2:] if "=" in v)
    if what == "prices": prices()
    elif what == "rules": rules(sys.argv[2])
    elif what == "run":
        L.MOVE, L.JUMP = float(opt.get("move", L.MOVE)), float(opt.get("jump", L.JUMP))
        t, facts, lines = run(sys.argv[2].split(","), opt.get("from", FIRST), opt.get("to", LAST), "every" in sys.argv, float(opt.get("risk", 0.5)), opt["only"].split(",") if "only" in opt else None); name = opt.get("name", sys.argv[2].replace(",", "_"))
        t.to_csv(f"{WORK}/run_{name}.csv", index=False); json.dump(dict(facts=facts, lines=[(str(np.datetime64(n, "ms")), x) for n, x in lines]), open(f"{WORK}/run_{name}.json", "w"), indent=0)
        ref = reference(); ref = ref[ref.preset.isin(set(r["key"] for r in L.STRATEGIES if r["market"] in sys.argv[2].split(",")) if "only" not in opt else opt["only"].split(",")) & (ref.entry >= opt.get("from", FIRST)) & (ref.entry < opt.get("to", LAST))].reset_index(drop=True); pairs, extra, missing = match(t, ref)
        print(f"{len(t)} trades, {len(ref)} in the backtest, {len(pairs)} the same; extra {len(extra)}, missing {len(missing)}"); print(t.loc[extra].to_string() if extra else "", ref.loc[missing].to_string() if missing else "")
        g = np.array([t.result_R[i] - ref.result_R[j] for i, j in pairs]); print("difference in R: average", np.nanmean(g).round(4), "widest", np.nanmax(np.abs(g)).round(3)) if len(g) else None
    elif what == "same":
        both = []
        for every in (False, True): run(sys.argv[2].split(","), opt["from"], opt["to"], every); both.append(run.sent)
        n = sum(a == b for a, b in zip(*both)); print(f"{opt['from']} to {opt['to']}: {len(both[0])} and {len(both[1])} requests, {n} the same" + ("" if both[0] == both[1] else "  DIFFERENT")); sys.exit(both[0] != both[1])
    elif what == "compare": compare(sys.argv[2] if len(sys.argv) > 2 else "year_all")
    else: sys.exit(__doc__)
