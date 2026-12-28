"""A stand-in for the MetaTrader5 package, for the tests of mirador.py: MT5's functions on one side, a broker on the other.

The names of the fields and the odd rules of the calls were read off the real package 5.0.6231 (Windows, under Wine): volume must be a
float, numpy numbers are refused, a comment has at most 29 characters, every call answers None when there is no connection. What the
real package lets pass without a word (an unknown name in a request, say) is an error here, so that a slip in the program shows.

Prices are elements: a time when the element is known (ms, server time), its bid path open/high/low/close (hundredths) and its spread.
A gold tick is an element with one price; a Bitcoin second is one with four, read as open, nearer extreme, farther extreme, close.
The broker checks stop and target of every open trade on every price, before the program can react, and fills at that price.

Bad moments that a test can switch on (all off at first): pipe: MT5 is open but has no link for Python (the real initialize() would START MT5, here it is counted
in starts); no_ipc: no connection; slow: for so many seconds after a connection bars have a hole and the lists of deals are empty (lazy: bars so many seconds after the
first question for them); gone: markets that MT5 knows nothing of (when they come back, their bars have a hole of their own); fail: the next calls of a function answer nothing; takes: the only filling type the broker accepts,
whatever it announces; ticks: "none" or "empty" when MT5 gives no list of single prices, or a time (ms): it has none from before; and the odd answers to an order in order_send."""
import math
from collections import namedtuple
import numpy as np, numba as nb

#: field names of the real package (dir() of its result types)
FIELDS = dict(
    AccountInfo="""login trade_mode leverage limit_orders margin_so_mode trade_allowed trade_expert margin_mode currency_digits fifo_close balance credit profit equity margin margin_free margin_level
margin_so_call margin_so_so margin_initial margin_maintenance assets liabilities commission_blocked name server currency company""",
    TerminalInfo="""community_account community_connection connected dlls_allowed trade_allowed tradeapi_disabled email_enabled ftp_enabled notifications_enabled mqid build maxbars codepage ping_last
community_balance retransmission company name language path data_path commondata_path""",
    SymbolInfo="""custom chart_mode select visible session_deals session_buy_orders session_sell_orders volume volumehigh volumelow time digits spread spread_float ticks_bookdepth trade_calc_mode trade_mode
start_time expiration_time trade_stops_level trade_freeze_level trade_exemode swap_mode swap_rollover3days margin_hedged_use_leg expiration_mode filling_mode order_mode order_gtc_mode
option_mode option_right bid bidhigh bidlow ask askhigh asklow last lasthigh lastlow volume_real volumehigh_real volumelow_real option_strike point trade_tick_value trade_tick_value_profit
trade_tick_value_loss trade_tick_size trade_contract_size trade_accrued_interest trade_face_value trade_liquidity_rate volume_min volume_max volume_step volume_limit swap_long swap_short
margin_initial margin_maintenance session_volume session_turnover session_interest session_buy_orders_volume session_sell_orders_volume session_open session_close session_aw
session_price_settlement session_price_limit_min session_price_limit_max margin_hedged price_change price_volatility price_theoretical price_greeks_delta price_greeks_theta
price_greeks_gamma price_greeks_vega price_greeks_rho price_greeks_omega price_sensitivity basis category currency_base currency_profit currency_margin bank description exchange formula isin
name page path""",
    Tick="""time bid ask last volume time_msc flags volume_real""",
    TradePosition="""ticket time time_msc time_update time_update_msc type magic identifier reason volume price_open sl tp price_current swap profit symbol comment external_id""",
    TradeOrder="""ticket time_setup time_setup_msc time_done time_done_msc time_expiration type type_time type_filling state magic position_id position_by_id reason volume_initial volume_current price_open sl
tp price_current price_stoplimit symbol comment external_id""",
    TradeDeal="""ticket order time time_msc type entry magic position_id reason volume price commission swap profit fee symbol comment external_id""",
    OrderSendResult="""retcode deal order volume price bid ask comment request_id retcode_external request""",
    OrderCheckResult="""retcode balance equity profit margin margin_free margin_level comment request""",
)
T = {k: namedtuple(k, v.split()) for k, v in FIELDS.items()}
RATES = np.dtype([("time", "<i8"), ("open", "<f8"), ("high", "<f8"), ("low", "<f8"), ("close", "<f8"), ("tick_volume", "<u8"), ("spread", "<i4"), ("real_volume", "<u8")])
TICKS = np.dtype([("time", "<i8"), ("bid", "<f8"), ("ask", "<f8"), ("last", "<f8"), ("volume", "<u8"), ("time_msc", "<i8"), ("flags", "<u4"), ("volume_real", "<f8")])
SECONDS = {1: 60, 2: 120, 3: 180, 5: 300, 10: 600, 15: 900, 30: 1800, 16385: 3600, 16388: 14400, 16408: 86400}
OK, NO_IPC, BAD = (1, "Success"), (-10004, "No IPC connection"), (-2, "Invalid arguments")


