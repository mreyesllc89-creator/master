#!/usr/bin/env python3
"""What happens when something goes wrong: loma_mt5.py against the stand-in fake_mt5.py on an invented price series.

    tests.py            all tests (about a minute)          tests.py NAME ...    only these          tests.py signals    the signals in the invented prices
Every test also checks the rules that must always hold: never two open trades of one strategy, never an order without a stop, never a login,
never the account number or name in a printed line or a file, never a call that would start MT5, never two requests for one trade within 4 seconds."""
import contextlib, copy, io, json, os, shutil, sys, tempfile, time, traceback
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, f"{HERE}/program"]; os.environ.setdefault("LOMA_REPLAY", "/nowhere")
import fake_mt5 as F, loma_mt5 as L, replay as R
START = pd.Timestamp("2026-01-05"); DAYS_BEFORE, DAYS = 760, 26


def invented(kind, seed, price, vol):
    """One-minute prices for DAYS_BEFORE days, then one price every 5 seconds for DAYS days."""
    g = np.random.default_rng(seed); n = DAYS_BEFORE * 1440; step = g.normal(0, vol / np.sqrt(1440), n + 1); x = price * np.exp(np.cumsum(step - step.mean() * 0.0))
    old = pd.DataFrame(dict(open=x[:-1], close=x[1:]), index=pd.date_range(START - pd.Timedelta(days=DAYS_BEFORE), periods=n, freq="min")); w = np.abs(g.normal(0, vol / np.sqrt(1440) / 2, (n, 2))) * price
    old["high"] = old[["open", "close"]].max(axis=1) + w[:, 0]; old["low"] = old[["open", "close"]].min(axis=1) - w[:, 1]; m = DAYS * 17280; y = x[-1] * np.exp(np.cumsum(g.normal(0, vol / np.sqrt(17280), m)))
    t = START.value // 10**6 + np.arange(m) * 5000; bid = np.round(y * 100).astype(np.int32); f = min(1.0, price / x[-1]); return F.Market(t=t, known=t, o=bid, h=bid, l=bid, c=bid, sp=np.full(m, 2000 if kind == "BTC" else 15, np.int32), old=old, **R.SPEC[kind])


