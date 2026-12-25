"""The ten best one-hour settings with the new exit: five for Bitcoin, five for gold (BEST10.md).
pool: the 1,600 settings of the four draws, each turned into what the EA does with a preset: distances in points that scale with the price (ScaleWithPrice), a widest stop, target TP_RR, trailing 1R behind from +1R.
usage: best10.py pool <pre|all> [BTCUSD,XAUUSD]   every setting's trades (pre: only bars before 2026 are read)
       best10.py ways   six ways to pick, tried year by year before 2026        best10.py pick   the ten, from the years before 2026 -> research/results/best10/picks.json
LOMA_IMPROVE = working folder with the four price tables of get_data.py; results go to its res/ folder."""
import sys, os, json, time, numpy as np, pandas as pd, numba as nb
import core as K
import hump_engine as H, xlzc_backtest as B
SEEDS = ("loma-improve-2026-12-23", "loma-improve-repeat-2", "loma-improve-repeat-3", "loma-improve-repeat-4")
CUT = pd.Timestamp("2026-01-01")                                       # broker server time; nothing from this moment on is read before the ten are fixed
SYM = dict(BTCUSD=dict(cost="BTCUSDT", files=("BTCUSDT_2017_m1", "btc_m1"), ref=100000.0), XAUUSD=dict(cost="XAUUSD", files=("xau_2006_m1", "xau_m1"), ref=4000.0))
TP_RR, MAX_SL, TS, TD = 20.0, 4.9, 1.0, 1.0                              # target in R, widest stop in % of the price (TP_RR x MAX_SL < 100: a sell's target stays above zero)
ATR_YEARS = ("2023-01-01", "2026-01-01")                               # years whose typical one-hour ATR turns the pool's ATR distances into shares of the price


def pool():
    return [p for s in SEEDS for p in K.settings(400, s)]


def minutes(sym, end=None):
    d = pd.concat([pd.read_pickle(f"{K.HERE}/{f}.pkl")[["open", "high", "low", "close"]] for f in SYM[sym]["files"]]); d = d[~d.index.duplicated()].sort_index()
    return d if end is None else d[d.index < end]


@nb.njit(cache=True)
def sim(e0, side, ref, buf, mn, mx, o, h, l, c, day, half, rate, rr, ts, td, start):
    """The EA's trade for each signal, one position at a time. buf, mn, mx: stop buffer, smallest and widest stop as shares of the bid. A minute is read worst first: stop, target, then the trailing.
    Returns signal number, entry row, exit row, net R, stop distance, how it ended (1 stop, 2 target, 0 still open at the last minute, valued there), best price in R."""
    n = len(o); out = np.empty((len(e0), 7)); m = 0; busy = -1
    for k in range(len(e0)):
        e = e0[k]; s = side[k]
        if e < start or e >= n or e <= busy: continue
        hs = o[e] * half; bid = o[e] - hs; ent = o[e] + s * hs; stop = ref[k] - s * (buf * bid + hs); risk = (ent - stop) * s
        if not risk > 0 or risk < mn * bid or risk > mx * bid: continue
        tp = ent + s * rr * risk; px = np.nan; how = 0; best = 0.0; j = e
        while j < n:
            q = o[j] - s * hs; ad = (l[j] if s > 0 else h[j]) - s * hs; fa = (h[j] if s > 0 else l[j]) - s * hs
            if j > e and (q - stop) * s <= 0: px = q; how = 1; break
            if (ad - stop) * s <= 0: px = stop; how = 1; break
            if (fa - ent) * s > best * risk: best = (fa - ent) * s / risk
            if (fa - tp) * s >= 0: px = q if (j > e and (q - tp) * s > 0) else tp; how = 2; break
            if (fa - ent) * s >= ts * risk:
                w = fa - s * td * risk
                if (w - stop) * s > 0:
                    stop = w
                    if (c[j] - s * hs - stop) * s <= 0: px = stop; how = 1; break
            j += 1
        if how == 0: j = n - 1; px = c[j] - s * hs
        out[m, 0] = k; out[m, 1] = e; out[m, 2] = j; out[m, 3] = (px - ent) * s / risk - o[e] * rate / 365.0 * (day[j] - day[e]) / risk; out[m, 4] = risk; out[m, 5] = how; out[m, 6] = best; m += 1; busy = j
    return out[:m]


