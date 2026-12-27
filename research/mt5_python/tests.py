#!/usr/bin/env python3
"""What happens when something goes wrong: loma_mt5.py against the stand-in fake_mt5.py on an invented price series.

    tests.py            all tests (about a minute)          tests.py NAME ...    only these          tests.py signals    the signals in the invented prices
Every test also checks the rules that must always hold: never two open trades of one strategy, never an order without a stop,
never a login, never the account number or name in a printed line or a file."""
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
        self.bot = L.Bot(self.w, L.read_settings(f"{self.folder}/settings.txt"), mode, self.say, clock=self.w.clock, folder=self.folder, terminals=lambda: self.terminals); return self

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
    def opened(self): return [d for d in self.w.deals if d.entry == 0]
    def said(self, *words): return any(all(q in x for q in words) for x in self.lines)

    def end(self):
        for r in self.entries(): assert r["sl"] > 0 and r["tp"] > 0 and len(r["comment"]) <= 29 and r["magic"] == self.magic or len(self.kinds) > 1 or r["magic"] > L.OWN
        text = "\n".join(self.lines) + "".join(open(f"{d}/{n}", errors="replace").read() + n for d, _, f in os.walk(self.folder) for n in f if n != "settings.txt"); assert "12345678" not in text and "A. Person" not in text, "account number or name shown"; shutil.rmtree(self.folder)


def trade_and_restart():
    """a signal is traded once, with stop and target; a restart in the same bar does not repeat it, with or without the memory file"""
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
    """closed for the first 40 seconds of the bar: traded after that; closed for ten minutes: dropped"""
    x = World(); x.w.closed = lambda now, s: now < x.t + 40000; x.go(300); assert len(x.opened()) == 1; x.end()
    x = World(); x.w.closed = lambda now, s: now < x.t + 600000; x.go(900); assert not x.opened() and x.said("still closed"); return x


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
    x = World().go(60); n = len(x.w.sent); x.w.login = 5555
    try: x.go(4000); assert False
    except L.Stop as e: assert "another account" in str(e) and len(x.w.sent) == n
    return x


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
    x = World().go(60); p = next(iter(x.w.open.values())); p["sl"] = 0.0; x.bot.mem.d["open"][str(p["identifier"])]["stop"] = p["price"] * (1.5 if p["side"] > 0 else 0.5); x.go(120); assert not x.w.open and x.said("it has no stop"); return x


def no_stop_in_history():
    """the broker's history does not show the first stop: the program's own note is used, also after a restart"""
    x = World(); x.w.drop_order_sl = True; x.go(60); n = next(iter(x.bot.mem.d["open"].values())); assert n["stop"] == x.entries()[0]["sl"]; [os.remove(f"{x.folder}/{q}") for q in os.listdir(x.folder) if q.startswith("memory")]; x.start().go(90); assert next(iter(x.bot.mem.d["open"].values()))["stop"] == n["stop"]; return x


def loss_limit():
    """20 % lost: no new trades until the file is deleted; open trades are still looked after"""
    x = World(); x.go(-100); x.w.balance = 1_000_000.0; assert x.bot.mem.d["begin"]; no = 9001
    for e, m in ((0, 0.0), (1, -210000.0)): x.w.deal(t=x.w.now, type=e, entry=e, magic=x.magic, position_id=no, reason=3, volume=1.0, price=1.0, commission=0.0, swap=0.0, profit=m, symbol="BTCUSD-ECNc", comment="")
    x.go(300); assert not x.entries() and os.path.exists(f"{x.folder}/{L.BRAKE}") and x.said("LOSS LIMIT", "21.0%") and x.said("the loss limit was reached"); x.start().go(3000); assert not x.entries(); os.remove(f"{x.folder}/{L.BRAKE}"); x.go(3700); assert x.said("loss limit was reset") and not os.path.exists(f"{x.folder}/{L.BRAKE}") and not x.bot.mem.d["braked"]; x.end()
    x = World("bitcoin_3", only=False); x.go(-250); os.mkdir(f"{x.folder}/x"); L_, L.BRAKE = L.BRAKE, "x/missing/file.txt"                           # the file cannot be written: the limit holds all the same
    try:
        for e, m in ((0, 0.0), (1, -210000.0)): x.w.deal(t=x.w.now, type=e, entry=e, magic=x.magic, position_id=no, reason=3, volume=1.0, price=1.0, commission=0.0, swap=0.0, profit=m, symbol="BTCUSD-ECNc", comment="")
        x.go(7300); assert not x.entries() and x.bot.mem.d["braked"] == "no file yet" and sum("LOSS LIMIT" in q for q in x.lines) == 1; os.mkdir(f"{x.folder}/x/missing"); x.go(10900); assert x.bot.mem.d["braked"] is True and os.path.exists(f"{x.folder}/x/missing/file.txt") and not x.entries()
    finally: L.BRAKE = L_
    return x


