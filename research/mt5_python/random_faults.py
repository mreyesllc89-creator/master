#!/usr/bin/env python3
"""Random faults against mirador.py, on the stand-in fake_mt5.py and the invented prices of tests.py. After every look the rules below are checked.

    random_faults.py FROM TO [many] [shadow]    one run of three days for each number FROM to TO-1; "many": five times as many faults; "shadow": 3_SHADOW instead of 4_TRADE

Every strategy gets a signal on about a third of its bars, so that many orders meet the faults. The faults: no connection for seconds or hours, broken calls, lists of trades
and history that arrive late, bars that have a hole for some seconds after a break, a market that MT5 knows nothing of for a while, restarts, lost and damaged notes, the Algo Trading button, a closed market with moving and
with standing prices, a stop that is removed or moved by hand, trades closed by hand in full or in part, trades of the user and of the EA, money paid in and out, and every odd answer to an order.
The rules: no strategy has two trades; one signal is carried out once; no order later than two minutes after the bar began, or on a signal that the finished bars do not show; no order without a stop or with too much risk; a stop never moves back, is never far behind, and comes
back to its best place when it was removed; trouble with one market never leaves the trades of the other one alone;
trades of others are never touched; nothing is sent on another account; not many requests, and none again at the same price after a refusal; the 30-minute trade is closed at 21:00.
In shadow mode there are more faults: the PC sleeps for hours, MT5 gives no list of single prices or no minutes for a while, or cannot say what a trade is worth, the notebook is damaged, Excel holds the list. The rules there: no order at all goes out,
and every paper trade ends at the very price and moment at which the broker of the stand-in, which knows every price, would have closed it."""
import collections, os, re, shutil, subprocess, sys, time, traceback, zlib
import numpy as np, pandas as pd
import tests as T
F, L = T.F, T.L
OWN = {r["inputs"]["MagicNumber"] + L.OWN: r for r in L.STRATEGIES}; EA = sorted(r["inputs"]["MagicNumber"] for r in L.STRATEGIES)
DAYS = 3.0
ODD = [10004, 10020, 10021, 10024, 10018, 10012, 10011, 10031, 10006, 10027, 10029, "none", "none but done", "later", "partial", "raise", "raise done"]


def stamp(ms): return str(pd.Timestamp(int(ms), unit="ms"))


class Restart(BaseException): """The program is ended from outside at this moment, and started again."""


class Wild(F.FakeMT5):
    """The stand-in with broken calls, late lists, odd answers and partial fills."""
    def __init__(self, *a, **k): super().__init__(*a, **k); self.run = None; self.late_trades = self.late_history = self.dumb = 0; self.short = {}

    def up(self):
        z = self.run
        if z and self.now < z.broken_until and z.g.random() < z.p_broken: self.linked = False; self.error = F.NO_IPC; return False
        return super().up()

    def rates_missing(self, name, chart): return chart == L.M1 and self.now < self.short.get(name, 0)
    def copy_rates_from_pos(self, name, chart, start, count): return None if self.rates_missing(name, chart) else super().copy_rates_from_pos(name, chart, start, count)
    def order_calc_profit(self, *a): return None if self.now < self.dumb else super().order_calc_profit(*a)

    def positions_get(self, **k): return () if self.now < self.late_trades and self.up() else super().positions_get(**k)

    def history_deals_get(self, *a, position=None):
        r = super().history_deals_get(*a, position=position); return () if r is not None and self.now < self.late_history else r

    def order_send(self, r):
        z = self.run; z.request(r)
        if not self.linked: return None
        self.answer = {}; tick = self.m[r["symbol"]].quote(self.now)[0]
        if z.g.random() < z.p_odd:
            odd = z.pick(ODD); possible = self.problem(r) is None
            if odd in ("raise", "raise done"):
                if odd == "raise done" and possible: self.advance(self.now + self.latency); self.sent.append((self.now, dict(r))); self.carry_out(r); z.done(r)
                raise SystemError("broken off")
            if odd == "partial":
                v = round(max(0.01, np.floor(r.get("volume", 0) * z.g.uniform(0.2, 0.9) * 100) / 100), 2)
                if r["action"] == 1 and self.shape(r) and possible and v < r["volume"] - 1e-9: self.advance(self.now + self.latency); self.sent.append((self.now, dict(r))); d = self.carry_out(dict(r, volume=v)); z.done(r); return self.result(10010, d)
                odd = 10012
            if odd == "later": odd = ("done later", int(z.g.integers(300, 60000))) if r["action"] == 1 and "position" not in r and self.later is None and possible else 10012
            if odd == "none but done" and not possible: odd = "none"
            if odd == "none but done" or type(odd) is tuple: z.done(r)
            self.answer = {len(self.sent) + 1: odd}
        q = super().order_send(r)
        if q is not None and q.retcode == 10009: z.done(r)
        elif "position" in r: z.refused[r["position"]] = tick
        return q