def make(kind, **k):
    """A result of the real shape. A field the stand-in does not know is None: using it fails loudly."""
    assert set(k) <= set(T[kind]._fields), set(k) - set(T[kind]._fields); return T[kind](**{f: k.get(f) for f in T[kind]._fields})


@nb.njit(cache=True)
def first_hit(o, h, l, c, sp, i, j, side, stop, target):
    """First element of i..j-1 on which the broker closes the trade: (element, price, 4 stop / 5 target), all in hundredths. 0 = no stop / no target."""
    for q in range(i, j):
        lo_first = (o[q] - l[q]) <= (h[q] - o[q])
        for k in range(4):
            p = o[q] if k == 0 else (l[q] if lo_first else h[q]) if k == 1 else (h[q] if lo_first else l[q]) if k == 2 else c[q]
            if side < 0: p += sp[q]
            if stop > 0 and (p - stop) * side <= 0: return q, p, 4
            if target > 0 and (p - target) * side >= 0: return q, p, 5
    return -1, 0, 0


@nb.njit(cache=True)
def first_better(c, sp, i, j, side, best):
    """First element of i..j-1 whose last price is better for the trade than best (hundredths), else j."""
    for q in range(i, j):
        if ((c[q] + (sp[q] if side < 0 else 0)) - best) * side > 0: return q
    return j