class Hour(K.Mk):
    """One-hour bars of a market; signals with the EA's own rule for a break in trading: entered at the reopening if that falls inside the next two one-hour bars."""

    def __init__(self, sym, end=None):
        bps, rate = K.COST[SYM[sym]["cost"]]; super().__init__(minutes(sym, end), bps, rate); self.sym = sym
        d = self.tf("H1"); nxt = d["t"].index.values + np.timedelta64(60, "m"); row = np.searchsorted(self.t, nxt); ok = row < len(self.t)
        late = np.where(ok, self.t[np.clip(row, 0, len(self.t) - 1)] - nxt, np.timedelta64(10**9, "m")); self.er = np.where(ok & (late < np.timedelta64(120, "m")), row, -1).astype(np.int64)

    def atr_share(self):
        """typical one-hour ATR(14) as a share of the price in ATR_YEARS"""
        d = self.tf("H1"); t = d["t"]; k = (t.index >= ATR_YEARS[0]) & (t.index < ATR_YEARS[1]); return float(np.nanmedian(d["atr"][k] / t.close.values[k]))

    def raw(self, p):
        d = self.tf("H1")
        if p["macd"] not in d["macd"]:
            m = (B.ema(d["t"].close, p["macd"][0]) - B.ema(d["t"].close, p["macd"][1])).values.copy(); m[:max(60, 2 * p["macd"][1])] = np.nan; d["macd"][p["macd"]] = m
        if p["stoch_k"] not in d["stk"]: d["stk"][p["stoch_k"]] = B.stoch(d["t"], p["stoch_k"], 1, 7)[0].values.astype(float)
        s = H.signals(d["t"].high.values, d["t"].low.values, d["macd"][p["macd"]], d["stk"][p["stoch_k"]], p["big_mult"], p["hist"], p["big_min_bars"], p["stoch_req"], p["pb_min_bars"],
                      p["pb_max_ratio"], p["break_ratio"], p["max_signals"], p["trend_max_bars"], 0, 0, 1, float(p["stoch_lv"][0]), float(p["stoch_lv"][1]))
        i = s[:, 0].astype(np.int64); k = self.er[i] >= 0
        if p["htf_step"]: k &= self.bias("H1", K.HTF["H1"][p["htf_step"] - 1], p["htf_ema"])[i] == s[:, 1]
        return i[k], s[k, 1], s[k, 2]

    def trades(self, p, d, start=0, free=False, rr=TP_RR, mx=MAX_SL):
        """d: the preset's distances (points()); start: first minute row on which a position may be opened"""
        i, side, ref = self.raw(p); rp = SYM[self.sym]["ref"]; f = 0.01 / rp
        return i, side, sim(self.er[i], side, ref, d["SL_Buffer_Points"] * f, d["MinSL_Points"] * f, d["MaxSL_Points"] * f, self.o, self.h, self.l, self.c, self.day, 0.0 if free else self.bps * K.BPS / 2,
                            0.0 if free else self.rate, rr, TS, TD, start)


def points(p, atr, ref):
    """the preset's distances in points of 0.01 at the reference price"""
    f = atr * ref / 0.01; return dict(SL_Buffer_Points=int(round(p["buf"] * f)), MinSL_Points=int(round(p["min_risk"] * f)), MaxSL_Points=int(round(MAX_SL / 100 * ref / 0.01)))


