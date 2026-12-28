"""The smallest tests that would notice my mistakes. Each one must pass with the program as it is."""
import contextlib, copy, functools, io, json, os, shutil, sys, tempfile, time
import numpy as np, pandas as pd
import tests as T, fake_mt5 as F

def L(): return T.L

def main_run(x, mode, seconds):
    """The program's own main() with the clock of the stand-in, until so many seconds after the signal's bar."""
    m = L(); w = x.w; end = x.t + int(seconds * 1000); c = w.clock; keep = m.HERE, m.prepare_window, m.Bot.__init__.__defaults__, m.Shadow.__init__.__defaults__, m.Diary.__init__.__defaults__
    class Watch:
        time, monotonic, localtime = c.time, c.monotonic, c.localtime
        def sleep(self, s):
            if w.now >= end: raise KeyboardInterrupt
            c.sleep(s)
    k = Watch(); made = []; init = m.Bot.__init__; f = io.StringIO(); process = F.Package(w); m.HERE = x.folder; m.prepare_window = lambda: None
    m.Bot.__init__.__defaults__ = (k, x.folder, lambda: x.terminals, lambda p: True); m.Shadow.__init__.__defaults__ = (k,); m.Diary.__init__.__defaults__ = (k, "mirador"); uninit = m.Bot.unlink
    def unlink(self): made.append(self) if self not in made else None; return uninit(self)
    m.Bot.unlink = unlink
    try:
        with contextlib.redirect_stdout(f): code = m.main(["mirador.py", mode], mt5=process)
    finally: m.HERE, m.prepare_window, m.Bot.__init__.__defaults__, m.Shadow.__init__.__defaults__, m.Diary.__init__.__defaults__ = keep; m.Bot.unlink = uninit
    return code, f.getvalue(), made, process

def t01_main_shadow():
    """main() itself in shadow mode: one shadow trade, nothing sent, a log of its own"""
    x = T.World(at=-60); code, text, made, process = main_run(x, "shadow", 60)
    assert not x.w.sent, ("REAL ORDERS WERE SENT", len(x.w.sent), x.w.sent[0]); assert code == 0 and "SHADOW MODE" in text and type(made[0].m).__name__ == "Shadow" and len(made[0].m.book.d["trades"]) == 1, text[-600:]
    logs = os.listdir(f"{x.folder}/logs"); assert logs and all(q.startswith("shadow_") for q in logs), logs; return None

def t03_saved_at_the_end():
    """Ctrl+C: the two files show the state of the last moment"""
    x = T.World(at=-60); main_run(x, "shadow", 3037); d = json.load(open(next(f"{x.folder}/{q}" for q in os.listdir(x.folder) if q.startswith("shadow_") and q.endswith(".json")))); assert d["last"] >= x.w.now // 1000 - x.w.ahead - 2, (d["last"], x.w.now // 1000 - x.w.ahead)

def t05_disk_full():
    x = T.shadow().go(60); keep = os.replace
    def full(a, b): raise OSError(28, "No space left on device")
    os.replace = full; wait = L().time.sleep; L().time.sleep = lambda s: None
    try: x.go(400)
    finally: os.replace = keep; L().time.sleep = wait
    assert x.said("I cannot write my notes. Is the disk full?") and len(x.book()) == 1; x.end()