class Market:
    """The prices of one symbol, and its contract."""

    def __init__(self, name, t, known, o, h, l, c, sp, old, **spec):
        """t: server ms of each element, known: server ms from which on it can be seen; old: one-minute BID bars (DataFrame, server time) before the first element"""
        self.name, self.t, self.known, self.o, self.h, self.l, self.c, self.sp = name, t, known, o, h, l, c, sp; self.selected = False; self.bars = {}; self.start = {}
        self.spec = dict(digits=2, point=0.01, trade_tick_size=0.01, trade_contract_size=1.0, volume_min=0.01, volume_max=1000.0, volume_step=0.01, trade_stops_level=0, trade_freeze_level=0,
                         trade_mode=4, trade_exemode=2, filling_mode=2, currency_profit="USD", currency_base=name[:3], currency_margin="USD", swap_mode=6, swap_rollover3days=3, commission=0.0, yearly=0.0, leverage=100.0); self.spec.update(spec)
        for chart, sec in SECONDS.items():
            b = t // (sec * 1000); s = np.r_[0, np.flatnonzero(np.diff(b)) + 1]; e = np.r_[s[1:], len(t)]; new = np.zeros(len(s), RATES); new["time"] = b[s] * sec; new["spread"] = np.minimum.reduceat(sp, s)
            new["open"] = o[s] / 100; new["high"] = np.maximum.reduceat(h, s) / 100; new["low"] = np.minimum.reduceat(l, s) / 100; new["close"] = c[e - 1] / 100
            x = old[old.index.values.astype("datetime64[s]").astype(np.int64) < new["time"][0]]; q = x.index.values.astype("datetime64[s]").astype(np.int64) // sec; g = np.r_[0, np.flatnonzero(np.diff(q)) + 1] if len(q) else np.zeros(0, int)
            was = np.zeros(len(g), RATES)
            if len(g): was["time"] = q[g] * sec; was["open"] = x.open.values[g]; was["high"] = np.maximum.reduceat(x.high.values, g); was["low"] = np.minimum.reduceat(x.low.values, g); was["close"] = x.close.values[np.r_[g[1:], len(q)] - 1]
            if len(was) and len(s) and old.index.values.astype("datetime64[s]").astype(np.int64)[-1] >= new["time"][0]:                       # the first bar began before the first element
                y = old[old.index.values.astype("datetime64[s]").astype(np.int64) >= new["time"][0]]; new["open"][0] = y.open.values[0]; new["high"][0] = max(new["high"][0], y.high.max()); new["low"][0] = min(new["low"][0], y.low.min()); self.start[chart] = (float(y.open.values[0]), float(y.high.max()), float(y.low.min()))
            self.bars[chart] = np.concatenate([was, new]); self.start[chart, "n"] = len(was); self.start[chart, "s"] = s

    def seen(self, now): return int(np.searchsorted(self.known, now, side="right"))          # elements that are known at this moment

    def quote(self, now):
        i = self.seen(now) - 1
        return None if i < 0 else (int(self.t[i]), int(self.c[i]) / 100, int(self.c[i] + self.sp[i]) / 100)

    def ticks(self, a, b, now):
        """Every single price from a to b (ms) that is known now, in the order in which the broker goes through them (see first_hit)."""
        i, j = int(np.searchsorted(self.t, a)), min(int(np.searchsorted(self.t, b, side="right")), self.seen(now)); j = max(i, j); one = self.h is self.o
        o, h, l, c, sp, t = (v[i:j].astype(np.int64) for v in (self.o, self.h, self.l, self.c, self.sp, self.t)); near = o - l <= h - o; p = o[:, None] if one else np.stack([o, np.where(near, l, h), np.where(near, h, l), c], 1); n = p.shape[1]
        r = np.zeros(p.size, TICKS); r["time_msc"] = np.repeat(t, n); r["time"] = r["time_msc"] // 1000; r["bid"] = p.ravel() / 100; r["ask"] = (p + sp[:, None]).ravel() / 100; r["flags"] = 6; return r

    def rates(self, chart, now, count):
        """The newest bars as they are at this moment: the running bar holds only what is known already."""
        i = self.seen(now)
        if i == 0: return None
        n, s = self.start[chart, "n"], self.start[chart, "s"]; k = int(np.searchsorted(s, i - 1, side="right")) - 1; r = self.bars[chart][max(0, n + k + 1 - count):n + k + 1].copy(); a = s[k]
        hi, lo = int(self.h[a:i].max()) / 100, int(self.l[a:i].min()) / 100
        if k == 0 and chart in self.start: hi = max(hi, self.start[chart][1]); lo = min(lo, self.start[chart][2])
        r["high"][-1] = hi; r["low"][-1] = lo; r["close"][-1] = int(self.c[i - 1]) / 100; return r


class Clock:
    """The program's clock during a test: it moves only when the test or the program lets it."""
    def __init__(self, broker): self.b = broker
    def time(self): return self.b.now / 1000 - self.b.ahead
    def monotonic(self): return self.b.now / 1000 - 1.7e9
    def sleep(self, s): self.b.advance(self.b.now + int(round(s * 1000)))
    def localtime(self):
        import time
        return time.gmtime(self.time())


class Package:
    """What one Python process sees of MT5. Every process has a package of its own: what a program changes in it concerns no other program."""
    def __init__(self, world): self.world = world
    def __getattr__(self, name): return getattr(self.world, name)


