"""Which time frame suits the Loma rules: the same settings on the 19 time frames of MetaTrader from M1 to D1, on Bitcoin and gold (CHARTS.md).
Rule, set before any result was seen: the time frames are ranked by what all settings together won per 1.00 lost (profit factor), after costs, on the trades entered before 2026, with the exit of the ten presets
(no target, the stop follows 1R behind the best price from +1R on). A time frame on which the average setting trades fewer than 6 times a year (the minimum of WIDE.md) is left out of the ranking and shown
below it. 2026 stands next to it and does not change the order. The first run took 400 settings; as third and fourth place on Bitcoin hung on the draw, the ranking now takes all 1,600 behind the ten.
usage: charts.py test                one-hour chart against the trades best10.py stored (needs its best10_*_pre.npz and best10_*_2026.npz in res/)
       charts.py run DRAW [MARKET]   400 settings (draw 1 to 4 of best10.py) on every time frame    -> LOMA_IMPROVE/res/charts_MARKET_DRAW.npz
       charts.py table               the ranking from all four draws                                 -> research/results/charts/ranking.csv, charts.json, charts.txt
       charts.py picture             the ten best of each market in one simple picture               -> research/results/charts/ranking.png
       charts.py sides               what the order hangs on, 400 settings: the strictest reading of a minute, VT Markets' gold cost, Bitcoin without weekends, stop limits, the best day of 2026 -> sides.txt
       charts.py others              M30 to H6 on the twelve related markets of WIDE.md, 400 settings   -> others.txt
LOMA_IMPROVE = working folder with the price tables of get_data.py (others: all markets, the rest: Bitcoin and gold); nothing in it goes to git."""
import json, os, sys, time
import numpy as np
import core as K, best10 as Z, wide as W
B = W.B; B.TF_MIN.update(M4=4, M6=6, M12=12, M20=20, H8=480, H12=720)
CHARTS = ("M1", "M2", "M3", "M4", "M5", "M6", "M10", "M12", "M15", "M20", "M30", "H1", "H2", "H3", "H4", "H6", "H8", "H12", "D1")
#: the two steps of the higher-timeframe filter; as in core.py and wide.py, the charts between them like their neighbours
W.HTF.update({c: K.HTF[c] for c in ("M1", "M2", "M3", "M5", "M10", "M15")}, M4=("M30", "H4"), M6=("H1", "H4"), M12=("H1", "H4"), M20=("H4", "D1"), H8=("D1", "W1"), H12=("D1", "W1"), D1=("W1", "W1"))
FIX = dict(sides=0, turn=0, hours=(0, 1440), weekend=0, hold=0, target="none", kind="R", ts=1.0, td=1.0, tp=0, skip_big=1)      # what the settings of the ten leave out
KINDS = ("exit of the ten", "the same without costs", "own exits"); FAR, WIDE = 1e9, 9.0                                       # no target; no stop is too wide (so no time frame loses signals to a limit)
M0 = (2006 - 1970) * 12; MONTHS = (2027 - 2006) * 12; CUT = W.mins(2026); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "charts")
_MK = {}


def market(name):
    if name not in _MK: _MK.clear(); mk = _MK[name] = W.Market(name); mk.cut = int(np.searchsorted(mk.t, CUT)); mk.mon = W.month(mk.t) - M0
    return _MK[name]


def exits(p, half, rate):
    """target mode, target in R, TP_Anticipation, MinRewardRisk, trailing (0 none, 1 R), its start and distance, half the round-trip cost, overnight charge"""
    ten = (1, FAR, 0.0, 0.0, 1, 1.0, 1.0); hump = p["tp_mode"] == 0
    return ten + (half, rate), ten + (0.0, 0.0), (0 if hump else 1, p["tp_rr"], p["anticip"], p["min_rr"] if hump else 0.0, 1 if p["trail_start"] else 0, p["trail_start"], p["trail_dist"], half, rate)