def t06_zero_price():
    """one price in MT5's list has a bid of 0 (or an ask of 0): no trade ends at 0"""
    for key, side in (("bitcoin_3", 1), ("gold_1", -1)):
        x = T.shadow(key); q = T.open_trade(x); assert q["side"] == side, q["side"]; real = x.w.copy_ticks_range
        def ticks(*a): r = real(*a); r = r.copy(); r["bid"][len(r) // 2:len(r) // 2 + 1] = 0.0; r["ask"][len(r) // 2:len(r) // 2 + 1] = 0.0; return r
        x.w.copy_ticks_range = ticks; x.go(400, step=20); assert q["closed"] is None, (q["closed"], q["exit"], q["how"]); x.end()

def t07_exact_touch():
    """the price touches the stop to the cent, the target too"""
    P = type("P", (), {}); m = L(); s = m.Shadow.__new__(m.Shadow); t = np.array([1, 2, 3]); 
    for side in (1, -1):
        q = dict(side=side, stop=100.0, target=0.0); bid = np.array([100.0 + side * .5, 100.0, 100.0 + side * .5]); r = s.first(q, (t, bid, bid), 0); assert r == (2, 100.0, "stop"), r; assert m.Shadow.reached(q, 100.0, 100.0) == "stop"
        q = dict(side=side, stop=50.0 if side > 0 else 150.0, target=100.0); bid = np.array([100.0 - side * .5, 100.0, 100.0 - side * .5]); r = s.first(q, (t, bid, bid), 0); assert r == (2, 100.0, "target"), r

def t08_old_price():
    """after a restart of MT5 the price is at first an older one than the last that was seen, beyond the present stop: it does not count"""
    x = T.shadow("bitcoin_3"); q = T.open_trade(x); T.hand(x); bad = q["stop"] - q["side"] * 50.0; real = x.w.symbol_info_tick; until = x.w.now + 5000
    def tick(name):
        r = real(name); return r._replace(time=r.time - 60, time_msc=r.time_msc - 60000, bid=bad, ask=bad + 20) if x.w.now < until else r
    x.w.symbol_info_tick = tick; ticks = x.w.copy_ticks_range; x.w.copy_ticks_range = lambda name, a, b, f: ticks(name, a, b, f) if a < b else None          # the stand-in stops with an error when "from" is later than "to"
    for _ in range(4): x.paper.positions_get(); x.w.advance(x.w.now + 1000)
    assert q["closed"] is None, (q["closed"], q["exit"]); x.end()

def t09_list_lags():
    """the newest seven seconds are not in MT5's list yet: the stop is found all the same, at the right price"""
    for key in ("bitcoin_5", "bitcoin_3"):
        x, q, end = T.off(12, 900, "stop"); real = x.w.copy_ticks_range
        def ticks(name, a, b, flags): r = real(name, a, b, flags); return r[r["time_msc"] <= x.w.now - 7000]
        x.w.copy_ticks_range = ticks; T.until_closed(x, step=20); assert (q["closed"], q["exit"], q["how"]) == T.first_end(x, q, x.changes), q; x.end(); break


def back_inside(x, q, end, away=0.25, least=600):
    """The first moment at least so many seconds after this end at which the price stands again on the good side of the stop (by a quarter of 1R)."""
    m = x.w.m[q["symbol"]]; R = abs(q["entry"] - q["first"]); i = int(np.searchsorted(m.t, end[0] + least * 1000)); p = (m.c + (m.sp if q["side"] < 0 else 0)) / 100
    k = np.flatnonzero((p[i:] - q["stop"]) * q["side"] > away * R); return int(m.t[i + k[0]]) if len(k) else None

def cases(hours=6, how="stop", within=48):
    """Open shadow trades whose stop is reached while nobody looks, and whose price comes back later."""
    for key in ("bitcoin_3", "bitcoin_1", "gold_1", "bitcoin_4", "gold_3", "gold_4", "bitcoin_5"):
        for no in range(sum(q[1] == key for q in T.T_signals(key))):
            x = T.shadow(key, no); q = T.open_trade(x); end = T.off_until(x, q, hours, 900)
            if end and end[2] == how:
                back = back_inside(x, q, end)
                if back and back < end[0] + within * 3600000: yield x, q, end, back; continue
            x.end()

def t42_market_away_back_inside():
    """as shadow_market_away, but the price is back on the good side of the stop when the market comes back: only the prices of the time in between show the end"""
    n = 0
    for x, q, end, back in cases():
        x.w.slow = 15; x.w.lazy = True; x.w.gone.add(q["symbol"]); x.go((back - x.t) / 1000, step=5); assert q["closed"] is None; x.w.gone.clear(); x.go((back - x.t) / 1000 + 100); assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end(); n += 1
    assert n >= 2, n

def t02_short_break():
    """the connection breaks for 100 seconds; meanwhile the stop is reached and the price comes back; the prices of the break come 15 seconds after the first question"""
    n = 0
    for key in ("bitcoin_3", "bitcoin_1", "gold_1", "bitcoin_4", "gold_3", "gold_4", "bitcoin_5"):
        for no in range(sum(q[1] == key for q in T.T_signals(key))):
            x = T.shadow(key, no)
            try: q = T.open_trade(x)
            except IndexError: x.end(); continue
            end = T.off_until(x, q, 30, 900)
            if not end or end[2] != "stop": x.end(); continue
            m = x.w.m[q["symbol"]]; name = q["symbol"]; k = int(np.searchsorted(m.t, end[0])); c = m.c.copy(); c[k + 1:] += int(q["side"] * 0.3 * abs(q["entry"] - q["first"]) * 100); m.o = m.h = m.l = m.c = c          # one price at the stop, then back
            for chart, b in m.bars.items():
                b = m.bars[chart] = b.copy(); late = b["time"] * 1000 > end[0]
                for f in ("open", "high", "low", "close"): b[f][late] += int(q["side"] * 0.3 * abs(q["entry"] - q["first"]) * 100) / 100
            x.go((end[0] - x.t) / 1000 - 50, step=20)
            if q["closed"] or q["stop"] != q["first"]: x.end(); continue
            x.w.slow = 15; x.w.lazy = True; x.w.terminal["connected"] = False; x.go((end[0] - x.t) / 1000 + 45); assert q["closed"] is None; x.w.terminal["connected"] = True; x.go((end[0] - x.t) / 1000 + 200); assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end(); n += 1
            if n == 2: return
    assert False, n


def t26_list_and_summary():
    """every column of the list and every line of the summary against the notebook; the files are the ones that the program itself has written, in another time zone than UTC"""
    x = T.shadow("gold_1", kinds=["BTC", "XAU"], only=False); os.environ["TZ"] = "America/New_York"; time.tzset()
    try: x.go(6 * 86400 + 100, step=60)
    finally: os.environ["TZ"] = "UTC"; time.tzset()
    d = x.paper.book.d; r = pd.read_csv(f"{x.folder}/shadow_trades.csv", keep_default_na=False, dtype=str); assert len(r) == len(d["trades"]) > 4; at = lambda ms: str(pd.Timestamp(ms // 1000, unit="s"))
    for (_, v), q in zip(r.iterrows(), d["trades"]):
        over = q["closed"] is not None; right = dict(strategy=q["key"], market=q["symbol"], side="buy" if q["side"] > 0 else "sell", lots=q["lots"], opened=at(q["opened"]), entry=q["entry"], first_stop=q["first"], closed=at(q["closed"]) if over else "", exit=q["exit"] if over else "", how=q["how"] or "still open",
                     result_R=f"{(q['profit'] + q['overnight']) / q['money']:.3f}" if over else "", result=f"{q['profit'] + q['overnight']:.2f}" if over else "", nights=q["nights"], currency="USC", spread=20.0 if "BTC" in q["symbol"] else 0.15, mt5_clock="UTC+2")
        for k, want in right.items(): assert v[k] == str(want), (k, v[k], want)
    text = open(f"{x.folder}/shadow_summary.txt").read(); lines = text.splitlines(); every = [q for q in d["trades"] if q["closed"]]
    def figures(line): f = line[41:].split(); return f[-4:]
    def right(mine): over = [(q["profit"] + q["overnight"]) / q["money"] for q in mine if q["closed"]]; won = sum(v for v in over if v > 0); lost = -sum(v for v in over if v < 0); return (f"{won / lost:.2f}" if lost else None), [str(len(over)), str(sum(v > 0 for v in over)), f"{sum(over):+.2f}R", str(len(mine) - len(over))]
    for s in L().STRATEGIES:
        mine = [q for q in d["trades"] if q["key"] == s["key"]]
        if mine: line = next(q for q in lines if q.startswith(s["name"] + "  ")); pf, f = right(mine); assert figures(line) == f and (pf is None or line[41:].split()[-5] == pf), (s["key"], line, pf, f)
    keys = [s["key"] for s in L().STRATEGIES if s["row"] in ("gold_m10_atr", "btc_m3_sma", "btc_m30_atr")]; other = copy.deepcopy(d); [q.update(key=keys[n % len(keys)]) for n, q in enumerate(other["trades"])]; row = {s["key"]: s["row"] for s in L().STRATEGIES}; text2 = L().shadow_summary(other).splitlines()          # the same trades as if the rows of the list had made them
    for name, market, tf, system, listed, _ in L().LIST: line = next(q for q in text2 if q.startswith(f"{market:7}{tf:5}{system}")); pf, f = right([q for q in other["trades"] if row[q["key"]] == name]); assert figures(line) == f and line[41:].split()[0] == f"{listed:.2f}" and (pf is None or line[41:].split()[1] == pf), (name, line, pf, f)
    assert not any("not on the list" in q for q in text2); money = top = d["start"]; drop = 0.0
    for q in sorted(every, key=lambda q: q["closed"]): money += q["profit"] + q["overnight"]; top = max(top, money); drop = max(drop, 1 - money / top)
    assert drop > 0 and f"counted after each closed trade: {100 * drop:.1f}%" in text and f"In play money: {money - d['start']:+,.2f}" in text, (drop, text); assert "It was running 100% of that time" in text, text[:400]; x.end()

def t24_once_an_hour():
    """no trade for hours: the two files are written all the same"""
    x = T.shadow("bitcoin_5", at=-7200); x.go(-100); text = open(f"{x.folder}/shadow_summary.txt").read(); last = text.split("last look ")[1][:16]; assert pd.Timestamp(last) >= pd.Timestamp(x.w.now // 1000 - x.w.ahead - 3700, unit="s"), (last, pd.Timestamp(x.w.now // 1000 - x.w.ahead, unit="s")); x.end()

def t48_breaks_in_the_summary():
    """off for two hours, 70 times for three minutes: the share of the time and the newest breaks"""
    x = T.shadow("bitcoin_5", at=-30000); x.go(-29000); x.w.now += 7200000; x.go((x.w.now - x.t) / 1000 + 60)
    for _ in range(61): x.w.now += 180000; x.go((x.w.now - x.t) / 1000 + 5)
    x.paper.save(); d = x.paper.book.d; text = open(f"{x.folder}/shadow_summary.txt").read(); off = 7200 + 61 * 180; share = 100 * (1 - off / (d["last"] - d["begin"])); said = float(text.split("It was running ")[1].split("%")[0]); assert abs(said - share) < 2, (said, share)
    newest = time.strftime("%Y-%m-%d %H:%M", time.gmtime(d["off"][-1][1])); assert f"to {newest}" in text and "and 2 times before that" in text, text[-300:]; x.end()

def t16_killed():
    """the window is closed (no good-bye) just after a stop was moved, and just after a trade ended: nothing is lost"""
    x = T.shadow("bitcoin_3").go(100); q = x.book()[0]; T.hand(x); new = round(q["stop"] + q["side"] * 100.0, 2); r = x.paper.order_send(dict(action=6, symbol=q["symbol"], position=q["no"], sl=new, tp=q["target"], magic=q["magic"])); assert r.retcode == 10009
    x.start("shadow").go(130); assert x.book()[0]["stop"] == new, (x.book()[0]["stop"], new); q = x.book()[0]; T.hand(x)
    r = x.paper.order_send(dict(action=1, symbol=q["symbol"], position=q["no"], volume=q["lots"], type=1 if q["side"] > 0 else 0, price=1.0, magic=q["magic"], comment="Mirador close")); assert r.retcode == 10009; end = q["closed"], q["exit"], q["how"]; x.start("shadow").go(200); q = x.book()[0]; assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end()

def t25_seen_is_young():
    """killed at any moment: the notebook on the disk is at most a minute old"""
    x = T.shadow("bitcoin_3").go(1830); d = json.load(open(x.paper.book.path)); assert x.w.now // 1000 - x.w.ahead - d["last"] <= 61, x.w.now // 1000 - x.w.ahead - d["last"]; x.end()

def t19_numbers():
    """the notebook was damaged: a new trade never gets the number of an old one"""
    x = T.shadow("bitcoin_3").go(100); old = x.book()[0]["no"]; path = x.paper.book.path; open(path, "w").write("{"); x.text = x.text.replace("bitcoin_1 = no", "bitcoin_1 = trade"); x.start("shadow").go(200); T.hand(x); _, bid, ask = x.w.m["BTCUSD-ECNc"].quote(x.w.now); ask = float(ask)
    r = x.paper.order_send(dict(action=1, symbol="BTCUSD-ECNc", volume=0.1, type=0, price=ask, sl=ask - 900.0, tp=ask + 900.0, magic=x.by("bitcoin_1"))); assert r.retcode == 10009 and x.book()[0]["no"] > old, (x.book()[0]["no"], old); x.end()

def t23_first_stop():
    """the program's other notes are gone after the stop has moved: 1R is still the first stop"""
    x = T.shadow("bitcoin_3").go(100); q = x.book()[0]; T.hand(x); R = abs(q["entry"] - q["first"]); assert x.paper.order_send(dict(action=6, symbol=q["symbol"], position=q["no"], sl=round(q["stop"] + q["side"] * 0.4 * R, 2), tp=q["target"], magic=q["magic"])).retcode == 10009
    for n in os.listdir(x.folder):
        if n.startswith("memory_"): os.remove(f"{x.folder}/{n}")
    x.start("shadow").go(200); n = x.bot.mem.d["open"][str(q["no"])]; assert abs(n["R"] - R) < 0.011, (n, R); x.end()

def t89_brake_file():
    x = T.shadow("bitcoin_3").go(100); open(x.bot.brake_file, "w").write("x"); x.lines.clear(); x.start("shadow").go(130); assert not x.said("NO NEW TRADES"), x.lines; os.remove(x.bot.brake_file); x.end()

def t37_check_locked():
    """locked, and something is missing that shadow mode needs: 3_SHADOW is not ready"""
    def check(change, word):
        x = T.World("bitcoin_3", kinds=["BTC", "XAU"], only=False); x.text = x.text.replace("trading = yes", "trading = no"); x.start("check"); change(x); keep = open; m = L(); n = m.check(x.bot); assert n and x.said("PROBLEM") and x.lines[-2].startswith("3_SHADOW: NOT READY: " + word), (word, x.lines[-3:]); x.end()
    def few(x):
        for m in x.w.m.values(): m.rates = lambda c, now, count, real=m.rates: real(c, now, min(count, 500) if c == L().H1 else count)
    check(few, "Gold")
    def nothing(x): real = x.w.symbol_info_tick; x.w.symbol_info_tick = lambda name: None if name.startswith("XAU") else real(name)
    check(nothing, "Gold")

def t40_check_folder():
    x = T.World("bitcoin_3", kinds=["BTC", "XAU"], only=False); x.text = x.text.replace("trading = yes", "trading = no"); x.start("check"); m = L(); real = open
    def full(path, *a, **k):
        if str(path).endswith("test.tmp"): raise PermissionError("no")
        return real(path, *a, **k)
    m.open = full
    try: n = m.check(x.bot)
    finally: del m.open
    assert n and x.lines[-2].startswith("3_SHADOW: NOT READY: Folder"), x.lines[-3:]; x.end()

def t39_check_clock():
    for ahead, said in ((7200, False), (10800, False), (0, True), (28800, True)):
        x = T.World("bitcoin_3", kinds=["BTC", "XAU"], only=False, ahead=ahead); L().check(x.start("check").bot); assert x.said("NOTE", "hours from UTC") == said, (ahead, [q for q in x.lines if "UTC" in q]); x.end()


def path(x, name, start, own):
    """From this moment (ms) on the market has an invented path: own(seconds since start) = bid in USD (array in, array out). The bars are made again from it."""
    m = x.w.m[name]; i = int(np.searchsorted(m.t, start, side="right")); c = m.c.copy(); c[i:] = np.round(own((m.t[i:] - start) / 1000.0) * 100).astype(np.int32); m.o = m.h = m.l = m.c = c; bars = {}
    for chart, sec in F.SECONDS.items():
        n, s = m.start[chart, "n"], m.start[chart, "s"]; e = np.r_[s[1:], len(c)]; b = m.bars[chart].copy(); new = b[n:]
        for f, v in (("open", c[s]), ("high", np.maximum.reduceat(c, s)), ("low", np.minimum.reduceat(c, s)), ("close", c[e - 1])): new[f][1:] = v[1:] / 100
        b[n:] = new; bars[chart] = b
    m.bars = bars; return m

def flat(x, q, spikes, after=None):
    """The price stands (nearly) still where it is; spikes: {seconds: how far, in 1R, towards the profit}; after: (seconds, R) the new level from then on. Times are counted from the present moment, prices come every 5 seconds."""
    now = x.w.now; m = x.w.m[q["symbol"]]; P = m.quote(now)[1]; R = abs(q["entry"] - q["first"]); up = q["side"]; first = int(m.t[np.searchsorted(m.t, now, side="right")])
    def own(s):
        v = P + 0.01 * ((np.arange(len(s))) % 2)
        if after: v = np.where(s >= after[0], P + up * after[1] * R, v) + 0.01 * (np.arange(len(s)) % 2)
        for at, r in spikes.items(): v[np.argmin(np.abs(s - at))] = P + up * r * R
        return v
    path(x, q["symbol"], now, own); return m, P, R

def t_flat_base():
    """the invented path itself: a stop that is reached while the program runs"""
    for key in ("bitcoin_3", "gold_1"):
        x = T.shadow(key); q = T.open_trade(x); flat(x, q, {400: -1.3}); x.go(700, step=20); assert (q["closed"], q["exit"], q["how"]) == T.first_end(x, q, x.changes) and q["how"] == "stop", q; x.end()

def newest_missing(x, name, until, end):
    """Until this moment MT5's one-minute bars and single prices end at 'end' (ms): it has not loaded the newer ones yet."""
    m = x.w.m[name]; rates = m.rates; ticks = x.w.copy_ticks_range
    def late(chart, now, count): r = rates(chart, now, count); return r if x.w.now >= until or chart != 1 else rates(chart, end, count)
    m.rates = late; x.w.copy_ticks_range = lambda n, a, b, f: ticks(n, a, b, f) if x.w.now >= until or n != name else ticks(n, a, b, f)[:0]

def t10_newest_minutes_missing():
    """after a restart MT5's one-minute bars end where the program stopped, for 60 seconds: it waits for them, and finds the stop"""
    for key in ("bitcoin_3", "gold_1"):
        x = T.shadow(key); q = T.open_trade(x); off = x.w.now; flat(x, q, {900: -1.2}); end = T.off_until(x, q, 1, 600); assert end and end[2] == "stop", end
        x.w.advance(off + 3600000); newest_missing(x, q["symbol"], x.w.now + 60000, off); x.w.linked = False; x.start("shadow").go((x.w.now - x.t) / 1000 + 120); q = x.book()[0]; assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end()

def t15_moved_too_early():
    """the same, and the price now stands far in the profit: the stop must not be moved before the time in between was looked at"""
    for key in ("bitcoin_3", "gold_1"):
        x = T.shadow(key); q = T.open_trade(x); off = x.w.now; flat(x, q, {900: -1.2}, (1800, 3.0)); end = T.off_until(x, q, 1, 600); assert end and end[2] == "stop", end
        x.w.advance(off + 3600000); newest_missing(x, q["symbol"], x.w.now + 60000, off); x.w.linked = False; x.start("shadow").go((x.w.now - x.t) / 1000 + 120); q = x.book()[0]; assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end()

def t14_in_the_delay():
    """the old stop is reached in the 0.2 seconds in which a change of the stop is on its way: the trade is over"""
    x = T.shadow("bitcoin_3"); q = T.open_trade(x); flat(x, q, {100: -1.2}); end = T.off_until(x, q, 1, 60); assert end and end[2] == "stop"; T.hand(x); x.w.advance(end[0] - 100); x.paper.positions_get(); assert q["closed"] is None
    r = x.paper.order_send(dict(action=6, symbol=q["symbol"], position=q["no"], sl=round(q["stop"] + q["side"] * 10.0, 2), tp=q["target"], magic=q["magic"])); assert r.retcode == 10036 and (q["closed"], q["exit"], q["how"]) == end, (r, q["closed"], end); x.end()

def t13_both_in_one_minute():
    """MT5 has only the minute, and in it the price was at the stop and at the target: the stop counts"""
    for key in ("bitcoin_3", "gold_1"):
        x = T.shadow(key); q = T.open_trade(x); m, P, R = flat(x, q, {}); now = x.w.now; first = (now // 60000 + 10) * 60000; s = (first - now) / 1000; flat(x, q, {s + 10: 0.6, s + 30: -1.2}); q["target"] = round(P + q["side"] * 0.5 * R, 2); x.paper.save(); x.w.ticks = "none"
        x.w.advance(now + 3600000); x.w.linked = False; x.start("shadow").go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]; assert q["how"] == "stop" and q["closed"] == first, q; x.end()

def t11_spread_ran_away():
    """off; the ask alone reaches the stop of a sell for one price, the bid stays two dollars away"""
    x = T.shadow("gold_1"); q = T.open_trade(x); assert q["side"] < 0; m, P, R = flat(x, q, {}); now = x.w.now; q["stop"] = round(P + 2.0, 2); k = int(np.searchsorted(m.t, now + 900000)); m.sp = m.sp.copy(); m.sp[k] = 250; x.paper.save(); end = T.off_until(x, q, 1, 600); assert end and end[0] == m.t[k], end
    x.w.advance(now + 3600000); x.w.linked = False; x.start("shadow").go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]; assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end()

def t67_part_of_a_minute():
    """for 15 seconds after the start MT5 has only the second half of the prices of the minute in question"""
    for key in ("bitcoin_3", "gold_1"):
        x = T.shadow(key); q = T.open_trade(x); now = x.w.now; first = (now // 60000 + 15) * 60000; flat(x, q, {(first - now) / 1000 + 10: -1.2}); end = T.off_until(x, q, 1, 600); assert end and end[0] // 60000 * 60000 == first
        x.w.advance(now + 3600000); ticks = x.w.copy_ticks_range; back = x.w.now
        def part(*a): r = ticks(*a); return r if x.w.now > back + 35000 else r[(r["time_msc"] < first) | (r["time_msc"] >= first + 30000)]
        x.w.copy_ticks_range = part; x.w.linked = False; x.start("shadow").go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]; assert (q["closed"], q["exit"], q["how"]) == end, (q, end); x.end()

def t69_no_list_sell():
    """no list of single prices, a sell: closed at the ask"""
    x = T.shadow("gold_1"); q = T.open_trade(x); assert q["side"] < 0; flat(x, q, {}, (300, -1.2)); x.w.ticks = "none"; x.go(700); right = T.first_end(x, q, x.changes); assert q["closed"] and abs(q["exit"] - right[1]) < 0.02 and q["exit"] >= q["stop"], (q, right); x.end()

def t04_equity():
    """the play money counts the open trades: with an open loss the next trade is smaller"""
    x = T.shadow("bitcoin_3"); q = T.open_trade(x); flat(x, q, {}, (30, -0.8)); x.go(200); a = x.paper.account_info(); assert a.equity - a.balance < -0.7 * q["money"] and abs(a.margin_free - a.equity) < 1e-6, (a.equity - a.balance, q["money"]); x.end()

def t21_five_nights():
    """gold without prices on Saturday and Sunday, found out from the bars by the program itself: Friday to Monday is one night, Wednesday to Thursday three"""
    x = T.shadow("gold_1"); q = T.open_trade(x); m = x.w.m[q["symbol"]]; real = m.rates; m.rates = lambda c, now, n: (lambda r: r[(r["time"] // 86400 + 4) % 7 % 6 != 0])(real(c, now, n)) if c == L().H1 else real(c, now, n); p = x.paper; m.spec.update(yearly=0.2)
    for day, nights in (("2026-01-09", 1), ("2026-01-07", 3), ("2026-01-08", 1)):
        d = pd.Timestamp(day).value // 86400000000000; q.update(day=d, nights=0, overnight=0.0); assert p.nights(q, (d + (3 if day.endswith("09") else 1)) * 86400000 + 5, 4700.0) and q["nights"] == nights, (day, q["nights"], nights)
    x.end()

def t57_window_line():
    """the line in the window says the same as the list, the nights included"""
    x = T.shadow("bitcoin_3"); q = T.open_trade(x); x.w.m[q["symbol"]].spec.update(yearly=5.0); flat(x, q, {}, (3 * 86400, -1.2)); x.go(3 * 86400 + 900, step=30); assert q["closed"] and q["overnight"] < -100, q; line = next(v for v in x.lines if "trade closed" in v); assert f"= {(q['profit'] + q['overnight']) / q['money']:+.2f}R" in line, (line, q); x.end()


def t90_money_like_trade():
    """shadow_like_trade with an overnight cost, and lots, profit and overnight cost of every trade compared as well; the broker of the stand-in works them out on its own"""
    k = dict(kinds=["BTC", "XAU"], only=False, spec=dict(yearly=0.2, commission=0.0), balance=1e7); a = T.World("gold_1", **k).go(5 * 86400, step=60); b = T.shadow("gold_1", **k); b.go(5 * 86400, step=60); n = 0
    for d, q in zip(a.opened(), b.book()):
        assert (d.magic, d.time_msc, d.price) == (q["magic"], q["opened"], q["entry"]), (d, q); out = a.w.by_position[d.position_id][1:]; assert abs(d.volume - q["lots"]) < 0.011, (q["key"], d.volume, q["lots"])
        if out: n += 1; per = out[0].profit / d.volume, out[0].swap / d.volume; mine = q["profit"] / q["lots"], q["overnight"] / q["lots"]; assert abs(per[0] - mine[0]) < 0.05 and abs(per[1] - mine[1]) <= 0.05 + abs(per[1]) * 0.05, (q["key"], per, mine, q["nights"])
    assert n > 3 and any(q["nights"] for q in b.book() if q["closed"]), n; a.end(); b.end()


def t94_lock():
    """a second window of 3_SHADOW is refused, one of 4_TRADE beside it is not"""
    import ctypes, types
    m = L(); names, error = set(), [0]
    def CreateMutexW(a, b, name): error[0] = 183 if name in names else 0; names.add(name); return 1
    keep = os.name; ctypes.WinDLL = lambda *a, **k: types.SimpleNamespace(CreateMutexW=CreateMutexW); ctypes.get_last_error = lambda: error[0]; m.os.name = "nt"
    try: got = [m.only_copy("abc", True), m.only_copy("abc", False), m.only_copy("abc", True)]
    finally: m.os.name = keep; del ctypes.WinDLL, ctypes.get_last_error
    assert got == [True, True, False], got
    x = T.shadow("bitcoin_3"); only = m.only_copy; m.only_copy = lambda account, shadow=False: not shadow
    try: x.go(60); assert False, "a second window goes on"
    except m.Stop as e: assert "already running" in str(e)
    finally: m.only_copy = only
    x.end()


def t98_locked_without_the_line():
    """settings.txt without the line "trading = ...": locked (the settings file of the first version of the program has no such line)"""
    folder = tempfile.mkdtemp(); path = f"{folder}/settings.txt"; open(path, "w").write("\n".join(f"{k} = trade" for k in L().ROWS)); v = L().read_settings(path); shutil.rmtree(folder); assert v["trading"] is False, v["trading"]

def t99_standing_price_after_a_connection():
    """connected again while the price has been standing still for ten minutes: the market may be closed, so nothing is filled until the price moves"""
    x = T.shadow(); q = T.open_trade(x); m = x.w.m[q["symbol"]]; stop = q["stop"]; T.hand(x); m.known = np.where(m.known > x.w.now, np.maximum(m.known, x.w.now + 7200000), m.known); x.w.advance(x.w.now + 600000); x.paper.initialize("C:\\MT5\\terminal64.exe")
    r = x.paper.order_send(dict(action=6, symbol=q["symbol"], position=q["no"], sl=round(stop + q["side"] * 1.0, 2), tp=q["target"], magic=q["magic"])); assert r.retcode == L().CLOSED and q["stop"] == stop, r; x.end()


def t12_first_minute():
    """no single prices, and the minute in which the trade was opened had been beyond the stop before: a trade never ends before it began"""
    x = T.shadow("bitcoin_3"); q = T.open_trade(x); m, P, R = flat(x, q, {}); now = x.w.now; k = int(np.searchsorted(m.t, now, side="right")); minute = int(m.t[k + 40]) // 60000 * 60000; i = int(np.searchsorted(m.t, minute))
    flat(x, q, {(minute - now) / 1000 + 5: -1.2}); q.update(opened=minute + 30000, seen=minute + 30000); x.changes[:] = [(minute + 30000, q["stop"], q["target"])]; x.paper.save(); x.w.ticks = "none"; x.w.advance(now + 3600000); x.w.linked = False
    x.start("shadow").go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]; assert q["closed"] is None, (q["opened"], q["closed"]); x.end()

def t22_few_bars():
    """MT5 has loaded only five hours of a Wednesday: whether Bitcoin trades on weekends is not known yet, so no night is worked out"""
    x = T.shadow("bitcoin_3"); q = T.open_trade(x); real = x.w.copy_rates_from_pos; p = x.paper; p.weekends.clear(); wednesday = pd.Timestamp("2026-01-07").value // 10**9
    x.w.copy_rates_from_pos = lambda n, c, a, k: (lambda r: r[(r["time"] >= wednesday) & (r["time"] < wednesday + 18000)])(real(n, c, a, k)) if c == L().H1 else real(n, c, a, k)
    q.update(day=q["day"] - 3, nights=0); now = (q["day"] + 3) * 86400000 + 5; assert not p.nights(q, now, 100000.0) and q["nights"] == 0; x.w.copy_rates_from_pos = real; assert p.nights(q, now, 100000.0) and q["nights"] == 3, q["nights"]; x.end()


ALL = [v for k, v in list(globals().items()) if k.startswith("t") and k[1:3].isdigit() and callable(v)]
if __name__ == "__main__":
    bad = 0
    for f in [f for f in ALL if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]:
        t0 = time.time()
        try: f(); print("ok     ", f.__name__, f"{time.time() - t0:.1f}s", flush=True)
        except Exception as e: bad += 1; print("FAILED ", f.__name__, repr(e)[:500], flush=True)
    print("all passed" if not bad else f"{bad} FAILED")