def signals(market, kind):
    """(time, strategy, side) of every signal whose trade the program would make, worked out with the program's own rules at each new bar."""
    out = []; w = F.FakeMT5([copy.copy(market)], START.value // 10**6 + 60000); w.m[market.name].selected = True; m = w.m[market.name]
    for s in [L.Strategy(r) for r in L.STRATEGIES if r["market"] == kind]:
        for t in range(int(START.value // 10**9) + 86400, int(START.value // 10**9) + DAYS * 86400, L.SECONDS[s.chart]):
            now = t * 1000 + 500; r = m.rates(s.chart, now, 3601); h, l, c = (r[k][:-1].tolist() for k in ("high", "low", "close")); line = L.macd_line(c, s.x["MACD_Fast"], s.x["MACD_Slow"])
            if (line[-1] >= 0) == (line[-2] >= 0): continue
            q = L.last_signal(h[-3000:], l[-3000:], line[-3000:], L.stochastic(h, l, c, s.x["Stoch_K"])[-3000:], s.x)
            if q is None: continue
            d = m.rates(s.higher, now, 3001)["close"][:-1].tolist() if s.higher else None
            if d and not (d[-1] - L.ema(d, s.x["HTF_EMA_Period"])[-1]) * q[0] > 0 or s.x["UseStochTurnFilter"] and not L.turned(q[0], h, l, c, s.x): continue
            _, bid, ask = m.quote(now); p = L.make_plan(q[0], q[1], bid, ask, s.x, 0.01, 2, 0.0); out.append((str(pd.Timestamp(t, unit="s")), s.key, q[0], p if isinstance(p, str) else [round(v, 2) for v in p]))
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
    kind = "XAU" if key.startswith("gold") else "BTC"; base(kind); return pd.Timestamp([x for x in KEEP[kind, "signals"] if x[1] == key][no][0]).value // 10**6


class World:
    """One test: its own folder, broker and program. at: seconds from the signal's bar at which the program is started."""

    def __init__(self, key="bitcoin_5", no=0, at=-300, only=True, settings="", kinds=None, spec=None, **k):
        self.key = key; self.kinds = kinds or (["XAU"] if key.startswith("gold") else ["BTC"]); ms = [copy.copy(base(q)) for q in self.kinds]
        for m in ms: m.spec = dict(m.spec, **(spec or {}))
        self.t = signal(key, no); self.w = F.FakeMT5(ms, self.t + at * 1000, **k); self.folder = tempfile.mkdtemp(); self.magic = next(r["inputs"]["MagicNumber"] for r in L.STRATEGIES if r["key"] == key) + L.OWN; self.terminals = [("C:\\MT5\\terminal64.exe", False)]
        on = [r["key"] for r in L.STRATEGIES if (r["key"] == key if only else r["market"] in self.kinds)]; self.text = settings or "real_cent_account = 12345678\n" + "\n".join(f"{r['key']} = {'yes' if r['key'] in on else 'no'}" for r in L.STRATEGIES); self.lines = []; self.start()

    def start(self, mode="trade"):
        with open(f"{self.folder}/settings.txt", "w") as f: f.write(self.text)
        self.bot = L.Bot(self.w, L.read_settings(f"{self.folder}/settings.txt"), mode, self.say, clock=self.w.clock, folder=self.folder, terminals=lambda: self.terminals, python_link=lambda path: self.w.pipe(self.w.now)); return self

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
        try: self.bot.run()
        except KeyboardInterrupt: pass
        return self

    def rules(self):
        magics = [p["magic"] for p in self.w.open.values()]; assert len(magics) == len(set(magics)), "two open trades of one strategy"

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
    x = World().go(60); assert len(x.opened()) == 1 and x.said("BUY") | x.said("SELL"); p = next(iter(x.w.open.values())); assert p["sl"] and p["tp"] and p["comment"] == "Loma PY Bitcoin 5" and abs(p["volume"] * 0.01 * abs(p["price"] - p["sl"]) * 100 - 5000) < 60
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
        assert not x.w.open and x.deals_out(3) and x.said("past 21:00"), (off, x.lines[-3:]); x.end() if not off else None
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
    x.go(300); file = x.bot.brake_file; assert os.path.basename(file) == os.path.basename(x.bot.mem.path).replace("memory_", "LOSS_LIMIT_REACHED_").replace(".json", ".txt") and not x.entries() and os.path.exists(file) and x.said("LOSS LIMIT", "21.0%") and x.said("the loss limit was reached"); x.start().go(3000); assert not x.entries() and x.said("NO NEW TRADES"); n = L.check(x.start("check").bot); assert n and x.said("PROBLEM", "Loss limit") and x.said("NOT READY"); x.start().go(3300)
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
    every = "".join(f"\r\n{q['key']} = {'yes' if q['on'] else 'no'}" for q in L.STRATEGIES)
    def read(b, read=read):                                                     # the lines of the strategies must all be there: the ones that a case does not name are added
        b = b if isinstance(b, bytes) else b.encode(); enc = "utf-16" if b[:2] == b"\xff\xfe" else "cp1252"; have = b.decode(enc); return read((have + "\r\n" + "".join(q for q in every.splitlines(True) if q.strip() and q.split("=")[0].strip() not in have.lower())).encode(enc) if have else b)
    for enc in ("utf-8", "utf-8-sig", "utf-16", "cp1252"): v = read("; remark\r\nRisk_Percent = 0,25 ; half\r\nreal_cent_account = 123 \r\ngold_2 = YES\r\n".encode(enc)); assert v["risk_percent"] == 0.25 and v["real_cent_account"] == "123" and v["gold_2"] is True and v["gold_1"] is True, (enc, v)
    for b, word in (("risk = 1", "line 1"), ("risk_percent = 5", "between"), ("risk_percent = a", "a number"), ("risk_percent = nan", "between"), ("risk_percent = 0", "between"), ("gold_1 = maybe", "yes or no"), ("gold_1 = yes\ngold_1 = no", "twice"), ("real_cent_account = 12 34", "only the digits"), ("\n12345678", "line 2: I do not understand"), ("bitcoin_5 yes", "do not understand")): v = read(b); assert isinstance(v, str) and word in v, (b, v)
    assert "12345678" not in read("12345678") and "secret" not in read("password = secret"); lines = every.strip().splitlines(); v = read(every); assert not isinstance(v, str)
    for gone in (3, 7):
        with open(path, "w") as f: f.write("\n".join(("; " if n == gone else "") + q for n, q in enumerate(lines)))
        v = str(try_(lambda: L.read_settings(path))); assert "is missing" in v and lines[gone].split("=")[0].strip() in v, v
    v = read(every); assert v["gold_2"] is False and v["risk_percent"] == 0.5 and v["real_cent_account"] == ""; os.remove(path); assert "missing" in str(try_(lambda: L.read_settings(path))); shutil.rmtree(folder)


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
    x = World().go(60); p = next(iter(x.w.open.values())); p["sl"] = 0.0; x.text = x.text.replace("bitcoin_5 = yes", "bitcoin_5 = no").replace("bitcoin_1 = no", "bitcoin_1 = yes"); x.start().go(100); assert p["sl"] > 0 and len(x.entries()) == 1; p["sl"] = 0.0
    x.text = x.text.replace("= yes", "= no"); x.start().go(8000, step=5); assert p["sl"] > 0 and len(x.entries()) == 1 and x.said("none, I only look after open trades"); assert L.check(x.start("check").bot) == 0 and x.said("4_TRADE opens nothing"); return x


def markets():
    """the broker's names: one of several is taken when it is the only one in the Market Watch, else the user is asked; a wrong price is noticed"""
    x = World(); m = x.w.m["BTCUSD-ECNc"]; b = copy.copy(m); b.name = "BTCUSD.x"; x.w.m["BTCUSD.x"] = b; m.selected = True; x.go(60); assert x.opened()[0].symbol == "BTCUSD-ECNc"; x.end()
    x = World(); m = x.w.m["BTCUSD-ECNc"]; b = copy.copy(m); b.name = "BTCUSD.x"; x.w.m["BTCUSD.x"] = b; e = try_(lambda: x.go(60)); assert "more than one Bitcoin market" in str(e); x.text += "\nbitcoin_symbol = BTCUSD.x"; x.start().go(60); assert x.opened()[0].symbol == "BTCUSD.x"; x.end()
    for none in (False, True): x = World("gold_1", kinds=["BTC"]); x.w.none_when_empty = none; assert "Your broker shows no gold market" in str(try_(lambda: x.go(60))), x.lines; x.end()
    x = World(); x.text += "\nbitcoin_symbol = nothing"; x.start(); assert "does not know" in str(try_(lambda: x.go(60))); x.end(); x = World(); m = x.w.m["BTCUSD-ECNc"]; x.w.m = {"BTCUSD-ECNc": m}; m.o = m.h = m.l = m.c = (m.c // 100).astype(np.int32); x.start(); assert "does not look like Bitcoin" in str(try_(lambda: x.go(60))); return x


def watching():
    """watch: says what it would do and sends nothing"""
    x = World(); x.start("watch").go(300); assert not x.w.sent and x.said("WOULD"); return x


def all_together():
    """both markets, all strategies on one account for ten days: every trade has its stop, no strategy trades twice at a time"""
    x = World("gold_1", kinds=["BTC", "XAU"], only=False).go(10 * 86400, step=30); assert len(x.opened()) > 4 and len({d.symbol for d in x.opened()}) == 2; return x


def check_and_results():
    """check finds what is wrong and what is right, sends nothing and tells no account number; results adds up to the broker's figures"""
    for change, word, bad in ((None, "READY", False), (lambda x: x.w.terminal.update(trade_allowed=False), "NOT READY: Algo Trading", True)):
        x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False); change and change(x); n = L.check(x.start("check").bot); assert bool(n) == bad and any(q.startswith(word) for q in x.lines) and not x.w.sent, x.lines; x.end() if bad is False else None
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False, balance=9000.0); assert L.check(x.start("check").bot) == 0 and x.said("The account is too small for Gold") and x.said("Do not raise risk_percent"), x.lines; x.end()
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False, balance=50.0); assert L.check(x.start("check").bot) and x.said("NOT READY", "too small for every strategy"); x.end()
    x = World("bitcoin_3", balance=0.0); assert L.check(x.start("check").bot) and x.said("NOT POSSIBLE", "there is no money on it. This needs", "USC") and x.said("NOT READY: the account is too small for every strategy"), x.lines; x.end()          # before the first deposit
    x = World("bitcoin_3").start("check"); x.bot.size = lambda *a: None; assert L.check(x.bot) and x.said("NOT POSSIBLE: MT5 did not answer") and x.said("NOT READY: Bitcoin 3"), x.lines; x.end()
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


TESTS = [trade_and_restart, start_in_the_middle, connection, answers, market_closed, spread, accounts, algo_trading, small_account, wrong_worth, margin, long_sleep, stop_follows, end_of_day, stop_taken_away,
         no_stop_in_history, loss_limit, money_in_and_out, new_folder, once_running, quiet_requests, settings_file, odd_answers, interrupted, errors_stay_local, never_starts_mt5, hiccups, one_market_gone, slow_loading, filling_types, broken_off, hidden_market, dropped_is_dropped, notes, terminals, switched_off, markets, watching, all_together, check_and_results]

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
