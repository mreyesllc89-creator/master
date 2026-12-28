#!/usr/bin/env python3
"""Runs mirador.py through 2026 on recorded prices, with the stand-in fake_mt5.py in place of MT5, and compares its trades with the backtest.

    replay.py prices            price files for the replay out of the working folders of the backtest (LOMA_IMPROVE, TICK_DIR; see research/improve/best10_ticks.py)
    replay.py run BTC,XAU [from=2026-01-01] [to=2026-12-27] [every] [shadow] [risk=0.5] [name=year_all]    every: a look every half second, without skipping the moments in which nothing can happen; shadow: in shadow mode
    replay.py same BTC,XAU from=... to=... [shadow]      runs these days both ways, with and without "every", and compares every request to the broker
    replay.py run BTC only=btc_m2_atr,btc_m2_step from=2026-05-15 to=2026-11-14 half=5 shadow name=list_1      rows of the user's list (only=list: all 48; without only: the eleven slow strategies); half: half the spread of Bitcoin in USD (10)
    replay.py list A,B,C TICKS  finished runs of the list together against the trades of the tick backtest (a file with row, setup, entry, exit, side, result_R), for research/results/mt5_python/
    replay.py rules BTC         every signal of 2026: the program's rules on the backtest's own 1-hour bars against the backtest's own signals (also XAU)
    replay.py paper [NAME] [SHADOW]    a finished run in shadow mode (year_shadow) against the same days in trade mode (year_all): is the score on paper the same?
    replay.py compare [NAME]    a finished run (year_all) against research/results/best10/ticks_2026_* and research/results/best_of/seven_m30.json, for research/results/mt5_python/
LOMA_REPLAY = working folder (about 3 GB). The published results are in research/results/mt5_python/."""
import csv, json, os, sys, tempfile, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RESEARCH = os.path.dirname(HERE); WORK = os.environ["LOMA_REPLAY"]; OUT = f"{RESEARCH}/results/mt5_python"
sys.path[:0] = [HERE, f"{HERE}/program"]
import fake_mt5 as F, mirador as L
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