class FakeMT5:
    """MT5 and the broker. Money is in the account's currency (cents of a dollar on a USC account)."""

    def __init__(self, markets, now, balance=1_000_000.0, currency="USC", login=12345678, trade_mode=2, margin_mode=2, latency=200, ahead=7200):
        self.m = {k.name: k for k in markets}; self.now = int(now); self.balance = float(balance); self.currency = currency; self.login = login; self.trade_mode = trade_mode; self.margin_mode = margin_mode; self.latency = latency; self.ahead = ahead
        self.money = 100.0 if currency in ("USC", "EUC", "GBC") else 1.0; self.linked = False; self.error = OK; self.open = {}; self.orders = []; self.deals = []; self.ticket = 1000; self.clock = Clock(self)
        self.terminal = dict(connected=True, trade_allowed=True, tradeapi_disabled=False, community_account=False, name="MetaTrader 5", company="Stand-in", build=6411); self.account = dict(trade_allowed=True, trade_expert=True, server="Stand-in-Live", company="Stand-in")
        self.sent = []; self.answer = {}; self.no_ipc = lambda now: False; self.closed = lambda now, symbol: False; self.none_when_empty = False; self.drop_order_sl = False; self.worth = {}; self.by_position = {}; self.later = None
        self.credit = 0.0; self.deals.append(make("TradeDeal", ticket=1, order=0, time=self.now // 1000 - 30 * 86400, time_msc=self.now - 30 * 86400000, type=2, entry=0, magic=0, position_id=0, reason=0, volume=0.0, price=0.0, commission=0.0, swap=0.0, profit=self.balance, fee=0.0, symbol="", comment="Deposit"))
        self.pipe = lambda now: True; self.starts = 0; self.slow = 0; self.lost = None; self.hole = (0, 0); self.fail = {}; self.takes = None; self.gone = set(); self.lazy = False; self.asked = {}; self.left = {}; self.gaps = {}; self.ticks = 0

    # ---- the broker
    def value(self, m, side, lots, a, b): return round(side * (b - a) * m.spec["trade_contract_size"] * lots * self.money, 2)

    def advance(self, to):
        """Lets time pass: stops, targets and the overnight charge."""
        to = int(to)
        while self.now < to:
            midnight = (self.now // 86400000 + 1) * 86400000; step = min(to, midnight); hits = []
            if self.later:
                if self.later[0] <= self.now: r = self.later[1]; self.later = None; self.carry_out(r)
                else: step = min(step, self.later[0])
            for p in self.open.values():
                m = self.m[p["symbol"]]; q, price, reason = first_hit(m.o, m.h, m.l, m.c, m.sp, m.seen(self.now), m.seen(step), p["side"], round(p["sl"] * 100), round(p["tp"] * 100))
                if q >= 0: hits.append((int(m.known[q]), p["ticket"], price / 100, reason, int(m.t[q])))
            for at, ticket, price, reason, t in sorted(hits): self.finish(self.open[ticket], self.open[ticket]["volume"], price, reason, t)
            self.now = step
            if self.now % 86400000 == 0:
                for p in self.open.values(): p["swap"] -= p["price"] * self.m[p["symbol"]].spec["yearly"] / 365 * p["volume"] * self.m[p["symbol"]].spec["trade_contract_size"] * self.money

    def deal(self, **k):
        self.ticket += 1; d = make("TradeDeal", ticket=self.ticket, fee=0.0, time_msc=k.pop("t"), **k); d = d._replace(time=d.time_msc // 1000); self.deals.append(d); self.by_position.setdefault(d.position_id, []).append(d); self.balance += d.profit + d.commission + d.swap; return d

    def finish(self, p, lots, price, reason, t, comment="", magic=None):
        m = self.m[p["symbol"]]; part = lots / p["volume"]; swap = round(p["swap"] * part, 2); p["swap"] -= swap
        self.deal(t=t, type=1 if p["side"] > 0 else 0, entry=1, magic=p["magic"] if magic is None else magic, position_id=p["identifier"], reason=reason, volume=lots, price=price, commission=-round(m.spec["commission"] * lots * m.spec["trade_contract_size"] * self.money, 2),
                  swap=swap, profit=self.value(m, p["side"], lots, p["price"], price), symbol=p["symbol"], comment=comment)
        p["volume"] = round(p["volume"] - lots, 8)
        if p["volume"] < 1e-9: del self.open[p["ticket"]]

    def floating(self):
        s = 0.0
        for p in self.open.values(): m = self.m[p["symbol"]]; _, bid, ask = m.quote(self.now); s += self.value(m, p["side"], p["volume"], p["price"], bid if p["side"] > 0 else ask) + p["swap"]
        return s

    def used_margin(self): return sum(self.m[p["symbol"]].spec["trade_contract_size"] * p["volume"] * p["price"] / self.m[p["symbol"]].spec["leverage"] * self.money for p in self.open.values())

    # ---- MT5's functions
    def initialize(self, path=None, **k):
        assert isinstance(path, str) and set(k) <= {"timeout", "portable", "login", "password", "server"}, k; assert not {"login", "password", "server"} & set(k), "the program must never log in"
        if not self.pipe(self.now): self.starts += 1                            # the real one starts terminal64.exe here
        self.linked = not self.no_ipc(self.now); self.error = OK if self.linked else (-10005, "IPC timeout")
        if self.linked and self.terminal["connected"] and self.lost is not None: self.hole = (self.lost, self.now); self.lost = None
        return self.linked

    def failing(self, what):
        """True when this call answers nothing, as a test wants it."""
        n = self.fail.get(what, 0); self.fail[what] = n - 1; return n > 0

    def loading(self, hole, *bars): return self.now < (self.asked.setdefault((hole, *bars), self.now) if self.lazy and bars else hole[1]) + self.slow * 1000

    def shutdown(self): self.linked = False; self.error = OK; return True
    def last_error(self): return self.error

    def up(self):
        if self.no_ipc(self.now): self.linked = False
        if (not self.linked or not self.terminal["connected"]) and self.lost is None: self.lost = self.now
        elif self.linked and self.terminal["connected"] and self.lost is not None: self.hole = (self.lost, self.now); self.lost = None
        for name in self.gone: self.left.setdefault(name, self.now)
        for name in [n for n in self.left if n not in self.gone]: self.gaps[name] = (self.left.pop(name), self.now)          # a market that was away has its own hole
        self.error = OK if self.linked else NO_IPC; return self.linked

    def terminal_info(self): return make("TerminalInfo", **self.terminal) if self.up() else None

    def account_info(self):
        if not self.up(): return None
        e = self.balance + self.credit + self.floating(); g = self.used_margin(); return make("AccountInfo", credit=self.credit, login=self.login, trade_mode=self.trade_mode, leverage=100, margin_mode=self.margin_mode, currency=self.currency, currency_digits=2, balance=round(self.balance, 2), equity=round(e, 2), profit=round(e - self.balance - self.credit, 2), margin=round(g, 2), margin_free=round(e - g, 2), name="A. Person", **self.account)

    def info(self, m):
        _, bid, ask = m.quote(self.now) or (0, 0.0, 0.0); s = m.spec; v = self.worth.get(m.name, 1.0) * s["trade_tick_size"] * s["trade_contract_size"] * self.money
        return make("SymbolInfo", name=m.name, visible=m.selected, select=m.selected, bid=bid, ask=ask, spread=int(round((ask - bid) / s["point"])), trade_tick_value=v, trade_tick_value_loss=v, trade_tick_value_profit=v,
                    **dict(dict(swap_long=-s["yearly"] * 36000 / 365, swap_short=-s["yearly"] * 36000 / 365), **{k: v for k, v in s.items() if k not in ("commission", "yearly", "leverage")}))

    def symbols_get(self, group=None):
        if not self.up() or self.failing("symbols_get"): return None
        assert group and group.startswith("*") and group.endswith("*"); out = tuple(self.info(m) for m in self.m.values() if group.strip("*") in m.name and m.name not in self.gone); return None if not out and self.none_when_empty else out

    def symbol_select(self, name, on=True):
        if not self.up() or self.failing("symbol_select"): return False
        if name not in self.m or name in self.gone: self.error = (-1, "Terminal: Call failed"); return False
        self.m[name].selected = on; return True

    def symbol_info(self, name): return self.info(self.m[name]) if self.up() and not self.failing("symbol_info") and name in self.m and name not in self.gone else None

    def symbol_info_tick(self, name):
        if not self.up() or name not in self.m or name in self.gone or not self.m[name].selected: return None
        q = self.m[name].quote(self.now); return make("Tick", time=q[0] // 1000, time_msc=q[0], bid=q[1], ask=q[2], last=0.0, volume=0, flags=6, volume_real=0.0) if q else make("Tick", time=0, time_msc=0, bid=0.0, ask=0.0, last=0.0, volume=0, flags=0, volume_real=0.0)

    def copy_rates_from_pos(self, name, chart, start, count):
        assert type(chart) is int and type(start) is int and type(count) is int and start == 0 and count > 0, (chart, start, count)
        if not self.up() or name not in self.m or name in self.gone or not self.m[name].selected: return None
        x = self.m[name].rates(chart, self.now, count)
        for hole in (self.hole, self.gaps.get(name, (0, 0))):                              # MT5 gives what it has: the bars from before the break and the ones since, nothing in between
            if x is None or not self.loading(hole, name, chart): continue
            a, b = hole[0] // 1000, hole[1] // 1000; sec = SECONDS[chart]; x = x[(x["time"] <= a) | (x["time"] + sec > b)]; old = (x["time"] <= a) & (x["time"] + sec > a)
            if old.any() and a < b: y = self.m[name].rates(chart, hole[0], 1); x[np.flatnonzero(old)[-1]] = y[-1] if len(y) and y["time"][-1] == x["time"][old][-1] else x[np.flatnonzero(old)[-1]]
        return x

    def copy_ticks_range(self, name, a, b, flags):
        assert type(a) is int and type(b) is int and a < b and flags == -1, (a, b, flags)
        if not self.up() or name not in self.m or name in self.gone or self.ticks == "none": return None
        x = self.m[name].ticks(max(a * 1000, 0 if self.ticks == "empty" else self.ticks), b * 1000, self.now)
        for hole in (self.hole, self.gaps.get(name, (0, 0))):
            if self.loading(hole, name, "ticks"): x = x[(x["time_msc"] <= hole[0]) | (x["time_msc"] >= hole[1])]
        return x[:0] if self.ticks == "empty" else x

    def positions_get(self, **k):
        if not self.up(): return None
        assert not k; out = []
        for p in self.open.values():
            m = self.m[p["symbol"]]; _, bid, ask = m.quote(self.now); now = bid if p["side"] > 0 else ask
            out.append(make("TradePosition", ticket=p["ticket"], identifier=p["identifier"], time=p["t"] // 1000, time_msc=p["t"], type=0 if p["side"] > 0 else 1, magic=p["magic"], reason=3, volume=p["volume"], price_open=p["price"], sl=p["sl"], tp=p["tp"], price_current=now, swap=round(p["swap"], 2), profit=self.value(m, p["side"], p["volume"], p["price"], now), symbol=p["symbol"], comment=p["comment"], external_id=""))
        return None if not out and self.none_when_empty else tuple(out)

    def history_orders_get(self, *a, position=None):
        assert not a and type(position) is int; return None if not self.up() else () if self.loading(self.hole) else tuple(o for o in self.orders if o.position_id == position)

    def history_deals_get(self, *a, position=None):
        if not self.up(): return None
        if self.loading(self.hole): return ()
        if position is not None: assert not a and type(position) is int; return tuple(self.by_position.get(position, ()))
        assert len(a) == 2 and all(type(v) is int for v in a) and a[0] < a[1], a; return tuple(d for d in self.deals if a[0] <= d.time <= a[1])

    def order_calc_profit(self, kind, name, lots, a, b):
        assert kind in (0, 1) and all(type(v) is float for v in (lots, a, b)), (kind, lots, a, b); return self.value(self.m[name], 1 if kind == 0 else -1, lots, a, b) if self.up() else None

    def order_calc_margin(self, kind, name, lots, a):
        assert kind in (0, 1) and all(type(v) is float for v in (lots, a)), (kind, lots, a); s = self.m[name].spec; return round(lots * s["trade_contract_size"] * a / s["leverage"] * self.money, 2) if self.up() else None

    def shape(self, r):
        """The rules of the real package for a request; what is no use to it is an error here."""
        ints, floats = {"action", "magic", "order", "deviation", "type", "type_filling", "type_time", "expiration", "position", "position_by"}, {"volume", "price", "stoplimit", "sl", "tp"}
        for k, v in r.items():
            assert k in ints | floats | {"symbol", "comment"}, k
            if k in ints: assert type(v) is int and v >= 0, (k, v)
            elif k in floats: assert type(v) is float and math.isfinite(v), (k, v)
            else: assert type(v) is str and v.isascii(), (k, v)
        if len(r.get("comment", "")) > 29: self.error = (-2, 'Invalid "comment" argument'); return False
        return True

    def problem(self, r):
        """The broker's answer to a request that it does not carry out, else None."""
        if not self.terminal["trade_allowed"]: return 10027
        if not self.account["trade_allowed"]: return 10017
        if not self.account["trade_expert"]: return 10026
        m = self.m.get(r["symbol"])
        if m is None: return 10013
        s = m.spec
        if s["trade_mode"] == 0: return 10017
        if self.closed(self.now, m.name): return 10018
        t, bid, ask = m.quote(self.now); room = s["trade_stops_level"] * s["point"]; sl, tp = r.get("sl", 0.0), r.get("tp", 0.0)
        if r["action"] == 6:
            p = self.open.get(r["position"])
            if p is None: return 10036
            side = p["side"]
            if abs(sl - p["sl"]) < 1e-9 and abs(tp - p["tp"]) < 1e-9: return 10025
        else:
            side = 1 if r["type"] == 0 else -1; lots = r["volume"]
            if self.takes is not None and r["type_filling"] != self.takes: return 10030
            if self.takes is None and not (s["filling_mode"] & 1 and r["type_filling"] == 0 or s["filling_mode"] & 2 and r["type_filling"] == 1 or s["filling_mode"] == 0 and r["type_filling"] == 2): return 10030
            if lots < s["volume_min"] - 1e-9 or lots > s["volume_max"] + 1e-9 or abs(lots / s["volume_step"] - round(lots / s["volume_step"])) > 1e-6: return 10014
            if s["trade_exemode"] < 2 and abs(r["price"] - (ask if side > 0 else bid)) > r["deviation"] * s["point"] + 1e-9: return 10004              # a requote; market execution (2) fills at the price of the moment instead
            if "position" in r:
                p = self.open.get(r["position"])
                return 10036 if p is None else 10013 if p["side"] == side or lots > p["volume"] + 1e-9 else None
            if s["trade_mode"] != 4 and s["trade_mode"] != (1 if side > 0 else 2): return 10044 if s["trade_mode"] == 3 else 10017
            if lots * s["trade_contract_size"] * r["price"] / s["leverage"] * self.money > self.balance + self.credit + self.floating() - self.used_margin(): return 10019
        now = bid if side > 0 else ask                                          # a trade is closed at the bid (buy) or the ask (sell)
        for v in (sl, tp):
            if v and abs(v / s["trade_tick_size"] - round(v / s["trade_tick_size"])) > 1e-6: return 10016
        if sl and (now - sl) * side <= max(room, 0): return 10016
        if tp and (tp - now) * side <= max(room, 0): return 10016
        return None

    def order_check(self, r):
        if not self.up() or not self.shape(r): return None
        code = self.problem(r) or 0; return make("OrderCheckResult", retcode=code, comment="Done" if code == 0 else f"code {code}", balance=self.balance, equity=self.balance, profit=0.0, margin=0.0, margin_free=0.0, margin_level=0.0, request=None)

    def order_send(self, r):
        if not self.up() or not self.shape(r): return None
        self.advance(self.now + self.latency); self.sent.append((self.now, dict(r))); n = len(self.sent); odd = self.answer.get(n) or self.answer.get("all")
        if odd == "none": self.error = (-10005, "IPC timeout"); return None
        if odd == "none but done": self.carry_out(r); self.error = (-10005, "IPC timeout"); return None
        if type(odd) is tuple and odd[0] == "done later":                       # no answer in time, and the trade appears after a while
            self.later = (self.now + odd[1], dict(r)); return self.result(10012)
        if odd in ("cut", "cut but done"):                                      # what the real package does when the link breaks: this error now, "no IPC connection" until the next initialize()
            if odd == "cut but done": self.carry_out(r)
            self.linked = False; self.error = (-10002, "IPC recv failed"); return None
        if odd == "half": q = self.carry_out(dict(r, volume=round(r["volume"] / 2 // 0.01 * 0.01, 2))); return self.result(10010, q)
        code = odd if type(odd) is int else self.problem(r)
        if code: return self.result(code)
        d = self.carry_out(r); return self.result(10009, d)

    def result(self, code, d=None): return make("OrderSendResult", retcode=code, deal=d.ticket if d else 0, order=d.ticket if d else 0, volume=d.volume if d else 0.0, price=d.price if d else 0.0, bid=0.0, ask=0.0, comment="Request executed" if code == 10009 else f"answer {code}", request_id=1, retcode_external=0, request=None)

    def carry_out(self, r):
        if r["action"] == 6: self.open[r["position"]].update(sl=r["sl"], tp=r["tp"]); return None
        m = self.m[r["symbol"]]; t, bid, ask = m.quote(self.now); side = 1 if r["type"] == 0 else -1; price = ask if side > 0 else bid
        self.ticket += 1; no = self.ticket
        if "position" in r:
            p = self.open[r["position"]]; self.orders.append(make("TradeOrder", ticket=no, type=r["type"], sl=0.0, tp=0.0, position_id=p["identifier"], magic=r["magic"], symbol=m.name, volume_initial=r["volume"], price_open=price, comment=r.get("comment", "")))
            self.finish(p, r["volume"], price, 3, t, r.get("comment", ""), r["magic"]); return self.deals[-1]
        self.orders.append(make("TradeOrder", ticket=no, type=r["type"], sl=0.0 if self.drop_order_sl else r["sl"], tp=r["tp"], position_id=no, magic=r["magic"], symbol=m.name, volume_initial=r["volume"], price_open=price, comment=r["comment"], time_setup=t // 1000))
        self.open[no] = dict(ticket=no, identifier=no, symbol=m.name, side=side, volume=r["volume"], price=price, sl=r["sl"], tp=r["tp"], magic=r["magic"], comment=r["comment"], t=t, swap=0.0)
        return self.deal(t=t, type=r["type"], entry=0, magic=r["magic"], position_id=no, reason=3, volume=r["volume"], price=price, commission=-round(m.spec["commission"] * r["volume"] * m.spec["trade_contract_size"] * self.money, 2), swap=0.0, profit=0.0, symbol=m.name, comment=r["comment"])