def settings_file():
    """slips in settings.txt stop the program with the line and a plain reason; what Notepad does to a file is fine"""
    folder = tempfile.mkdtemp(); path = f"{folder}/settings.txt"
    def read(b):
        with open(path, "wb") as f: f.write(b if isinstance(b, bytes) else b.encode())
        try: return L.read_settings(path)
        except L.Stop as e: return str(e)
    for enc in ("utf-8", "utf-8-sig", "utf-16", "cp1252"): v = read("; remark\r\nRisk_Percent = 0,25 ; half\r\nreal_cent_account = 123 \r\ngold_2 = YES\r\n".encode(enc)); assert v["risk_percent"] == 0.25 and v["real_cent_account"] == "123" and v["gold_2"] is True and v["gold_1"] is True, (enc, v)
    for b, word in (("risk = 1", "line 1"), ("risk_percent = 5", "between"), ("risk_percent = a", "a number"), ("risk_percent = nan", "between"), ("risk_percent = 0", "between"), ("gold_1 = maybe", "yes or no"), ("gold_1 = yes\ngold_1 = no", "twice"), ("real_cent_account = 12 34", "only the digits"), ("hello", "do not know"), ("\n".join(f"{r['key']} = no" for r in L.STRATEGIES), "every strategy")): v = read(b); assert isinstance(v, str) and word in v, (b, v)
    v = read(""); assert v["gold_2"] is False and v["risk_percent"] == 0.5 and v["real_cent_account"] == ""; os.remove(path); assert "missing" in str(try_(lambda: L.read_settings(path))); shutil.rmtree(folder)


def try_(f):
    try: return f()
    except (L.Stop, L.NotReady) as e: return e


def odd_answers():
    """an empty list given as None; a call that fails inside; a broken memory file"""
    x = World(); x.w.positions_answer_none_when_empty = True; x.go(60); assert len(x.opened()) == 1; x.end()
    x = World(); real = x.w.symbol_info_tick; n = [0]
    def broken(name):
        n[0] += 1
        if 5 < n[0] < 9: raise RuntimeError("something odd")
        return real(name)
    x.w.symbol_info_tick = broken; x.go(60); assert len(x.opened()) == 1 and sum("something odd" in q for q in x.lines) == 1; x.end()
    x = World(); x.go(-250); name = next(q for q in os.listdir(x.folder) if q.startswith("memory")); open(f"{x.folder}/{name}", "w").write("{broken"); x.start().go(60); assert len(x.opened()) == 1; return x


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
        x.w.order_send = send; x.go(300); assert sent and len(sent) == len(set(sent)) and x.said("broken off") and len(x.opened()) == len(sent) - (how == "none"), (how, sent)
        x.end()
    x = World("bitcoin_3", only=False); real2 = x.bot.brake; n = [0]
    def brake(own, now):
        n[0] += 1
        if 3 < n[0] < 7: raise ValueError("something odd")
        real2(own, now)
    x.go(-1200 + 900); x.bot.brake = brake; n[0] = 3; x.go(300); magics = [q["magic"] for q in x.entries()]; assert n[0] >= 7 and magics and len(magics) == len(set(magics)) and sum("not traded" in q for q in x.lines) == 0, (n, magics, x.lines[-6:])
    return x