def market(kind, a=FIRST, b=LAST, half=10.0):
    """The market for the days a..b; everything before a becomes older one-minute bars."""
    g = lambda n: np.load(f"{WORK}/{kind}_{n}.npy", mmap_mode="r"); t = g("t"); i, j = np.searchsorted(t, [pd.Timestamp(v).value // 10**6 for v in (a, b)]); j = min(j + 7300, len(t)); old = pd.read_pickle(f"{WORK}/{kind}_old.pkl")
    cut = lambda n: np.asarray(g(n)[i:j]); names = "ohlc" if kind == "BTC" else "o"
    if i > 0:
        q = np.asarray(t[:i]) // 60000; s = np.r_[0, np.flatnonzero(np.diff(q)) + 1]; e = np.r_[s[1:], i]; o, h, l, c = (np.asarray(g(n)[:i]) for n in ("ohlc" if kind == "BTC" else "oooo"))
        old = pd.concat([old, pd.DataFrame(dict(open=o[s] / 100, high=np.maximum.reduceat(h, s) / 100, low=np.minimum.reduceat(l, s) / 100, close=c[e - 1] / 100), index=pd.to_datetime(q[s] * 60000, unit="ms"))])
    shift = int(round((10.0 - half) * 100)) if kind == "BTC" else 0; old = old + shift / 100
    p = {n: cut(n) + np.int32(shift) for n in names}; o, h, l, c = (p["o"],) * 4 if kind == "XAU" else (p[n] for n in "ohlc"); t = cut("t"); return F.Market(t=t, known=t if kind == "XAU" else cut("known"), o=o, h=h, l=l, c=c, sp=cut("sp") - np.int32(2 * shift), old=old, **SPEC[kind])


GRID = 500
def up(ms): return int(-(-ms // GRID) * GRID)


class Driver:
    """Calls the program's look(). every=True: each half second. Else only when something can happen for it: a new bar, a waiting signal, a price better than any that
    it has seen since a trade was opened, the end of one of its own waits, a trade closed by the broker, and at least once a minute; and at once after a request, because time has
    passed since it read the prices, and in the first seconds after the start. (A stop moves only on a new best price or when such a wait ends.) replay.py same checks that both ways send the same requests at the same moments."""

    def __init__(self, bot, world, every=False):
        self.x = {s.key: s for s in bot.all}; self.charts = {}; [self.charts.setdefault(s.kind, set()).add(L.SECONDS[s.chart] * 1000) for s in bot.on]
        self.bot, self.w, self.every, self.best, self.looks, self.errors = bot, world, every, {}, 0, []

    def next(self):
        w = self.w; now = w.now
        if self.every or self.bot.waiting or self.bot.clock.monotonic() - self.bot.since < L.SETTLE + 1: return up(now + 1)
        end = now + 60000; found = [end]
        mine = {no: (self.bot.by_magic[p["magic"]], p, p["t"] // 1000) for no, p in w.open.items()} if self.bot.mode == "trade" else {q["no"]: (self.x[q["key"]], dict(symbol=q["symbol"], side=q["side"], sl=q["stop"], tp=q["target"]), q["opened"] // 1000) for q in self.bot.m.running()}
        def first(m, t): q = int(np.searchsorted(m.t, t)); return [int(m.known[q])] if q < len(m.t) and t > m.t[max(0, m.seen(now) - 1)] else []
        for m in w.m.values():
            i = m.seen(now); last = int(m.t[i - 1]) if i else 0; every = {60000} if any(p["symbol"] == m.name for _, p, _ in mine.values()) else next(v for k, v in self.charts.items() if k == ("XAU" if "XAU" in m.name else "BTC"))
            for step in every: found += first(m, (last // step + 1) * step)      # the first price of the next bar, or of the next minute while a trade is open
        for no, (s, p, opened) in mine.items():
            m = w.m[p["symbol"]]; _, bid, ask = m.quote(now); price = round((bid if p["side"] > 0 else ask) * 100); best = self.best.get(no)
            if s.hold: found += first(m, (opened + s.hold * 60) * 1000)
            hold = max(self.bot.pause.get(no, 0), self.bot.moved.get(no, 0) if s.x["TrailMode"] == L.RISK else 0)
            if hold: found += [int((v + 1.7e9) * 1000) for v in {self.bot.pause.get(no, 0), hold} if v]; best = price if best is None else best              # the program may not move this stop freely now: what it sees meanwhile does not count
            else: best = self.best[no] = price if best is None or (price - best) * p["side"] > 0 else best
            i, j = m.seen(now), m.seen(end)
            if s.x["TrailMode"] in (L.RISK, L.STEP): q = F.first_better(m.c, m.sp, i, j, p["side"], best); found += [int(m.known[q])] if q < j else []
            q = F.first_hit(m.o, m.h, m.l, m.c, m.sp, i, j, p["side"], round(p["sl"] * 100), round(p["tp"] * 100))[0]; found += [int(m.known[q])] if q >= 0 else []
        return max(up(min(found)), up(now + 1))

    def run(self, end):
        while self.w.now < end:
            before = self.w.now; self.bot.look(); self.looks += 1; self.w.advance(self.next() if self.w.now == before else up(self.w.now + 1))


SLOW = [r["row"] for r in L.STRATEGIES if not r["on"]]                          # the eleven that are not on the list
def settings(on, risk=0.5): return f"risk_percent = {risk}\nreal_cent_account = 12345678\n" + "\n".join(f"{k} = {'trade' if k in on else 'no'}" for k in L.ROWS)
SETTINGS = settings(SLOW)


def start(world, folder, mode="trade", settings=None, say=None, **k):
    lines = []
    def note(text): lines.append((world.now, text))
    with open(f"{folder}/settings.txt", "w") as f: f.write(settings or SETTINGS)
    mt5 = L.Shadow(F.Package(world), folder, say or note, clock=world.clock) if mode == "shadow" else world; L.KEEP = 3600; os.fsync = lambda f: None          # here the notebook is copied to the disk once an hour instead of once a minute: only to save time
    bot = L.Bot(mt5, L.read_settings(f"{folder}/settings.txt"), mode, say or note, clock=world.clock, folder=folder, terminals=k.pop("terminals", lambda: [("C:\\MT5\\terminal64.exe", False)])); bot.lines = lines; bot.asked_for = world.sent
    if mode == "shadow":                                                        # what 4_TRADE would have sent to the broker
        send, bot.asked_for = mt5.order_send, []
        def order_send(r): before = world.now; answer = send(r); bot.asked_for.append((before + round(L.DELAY * 1000), dict(r), answer.retcode)); return answer
        mt5.order_send = order_send
    return bot


def paper(book):
    """One row per shadow trade, from the notebook of shadow mode, in the same form as trades() below."""
    iso = lambda ms: str(np.datetime64(int(ms), "ms"))[:19].replace("T", " "); rows = []
    for q in book["trades"]:
        over = q["closed"] is not None; rows.append(dict(preset=q["key"], entry=iso(q["opened"]), side="buy" if q["side"] > 0 else "sell", entry_price=q["entry"], first_stop=q["first"], lots=q["lots"], exit=iso(q["closed"]) if over else "", exit_price=q["exit"] if over else np.nan,
                         move_R=round((q["exit"] - q["entry"]) * q["side"] / abs(q["entry"] - q["first"]), 3) if over else np.nan, result_R=round(L.result_R(q), 3) if over else np.nan, money=round(q["profit"] + q["overnight"], 2) if over else 0.0, ended=q["how"] or "still open"))
    return pd.DataFrame(rows, columns=None if rows else ["preset", "entry", "side", "result_R"]).sort_values(["entry", "preset"]).reset_index(drop=True)


def trades(world):
    """One row per trade, from the broker's records."""
    names = {s["inputs"]["MagicNumber"] + L.OWN: s["key"] for s in L.STRATEGIES}; stop = {o.position_id: o.sl for o in world.orders if o.sl}; rows = []; iso = lambda ms: str(np.datetime64(int(ms), "ms"))[:19].replace("T", " ")
    for no, deals in world.by_position.items():
        d = deals[0]; out = [x for x in deals if x.entry]; side = 1 if d.type == 0 else -1; m = world.m[d.symbol]; risk = abs(d.price - stop[no]); per = m.spec["trade_contract_size"] * d.volume * world.money
        rows.append(dict(preset=names[d.magic], entry=iso(d.time_msc), side="buy" if side > 0 else "sell", entry_price=d.price, first_stop=stop[no], lots=d.volume, exit=iso(out[-1].time_msc) if out else "", exit_price=out[-1].price if out else np.nan,
                         move_R=round((out[-1].price - d.price) * side / risk, 3) if out else np.nan, result_R=round(sum(x.profit + x.commission + x.swap for x in deals) / (risk * per), 3) if out else np.nan, money=round(sum(x.profit + x.commission + x.swap for x in deals), 2), ended={4: "stop", 5: "target", 3: "program"}[out[-1].reason] if out else "still open"))
    return pd.DataFrame(rows, columns=None if rows else ["preset", "entry", "side", "result_R"]).sort_values(["entry", "preset"]).reset_index(drop=True)


def run(kinds, a=FIRST, b=LAST, every=False, risk=0.5, only=None, mode="trade", half=10.0):
    t0 = time.time(); w = F.FakeMT5([market(k, a, b, half) for k in kinds], pd.Timestamp(a).value // 10**6 + 3600000); w.now = max([w.now] + [int(m.known[0]) for m in w.m.values()]); assert w.now < pd.Timestamp(b).value // 10**6, "in this period at least one of the markets has no prices: begin on a day from Monday to Friday"; print(f"prices loaded ({time.time() - t0:.0f}s)", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        only = SLOW if only is None else [r[0] for r in L.LIST] if only == ["list"] else only; on = {r["row"] for r in L.STRATEGIES if r["market"] in kinds and r["row"] in only}
        bot = start(w, folder, mode, settings=settings(on, risk)); d = Driver(bot, w, every); d.run(pd.Timestamp(b).value // 10**6); run.files = {}; a = bot.m.account_info()
        if mode == "shadow": bot.unlink(); run.files = {n: open(f"{folder}/{n}", encoding="utf-8").read() for n in L.shadow_files(1)}; assert not w.sent and not w.open, "shadow mode has sent an order"
    run.sent = sent = bot.asked_for; t = trades(w) if mode == "trade" else paper(bot.m.book.d); moves = [x[0] for x in sent if x[1]["action"] == 6]; days = pd.Series(moves).floordiv(86400000).value_counts() if moves else pd.Series([0])
    facts = dict(mode=mode, markets=kinds, from_=str(np.datetime64(w.now, "ms")), looks=d.looks, trades=len(t), orders=sum(x[1]["action"] == 1 for x in sent), stop_changes=len(moves), most_stop_changes_on_a_day=int(days.max()), days_over_500=int((days > 500).sum()), refused=sum(1 for _, x in bot.lines if "refused" in x), balance=round(a.balance, 2), equity=a.equity, seconds=round(time.time() - t0)); print(facts, flush=True)
    return t, facts, bot.lines


def reference():
    out = []
    for word, sym in (("bitcoin", "BTCUSD"), ("gold", "XAUUSD")):
        r = pd.read_csv(f"{RESEARCH}/results/best10/ticks_2026_{sym}_until_2026-12-27.csv"); r["preset"] = word + "_" + r.preset.astype(str); out.append(r)
    p = next(p for p in json.load(open(f"{RESEARCH}/results/best_of/seven_m30.json"))["picks"] if p["preset_file"])["trades"]; out.append(pd.DataFrame([dict(preset="bitcoin_30min", entry=x[0], exit=x[1], side=x[2], result_R=x[3]) for x in p]))
    return pd.concat(out, ignore_index=True)


def match(mine, ref):
    """Pairs of the same strategy and side whose entries are at most two minutes apart."""
    pairs, free = [], {}
    for j, preset, side, at in zip(ref.index, ref.preset, ref.side, pd.to_datetime(ref.entry)): free.setdefault((preset, side), []).append((j, at))
    for i, preset, side, at in zip(mine.index, mine.preset, mine.side, pd.to_datetime(mine.entry)):
        some = free.get((preset, side), []); k = next((q for q in some if abs((q[1] - at).total_seconds()) <= 120), None)
        if k: pairs.append((i, k[0])); some.remove(k)
    return pairs, sorted(set(mine.index) - {i for i, _ in pairs}), sorted(j for v in free.values() for j, _ in v)


def compare(name):
    """The published comparison: every trade of the run beside its twin in the backtest."""
    t = pd.read_csv(f"{WORK}/run_{name}.csv"); facts = json.load(open(f"{WORK}/run_{name}.json"))["facts"]; ref = reference(); pairs, extra, missing = match(t, ref); twin = dict(pairs)
    t["backtest_R"] = [ref.result_R[twin[i]] if i in twin else np.nan for i in t.index]; t["backtest_exit"] = [ref.exit[twin[i]] if i in twin else "" for i in t.index]; t["same_trade"] = ["yes" if i in twin else "only the program" for i in t.index]
    lost = ref.loc[missing]; more = pd.DataFrame(dict(preset=lost.preset, entry=lost.entry, side=lost.side, entry_price=lost.entry_price, first_stop=lost.first_stop, backtest_R=lost.result_R, backtest_exit=lost.exit, same_trade="only the backtest"))
    x = pd.concat([t.drop(columns="money"), more]).sort_values(["entry", "preset"]); os.makedirs(OUT, exist_ok=True); x.to_csv(f"{OUT}/replay_2026.csv", index=False)
    g = (t.result_R - t.backtest_R).dropna().abs(); d = dict(period=f"{FIRST} to {LAST}", program=L.VERSION, looks=facts["looks"], trades=len(t), backtest=len(ref), same=len(pairs), only_program=len(extra), only_backtest=len(missing), result_within_0_05R=int((g <= 0.05).sum()), result_within_0_1R=int((g <= 0.1).sum()),
             more_than_0_5R_apart=int((g > 0.5).sum()), widest_R=round(float(g.max()), 2), stop_changes=facts["stop_changes"], most_stop_changes_on_a_day=facts["most_stop_changes_on_a_day"], orders_refused=facts["refused"], still_open=int((t.ended == "still open").sum()))
    json.dump(d, open(f"{OUT}/replay_2026.json", "w"), indent=1); print(json.dumps(d, indent=1))


def the_list(names, ticks):
    """The 48 rows: what the program made of them against the tick backtest that the list is from. The way of the price is compared (move_R): commission and overnight cost are not in it."""
    t = pd.concat([pd.read_csv(f"{WORK}/run_{n}.csv") for n in names]); ref = pd.read_csv(ticks); a, b = "2026-05-16", "2026-11-14"; t = t[(t.entry >= a) & (t.entry < b)].sort_values(["entry", "preset"]).reset_index(drop=True); pairs, extra, missing = match(t, ref); twin = dict(pairs); row = {s["key"]: s["row"] for s in L.STRATEGIES}
    t["backtest_R"] = [ref.result_R[twin[i]] if i in twin else np.nan for i in t.index]; t["row"] = t.preset.map(row); ref["row"] = ref.preset.map(row); t["same_trade"] = ["yes" if i in twin else "only the program" for i in t.index]; pf = lambda v: L.factor_of([x for x in v if x == x]); rows = []
    for key, market, tf, system, listed, n in L.LIST:
        x, y = t[t.row == key], ref[ref.row == key]; g = (x.move_R - x.backtest_R).dropna().abs(); rows.append(dict(row=key, market=market, tf=tf, system=system, list_pf=listed, list_trades=n, backtest_pf_before_commission=round(pf(y.result_R), 2), program_trades=len(x), program_pf_before_commission=round(pf(x.move_R), 2), same_trades=int((x.same_trade == "yes").sum()), within_0_1R=int((g <= 0.1).sum()), backtest_R=round(y.result_R.sum(), 1), program_R=round(x.move_R.sum(), 1)))
    q = pd.DataFrame(rows); os.makedirs(OUT, exist_ok=True); q.to_csv(f"{OUT}/list48_2026.csv", index=False); g = (t.move_R - t.backtest_R).dropna().abs()
    d = dict(period=f"{a} to 2026-11-13", program=L.VERSION, trades=len(t), backtest=len(ref), same=len(pairs), only_program=len(extra), only_backtest=len(missing), result_within_0_05R=int((g <= 0.05).sum()), result_within_0_1R=int((g <= 0.1).sum()), more_than_0_5R_apart=int((g > 0.5).sum()), program_R=round(t.move_R.sum(), 1), backtest_R=round(ref.result_R.sum(), 1)); json.dump(d, open(f"{OUT}/list48_2026.json", "w"), indent=1)
    print(q.to_string(index=False)); print(json.dumps(d)); t.to_csv(f"{WORK}/list48_trades.csv", index=False); ref.loc[missing].to_csv(f"{WORK}/list48_missing.csv", index=False)


def on_paper(name, shadow):
    """Shadow mode against trade mode on the same prices. The cost of the broker is not known to shadow mode, so the way of the price (move_R) is compared, and apart from it the overnight cost."""
    a, b = (pd.read_csv(f"{WORK}/run_{n}.csv") for n in (name, shadow)); facts = json.load(open(f"{WORK}/run_{shadow}.json"))["facts"]; pairs, extra, missing = match(b, a); x = b.loc[[i for i, _ in pairs]].reset_index(drop=True); y = a.loc[[j for _, j in pairs]].reset_index(drop=True); same = {c: (x[c] == y[c]) | (x[c].isna() & y[c].isna()) for c in ("entry", "entry_price", "first_stop", "exit", "exit_price", "ended")}
    every = np.logical_and.reduce(list(same.values())); g = (x.move_R - y.move_R).abs(); d = dict(period=f"{FIRST} to {LAST}", program=L.VERSION, shadow_trades=len(b), trades=len(a), same=len(pairs), only_shadow=len(extra), only_trade=len(missing), entry_to_the_second=int(same["entry"].sum()), exit_to_the_second=int(same["exit"].sum()), all_alike=int(every.sum()),
             widest_R=round(float(g.max()), 3), shadow_R=round(float(b.result_R.sum()), 2), shadow_R_before_night=round(float(b.move_R.sum()), 2), trade_R_before_costs=round(float(a.move_R.sum()), 2), trade_R=round(float(a.result_R.sum()), 2), orders_that_left_the_program=0, looks=facts["looks"])
    json.dump(d, open(f"{OUT}/shadow_2026.json", "w"), indent=1); print(json.dumps(d, indent=1)); k = ~every
    if k.any(): print(pd.concat([x[k][["preset", "entry", "exit", "exit_price", "move_R", "ended"]], y[k][["exit", "exit_price", "move_R", "ended"]].add_suffix("_trade")], axis=1).to_string())
    if extra or missing: print("only shadow:\n", b.loc[extra].to_string(), "\nonly trade:\n", a.loc[missing].to_string())


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""; opt = dict(v.split("=") for v in sys.argv[2:] if "=" in v)
    if what == "prices": prices()
    elif what == "rules": rules(sys.argv[2])
    elif what == "run":
        L.MOVE, L.JUMP = float(opt.get("move", L.MOVE)), float(opt.get("jump", L.JUMP))
        t, facts, lines = run(sys.argv[2].split(","), opt.get("from", FIRST), opt.get("to", LAST), "every" in sys.argv, float(opt.get("risk", 0.5)), opt["only"].split(",") if "only" in opt else None, "shadow" if "shadow" in sys.argv else "trade", float(opt.get("half", 10))); name = opt.get("name", sys.argv[2].replace(",", "_"))
        for n, text in run.files.items(): open(f"{WORK}/run_{name}_{n}", "w", encoding="utf-8").write(text)
        t.to_csv(f"{WORK}/run_{name}.csv", index=False); json.dump(dict(facts=facts, lines=[(str(np.datetime64(n, "ms")), x) for n, x in lines]), open(f"{WORK}/run_{name}.json", "w"), indent=0)
        ref = reference(); ref = ref[ref.preset.isin(set(r["key"] for r in L.STRATEGIES if r["market"] in sys.argv[2].split(",") and ("only" not in opt or r["row"] in opt["only"].split(",")))) & (ref.entry >= opt.get("from", FIRST)) & (ref.entry < opt.get("to", LAST))].reset_index(drop=True); pairs, extra, missing = match(t, ref)
        print(f"{len(t)} trades, {len(ref)} in the backtest, {len(pairs)} the same; extra {len(extra)}, missing {len(missing)}"); print(t.loc[extra].to_string() if extra else "", ref.loc[missing].to_string() if missing else "")
        g = np.array([t.result_R[i] - ref.result_R[j] for i, j in pairs]); print("difference in R: average", np.nanmean(g).round(4), "widest", np.nanmax(np.abs(g)).round(3)) if len(g) else None
    elif what == "same":
        both = []
        for every in (False, True): run(sys.argv[2].split(","), opt["from"], opt["to"], every, only=opt["only"].split(",") if "only" in opt else None, mode="shadow" if "shadow" in sys.argv else "trade"); both.append(run.sent)
        n = sum(a == b for a, b in zip(*both)); print(f"{opt['from']} to {opt['to']}: {len(both[0])} and {len(both[1])} requests, {n} the same" + ("" if both[0] == both[1] else "  DIFFERENT")); sys.exit(both[0] != both[1])
    elif what == "paper": on_paper(*(sys.argv[2:4] if len(sys.argv) > 3 else ("year_all", "year_shadow")))
    elif what == "list": the_list(sys.argv[2].split(","), sys.argv[3])
    elif what == "compare": compare(sys.argv[2] if len(sys.argv) > 2 else "year_all")
    else: sys.exit(__doc__)
