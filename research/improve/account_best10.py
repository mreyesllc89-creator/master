"""Account simulation of the ten presets of BEST10.md in 2026: all ten on ONE hedging account that starts with $10,000.
usage: account_best10.py [FOLDER]   -> results.json, positions_*.csv and account_2026.png in FOLDER (default research/results/best10/account; the picture needs matplotlib)
Run best10_ticks.py BTCUSD, best10_ticks.py BTCUSD 10 weekdays and best10_ticks.py XAUUSD first: they store every signal's own trade and the minute closes in LOMA_IMPROVE/res/best10_signals_*.npz.

Every preset is its own EA with one position at a time. When a signal comes and its preset is free, the lots are those of the EA's CalcLots: equity x RiskPercent / (loss of one lot at the first stop + CommissionPerLot), rounded
down to 0.01; under 0.01 lot no trade, and the preset stays free for its next signal; one step less at a time while the margin needs more than 95% of the free margin.
Equity = closed results + open positions at the price they could be closed at, the commission and the overnight charge so far included; it is looked at every minute, and the drops are measured on it.
Prices and costs: those of ticks_2026_*.csv. Bitcoin: Binance, one second, 20 USD spread, 20% a year overnight. Gold: Dukascopy's ticks, 0.15 USD spread and 0.60 USD commission per ounce, 6% a year overnight (both overnight charges
are assumed). One lot is 1 BTC (assumed) or 1 ounce of gold (VT's XAUUSD-ECNc as the account's owner reported it), leverage 1:100. No slippage, no swap-free days, no stop-out."""
import json, os, sys, numpy as np, pandas as pd
import core as K, best10 as Z
MIN = 60000; DAY = 1440 * MIN; ms = lambda t: int(pd.Timestamp(t).value // 10**6); ts = lambda v: str(pd.Timestamp(int(v), unit="ms"))[:16]
FIRST, LAST = "2026-01-01", "2026-12-16 02:00"; CONTRACT = dict(BTCUSD=1.0, XAUUSD=1.0); NAME = dict(BTCUSD="Bitcoin", XAUUSD="Gold"); LEVERAGE = dict(BTCUSD=100.0, XAUUSD=100.0); DEPOSIT = 10000.0


class Market:
    """the stored signals of a market (trade = what the preset makes of it when it is free) and its minute closes"""

    def __init__(self, sym, tag=""):
        z = np.load(f"{K.HERE}/res/best10_signals_{sym}{tag}.npz"); self.sym = sym; self.t = z["minute"] * MIN; self.p = z["close"]; self.half, self.comm, self.rate = float(z["half"]), float(z["commission"]), float(z["rate"])
        self.sig = pd.DataFrame({c: z[c] for c in ("no", "side", "entry_ms", "exit_ms", "entry_q", "exit_q", "entry_px", "exit_px", "sl0", "risk", "r", "net", "reason")}); self.sig["sym"] = sym
        for c in ("no", "side", "entry_ms", "exit_ms", "entry_q", "exit_q", "reason"): self.sig[c] = self.sig[c].astype(np.int64)

    def last(self, at):
        """row of the last finished minute at the moment(s) at"""
        return np.clip(np.searchsorted(self.t, np.asarray(at) - MIN, side="right") - 1, 0, None)

    def value(self, p, at):
        """result in USD of position p if it were closed at the last minute's close"""
        i = self.last(at); return p["units"] * (p["side"] * (self.p[i] - p["side"] * self.half - p["entry_px"]) - self.comm - p["entry_px"] * self.rate / 365.0 * (np.asarray(at) // DAY - p["entry_ms"] // DAY))

    def price(self, at): return self.p[self.last(at)]


def account(M, risk=0.5, start=FIRST, deposit=DEPOSIT, contract=CONTRACT, leverage=LEVERAGE, presets=None):
    """one run; M: {symbol: Market}; start: server time from which the EAs run; presets: only these (symbol, number)"""
    S = pd.concat([m.sig for m in M.values()]); S = S[S.entry_ms >= ms(start)]; S = S[[presets is None or v in presets for v in zip(S.sym, S.no)]] if presets is not None else S
    busy, held, taken, skipped = {}, [], [], []; most = cut = 0
    for q in S.sort_values(["entry_ms", "sym", "no"]).itertuples():
        if q.entry_q < busy.get((q.sym, q.no), -1): continue                                       # the preset still holds its last trade
        held = [p for p in held if p["exit_ms"] > q.entry_ms]; m = M[q.sym]; c = contract[q.sym]
        equity = deposit + sum(p["usd"] for p in taken if p["exit_ms"] <= q.entry_ms) + sum(M[p["sym"]].value(p, q.entry_ms) for p in held); used = sum(p["units"] * M[p["sym"]].price(q.entry_ms) / leverage[p["sym"]] for p in held)
        lots = size = np.floor(equity * risk / 100.0 / ((q.risk + m.comm) * c) / 0.01 + 1e-9) * 0.01; margin = c * q.entry_px / leverage[q.sym]
        while lots >= 0.01 - 1e-9 and lots * margin > 0.95 * (equity - used): lots -= 0.01
        if lots < 0.01 - 1e-9: skipped.append(dict(preset=f"{NAME[q.sym]} {q.no}", entry=ts(q.entry_ms), why="under 0.01 lot" if size < 0.01 - 1e-9 else "margin")); continue
        cut += lots < size - 1e-9; p = dict(sym=q.sym, no=q.no, side=q.side, entry_ms=q.entry_ms, exit_ms=q.exit_ms, entry_px=q.entry_px, exit_px=q.exit_px, sl0=q.sl0, risk=q.risk, r=q.net, reason=q.reason, lots=round(lots, 2), units=round(lots, 2) * c, equity=equity); p["usd"] = q.net * q.risk * p["units"]
        busy[q.sym, q.no] = q.exit_q; held.append(p); taken.append(p); most = max(most, len(held))
    grid = np.arange(ms(start) + MIN, ms(LAST) + MIN, MIN); e = np.full(len(grid), deposit); worth, need = np.zeros((2, len(grid))); T = pd.DataFrame(taken)
    for p in taken: i, j = np.searchsorted(grid, p["entry_ms"], side="right"), np.searchsorted(grid, p["exit_ms"]); m = M[p["sym"]]; e[i:j] += m.value(p, grid[i:j]); e[j:] += p["usd"]; w = p["units"] * m.p[m.last(grid[i:j])]; worth[i:j] += w; need[i:j] += w / leverage[p["sym"]]
    top = np.maximum.accumulate(np.maximum(e, deposit)); fall = (top - e) / top; low = int(fall.argmax()); before = e[:low + 1]; peak = int(before.argmax()) if before.max() >= deposit else 0; back = np.where(e[low:] >= top[low])[0]
    o = T.sort_values("exit_ms", kind="stable"); b = deposit + np.r_[0.0, np.cumsum(o.usd.values)]; end = float(b[-1]); assert abs(e[-1] - end) < 1e-6, (e[-1], end); w = T.usd[T.usd > 0].sum(); l = -T.usd[T.usd < 0].sum()
    day = np.r_[deposit, e[np.r_[np.where(np.diff((grid - 1) // DAY))[0], len(e) - 1]]]; mo = pd.to_datetime(grid - 1, unit="ms").values.astype("datetime64[M]"); last = np.r_[np.where(np.diff(mo.astype(int)))[0], len(e) - 1]; ends = e[last]; begin = np.r_[deposit, ends[:-1]]
    H = dict(start=start, risk_percent=risk, deposit=deposit, end=round(end, 2), result=round(end - deposit, 2), result_percent=round(100 * (end / deposit - 1), 2), trades=len(T), won_percent=round(100 * float((T.usd > 0).mean()), 1), pf=round(float(w / l), 3), total_R=round(float(T.r.sum()), 2), open_at_end=int((T.reason == 7).sum()),
             biggest_drop=dict(percent=round(100 * float(fall[low]), 2), usd=round(float(top[low] - e[low]), 2), top=ts(grid[peak]), low=ts(grid[low]), back_at_the_top=ts(grid[low + back[0]]) if len(back) else None), biggest_drop_closed_percent=round(100 * float(((np.maximum.accumulate(b) - b) / np.maximum.accumulate(b)).max()), 2),
             lowest_equity=round(float(e.min()), 2), worst_day_percent=round(100 * float((np.diff(day) / day[:-1]).min()), 2), best_day_percent=round(100 * float((np.diff(day) / day[:-1]).max()), 2), most_open=int(most), positions_worth_at_most_x_equity=round(float((worth / e).max()), 2), lowest_margin_level_percent=round(100 * float((e[need > 0] / need[need > 0]).min())), skipped=skipped, cut_for_margin=int(cut),
             overnight_charges_usd=round(float(sum(p["units"] * p["entry_px"] * M[p["sym"]].rate / 365.0 * (p["exit_ms"] // DAY - p["entry_ms"] // DAY) for p in taken)), 2), months={str(mo[i]): dict(result=round(float(v - u), 2), percent=round(100 * float(v / u - 1), 2), account=round(float(v), 2)) for i, u, v in zip(last, begin, ends)},
             presets=[dict(preset=f"{NAME[s]} {n}", trades=len(g), usd=round(float(g.usd.sum()), 2), lots=[float(g.lots.min()), float(g.lots.max())]) for (s, n), g in T.groupby(["sym", "no"])], markets={NAME[s]: dict(trades=len(g), usd=round(float(g.usd.sum()), 2), R=round(float(g.r.sum()), 2)) for s, g in T.groupby("sym")})
    return H, T, grid, e, 100 * fall


def same_as_published(M, T):
    """with every trade taken, the account's trades must be the published lists"""
    for s, m in M.items():
        L = pd.read_csv(f"{Z.OUT}/ticks_2026_{s}.csv", parse_dates=["entry", "exit"]); g = T[T.sym == s].sort_values(["entry_ms", "no"]); assert len(L) == len(g) and (L.preset.values == g.no.values).all() and (L.entry.values.astype("datetime64[s]").astype(np.int64) == g.entry_ms.values // 1000).all() and np.abs(L.result_R.values - g.r.values).max() <= 0.00051, s


class Listed(Market):
    """the main test's list (one-minute prices, costs of BEST10.md section 1) in the same form; it gives only the minute of an exit, so a trade counts as open until the end of that minute"""

    def __init__(self, sym):
        self.sym = sym; b = Z.minutes(sym); b = b[b.index >= Z.CUT]; self.t = b.index.values.astype("datetime64[ms]").astype(np.int64); self.p = b.close.values; bps, self.rate = K.COST[Z.SYM[sym]["cost"]]; self.comm = 0.0; self.half = 0.0; L = pd.read_csv(f"{Z.OUT}/trades_2026_{sym}.csv", parse_dates=["entry", "exit"]); t = lambda v: v.values.astype("datetime64[ms]").astype(np.int64); s = np.where(L.side == "buy", 1, -1)
        self.sig = pd.DataFrame(dict(no=L.preset, side=s, entry_ms=t(L.entry), exit_ms=t(L.exit) + MIN - 1, entry_q=t(L.entry), exit_q=t(L.exit), entry_px=L.entry_price, exit_px=L.exit_price, sl0=L.first_stop, risk=(L.entry_price - L.first_stop) * s, r=L.result_R, net=L.result_R, reason=1, sym=sym)); self.half = float(L.entry_price.mean()) * bps * K.BPS / 2


def compounded(e, x, r, risk):
    """closed trades only: every trade risks its share of the balance at its entry (e, x: minute of entry and exit; an entry is at the open of its minute). Result in percent, largest drop and its dates"""
    b = top = 1.0; at = {}; when = min(e); worst = (0.0, when, when); day = lambda v: str(np.datetime64(int(v), "m"))[:10]
    for t, closes, n in sorted([(t, 0, n) for n, t in enumerate(e)] + [(t, 1, n) for n, t in enumerate(x)]):
        if not closes: at[n] = b; continue
        b += at.pop(n) * risk / 100.0 * r[n]
        if b >= top: top = b; when = t
        elif 1 - b / top > worst[0]: worst = (1 - b / top, when, t)
    return dict(trades=len(r), result_percent=round(100 * float(b - 1), 1), biggest_drop_closed_percent=round(100 * float(worst[0]), 1), top=day(worst[1]), low=day(worst[2]))


def years_before():
    """what the account would have done with ten presets picked by the same rule at the start of each year (best10.py ways), looked at in that year: one-minute prices and costs of the main test, closed trades. 2026: the ten themselves"""
    Z.setup(); W = json.load(open(f"{Z.OUT}/ways.json"))[Z.RULE]; T = []; m = lambda v: v.values.astype("datetime64[m]").astype(np.int64)
    for s in Z.SYM:
        z = Z.load(s, "pre"); year = z["entry"].astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970
        for y in range(2020, 2026):
            v, ok = Z.scores(z, y, False)[0][Z.RULE]; k = (year == y) & np.isin(z["n"], Z.first(v, ok, Z.getter(z, Z.mins(y)))); w = next(a for a in W if (a["market"], a["year"]) == (s, y)); assert k.sum() == w["trades"] and abs(z["r"][k].sum() - w["sum"]) < 1e-6
            T.append(np.column_stack([np.full(k.sum(), y), z["entry"][k], z["exit"][k], z["r"][k]]))
        L = pd.read_csv(f"{Z.OUT}/trades_2026_{s}.csv", parse_dates=["entry", "exit"]); T.append(np.column_stack([np.full(len(L), 2026), m(L.entry), m(L.exit), L.result_R]))
    T = np.concatenate(T); run = lambda k, risk: compounded(*T[k, 1:].T, risk); old = T[:, 0] < 2026
    return {q: dict(years={int(y): run(T[:, 0] == y, float(q)) for y in range(2020, 2027)}, all_2020_to_2025=run(old, float(q)), all_2021_to_2025=run(old & (T[:, 0] > 2020), float(q))) for q in ("0.5", "1")}


def picture(R, C, path):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.dates as md
    INK, SOFT, GRID, LINE = "#191919", "#666666", "#e6e6e6", "#9c9c9c"; D = pd.Timestamp; plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.parse_math": False})
    f, (a, d) = plt.subplots(2, 1, figsize=(7.2, 7.6), dpi=200, sharex=True, gridspec_kw=dict(height_ratios=[2.5, 1], hspace=0.17), facecolor="#ffffff")
    for k, color, lw, z in (("1", "#8a8a8a", 1.1, 3), ("0.5", "#184f95", 1.7, 4)):                     # 0.5% is what the presets are set to; 1% is there to compare
        grid, e, fall = C[k]; t = pd.to_datetime(grid, unit="ms"); a.plot(t, e, color=color, lw=lw, zorder=z, solid_joinstyle="round"); a.plot(t[-1], e[-1], "o", ms=6, color=color, mec="#ffffff", mew=1, zorder=5); d.plot(t, -fall, color=color, lw=lw * 0.8, zorder=z); low = int(np.argmax(fall)); main = k == "0.5"
        a.annotate(f"{k}% risk\n${e[-1]:,.0f}", (t[-1], e[-1]), xytext=(9, 0), textcoords="offset points", va="center", color=INK, fontweight="bold")
        d.plot(t[low], -fall[low], "o", ms=5.5, color=color, mec="#ffffff", mew=1, zorder=6); d.annotate(f"-{fall[low]:.0f}%", (t[low], -5.2) if main else (t[low], -fall[low]), xytext=(0, 0 if main else -6), textcoords="offset points", ha="center", va="center" if main else "top", color=INK, fontweight="bold", zorder=7)
    a.axhline(DEPOSIT, color=LINE, lw=1, zorder=1); d.axhline(0, color=LINE, lw=1, zorder=1); a.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}"); d.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%" if v else "0"); a.set_xlim(D("2026-01-01"), D("2027-02-24")); a.set_xticks([D(2026, m, 1) for m in (1, 3, 5, 7, 9, 11)]); a.xaxis.set_major_formatter(md.DateFormatter("%b")); d.set_ylim(-1.38 * R["1"]["biggest_drop"]["percent"], 1.5)
    for x in (a, d):
        x.grid(axis="y", color=GRID, lw=1); x.set_axisbelow(True); x.tick_params(length=0, colors=SOFT); [v.set_visible(False) for v in x.spines.values()]
    d.set_title("Drop from the highest point so far", loc="left", fontsize=12, color=SOFT, pad=6)
    f.text(0.03, 0.96, f"$10,000 would have become ${R['0.5']['end']:,.0f}", fontsize=16, fontweight="bold", color=INK); f.text(0.03, 0.912, "Ten presets on one account in 2026, 0.5% or 1% at risk per trade, after costs.\nJanuary and November made all of it. Backtest, not MetaTrader.", fontsize=12.6, color=INK, va="center", linespacing=1.4)
    f.subplots_adjust(left=0.115, right=0.985, top=0.855, bottom=0.045); f.savefig(path, facecolor="#ffffff"); plt.close(f)


def main(out):
    B, G, W = Market("BTCUSD"), Market("XAUUSD"), Market("BTCUSD", "_weekdays"); M = dict(BTCUSD=B, XAUUSD=G); os.makedirs(out, exist_ok=True); R = {}; C = {}; P = {}
    for k in ("0.5", "1"): R[k], P[k], *C[k] = account(M, float(k))
    same_as_published(M, P["0.5"]); assert not R["0.5"]["skipped"] and not R["1"]["skipped"]
    for k, T in P.items(): pd.DataFrame(dict(preset=[f"{NAME[s]} {n}" for s, n in zip(T.sym, T.no)], entry=[ts(v) for v in T.entry_ms], side=np.where(T.side > 0, "buy", "sell"), lots=T.lots.map("{:.2f}".format), entry_price=T.entry_px.map("{:.2f}".format), first_stop=T.sl0.map("{:.2f}".format), exit=[ts(v) for v in T.exit_ms], exit_price=T.exit_px.map("{:.2f}".format), result_R=T.r.map("{:.3f}".format), result_usd=T.usd.map("{:.2f}".format), account_before=T.equity.map("{:.2f}".format))).to_csv(f"{out}/positions_{k}pct.csv", index=False)
    small = lambda h: {q: h[q] for q in ("start", "risk_percent", "end", "result_percent", "trades", "pf", "total_R", "biggest_drop", "lowest_equity", "open_at_end")} | dict(skipped=len(h["skipped"]), trades_by_market={q: v["trades"] for q, v in h["markets"].items()})
    starts = {k: [small(account(M, float(k), f"2026-{m:02d}-01")[0]) for m in range(1, 13)] for k in ("0.5", "1")}; only = {NAME[s]: {k: small(account({s: M[s]}, float(k))[0]) for k in ("0.5", "1")} for s in M}
    week = {k: {a: small(account(dict(BTCUSD=W, XAUUSD=G), float(k), a)[0]) for a in (FIRST, "2026-02-01")} for k in ("0.5", "1")}; main_test = {k: small(account({s: Listed(s) for s in M}, float(k))[0]) for k in ("0.5", "1")}; big = {"0.5": small(account(M, 0.5, contract=dict(CONTRACT, XAUUSD=100.0))[0])}
    assert sum(R["0.5"]["months"][v]["result"] for v in ("2026-01", "2026-11")) > R["0.5"]["result"]      # what the picture says
    lowest = {k: next((f"1:{v}" for v in (2, 5, 10, 20, 50, 100) if not (h := account(M, float(k), leverage=dict(LEVERAGE, BTCUSD=float(v)))[0])["skipped"] and not h["cut_for_margin"]), None) for k in ("0.5", "1")}; sizes = {f"{v:.0f}": small(account(M, 0.5, deposit=v)[0]) for v in (1000.0, 2000.0, 5000.0, 10000.0)}; old = years_before()
    J = dict(what="all ten presets on one hedging account, 1 January to 16 December 2026", costs="ticks_2026_*.csv", risk=R, start_in_each_month=starts, one_market_only=only, no_bitcoin_prices_on_weekends=week, prices_and_costs_of_the_main_test=main_test, gold_lot_of_100_ounces=big, other_deposits=sizes, bitcoin_leverage_from_which_no_trade_is_cut=lowest, picked_before_each_year=old); json.dump(J, open(f"{out}/results.json", "w"), indent=1)
    for k, h in R.items(): print(k, {q: v for q, v in h.items() if q not in ("months", "presets")}); print("   ", {m: (v["result"], v["account"]) for m, v in h["months"].items()}); print("   ", [(p["preset"], p["trades"], p["usd"], p["lots"]) for p in h["presets"]])
    for k, v in (("starts", starts), ("only", only), ("no weekend prices", {f"{k} {a}": h for k, v in week.items() for a, h in v.items()}), ("main test", main_test), ("100-ounce lot", big), ("deposits", sizes), ("Bitcoin leverage", lowest), ("picked before each year", {f"{q} {y}": w for q in old for y, w in [*old[q]["years"].items(), ("2020 to 2025", old[q]["all_2020_to_2025"]), ("2021 to 2025", old[q]["all_2021_to_2025"])]})): print(k); [print("   ", q) for q in ([*v.values()] if not isinstance(next(iter(v.values())), list) else [f"{a['start']} {j} {a['end']} {a['result_percent']}% drop {a['biggest_drop']['percent']}% trades {a['trades']} open {a['open_at_end']}" for j, w in v.items() for a in w])]
    try: picture(R, C, f"{out}/account_2026.png")
    except ImportError: print("matplotlib is not installed: no picture")


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(Z.OUT, "account"))