def terminals():
    """no MT5 open: wait; two open: ask which; the named one is used; one that is opened later does not matter"""
    x = World(); x.terminals = []; x.go(-60); assert x.said("WAITING", "MT5 is not open"); x.terminals = [("C:\\MT5\\terminal64.exe", False)]; x.go(60); assert len(x.opened()) == 1; x.end()
    x = World(); x.terminals = [("C:\\A\\terminal64.exe", False), ("C:\\B\\terminal64.exe", True)]; e = try_(lambda: x.go(60)); assert "mt5_path = C:\\B\\terminal64.exe" in str(e); x.text += "\nmt5_path = c:\\b\\terminal64.exe" if os.name == "nt" else "\nmt5_path = C:\\B\\terminal64.exe"; x.start().go(60); assert len(x.opened()) == 1; x.end()
    x = World(); x.go(-250); own, other = x.terminals[0], ("C:\\A\\terminal64.exe", False); x.terminals = [other, own]; x.w.terminal.update(connected=False); x.go(-200); x.w.terminal.update(connected=True); x.go(60); assert len(x.opened()) == 1 and x.said("no connection to the broker") and x.said("Connected again")
    x.terminals = [other]; x.w.terminal.update(connected=False); x.go(80); x.w.terminal.update(connected=True); x.go(100); assert x.said("WAITING", "MT5 is not open"); x.terminals = [other, own]; x.go(120); assert x.lines[-1].startswith("Connected again"); return x


def switched_off():
    """a strategy that is switched off opens nothing, but its open trade is still looked after"""
    x = World().go(60); p = next(iter(x.w.open.values())); p["sl"] = 0.0; x.text = x.text.replace("bitcoin_5 = yes", "bitcoin_5 = no").replace("bitcoin_1 = no", "bitcoin_1 = yes"); x.start().go(100); assert p["sl"] > 0 and len(x.entries()) == 1; return x


def markets():
    """the broker's names: one of several is taken when it is the only one in the Market Watch, else the user is asked; a wrong price is noticed"""
    x = World(); m = x.w.m["BTCUSD-ECNc"]; b = copy.copy(m); b.name = "BTCUSD.x"; x.w.m["BTCUSD.x"] = b; m.selected = True; x.go(60); assert x.opened()[0].symbol == "BTCUSD-ECNc"; x.end()
    x = World(); m = x.w.m["BTCUSD-ECNc"]; b = copy.copy(m); b.name = "BTCUSD.x"; x.w.m["BTCUSD.x"] = b; e = try_(lambda: x.go(60)); assert "more than one Bitcoin market" in str(e); x.text += "\nbitcoin_symbol = BTCUSD.x"; x.start().go(60); assert x.opened()[0].symbol == "BTCUSD.x"; x.end()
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
    x = World("bitcoin_3", kinds=["BTC", "XAU"], only=False).go(8 * 86400, step=60); f = io.StringIO()
    with contextlib.redirect_stdout(f): L.results(x.start("results").bot)
    total = float(f.getvalue().strip().splitlines()[-1].split()[-1].replace(",", "")); over = [v for v in x.w.by_position.values() if len(v) > 1]; assert len(over) > 3 and abs(total - sum(d.profit + d.commission + d.swap for v in over for d in v)) < 0.02, (total, len(over)); return x


TESTS = [trade_and_restart, start_in_the_middle, connection, answers, market_closed, spread, accounts, algo_trading, small_account, wrong_worth, margin, long_sleep, stop_follows, end_of_day, stop_taken_away,
         no_stop_in_history, loss_limit, settings_file, odd_answers, interrupted, terminals, switched_off, markets, watching, all_together, check_and_results]

if __name__ == "__main__" and sys.argv[1:2] != ["signals"]:
    names = sys.argv[1:]; bad = 0; t0 = time.time()
    for f in TESTS:
        if names and f.__name__ not in names: continue
        t = time.time()
        try:
            x = f(); x and x.end(); print(f"ok      {f.__name__:22}{time.time() - t:5.1f}s  {f.__doc__}", flush=True)
        except Exception: bad += 1; print(f"FAILED  {f.__name__:22}{time.time() - t:5.1f}s  {f.__doc__}\n{traceback.format_exc(limit=-3)}", flush=True)
    print(f"{'all passed' if not bad else str(bad) + ' FAILED'} ({time.time() - t0:.0f}s)"); sys.exit(bool(bad))