class Run:
    mode = "trade"
    EVENTS = "drop drop drop ipc restart restart memory algo closed standing gone nostop nostop tighter looser close partclose manual ea money odd"

    def __init__(self, seed, many):
        g = self.g = np.random.default_rng(seed); self.p_odd, self.p_broken, self.broken_until = 0.25, 0.02, 0; self.bad = []; self.count = collections.Counter(); F.FakeMT5 = Wild
        self.risk = float(g.choice([0.5, 1.0, 2.0])); rows = []
        if "list" in sys.argv:                                                  # rows of the list, on fast charts, each time six others
            of = {q["key"]: q["row"] for q in L.STRATEGIES if q["on"]}; keys = list(of); g.shuffle(keys); key = next(k for k in keys if T.fast_signals(k)); rows = list(dict.fromkeys(of[k] for k in keys)); rows = [of[key]] + [q for q in rows if q != of[key]][:5]; n = len(T.fast_signals(key))
        else: key = str(g.choice(["bitcoin_3", "bitcoin_1", "bitcoin_4", "gold_1", "bitcoin_30min", "bitcoin_5"])); T.signal(key); n = sum(q[1] == key for q in T.KEEP["XAU" if key.startswith("gold") else "BTC", "signals"])
        x = self.x = T.World(key, int(g.integers(0, n)), at=-int(g.integers(300, 7200)), kinds=["BTC", "XAU"], only=False, latency=int(g.choice([50, 200, 1500]))); x.text = re.sub(r"(?m)^risk_percent.*$", f"risk_percent = {self.risk}", "trading = yes\n" + T.R.settings(rows) if rows else x.text); x.start(self.mode)
        w = self.w = x.w; w.run = self; more = np.random.default_rng([seed, 1]); w.slow = float(more.choice([0, 5, 10, 15])); w.lazy = bool(more.random() < 0.5); self.end = min(x.t + int(DAYS * 86400000), int(min(m.t[-1] for m in w.m.values())) - 3600000); self.todo = []
        self.minute, self.lines, self.seen = collections.deque(), collections.deque(), 0; self.carried, self.tries = collections.defaultdict(list), collections.Counter(); self.refused, self.behind, self.alone, self.first, self.others, self.best, self.before, self.calm = {}, {}, {}, {}, {}, {}, {}, 0
        events = self.EVENTS.split(); t = w.now; plan = []
        while t < self.end: t += int(g.exponential(3 * 3600000 / (5 if many else 1))); plan.append((t, str(g.choice(events))))
        self.plan = sorted((t if g.random() < (0.15 if many else 0.4) else t // 1800000 * 1800000 + int(g.integers(-20000, 15000)), e) for t, e in plan)          # most faults hit the first seconds of a new bar, where the orders are

    def pick(self, a): return a[int(self.g.integers(0, len(a)))]
    def wrong(self, rule, text): self.bad.append((stamp(self.w.now), rule, text)); self.count["broken rules"] += 1

    # ---- the rules
    def request(self, r):
        """Before every request to the broker."""
        w = self.w; now = w.now; p = w.open.get(r.get("position")); m = w.m[r["symbol"]]; tick = m.quote(now)[0]; self.minute.append(now)
        while self.minute[0] < now - 60000: self.minute.popleft()
        if len(self.minute) > 40: self.wrong("many requests", f"{len(self.minute)} in a minute"); self.minute.clear()
        if w.login != 12345678: self.wrong("account", "an order on another account")
        if p and self.refused.get(p["ticket"]) == tick: self.wrong("same price", f"asks again after a refusal although the price has not moved: {r}")
        if p and p["magic"] not in OWN: self.wrong("others", f"touches a trade that is not its own: {r}")
        elif p and r["action"] == 6:
            if not r["sl"]: self.wrong("no stop", "a change that takes the stop away")
            if p["sl"] and (r["sl"] - p["sl"]) * p["side"] <= 0: self.wrong("moves back", f"stop from {p['sl']} to {r['sl']}, side {p['side']}")
            if not p["sl"] and (r["sl"] - self.best.get(p["ticket"], r["sl"])) * p["side"] < -0.005: self.wrong("worse place", f"a removed stop comes back at {r['sl']}, it was at {self.best[p['ticket']]}, side {p['side']}")
        elif p and p["sl"] and not OWN[p["magic"]]["on"] and not (OWN[p["magic"]]["key"] == "bitcoin_30min" and tick // 1000 >= L.day_end(p["t"] // 1000, 21 * 60)): self.wrong("closes", f"{OWN[p['magic']]['key']} has a stop, and it is not past 21:00")
        elif r["action"] == 1 and "position" not in r:
            key = r["magic"], tick // 1000 // L.SECONDS[OWN[r["magic"]]["inputs"]["TriggerTimeframe"]]; self.tries[key] += 1
            if self.tries[key] == 30: self.wrong("many requests", f"30 orders for one signal of {OWN[r['magic']]['key']}")
            row = OWN[r["magic"]]; chart = row["inputs"]["TriggerTimeframe"]; bar = tick // 1000 // L.SECONDS[chart] * L.SECONDS[chart]; seconds = tick / 1000 - bar; q = m.bars[chart]; q = q[q["time"] < bar][-L.BARS - L.WARM:]; x = dict(L.SAME, **row["inputs"])
            if seconds > L.LATE + 15: self.wrong("late", f"{row['key']}: an order {seconds:.0f} seconds after the bar of {L.hhmm(bar)} began")
            signal = L.last_signal(q["high"][-L.BARS:].tolist(), q["low"][-L.BARS:].tolist(), L.macd_line(q["close"].tolist(), x["MACD_Fast"], x["MACD_Slow"])[-L.BARS:], None, x)
            if signal is None or signal[0] != (1 if r["type"] == 0 else -1): self.wrong("false signal", f"{row['key']}: an order {seconds:.0f} seconds after the bar of {L.hhmm(bar)} began, the finished bars show {signal}")
            if not r["sl"] or not r["tp"]: self.wrong("no stop", "an order without a stop or a target")
            equity = w.balance + w.floating(); loss = -w.value(m, 1 if r["type"] == 0 else -1, r["volume"], r["price"], r["sl"])
            if loss > equity * self.risk / 100 * 1.001 + 0.02: self.wrong("risk", f"{100 * loss / equity:.3f}%, allowed {self.risk}%")

    def done(self, r):
        """An order was carried out."""
        if r["action"] != 1 or "position" in r: return
        key = r["magic"], self.w.m[r["symbol"]].quote(self.w.now)[0] // 1000 // L.SECONDS[OWN[r["magic"]]["inputs"]["TriggerTimeframe"]]; self.carried[key].append(stamp(self.w.now))
        if len(self.carried[key]) > 1: self.wrong("twice", f"one signal of {OWN[r['magic']]['key']} was carried out more than once: {self.carried[key]}")

    def rules(self):
        """After every look of the program."""
        w, b = self.w, self.x.bot; now = w.now; mine = self.trades()
        for magic, n in collections.Counter(p["magic"] for p in mine).items():
            if n > 1: self.wrong("two trades", f"{n} of {OWN[magic]['key']}")
        for ticket, v in self.others.items():
            p = w.open.get(ticket)
            if p and (p["sl"], p["tp"], p["volume"]) != v: self.wrong("others", "a trade of somebody else was changed")
        fine = b.linked and not b.blocked and w.terminal["connected"] and now >= self.broken_until and b.trouble is None and b.clock.monotonic() - b.since > L.SETTLE + 2; self.calm = (self.calm or now) if fine else 0
        for p in mine if fine else ():
            if p["sl"] and p["symbol"] not in w.gone: self.best[p["ticket"]] = max(self.best.get(p["ticket"], p["sl"]), p["sl"], key=lambda v: v * p["side"])
        for p in mine if fine and now - self.calm > 90000 else ():                  # 90 seconds without a fault: everything must be in order again
            ticket, key, x = p["ticket"], OWN[p["magic"]]["key"], OWN[p["magic"]]["inputs"]; tick, bid, ask = w.m[p["symbol"]].quote(now); price = bid if p["side"] > 0 else ask
            if w.closed(now, p["symbol"]) or p["symbol"] in w.gone: self.first[ticket] = now; continue
            rests = b.failed.get(("trade", ticket), (0, 0.0))                   # after an error in it: 5 seconds, the next time in a row 10, ...
            if rests[0] > 6: self.wrong("errors", f"{rests[0]} errors in a row with one trade")
            if now - self.first.get(ticket, p["t"]) < 90000 or ticket in b.pause or rests[1] > b.clock.monotonic() or (b.stood.get(ticket) or (0,))[0] == tick: continue
            n = b.mem.d["open"].get(str(p["identifier"])); first = self.first_stop(p); R = abs(p["price"] - (first or (n or p)["stop" if n else "sl"]))
            alone = n is None or not p["sl"] or abs(R - n["R"]) > 0.011; self.alone[ticket] = self.alone.get(ticket, 0) + 1 if alone else 0          # a stop can be taken away while the program waits for the answer to an order: three looks in a row
            if self.alone[ticket] == 3: self.wrong("left alone", f"{key}: notes {n}, stop {p['sl']}, 1R = {R:.2f}")
            if alone: continue
            knew = self.before.get(p["symbol"], (0, price, price))[1 if p["side"] > 0 else 2]                          # the price at which the program decided: the look itself takes seconds when the broker is slow
            late = x["TrailMode"] == 0 and all((q - p["price"]) * p["side"] >= max(1.0, x["TrailStartR"]) * R and (q - p["sl"]) * p["side"] > (x["TrailDistanceR"] + 0.051) * R + x["TrailStep_Points"] * 0.01 + 0.02 for q in (price, knew))
            was = self.behind.get(ticket, (None, 0)); self.behind[ticket] = p["sl"], (was[1] * (was[0] == p["sl"]) + 1) * late         # one request may be refused: only three looks in a row with the same stop count
            if self.behind[ticket][1] == 3: self.wrong("far behind", f"{key}: stop {p['sl']}, price {price}, 1R = {R:.2f}")
            if key == "bitcoin_30min" and tick // 1000 >= L.day_end(p["t"] // 1000, 21 * 60) + 60: self.wrong("past 21:00", f"{key} is still open"); self.first[ticket] = now + 10**9
        self.lines.extend([now] * (len(self.x.lines) - self.seen)); self.seen = len(self.x.lines)
        while self.lines and self.lines[0] < now - 60000: self.lines.popleft()
        if len(self.lines) > 45: self.wrong("many lines", f"{len(self.lines)} in a minute, the last: {self.x.lines[-1][:80]}"); self.lines.clear()

    # ---- the faults
    def event(self, e):
        g, w, x = self.g, self.w, self.x; now = w.now; self.count["faults"] += 1; mine = self.trades()
        if e == "drop": w.terminal["connected"] = False; self.todo.append((now + int(self.pick([1, 3, 10, 40, 100, 200, 900, 5000]) * 1000 * g.uniform(0.7, 1.3)), self.back))
        elif e == "ipc": self.broken_until = now + int(g.integers(500, 30000)); self.p_broken = float(g.choice([0.02, 0.1, 0.5, 1.0]))
        elif e in ("restart", "memory"):
            for q in sorted(q for q in os.listdir(x.folder) if q.startswith("memory") and e == "memory"):
                if g.random() < 0.5: os.remove(f"{x.folder}/{q}")
                else:
                    with open(f"{x.folder}/{q}", "w") as f: f.write("{")
            raise Restart
        elif e == "algo": w.terminal["trade_allowed"] = False; self.todo.append((now + int(g.integers(2000, 900000)), lambda: w.terminal.update(trade_allowed=True)))
        elif e in ("closed", "standing"):
            end = now + int(g.integers(5000, 1200000 if e == "closed" else 7200000)); before = w.closed; w.closed = lambda t, s: t < end or before(t, s)
            for m in w.m.values() if e == "standing" else (): m.known = np.where((m.known > now) & (m.known < end), end, m.known)          # no new price until the market opens again
        elif e == "gone": name = self.pick(list(w.m)); w.gone.add(name); self.todo.append((now + int(g.integers(5000, 7200000)), lambda: w.gone.discard(name)))
        elif e == "nostop" and mine: self.pick(mine)["sl"] = 0.0
        elif e in ("tighter", "looser", "close", "partclose") and mine:
            p = self.pick(mine); _, bid, ask = w.m[p["symbol"]].quote(now); price = bid if p["side"] > 0 else ask
            if e == "tighter": p["sl"] = round(price - p["side"] * abs(price - (p["sl"] or price * 0.99)) * 0.7, 2)
            elif e == "looser": p["sl"] = round((p["sl"] or price) - p["side"] * price * 0.004, 2)
            elif e == "close": w.finish(p, p["volume"], price, 0, now)
            elif p["volume"] > 0.03: w.finish(p, round(np.floor(p["volume"] * 50) / 100, 2), price, 0, now)
        elif e in ("manual", "ea"):
            m = self.pick(list(w.m.values())); side = self.pick([1, -1]); _, bid, ask = m.quote(now); price = ask if side > 0 else bid; w.ticket += 1; no = w.ticket; magic = 0 if e == "manual" else self.pick(EA)
            w.open[no] = dict(ticket=no, identifier=no, symbol=m.name, side=side, volume=0.05, price=price, sl=0.0 if g.random() < 0.5 else round(price * (1 - side * 0.03), 2), tp=0.0, magic=magic, comment="", t=now, swap=0.0); self.others[no] = (w.open[no]["sl"], 0.0, 0.05)
            w.deal(t=now, type=0 if side > 0 else 1, entry=0, magic=magic, position_id=no, reason=0, volume=0.05, price=price, commission=0.0, swap=0.0, profit=0.0, symbol=m.name, comment="")
        elif e == "money": w.balance += float(g.choice([-0.2, 0.3])) * w.balance
        elif e == "odd": self.p_odd = float(g.choice([0.0, 0.25, 0.6, 1.0]))

    def first_stop(self, p): return next(o for o in self.w.orders if o.position_id == p["identifier"]).sl

    def trades(self): return [p for p in self.w.open.values() if p["magic"] in OWN]

    def back(self):
        """Connected again; half of the times the list of trades or the history is still empty for a while."""
        w = self.w; w.terminal["connected"] = True
        if self.g.random() < 0.5: w.late_trades = w.now + int(self.g.integers(0, 9000))
        if self.g.random() < 0.5: w.late_history = w.now + int(self.g.integers(0, 60000))

    def go(self):
        x, w, me, clock = self.x, self.w, self, self.w.clock
        class Watch:
            time, monotonic, localtime = clock.time, clock.monotonic, clock.localtime
            def sleep(self, s):
                if s == L.LOOK or s >= 5: me.rules()
                near = w.now % 1800000; end = w.now + int(round((s if s != L.LOOK or near < 150000 or near > 1780000 or x.bot.waiting else 7.0) * 1000))         # away from a new bar and without a signal it is enough to look every 7 seconds
                while True:
                    due = min([t for t, _ in me.todo] + [t for t, _ in me.plan[:1]], default=end + 1)
                    if due > end: break
                    if due > w.now: w.advance(due)
                    for q in [q for q in me.todo if q[0] <= w.now]: me.todo.remove(q); q[1]()
                    while me.plan and me.plan[0][0] <= w.now: me.event(me.plan.pop(0)[1])
                if end > w.now: w.advance(end)
                me.before = {m.name: m.quote(w.now) for m in w.m.values()}
                if w.now >= me.end: raise KeyboardInterrupt
        while w.now < self.end:
            x.bot.clock = Watch(); self.started()
            known = any(open(f"{x.folder}/{q}").read().count("USD-ECNc") for q in os.listdir(x.folder) if q.startswith("memory") and q.endswith(".json"))          # its notes name the markets
            try: x.bot.run()
            except KeyboardInterrupt: break
            except Restart: pass
            except L.Stop as e:
                if w.gone and not known and "shows no" in str(e): w.advance(w.now + 600000); self.seen = len(x.lines)          # without its notes it cannot know that the market exists: at the start it says so and ends
                else: self.wrong("ends itself", str(e)[:90])
            w.linked = False; self.refused.clear(); self.best.clear(); self.alone.clear(); x.start(self.mode); w.advance(w.now + int(self.g.integers(200, 8000)))
        for q in x.lines:
            if q.startswith("ERROR") and "broken off" not in q: self.wrong("error", q[-300:])
        self.over(); shutil.rmtree(x.folder, ignore_errors=True); return self

    def started(self): """The program is started now."""
    def over(self): self.count["trades"] = sum(map(len, self.carried.values())); self.count["stop changes"] = len(self.x.moves())


class Paper(Run):
    """The same in shadow mode. The broker of the stand-in is only the judge: it says how each trade must end."""
    mode = "shadow"
    EVENTS = "drop drop ipc restart restart memory notebook algo standing standing gone gone nolist nominutes noworth sleep sleep silent manual ea money held"

    def started(self):
        """Every start has a new link to MT5: listen to the orders on paper."""
        paper = self.x.paper; paper.clock = self.x.bot.clock; real = paper.order_send; self.dim = getattr(self, "dim", []); self.log = getattr(self, "log", {}); self.judged = getattr(self, "judged", set()); self.signals = getattr(self, "signals", collections.Counter()); self.books = getattr(self, "books", 0)
        def order_send(r):
            q = real(r); d = paper.book.d["trades"]
            if q.retcode == 10009 and r["action"] == 6: p = next(p for p in d if p["no"] == r["position"]); self.changes(p).append((p["seen"], p["stop"], p["target"])); self.count["stop changes"] += 1
            if q.retcode == 10009 and "position" not in r: self.opened(d[-1], r)
            return q
        paper.order_send = order_send

    def changes(self, q): return self.log.setdefault((q["no"], q["key"]), [(q["opened"], q["first"], q["target"])])

    def opened(self, q, r):
        """A new paper trade: the same rules as for a real order."""
        self.count["trades"] += 1; self.changes(q); row = OWN[r["magic"]]; chart = row["inputs"]["TriggerTimeframe"]; tick = q["opened"]; bar = tick // 1000 // L.SECONDS[chart] * L.SECONDS[chart]; seconds = tick / 1000 - bar; m = self.w.m[q["symbol"]]; b = m.bars[chart]; b = b[b["time"] < bar][-L.BARS - L.WARM:]; x = dict(L.SAME, **row["inputs"])
        self.signals[self.books, q["key"], bar] += 1
        if self.signals[self.books, q["key"], bar] > 1: self.wrong("twice", f"one signal of {q['key']} was carried out more than once")
        if seconds > L.LATE + 15: self.wrong("late", f"{q['key']}: {seconds:.0f} seconds after the bar of {L.hhmm(bar)} began")
        signal = L.last_signal(b["high"][-L.BARS:].tolist(), b["low"][-L.BARS:].tolist(), L.macd_line(b["close"].tolist(), x["MACD_Fast"], x["MACD_Slow"])[-L.BARS:], None, x)
        if signal is None or signal[0] != q["side"]: self.wrong("false signal", f"{q['key']}: {seconds:.0f} seconds after the bar of {L.hhmm(bar)} began, the finished bars show {signal}")
        now, bid, ask = m.quote(self.w.now)
        if (now, ask if q["side"] > 0 else bid) != (q["opened"], q["entry"]): self.wrong("price", f"{q['key']}: {q['entry']} is not the price now")
        if q["money"] > (self.x.paper.book.d["start"]) * 2 * self.risk / 100 or q["money"] / q["lots"] <= 0: self.wrong("risk", f"{q['money']}")

    def trades(self): d = self.x.paper.book; return [dict(ticket=q["no"], identifier=q["no"], symbol=q["symbol"], side=q["side"], volume=q["lots"], price=q["entry"], sl=q["stop"], tp=q["target"], magic=q["magic"], t=q["opened"], first=q["first"]) for q in (d.d["trades"] if d else ()) if q["closed"] is None]
    def first_stop(self, p): return p["first"]

    def rules(self):
        super().rules(); book = self.x.paper.book
        if self.w.sent: self.wrong("an order", f"{self.w.sent[0]}"); self.w.sent.clear()
        for q in book.d["trades"] if book else ():
            if q["closed"] is None or (self.books, q["no"]) in self.judged: continue
            self.judged.add((self.books, q["no"])); self.judge(q)

    def judge(self, q):
        """Is this the end that the broker would have made?"""
        c = self.changes(q); m = self.w.m[q["symbol"]]; name = f"{q['key']} of {stamp(q['opened'])}"
        for (_, a, _), (_, b, _) in zip(c, c[1:]):
            if (b - a) * q["side"] <= 0: self.wrong("moves back", f"{name}: stop from {a} to {b}, side {q['side']}")
        if any(name.startswith(q["key"]) and f"{q['name']}: MT5 does not show the prices" in v for v in self.x.lines) or any(a < q["closed"] + 60000 and b > q["opened"] or a <= self.w.now <= b for a, b in self.dim): self.count["ends that cannot be judged"] += 1; return          # without a list of single prices it can only look twice a second
        upto = q["closed"] if q["how"] == "program" else self.w.now; right = None
        for n, (at, stop, target) in enumerate(c):
            i, j = (int(np.searchsorted(m.t, v, side="right")) for v in (at, min(upto, c[n + 1][0]) if n + 1 < len(c) else upto)); k, price, reason = F.first_hit(m.o, m.h, m.l, m.c, m.sp, i, j, q["side"], round(stop * 100), round(target * 100))
            if k >= 0: right = int(m.t[k]), price / 100, {4: "stop", 5: "target"}[reason]; break
        mine = None if q["how"] == "program" else (q["closed"], q["exit"], q["how"]); self.count["ends that are right"] += mine == right
        if mine != right: self.wrong("wrong end", f"{name}: closed {stamp(q['closed'])} at {q['exit']}, {q['how']}; right would be {right and (stamp(right[0]), *right[1:])}")
        if q["how"] == "program" and not next(r for r in L.STRATEGIES if r["key"] == q["key"])["on"] and (q["key"] != "bitcoin_30min" or q["closed"] // 1000 < L.day_end(q["opened"] // 1000, 21 * 60)): self.wrong("closes", f"{name}: closed by the program")

    def event(self, e):
        g, w, x = self.g, self.w, self.x; now = w.now; until = now + int(self.pick([20, 120, 500, 900, 4000]) * 1000 * g.uniform(0.7, 1.3))
        if e not in ("notebook", "nolist", "nominutes", "noworth", "sleep", "silent", "held"): return super().event(e)
        self.count["faults"] += 1
        if e == "notebook":
            for q in [q for q in os.listdir(x.folder) if q.startswith("shadow_") and q.endswith(".json")]:
                with open(f"{x.folder}/{q}", "w") as f: f.write("{")
            self.count["lost with a damaged notebook"] += len(self.trades()); self.books += 1; raise Restart
        if e == "sleep": w.now += int(g.integers(130, 4 * 3600)) * 1000; self.first.update({q["ticket"]: w.now for q in self.trades()})          # nothing runs, and MT5 sees nothing either; afterwards the program needs a moment
        if e == "nolist": w.ticks = self.pick(["none", "empty"]); self.dim.append((now, until)); self.todo.append((until, lambda: setattr(w, "ticks", 0)))
        if e == "nominutes": m = self.pick(list(w.m.values())); w.short[m.name] = until
        if e == "noworth": w.dumb = until
        if e == "silent": w.fail[self.pick(["symbol_info", "symbol_select", "symbols_get"])] = int(g.integers(1, 9))
        if e == "held":
            p = f"{x.folder}/{self.pick(['shadow_trades.csv', 'shadow_summary.txt'])}"
            if os.path.isfile(p): os.remove(p); os.mkdir(p); self.todo.append((until, lambda: os.path.isdir(p) and os.rmdir(p)))

    def over(self):
        x = self.x; names = os.listdir(x.folder)
        for n in names:
            if os.path.isfile(f"{x.folder}/{n}") and n != "settings.txt" and "12345678" in open(f"{x.folder}/{n}", errors="replace").read() + n: self.wrong("account number", n)
        d = x.paper.book.d if x.paper.book else None
        self.count["still open"] += len(self.trades())
        if not self.todo and not any(b > self.w.now - 120000 for _, b in self.dim):          # no fault is running: a trade that is still open must not have reached its stop or target more than 90 seconds ago
            for q in [q for q in d["trades"] if q["closed"] is None and q["seen"] > self.w.now - 60000] if d else ():
                c = self.changes(q); m = self.w.m[q["symbol"]]; end = self.w.now - 90000
                for n, (at, stop, target) in enumerate(c):
                    i, j = (int(np.searchsorted(m.t, v, side="right")) for v in (at, min(end, c[n + 1][0]) if n + 1 < len(c) else end))
                    if j > i and F.first_hit(m.o, m.h, m.l, m.c, m.sp, i, j, q["side"], round(stop * 100), round(target * 100))[0] >= 0: self.wrong("still open", f"{q['key']} of {stamp(q['opened'])}"); break
        if d: r = [L.result_R(q) for q in d["trades"] if q["closed"]]; line = next(q for q in L.shadow_summary(d).splitlines() if q.startswith("All together")).split()[1:]; adds = int(line[2]) == len(r) and abs(float(line[4][:-1]) - sum(r)) < 0.006; self.count["runs with a list that adds up"] += adds; None if adds else self.wrong("the list", "it does not add up")


def many_signals(share=0.35):
    """Every strategy gets a signal on about a third of its bars, and the same one again when the same bar is looked at again."""
    line = L.macd_line
    def macd_line(close, fast, slow): v = line(close, fast, slow); v[-2] = -1.0; v[-1] = 1.0 + zlib.crc32(repr((round(close[-1], 2), round(close[-2], 2))).encode()) % 100000 / 1e6; return v
    def last_signal(high, low, macd, stoch, x):
        h = zlib.crc32(repr((round(macd[-1], 8), x["MagicNumber"])).encode()) % 10000
        if h > share * 10000: return None
        side = 1 if h % 2 or x["TradeDirection"] == 2 else -1; return side, 0.5 * (high[-1] + low[-1]) * (1 - side * (0.004 + 0.012 * (h % 97) / 97))
    L.macd_line, L.last_signal, L.turned = macd_line, last_signal, lambda *a: True


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0": sys.exit(subprocess.run([sys.executable, *sys.argv], env=dict(os.environ, PYTHONHASHSEED="0")).returncode)          # Python mixes the order of a set anew at every start: the same number must give the same faults
    many = "many" in sys.argv; kind = Paper if "shadow" in sys.argv else Run; a, b = (int(q) for q in sys.argv[1:] if q.isdigit()); T.base("BTC"); T.base("XAU"); many_signals(); total, bad, t0 = collections.Counter(), collections.defaultdict(list), time.time()
    for seed in range(a, b):
        try: r = kind(seed, many).go()
        except Exception: bad["the test itself"].append((seed, traceback.format_exc(limit=-4))); continue
        total.update(r.count); [bad[rule].append((seed, at, text)) for at, rule, text in r.bad]
    print(f"{b - a} runs, {total['faults']} faults, {total['trades']} trades, {total['stop changes']} stop changes, {sum(map(len, bad.values()))} broken rules ({time.time() - t0:.0f}s)")
    if kind is Paper: print("  ".join(f"{total[k]} {k}" for k in ("ends that are right", "ends that cannot be judged", "lost with a damaged notebook", "still open", "runs with a list that adds up")))
    for rule, v in bad.items(): print(f"\nBROKEN: {rule}, {len(v)} times"); [print("  ", *q) for q in v[:6]]
    sys.exit(bool(bad))