def simulate(mk, p, chart, at, kinds, widest=WIDE, f=W.play, usd=0.0):
    """trades of one setting: for every kind of exit those before 2026 (prices end on 31 December 2025) and those of 2026 (started without a position)"""
    d, i, side, ref, tref = mk.signals(dict(p, chart=chart, **FIX)); ref0 = W.REF.get(mk.name); pt = lambda v: round(v * at * ref0 / 0.01) * 0.01 / ref0 if ref0 else v * at; z = np.zeros(1); er = d["er"][i]; atr = d["atr"][i]; out = []
    for mode, rr, antic, least, kind, ts, td, half, rate in kinds:
        for a, b in ((0, mk.cut), (mk.cut, len(mk.o))):
            out.append(f(er, side, ref, tref, atr, pt(p["buf"]), pt(p["min_risk"]), widest, mk.o[:b], mk.h[:b], mk.l[:b], mk.c[:b], mk.day, mk.tod, mk.week, d["tb"], half, rate, mode, rr, antic, least, kind, ts, td, z, z, z, 0, 1440, 0, 0, a, usd))
    return side, out


def job(a):
    """one time frame of one market: trades, won and lost R of every setting by month and direction"""
    name, chart, draw = a; t0 = time.time(); mk = market(name); at = mk.atr_share(chart); P = K.settings(400, Z.SEEDS[draw - 1]); X = np.zeros((len(KINDS), len(P), MONTHS, 2, 3), np.float32)
    for n, p in enumerate(P):
        side, R = simulate(mk, p, chart, at, exits(p, mk.half, mk.rate))
        for q, r in enumerate(R):
            if not len(r): continue
            k = mk.mon[r[:, 1].astype(np.int64)] * 2 + (side[r[:, 0].astype(np.int64)] > 0); v = r[:, 3]
            X[q // 2, n] += np.stack([np.bincount(k, w, MONTHS * 2) for w in (np.ones(len(v)), np.maximum(v, 0), np.maximum(-v, 0))], -1).reshape(MONTHS, 2, 3)
    print(f"{name} {chart} draw {draw}: {int(X[0, :, :, :, 0].sum())} trades with the exit of the ten ({time.time() - t0:.0f}s)", flush=True); return X, at, len(mk.T["hi"])


def run(draw, names=("XAUUSD", "BTCUSD")):
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(4) as q:
        R = q.map(job, [(m, c, draw) for m in names for c in CHARTS], chunksize=1)
    for j, m in enumerate(names):
        L = R[j * len(CHARTS):(j + 1) * len(CHARTS)]; mk = market(m); np.savez_compressed(f"{K.HERE}/res/charts_{m}_{draw}.npz", x=np.stack([a[0] for a in L]), atr=[a[1] for a in L], bars=[a[2] for a in L], first=mk.t[0], last=mk.t[-1])


def test():
    """the one-hour chart with the limits of the ten (target 20R, widest stop 4.9%) must give the trades best10.py stored"""
    for m in W.REF:
        mk = market(m); at = mk.atr_share("H1"); z = np.load(f"{K.HERE}/res/best10_{m}_pre.npz"); A = np.load(f"{K.HERE}/res/best10_{m}_2026.npz")["A"]; n = 0
        for i, p in enumerate(Z.pool()[:100]):
            _, (a, b) = simulate(mk, p, "H1", at, [(1, Z.TP_RR, 0.0, 0.0, 1, 1.0, 1.0, mk.half, mk.rate)], round(Z.MAX_SL / 100 * W.REF[m] / 0.01) * 0.01 / W.REF[m]); k = z["n"] == i; q = A[A[:, 0] == i]
            assert len(a) == k.sum() and np.allclose(a[:, 3], z["r"][k], atol=1e-9) and (mk.t[a[:, 1].astype(np.int64)] == z["entry"][k]).all() and len(b) == len(q) and np.allclose(b[:, 3], q[:, 2], atol=1e-9); n += len(a) + len(b)
        print(f"{m}: {n} trades of the first 100 settings of the ten's draw are the same as stored")


def load(name, draw):
    """time frame, kind of exit, setting, month since January 2006, direction (0 sells, 1 buys), (trades, won, lost)"""
    z = np.load(f"{K.HERE}/res/charts_{name}_{draw}.npz"); return z["x"].astype(float), dict(atr=z["atr"], bars=z["bars"], first=int(z["first"]), last=int(z["last"]))


DRAWS = (1, 2, 3, 4); HALF = dict(XAUUSD=2016, BTCUSD=2022); NEW = (2026 - 2006) * 12                                       # first year of the second half of the history; first month of 2026
pf = lambda a: float(a[1] / a[2]) if a[2] > 0 else np.inf; mean = lambda a: float((a[1] - a[2]) / max(a[0], 1)); place = lambda v: (np.argsort(np.argsort(-np.asarray(v), kind="stable"), kind="stable") + 1).tolist()
show = lambda v: f"{v:.2f}" if np.isfinite(v) else "no loss"


def again(x, draws=10000):
    """x: time frame, month before 2026, (trades, won, lost). The calendar quarters are drawn again, the same ones for all time frames: profit factor of every time frame in every draw"""
    q = x.reshape(len(x), -1, 3, 3).sum(2); q = q[:, q[..., 0].sum(0) > 0]; k = np.random.default_rng(1).integers(0, q.shape[1], (draws, q.shape[1])); w = np.stack([np.bincount(v, minlength=q.shape[1]) for v in k]).astype(float)
    return (w @ q[..., 1].T) / np.maximum(w @ q[..., 2].T, 1e-9)


def yardsticks(a, first, n):
    """a: month before 2026, (trades, won, lost) of n settings: R a year for one setting; average month over the swing of a month, per year; profit factor without the best year"""
    net = (a[first:, 1] - a[first:, 2]) / n; y = a.reshape(-1, 12, 3).sum(1); best = int(np.argmax(y[:, 1] - y[:, 2])); return float(net.mean() * 12), float(net.mean() / net.std(ddof=1) * 12 ** 0.5), pf(y.sum(0) - y[best]), 2006 + best


def table():
    L = []; T = []; J = {}
    for m in ("XAUUSD", "BTCUSD"):
        D = [load(m, d) for d in DRAWS]; info = D[0][1]; x = np.concatenate([d[0] for d in D], 2); n = x.shape[2]; a = x.sum((2, 4)); old, new = a[:, :, :NEW].sum(2), a[:, :, NEW:].sum(2); h = (HALF[m] - 2006) * 12; years = (CUT - info["first"]) / W.YEARMIN; first = int(W.month(np.int64(info["first"])) - M0)
        often = old[:, 0, 0] / n / years; ok = often >= W.MINTR; S = x[:, 0, :, :NEW].sum((2, 3)); own = (S[..., 1] - S[..., 2]) / np.maximum(S[..., 0], 1); full = S[..., 0] > 0; side = x[:, 0].sum(1); B4 = again(a[:, 0, :NEW]); Y = [yardsticks(a[i, 0, :NEW], first, n) for i in range(len(CHARTS))]
        P = dict(pf=old[:, 0], pf_2026=new[:, 0], no_costs=old[:, 1], own_exits=old[:, 2], own_exits_2026=new[:, 2], first_half=a[:, 0, :h].sum(1), second_half=a[:, 0, h:NEW].sum(1), second_half_and_2026=a[:, 0, h:].sum(1), buys=side[:, :NEW, 1].sum(1), sells=side[:, :NEW, 0].sum(1), buys_2026=side[:, NEW:, 1].sum(1), sells_2026=side[:, NEW:, 0].sum(1),
                 **{f"draw_{d}": x[:, 0, (d - 1) * 400:d * 400, :NEW].sum((1, 2, 3)) for d in DRAWS}); P = {k: [pf(q) for q in v] for k, v in P.items()}; P["without_best_year"] = [y[2] for y in Y]; P["R_a_year"] = [y[0] for y in Y]; P["steadiness"] = [y[1] for y in Y]
        O = {k: np.where(ok, place(np.where(ok, v, -99.0)), 0) for k, v in P.items()}; Q = np.where(ok, B4, -1.0); top = (np.argsort(np.argsort(-Q, 1), 1) < 3).mean(0); lead = (np.argmax(Q, 1)[:, None] == np.arange(len(CHARTS))).mean(0); lo, hi = np.quantile(B4, (0.05, 0.95), 0)
        R = [dict(market=m, place=int(O["pf"][i]), chart=c, trades_a_year=float(often[i]), average_R=mean(old[i, 0]), **{k: v[i] for k, v in P.items()}, best_year=Y[i][3], low=float(lo[i]), high=float(hi[i]), first_place=float(lead[i]), top_three=float(top[i]), trades_2026=float(new[i, 0, 0] / n), average_R_2026=mean(new[i, 0]),
                  settings_above_zero=float((own[i][full[i]] > 0).mean()), average_of_settings=float(own[i][full[i]].mean()), usual_bar=100 * float(info["atr"][i]), **{f"place_{k}": int(O[k][i]) for k in ("pf_2026", "own_exits", "first_half", "second_half", "R_a_year", "steadiness", *(f"draw_{d}" for d in DRAWS))}) for i, c in enumerate(CHARTS)]
        R.sort(key=lambda r: (r["place"] == 0, r["place"])); L += R; order = lambda k: [c for q, c in sorted(zip(O[k], CHARTS)) if q]
        J[m] = dict(first=str(np.datetime64(info["first"], "m")), last=str(np.datetime64(info["last"], "m")), settings=n, years_before_2026=round(years, 2), orders={k: order(k) for k in ("pf", "pf_2026", "own_exits", "first_half", "second_half", "R_a_year", "steadiness", *(f"draw_{d}" for d in DRAWS))}, rows=R)
        T += [f"{m}, {J[m]['first']} to {J[m]['last']} (server time); won per 1.00 lost, all {n} settings together, after costs; '-' = fewer than {W.MINTR} trades a year, not ranked",
              " place chart trades/yr  before 2026 (9 of 10 draws)  in 2026 (trades) | halves     | R a year  steadiness | best year left out | own exits (2026) | no costs | draws 1 to 4        | first  top 3 | settings above zero"]
        T += [f"  {r['place'] or '-':>3}  {r['chart']:4s} {r['trades_a_year']:8.1f}   {show(r['pf'])} ({show(r['low'])} to {show(r['high'])})      {show(r['pf_2026']):>7s} ({r['trades_2026']:.1f}) | {show(r['first_half'])} {show(r['second_half'])} | {r['R_a_year']:+7.2f}  {r['steadiness']:+.2f} | {show(r['without_best_year'])} ({r['best_year']}) | {show(r['own_exits'])} ({show(r['own_exits_2026'])}) | {show(r['no_costs'])} | {' '.join(show(r[f'draw_{d}']) for d in DRAWS)} | {100 * r['first_place']:3.0f}%  {100 * r['top_three']:3.0f}% | {100 * r['settings_above_zero']:.0f}%" for r in R]
        T += [f"  order by {k}: {' '.join(v)}" for k, v in J[m]["orders"].items()]
    five = lambda v: (round(v, 5) if np.isfinite(v) else "no loss") if isinstance(v, float) else v; L = [{k: five(v) for k, v in r.items()} for r in L]
    for m in J: J[m]["rows"] = [r for r in L if r["market"] == m]
    os.makedirs(OUT, exist_ok=True); open(f"{OUT}/charts.txt", "w").write("\n".join(T) + "\n"); json.dump(J, open(f"{OUT}/charts.json", "w"), indent=0)
    with open(f"{OUT}/ranking.csv", "w") as g: g.write(",".join(L[0]) + "\n"); [g.write(",".join(str(v) for v in r.values()) + "\n") for r in L]
    print("\n".join(T))


def strict():
    """play() with the strictest reading of a minute: once the best price has moved the stop, the worst price of the same minute may hit it"""
    import inspect, numba as nb
    t = inspect.getsource(W.play.py_func); t = t[t.index("def play"):]; old = "if (c[j] - s * hs - stop) * s <= 0: px = stop; how = 1; break"; assert t.count(old) == 1; d = dict(np=np, max=max)
    exec(t.replace("def play", "def strict").replace(old, "if (c[j] - s * hs - stop) * s <= 0 or (ad - stop) * s <= 0: px = stop; how = 1; break"), d); return nb.njit(d["strict"])


LIMIT = lambda c: W.WIDEST.get(c, (4.9, 20.0) if B.TF_MIN[c] <= 120 else (19.6, 5.0))                                     # widest stop in % and the target the EA can hold for a sell (their product under 100), as in wide.py
WEEK = "BTCUSD weekdays"


def side(a):
    """one time frame, the first 400 settings, every line (trades, won, lost) before 2026 and in 2026: as ranked; the strictest reading of a minute; gold at 0.75 USD an ounce; stop and target limits; the sums of every day of 2026"""
    name, chart = a; m = name.split()[0]
    if name == WEEK and name not in _MK: b = W.Market(m).b; _MK.clear(); mk = _MK[name] = W.Market(m, bars=b[b.index.dayofweek < 5]); mk.cut = int(np.searchsorted(mk.t, CUT)); mk.mon = W.month(mk.t) - M0
    mk = _MK[name] if name == WEEK else market(name); at = mk.atr_share(chart); T = np.zeros((4, 2, 3)); hard = strict(); ten = lambda rr: [(1, rr, 0.0, 0.0, 1, 1.0, 1.0, mk.half, mk.rate)]; mx, far = LIMIT(chart); days = np.zeros((400, 3))
    runs = [(0, W.play, FAR, WIDE, 0.0)] + ([] if name == WEEK else [(1, hard, FAR, WIDE, 0.0), (3, W.play, far, mx / 100, 0.0)]) + ([(2, W.play, FAR, WIDE, 0.375)] if m == "XAUUSD" else [])
    for p in K.settings(400, Z.SEEDS[0]):
        for q, f, rr, widest, usd in runs:
            for h, r in enumerate(simulate(mk, p, chart, at, ten(rr), widest, f, usd)[1]):
                v = r[:, 3]; w = np.stack([np.ones(len(v)), np.maximum(v, 0), np.maximum(-v, 0)], -1); T[q, h] += w.sum(0)
                if q == 0 and h: np.add.at(days, mk.t[r[:, 1].astype(np.int64)] // 1440 - CUT // 1440, w)
    best = int(np.argmax(days[:, 1] - days[:, 2])); return T, str(np.datetime64(CUT // 1440 + best, "D")), days.sum(0) - days[best]


def sides():
    import multiprocessing as mp
    C = CHARTS[CHARTS.index("M10"):]; L = [(m, c) for m in ("XAUUSD", "BTCUSD", WEEK) for c in C]; y = lambda m: 400 * (CUT - market(m).t[0]) / W.YEARMIN; two = lambda T: f"{show(pf(T[0]))}, {show(pf(T[1]))}"
    with mp.get_context("spawn").Pool(4) as q: R = dict(zip(L, q.map(side, L, chunksize=1)))
    out = ["First 400 settings, exit of the ten, won per 1.00 lost before 2026, in 2026. Limits: widest stop 4.9% and target 20R up to H2, 9.8% and 10R from H3 to H6, 19.6% and 5R above; in brackets trades a year (fewer than 6: not ranked)"]
    for m in ("XAUUSD", "BTCUSD"):
        n = y(m)
        for c in C:
            T, day, rest = R[m, c]; V = T[2] if m == "XAUUSD" else R[WEEK, c][0][0]
            out.append(f"  {m} {c:4s} as ranked {two(T[0])} | strictest minute {two(T[1])} | " + (f"0.75 USD an ounce {two(V)}" if m == "XAUUSD" else f"no weekend prices {two(V)} ({V[0, 0] / n:.1f})") + f" | limits {two(T[3])} ({T[3, 0, 0] / n:.1f}) | 2026 without its best day {show(pf(rest))} (trades opened on {day})")
    open(f"{OUT}/sides.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))


def other(name):
    """the same 400 settings on one of the twelve related markets of WIDE.md, before 2026"""
    mk = W.Market(name, Z.CUT); mk.cut = len(mk.o); T = {}
    for c in W.CHARTS:
        at = mk.atr_share(c); v = np.concatenate([simulate(mk, p, c, at, [(1, FAR, 0.0, 0.0, 1, 1.0, 1.0, mk.half, mk.rate)])[1][0][:, 3] for p in K.settings(400, Z.SEEDS[0])]); T[c] = (len(v) / 400 / ((mk.t[-1] - mk.t[0]) / W.YEARMIN), pf((0, np.maximum(v, 0).sum(), np.maximum(-v, 0).sum())))
    return T


def others():
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(4) as q: R = dict(zip(W.TWELVE, q.map(other, W.TWELVE, chunksize=1)))
    T = ["First 400 settings, exit of the ten, before 2026, on twelve other markets: won per 1.00 lost (trades a year)"] + [f"  {m:10s} " + "  ".join(f"{c} {v[1]:.2f} ({v[0]:.0f})" for c, v in R[m].items()) for m in R]; g = lambda c: np.array([R[m][c][1] for m in R])
    T += ["  average    " + "  ".join(f"{c} {g(c).mean():.2f}" for c in W.CHARTS), "  better than H1 on " + ", ".join(f"{c} {(g(c) > g('H1')).sum()}" for c in W.CHARTS if c != "H1") + " of 12 markets"]; open(f"{OUT}/others.txt", "w").write("\n".join(T) + "\n"); print("\n".join(T))


LONG = dict(M=" min", H=" hours", D=" day")


def picture():
    """the ten best of each market in one simple picture: bars from break-even, before 2026; the figure of 2026 beside them"""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle
    J = json.load(open(f"{OUT}/charts.json")); INK, SOFT, BLUE, RED = "#191919", "#666666", "#257de0", "#ec4647"; w, h = 7.2, 13.9; plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "text.parse_math": False}); f = plt.figure(figsize=(w, h), dpi=200, facecolor="#ffffff")
    say = lambda x, y, t, **k: f.text(x / w, 1 - y / h, t, **{"color": INK, "va": "center", "linespacing": 1.25, "fontsize": 15, **k}); say(0.4, 0.62, "The ten best time frames", fontsize=27, fontweight="bold")
    say(0.4, 1.42, "Won for every $1 lost, after costs. Average of 1,600\nsettings of the Loma EA on each chart, backtest.", color=SOFT); a = f.add_axes([0.4 / w, 0, 6.4 / w, (h - 2.05) / h]); a.set_xlim(0, 6.4); a.set_ylim(-(h - 2.05), 0); a.axis("off"); y = 0.2; zero, unit = 3.35, 3.6
    for m, name in (("XAUUSD", "Gold (XAUUSD)"), ("BTCUSD", "Bitcoin (BTCUSD)")):
        a.text(0, -y, name, fontsize=18, fontweight="bold", color=INK, va="center"); a.text(zero, -y, "before 2026", fontsize=13, color=SOFT, va="center", ha="center"); a.text(6.4, -y, "in 2026", fontsize=13, color=SOFT, va="center", ha="right"); y += 0.5; top = y
        for r in J[m]["rows"][:10]:
            c, v = r["chart"], r["pf"]; d = (v - 1) * unit; good = v >= 1; bold = "bold" if good else "normal"; n = c[1:]; a.text(0.3, -y, str(r["place"]), fontsize=15, color=SOFT, va="center", ha="right"); a.text(0.48, -y, c, fontsize=16, fontweight=bold, color=INK, va="center")
            a.text(1.12, -y, n + (" hour" if c == "H1" else LONG[c[0]]), fontsize=13, color=SOFT, va="center"); a.add_patch(Rectangle((zero + min(d, 0), -y - 0.15), abs(d), 0.3, fc=BLUE if good else RED, lw=0, zorder=3))
            a.text(zero + d + (0.08 if good else -0.08), -y, f"${v:.2f}", fontsize=15, fontweight=bold, color=INK, va="center", ha="left" if good else "right"); a.text(6.4, -y, f"${r['pf_2026']:.2f}", fontsize=15, fontweight="bold" if round(r["pf_2026"], 2) > 1 else "normal", color=INK, va="center", ha="right"); y += 0.445
        a.plot([zero] * 2, [-top + 0.24, -y + 0.2], color=INK, lw=1.4, zorder=4); y += 0.42
    say(0.4, h - 0.95, "Blue: made money. Red: lost money. Above $1.00 = profit.", fontsize=14); say(0.4, h - 0.5, "An average of many settings, not a preset. Demo only.", fontsize=14, fontweight="bold"); f.savefig(f"{OUT}/ranking.png", facecolor="#ffffff"); plt.close(f)


if __name__ == "__main__":
    if sys.argv[1] == "test": test()
    elif sys.argv[1] == "run": run(int(sys.argv[2]), sys.argv[3].split(",") if len(sys.argv) > 3 else ("XAUUSD", "BTCUSD"))
    else: {"table": table, "picture": picture, "sides": sides, "others": others}[sys.argv[1]]()
