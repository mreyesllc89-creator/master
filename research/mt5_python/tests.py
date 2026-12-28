#!/usr/bin/env python3
"""What happens when something goes wrong: mirador.py against the stand-in fake_mt5.py on an invented price series.

    tests.py            all tests (about a minute)          tests.py NAME ...    only these          tests.py signals    the signals in the invented prices
Every test also checks the rules that must always hold: never two open trades of one strategy, never an order without a stop, never a login,
never the account number or name in a printed line or a file, never a call that would start MT5, never two requests for one trade within 4 seconds, and in shadow mode never any order."""
import contextlib, copy, io, json, math, os, shutil, sys, tempfile, time, traceback
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, f"{HERE}/program"]; os.environ.setdefault("LOMA_REPLAY", "/nowhere")
import fake_mt5 as F, mirador as L, replay as R
START = pd.Timestamp("2026-01-05"); DAYS_BEFORE, DAYS = 760, 26


def invented(kind, seed, price, vol):
    """One-minute prices for DAYS_BEFORE days, then one price every 5 seconds for DAYS days."""
    g = np.random.default_rng(seed); n = DAYS_BEFORE * 1440; step = g.normal(0, vol / np.sqrt(1440), n + 1); x = price * np.exp(np.cumsum(step - step.mean() * 0.0))
    old = pd.DataFrame(dict(open=x[:-1], close=x[1:]), index=pd.date_range(START - pd.Timedelta(days=DAYS_BEFORE), periods=n, freq="min")); w = np.abs(g.normal(0, vol / np.sqrt(1440) / 2, (n, 2))) * price
    old["high"] = old[["open", "close"]].max(axis=1) + w[:, 0]; old["low"] = old[["open", "close"]].min(axis=1) - w[:, 1]; m = DAYS * 17280; y = x[-1] * np.exp(np.cumsum(g.normal(0, vol / np.sqrt(17280), m)))
    t = START.value // 10**6 + np.arange(m) * 5000; bid = np.round(y * 100).astype(np.int32); f = min(1.0, price / x[-1]); return F.Market(t=t, known=t, o=bid, h=bid, l=bid, c=bid, sp=np.full(m, 2000 if kind == "BTC" else 15, np.int32), old=old, **R.SPEC[kind])