def run_pool(sym, end):
    t0 = time.time(); mk = Hour(sym, end); at = mk.atr_share(); P = pool(); ref = SYM[sym]["ref"]; rows = []
    for n, p in enumerate(P):
        i, side, t = mk.trades(p, points(p, at, ref))
        if len(t): k = t[:, 0].astype(np.int64); rows.append(np.column_stack([np.full(len(t), n), i[k], side[k], t[:, 1:]]))
    X = np.concatenate(rows); et = mk.t[X[:, 3].astype(np.int64)].astype("datetime64[m]").astype(np.int64); xt = mk.t[X[:, 4].astype(np.int64)].astype("datetime64[m]").astype(np.int64)
    np.savez_compressed(f"{K.HERE}/res/best10_{sym}_{'all' if end is None else 'pre'}.npz", n=X[:, 0].astype(np.int32), bar=X[:, 1].astype(np.int64), side=X[:, 2].astype(np.int8), entry=et, exit=xt, r=X[:, 5], risk=X[:, 6] / mk.o[X[:, 3].astype(np.int64)], how=X[:, 7].astype(np.int8), best=X[:, 8], atr=at)
    print(f"{sym}: bars {mk.t[0]} to {mk.t[-1]}, typical ATR {100 * at:.3f}% of the price, {len(X)} trades of {len(P)} settings, average {X[:, 5].mean():+.4f}R ({time.time() - t0:.0f}s)", flush=True)


# ----------------------------------------------------------------------------- how to pick: six ways, tried on the years before 2026 only
def setup():
    global P, N, KEYS, COLS, DM
    P = pool(); N = len(P); KEYS = [k for k in P[0] if k not in ("tp_mode", "tp_rr", "anticip", "min_rr", "trail_start", "trail_dist")]      # the new exit replaces these six
    COLS = [(k, v) for k in KEYS for v in dict.fromkeys(p[k] for p in P)]; DM = np.array([[float(p[k] == v) for k, v in COLS] for p in P]); DM -= DM.mean(0)


def own(n, r):
    """a setting's own record: average result per trade divided by its uncertainty (t value); number of trades"""
    c = np.bincount(n, minlength=N); m = np.bincount(n, r, N) / np.maximum(c, 1); sd = np.sqrt(np.maximum(np.bincount(n, r * r, N) / np.maximum(c, 1) - m * m, 1e-9))
    return np.where(c > 1, m / (sd / np.sqrt(np.maximum(c, 1))), -9.0), c


def support(t, ok, lam=20.0):
    """how settings with the same inputs did: a linear model over all settings (ridge) gives every input value its share of the t value; a setting's score is the sum for its own values"""
    X = DM[ok]; y = t[ok]; return DM @ np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ (y - y.mean()))


def worst(n, r, e, a, b):
    """lowest profit factor over three equally long parts of the history"""
    out = np.full(N, np.inf); q = np.linspace(a, b, 4)
    for i in range(3): k = (e >= q[i]) & (e < q[i + 1]); out = np.minimum(out, np.bincount(n[k], np.maximum(r[k], 0), N) / np.maximum(np.bincount(n[k], np.maximum(-r[k], 0), N), 1e-9))
    return out


def place(x, ok):
    o = np.full(N, -1.0); o[ok] = np.argsort(np.argsort(x[ok])) / ok.sum(); return o


def first(score, ok, sets, k=5, lim=0.5):
    """the k best scores; a setting that shares more than half of its trades with a better one is left out"""
    out = []
    for i in np.argsort(-np.where(ok, score, -1e9), kind="stable"):
        if not ok[i] or len(out) == k: break
        if all(len(sets(i) & sets(j)) <= lim * min(len(sets(i)), len(sets(j))) for j in out): out.append(int(i))
    return out


YEARMIN = 525960.0; MINTR = 20                                          # at least 20 trades a year
mins = lambda y: int(np.datetime64(f"{y}-01-01", "m").astype(np.int64))


def scores(z, y, ways=True):
    """the six scores with what was known at the start of year y"""
    n, r, e, x = z["n"], z["r"], z["entry"], z["exit"]; cut, a0 = mins(y), e.min(); tr = x < cut; t, c = own(n[tr], r[tr]); ok = c >= MINTR * (cut - a0) / YEARMIN; su = support(t, ok)
    out = {"own record and similar settings": (place(t, ok) + place(su, ok), ok)}
    if ways:
        c3 = max(mins(y - 3), a0); k3 = tr & (e >= c3); t3, cc = own(n[k3], r[k3]); ok3 = cc >= MINTR * (cut - c3) / YEARMIN
        out |= {"own record": (t, ok), "similar settings": (su, ok), "own record, last three years": (t3, ok3), "similar settings, last three years": (support(t3, ok3), ok3), "worst third": (worst(n[tr], r[tr], e[tr], a0, cut), ok)}
    return out, tr, t, c, su


