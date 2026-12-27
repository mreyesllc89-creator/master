"""The ten best one-hour settings with the new exit: five for Bitcoin, five for gold (BEST10.md).
pool: the 1,600 settings of the four draws, each turned into what the EA does with a preset: distances in points that scale with the price (ScaleWithPrice), a widest stop, target TP_RR, trailing 1R behind from +1R.
usage: best10.py pool <pre|all> [BTCUSD,XAUUSD]   every setting's trades (pre: only bars before 2026 are read)
       best10.py ways   six ways to pick, tried year by year before 2026        best10.py pick   the ten, from the years before 2026 -> research/results/best10/picks.json
       best10.py check [BTCUSD,XAUUSD]   the ten in 2026, next to all 1,600 settings        best10.py facts   what lies behind that result
       best10.py second FOLDER   the five Bitcoin presets of 2026 on Binance's futures prices (one-minute files BTCUSDT-1m-*.zip from December 2025 on; gold's second price source: best10_ticks.py)
LOMA_IMPROVE = working folder with the four price tables of get_data.py; results go to its res/ folder. Run pool pre first: ways, pick, facts and second read its file; facts also needs check."""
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
def sim(e0, side, ref, buf, mn, mx, o, h, l, c, day, half, rate, rr, ts, td, start, usd=0.0):
    """The EA's trade for each signal, one position at a time. buf, mn, mx: stop buffer, smallest and widest stop as shares of the bid. A minute is read worst first: stop, target, then the trailing.
    half: half the round-trip cost as a share of the price (usd > 0: in dollars instead).
    Returns signal number, entry row, exit row, net R, stop distance, how it ended (1 stop, 2 target, 0 still open at the last minute, valued there), best price in R."""
    n = len(o); out = np.empty((len(e0), 7)); m = 0; busy = -1
    for k in range(len(e0)):
        e = e0[k]; s = side[k]
        if e < start or e >= n or e <= busy: continue
        hs = usd if usd > 0 else o[e] * half; bid = o[e] - hs; ent = o[e] + s * hs; stop = ref[k] - s * (buf * bid + hs); risk = (ent - stop) * s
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

    def __init__(self, sym, end=None, bars=None):
        bps, rate = K.COST[SYM[sym]["cost"]]; super().__init__(minutes(sym, end) if bars is None else bars, bps, rate); self.sym = sym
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

    def trades(self, p, d, start=0, free=False, usd=0.0):
        """d: the preset's distances (points()); start: first minute row on which a position may be opened; usd: half the round-trip cost in dollars"""
        i, side, ref = self.raw(p); rp = SYM[self.sym]["ref"]; f = 0.01 / rp
        return i, side, sim(self.er[i], side, ref, d["SL_Buffer_Points"] * f, d["MinSL_Points"] * f, d["MaxSL_Points"] * f, self.o, self.h, self.l, self.c, self.day, 0.0 if free else self.bps * K.BPS / 2,
                            0.0 if free else self.rate, TP_RR, TS, TD, start, usd)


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
OUT = os.environ.get("LOMA_BEST_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "best10")      # best30.py uses its own folder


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


# ----------------------------------------------------------------------------- 2026
def interval(m, r, reps=4000):
    """95% interval of the average trade: whole months drawn with replacement"""
    u = np.unique(m); S = np.array([r[m == q].sum() for q in u]); C = np.array([(m == q).sum() for q in u]); d = np.random.default_rng(5).integers(0, len(u), (reps, len(u)))
    return [round(float(x), 4) for x in np.quantile(S[d].sum(1) / np.maximum(C[d].sum(1), 1), [0.025, 0.975])]


def drop(r):
    c = np.cumsum(r); return round(float((np.maximum.accumulate(np.maximum(c, 0)) - c).max()), 1) if len(r) else 0.0


def check(syms):
    """the ten presets in 2026, started without a position on 1 January, next to all 1,600 settings under the same rules"""
    d = json.load(open(f"{OUT}/picks.json"))
    for sym in syms:
        mk = Hour(sym); go = int(np.searchsorted(mk.t, np.datetime64(CUT))); at = mk.atr_share(); mon = mk.t.astype("datetime64[M]").astype(int); R = {}; rows = []; L = d["markets"][sym]["picks"]
        A = []                                                         # pool: setting, month, R, entry (minutes since 1970), direction
        for n, p in enumerate(P):
            i, side, t = mk.trades(p, points(p, at, SYM[sym]["ref"]), go)
            if len(t): e = t[:, 1].astype(np.int64); A.append(np.column_stack([np.full(len(t), n), mon[e], t[:, 3], mk.t[e].astype("datetime64[m]").astype(np.int64), side[t[:, 0].astype(np.int64)]]))
        A = np.concatenate(A); np.savez_compressed(f"{K.HERE}/res/best10_{sym}_2026.npz", A=A); own26 = np.bincount(A[:, 0].astype(int), A[:, 2], N) / np.maximum(np.bincount(A[:, 0].astype(int), minlength=N), 1); cnt = np.bincount(A[:, 0].astype(int), minlength=N)
        for a in L:
            p = P[a["index"]]; assert all(p[q] == (tuple(v) if isinstance(v, list) else v) for q, v in a["settings"].items())
            i, side, t = mk.trades(p, a["inputs"], go); k = t[:, 0].astype(np.int64); e = t[:, 1].astype(np.int64); x = t[:, 2].astype(np.int64); r = t[:, 3]; s = side[k]; hs = mk.o[e] * mk.bps * K.BPS / 2; ent = mk.o[e] + s * hs
            a["result"] = dict(record(r), pf=round(float(np.maximum(r, 0).sum() / np.maximum(-r, 0).sum()), 5), interval=interval(mon[e], r), drop=drop(r[np.argsort(x, kind="stable")]), buys=record(r[s > 0]), sells=record(r[s < 0]), open_at_end=int((t[:, 5] == 0).sum()), hours_held=round(float(np.median((mk.ms[x] - mk.ms[e]) / 3600000)), 1),
                               better_than=round(100 * float((own26[cnt > 0] < r.mean()).mean()), 0))
            for q in range(len(r)): rows.append((a["no"], str(mk.t[e[q]])[:16].replace("T", " "), "buy" if s[q] > 0 else "sell", f"{ent[q]:.2f}", f"{ent[q] - s[q] * t[q, 4]:.2f}", str(mk.t[x[q]])[:16].replace("T", " "), f"{ent[q] + s[q] * (r[q] * t[q, 4] + mk.o[e[q]] * mk.rate / 365.0 * (mk.day[x[q]] - mk.day[e[q]])):.2f}", f"{r[q]:.3f}", ("still open", "stop", "target")[int(t[q, 5])], mon[e[q]], x[q], r[q]))
        F = np.array([w[-1] for w in rows]); M = np.array([w[-3] for w in rows]); X = np.array([w[-2] for w in rows]); o = np.argsort(X, kind="stable")
        R = dict(first=str(mk.t[go])[:16], last=str(mk.t[-1])[:16], five=dict(**record(F), interval=interval(M, F), drop=drop(F[o]), months={str(np.datetime64(int(q), "M")): round(float(F[M == q].sum()), 1) for q in np.unique(M)}), pool=dict(**record(A[:, 2]), interval=interval(A[:, 1], A[:, 2]), settings_above_zero=round(100 * float((own26[cnt > 0] > 0).mean()))),
                 picks=[dict(no=a["no"], **a["result"]) for a in L])
        json.dump(R, open(f"{OUT}/check_{sym}.json", "w"), indent=1)
        with open(f"{OUT}/trades_2026_{sym}.csv", "w") as g:
            g.write("preset,entry,side,entry_price,first_stop,exit,exit_price,result_R,ended\n"); [g.write(",".join(str(v) for v in w[:9]) + "\n") for w in sorted(rows, key=lambda w: (w[1], w[0]))]
        print(sym, R["first"], R["last"]); print("  five", R["five"]); print("  pool", R["pool"]); [print("  ", a) for a in R["picks"]]


def moves(entry, exit, side):
    """trades of the same direction that were open at the same time count as one move of the market; number of the move for every trade"""
    out = np.zeros(len(entry), int); n = 0
    for s in (1, -1):
        end = -1
        for q in [q for q in np.argsort(entry, kind="stable") if side[q] == s]:
            if entry[q] >= end: n += 1
            end = max(end, exit[q]); out[q] = n
    return out


def drop_open(parts):
    """largest drop with open trades counted: every listed trade valued at each minute's close, after costs; parts: {symbol: its trades_2026 table}"""
    g = pd.date_range(CUT, max(t.exit.max() for t in parts.values()), freq="min"); v = np.zeros(len(g)); at = lambda x: int((x - CUT) / pd.Timedelta("1min")); day = np.arange(len(g)) // 1440
    for sym, t in parts.items():
        b = minutes(sym); b = b[b.index >= CUT].reindex(g); c = b.close.ffill().values; o = b.open.values; bps, rate = K.COST[SYM[sym]["cost"]]
        for q in t.itertuples():
            i, j = at(q.entry), at(q.exit); s = 1 if q.side == "buy" else -1; v[j:] += q.result_R; v[i:j] += ((c[i:j] - s * o[i] * bps * K.BPS / 2 - q.entry_price) * s - o[i] * rate / 365.0 * (day[i:j] - day[i])) / ((q.entry_price - q.first_stop) * s)
    top = np.maximum.accumulate(np.maximum(v, 0)); low = int((top - v).argmax()); return dict(drop=round(float((top - v)[low]), 1), top=str(g[int(np.argmax(v[:low + 1]))])[:16], low=str(g[low])[:16])


def fives(S, C, ok, pk):
    """share of 20,000 random fives (out of the settings with enough trades) that did worse than these five: per trade, by total R"""
    g = np.random.default_rng(5); G = np.array([g.choice(ok, 5, replace=False) for _ in range(20000)]); return [round(100 * float(v), 1) for v in ((S[G].sum(1) / np.maximum(C[G].sum(1), 1) < S[pk].sum() / C[pk].sum()).mean(), (S[G].sum(1) < S[pk].sum()).mean())]


def years():
    """the way the ten were picked, year by year: five picked before each year, their result in it (ways.json), and 2026"""
    W = json.load(open(f"{OUT}/ways.json"))[RULE]; out = {}
    for sym in SYM:
        w = [a for a in W if a["market"] == sym]; f = json.load(open(f"{OUT}/check_{sym}.json"))["five"]; g = lambda L: dict(trades=sum(a["trades"] for a in L), sum=round(sum(a["sum"] for a in L), 1), average=round(sum(a["sum"] for a in L) / sum(a["trades"] for a in L), 4), pf=round(sum(a["won"] for a in L) / sum(a["lost"] for a in L), 2))
        r = pd.read_csv(f"{OUT}/trades_2026_{sym}.csv").result_R.values; now = dict(year=2026, trades=f["trades"], sum=float(r.sum()), won=float(np.maximum(r, 0).sum()), lost=float(np.maximum(-r, 0).sum())); a0 = w[0]["year"]
        out[sym] = dict(first_year=a0, before=g(w), first=g(w[:1]), after_first=g(w[1:]), gain=round(float(np.mean([a["five"] for a in w])), 5), better_years=[a["year"] for a in w if a["five"] > 0], years=len(w), with_2026=g(w + [now]), pf_by_year={a["year"]: round(a["won"] / a["lost"], 2) for a in w + [now]})
    return out


def facts():
    """what lies behind the 2026 result: separate moves of the market, the best move, buys and sells, groups of five random settings, all ten on one account"""
    d = json.load(open(f"{OUT}/picks.json")); out = {}; both = []; old = []
    for sym in SYM:
        t = pd.read_csv(f"{OUT}/trades_2026_{sym}.csv", parse_dates=["entry", "exit"]); r = t.result_R.values; s = np.where(t.side == "buy", 1, -1); e = t.entry.values.astype("datetime64[m]").astype(np.int64); x = t.exit.values.astype("datetime64[m]").astype(np.int64); mv = moves(e, x, s); per = np.bincount(mv, r); best = np.argsort(-per, kind="stable")[:3]
        move = lambda v: dict(trades=int((mv == v).sum()), side=t.side[mv == v].iloc[0], first_entry=str(t.entry[mv == v].min())[:16], last_exit=str(t.exit[mv == v].max())[:16], sum=round(float(per[v]), 1)); q = np.where(mv == best[0])[0]
        A = np.load(f"{K.HERE}/res/best10_{sym}_2026.npz")["A"]; S = np.bincount(A[:, 0].astype(int), A[:, 2], N); C = np.bincount(A[:, 0].astype(int), minlength=N); pk = [a["index"] for a in d["markets"][sym]["picks"]]
        z = load(sym, "pre"); sc = scores(z, 2026, False)[0][RULE]; ok = np.where(sc[1])[0]; me = S[pk].sum() / C[pk].sum(); luck = fives(S, C, ok, pk); plain = np.argsort(-np.where(sc[1], sc[0], -1e9), kind="stable")[:5]
        same = (A[:, 4] == s[q[0]]) & (A[:, 3] >= e[q].min() // 1440 * 1440) & (A[:, 3] < (e[q].max() // 1440 + 1) * 1440); B = A[~same]; S1 = np.bincount(B[:, 0].astype(int), B[:, 2], N); C1 = np.bincount(B[:, 0].astype(int), minlength=N)      # the same move in the other settings: same direction, opened on the same days
        k = np.isin(z["n"], pk); old.append(pd.DataFrame(dict(entry=z["entry"][k], exit=z["exit"][k], r=z["r"][k])))
        u = np.unique(A[:, 1]); mo = t.entry.values.astype("datetime64[M]").astype(int); a1 = np.array([r[mo == v].sum() for v in u]); a2 = np.array([(mo == v).sum() for v in u]); b1 = np.array([A[A[:, 1] == v, 2].sum() for v in u]); b2 = np.array([(A[:, 1] == v).sum() for v in u]); w = np.random.default_rng(5).integers(0, len(u), (4000, len(u))); df = a1[w].sum(1) / np.maximum(a2[w].sum(1), 1) - b1[w].sum(1) / b2[w].sum(1)
        out[sym] = dict(moves=int(mv.max()), moves_won=int((per[1:] > 0).sum()), best_move=move(best[0]), without_best_move=record(np.delete(r, q)), best_three_moves=[move(v) for v in best], without_best_three_moves=record(r[~np.isin(mv, best)]), buys=record(r[s > 0]), sells=record(r[s < 0]), drop_with_open_trades=drop_open({sym: t}),
                        gain_over_pool=round(float(me - S.sum() / C.sum()), 4), gain_interval=[round(float(v), 4) for v in np.quantile(df, [0.025, 0.975])], better_than_random_five=luck[0], better_sum_than_random_five=luck[1],
                        best_move_in_the_pool=dict(settings=int(len(np.unique(A[same, 0]))), all_settings_without_it=record(B[:, 2]), better_than_random_five_without_it=fives(S1, C1, ok, pk)[0]), plain_first_five=record(A[np.isin(A[:, 0], plain), 2])); both.append(t)
    # weekends: Bitcoin trades opened on Saturday or Sunday, in 2026 and before, and the five on a broker without weekend prices (bars and signals built from weekdays only)
    t = both[0]; w = (t.entry.dt.dayofweek >= 5).values; r = t.result_R.values; z = load("BTCUSD", "pre"); zw = (z["entry"] // 1440 + 3) % 7 >= 5; zp = np.isin(z["n"], [a["index"] for a in d["markets"]["BTCUSD"]["picks"]])
    b = minutes("BTCUSD"); mk = Hour("BTCUSD", bars=b[b.index.dayofweek < 5]); go = int(np.searchsorted(mk.t, np.datetime64(CUT))); no = [mk.trades(P[a["index"]], a["inputs"], go)[2][:, 3] for a in d["markets"]["BTCUSD"]["picks"]]
    out["weekends"] = dict(opened_on_weekends=record(r[w]), opened_on_weekdays=record(r[~w]), before_2026=dict(all_settings_weekends=record(z["r"][zw]), all_settings_weekdays=record(z["r"][~zw]), five_weekends=record(z["r"][zw & zp]), five_weekdays=record(z["r"][~zw & zp])),
                           five_without_weekend_prices=record(np.concatenate(no)), each_without_weekend_prices=[record(v) for v in no], all_settings_without_weekend_prices=record(np.concatenate([mk.trades(p, points(p, float(z["atr"]), SYM["BTCUSD"]["ref"]), go)[2][:, 3] for p in P])))
    t = pd.concat(both).sort_values("exit", kind="stable"); r = t.result_R.values; m = t.entry.values.astype("datetime64[M]"); ev = sorted([(a, 1) for a in t.entry] + [(b, -1) for b in t.exit], key=lambda v: (v[0], v[1])); now = np.cumsum([v[1] for v in ev])
    o = pd.concat(old).sort_values("exit", kind="stable"); c = np.cumsum(o.r.values); top = np.maximum.accumulate(np.maximum(c, 0)); low = int((top - c).argmax()); day = lambda v: str(np.datetime64(int(v), "m"))[:10]; ev = sorted([(a, 1) for a in o.entry] + [(b, -1) for b in o.exit]); held = np.cumsum([v[1] for v in ev])
    out["all_ten"] = dict(**record(r), drop=drop(r), drop_with_open_trades=drop_open(dict(zip(SYM, both))), months={str(v): round(float(r[m == v].sum()), 1) for v in np.unique(m)}, most_open=int(now.max()),
                          years_they_were_picked_on=dict(drop=round(float((top - c)[low]), 1), top=day(o.exit.values[int(np.argmax(c[:low + 1]))]), low=day(o.exit.values[low]), most_open=int(held.max()))); out["this_way_year_by_year"] = years(); json.dump(out, open(f"{OUT}/facts_2026.json", "w"), indent=1); [print(k, v) for k, v in out.items()]


def match(sym, T):
    """the published list of 2026 against another run of the same presets (T: preset, entry, side, result_R). A listed trade is found when preset and direction are the same and it was opened in the same or a neighbouring hour; each trade is used once"""
    L = pd.read_csv(f"{OUT}/trades_2026_{sym}.csv", parse_dates=["entry"]); free = T.reset_index(drop=True); lost = []
    for q in L.itertuples():
        gap = (free.entry.dt.floor("h") - q.entry.floor("h")).abs()[(free.preset == q.preset) & (free.side == q.side)]
        if len(gap) and gap.min() <= pd.Timedelta("1h"): free = free.drop(gap.idxmin())
        else: lost.append(q.result_R)
    return dict(listed=len(L), found=len(L) - len(lost), only_in_the_list=dict(trades=len(lost), sum=round(float(sum(lost)), 1)), only_here=dict(trades=len(free), sum=round(float(free.result_R.sum()), 1)))


def again(mk, sym):
    """the ten and all 1,600 settings in 2026 on other prices, with the rules and costs of check()"""
    go = int(np.searchsorted(mk.t, np.datetime64(CUT))); at = float(load(sym, "pre")["atr"]); T = []
    for a in json.load(open(f"{OUT}/picks.json"))["markets"][sym]["picks"]:
        i, side, t = mk.trades(P[a["index"]], a["inputs"], go); T.append(pd.DataFrame(dict(preset=a["no"], entry=mk.t[t[:, 1].astype(np.int64)], exit=mk.t[t[:, 2].astype(np.int64)], side=np.where(side[t[:, 0].astype(np.int64)] > 0, "buy", "sell"), result_R=t[:, 3])))
    T = pd.concat(T, ignore_index=True); r = T.result_R.values; m = T.entry.values.astype("datetime64[M]"); A = np.concatenate([mk.trades(p, points(p, at, SYM[sym]["ref"]), go)[2][:, 3] for p in P])
    return dict(first=str(mk.t[go])[:16], last=str(mk.t[-1])[:16], five=dict(**record(r), drop=drop(T.sort_values("exit", kind="stable").result_R.values), months={str(v): round(float(r[m == v].sum()), 1) for v in np.unique(m)}, opened_on_weekends=record(r[(T.entry.dt.dayofweek >= 5).values]), against_the_list=match(sym, T)),
                pool=record(A), picks=[dict(no=int(k), **record(g.result_R.values)) for k, g in T.groupby("preset")])


def second(folder):
    """Bitcoin on a second price source: Binance's futures from December 2025 on, spot before"""
    o = minutes("BTCUSD"); f = K.coin("BTCUSDT", "1m", folder); f = f[f.index <= o.index[-1]]; d = (f.close - o.close.reindex(f.index))[f.index >= CUT].dropna()
    R = dict(prices=f"Binance USD-M futures BTCUSDT, one minute, from {f.index[0]}; against spot in USD (5%, 50%, 95%): {[round(float(v), 1) for v in d.quantile([0.05, 0.5, 0.95])]}", **again(Hour("BTCUSD", bars=pd.concat([o[o.index < f.index[0]], f])), "BTCUSD")); json.dump(R, open(f"{OUT}/second_BTCUSD.json", "w"), indent=1); [print(k, v) for k, v in R.items()]


if __name__ == "__main__":
    if sys.argv[1] == "pool":
        for s in (sys.argv[3].split(",") if len(sys.argv) > 3 else SYM): run_pool(s, CUT if sys.argv[2] == "pre" else None)
    elif sys.argv[1] == "check": setup(); check(sys.argv[2].split(",") if len(sys.argv) > 2 else SYM)
    elif sys.argv[1] == "second": setup(); second(sys.argv[2])
    else: setup(); {"ways": main_ways, "pick": pick, "facts": facts}[sys.argv[1]]()