def signals(market, kind, rows=R.SLOW, days=DAYS, key=None):
    """(time, strategy, side) of every signal whose trade the program would make, worked out with the program's own rules at each new bar."""
    out = []; w = F.FakeMT5([copy.copy(market)], START.value // 10**6 + 60000); w.m[market.name].selected = True; m = w.m[market.name]
    for s in [L.Strategy(r) for r in L.STRATEGIES if r["market"] == kind and (r["key"] == key if key else r["row"] in rows)]:
        for t in range(int(START.value // 10**9) + 86400, int(START.value // 10**9) + days * 86400, L.SECONDS[s.chart]):
            if s.closed_now(t): continue
            now = t * 1000 + 500; r = m.rates(s.chart, now, 3601); h, l, c = (r[k][:-1].tolist() for k in ("high", "low", "close")); line = L.macd_line(c, s.x["MACD_Fast"], s.x["MACD_Slow"])
            if (line[-1] >= 0) == (line[-2] >= 0): continue
            q = L.last_signal(h[-3000:], l[-3000:], line[-3000:], L.stochastic(h, l, c, s.x["Stoch_K"])[-3000:], s.x)
            if q is None: continue
            d = m.rates(s.higher, now, 3001)["close"][:-1].tolist() if s.higher else None
            if d and not (d[-1] - L.ema(d, s.x["HTF_EMA_Period"])[-1]) * q[0] > 0 or s.x["UseStochTurnFilter"] and not L.turned(q[0], h, l, c, s.x): continue
            _, bid, ask = m.quote(now); p = L.make_plan(q[0], q[1], bid, ask, s.x, 0.01, 2, 0.0, L.hump_levels(h[-3000:], l[-3000:], line[-3000:])[0 if q[0] < 0 else 1] if s.x["TP_Mode"] == 0 else None); out.append((str(pd.Timestamp(t, unit="s")), s.key, q[0], p if isinstance(p, str) else [round(v, 2) for v in p]))
    return sorted(out)


if __name__ == "__main__" and sys.argv[1:2] == ["signals"]:
    for kind, price, vol in (("BTC", 90000.0, 0.030), ("XAU", 4200.0, 0.012)):
        for seed in range(int(sys.argv[2]), int(sys.argv[3])):
            m = invented(kind, seed, price, vol); q = signals(m, kind); good = [x for x in q if not isinstance(x[3], str)]; print(kind, seed, len(good), "of", len(q), sorted({x[1] for x in good}), "price", m.c[0] / 100, flush=True)


# ------------------------------------------------------------------------------------------------ the tests
KEEP = {}
BTC_SEED, XAU_SEED = 6, 6


def base(kind):
    if kind not in KEEP: KEEP[kind] = invented(kind, *((BTC_SEED, 90000.0, 0.030) if kind == "BTC" else (XAU_SEED, 4200.0, 0.012))); KEEP[kind, "signals"] = [x for x in signals(KEEP[kind], kind) if not isinstance(x[3], str)]
    return KEEP[kind]


def signal(key, no=0):
    """Start (server ms) of the bar on which this strategy trades for the no-th time."""
    if key not in R.SLOW: return pd.Timestamp(fast_signals(key)[no][0]).value // 10**6
    kind = "XAU" if key.startswith("gold") else "BTC"; base(kind); return pd.Timestamp([x for x in KEEP[kind, "signals"] if x[1] == key][no][0]).value // 10**6


class World:
    """One test: its own folder, broker and program. at: seconds from the signal's bar at which the program is started."""

    def __init__(self, key="bitcoin_5", no=0, at=-300, only=True, settings="", kinds=None, spec=None, **k):
        self.key = key; self.kinds = kinds or (["XAU"] if key.startswith("gold") else ["BTC"]); ms = [copy.copy(base(q)) for q in self.kinds]
        for m in ms: m.spec = dict(m.spec, **(spec or {}))
        self.t = signal(key, no); self.w = F.FakeMT5(ms, self.t + at * 1000, **k); self.folder = tempfile.mkdtemp(); self.magic = next(r["inputs"]["MagicNumber"] for r in L.STRATEGIES if r["key"] == key) + L.OWN; self.terminals = [("C:\\MT5\\terminal64.exe", False)]
        on = [r["row"] for r in L.STRATEGIES if (r["key"] == key if only else r["market"] in self.kinds and not r["on"])]; self.text = settings or "trading = yes\n" + R.settings(on); self.lines = []; self.start()

    def start(self, mode="trade"):
        with open(f"{self.folder}/settings.txt", "w") as f: f.write(self.text)
        self.mode = mode; self.process = F.Package(self.w); self.paper = L.Shadow(self.process, self.folder, self.say, clock=self.w.clock) if mode == "shadow" else None          # every start is a new process: it sees MT5 through a package of its own
        self.bot = L.Bot(self.paper or self.process, L.read_settings(f"{self.folder}/settings.txt"), mode, self.say, clock=self.w.clock, folder=self.folder, terminals=lambda: self.terminals, python_link=lambda path: self.w.pipe(self.w.now)); return self

    def say(self, text): self.lines.append(text)

    def go(self, until, step=0.5):
        """The program's own loop, run() and all, until so many seconds after the signal's bar."""
        end = self.t + int(until * 1000); clock = self.w.clock
        class Watch:
            time, monotonic, localtime = clock.time, clock.monotonic, clock.localtime
            def sleep(me, s):
                if self.w.now >= end: raise KeyboardInterrupt
                clock.sleep(max(s, step) if s == L.LOOK else s); self.rules()
        self.bot.clock = Watch()
        if self.paper: self.paper.clock = Watch()
        try: self.bot.run()
        except KeyboardInterrupt: pass
        return self

    def rules(self):
        magics = [p["magic"] for p in self.w.open.values()]; assert len(magics) == len(set(magics)), "two open trades of one strategy"
        if self.paper and self.paper.book:
            keys = [q["key"] for q in self.paper.running()]; assert len(keys) == len(set(keys)), "two open shadow trades of one strategy"; assert not [r for _, r in self.w.sent if r["comment" if r["action"] == 1 else "action"]][self.before:], "shadow mode sent an order"

    before = 0          # so many requests to the broker had been made before shadow mode began (in the tests with both modes)
    def book(self): return self.paper.book.d["trades"]

    def entries(self): return [r for _, r in self.w.sent if r["action"] == 1 and "position" not in r]
    def moves(self): return [r for _, r in self.w.sent if r["action"] == 6]
    def opened(self): return [d for d in self.w.deals if d.entry == 0 and d.type < 2]
    def said(self, *words): return any(all(q in x for q in words) for x in self.lines)

    def end(self):
        for r in self.entries(): assert r["sl"] > 0 and r["tp"] > 0 and len(r["comment"]) <= 29 and r["magic"] > L.OWN, r
        assert self.w.starts == 0, "would have started MT5"; last = {}
        for at, r in self.w.sent:
            if "position" in r: assert at - last.get(r["position"], 0) >= 4000, "two requests for one trade within 4 seconds"; last[r["position"]] = at
        text = "\n".join(self.lines) + "".join(open(f"{d}/{n}", errors="replace").read() + n for d, _, f in os.walk(self.folder) for n in f if n != "settings.txt"); assert "12345678" not in text and "A. Person" not in text, "account number or name shown"; shutil.rmtree(self.folder)


@contextlib.contextmanager
def settle(seconds):
    """Another waiting time after a new connection, for the tests that start the program several times within the two minutes of a signal."""
    keep, L.SETTLE = L.SETTLE, seconds
    try: yield
    finally: L.SETTLE = keep


def trade_and_restart():
    """a signal is traded once, with stop and target; a restart in the same bar does not repeat it, with or without the memory file"""
    with settle(0): return trade_and_restart_()


def trade_and_restart_():
    x = World().go(60); assert len(x.opened()) == 1 and x.said("BUY") | x.said("SELL"); p = next(iter(x.w.open.values())); assert p["sl"] and p["tp"] and p["comment"] == "Mirador Bitcoin 5" and abs(p["volume"] * 0.01 * abs(p["price"] - p["sl"]) * 100 - 5000) < 60
    x.start().go(80); assert len(x.entries()) == 1; [os.remove(f"{x.folder}/{n}") for n in os.listdir(x.folder) if n.startswith("memory")]; x.start().go(110); assert len(x.entries()) == 1 and x.said("its last trade is still open")
    x.w.finish(x.w.open[p["ticket"]], p["volume"], p["price"], 0, x.w.now); x.start().go(115); [os.remove(f"{x.folder}/{n}") for n in os.listdir(x.folder) if n.startswith("memory")]; x.start().go(118); assert len(x.entries()) == 1 and x.said("already traded on this bar"); return x


def start_in_the_middle():
    """started ten minutes after the signal: no late trade, and the next bar works"""
    x = World(at=600).go(900); assert not x.entries() and x.said("already running") and x.said("seen too late"); return x


def connection():
    """no connection around the new bar: a trade when it is back within 120 seconds, else none"""
    for back, n in ((50, 1), (400, 0)):
        x = World(); x.w.no_ipc = lambda now: x.t - 100000 < now < x.t + back * 1000; x.go(600); assert len(x.opened()) == n and x.said("WAITING") and x.said("Connected again") or n == 0 and x.said("seen too late"), (back, len(x.opened())); y = x
        x = World(); x.go(-200); x.w.terminal["connected"] = False; x.go(back); x.w.terminal["connected"] = True; x.go(600); assert len(x.opened()) == n, ("terminal without broker", back)
    return y


def answers():
    """every answer of the broker to an order: surely nothing done = try again; unclear = never send twice; no = drop"""
    x = World(); x.w.answer = {1: 10004, 2: 10020}; x.go(60); assert len(x.entries()) == 3 and len(x.opened()) == 1; x.end()
    x = World(); x.w.answer = {"all": 10004}; x.go(300); assert len(x.entries()) == 10 and not x.opened() and x.said("the price moved too fast"); x.end()
    for a in (10012, 10011, 10031, "none"): x = World(); x.w.answer = {1: a}; x.go(300); assert len(x.entries()) == 1 and not x.opened() and x.said("no clear answer"), a; x.end()
    x = World(); x.w.answer = {1: "none but done"}; x.go(300); assert len(x.entries()) == 1 == len(x.opened()) and x.said("the trade is there") and len(x.bot.mem.d["open"]) == 1; x.end()
    x = World(); x.w.answer = {1: ("done later", 3000)}; x.go(300); assert len(x.entries()) == 1 == len(x.opened()) and x.said("the trade is there"); x.end()
    x = World(); x.w.answer = {1: ("done later", 20000)}; x.go(300); assert len(x.entries()) == 1 == len(x.opened()) and x.said("I look after it") and len(x.bot.mem.d["open"]) == 1; x.end()
    for a, word in ((10019, "not enough free money"), (10006, "rejected"), (10014, "lot size"), (10016, "does not accept the stop"), (10027, "Algo Trading"), (10033, "too many orders")): x = World(); x.w.answer = {1: a}; x.go(300); assert len(x.entries()) == 1 and not x.opened() and x.said(word), a; x.end()
    x = World(); x.w.answer = {1: 10030}; x.go(60); assert len(x.opened()) == 1 and 2 <= len(x.entries()) <= 4 and len({q["type_filling"] for q in x.entries()}) >= 2; x.end()
    x = World(spec=dict(filling_mode=0)); x.go(60); assert len(x.opened()) == 1 and x.entries()[0]["type_filling"] == 2; x.end(); x = World(spec=dict(filling_mode=3)); x.go(60); assert len(x.opened()) == 1; return x


def market_closed():
    """closed for the first 40 seconds of the bar: traded after that; closed for ten minutes: dropped; closed while the price stands still: one order or stop change, not one every few seconds"""
    x = World(); x.w.closed = lambda now, s: now < x.t + 40000; x.go(300); assert len(x.opened()) == 1; x.end()
    x = World(); x.w.closed = lambda now, s: now < x.t + 600000; x.go(900); assert not x.opened() and x.said("still closed") and 5 <= len(x.entries()) <= 14, len(x.entries()); x.end()
    def standing(x, a, b): m = next(iter(x.w.m.values())); m.known = np.where((m.t > a) & (m.t < b), b, m.t); x.w.closed = lambda now, s: a - 1000 <= now < b            # no new price and no trading from a to b
    x = World(); standing(x, x.t, x.t + 3600000); x.go(200); assert x.said("still closed") and len(x.entries()) == 1, len(x.entries()); x.go(3700); assert not x.opened() and len(x.entries()) == 1; x.end()
    x = World("bitcoin_4"); x.go(2 * 86400, step=20); at = [q for q, r in x.w.sent if r["action"] == 6][20]; x.end()
    x = World("bitcoin_4"); standing(x, at, at + 48 * 3600000); after = (at - x.t) / 1000; x.go(after + 3600, step=20); lists = x.w.positions_get; x.w.positions_get = lambda **k: (); x.go(after + 3660, step=20); x.w.positions_get = lists          # meanwhile MT5 shows no trades for a minute
    x.go(after + 47 * 3600, step=20); n = sum(q >= at - 1000 for q, _ in x.w.sent); assert n == 1 and x.said("moving the stop was refused: the market is closed"), n; return x


def spread():
    """a spread over the preset's limit: no trade"""
    x = World(); m = x.w.m["BTCUSD-ECNc"]; m.sp = np.full(len(m.sp), 3100, np.int32); x.go(300); assert not x.entries() and x.said("the spread is 31.00, more than 30.00"); return x


def accounts():
    """only demo accounts and the one real cent account of settings.txt"""
    def why(settings=None, **k):
        x = World(**k); x.text = x.text.replace("real_cent_account = 12345678", "real_cent_account = " + settings) if settings is not None else x.text; x.start()
        try: x.go(60)
        except L.Stop as e: assert not x.w.sent and "12345678" not in str(e); x.end(); return str(e)
        n = len(x.opened()); x.end(); return n
    none, other = "", "87654321"
    assert why() == 1 and why(trade_mode=0) == 1 and why(none, trade_mode=0, currency="USD", balance=10000.0) == 1
    assert "names no real cent account" in why(none) and "not the one" in why(other) and "is in USD" in why(currency="USD", balance=10000.0) and "contest" in why(trade_mode=1) and "netting" in why(margin_mode=0)
    x = World("bitcoin_3").go(60); n = len(x.w.sent); x.w.login = 5555; x.go(40000, step=5); assert x.said("WAITING", "another account") and len(x.w.sent) == n; x.w.login = 12345678; x.go(41000, step=5); assert x.lines[-1].startswith("Connected again") or x.said("Connected again"); x.end()
    x = World(at=-15); x.w.trade_mode = 0; x.text = x.text.replace("12345678", other); x.start(); x.go(0); x.w.trade_mode = 2; x.go(300); assert not x.w.sent and x.said("WAITING", "REAL account"); x.end()          # MT5 shows a demo account at first, the truth some seconds later
    x = World(); real = x.w.account_info; n = [0]                                # the account is changed between the look at it and the order
    def changed():
        a = real(); n[0] += x.w.now >= x.t; return a._replace(login=5555) if a and n[0] == 4 else a
    x.w.account_info = changed; x.go(300); assert not x.w.sent and x.said("no longer connected to this account"), (n, x.lines[-3:]); return x


def algo_trading():
    """the button is off at the signal: traded when it is switched on within 120 seconds, else not"""
    for on, n in ((60, 1), (500, 0)): x = World(); x.w.terminal["trade_allowed"] = False; x.go(on); x.w.terminal["trade_allowed"] = True; x.go(900); assert len(x.opened()) == n and x.said("CANNOT TRADE NOW", "Algo Trading") and x.said("possible again"), on; x.end()
    x = World(); x.w.terminal["tradeapi_disabled"] = True; x.go(300); assert not x.w.sent and x.said("external Python API"); x.end(); x = World(); x.w.account["trade_allowed"] = False; x.go(300); assert not x.w.sent and x.said("investor password"); return x


def small_account():
    """too little money for the smallest lot: no trade, with the figures; and the smallest lot when it just fits"""
    x = World("gold_1", balance=1000.0).go(300); assert not x.entries() and x.said("the smallest lot (0.01) would risk"), x.lines; x.end()
    x = World("gold_1", balance=60000.0).go(300); p = x.opened(); assert len(p) == 1 and p[0].volume * 100 * abs(p[0].price - x.entries()[0]["sl"]) <= 300 * 1.01; return x


def wrong_worth():
    """MT5's value of one lot does not fit the contract: no trade"""
    x = World(); x.w.worth["BTCUSD-ECNc"] = 0.01; x.go(300); assert not x.entries() and x.said("two different values"); return x


def margin():
    """less free money than the trade needs: a smaller trade; not enough for the smallest lot: none"""
    x = World().go(60); lots = x.opened()[0].volume; x.end(); x = World(spec=dict(leverage=0.25)).go(60); p = x.opened()[0]; need = p.volume * 0.01 * p.price * 100 / 0.25; assert len(x.entries()) == 1 and p.volume < lots and 940000 < need <= 950001, (p.volume, lots, need); x.end()
    x = World(spec=dict(leverage=0.00001)).go(60); assert not x.entries() and x.said("not enough free money"); return x


def long_sleep():
    """the PC sleeps for five hours over the signal: no late trade; an open trade is looked after again"""
    x = World(); x.go(-100); x.w.advance(x.t + 5 * 3600000); x.go(5 * 3600 + 60); assert not x.entries(); return x


def stop_follows():
    """the stop only ever moves towards the profit"""
    n = 0
    for key in ("bitcoin_1", "bitcoin_3", "bitcoin_4", "gold_1", "gold_3"):
        x = World(key).go(6 * 86400, step=20); r = x.moves(); last = x
        for e, d in zip(x.entries(), x.opened()): side = 1 if e["type"] == 0 else -1; v = [e["sl"]] + [q["sl"] for q in r if q["position"] == d.position_id]; assert all((b - a) * side > 0 for a, b in zip(v, v[1:])); n += len(v) - 1
        if key != "gold_3": x.end()
    assert n > 5, n; return last


def end_of_day():
    """the 30-minute strategy closes at 21:00, also when the program was off at that time"""
    for off in (False, True):
        for no in range(4):
            x = World("bitcoin_30min", no).go(60); d = x.t // 86400000 * 86400000; close = d + 21 * 3600000 + (86400000 if x.w.now >= d + 21 * 3600000 else 0)
            if off: x.w.advance(close + 3 * 3600000)
            else: x.go((close - x.t) / 1000 + 5, step=5)
            if x.w.open or x.deals_out(3): break
            x.end()
        if off: x.start().go((close - x.t) / 1000 + 3 * 3600 + 60)
        assert not x.w.open and x.deals_out(3) and (x.said("past 21:00") or x.said("21:00 MT5 time of an earlier day has passed")), (off, x.lines[-3:]); x.end() if not off else None
    return x


World.deals_out = lambda self, reason: [d for d in self.w.deals if d.entry == 1 and d.reason == reason]


def stop_taken_away():
    """somebody removes the stop: it goes back; is the price already past that place, the trade is closed"""
    x = World().go(60); p = next(iter(x.w.open.values())); first = p["sl"]; p["sl"] = 0.0; x.go(120); assert p["sl"] == first; x.end()
    x = World().go(60); p = next(iter(x.w.open.values())); p["sl"] = 0.0; x.bot.mem.d["open"][str(p["identifier"])]["stop"] = p["price"] * (1.5 if p["side"] > 0 else 0.5); x.go(120); assert not x.w.open and x.said("it has no stop"); x.end()
    x = World().go(60); p = next(iter(x.w.open.values())); _, bid, ask = x.w.m[p["symbol"]].quote(x.w.now); price = bid if p["side"] > 0 else ask; best = p["sl"] = round((price + p["sl"]) / 2, 2); x.go(65); p["sl"] = 0.0; x.go(120); assert p["sl"] == best, (p, best); x.end()          # not to the first place, but to the best one
    x = World("bitcoin_4").go(60); p = next(iter(x.w.open.values())); done = 0          # moved away by hand, followed from there, then taken away: also back to the best place that it ever had
    for at in range(600, 86400, 600):
        if done or not x.w.open: break
        x.go(at, step=20); best = p["sl"]
        if not x.w.open or len(x.moves()) < 2: continue
        away = p["sl"] = round(best - p["side"] * 0.03 * p["price"], 2); x.go(at + 60, step=5); now = p["sl"]; price = x.w.m[p["symbol"]].quote(x.w.now)[1 if p["side"] > 0 else 2]
        if x.w.open and now not in (0.0, away) and (best - now) * p["side"] > 20 and (price - best) * p["side"] > 20: p["sl"] = 0.0; x.go(at + 90, step=5); assert p["sl"] == best, (p, best, now); done += 1
        elif x.w.open: p["sl"] = max(best, p["sl"], key=lambda v: v * p["side"])
    assert done; x.end()
    x = World("bitcoin_4"); send = x.w.order_send; best = {}; back = []
    def order_send(r):                                                          # every stop that the program sets is taken away at once
        p = x.w.open.get(r.get("position")); q = send(r)
        if r["action"] == 6: back.append((r["sl"] - best.get(p["ticket"], r["sl"])) * p["side"]); best[p["ticket"]] = p["sl"]; p["sl"] = 0.0
        return q
    x.w.order_send = order_send; x.go(86400, step=20); assert len(back) > 50 and min(back) >= 0, (len(back), min(back, default=None)); return x


def no_stop_in_history():
    """the broker's history does not show the first stop: the program's own note is used, also after a restart"""
    x = World(); x.w.drop_order_sl = True; x.go(60); n = next(iter(x.bot.mem.d["open"].values())); assert n["stop"] == x.entries()[0]["sl"]; [os.remove(f"{x.folder}/{q}") for q in os.listdir(x.folder) if q.startswith("memory")]; x.start().go(90); assert next(iter(x.bot.mem.d["open"].values()))["stop"] == n["stop"]; return x


def lose(x, m, no, magic=None):
    for e, q in ((0, 0.0), (1, m)): x.w.deal(t=x.w.now, type=e, entry=e, magic=x.magic if magic is None else magic, position_id=no, reason=3, volume=1.0, price=1.0, commission=0.0, swap=0.0, profit=q, symbol="BTCUSD-ECNc", comment="")


def loss_limit():
    """20 % lost: no new trades until the file is deleted; open trades are still looked after"""
    x = World(); x.go(-100); x.w.balance = 1_000_000.0; assert x.bot.mem.d["begin"]; no = 9001
    for e, m in ((0, 0.0), (1, -210000.0)): x.w.deal(t=x.w.now, type=e, entry=e, magic=x.magic, position_id=no, reason=3, volume=1.0, price=1.0, commission=0.0, swap=0.0, profit=m, symbol="BTCUSD-ECNc", comment="")
    x.go(300); file = x.bot.brake_file; assert os.path.basename(file) == os.path.basename(x.bot.mem.path).replace("memory_", "LOSS_LIMIT_REACHED_").replace(".json", ".txt") and not x.entries() and os.path.exists(file) and x.said("LOSS LIMIT", "21.0%") and x.said("the loss limit was reached"); x.start().go(3000); assert not x.entries() and x.said("NO NEW TRADES"); n = L.check(x.start("check").bot); assert n and x.said("4_TRADE", "Loss limit") and x.said("3_SHADOW: READY.") and x.said("4_TRADE:  NOT READY: Loss limit"); x.start().go(3300)
    os.remove(file); x.go(3700); assert x.said("loss limit was reset") and not os.path.exists(file) and not x.bot.mem.d["braked"]; x.end()
    x = World(at=-7500); x.w.trade_mode = 0; x.go(-7450); x.w.trade_mode = 2; lose(x, -210000.0, no); x.go(-7000); assert x.said("LOSS LIMIT", "21.0%") and x.said("now shows that this is the REAL CENT ACCOUNT") and os.path.exists(x.bot.brake_file); x.w.trade_mode = 0; x.start().go(300); assert x.bot.mem.d["braked"] is True and not x.said("was reset") and not x.entries(); x.end()          # MT5 shows a demo account at first, also at the next start
    x = World(at=-28800); x.go(-28770); lose(x, -210000.0, no); x.go(-25000); file = x.bot.brake_file; open(x.bot.mem.path, "w").write("{broken"); x.start().go(-21000); assert x.said("My notes were damaged") and x.said("NO NEW TRADES"); os.remove(file); x.go(300); assert x.said("was reset") and not os.path.exists(file) and len(x.entries()) == 1, x.lines; x.end()          # damaged notes: the file has to be deleted only once
    x = World(at=-28800); x.go(-28770); lose(x, -210000.0, no); x.go(-40); os.remove(x.bot.brake_file); whole = x.w.history_deals_get; x.w.history_deals_get = lambda *a, **k: () if x.w.now < x.t + 30000 else whole(*a, **k); x.start().go(300); assert x.said("was reset") and len(x.entries()) == 1, x.lines; x.end()          # deleted, but MT5 is still loading the history when the signal comes
    x = World(at=-28800, trade_mode=0); x.go(-28770); lose(x, -210000.0, no); x.go(-25000); assert x.said("LOSS LIMIT", "21.0%"); x.w.login = 5555; x.w.deals.clear(); x.start().go(300); assert len(x.entries()) == 1 and not x.said("NO NEW TRADES"), x.lines; x.end()          # another demo account does not inherit it
    x = World(at=-28800); x.go(-28770); lose(x, -1000000.0, no); x.go(-25000); assert x.said("LOSS LIMIT", "100.0%"); x.w.balance += 1000000.0; os.remove(x.bot.brake_file); x.go(300); assert x.said("loss limit was reset") and not x.bot.mem.d["braked"] and len(x.entries()) == 1, x.bot.mem.d; x.end()          # everything lost, then new money
    x = World("bitcoin_3", only=False); x.go(-250); os.mkdir(f"{x.folder}/x"); x.bot.brake_file = f"{x.folder}/x/missing/file.txt"                             # the file cannot be written: the limit holds all the same
    for e, m in ((0, 0.0), (1, -210000.0)): x.w.deal(t=x.w.now, type=e, entry=e, magic=x.magic, position_id=no, reason=3, volume=1.0, price=1.0, commission=0.0, swap=0.0, profit=m, symbol="BTCUSD-ECNc", comment="")
    x.go(7300); assert not x.entries() and x.bot.mem.d["braked"] == "no file yet" and sum("LOSS LIMIT" in q for q in x.lines) == 1; os.mkdir(f"{x.folder}/x/missing"); x.go(10900); assert x.bot.mem.d["braked"] is True and os.path.exists(f"{x.folder}/x/missing/file.txt") and not x.entries()
    return x


def money_in_and_out():
    """money paid in or out does not change the loss limit; a history that is still loading does not set it off; one that stays short does not switch it off"""
    x = World(at=-7500); x.w.answer = {"all": 10006}; x.go(-7300); lose(x, -120000.0, 9001); x.go(-3500); x.w.balance -= 500000.0; x.go(300); assert not x.said("LOSS LIMIT") and abs(x.bot.mem.d["level"] - 0.88) < 0.001, x.bot.mem.d; x.end()
    x = World(at=-7500); x.w.answer = {"all": 10006}; x.go(-7300); lose(x, -190000.0, 9001); x.go(-3500); x.w.balance += 9000000.0; x.go(100); lose(x, -200000.0, 9002); x.go(3700); assert x.said("LOSS LIMIT", "20.7%"), (x.bot.mem.d, x.lines[-3:]); x.end()
    for slow in (6, 90): x = World(at=-7500); x.w.answer = {"all": 10006}; x.w.slow = slow; x.go(-7300); lose(x, 400000.0, 9001); x.go(-3500); down = x.t - 300000; x.w.no_ipc = lambda now: down < now < x.t + 5000; x.go(7300); assert not x.said("LOSS LIMIT") and abs(x.bot.mem.d["level"] - 1.4) < 0.001, (slow, x.bot.mem.d); x.end()
    x = World(at=-7500); x.w.answer = {"all": 10006}; x.go(-7300); x.bot.mem.d["deals"] = 100; x.go(100000, step=60); assert x.bot.mem.d["deals"] < 100 and x.bot.mem.d["unclear"] is None; lose(x, -250000.0, 9002); x.go(104000, step=60); assert x.said("LOSS LIMIT", "25.0%"), x.bot.mem.d; x.end()
    x = World(at=-28800); x.w.answer = {"all": 10006}; x.go(-25000); x.bot.mem.d["deals"] += 2; x.go(-21000); assert x.bot.mem.d["unclear"]; x.w.balance += 9000000.0; x.go(-17500); lose(x, -250000.0, 9003); x.go(-14000); assert x.bot.mem.d["unclear"] is None and abs(x.bot.mem.d["level"] - 0.975) < 1e-6, x.bot.mem.d; return x          # money paid in while the history does not fit


def new_folder():
    """no notes (a new folder, a deleted file) but trades of this program on the account: the loss limit counts them, whatever was paid in or out and whatever else was traded; the PC's clock does not matter"""
    def money(x, m, kind=2): x.w.deal(t=x.w.now, type=kind, entry=0, magic=0, position_id=0, reason=0, volume=0.0, price=0.0, commission=0.0, swap=0.0, profit=m, symbol="", comment="")
    def moved(x): shutil.rmtree(x.folder); x.folder = tempfile.mkdtemp(); x.lines.clear(); return x.start()
    x = World(at=-28800); x.go(-28770); lose(x, -210000.0, 9001); x.go(-25000); assert x.said("LOSS LIMIT", "21.0%"); moved(x).go(300); assert x.said("made 1 trades on this account before") and x.said("LOSS LIMIT", "21.0%") and not x.entries() and os.path.exists(x.bot.brake_file); x.end()
    x = World(at=-28800); x.go(-28770); lose(x, 250000.0, 9001); x.go(-28760); lose(x, -200000.0, 9002); x.go(-28750); money(x, 5000000.0); x.go(-28740); lose(x, -700000.0, 9003, 0); x.go(-28730); lose(x, 107000.0, 9004); moved(x).go(-20000); want = 1.25 * (1 - 200 / 1250) * (1 + 107 / 5350); assert abs(x.bot.mem.d["level"] - want) < 1e-6 and abs(x.bot.mem.d["best"] - 1.25) < 1e-6 and not x.said("LOSS LIMIT"), (x.bot.mem.d, want)
    os.remove(x.bot.mem.path); x.start().go(300); assert abs(x.bot.mem.d["best"] - 1.25) < 1e-6 and len(x.entries()) == 1; level = x.bot.mem.d["level"]; moved(x).go(4000); assert abs(x.bot.mem.d["level"] / x.bot.mem.d["best"] - level / 1.25) < 0.02 and x.said("made 4 trades"), (x.bot.mem.d, level); x.end()          # the second time with one of them still open
    x = World(at=-28800); x.go(-28770); lose(x, -300000.0, 9001, 555); x.go(300); assert not x.said("on this account before") and x.bot.mem.d["level"] == 1.0 and len(x.entries()) == 1; x.end()
    x = World(at=-28800); x.go(-28770); lose(x, -210000.0, 9001); x.go(-25000); real = x.w.history_deals_get; x.w.history_deals_get = lambda *a, **k: () if x.w.now < x.t - 22000000 else real(*a, **k); moved(x).go(300); assert x.said("LOSS LIMIT", "21.0%") and x.said("does not show the whole history of this account yet") and not x.entries(), x.bot.mem.d; x.end()          # MT5 is still loading the history
    x = World(at=-28800); x.go(-28770); lose(x, -210000.0, 9001); x.go(-25000); part = x.w.history_deals_get; x.w.history_deals_get = lambda *a, **k: tuple(d for d in part(*a, **k) if d.type == 2) if x.w.now < x.t - 20000000 else part(*a, **k); moved(x).go(300); assert x.said("LOSS LIMIT", "21.0%") and not x.entries(), x.bot.mem.d; x.end()          # first only the deposit, the trades much later
    x = World(at=-28800); x.go(-28770); lose(x, 400000.0, 9001); x.go(-28760); lose(x, -310000.0, 9002); x.go(-25000); whole = x.w.history_deals_get; x.w.history_deals_get = lambda *a, **k: tuple(d for d in whole(*a, **k) if d.position_id != 9001) if x.w.now < x.t - 20000000 else whole(*a, **k); moved(x).go(300); assert x.said("LOSS LIMIT", "22.1%") and not x.entries(), x.bot.mem.d; x.end()          # one trade is missing at first: it was the gain before the loss
    x = World(at=-28800); x.w.balance += 5000.0; x.go(-25000); assert x.said("does not show the whole history") and x.bot.mem.d["begin"] is None; begun = x.bot.mem.d["unclear"]; x.start().go(-21500); assert begun and x.bot.mem.d["unclear"] == begun; x.start().go(-17900); assert x.bot.mem.d["begin"] and x.bot.mem.d["unclear"] is None; lose(x, -400000.0, 9001); x.go(-14300); assert x.said("LOSS LIMIT"), x.bot.mem.d; x.end()          # the history never fits: after two hours on with what is there, a restart does not begin the two hours anew
    x = World(at=-28800); x.go(-28770); lose(x, -100000.0, 9001); x.go(-25000); money(x, 1000000.0, 3); x.w.balance -= 1000000.0; x.w.credit = 1000000.0; x.go(-21000); lose(x, -190000.0, 9002); x.go(-17500); want = 0.9 * 0.9; assert abs(x.bot.mem.d["level"] - want) < 1e-6, x.bot.mem.d; moved(x).go(-14000); assert abs(x.bot.mem.d["level"] - want) < 1e-6 and not x.said("LOSS LIMIT"), x.bot.mem.d; x.end()          # a credit from the broker
    for days in (-30, 30): x = World(at=-28800, ahead=7200 - days * 86400); x.go(-28770); lose(x, -210000.0, 9001); x.go(300); assert x.said("LOSS LIMIT", "21.0%") and not x.entries(), days; days < 0 and x.end()
    return x


def once_running():
    """whatever comes up while it runs, the program does not end: there may be open trades to look after. The log shows no Windows user name"""
    x = World().go(60); p = next(iter(x.w.open.values())); first = p["sl"]; real = x.bot.status; until = x.w.now + 20000
    def status():
        if x.w.now < until: raise L.Stop("something that would end the program at the start")
        return real()
    x.bot.status = status; p["sl"] = 0.0; x.go(130); assert p["sl"] == first and x.said("WAITING", "would end the program") and x.said("Connected again")
    home = os.path.expanduser("~"); f = io.StringIO()
    with contextlib.redirect_stdout(f): L.Diary(x.folder)(f"mt5_path = {home}\\MT5\\terminal64.exe")
    log = "".join(open(f"{x.folder}/logs/{q}").read() for q in os.listdir(f"{x.folder}/logs")); assert home in f.getvalue() and home not in log and "mt5_path = %USERPROFILE%\\MT5\\terminal64.exe" in log, log; return x


def quiet_requests():
    """a change of the stop or a closing that the broker takes but that never shows up, or refuses again and again: tried ever more seldom, at most once a minute in the end"""
    for how in (10009, 10008, 10016):
        x = World("bitcoin_30min").go(60); d = x.t // 86400000 * 86400000; close = (d + 21 * 3600000 + (86400000 if x.w.now >= d + 21 * 3600000 else 0) - x.t) / 1000; send = x.w.order_send
        x.go(close - 5, step=5); assert len(x.w.open) == 1; before = len(x.w.sent); x.w.order_send = lambda r, x=x: (x.w.sent.append((x.w.now, r)), F.make("OrderSendResult", retcode=how, deal=0, order=1, volume=r["volume"], price=0.0, bid=0.0, ask=0.0, comment="", request_id=0, retcode_external=0, request=None))[1]
        x.go(close + 1800, step=1); tries = sum("position" in r and r["action"] == 1 for _, r in x.w.sent[before:]); assert 25 <= tries <= 36, (how, tries); x.w.order_send = send; x.go(close + 1900, step=1); assert not x.w.open; x.end()
    n = {}
    for how in ("normal", "ignored", 10025, 10016):
        x = World("bitcoin_3").go(60); p = next(iter(x.w.open.values())); m = x.w.m["BTCUSD-ECNc"]; send = x.w.order_send
        def order_send(r, p=p, x=x, send=send, how=how):
            keep = p["sl"]; q = send(r)
            if r["action"] == 6 and how != "normal": p["sl"] = keep; q = q if how == "ignored" else q._replace(retcode=how)
            return q
        x.w.order_send = order_send; k = next(k for k in range(0, 400000, 60) if (m.quote(x.t + 60000 + k * 1000)[1] - p["price"]) * p["side"] > 1.6 * abs(p["price"] - p["sl"])); x.w.advance(x.t + 60000 + k * 1000); start = (x.w.now - x.t) / 1000; before = len(x.moves()); x.go(start + 1800, step=1); n[how] = len(x.moves()) - before; how != 10016 and x.end()
    assert n["normal"] >= 1 and all(1 <= n[q] <= 36 for q in ("ignored", 10025, 10016)), n; return x


def settings_file():
    """slips in settings.txt stop the program with the line and a plain reason; what Notepad does to a file is fine"""
    folder = tempfile.mkdtemp(); path = f"{folder}/settings.txt"
    def read(b):
        with open(path, "wb") as f: f.write(b if isinstance(b, bytes) else b.encode())
        try: return L.read_settings(path)
        except L.Stop as e: return str(e)
    every = "".join(f"\r\n{k} = no" for k in L.ROWS)
    def read(b, read=read):                                                     # the lines of the strategies must all be there: the ones that a case does not name are added
        b = b if isinstance(b, bytes) else b.encode(); enc = "utf-16" if b[:2] == b"\xff\xfe" else "cp1252"; have = b.decode(enc); return read((have + "\r\n" + "".join(q for q in every.splitlines(True) if q.strip() and q.split("=")[0].strip() not in have.lower())).encode(enc) if have else b)
    for enc in ("utf-8", "utf-8-sig", "utf-16", "cp1252"): v = read("; remark\r\nRisk_Percent = 0,25 ; half\r\nreal_cent_account = 123 \r\ngold_2 = TRADE\r\ngold_1 = shadow\r\n".encode(enc)); assert v["risk_percent"] == 0.25 and v["real_cent_account"] == "123" and v["gold_2"] == "trade" and v["gold_1"] == "shadow", (enc, v)
    for b, word in (("risk = 1", "line 1"), ("risk_percent = 5", "between"), ("risk_percent = a", "a number"), ("risk_percent = nan", "between"), ("risk_percent = 0", "between"), ("gold_1 = maybe", "no, shadow or trade"), ("gold_1 = trade\ngold_1 = no", "twice"), ("real_cent_account = 12 34", "only the digits"), ("\n12345678", "line 2: I do not understand"), ("bitcoin_5 trade", "do not understand")): v = read(b); assert isinstance(v, str) and word in v, (b, v)
    assert "12345678" not in read("12345678") and "secret" not in read("password = secret"); lines = every.strip().splitlines(); v = read(every); assert not isinstance(v, str)
    for gone in (3, 7):
        with open(path, "w") as f: f.write("\n".join(("; " if n == gone else "") + q for n, q in enumerate(lines)))
        v = str(try_(lambda: L.read_settings(path))); assert "is missing" in v and lines[gone].split("=")[0].strip() in v, v
    v = read(every); assert v["gold_2"] == "no" and v["risk_percent"] == 0.5 and v["real_cent_account"] == ""; os.remove(path); assert "missing" in str(try_(lambda: L.read_settings(path))); shutil.rmtree(folder)


def try_(f):
    try: return f()
    except (L.Stop, L.NotReady) as e: return e


def odd_answers():
    """an empty list given as None; a call that fails inside; a broken memory file"""
    x = World(); x.w.none_when_empty = True; x.go(60); assert len(x.opened()) == 1; x.end()
    x = World(); real = x.w.symbol_info_tick; n = [0]
    def broken(name):
        n[0] += 1
        if 5 < n[0] < 9: raise RuntimeError("something odd")
        return real(name)
    x.w.symbol_info_tick = broken; x.go(60); assert len(x.opened()) == 1 and sum("something odd" in q for q in x.lines) == 1; x.end()
    x = World(); x.go(-250); name = next(q for q in os.listdir(x.folder) if q.startswith("memory")); open(f"{x.folder}/{name}", "w").write("{broken"); x.start().go(60); assert len(x.opened()) == 1; x.end()
    x = World(); x.go(-250); name = next(q for q in os.listdir(x.folder) if q.startswith("memory")); open(f"{x.folder}/{name}", "w").write("{broken"); keep = os.replace
    def held(a, b):
        if b.endswith(".broken"): raise PermissionError("another program holds the file")
        return keep(a, b)
    os.replace = held; wait = L.time.sleep; L.time.sleep = lambda s: None
    try: x.start().go(60)
    finally: os.replace = keep; L.time.sleep = wait
    assert len(x.opened()) == 1, x.lines; x.end()
    x = World(); x.go(-250); name = next(q for q in os.listdir(x.folder) if q.startswith("memory")); open(f"{x.folder}/{name}", "w").write("{broken"); n = [0]
    def held_for_a_moment(a, b):                                                # the damaged file is held for a second: neither put aside nor replaced
        n[0] += 1
        if n[0] <= 10: raise PermissionError("another program holds the file")
        return keep(a, b)
    os.replace = held_for_a_moment; L.time.sleep = lambda s: None
    try: x.start().go(60)
    finally: os.replace = keep; L.time.sleep = wait
    assert len(x.opened()) == 1 and x.said("My notes were damaged") and any(q.endswith(".broken") for q in os.listdir(x.folder)), x.lines; x.end()
    for who in ("size", "send"):                                                 # MT5 does not answer three times, just when the order is made
        x = World(); real_account = x.w.account_info; n = [3]
        def shaky():
            if n[0] and sys._getframe(1).f_code.co_name == who:
                n[0] -= 1
                if n[0] == 1 and who == "send": raise SystemError("odd")
                return None
            return real_account()
        x.w.account_info = shaky; x.go(60); assert len(x.opened()) == 1 and not n[0], (who, x.lines[-2:]); y = x; x.end()
    for what, how, why in (("history_deals_get", "none", "MT5 did not answer"), ("symbol_info_tick", "none", "MT5 did not answer"), ("order_calc_margin", "raise", "there was an error, see above")):          # never an answer: no trade, and the true reason
        x = World(); real_call = getattr(x.w, what)
        def silent(*a, x=x, how=how, real_call=real_call, **k):
            if not x.t - 1000 < x.w.now < x.t + 130000 or sys._getframe(1).f_code.co_name == "price": return real_call(*a, **k)
            if how == "raise": raise SystemError("odd")
            x.w.error = (-1, "Terminal: Call failed"); return None
        setattr(x.w, what, silent); x.go(200); assert not x.opened() and x.said("not traded: " + why), (what, how, x.lines[-3:]); x.end()
    for what in ("order_calc_margin", "order_calc_profit"):                      # one failed question: again; never an answer: no trade, and the reason
        for times in (1, 10**9):
            x = World(); real_call = getattr(x.w, what); n = [times]; only = what == "order_calc_profit"
            def fails(*a): n[0] -= 1; return None if n[0] >= 0 else real_call(*a)
            info = x.w.info; x.w.info = (lambda m: info(m)._replace(trade_tick_value=0.0, trade_tick_value_loss=0.0, trade_contract_size=0.0)) if only and times > 1 else info
            setattr(x.w, what, fails); x.go(200); assert len(x.opened()) == (times == 1) and (times == 1 or x.said("not traded: MT5 cannot say")), (what, times, x.lines[-2:]); y = x; (only and times > 1) or x.end()
    return y


def interrupted():
    """MT5 breaks off, or the program fails inside, right after an order went out: never a second order"""
    for how in ("none", "done"):
        x = World("bitcoin_3", only=False); real = x.w.order_send; sent = []
        def send(r, real=real, sent=sent):
            if r["action"] != 1: return real(r)
            sent.append(r["magic"])
            if len(sent) > 1: return real(r)
            if how == "done": real(r)
            raise SystemError("broken off")
        with settle(0): x.w.order_send = send; x.go(300)
        assert sent and len(sent) == len(set(sent)) and x.said("broken off") and x.said("order sent, but something went wrong") and len(x.opened()) == len(sent) - (how == "none"), (how, sent)
        x.end()
    x = World("bitcoin_3", only=False); real2, n = L.last_signal, [0]; x.w.terminal["trade_allowed"] = False
    def last_signal(*a):                                                        # breaks off three times at Bitcoin 4, after the signal of Bitcoin 3 was noted and while it has to wait
        n[0] += a[-1]["MagicNumber"] == 26122504
        if a[-1]["MagicNumber"] == 26122504 and n[0] < 4: raise ValueError("something odd")
        return real2(*a)
    L.last_signal = last_signal
    try:
        with settle(0): x.go(40); assert len(x.bot.waiting) and not x.entries(); x.w.terminal["trade_allowed"] = True; x.go(300)
    finally: L.last_signal = real2
    magics = [q["magic"] for q in x.entries()]; assert n[0] >= 4 and x.magic in magics and len(magics) == len(set(magics)) and sum("not traded" in q for q in x.lines) == 0, (n, magics, x.lines[-6:])
    return x


def errors_stay_local():
    """an error inside that comes again and again in one market, one trade or at the loss limit: written down, tried again ever more seldom, and everything else goes on"""
    for bad, key in (("XAUUSD-ECNc", "bitcoin_3"), ("BTCUSD-ECNc", "gold_1")):
        for what in ("copy_rates_from_pos", "symbol_info_tick", "symbol_info"):
            x = World(key, kinds=["BTC", "XAU"], only=False, at=-4000); real, link = getattr(x.w, what), x.w.initialize; n = [0, 0]
            def call(name, *a, real=real, n=n, x=x, bad=bad):
                if name == bad and x.w.now > x.t - 3500000: n[0] += 1; raise SystemError("odd")
                return real(name, *a)
            def initialize(*a, link=link, n=n, **k): n[1] += 1; return link(*a, **k)
            setattr(x.w, what, call); x.w.initialize = initialize; x.go(3600, step=2); errors = [q for q in x.lines if "ERROR" in q]
            assert [d for d in x.opened() if d.symbol != bad] and not [d for d in x.opened() if d.symbol == bad and d.time_msc > x.t], (bad, what, x.lines[-3:])
            assert 1 <= len(errors) <= 6 and all("everything else goes on" in q and "odd" in q for q in errors) and 60 < n[0] < 500 and n[1] > 3, (bad, what, len(errors), n); y = x; x.end()
    x = World("bitcoin_3", only=False); send = x.w.order_send; ill = []
    def order_send(r):                                                          # the stop of one trade cannot be moved: the program breaks off at it every time
        if r["action"] == 6 and (not ill or r["position"] == ill[0]): ill.append(r["position"]); raise SystemError("odd")
        return send(r)
    x.w.order_send = order_send; x.go(36 * 3600, step=20); assert len(ill) > 5 and x.moves() and ill[0] not in {r["position"] for r in x.moves()}, (len(ill), x.moves()); x.end()
    x = World().go(60); p = next(iter(x.w.open.values())); first = p["sl"]; x.w.terminal["connected"] = False; x.go(80)
    def symbol_select(name, on=True): raise SystemError("odd")
    x.w.symbol_select = symbol_select; x.w.terminal["connected"] = True; p["sl"] = 0.0; x.go(130); assert p["sl"] == first and x.said("ERROR", "everything else goes on"); x.end()          # connected again, but one call for the market fails for good
    x = World("bitcoin_3", only=False); link = x.w.initialize; n = [0, 0]; at = []
    def initialize(*a, **k): at.append(x.w.now); return link(*a, **k)
    def no_change(r):                                                           # no stop of any trade can be moved: many errors at different moments
        if r["action"] == 6: n[1] += 1; raise SystemError("odd")
        return x.send(r)
    x.go(-250); x.send = x.w.order_send; x.w.order_send = no_change; x.w.initialize = initialize; x.go(36 * 3600, step=5); assert n[1] > 100 and len(at) > 3 and min(np.diff(at)) >= 600000 and x.entries(), (n, len(at), min(np.diff(at)), len(x.entries())); x.end()
    x = World("bitcoin_3")
    def shutdown(): x.w.linked = False; raise SystemError("odd")
    x.w.shutdown = shutdown; x.w.terminal["connected"] = False; x.go(-100); x.w.terminal["connected"] = True; x.go(300); assert len(x.entries()) == 1; x.end()          # not even an error in MT5's own good-bye ends the program
    x = World(at=-600); real = x.w.copy_rates_from_pos; begin = x.w.now; hour = lambda: (x.w.now - begin) // 3600000
    def rates(name, *a):                                                        # the same error for some minutes, again three hours later, and then for good: said every time, but at most once an hour
        if 1 <= hour() < 1.1 or hour() == 4 or hour() >= 8: raise SystemError("odd")
        return real(name, *a)
    x.w.copy_rates_from_pos = rates; count = lambda: sum("ERROR" in q and "odd" in q for q in x.lines); n = []
    for h in (3, 7, 12): x.go(h * 3600 - 600, step=2); n.append(count())
    assert n[0] == 1 and n[1] == 2 and 4 <= n[2] - n[1] <= 5, n; x.end()
    for what in ("history_orders_get", "order_calc_profit"):                    # one of the two calls for the first stop fails for good: the trade is looked after all the same
        x = World("bitcoin_3")
        def broken(*a, **k): raise SystemError("odd")
        x.go(3); calc = x.w.order_calc_profit; x.go(1) if x.opened() else None; assert len(x.opened()) == 1; setattr(x.w, what, broken); x.bot.mem.d["open"].clear(); p = next(iter(x.w.open.values())); first = p["sl"]; p["sl"] = 0.0; x.go(60)
        assert p["sl"] == first and not x.said("ERROR"), (what, p["sl"], first, x.lines[-4:]); x.end()
    x = World(); x.bot.brake = lambda now: 1 / 0; x.go(300); assert not x.entries() and x.said("ERROR", "division by zero"); return x          # no new trade without the loss limit


def never_starts_mt5():
    """MT5 is closing or just opening, its window is still or already there, but it has no link for Python: the program waits and does not call it"""
    x = World(); x.go(-250); down = x.w.now + 5000; x.w.no_ipc = x.w.closing = lambda now: down < now < x.t - 100000; x.w.pipe = lambda now: not down < now < x.t - 100000
    x.go(-110); assert x.said("WAITING", "just starting or closing"); x.go(60); assert len(x.opened()) == 1 and x.said("Connected again"); return x


def hiccups():
    """after a break in the connection a call fails once or twice: the program goes on and the open trade is looked after; at the first start it waits"""
    for what in ("symbol_select", "symbol_info", "symbols_get"):
        for times in (1, 2):
            x = World().go(60); p = next(iter(x.w.open.values())); first = p["sl"]; x.w.terminal["connected"] = False; x.go(80); x.w.fail[what] = times; x.w.terminal["connected"] = True; p["sl"] = 0.0; x.go(130); assert p["sl"] == first and x.said("Connected again"), (what, times, x.lines[-3:]); x.end()
            x = World(); x.w.fail[what] = times; x.go(60); assert len(x.opened()) == 1, (what, times, x.lines); x.end()
    x = World().go(60); p = next(iter(x.w.open.values())); m = x.w.m["BTCUSD-ECNc"]; x.w.terminal["connected"] = False; x.go(80); m.spec["trade_mode"] = 0; x.w.terminal["connected"] = True; x.go(130); assert x.said("Connected again"); x.end()
    x = World(); x.go(-250); some = x.w.symbols_get; x.w.symbols_get = lambda group=None: () if x.w.now < x.t - 100000 else some(group); x.start().go(60); assert len(x.opened()) == 1 and not x.said("WAITING"); x.end()          # a restart while MT5 is still loading its list of markets
    for first in (True, False):                                                 # the same with the name typed into settings.txt, also at the very first start
        x = World(at=-600); x.text += "\r\nbitcoin_symbol = BTCUSD-ECNc"
        if not first: x.start().go(-400)
        x.w.gone = {"BTCUSD-ECNc"}; until = x.w.now + (5000 if first else 30000); advance = x.w.advance
        def loads(to, x=x, until=until, advance=advance):
            advance(to)
            if x.w.now >= until: x.w.gone = set()
        x.w.advance = loads
        x.start().go(60); assert len(x.opened()) == 1, (first, x.lines); x.end()
    x = World(); select = x.w.symbol_select                                      # MT5 is closed just when the program starts
    def closing(name, on=True):
        if x.w.now < x.t - 270000: x.w.no_ipc = lambda now: now < x.t - 240000
        return select(name, on)
    x.w.symbol_select = closing; x.go(60); assert len(x.opened()) == 1 and x.said("WAITING"); return x


def one_market_gone():
    """MT5 knows nothing of gold for hours: the Bitcoin trades are looked after and new ones made all the same, also after a break in the connection; when gold is back, it goes on there too"""
    for cut in (False, True):
        x = World("bitcoin_5", kinds=["BTC", "XAU"], only=False); x.go(-200); x.w.gone = {"XAUUSD-ECNc"}
        if cut: x.w.terminal["connected"] = False; x.go(-150); x.w.terminal["connected"] = True
        x.go(60); p = next(q for q in x.w.open.values() if q["magic"] == x.magic); first = p["sl"]; p["sl"] = 0.0; x.go(200); assert p["sl"] == first and sum("I go on without this market" in q for q in x.lines) == 1, (cut, x.lines[-4:])
        n = len(x.lines); x.w.gone = set(); x.go(7300); assert any("XAUUSD-ECNc" in q and "bar checked" in q for q in x.lines[n:]), x.lines[n:]; x.end()
    x = World().go(60); p = next(iter(x.w.open.values())); first = p["sl"]; x.w.terminal["connected"] = False; x.go(80); x.w.m["BTCUSD-ECNc"].selected = False; x.w.fail["symbol_select"] = 5; p["sl"] = 0.0; x.w.terminal["connected"] = True; x.go(95); assert p["sl"] == first, x.lines[-4:]; x.end()          # hidden after a break, and MT5 cannot put it back at once: asked again at every look
    x = World(); x.w.closed = lambda now, s: now < x.t + 70000; real = x.w.symbol_info; x.w.symbol_info = lambda name: None if x.t + 5000 < x.w.now < x.t + 80000 else real(name); x.go(130); assert len(x.opened()) == 1 and not x.said("WAITING"), x.lines[-3:]; x.end()
    for named in (False, True):                                                 # a restart while MT5 knows nothing of gold: it was there before, so the Bitcoin trade is looked after without waiting for it
        x = World("bitcoin_5", kinds=["BTC", "XAU"], only=False); x.text += "\r\ngold_symbol = XAUUSD-ECNc" if named else ""; x.start().go(60); p = next(q for q in x.w.open.values() if q["magic"] == x.magic); first = p["sl"]; x.go(100); p["sl"] = 0.0; x.w.gone = {"XAUUSD-ECNc"}; x.w.none_when_empty = True
        x.start().go(200); assert p["sl"] == first and sum("I go on without" in q for q in x.lines) == 1 and x.said("MT5 shows no price of XAUUSD-ECNc" if named else "write that name into settings.txt at gold_symbol") and not x.said("WAITING"), (named, x.lines[-4:]); x.w.gone = set(); x.go(260); assert x.said("XAUUSD-ECNc is back"); x.go(7300); assert any("XAUUSD-ECNc" in q and "bar checked" in q for q in x.lines), (named, x.lines[-4:]); x.end()
    return market_comes_back()


def market_comes_back():
    """a market comes back after a while: its bars have a hole until MT5 has fetched them, so it is judged 20 seconds later, as after a new connection"""
    for key in ("bitcoin_1", "bitcoin_3", "bitcoin_5"):
        for lazy in (False, True):
            for back in (600, 1500): x = World(key); x.w.slow = 10; x.w.lazy = lazy; x.go(-20); x.w.gone = {"BTCUSD-ECNc"}; x.go(back); x.w.gone = set(); x.go(back + 200); assert not x.entries(), ("late", key, lazy, back, x.lines[-3:]); x.end()
            for away, back in ((-20, 3), (-1500, 60)): x = World(key, at=-6000); x.w.slow = 10; x.w.lazy = lazy; x.go(away); x.w.gone = {"BTCUSD-ECNc"}; x.go(back); x.w.gone = set(); x.go(back + 200); at = [t for t, r in x.w.sent if r["action"] == 1]; assert len(at) == 1 and at[0] >= x.t + (back + 20) * 1000, ("in time", key, lazy, away, back, at, x.lines[-3:]); x.end()
    return World()


def slow_loading():
    """after a break or a sleep of the PC MT5 first shows bars with a hole, for a few seconds or for longer than the program waits: no trade ten minutes late, no trade on a signal that never was"""
    for key in ("bitcoin_1", "bitcoin_3", "bitcoin_5"):
        for back in (600, 1500): x = World(key); x.w.slow = 6; x.w.no_ipc = lambda now: x.t - 20000 < now < x.t + back * 1000; x.go(back + 200); assert not x.entries(), (key, back, x.lines[-3:]); y = x; back != 1500 and x.end()
        y.end()
        for back in (600, 1500): x = World(key); x.go(-20); x.w.slow = 6; x.w.hole = (x.w.now, x.t + back * 1000); x.w.advance(x.t + back * 1000); x.go(back + 200); assert not x.entries(), ("asleep", key, back, x.lines[-3:]); y = x; x.end()
        for back in (600, 1500): x = World(key); x.w.slow = 10; x.w.lazy = True; x.w.no_ipc = lambda now: x.t - 20000 < now < x.t + back * 1000; x.go(back + 200); assert not x.entries(), ("lazy", key, back, x.lines[-3:]); y = x; (key, back) != ("bitcoin_5", 1500) and x.end()          # MT5 begins to load only when it is asked
        z = World(key, at=-6000); z.w.slow = 10; z.w.lazy = True; z.w.no_ipc = lambda now: z.t - 5400000 < now < z.t + 60000; z.go(200); assert len(z.entries()) == 1, ("asked too late", key, z.lines[-3:]); z.end()          # back in time: it asks at once, so the bars are complete when it decides
        for gone, back, many in ((20, 600, 0), (20, 1500, 0), (5400, 30, 1)):          # the look right after the connection takes 25 seconds, because the broker is slow: too late is too late, and in time it still waits for the bars
            z = World(key, at=-6000 if many else -300); z.w.slow = 10; z.w.lazy = True; z.w.no_ipc = lambda now: z.t - gone * 1000 < now < z.t + back * 1000; after, busy = z.bot.look_after, [0.0]
            def look_after(own, ticks):
                if z.bot.since != busy[0]: busy[0] = z.bot.since; z.bot.clock.sleep(25)
                return after(own, ticks)
            z.bot.look_after = look_after; z.go(back + 200); assert len(z.entries()) == many, ("slow look", key, back, z.lines[-3:]); z.end()
        for back in (600, 1500):                                                # MT5 is back at once, but its price stands still for another 25 seconds, and the bars take even longer
            z = World(key, at=-120); m = next(iter(z.w.m.values())); a, b = z.t - 20000, z.t + back * 1000; m.known = np.where((m.t > a) & (m.t < b + 25000), b + 25000, m.t); z.w.slow = 40; z.w.no_ipc = lambda now: a < now < b; z.go(back + 200); assert not z.entries(), ("the price stands still", key, back, z.lines[-3:]); z.end()
        z = World(key); z.w.closed = lambda now, s: now < z.t + 45000; z.go(30); assert not z.opened() and z.bot.waiting; z.w.terminal["connected"] = False; z.go(40); z.w.terminal["connected"] = True; z.go(120); assert len(z.opened()) == 1 and z.opened()[0].time_msc >= z.t + 60000, ("waiting", key, z.lines[-3:]); z.end()          # a signal that was waiting when the connection broke
        for back in (600, 1530): z = World(key); z.w.slow = 50; z.w.no_ipc = lambda now: z.t - 20000 < now < z.t + back * 1000; z.go(back + 200); assert not z.entries(), ("very slow", key, back, z.lines[-3:]); z.end()
    return y


def filling_types():
    """the broker takes another filling type than it announces: opening and closing both find the right one"""
    for announced, takes in ((2, 0), (2, 2), (1, 1), (0, 0)):
        for no in range(4):
            x = World("bitcoin_30min", no, spec=dict(filling_mode=announced)); x.w.takes = takes; x.go(60); assert len(x.opened()) == 1, (announced, takes, x.lines[-2:]); d = x.t // 86400000 * 86400000; close = d + 21 * 3600000 + (86400000 if x.w.now >= d + 21 * 3600000 else 0); x.start(); x.go((close - x.t) / 1000 + 90, step=5)
            if x.deals_out(3): break
            x.end()
        assert x.deals_out(3) and not x.w.open, (announced, takes); y = x; (announced, takes) != (0, 0) and x.end()
    return y


def broken_off():
    """the connection breaks with the order on its way; half of it is filled; it is taken but no trade comes: one order, and true words"""
    for how in ("cut", "cut but done"):
        x = World(); x.w.answer = {1: how}; x.go(300); assert len(x.entries()) == 1 and len(x.opened()) == (how != "cut") and x.said("Connected again") and len(x.bot.mem.d["open"]) == len(x.opened()), (how, x.lines[-4:]); x.end()
    x = World(); x.w.answer = {1: 10008}; x.go(300); assert len(x.entries()) == 1 and x.said("the trade is not there yet"); x.end()
    x = World(); x.w.answer = {1: "half"}; x.go(300); assert len(x.entries()) == 1 and x.said(f"Only {x.opened()[0].volume:g} lots were filled"), x.lines[-2:]; return x


def hidden_market():
    """somebody hides the market in MT5's Market Watch: the program puts it back and trades"""
    x = World(); x.go(-200); x.w.m["BTCUSD-ECNc"].selected = False; x.go(60); assert len(x.opened()) == 1 and x.said("was hidden in the Market Watch"); return x


def dropped_is_dropped():
    """a signal that was dropped is not traded after a restart either"""
    x = World(); m = x.w.m["BTCUSD-ECNc"]; wide = m.sp; m.sp = np.full(len(wide), 3100, np.int32); x.go(10); assert x.said("the spread is 31.00"); m.sp = wide; x.start().go(110); assert not x.entries(); return x


def notes():
    """the notes are damaged: said, and on with new ones; they are locked for a moment: read a little later; locked for good: the program does not start with empty ones"""
    x = World(); x.go(-250); name = next(q for q in os.listdir(x.folder) if q.startswith("memory")); open(f"{x.folder}/{name}", "w").write("{broken"); x.start().go(60); assert len(x.opened()) == 1 and x.said("My notes were damaged"); real, wait, n = open, L.time.sleep, [0]; level = x.bot.mem.d["level"] = 0.9; x.bot.mem.save()
    def locked(path, *a, **k):
        if "memory" in str(path) and not a: n[0] += 1
        if "memory" in str(path) and not a and n[0] <= n_max[0]: raise PermissionError("locked")
        return real(path, *a, **k)
    L.open = locked; L.time.sleep = lambda s: None; n_max = [5]
    try: x.start().go(70); assert x.bot.mem.d["level"] == level; n[0] = 0; n_max[0] = 10**6; assert "another program holds" in str(try_(lambda: x.start().go(80)))
    finally: del L.open; L.time.sleep = wait
    return x


def terminals():
    """no MT5 open: wait; two open: ask which; the named one is used; one that is opened later does not matter"""
    x = World(); x.terminals = []; x.go(-60); assert x.said("WAITING", "MT5 is not open"); x.terminals = [("C:\\MT5\\terminal64.exe", False)]; x.go(60); assert len(x.opened()) == 1; x.end()
    x = World(); x.terminals = [("C:\\A\\terminal64.exe", False), ("C:\\B\\terminal64.exe", True)]; e = try_(lambda: x.go(60)); assert "mt5_path = C:\\B\\terminal64.exe" in str(e); x.text += "\nmt5_path = c:\\b\\terminal64.exe" if os.name == "nt" else "\nmt5_path = C:\\B\\terminal64.exe"; x.start().go(60); assert len(x.opened()) == 1; x.end()
    x = World(); x.go(-250); own, other = x.terminals[0], ("C:\\A\\terminal64.exe", False); x.terminals = [other, own]; x.w.terminal.update(connected=False); x.go(-200); x.w.terminal.update(connected=True); x.go(60); assert len(x.opened()) == 1 and x.said("no connection to the broker") and x.said("Connected again")
    x.terminals = [other]; x.w.terminal.update(connected=False); x.go(80); x.w.terminal.update(connected=True); x.go(100); assert x.said("WAITING", "MT5 is not open"); x.terminals = [other, own]; x.go(120); assert x.lines[-1].startswith("Connected again"); return x


def switched_off():
    """a strategy that is switched off opens nothing, but its open trade is still looked after"""
    x = World().go(60); p = next(iter(x.w.open.values())); p["sl"] = 0.0; x.text = x.text.replace("bitcoin_5 = trade", "bitcoin_5 = no").replace("bitcoin_1 = no", "bitcoin_1 = trade"); x.start().go(100); assert p["sl"] > 0 and len(x.entries()) == 1; p["sl"] = 0.0
    x.text = x.text.replace("= trade", "= no"); x.start().go(8000, step=5); assert p["sl"] > 0 and len(x.entries()) == 1 and x.said("none, I only look after open trades"); assert L.check(x.start("check").bot) == 0 and x.said("nothing new is opened"); return x


def markets():
    """the broker's names: one of several is taken when it is the only one in the Market Watch, else the user is asked; a wrong price is noticed"""
    x = World(); m = x.w.m["BTCUSD-ECNc"]; b = copy.copy(m); b.name = "BTCUSD.x"; x.w.m["BTCUSD.x"] = b; m.selected = True; x.go(60); assert x.opened()[0].symbol == "BTCUSD-ECNc"; x.end()
    x = World(); m = x.w.m["BTCUSD-ECNc"]; b = copy.copy(m); b.name = "BTCUSD.x"; x.w.m["BTCUSD.x"] = b; e = try_(lambda: x.go(60)); assert "more than one Bitcoin market" in str(e); x.text += "\nbitcoin_symbol = BTCUSD.x"; x.start().go(60); assert x.opened()[0].symbol == "BTCUSD.x"; x.end()
    for none in (False, True): x = World("gold_1", kinds=["BTC"]); x.w.none_when_empty = none; assert "Your broker shows no gold market" in str(try_(lambda: x.go(60))), x.lines; x.end()
    x = World(); x.text += "\nbitcoin_symbol = nothing"; x.start(); assert "does not know" in str(try_(lambda: x.go(60))); x.end(); x = World(); m = x.w.m["BTCUSD-ECNc"]; x.w.m = {"BTCUSD-ECNc": m}; m.o = m.h = m.l = m.c = (m.c // 100).astype(np.int32); x.start(); assert "does not look like Bitcoin" in str(try_(lambda: x.go(60))); return x


def all_together():
    """both markets, all strategies on one account for ten days: every trade has its stop, no strategy trades twice at a time"""
    x = World("gold_1", kinds=["BTC", "XAU"], only=False).go(10 * 86400, step=30); assert len(x.opened()) > 4 and len({d.symbol for d in x.opened()}) == 2; return x


def check_and_results():
    """check finds what is wrong and what is right, sends nothing and tells no account number; results adds up to the broker's figures"""
    for change, word, bad in ((None, "4_TRADE:  READY.", False), (lambda x: x.w.terminal.update(trade_allowed=False), "4_TRADE:  NOT READY: Algo Trading.", True)):
        x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False); change and change(x); n = L.check(x.start("check").bot); assert bool(n) == bad and x.lines[-1] == word and "3_SHADOW: READY." in x.lines and not x.w.sent, x.lines; x.end() if bad is False else None
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False, balance=9000.0); assert L.check(x.start("check").bot) == 0 and x.said("The account is too small for Gold") and x.said("Do not raise risk_percent"), x.lines; x.end()
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False, balance=50.0); assert L.check(x.start("check").bot) and x.said("4_TRADE:  NOT READY: the account is too small for every strategy") and "3_SHADOW: READY." in x.lines; x.end()
    x = World("bitcoin_3", balance=0.0); assert L.check(x.start("check").bot) and x.said("NOT POSSIBLE", "there is no money on it. This needs", "USC") and x.said("4_TRADE:  NOT READY: the account is too small for every strategy") and "3_SHADOW: READY." in x.lines, x.lines; x.end()          # before the first deposit
    x = World("bitcoin_3").start("check"); x.bot.size = lambda *a: None; assert L.check(x.bot) and x.said("NOT POSSIBLE: MT5 did not answer") and x.said("3_SHADOW: NOT READY: Bitcoin 3") and x.said("4_TRADE:  NOT READY: Bitcoin 3"), x.lines; x.end()
    x = World("bitcoin_3"); m = x.w.m["BTCUSD-ECNc"]; m.bars = {c: b[(b["time"] // 86400 + 4) % 7 % 6 != 0] for c, b in m.bars.items()}; m.rates = lambda chart, now, count, m=m: m.bars[chart][m.bars[chart]["time"] <= now // 1000][-count:]; assert L.check(x.start("check").bot) == 0 and x.said("NOTE", "NO prices on weekends") and not any(q.startswith("ok") and "NO prices" in q for q in x.lines), x.lines; x.end()
    for chart, have, bad, word in ((L.D1, 400, 0, "too few for Bitcoin 1, the others trade"), (L.D1, 0, 1, "only 0 daily bars"), (L.H1, 2000, 0, "enough to trade, 3060 would be better"), (L.H1, 500, 1, "only 500 1-hour bars")):          # a short history of prices
        x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False)
        for m in x.w.m.values(): m.rates = lambda c, now, count, real=m.rates: real(c, now, min(count, have + 1) if c == chart else count)
        assert bool(L.check(x.start("check").bot)) == bad and x.said(word) and x.said("NOT READY: " if bad else "READY.") and not any(q.startswith("ok") and "bars of history" in q for q in x.lines), x.lines; x.end()
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False).go(8 * 86400, step=60); f = io.StringIO()
    with contextlib.redirect_stdout(f): L.results(x.start("results").bot)
    for first in (lambda all: (), lambda all: all[:len(all) // 2]):                # the first answer is empty, or only a part
        g, real, n = io.StringIO(), x.w.history_deals_get, [0]
        def late(*a, **k): n[0] += 1; r = real(*a, **k); return first(r) if n[0] < 2 else r
        x.w.history_deals_get = late
        with contextlib.redirect_stdout(g): L.results(x.start("results").bot)
        x.w.history_deals_get = real; assert g.getvalue() == f.getvalue(), g.getvalue()
    g = io.StringIO(); x.w.history_deals_get = lambda *a, **k: real(*a, **k)[1:]          # the oldest line never comes: said
    with contextlib.redirect_stdout(g): L.results(x.start("results").bot)
    assert "NOTE: MT5 does not show the whole history" in g.getvalue() and "NOTE" not in f.getvalue()
    x.w.history_deals_get = lambda *a, **k: ()
    try: L.results(x.start("results").bot); assert False
    except L.NotReady as e: assert "no history" in str(e)
    x.w.history_deals_get = real
    total = float(f.getvalue().strip().splitlines()[-1].split()[-1].replace(",", "")); over = [v for v in x.w.by_position.values() if len(v) > 1]; assert len(over) > 3 and abs(total - sum(d.profit + d.commission + d.swap for v in over for d in v)) < 0.02, (total, len(over)); return x


# ------------------------------------------------------------------------------------------------ shadow mode
def first_end(x, q, changes):
    """How a paper trade must end, worked out by the broker of the stand-in: the first price after each change of the stop that reaches the stop or the target. changes: (ms, stop, target)."""
    m = x.w.m[q["symbol"]]
    for n, (at, stop, target) in enumerate(changes):
        upto = changes[n + 1][0] if n + 1 < len(changes) else x.w.now
        i, j = int(np.searchsorted(m.t, at, side="right")), int(np.searchsorted(m.t, upto, side="right")); k, price, reason = F.first_hit(m.o, m.h, m.l, m.c, m.sp, i, j, q["side"], round(stop * 100), round(target * 100))
        if k >= 0: return int(m.t[k]), price / 100, {4: "stop", 5: "target"}[reason]


def shadow(*a, **k): x = World(*a, **k); return x.start("shadow")


def shadow_like_trade():
    """ten days with all strategies on both markets: the shadow trades are the trades of 4_TRADE, one by one, and no order goes out"""
    a = World("gold_1", kinds=["BTC", "XAU"], only=False).go(10 * 86400, step=30); b = shadow("gold_1", kinds=["BTC", "XAU"], only=False); b.go(10 * 86400, step=30)
    real = [(d.magic, d.time_msc, d.price, next(o.sl for o in a.w.orders if o.position_id == d.position_id), *[(e.time_msc, e.price, e.reason) for e in a.w.by_position[d.position_id][1:]]) for d in a.opened()]
    mine = [(q["magic"], q["opened"], q["entry"], q["first"], *([(q["closed"], q["exit"], L.HOW[q["how"]])] if q["closed"] else [])) for q in b.book()]
    assert real == mine and len(mine) > 4 and any(len(q) > 4 for q in mine), (real, mine); assert not b.w.sent and not b.w.open and len(b.w.deals) == 1 and [q for q in a.lines if "BUY" in q or "SELL" in q or "closed" in q] and b.said("So far"); a.end()
    x = b; f = io.StringIO()
    with contextlib.redirect_stdout(f): L.results(x.start("results").bot)
    assert "MIRADOR" in f.getvalue() and "Nothing was really traded" in f.getvalue(); return x


def shadow_never_sends():
    """in the process of shadow mode MT5's functions for orders are blocked, also for whoever calls them directly; what shadow mode does not know, it does not pass on"""
    x = shadow().go(60); assert len(x.book()) == 1 and not x.w.sent and not x.w.open
    for name in ("order_send", "order_check"):
        try: getattr(x.process, name)(dict(action=1)); assert False, name
        except RuntimeError as e: assert "sends no orders" in str(e)
    for name in ("login", "market_book_add", "order_check", "orders_get"):
        try: getattr(x.paper, name); assert False, name
        except AttributeError: pass
    assert x.said("SHADOW MODE: it sends no orders") and x.said("Account: play money, 10,000,000.00 USC"); return x


def shadow_accounts():
    """any account will do: a real one without a number in settings.txt, netting, contest, the investor password, Algo Trading off, no money at all; after a change of the account it waits"""
    for change in (dict(), dict(trade_mode=1), dict(margin_mode=0), dict(currency="USD", balance=0.0), dict(currency="JPY"), "investor", "button", "python"):
        x = World(**(change if type(change) is dict else {})); x.text = x.text.replace("trading = yes\nrisk_percent = 0.5\nreal_cent_account = 12345678", ""); x.start("shadow")
        if change == "investor": x.w.account.update(trade_allowed=False, trade_expert=False)
        if change in ("button", "python"): x.w.terminal.update(trade_allowed=change == "python", tradeapi_disabled=change == "python")
        x.go(60); assert len(x.book()) == 1 and not x.w.sent and not x.said("CANNOT TRADE") and x.paper.book.d["start"] == L.PLAY * (1 if x.w.currency == "USD" else 100), (change, x.lines); q = x.book()[0]
        assert x.w.currency == "JPY" or abs(q["money"] - x.paper.book.d["start"] * 0.005) <= x.paper.book.d["start"] * 0.0001, q; x.end()
    x = shadow().go(60); x.w.login = 5555; x.go(200); assert x.said("WAITING", "another account") and len(x.book()) == 1; x.w.login = 12345678; x.go(300); assert x.said("Connected again"); q = x.book()[0]; assert q["closed"] is None or q["how"]
    x.w.login = 5555; x.start("shadow").go(400); assert x.paper.book.d["file"] == 2 and not x.book() and sorted(q for q in os.listdir(x.folder) if q.startswith("shadow_") and not q.endswith(".json")) == ["shadow_summary.txt", "shadow_summary_2.txt", "shadow_trades.csv", "shadow_trades_2.csv"]          # another account has a notebook and lists of its own
    f = io.StringIO()
    with contextlib.redirect_stdout(f): L.results(x.start("results").bot)
    assert f.getvalue().count("SHADOW MODE") == 2; return x


def open_trade(x):
    """Lets the program make its trade, and keeps a list of the changes of its stop."""
    x.go(60); q = x.book()[0]; x.changes = [(q["opened"], q["stop"], q["target"])]; watch(x); return q


def watch(x):
    real = x.paper.order_send
    def order_send(r):
        q = real(r)
        if r["action"] == 6 and q.retcode == 10009: p = next(p for p in x.book() if p["no"] == r["position"]); x.changes.append((p["seen"], p["stop"], p["target"]))
        return q
    x.paper.order_send = order_send


def off_until(x, q, hours, least=600):
    """How this trade would end if the program were off from now on: (ms, price, how). None when that takes less than so many seconds or more than so many hours."""
    x.w.now, now = x.w.now + int(hours * 3600000), x.w.now; end = first_end(x, q, [(q["seen"], q["stop"], q["target"])]); x.w.now = now
    return end if end and end[0] > now + least * 1000 else None


def until_closed(x, step=20):
    q = x.book()[0]
    while q["closed"] is None: x.go((x.w.now - x.t) / 1000 + 7200, step=step)
    assert (q["closed"], q["exit"], q["how"]) == first_end(x, q, x.changes) or q["how"] == "program", (q, x.changes[-2:]); return q["closed"], q["exit"], q["how"]


def off(hours, least=600, how=None):
    """A test with an open trade that would end within so many hours if the program were off."""
    for key in ("bitcoin_3", "bitcoin_1", "gold_1", "bitcoin_4", "gold_3", "gold_4", "bitcoin_5"):
        for no in range(sum(q[1] == key for q in T_signals(key))):
            x = shadow(key, no); q = open_trade(x); end = off_until(x, q, hours, least)
            if end and how in (None, end[2]): return x, q, end
            x.end()


def hand(x):
    """From here on the test itself calls the broker on paper."""
    x.paper.clock = x.bot.clock = x.w.clock; return x.paper


def shadow_while_off():
    """the program was off, or the PC asleep, when a stop or a target was reached: closed at the time and the price at which the broker would have done it, also from the minutes alone; the summary names the time"""
    done = {}
    for key in ("bitcoin_5", "bitcoin_1", "bitcoin_4", "gold_1", "gold_3"):
        for no in range(4):
            for ticks in (0, "none", "empty"):
                for asleep in (False, True):
                    if done.get((ticks, asleep, "stop")) and done.get((ticks, asleep, "target")) or no >= sum(q[1] == key for q in T_signals(key)): continue
                    x = shadow(key, no); q = open_trade(x)
                    for target in (False, True):                                 # a target is 20 times as far away as the stop: here one that is reached before the stop
                        if done.get((ticks, asleep, "target" if target else "stop")) or q["closed"]: continue
                        far = q["stop"], q["target"]
                        if target: price = x.w.m[q["symbol"]].quote(x.w.now)[1]; q["target"] = round(price + 0.5 * q["side"] * abs(q["entry"] - q["first"]), 2)
                        end = off_until(x, q, 40)
                        if not end or end[2] != ("target" if target else "stop") or (end[0] - x.t) / 1000 > 20 * 86400: q["target"] = far[1]; continue
                        x.paper.save(); x.w.ticks = ticks; gap = x.w.now
                        if not asleep: x.w.now = end[0] + 700000; x.w.linked = False; x.start("shadow")
                        else: x.w.advance(end[0] + 700000)
                        x.go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]; done[ticks, asleep, end[2]] = 1; minute = end[0] // 60000 * 60000
                        if ticks == 0: assert (q["closed"], q["exit"], q["how"]) == end, (q, end)
                        else: worst = x.w.m[q["symbol"]].bars[1]; b = worst[worst["time"] * 1000 == minute][0]; edge = b["open"] + (b["spread"] * 0.01 if q["side"] < 0 else 0); assert q["closed"] == minute and q["how"] == end[2] and q["exit"] == (min(edge, q["stop"], key=lambda v: v * q["side"]) if end[2] == "stop" else q["target"]), (q, end, b)
                        assert x.said("trade closed", "at the stop" if end[2] == "stop" else "at the target") and x.paper.book.d["off"] and abs(x.paper.book.d["off"][0][0] - (gap / 1000 - 7200)) < 130 and "At these times" in open(f"{x.folder}/shadow_summary.txt").read(), x.paper.book.d["off"]; break
                    x.end()
    assert len(done) == 12, done


def T_signals(key): base("XAU" if key.startswith("gold") else "BTC"); return KEEP["XAU" if key.startswith("gold") else "BTC", "signals"]


def jump(x, name, at, by):
    """From this midnight (ms) on, every price of a market is so much higher."""
    m = x.w.m[name]; assert at % 86400000 == 0; c = m.c.copy(); c[m.t >= at] += int(round(by * 100)); m.o = m.h = m.l = m.c = c; bars = {}
    for chart, b in m.bars.items():
        b = bars[chart] = b.copy(); late = b["time"] * 1000 >= at
        for f in ("open", "high", "low", "close"): b[f][late] += by
    m.bars = bars


def shadow_gap():
    """the program is off when the price jumps over a stop: closed at the first price after the jump, not at the stop; from the single prices and from the minutes the same"""
    seen = set()
    for key, no in (("bitcoin_1", 0), ("bitcoin_1", 1), ("bitcoin_3", 0), ("bitcoin_3", 1), ("gold_1", 0), ("gold_4", 0), ("gold_4", 1), ("gold_3", 0)):
        x = shadow(key, no); q = open_trade(x); side = q["side"]; night = (x.w.now // 86400000 + 1) * 86400000; end = off_until(x, q, (night - x.w.now) / 3600000, 0); x.end()
        if side in seen or end: continue
        for ticks in (0, "none"):
            x = shadow(key, no); q = open_trade(x); jump(x, q["symbol"], night, -side * 3 * abs(q["entry"] - q["first"])); x.w.ticks = ticks; x.w.advance(night + 3600000); x.w.linked = False; x.start("shadow").go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]
            m = x.w.m[q["symbol"]]; n = int(np.searchsorted(m.t, night)); price = (m.o[n] + (m.sp[n] if side < 0 else 0)) / 100; assert (q["closed"], q["exit"], q["how"]) == (night, price, "stop") and L.result_R(q) < -1.5, (q, price); seen.add(side); x.end()
    assert seen == {1, -1}, seen


def shadow_market_away():
    """MT5 knows nothing of one market for a while, and when it is back, its prices of that time are missing at first: a stop that was reached meanwhile is found all the same, at the right moment and price"""
    for slow in (0, 15):
        x, q, end = off(6, 900, "stop"); x.w.slow = slow; x.w.lazy = True; x.w.gone.add(q["symbol"]); x.go((end[0] - x.t) / 1000 + 300, step=5); assert q["closed"] is None and x.said("MT5 shows no price of"); x.w.gone.clear(); x.go((end[0] - x.t) / 1000 + 400)
        assert (q["closed"], q["exit"], q["how"]) == end and x.said("is back"), (q, end); x.end()


def shadow_still_open():
    """off for a while and nothing was reached: the trade goes on. When MT5 cannot show the time in between, it waits ten minutes for it, says so and goes on from the present price"""
    x, q, end = off(100, 7200); x.w.advance(end[0] - 1200000); x.w.linked = False; x.start("shadow"); watch(x); x.go((x.w.now - x.t) / 1000 + 60); q = x.book()[0]; assert q["closed"] is None and not x.said("does not show the prices")
    x.changes.append((q["seen"], q["stop"], q["target"])); until_closed(x); x.end()
    x = shadow("bitcoin_3"); q = open_trade(x); at = x.w.now; real = {m.name: m.rates for m in x.w.m.values()}; x.w.advance(at + 3600000); m = x.w.m[q["symbol"]]; back = x.w.now
    m.rates = lambda chart, now, count, m=m: real[m.name](chart, now, count) if chart != L.M1 else real[m.name](chart, now, count)[-30:]          # the minutes of half an hour are missing for good
    x.w.linked = False; x.start("shadow").go((back - x.t) / 1000 + 300); assert x.book()[0]["seen"] <= at + 1000 and not x.said("does not show the prices"); x.go((back - x.t) / 1000 + 700); assert x.said("Bitcoin 3: MT5 does not show the prices of the time when I was away") and x.book()[0]["seen"] > at; return x


def shadow_market_closed():
    """the price stands still when the signal comes: a broker would refuse the order, so there is no shadow trade until the price moves again, and none after two minutes"""
    for still, n in ((40, 1), (600, 0)):
        x = World(at=-900)
        for m in x.w.m.values(): m.known = np.where((m.known > x.t - 300000) & (m.known < x.t + still * 1000), x.t + still * 1000, m.known); m.t = np.where((m.t > x.t - 300000) & (m.t < x.t) , x.t - 300000, m.t)          # the last price before the break is five minutes old
        x.start("shadow").go(900); assert len(x.book()) == n and not x.w.sent, (still, x.lines[-4:])
        if n: assert x.book()[0]["opened"] >= x.t + still * 1000
        else: assert x.said("not traded"), x.lines
        x.end()
    x = shadow(); q = open_trade(x); m = x.w.m[q["symbol"]]; stop = q["stop"]; hand(x); m.known = np.where(m.known > x.w.now, np.maximum(m.known, x.w.now + 7200000), m.known); order = dict(action=6, symbol=q["symbol"], position=q["no"], sl=round(stop + q["side"] * 1.0, 2), tp=q["target"], magic=q["magic"])
    x.paper.positions_get(); x.w.advance(x.w.now + 30000); assert x.paper.order_send(order).retcode == 10009 and q["stop"] == order["sl"]; x.w.advance(x.w.now + 40000); r = x.paper.order_send(dict(order, sl=round(stop + q["side"] * 2.0, 2))); assert r.retcode == L.CLOSED and q["stop"] == order["sl"], r          # the last price is half a minute old: still open; more than a minute: closed
    x.paper.price.clear(); assert x.paper.moving(q["symbol"]) is None          # after a new connection the first price can be an old one: nobody knows yet whether the market is open
    until_closed(x); return x


def shadow_no_list():
    """MT5 gives no list of single prices, or an empty one: said once, and the price is looked at twice a second instead; the stop is still found"""
    for ticks in ("none", "empty"):
        x, q, end = off(6, 0, "stop"); x.w.ticks = ticks
        while q["closed"] is None and x.w.now < end[0] + 3600000: x.go((x.w.now - x.t) / 1000 + 600)
        right = first_end(x, q, x.changes); assert q["closed"] and q["how"] == right[2] == "stop" and abs(q["closed"] - right[0]) <= 5000 and (q["exit"] - q["stop"]) * q["side"] <= 0 and sum("no list of single prices" in v for v in x.lines) == 1, (q, right); x.end() if ticks == "none" else None
    return x


def shadow_beside_trade():
    """3_SHADOW and 4_TRADE run at the same time in one folder on one account: each makes its trades, neither touches the other's, and each has its own notes and log"""
    x = World("bitcoin_3", only=False); y = World("bitcoin_3", only=False); shutil.rmtree(y.folder); y.w, y.folder = x.w, x.folder; y.start("shadow")
    while x.w.now < x.t + 9000000:
        for z in (x, y):
            try: z.bot.look()
            except (L.NotReady, L.Stop) as e: z.say(f"WAITING: {e}"); z.bot.unlink(); assert "no connection" in str(e), e
        x.w.clock.sleep(0.5 if abs(x.w.now - x.t) % 1800000 < 200000 else 5); x.rules(); keys = [q["key"] for q in y.paper.running()]; assert len(keys) == len(set(keys))
    assert len(x.opened()) == len(y.book()) > 0 and {d.magic for d in x.opened()} == {q["magic"] for q in y.book()} and all(r["magic"] == p["magic"] for _, r in x.w.sent if "position" in r for p in [next(d._asdict() for d in x.opened() if d.position_id == r["position"])])
    names = sorted(q for q in os.listdir(x.folder) if q.endswith(".json")); assert len(names) == 3 and sum(q.startswith("memory_shadow_") for q in names) == 1 and sum(q.startswith("shadow_") for q in names) == 1, names; y.paper.save(); return x


def shadow_nights():
    """what a night costs, in each of the ways in which MT5 can state it; five nights a week with one that counts three, or seven when the market trades on weekends"""
    x = shadow().go(60); q = x.book()[0]; p, i = x.paper, x.w.symbol_info(q["symbol"]); price = 90000.0; up = q["side"]; rate = -12.0; one = i.trade_contract_size; worth = lambda move: round(move * one * q["lots"] * 100, 2)
    for mode, currency, right in ((0, "USD", 0.0), (1, "USD", worth(rate * 0.01)), (2, "USD", worth(rate / one * price)), (3, "USD", worth(rate / one)), (3, "BTC", worth(rate / one * price)), (4, "USD", rate * q["lots"]), (5, "USD", worth(price * rate / 36000)), (6, "USD", worth(q["entry"] * rate / 36000)), (7, "USD", worth(rate * 0.01)), (8, "USD", worth(rate * 0.01)), (9, "USD", worth(rate / one)), (12, "USD", 0.0)):
        got = p.night(q, i._replace(swap_mode=mode, currency_margin=currency, currency_base="BTC", swap_long=rate if up > 0 else 5.0, swap_short=rate if up < 0 else 5.0), price); assert abs(got - right) < 0.02, (mode, currency, got, right)
    assert x.said("in a way that I do not know (12)"); assert all(abs(p.night(q, i._replace(swap_mode=n, currency_margin="USD", currency_base="USD", swap_long=rate, swap_short=rate), price) - worth(rate / one)) < 0.02 for n in (2, 3)); x.end()          # base currency USD: the amount is money already
    gold = base("XAU").bars[16385]; hours_ = lambda ahead: np.array([(t,) for t in gold["time"][:400] + ahead * 3600 - 7200 if (lambda g: g.tm_wday < 5 and not (g.tm_wday == 4 and g.tm_hour > 23))(time.gmtime(int(t - ahead * 3600 + 7200)))], dtype=[("time", "<i8")]); assert not any(L.has_weekends(hours_(n)) for n in (0, 2, 3, 8, 10)) and L.has_weekends(gold[:400])
    for weekend, start, nights in ((True, "2026-01-08", 7), (False, "2026-01-08", 7), (False, "2026-01-07", 3), (False, "2026-01-10", 0), (True, "2026-01-10", 1), (False, "2026-01-09", 1)):          # Thursday to Thursday; the night after Wednesday; the one after Saturday; the one after Friday
        x = shadow().go(60); q = x.book()[0]; day = pd.Timestamp(start).value // 86400000000000; x.paper.weekends[q["symbol"]] = weekend; q.update(day=day, overnight=0.0, nights=0); x.w.m[q["symbol"]].spec.update(yearly=0.2)
        assert x.paper.nights(q, (day + (7 if start.endswith("08") else 1)) * 86400000 + 5, 90000.0) and q["nights"] == nights, (weekend, start, q["nights"], nights); cost = -q["entry"] * 0.2 / 365 * q["lots"] * one * 100; assert abs(q["overnight"] - nights * cost) < 0.05 * 7, (q["overnight"], nights * cost); x.end()
    x = shadow("bitcoin_3"); q = open_trade(x); day = q["day"]; x.w.m[q["symbol"]].spec.update(yearly=0.2)
    until_closed(x)
    assert q["nights"] == q["closed"] // 86400000 - day and (not q["nights"] or q["overnight"] < 0), q; return x


def shadow_list_adds_up():
    """the list, the summary, the lines in the window and the account on paper tell the same; the list can be read by Excel; a file that Excel holds is written later"""
    x = shadow("gold_1", kinds=["BTC", "XAU"], only=False); x.go(-100); os.remove(f"{x.folder}/shadow_trades.csv"); os.mkdir(f"{x.folder}/shadow_trades.csv"); x.go(6 * 86400, step=60); assert sum("I cannot write shadow_trades.csv" in q for q in x.lines) == 1; os.rmdir(f"{x.folder}/shadow_trades.csv"); x.go(8 * 86400, step=60); d = x.paper.book.d; x.paper.save()
    r = pd.read_csv(f"{x.folder}/shadow_trades.csv"); over = [q for q in d["trades"] if q["closed"]]; assert len(r) == len(d["trades"]) and list(r.how[r.how != "still open"]) == [q["how"] for q in d["trades"] if q["closed"]] and len(over) > 3
    total = sum(q["profit"] + q["overnight"] for q in over); R_ = sum((q["profit"] + q["overnight"]) / q["money"] for q in over); assert abs(r.result.sum() - total) < 0.02 and abs(r.result_R.sum() - R_) < 0.001 * len(over); a = x.paper.account_info(); assert abs(a.balance - d["start"] - total) < 0.01 and a.margin_free == a.equity
    text = open(f"{x.folder}/shadow_summary.txt").read(); line = next(q for q in text.splitlines() if q.startswith("All together")).split()[2:]; assert int(line[1]) == len(over) and int(line[2]) == sum(q["profit"] + q["overnight"] > 0 for q in over) and abs(float(line[3][:-1]) - R_) < 0.006 and f"In play money: {total:+,.2f} USC" in text and int(line[4]) == len(d["trades"]) - len(over), line
    won, lost = sum(v for v in ((q["profit"] + q["overnight"]) / q["money"] for q in over) if v > 0), -sum(v for v in ((q["profit"] + q["overnight"]) / q["money"] for q in over) if v < 0); last = [q for q in x.lines if q.startswith("So far")][-1]; assert f"{len(over)} closed" in last and f"{R_:+.2f}R" in last and (not lost or f"{won / lost:.2f} won for every 1.00 lost" in last and line[0] == f"{won / lost:.2f}"), last
    assert set(r.mt5_clock) == {"UTC+2"} and set(r.currency) == {"USC"} and x.said("Result") and all(q in text for q in ("Stand-in", "Risk per trade 0.5%", "Not in them: the broker's commission")); raw = open(f"{x.folder}/shadow_trades.csv", "rb").read(); assert raw.count(b"\r\n") == len(r) + 1; return x


def shadow_notes():
    """a damaged list of shadow trades is kept and a new one begun; without the program's other notes an open trade is still looked after; a copy of the files in a new folder goes on"""
    x = shadow("bitcoin_3").go(60); path = x.paper.book.path; no = x.book()[0]["no"]
    for q in os.listdir(x.folder):
        if q.startswith("memory_"): os.remove(f"{x.folder}/{q}")
    x.start("shadow").go(200); assert len(x.bot.mem.d["open"]) == 1 and x.book()[0]["no"] == no and len(x.book()) == 1; new = tempfile.mkdtemp(); [shutil.copy(f"{x.folder}/{q}", new) for q in os.listdir(x.folder) if q.startswith(("shadow_", "memory_shadow_"))]; old, x.folder = x.folder, new; shutil.rmtree(old)
    x.start("shadow").go(300); assert x.book()[0]["no"] == no and x.paper.book.d["file"] == 1; path = x.paper.book.path; open(path, "w").write("{broken"); x.start("shadow").go(400); assert os.path.exists(path + ".broken") and x.said("My list of shadow trades was damaged") and not x.book() and x.paper.book.d["file"] == 2 and "bitcoin_3" in open(f"{x.folder}/shadow_trades.csv").read()
    assert x.said("the trade is gone") or x.bot.mem.d["open"]; return x


def shadow_loss_limit():
    """the loss limit belongs to 4_TRADE: its file does not stop shadow mode, and losses on paper write no such file"""
    x = shadow("bitcoin_3", only=False); x.go(-250); open(x.bot.brake_file, "w").write("x"); x.go(60); assert len(x.book()) == 1 and not x.said("loss limit"); os.remove(x.bot.brake_file)
    x.paper.book.d["start"] = 1.0; x.go(7500); assert not os.path.exists(x.bot.brake_file) and not x.said("LOSS LIMIT"); return x


def shadow_hiccups():
    """MT5 answers nothing when a paper trade is closed: closed as soon as it does, at the same price, and its stop is not moved any more; an error with one paper trade does not hold up the other"""
    x = shadow("gold_1"); open_trade(x); end = until_closed(x); assert end[2] == "stop"; x.end(); x = shadow("gold_1"); open_trade(x); real, finish, at = x.w.order_calc_profit, x.paper.finish, []; x.w.order_calc_profit = lambda *a: None if end[0] - 2000 < x.w.now < end[0] + 30000 else real(*a)
    x.paper.finish = lambda *a: at.append((x.w.now, finish(*a))) or at[-1][1]; assert until_closed(x) == end and at[-1][1] and at[-1][0] >= end[0] + 30000 and not at[0][1], (at, end); x.end()
    x = shadow("gold_1"); q = open_trade(x); night = (end[0] // 86400000 + 1) * 86400000; jump(x, q["symbol"], night, q["side"] * 4 * abs(q["entry"] - q["first"])); real = x.w.order_calc_profit; x.w.order_calc_profit = lambda *a: None if end[0] - 2000 < x.w.now < night + 3 * 3600000 else real(*a)
    x.go((night - x.t) / 1000 + 4 * 3600, step=20); assert (q["closed"], q["exit"], q["how"]) == end and x.changes[-1][0] <= end[0] and x.said("moving the stop was refused"), (q, end, x.changes[-2:]); x.end()          # the price came back meanwhile and went far into a profit
    x = shadow("bitcoin_3", only=False).go(60); a = x.book()[0]; b = copy.deepcopy(a); b.update(no=a["no"] + 1, key="bitcoin_1", name="Bitcoin 1", magic=x.by("bitcoin_1")); x.book().append(b); a["day"] = None
    for _ in range(200):
        if b["closed"]: break
        x.go((x.w.now - x.t) / 1000 + 3600, step=20)
    assert b["closed"] and a["closed"] is None and x.said("Bitcoin 3: ERROR", "everything else goes on") and sum("Bitcoin 3: ERROR" in q for q in x.lines) == 1, x.lines[-5:]; a["day"] = b["day"]; return x


World.by = lambda self, key: next(r["inputs"]["MagicNumber"] for r in L.STRATEGIES if r["key"] == key) + L.OWN


def shadow_orders():
    """the broker on paper refuses what a real one would refuse: no stop, a stop on the wrong side or too close, a change of a trade that is over"""
    x = shadow("bitcoin_3", spec=dict(trade_stops_level=500)).go(60); q = x.book()[0]; hand(x); up = q["side"]; _, bid, ask = x.w.m[q["symbol"]].quote(x.w.now); price = bid if up > 0 else ask; new = lambda **k: dict(dict(action=1, symbol=q["symbol"], volume=0.1, type=0, price=ask, sl=ask - 900.0, tp=ask + 900.0, magic=x.by("bitcoin_1")), **k)
    for bad in (dict(sl=0.0), dict(sl=ask + 5.0), dict(sl=bid - 4.0), dict(tp=bid + 4.0), dict(tp=bid - 50.0)): assert x.paper.order_send(new(**bad)).retcode == 10016 and len(x.book()) == 1, bad
    for sl, code in ((q["stop"], L.NO_CHANGE), (price - up * 4.0, 10016), (price + up * 50, 10016), (price - up * 500.0, 10009)): r = x.paper.order_send(dict(action=6, symbol=q["symbol"], position=q["no"], sl=round(sl, 2), tp=q["target"], magic=q["magic"])); assert r.retcode == code, (sl, r)
    r = x.paper.order_send(dict(action=1, symbol=q["symbol"], position=q["no"], volume=q["lots"], type=1 if up > 0 else 0, price=price, magic=q["magic"], comment="Mirador close")); assert r.retcode == 10009 and q["how"] == "program"
    assert x.paper.order_send(dict(action=6, symbol=q["symbol"], position=q["no"], sl=price, tp=0.0, magic=q["magic"])).retcode == 10036; return x


def locked():
    """as it comes, the program is locked to shadow mode: 4_TRADE says so and ends before it touches MT5, the check and the results leave trading out"""
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False); shutil.copy(f"{HERE}/program/settings.txt", f"{x.folder}/settings.txt"); keep = L.HERE, L.open_terminals, L.prepare_window; L.HERE = x.folder; L.prepare_window = lambda: None; f = io.StringIO()
    try:
        with contextlib.redirect_stdout(f): code = L.main(["mirador.py", "trade"], mt5=None)
        assert code == 1 and "4_TRADE is locked" in f.getvalue() and "3_SHADOW" in f.getvalue() and not x.w.linked
        with contextlib.redirect_stdout(io.StringIO()): assert L.main(["mirador.py", "watch"], mt5=x.process) == 2
    finally: L.HERE, L.open_terminals, L.prepare_window = keep
    assert L.read_settings(f"{HERE}/program/settings.txt")["trading"] is False; x.text = open(f"{HERE}/program/settings.txt").read(); x.w.terminal.update(trade_allowed=False)
    assert L.check(x.start("check").bot) == 0 and x.lines[-2:] == ["3_SHADOW: READY.", "4_TRADE:  locked: settings.txt says \"trading = no\". It opens nothing."] and x.said("ok", "Algo Trading", "is off. That is right") and not any(q.startswith(("4_TRADE ", "PROBLEM")) for q in x.lines) and not x.said("usual trade"), x.lines; f = io.StringIO()
    with contextlib.redirect_stdout(f): L.results(x.start("results").bot)
    assert "3_SHADOW: it has not run in this folder yet" in f.getvalue() and "4_TRADE is locked" in f.getvalue(); return x


# ------------------------------------------------------------------------------------------------ the 48 rows of the list
def of(row): return [r["key"] for r in L.STRATEGIES if r["row"] == row]


def wanted_level(s, side, m, minute, i):
    """The level of a level system at this minute, worked out another way than in the program: with pandas, from the bars of the stand-in."""
    r = m.rates(s.chart, minute * 1000 + 100, 3601)[:-1]; mode, n = s.x["TrailMode"], s.x["TrailParam"]; b = pd.DataFrame({k: r[k] for k in ("time", "high", "low", "close")}); edge = b.low if side > 0 else -b.high
    if mode == 5: pc = b.close.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).iloc[-300:]; return float(tr.ewm(alpha=1 / 14, adjust=False).mean().iloc[-1])
    if mode == 6: return side * float(edge.iloc[-n:].min())
    if mode == 7: return float(b.close.iloc[-max(500, 10 * n):].ewm(span=n, adjust=False).mean().iloc[-1])
    if mode == 8: return float(b.close.iloc[-n:].mean())
    if mode == 10: c = b.close.iloc[-20:]; return float(c.mean() - side * (1 + n) * c.std(ddof=0))
    if mode == 9:
        h, l = b.high.values[-1000:], b.low.values[-1000:]; step, top = [(0.02, 0.2), (0.01, 0.1), (0.04, 0.2)][n]; way = 1 if h[1] >= h[0] else -1; ep = h[1] if way > 0 else l[1]; sar = min(l[:2]) if way > 0 else max(h[:2]); af = step
        for k in range(2, 1000):
            far, near = (h[k], l[k]) if way > 0 else (l[k], h[k])
            if (near - sar) * way < 0: way, sar, ep, af = -way, ep, near, step
            elif (far - ep) * way > 0: ep, af = far, min(af + step, top)
            sar += af * (ep - sar); sar = min(sar, l[k], l[k - 1]) if way > 0 else max(sar, h[k], h[k - 1])
        return sar if way == side else None
    if mode == 11: d = m.rates({15: 15, 30: 30, 60: 16385, 240: 16388}[n], minute * 1000 + 100, 50); d = d[d["time"] + n * 60 <= r["time"][-1] + L.SECONDS[s.chart]]; return float(d["low" if side > 0 else "high"][-1])
    if mode == 12:
        e = edge.iloc[-1000:].reset_index(drop=True); before, after = e.shift(1).rolling(n).min(), e[::-1].shift(1).rolling(n).min()[::-1]; k = e[(e < before) & (e < after)]; return None if k.empty else side * float(k.iloc[-1])
    if mode == 13:
        line = b.close.ewm(span=s.x["MACD_Fast"], adjust=False).mean() - b.close.ewm(span=s.x["MACD_Slow"], adjust=False).mean(); b = b.iloc[-3000:]; up = line.iloc[-3000:] >= 0; hump = (up != up.shift()).cumsum(); done = b[(hump < hump.iloc[-1]) & (up == (side < 0))]
        last = done[hump[done.index] == hump[done.index].iloc[-1]]; return float(last.low.min() if side > 0 else last.high.max())


def trailing(modes):
    """the trailing systems on invented prices: every change of the stop, and the end of the trade, as another calculation with pandas has them; the stop never moves back"""
    for mode in modes:
        found = 0
        for key in [r["key"] for r in sorted((r for r in L.STRATEGIES if r["on"] and r["inputs"]["TrailMode"] == mode), key=lambda r: -L.SECONDS[L.Strategy(r).chart])]:          # slow charts first
            for no in range(4):
                if found or len(fast_signals(key)) <= no: continue
                x = World(key, no).go(30); p = next((v for v in x.w.open.values() if v["magic"] == x.magic), None)          # its row can hold several strategies
                if p is None: x.end(); continue
                p = dict(p); s = x.bot.by_magic[p["magic"]]; assert s.x["TrailMode"] == mode; m = x.w.m[p["symbol"]]; side = p["side"]; R = abs(p["price"] - p["sl"]); stop = p["sl"]; first = p["t"] // 60000 * 60; i = int(np.searchsorted(m.t, p["t"])); want = []; end = None; sp = int(m.sp[0]) / 100 if side < 0 else 0.0; bid = m.c; start, gap = s.x["TrailStartR"], s.x["TrailDistanceR"]; atr = None; best = -1e9
                last = L.day_end(p["t"] // 1000, s.closes) if s.closes else 1 << 40; friday = L.weekend_close(p["t"] // 1000, s.friday) + 604800 if s.friday else 1 << 40; last = min(last, friday, (first + s.hold * 60 + 60) if s.hold and p["t"] % 60000 else first + s.hold * 60 if s.hold else 1 << 40); bar, keep = 0, None; bids = bid[i:i + 400000].tolist(); times = m.t[i:i + 400000].tolist()
                for t, v in zip(times, bids):                                   # one price every 5 seconds
                    now = v / 100 + sp; minute = t // 60000 * 60
                    if t >= last * 1000: end = t; break
                    if t > p["t"] and ((now - stop) * side <= 1e-9 or (now - p["tp"]) * side >= -1e-9): end = t; break
                    new = None; level = mode >= 5
                    if mode == 4: best = max(best, (now - p["price"]) * side); new = p["price"] + side * (math.floor(best / (start * R)) - 1) * start * R if best >= start * R else None
                    elif mode == 0: new = now - side * gap * R if (now - p["price"]) * side >= start * R else None
                    elif t % 60000 == 0 and minute > first:
                        q = best if best > -1e9 else 0.0
                        if mode in (1, 2):
                            if mode == 1 and atr is None: r = m.rates(s.chart, x.t - 1000, 302); b = pd.DataFrame({k: r[k] for k in ("high", "low", "close")}); pc = b.close.shift(); atr = float(pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).iloc[-300:].ewm(alpha=1 / 14, adjust=False).mean().iloc[-1])
                            unit = atr if mode == 1 else p["price"] * 0.01; new = p["price"] + side * (q - gap * unit) if q >= start * unit else None
                        elif mode == 3: new = p["price"] + side * gap * q if q >= start * R else None
                        elif start <= 0 or q >= start * R:
                            if minute // L.SECONDS[s.chart] != bar: bar = minute // L.SECONDS[s.chart]; keep = wanted_level(s, side, m, minute, i)
                            if keep is not None: new = p["price"] + side * (max(q, 0.0) - gap * keep) if mode == 5 else keep - side * s.x["SL_Buffer_Points"] * 0.01 + sp
                    if mode not in (0, 4): best = max(best, (now - p["price"]) * side)
                    if new is None: continue
                    new = round((round(new * 100) if mode == 0 else math.floor(new * 100 + 1e-5) if side > 0 else math.ceil(new * 100 - 1e-5)) / 100, 2); least = s.x["TrailStep_Points"] * 0.01 if mode in (0, 4) else 0.0
                    if (new - stop) * side >= max(least - 1e-9, 0.006):
                        if (now - new) * side <= 0: end = t; break
                        want.append((t, new)); stop = new
                    if mode == 0: break                                         # the program moves this one at most every 30 seconds: only its first change is compared
                assert end or mode == 0; x.go(((end or want[0][0]) - x.t) / 1000 + 30); got = [(at, r["sl"]) for at, r in x.w.sent if r["action"] == 6 and r["position"] == p["ticket"]]
                if mode == 0: got = got[:1]
                if not want: x.end(); continue
                found += 1; assert [b for _, b in got] == [b for _, b in want] and all(0 <= a - b <= 1500 for (a, _), (b, _) in zip(got, want)), (key, no, got[:9], want[:9], len(got), len(want)); assert all((b - a) * side > 0 for (_, a), (_, b) in zip(got, got[1:]))
                if mode: d = x.w.by_position[p["ticket"]][-1]; assert d.entry == 1 and 0 <= d.time_msc - end <= 1500, (key, no, d, end)
                x.end()
        assert found, f"no trade with a change of the stop for system {mode}"


def named(modes, name):
    def f(): return trailing(modes)
    f.__name__ = name; f.__doc__ = "trailing systems " + ", ".join(map(str, modes)) + " on invented prices: every change of the stop, and the end of the trade, as another calculation with pandas has them; the stop never moves back"; return f


TRAILING = [named(m, f"trailing_{n}") for n, m in enumerate(((0, 1), (2, 3, 4), (5, 6), (7, 8, 9), (10, 11), (12, 13)), 1)]


def fast_signals(key):
    """The first signals of a strategy of the list in the invented prices."""
    if key not in KEEP: kind = "XAU" if key.startswith("gold") else "BTC"; base(kind); KEEP[key] = [q for q in signals(KEEP[kind], kind, None, 18 if "_m30_" in key or "_m15_" in key else 6, key) if not isinstance(q[3], str)]
    return KEEP[key]


def list_and_words():
    """settings.txt as it comes: the 48 rows of the list in shadow mode, the eleven slow strategies off, and nothing for 4_TRADE; a row with "trade" is in both modes, one with "no" in none"""
    v = L.read_settings(f"{HERE}/program/settings.txt"); assert [k for k in L.ROWS if v[k] == "shadow"] == [r[0] for r in L.LIST] and len(L.LIST) == 48 and sum(v[k] == "no" for k in L.ROWS) == 11 and "trade" not in v.values()
    count = lambda text, mode: (lambda v: {s.key for s in L.Bot(None, v, mode, print).on})(dict(v, **text)); assert len(count({}, "shadow")) == len(count({}, "check")) == 122 and not count({}, "trade"); one = {"gold_m5_hump": "trade", "btc_m2_atr": "no", "bitcoin_3": "trade"}
    assert count(one, "trade") == set(of("gold_m5_hump")) | {"bitcoin_3"} and count(one, "shadow") == {r["key"] for r in L.STRATEGIES if r["on"]} - set(of("btc_m2_atr")) | {"bitcoin_3"}; w = World("bitcoin_3", kinds=["BTC", "XAU"]); w.text = "trading = yes\nreal_cent_account = 12345678\n" + "".join(f"{k} = {one.get(k, 'shadow')}\n" for k in L.ROWS); L.check(w.start("check").bot); assert w.said("For 4_TRADE: 5 strategies", "2.5%"), w.lines; w.end()
    for s in map(L.Strategy, L.STRATEGIES):
        for k, right in L.ONLY.items(): assert s.x[k] == right
    for k, bad in (("SkipBigPullback", False), ("Stoch_Slowing", 3), ("MaxLotSize", 1)):
        try: L.Strategy(dict(L.STRATEGIES[0], inputs=dict(L.STRATEGIES[0]["inputs"], **{k: bad}))); assert False, k
        except (ValueError, L.Stop, AssertionError) as e: assert k in str(e)


def hours():
    """trading hours, the end of a Friday, the longest time of a trade and the end of a day, to the minute; a missed end of a day is made good, minutes without prices do not count"""
    s = L.Strategy(next(r for r in L.STRATEGIES if r["key"] == "gold_m10_atr_1")); at = lambda text: int(pd.Timestamp(text).timestamp()); s.hours, s.friday = (420, 1200), 23 * 60
    for text, right in (("2026-01-07 06:59:59", False), ("2026-01-07 07:00:00", True), ("2026-01-07 19:59:59", True), ("2026-01-07 20:00:00", False)): assert (s.closed_now(at(text)) is None) == right, text
    s.hours = 1320, 120; assert [s.closed_now(at(f"2026-01-07 {q}")) is None for q in ("21:59", "22:00", "01:59", "02:00")] == [False, True, True, False]; s.hours = None; assert [s.closed_now(at(q)) is None for q in ("2026-01-09 22:59:59", "2026-01-09 23:00:00", "2026-01-08 23:30:00", "2026-01-12 00:00:00")] == [True, False, True, True]
    for now, right in (("2026-01-09 22:59:59", "2026-01-02 23:00"), ("2026-01-09 23:00:00", "2026-01-09 23:00"), ("2026-01-12 01:00", "2026-01-09 23:00"), ("2026-01-10 00:00", "2026-01-09 23:00")): assert L.weekend_close(at(now), 1380) == at(right), now
    x = World("btc_m30_atr_1"); b = x.bot; b.m = x.w; s = next(z for z in b.all if z.key == "btc_m30_atr_1"); m = x.w.m["BTCUSD-ECNc"]; m.selected = True; from types import SimpleNamespace as N
    def why(opened, now, hold=0, closes=None, friday=None): s.hold, s.closes, s.friday = hold, closes, friday; b.held.clear(); x.w.linked = True; x.w.now = at(now) * 1000; return b.over_time(N(ticket=1, time=at(opened), symbol=m.name), s, at(now))
    assert why("2026-01-07 10:00:30", "2026-01-07 12:00:29", hold=120) is None and "120 minutes" in why("2026-01-07 10:00:30", "2026-01-07 12:00:30", hold=120) and why("2026-01-07 10:00:30", "2026-01-07 20:59:59", closes=1260) is None and "past 21:00" in why("2026-01-07 10:00:30", "2026-01-07 21:00:00", closes=1260)
    assert why("2026-01-07 21:00:00", "2026-01-07 23:59:59", closes=1260) is None and "earlier day" in why("2026-01-07 21:00:00", "2026-01-09 10:00:00", closes=1260) and why("2026-01-07 21:00:00", "2026-01-08 20:59:59", closes=1260) is None and "weekend" in why("2026-01-08 10:00:00", "2026-01-09 23:00:00", friday=1380) and why("2026-01-08 10:00:00", "2026-01-09 22:59:59", friday=1380) is None
    assert "weekend" in why("2026-01-09 23:10:00", "2026-01-12 01:00:00", friday=1380) and why("2026-01-11 23:10:00", "2026-01-12 01:00:00", friday=1380) is None; gone = at("2026-01-07 11:00:00"); bars = m.bars[1]; real = x.w.copy_rates_from_pos
    x.w.copy_rates_from_pos = lambda *a: (lambda r: r[(r["time"] < gone) | (r["time"] >= gone + 1800)])(real(*a)); assert why("2026-01-07 10:00:30", "2026-01-07 12:00:30", hold=120) is None and why("2026-01-07 10:00:30", "2026-01-07 12:29:00", hold=120) is None and "120" in why("2026-01-07 10:00:30", "2026-01-07 12:30:30", hold=120)
    assert "past 21:00" in why("2026-01-07 19:30:05", "2026-01-08 21:00:00", closes=1260) and why("2026-01-08 21:30:00", "2026-01-08 23:59:00", closes=1260) is None; early = at("2026-01-07 20:30:00"); x.w.copy_rates_from_pos = lambda *a: (lambda r: r[(r["time"] < early) | (r["time"] >= at("2026-01-08"))])(real(*a)); assert why("2026-01-07 19:30:05", "2026-01-08 20:59:59", closes=1260) is None and "past 21:00" in why("2026-01-07 19:30:05", "2026-01-08 21:00:00", closes=1260)          # the market ended early on the day of the entry
    x.w.copy_rates_from_pos = lambda *a: (lambda r: r[r["time"] < at("2026-01-07 12:00:00")])(real(*a)); assert why("2026-01-07 10:00:00", "2026-01-07 12:00:00", hold=120) is None; x.w.copy_rates_from_pos = real; assert "120" in b.over_time(N(ticket=1, time=at("2026-01-07 10:00:00"), symbol=m.name), s, at("2026-01-07 12:00:01"))          # the running minute comes a second late
    x.w.copy_rates_from_pos = lambda *a: None; assert why("2026-01-07 10:00:30", "2026-01-07 15:59:00", hold=120) is None and "120" in why("2026-01-07 10:00:30", "2026-01-07 16:01:00", hold=120); x.w.copy_rates_from_pos = real
    key = next(k for k in of("btc_m10_stepped") + of("btc_m10_risk") + of("btc_m10_ema") if fast_signals(k)); x.end(); x = World(key); s = x.bot.by_magic[x.magic]; day = x.t // 1000 % 86400 // 60; s.hours = day + 1, day + 30; x.go(300); assert not x.entries() and x.said("trades only from"); x.end(); x = World(key); x.bot.by_magic[x.magic].hours = day, day + 1; x.go(60); assert len(x.entries()) == 1; return x


def last_hump_as_target():
    """a target at the last finished hump: the same distances as in the EA, for a buy and for a sell; no trade when the price is past it already"""
    x = dict(next(L.Strategy(r).x for r in L.STRATEGIES if r["on"] and r["inputs"].get("TP_Mode") == 0)); x.update(SL_Buffer_Points=50, MinSL_Points=0, MinRewardRisk=0.5, TP_Anticipation=0.1, ScaleWithPrice=False); plan = lambda side, ref, goal, **k: L.make_plan(side, ref, 100000.0, 100010.0, dict(x, **k), 0.01, 2, 0.0, goal)
    assert plan(1, 99500.0, 101010.0) == (100010.0, 99499.5, 100910.0) and plan(-1, 100500.0, 99000.0) == (100000.0, 100510.5, 99110.0), (plan(1, 99500.0, 101010.0), plan(-1, 100500.0, 99000.0)); assert "past the target" in plan(1, 99500.0, 99900.0) and "past the target" in plan(-1, 100500.0, 100200.0) and isinstance(plan(1, 99500.0, 100200.0), str)
    g = np.random.default_rng(5); c = np.cumsum(g.normal(0, 1, 400)) + 1000; h, l = c + 1, c - 1; line = L.macd_line(c.tolist(), 5, 12); low, high = L.hump_levels(h.tolist(), l.tolist(), line); up = np.array(line) >= 0; cut = np.flatnonzero(np.diff(up)) + 1; parts = list(zip(np.r_[0, cut], np.r_[cut, 400]))[:-1]
    assert low == [l[a:b].min() for a, b in parts if not up[a]][-1] and high == [h[a:b].max() for a, b in parts if up[a]][-1] and L.hump_levels([1.0], [1.0], [None]) == (None, None)


def hump_target_in_a_trade():
    """a real trade of a strategy whose target is the last finished hump: the target is the one that pandas finds"""
    found = 0
    for key in [r["key"] for r in L.STRATEGIES if r["on"] and r["inputs"].get("TP_Mode") == 0]:
        for no in range(min(2, len(fast_signals(key)))):
            x = World(key, no).go(30); p = next((p for p in x.w.open.values() if p["magic"] == x.magic), None)
            if p is None: x.end(); continue
            s = x.bot.by_magic[x.magic]; up = p["side"]; r = x.w.m[p["symbol"]].rates(s.chart, p["t"] + 100, 3601)[:-1]; b = pd.DataFrame({k: r[k] for k in ("high", "low", "close")}); line = b.close.ewm(span=s.x["MACD_Fast"], adjust=False).mean() - b.close.ewm(span=s.x["MACD_Slow"], adjust=False).mean()
            b = b.iloc[-3000:]; above = line.iloc[-3000:] >= 0; hump = (above != above.shift()).cumsum(); done = b[(hump < hump.iloc[-1]) & (above == (up > 0))]; last = done[hump[done.index] == hump[done.index].iloc[-1]]; goal = last.high.max() if up > 0 else last.low.min()
            ask = 0.0 if up > 0 else x.w.m[p["symbol"]].sp[0] / 100; assert abs(p["tp"] - (goal + s.x["TP_Anticipation"] * (p["price"] - goal) + ask)) < 0.011, (key, no, p, goal); found += 1; x.end()
    assert found >= 2, found


def friday_entry():
    """on Friday evening a strategy that closes before the weekend opens nothing"""
    key = next(k for k in of("btc_m10_stepped") + of("btc_m10_risk") + of("btc_m10_ema") if fast_signals(k)); x = World(key); s = x.bot.by_magic[x.magic]; s.hours = None; s.friday = 0; real = x.w.now; day = (x.t // 86400000 + 4) % 7; keep = s.closed_now
    s.closed_now = lambda t: keep(t + (5 - day) * 86400); x.go(60); assert not x.entries() and x.said("the weekend is near"); return x


def quiet_log():
    """all 48 rows for some hours: one line an hour instead of one for each bar, a line for every signal; the summary has the 48 rows in the order of the list"""
    x = World("gold_m10_atr_1", kinds=["BTC", "XAU"], at=0); x.t = START.value // 10**6 + 2 * 86400000 + 8 * 3600000; x.w.now = x.t; x.text = open(f"{HERE}/program/settings.txt").read(); x.start("shadow").go(5 * 3600, step=5); hourly = [q for q in x.lines if "bars checked" in q]; assert len(hourly) in (4, 5) and not x.said("bar checked, no signal") and x.said("48 lines of settings.txt are on, with 122 strategies", "at most 122 trades, 61%"), x.lines[:9]
    assert len(x.book()) > 2 and len({q["key"] for q in x.book()}) > 2, len(x.book()); x.paper.save(); text = open(f"{x.folder}/shadow_summary.txt").read(); at = [text.find(f"{r[1]:7}{r[2]:5}{r[3]}") for r in L.LIST]; assert -1 not in at and at == sorted(at); assert len(x.lines) < 8 + 3 * len(x.book()) + 4 * 40, len(x.lines)
    rows = {r[0]: 0 for r in L.LIST}; one = {r["key"]: r["row"] for r in L.STRATEGIES}
    for q in x.book(): rows[one[q["key"]]] += 1
    for r in L.LIST: line = next(q for q in text.splitlines() if q.startswith(f"{r[1]:7}{r[2]:5}{r[3]}"))[41:].split(); assert float(line[0]) == r[4] and int(line[2]) + int(line[-1]) == rows[r[0]], (line, rows[r[0]])
    return x


def said_in_the_files():
    """what the person who reads the files must know: signals that could not be traded are counted, every trade keeps its version, the names of the files are said, also after another account; nothing is judged with the prices of another account"""
    x = shadow(); x.w.m["BTCUSD-ECNc"].spec.update(trade_mode=3); x.go(60); assert not x.book() and x.paper.book.d["left"] == {"the broker did not allow it": 1}; x.paper.save(); assert "Signals that could not be traded: 1 (the broker did not allow it: 1)" in open(f"{x.folder}/shadow_summary.txt").read() and x.said("shadow_trades.csv and shadow_summary.txt"); x.end()
    x = shadow().go(60); x.book()[0]["version"] = "1.9"; x.paper.save(); assert open(f"{x.folder}/shadow_trades.csv").read().splitlines()[1].endswith("Mirador 1.9"); login, x.w.login = x.w.login, 87654321; x.w.linked = False; x.start("shadow").go(90); assert x.said("shadow_trades_2.csv and shadow_summary_2.txt")
    [os.remove(f"{x.folder}/{n}") for n in os.listdir(x.folder) if n.endswith((".csv", ".txt")) and n.startswith("shadow_")]; x.w.login = 55555555; x.w.linked = False; x.start("shadow").go(120); assert x.said("shadow_trades_3.csv"); x.w.login = login; x.end()
    x = shadow().go(60); q = x.book()[0]; x.paper.new = True; keep = x.w.clock; login = x.w.login; bad = x.w.m[q["symbol"]]
    class Sleep:
        time, monotonic, localtime = keep.time, keep.monotonic, keep.localtime
        def sleep(me, s): keep.sleep(s); x.w.login = 87654321; q["stop"] = 10 ** 7 * q["side"] if q["side"] > 0 else 1.0
    x.paper.clock = Sleep(); x.paper.look(); assert q["closed"] is None and x.paper.new; x.w.login = login; return x


def clock_goes_back():
    """in the hour when MT5's clock goes back, the present price still ends a paper trade at its stop"""
    x = shadow().go(60); q = x.book()[0]; x.paper.look(); q["seen"] += 3600000; x.go(90); assert q["closed"] is None; q["stop"] = 10.0 ** 7 if q["side"] > 0 else 1.0; x.go(100); assert q["closed"] and q["how"] == "stop" and q["closed"] >= q["opened"]; return x


def check_says_more():
    """2_CHECK: only closing allowed is a problem, the amount of money is shown only for 4_TRADE, the smallest lot too big for the play money is a problem; of two markets the one that can be traded is taken"""
    x = World(); x.text = x.text.replace("trading = yes", "trading = no"); x.w.m["BTCUSD-ECNc"].spec.update(trade_mode=3); L.check(x.start("check").bot); assert x.said("PROBLEM", "only closing") and x.said("3_SHADOW: NOT READY") and not any(f"{x.w.account_info().equity:,.2f}" in q for q in x.lines); x.end()
    x = World(); x.w.m["BTCUSD-ECNc"].spec.update(volume_min=1e6); L.check(x.start("check").bot); assert x.said("PROBLEM", "too big even for the play money"); return x


def past_the_new_stop():
    """a level system wants the stop where the price has already been: the trade is closed, and nothing new is opened on that bar"""
    key = next(k for k in of("btc_m10_ema") + of("btc_m5_ema") + of("btc_m15_ema") if fast_signals(k)); x = World(key).go(30); p = next(p for p in x.w.open.values() if p["magic"] == x.magic); s = x.bot.by_magic[x.magic]; real = x.bot.wanted
    x.bot.wanted = lambda q, z, n, tick, up, price: (price + up * 5.0, True) if z is s else real(q, z, n, tick, up, price); x.go(130); d = x.w.by_position[p["ticket"]][-1]; assert d.entry == 1 and x.said("the price is already past the new stop") and s.no_entry_bar == x.t // 1000; return x


def signal_dies():
    """a signal that cannot be traded is over with its bar, also on a chart whose bars are shorter than the 120 seconds of a late order"""
    key = next(k for k in of("btc_m2_atr") + of("btc_m2_sar") + of("btc_m2_stepped") + of("btc_m2_chandelier") + of("btc_m2_percent") if fast_signals(k)); x = World(key, at=-100); x.w.closed = lambda now, s: now < x.t + 121000; keep, L.LATE = L.LATE, 1000          # the bar's own end counts, not only the 120 seconds
    try: x.go(200)
    finally: L.LATE = keep
    assert not x.opened() and not x.bot.waiting; return x


def shadow_hole():
    """MT5 shows the old minutes and the new ones, and for more than 20 seconds nothing in between: a stop in the hole is found; with no answer for ten minutes it says so and goes on"""
    for slow in (30, 45):
        x, q, end = off(30, 3600, "stop"); x.paper.save(); x.w.now = end[0] + 7200000; x.w.linked = False; x.w.lost = q["opened"] + 600000; x.w.lazy = True; x.w.slow = slow; x.start("shadow").go((x.w.now - x.t) / 1000 + 300); q = x.book()[0]; assert q["closed"] and q["how"] == "stop" and abs(q["closed"] - end[0]) < 60000, (slow, q, end); x.end()


def shadow_begins_connected():
    """the notebook begins only when MT5 is connected to the broker: before that the account can look empty"""
    x = World(); x.w.terminal["connected"] = False; keep = x.w.currency; x.w.currency = ""; x.start("shadow").go(-200); assert x.paper.book is None and x.said("no connection to the broker"); x.w.terminal["connected"] = True; x.w.currency = keep; x.go(60); assert x.paper.book.d["currency"] == "USC" and len(x.book()) == 1; x.end()
    x = World(); x.w.currency = ""; x.start("shadow").go(-200); assert x.paper.book is None and x.said("still loading the account"); x.w.currency = keep; x.go(60); assert len(x.book()) == 1; d = x.paper.book.d; assert "no price of" not in L.shadow_summary(d); d["last"] += 5 * 86400; assert "MT5 has shown no price of BTCUSD-ECNc since" in L.shadow_summary(d); return x


TESTS = [*TRAILING, list_and_words, hours, last_hump_as_target, hump_target_in_a_trade, friday_entry, quiet_log, said_in_the_files, past_the_new_stop, clock_goes_back, check_says_more, signal_dies, shadow_hole, shadow_begins_connected, trade_and_restart, start_in_the_middle, connection, answers, market_closed, spread, accounts, algo_trading, small_account, wrong_worth, margin, long_sleep, stop_follows, end_of_day, stop_taken_away,
         no_stop_in_history, loss_limit, money_in_and_out, new_folder, once_running, quiet_requests, settings_file, odd_answers, interrupted, errors_stay_local, never_starts_mt5, hiccups, one_market_gone, slow_loading, filling_types, broken_off, hidden_market, dropped_is_dropped, notes, terminals, switched_off, markets, all_together, check_and_results,
         shadow_like_trade, shadow_never_sends, shadow_accounts, shadow_while_off, shadow_gap, shadow_market_away, shadow_still_open, shadow_market_closed, shadow_no_list, shadow_beside_trade, shadow_nights, shadow_list_adds_up, shadow_notes, shadow_loss_limit, shadow_hiccups, shadow_orders, locked]

if __name__ == "__main__" and sys.argv[1:2] != ["signals"]:
    names = sys.argv[1:]; bad = 0; t0 = time.time(); unknown = set(names) - {f.__name__ for f in TESTS}
    if unknown: sys.exit(f"no such test: {', '.join(sorted(unknown))}")
    for f in TESTS:
        if names and f.__name__ not in names: continue
        t = time.time()
        try:
            x = f(); x and x.end(); print(f"ok      {f.__name__:22}{time.time() - t:5.1f}s  {f.__doc__}", flush=True)
        except Exception: bad += 1; print(f"FAILED  {f.__name__:22}{time.time() - t:5.1f}s  {f.__doc__}\n{traceback.format_exc(limit=-3)}", flush=True)
    print(f"{'all passed' if not bad else str(bad) + ' FAILED'} ({time.time() - t0:.0f}s)"); sys.exit(bool(bad))