def load(sym, per):
    z = np.load(f"{K.HERE}/res/best10_{sym}_{per}.npz"); return {k: z[k] for k in z.files}


def getter(z, cut):
    key = z["bar"] * 2 + (z["side"] > 0); o = np.argsort(z["n"], kind="stable"); st = np.searchsorted(z["n"][o], np.arange(N + 1)); C = {}

    def sets(i):
        if i not in C: q = o[st[i]:st[i + 1]]; C[i] = set(key[q][z["exit"][q] < cut].tolist())
        return C[i]
    return sets


def ways():
    """each year in turn: pick five with what was known before it, look at the five in that year against the average setting; also the best 2, 5 and 10 % of the settings"""
    R = {}
    for sym, y0 in (("BTCUSD", 2020), ("XAUUSD", 2011)):
        z = load(sym, "pre"); yr = z["entry"].astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970
        for y in range(y0, 2026):
            sc, tr, _, _, _ = scores(z, y); sets = getter(z, mins(y)); te = yr == y; sm = np.bincount(z["n"][te], z["r"][te], N); cn = np.bincount(z["n"][te], minlength=N)
            for w, (v, ok) in sc.items():
                pk = first(v, ok, sets); k = te & np.isin(z["n"], pk); r = z["r"][k]; q = {"five": (r.mean() - z["r"][te].mean())}
                o = np.argsort(-np.where(ok, v, -1e9), kind="stable")
                for f in (2, 5, 10): b = o[:max(5, int(f / 100 * ok.sum()))]; q[f"best {f}%"] = sm[b].sum() / cn[b].sum() - sm[ok].sum() / cn[ok].sum()
                R.setdefault(w, []).append(dict(market=sym, year=y, trades=int(k.sum()), sum=float(r.sum()), won=float(np.maximum(r, 0).sum()), lost=float(np.maximum(-r, 0).sum()), average_setting=float(z["r"][te].mean()),
                                                before=float(z["r"][tr & np.isin(z["n"], pk)].mean()), **{a: float(b) for a, b in q.items()}))
    return R


def main_ways():
    R = ways(); T = [f"Six ways to pick the best, tried on the years before 2026 (Bitcoin 2020 to 2025, gold 2011 to 2025). Gain per trade over the average setting in the year after the pick, in R; (standard error over the {len(R['own record'])} market years)"]
    for w, v in R.items():
        g = lambda k, s=None: np.array([a[k] for a in v if s in (None, a["market"])]); se = lambda x: x.std(ddof=1) / len(x) ** 0.5
        T.append(f"{w:35s} five picks {g('five').mean():+.3f} ({se(g('five')):.3f}), better in {(g('five') > 0).sum()} of {len(v)}; " + "; ".join(f"best {f}% {g(f'best {f}%').mean():+.3f} ({se(g(f'best {f}%')):.3f})" for f in (2, 5, 10)))
        for s in SYM: a = g("sum", s).sum() / g("trades", s).sum(); T.append(f"{'':35s}   {s}: five picks {a:+.3f} a trade, PF {g('won', s).sum() / g('lost', s).sum():.2f}, {int(g('trades', s).sum())} trades; average setting {g('average_setting', s).mean():+.3f}; the same picks before the pick {g('before', s).mean():+.3f}")
    os.makedirs(OUT, exist_ok=True); open(f"{OUT}/ways.txt", "w").write("\n".join(T) + "\n"); json.dump(R, open(f"{OUT}/ways.json", "w"), indent=0); print("\n".join(T))


# ----------------------------------------------------------------------------- the ten
RULE = "own record and similar settings"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "best10")


def ea_inputs(p, sym, atr, no):
    """the inputs of the EA that differ from its defaults"""
    btc = sym == "BTCUSD"; h = p["htf_step"]
    return dict(MagicNumber=26122500 + (0 if btc else 5) + no, TradeComment=f"LOMA_H1_{'B' if btc else 'G'}{no}", TriggerTimeframe=16385, MACD_Fast=p["macd"][0], MACD_Slow=p["macd"][1], Stoch_K=p["stoch_k"], BigHumpHistory=p["hist"], BigHumpMultiplier=p["big_mult"],
                BigHumpMinBars=p["big_min_bars"], RequireStochLevel="true" if p["stoch_req"] else "false", StochLow=float(p["stoch_lv"][0]), StochHigh=float(p["stoch_lv"][1]), TrendBreakRatio=p["break_ratio"], MaxSignalsPerBigHump=p["max_signals"], TrendMaxBars=p["trend_max_bars"],
                PullbackMinBars=p["pb_min_bars"], PullbackMaxRatio=p["pb_max_ratio"], SkipBigPullback="true", **points(p, atr, SYM[sym]["ref"]), TP_Mode=1, TP_RR=TP_RR, MinRewardRisk=1.0, ScaleWithPrice="true", ReferencePrice=SYM[sym]["ref"],
                UseHTFFilter="true" if h else "false", HTF_Timeframe=(16388, 16388, 16408)[h], HTF_EMA_Period=p["htf_ema"], RiskPercent=0.5, TrailMode=0, TrailStartR=TS, TrailDistanceR=TD, TrailStep_Points=200 if btc else 10, TrailParam=0,
                MaxSpread_Points=3000 if btc else 60, MaxSlippage_Points=1000 if btc else 20, UseTradingHours="false", CloseBeforeWeekend="false", MaxHoldMinutes=0, CloseAtEndOfDay="false", UseNewsFilter="false")


def record(r, side=None, months=None):
    d = dict(trades=int(len(r)), average=round(float(r.mean()), 4), sum=round(float(r.sum()), 2), pf=round(float(np.maximum(r, 0).sum() / max(np.maximum(-r, 0).sum(), 1e-9)), 3), won=round(100 * float((r > 0).mean()), 1)) if len(r) else dict(trades=0)
    return d


def pick():
    out = dict(rule=RULE, before=str(CUT.date()), markets={})
    for sym in SYM:
        z = load(sym, "pre"); assert z["exit"].max() < mins(2026); sc, tr, t, c, su = scores(z, 2026, False); v, ok = sc[RULE]; sets = getter(z, mins(2026)); pk = first(v, ok, sets); yr = z["entry"].astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970; L = []
        for no, i in enumerate(pk, 1):
            k = z["n"] == i; r = z["r"][k]; s = z["side"][k]; rk = lambda x: int((x[ok] > x[i]).sum()) + 1
            L.append(dict(no=no, draw=i // 400 + 1, setting=i % 400, index=i, rank=rk(v), rank_own=rk(t), rank_similar=rk(su), calibration=record(r), calibration_buys=record(r[s > 0]), calibration_sells=record(r[s < 0]), years={int(y): round(float(r[yr[k] == y].sum()), 1) for y in np.unique(yr)},
                          shared={j: round(len(sets(i) & sets(j)) / min(len(sets(i)), len(sets(j))), 2) for j in pk if j != i}, settings={q: P[i][q] for q in KEYS}, inputs=ea_inputs(P[i], sym, float(z["atr"]), no)))
        out["markets"][sym] = dict(typical_atr_percent=round(100 * float(z["atr"]), 4), settings_with_enough_trades=int(ok.sum()), pool_calibration=record(z["r"]), picks=L)
        print(sym, "typical one-hour ATR", round(100 * float(z["atr"]), 3), "% of the price;", int(ok.sum()), "settings with enough trades")
        for a in L: print(f"  {a['no']}: setting {a['setting']} of draw {a['draw']}, place {a['rank']} (own record {a['rank_own']}, similar settings {a['rank_similar']}), {a['calibration']}, shared {list(a['shared'].values())}")
    os.makedirs(OUT, exist_ok=True); json.dump(out, open(f"{OUT}/picks.json", "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "pool":
        for s in (sys.argv[3].split(",") if len(sys.argv) > 3 else SYM): run_pool(s, CUT if sys.argv[2] == "pre" else None)
    else: setup(); {"ways": main_ways, "pick": pick}[sys.argv[1]]()
