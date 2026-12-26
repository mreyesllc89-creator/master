"""Wide calibration: nearly every input of the EA, drawn at random, on charts from 30 minutes to 6 hours (WIDE.md: the plan and the result).
usage, in this order:
  wide.py atr            the usual bar size of Bitcoin and gold on each chart, needed by the related markets
  wide.py run MARKET     every setting's trades on one market; only prices before 2026 are read       -> LOMA_IMPROVE/res/wide_MARKET_pre.npz
  wide.py ways           the ways to pick, tried year by year before 2026, and the one that is used   -> research/results/wide/ways.json, ways.txt
  wide.py inputs         what each input value did before 2026, on all markets                        -> research/results/wide/inputs.csv
  wide.py picture        the inputs that matter most, in one simple picture                           -> research/results/wide/inputs_simple.png
  wide.py ten MARKET     the 1,600 settings of the ten on one of the twelve related markets           -> LOMA_IMPROVE/res/best10_MARKET_pre.npz
  wide.py more           the trial of "ways" on those twelve markets, with two minimums of trades     -> research/results/wide/more.json, more.txt
Every price table is cut at 1 January 2026 before anything is calculated.
LOMA_IMPROVE = working folder with the price tables of get_data.py; res/ in it also needs best10.py's best10_*_pre.npz for "ways". Nothing in it goes to git."""
import json, os, random, sys, time
import numpy as np, pandas as pd, numba as nb
import core as K, best10 as Z
import hump_engine as H, hump_trail as T1, hump_trail2 as T2, xlzc_backtest as B

B.TF_MIN.update(H3=180, H6=360, W1=10080)
CHARTS = ("M30", "H1", "H2", "H3", "H4", "H6")
#: the two steps of the higher-timeframe filter on each chart (weekly EMAs only with 20 or 50 weeks: see trend())
HTF = dict(M30=("H4", "D1"), H1=("H4", "D1"), H2=("H4", "D1"), H3=("H6", "D1"), H4=("D1", "W1"), H6=("D1", "W1"))
#: widest stop in % of the price and the target that stands for "no target". On Bitcoin and gold their product stays under 100, so a sell's target lies above zero; on the related markets numbers() scales the stop, and it can lie below
WIDEST = dict(M30=(4.9, 20.0), H1=(4.9, 20.0), H2=(4.9, 20.0), H3=(9.8, 10.0), H4=(9.8, 10.0), H6=(9.8, 10.0))
#: main markets and the related ones whose record is used as extra evidence: price tables, cost row of core.COST
MARKETS = dict(BTCUSD=("BTCUSDT", ("BTCUSDT_2017_m1", "btc_m1")), XAUUSD=("XAUUSD", ("xau_2006_m1", "xau_m1")),
               ETHUSD=("ETHUSDT", ("ETHUSDT_2017_m1", "ETHUSDT_m1")), BNBUSD=("BNBUSDT", ("BNBUSDT_m1",)), XRPUSD=("XRPUSDT", ("XRPUSDT_m1",)), SOLUSD=("SOLUSDT", ("SOLUSDT_m1",)),
               **{m: (m, (f"{m}_m1",)) for m in ("XAGUSD", "WTICOUSD", "EURUSD", "GBPUSD", "USDJPY", "NAS100USD", "SPX500USD", "DE30EUR")})
RELATED = dict(BTCUSD=("ETHUSD", "BNBUSD", "XRPUSD", "SOLUSD"), XAUUSD=("XAGUSD", "WTICOUSD", "EURUSD", "GBPUSD", "USDJPY", "NAS100USD", "SPX500USD", "DE30EUR"))
REF = dict(BTCUSD=100000.0, XAUUSD=4000.0)                              # ReferencePrice of the presets
PER_CHART = 5000                                                       # settings drawn for each chart
SEED = "loma-wide-2026-12-25"

# ----------------------------------------------------------------------------- the inputs and their values
ENTRY = {k: K.GRID[k] for k in ("big_mult", "hist", "big_min_bars", "stoch_req", "pb_min_bars", "pb_max_ratio", "break_ratio", "max_signals", "trend_max_bars", "macd", "stoch_k", "stoch_lv",
                                "htf_step", "htf_ema", "buf", "min_risk", "anticip", "min_rr")}
#: a value named twice is drawn twice as often. sides 0 both, 1 buys only, -1 sells only; turn: StochTurnBars (0 = filter off); hours: minutes of the server's day; hold: bars of the chart
MORE = dict(skip_big=[1, 1, 1, 0], sides=[0, 0, 1, -1], turn=[0, 0, 0, 3, 5, 10], hours=[(0, 1440), (0, 1440), (420, 1200), (720, 1200)], weekend=[0, 0, 1], hold=[0, 0, 0, 12, 24, 48, 96],
            target=["none", "none", "none", 1.5, 2.0, 3.0, 5.0, "hump", "hump"])
#: TrailMode of the EA with its values (start, distance, TrailParam); None = no trailing. ATR modes in ATR of the chart, "percent" too (turned into % with the chart's typical ATR)
TRAIL = {"none": [(0.0, 0.0, 0)],
         "R": [(a, b, 0) for a in (0.5, 1.0, 1.5, 2.0, 3.0) for b in (0.5, 1.0, 1.5, 2.0, 3.0)],
         "atr": [(a, b, 0) for a in (1.0, 2.0, 3.0, 4.0) for b in (1.0, 2.0, 3.0, 4.0)],
         "percent": [(a, b, 0) for a in (1.0, 2.0, 3.0, 4.0) for b in (1.0, 2.0, 3.0, 4.0)],
         "profitlock": [(a, b, 0) for a in (1.0, 1.5, 2.0, 3.0) for b in (0.3, 0.5, 0.7)],
         "step": [(a, 0.0, 0) for a in (0.5, 1.0, 1.5, 2.0)],
         "chandelier": [(a, b, 0) for a in (0.0, 1.0, 2.0) for b in (2.0, 3.0, 4.0, 5.0)],
         "candles": [(a, 0.0, n) for a in (0.0, 1.0, 2.0) for n in (2, 3, 5, 8, 13)],
         "ema": [(a, 0.0, n) for a in (0.0, 1.0, 2.0) for n in (10, 20, 34, 50)],
         "sma": [(a, 0.0, n) for a in (0.0, 1.0, 2.0) for n in (10, 20, 50)],
         "psar": [(a, 0.0, n) for a in (0.0, 1.0, 2.0) for n in (0, 1, 2)],
         "bollinger": [(a, 0.0, n) for a in (0.0, 1.0, 2.0) for n in (0, 1)],
         "htfcandle": [(a, 0.0, 240) for a in (0.0, 1.0, 2.0)],          # the EA takes 15, 30, 60 or 240 minutes, a multiple of the chart's own: M30, H1 and H2 only
         "pivots": [(a, 0.0, n) for a in (0.0, 1.0, 2.0) for n in (2, 3, 5)],
         "hump": [(a, 0.0, 0) for a in (0.0, 1.0, 2.0)]}
MODE = dict(R=0, atr=1, percent=2, profitlock=3, step=4, chandelier=5, candles=6, ema=7, sma=8, psar=9, bollinger=10, htfcandle=11, pivots=12, hump=13)      # the EA's TrailMode
KIND = dict(none=0, R=1, step=2, atr=3, percent=4, profitlock=5, chandelier=6, candles=7, ema=7, sma=7, psar=7, bollinger=7, htfcandle=7, pivots=7, hump=7)       # play()'s number


def draw(chart, n=PER_CHART, seed=SEED):
    rng = random.Random(f"{seed}-{chart}"); out = []; kinds = [k for k in TRAIL if k != "htfcandle" or B.TF_MIN[chart] in (30, 60, 120)] + ["R", "R"]      # the EA's own trailing three times as often
    while len(out) < n:
        p = dict(chart=chart, **{k: rng.choice(v) for k, v in ENTRY.items()}, **{k: rng.choice(v) for k, v in MORE.items()}); p["kind"] = rng.choice(kinds); p["ts"], p["td"], p["tp"] = rng.choice(TRAIL[p["kind"]])
        if p["kind"] == "none" and p["target"] == "none": continue       # nothing would ever take the profit
        out.append(p)
    return out


def pool():
    return [p for c in CHARTS for p in draw(c)]


def trend(p):
    """higher timeframe and EMA period of the trend filter, None without it"""
    if not p["htf_step"]: return None
    f = HTF[p["chart"]][p["htf_step"] - 1]; return f, {20: 20, 50: 50, 100: 20, 200: 50}[p["htf_ema"]] if f == "W1" else p["htf_ema"]


def tags(p):
    """the input values of a setting as names; a value that has no effect in this setting is left out"""
    t = [f"chart={p['chart']}"] + [f"{k}={p[k]}" for k in ("big_mult", "hist", "big_min_bars", "stoch_req", "pb_min_bars", "pb_max_ratio", "break_ratio", "max_signals", "trend_max_bars", "macd", "buf", "min_risk", "skip_big", "sides", "turn", "hours", "weekend", "hold", "target")]
    if p["stoch_req"]: t += [f"stoch_k={p['stoch_k']}", f"stoch_lv={p['stoch_lv']}"]
    t += [f"trend={trend(p)[0]}", f"trend={trend(p)[0]},ema={trend(p)[1]}"] if p["htf_step"] else ["trend=none"]
    if p["target"] == "hump": t += [f"anticip={p['anticip']}", f"min_rr={p['min_rr']}"]
    return t + [f"trail={p['kind']}"] + ([f"trail={p['kind']},start={p['ts']}"] if p["kind"] != "none" else []) + ([f"trail={p['kind']},distance={p['td']}"] if p["td"] else []) + ([f"trail={p['kind']},param={p['tp']}"] if p["kind"] in ("candles", "ema", "sma", "psar", "bollinger", "pivots") else [])


# ----------------------------------------------------------------------------- one position at a time, minute by minute
@nb.njit(cache=True)
def play(e0, side, ref, tref, atr, buf, mn, mx, o, h, l, c, day, tod, week, tb, half, rate, tp_mode, rr, anticip, min_rr, kind, ts, td, up, dn, aux, s0, s1, hold, wkend, start, usd):
    """What the EA does with each signal. Prices are mids; the EA buys at the ask, sells at the bid, half a spread away. buf, mn, mx: stop buffer, smallest and widest stop as shares of the bid.
    A minute is read worst first: price at its open (time exits, a stop moved at the open, gaps), stop, target, then the trailing.
    kind 0 none; 1 R and 2 step move the stop inside the minute (the EA does so on every tick); 3 atr, 4 percent, 5 profit lock, 6 chandelier (aux = ATR per chart bar), 7 a level (up for sells, dn for buys) move it at
    the open of a minute from completed minutes and the last completed chart bar tb. half: half the round-trip cost as a share of the price (usd > 0: in dollars instead); rate: overnight charge per year.
    Returns signal number, entry row, exit row, net R, stop distance, how it ended (1 stop, 2 target, 3 holding time, 4 weekend, 0 still open at the last minute, valued there), best price in R."""
    n = len(o); out = np.empty((len(e0), 7)); m = 0; busy = -1
    for k in range(len(e0)):
        e = e0[k]; s = side[k]
        if e < start or e >= n or e <= busy: continue
        if not (s0 <= tod[e] < s1): continue
        if wkend == 1 and (day[e] + 3) % 7 == 4 and tod[e] >= 1380: continue
        hs = usd if usd > 0 else o[e] * half; bid = o[e] - hs; ent = o[e] + s * hs; stop = ref[k] - s * (buf * bid + hs); risk = (ent - stop) * s
        if not risk > 2 * hs or risk < mn * bid or risk > mx * bid: continue                                  # a stop inside the spread is refused by the EA
        tp = ent + s * rr * risk if tp_mode == 1 else tref[k] - anticip * (tref[k] - ent) - s * hs
        if (tp - ent) * s < min_rr * risk or (tp - ent) * s <= 0: continue
        unit = risk if (kind == 1 or kind == 2 or kind == 5) else (atr[k] if kind == 3 else 0.01 * ent)
        px = np.nan; how = 0; best = 0.0; j = e; pad = buf * ent + hs
        while j < n:
            q = o[j] - s * hs
            if j > e:
                if hold > 0 and j - e >= hold: px = q; how = 3; break
                if wkend == 1 and week[j] > week[e]: px = q; how = 4; break
                if kind >= 3:
                    w = np.nan
                    if kind <= 5:
                        if best >= ts * unit: w = ent + s * (best - td * unit) if kind < 5 else ent + s * td * best
                    elif ts <= 0 or best >= ts * risk:
                        i = tb[j]
                        if i >= 0: w = ent + s * (best - td * aux[i]) if kind == 6 else (dn[i] - pad if s > 0 else up[i] + pad)
                    if w == w and (w - stop) * s > 0: stop = w
                if (q - stop) * s <= 0: px = q; how = 1; break
            ad = (l[j] if s > 0 else h[j]) - s * hs; fa = (h[j] if s > 0 else l[j]) - s * hs
            if (ad - stop) * s <= 0: px = stop; how = 1; break
            f = (fa - ent) * s
            if (fa - tp) * s >= 0:
                px = q if (j > e and (q - tp) * s > 0) else tp; how = 2; best = max(best, (tp - ent) * s); break
            if f > best: best = f
            if (kind == 1 or kind == 2) and f >= ts * unit:
                w = fa - s * td * unit if kind == 1 else ent + s * (np.floor(f / (ts * unit)) - 1.0) * ts * unit
                if (w - stop) * s > 0:
                    stop = w
                    if (c[j] - s * hs - stop) * s <= 0: px = stop; how = 1; break
            j += 1
        if how == 0: j = n - 1; px = c[j] - s * hs
        out[m, 0] = k; out[m, 1] = e; out[m, 2] = j; out[m, 3] = (px - ent) * s / risk - o[e] * rate / 365.0 * (day[j] - day[e]) / risk; out[m, 4] = risk; out[m, 5] = how; out[m, 6] = best / risk; m += 1; busy = j
    return out[:m]


def bars_of(m1, name):
    """chart bars in server time; weeks start on Sunday as in MetaTrader"""
    if name != "W1": return B.resample(m1, name)
    return m1.resample("W-SUN", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


class Market:
    def __init__(self, name, end=None, bars=None):
        cost, files = MARKETS[name]; bps, rate = K.COST[cost]; self.name = name; self.half, self.rate = bps * K.BPS / 2, rate
        if bars is None:
            bars = pd.concat([pd.read_pickle(f"{K.HERE}/{f}.pkl")[["open", "high", "low", "close"]] for f in files]); bars = bars[~bars.index.duplicated()].sort_index()
            if end is not None: bars = bars[bars.index < end]
        self.b = bars; self.t = bars.index.values.astype("datetime64[m]").astype(np.int64); self.o, self.h, self.l, self.c = (bars[k].values.astype(float) for k in ("open", "high", "low", "close"))
        self.day = self.t // 1440; self.tod = self.t % 1440; self.week = (self.t - (1 * 1440 + 1380)) // 10080                        # 1 January 1970 was a Thursday: number of Fridays 23:00 passed
        self.name_, self.T = None, None; self.hb = {}

    def tf(self, name):
        """one chart at a time is kept: bars, the minute row at which a signal of each bar is entered, ATR"""
        if self.name_ == name: return self.T
        t = bars_of(self.b, name); P = B.TF_MIN[name]; op = t.index.values.astype("datetime64[m]").astype(np.int64); shut = op + P; row = np.searchsorted(self.t, shut); ok = row < len(self.t)
        first = self.t[np.clip(row, 0, len(self.t) - 1)]; er = np.where(ok & (first - shut < 2 * P), row, -1).astype(np.int64)      # EvaluateSignal: the new bar opens at most one period late
        self.name_ = name; self.T = dict(t=t, shut=shut, new=np.where(er >= 0, first // P * P, shut), er=er, hi=t.high.values.astype(float), lo=t.low.values.astype(float), atr=T2.wilder_atr(t, 14), tb=(np.searchsorted(shut, self.t, side="right") - 1).astype(np.int64), macd={}, stk={}, bias={}, lvl={}, turn={})
        return self.T

    def atr_share(self, name):
        d = self.tf(name); t = d["t"]; k = (t.index >= Z.ATR_YEARS[0]) & (t.index < Z.ATR_YEARS[1]); return float(np.nanmedian(d["atr"][k] / t.close.values[k]))

    def macd(self, d, key):
        if key not in d["macd"]:
            c = d["t"].close; m = (B.ema(c, key[0]) - B.ema(c, key[1])).values.copy(); m[:max(60, 2 * key[1])] = np.nan; d["macd"][key] = m
        return d["macd"][key]

    def bias(self, d, htf, n):
        if (htf, n) not in d["bias"]:
            if htf not in self.hb: self.hb[htf] = bars_of(self.b, htf)
            hb = self.hb[htf]; v = np.sign(hb.close - B.ema(hb.close, n)).values; shut = hb.index.values.astype("datetime64[m]").astype(np.int64) + B.TF_MIN[htf]; q = np.searchsorted(shut, d["new"], side="right") - 1      # last closed bar when the new chart bar opens
            d["bias"][(htf, n)] = np.where(q >= 0, v[np.clip(q, 0, None)], 0.0)
        return d["bias"][(htf, n)]

    def turned(self, d, n):
        """R7b: the Stochastic(7,1,7) was at the extreme on one of the last n bars and has turned on the signal bar; +1 buys allowed, -1 sells allowed (two rows)"""
        if n not in d["turn"]:
            m, sg = B.stoch(d["t"], 7, 1, 7); hi, lo = m.rolling(n).max(), m.rolling(n).min(); d["turn"][n] = (((lo <= 20) & ((m > sg) | (m > 20))).values, ((hi >= 80) & ((m < sg) | (m < 80))).values)
        return d["turn"][n]

    def levels(self, d, p, name):
        key = (p["kind"], p["tp"], p["macd"] if p["kind"] == "hump" else 0)
        if key not in d["lvl"]:
            t, n = d["t"], p["tp"]; c = t.close
            if p["kind"] == "candles": a, b = t.high.rolling(n).max(), t.low.rolling(n).min()
            elif p["kind"] == "ema": a = B.ema(c, n).copy(); a.iloc[:n] = np.nan; b = a
            elif p["kind"] == "sma": a = b = c.rolling(n).mean()
            elif p["kind"] == "bollinger": m, s = c.rolling(20).mean(), c.rolling(20).std(ddof=0) * (n + 1); a, b = m + s, m - s
            elif p["kind"] == "psar": a, b = T1.psar_levels(d["hi"], d["lo"], *T1.PSAR[n])
            elif p["kind"] == "pivots": a, b = T2.pivot_levels(d["hi"], d["lo"], n)
            elif p["kind"] == "hump": a, b = T1.hump_levels(d["hi"], d["lo"], self.macd(d, p["macd"]))
            else:
                hb = B.resample(self.b, "H4"); shut = hb.index.values.astype("datetime64[m]").astype(np.int64) + 240; q = np.searchsorted(shut, d["shut"], side="right") - 1; a, b = (np.where(q >= 0, hb[k].values[np.clip(q, 0, None)], np.nan) for k in ("high", "low"))
            d["lvl"][key] = tuple(np.asarray(v, float) for v in (a, b))
        return d["lvl"][key]

    def signals(self, p):
        """bar, direction, stop and target reference of every signal the EA would try to enter"""
        d = self.tf(p["chart"])
        if p["stoch_k"] not in d["stk"]: d["stk"][p["stoch_k"]] = B.stoch(d["t"], p["stoch_k"], 1, 7)[0].values.astype(float)
        s = H.signals(d["hi"], d["lo"], self.macd(d, p["macd"]), d["stk"][p["stoch_k"]], p["big_mult"], p["hist"], p["big_min_bars"], p["stoch_req"], p["pb_min_bars"], p["pb_max_ratio"], p["break_ratio"], p["max_signals"], p["trend_max_bars"],
                      p["sides"], 0, p["skip_big"], float(p["stoch_lv"][0]), float(p["stoch_lv"][1]))
        i = s[:, 0].astype(np.int64); k = d["er"][i] >= 0
        if p["htf_step"]: k &= self.bias(d, *trend(p))[i] == s[:, 1]
        if p["turn"]: a, b = self.turned(d, p["turn"]); k &= np.where(s[:, 1] > 0, a[i], b[i])
        return d, i[k], s[k, 1], s[k, 2], s[k, 3]

    def trades(self, p, x, start=0, free=False, usd=0.0):
        """x: the distances of the setting as shares of the price and the trailing's own numbers (numbers())"""
        d, i, side, ref, tref = self.signals(p); kind = KIND[p["kind"]]; z = np.zeros(1); up, dn = self.levels(d, p, p["chart"]) if kind == 7 else (z, z); hump = p["target"] == "hump"
        r = play(d["er"][i], side, ref, tref, d["atr"][i], x["buf"], x["mn"], x["mx"], self.o, self.h, self.l, self.c, self.day, self.tod, self.week, d["tb"], 0.0 if free else self.half, 0.0 if free else self.rate, 0 if hump else 1,
                 x["rr"], p["anticip"], p["min_rr"] if hump else 0.0, kind, x["ts"], x["td"], up, dn, d["atr"] if kind == 6 else z, p["hours"][0], p["hours"][1], p["hold"] * B.TF_MIN[p["chart"]], p["weekend"], start, usd)
        return i, side, r


def numbers(p, share, main=None, ref=None):
    """the setting's distances as shares of the price and the trailing's numbers. share: the chart's typical ATR as a share of the price (2023 to 2025).
    main: the same of the main market (on a related market the widest stop is scaled with it). ref: ReferencePrice of the presets; the distances are then whole points of 0.01, as in the preset"""
    mx, far = WIDEST[p["chart"]]; pc = p["kind"] == "percent"; pt = (lambda v: round(v * ref / 0.01) * 0.01 / ref) if ref else (lambda v: v); q = lambda v: round(v * share * 100, 2 if share > 0.002 else 3)
    return dict(buf=pt(p["buf"] * share), mn=pt(p["min_risk"] * share), mx=pt(mx / 100 * (share / main if main else 1.0)), rr=far if p["target"] == "none" else p["target"] if p["target"] != "hump" else 0.0, ts=q(p["ts"]) if pc else p["ts"], td=q(p["td"]) if pc else p["td"])


def main_of(name):
    return next((m for m, v in RELATED.items() if name in v), None)


def run(name, charts=CHARTS):
    """the whole pool on one market, before 2026"""
    t0 = time.time(); mk = Market(name, Z.CUT); m = main_of(name); base = json.load(open(f"{K.HERE}/res/wide_atr.json"))[m] if m else None; out = []
    for c in charts:
        at = mk.atr_share(c); b = CHARTS.index(c) * PER_CHART
        for n, p in enumerate(draw(c)):
            i, side, r = mk.trades(p, numbers(p, at, base[c] if m else None, REF.get(name)))
            if len(r): out.append((np.full(len(r), b + n, np.int32), mk.t[r[:, 1].astype(np.int64)].astype(np.int32), mk.t[r[:, 2].astype(np.int64)].astype(np.int32), side[r[:, 0].astype(np.int64)].astype(np.int8), r[:, 3].astype(np.float32), r[:, 5].astype(np.int8)))
        print(f"{name} {c}: {sum(len(v[0]) for v in out)} trades so far ({time.time() - t0:.0f}s)", flush=True)
    n, e, x, s, r, how = (np.concatenate(v) for v in zip(*out)); assert mk.t[-1] < mins(2026)
    np.savez_compressed(f"{K.HERE}/res/wide_{name}_pre.npz", n=n, entry=e, exit=x, side=s, r=r, how=how, first=mk.t[0], last=mk.t[-1])


# ----------------------------------------------------------------------------- how to pick, tried on the years before 2026
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "wide"); YEARMIN = 525960.0; MINTR, FEWEST, TOP = 6, 30, 50      # at least 6 trades a year and 30 in all
FIRST = dict(BTCUSD=2020, XAUUSD=2011); mins = lambda y: int(np.datetime64(f"{y}-01-01", "m").astype(np.int64)); month = lambda t: t.astype("datetime64[m]").astype("datetime64[M]").astype(int)
WAYS = ("as the ten", "one-hour chart, all inputs", "all charts, all inputs", "all charts, all inputs, related markets")


def setup():
    global P, N, KEYS, DM, HOUR
    P = pool(); N = len(P); T = [tags(p) for p in P]; KEYS = list(dict.fromkeys(t for v in T for t in v)); at = {k: i for i, k in enumerate(KEYS)}; DM = np.zeros((N, len(KEYS)))
    for i, v in enumerate(T): DM[i, [at[t] for t in v]] = 1.0
    HOUR = np.array([p["chart"] == "H1" for p in P])


def load(name):
    z = np.load(f"{K.HERE}/res/wide_{name}_pre.npz"); return {k: z[k] for k in z.files}


def own(n, r, size):
    """own record: average trade divided by its uncertainty (t value); number of trades"""
    c = np.bincount(n, minlength=size); q = np.maximum(c, 1); m = np.bincount(n, r, size) / q; sd = np.sqrt(np.maximum(np.bincount(n, r.astype(float) ** 2, size) / q - m * m, 1e-9)); return np.where(c > 1, m / (sd / np.sqrt(q)), -9.0), c


def similar(t, ok, lam=20.0):
    """record of similar settings: every input value's share of the t value (ridge over all settings), added up for the setting's own values"""
    X = DM[ok] - DM[ok].mean(0); y = t[ok]; return (DM - DM[ok].mean(0)) @ np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ (y - y.mean()))


def place(x, ok):
    o = np.full(len(x), -9.0); o[ok] = np.argsort(np.argsort(x[ok], kind="stable"), kind="stable") / ok.sum(); return o


def scores(z, rel, cut, ways=WAYS[1:]):
    """score and admitted settings of each way with what was known at the minute cut"""
    k = z["exit"] < cut; t, c = own(z["n"][k], z["r"][k], N); ok = c >= max(FEWEST, MINTR * (cut - z["first"]) / YEARMIN); out = {}
    if WAYS[1] in ways: h = ok & HOUR; out[WAYS[1]] = (place(t, h) + place(similar(t, h), h), h)
    if WAYS[2] in ways or WAYS[3] in ways: base = place(t, ok) + place(similar(t, ok), ok); out[WAYS[2]] = (base, ok)
    if WAYS[3] in ways: k = rel["exit"] < cut; q, d = own(rel["n"][k], rel["r"][k], N); both = ok & (d >= FEWEST); out[WAYS[3]] = (place(t, both) + place(similar(t, both), both) + place(q, both) + place(similar(q, both), both), both)
    return {w: out[w] for w in ways}, t, c


def getter(z, cut):
    """the trades of a setting as (four-hour block of the entry, direction)"""
    st = np.searchsorted(z["n"], np.arange(N + 1)); key = z["entry"].astype(np.int64) // 240 * 2 + (z["side"] > 0); C = {}

    def sets(i):
        if i not in C: a, b = st[i], st[i + 1]; C[i] = set(key[a:b][z["exit"][a:b] < cut].tolist())
        return C[i]
    return sets


def first(score, ok, sets, k=5, lim=0.5):
    """the k best; a setting that shares more than half of its trades with a better one is left out"""
    out = []
    for i in np.argsort(-np.where(ok, score, -1e9), kind="stable"):
        if not ok[i] or len(out) == k: break
        if all(len(sets(i) & sets(j)) <= lim * min(len(sets(i)), len(sets(j))) for j in out): out.append(int(i))
    return out


def related(name):
    L = [load(m) for m in RELATED[name]]; return {k: np.concatenate([z[k] for z in L]) for k in ("n", "exit", "r")}


def result(z, sel, y):
    """trades opened in year y by the settings sel: how many, won, lost, sum by month"""
    k = (z["entry"] >= mins(y)) & (z["entry"] < mins(y + 1)); k[k] = np.isin(z["n"][k], sel); r = z["r"][k].astype(float)
    return dict(trades=int(len(r)), won=float(np.maximum(r, 0).sum()), lost=float(np.maximum(-r, 0).sum()), months=np.bincount(month(z["entry"][k].astype(np.int64)) - (y - 1970) * 12, r, 12).tolist() if len(r) else [0.0] * 12)


def yearly(name):
    """each year in turn: pick with what was known before it, look at the picks in that year"""
    z = load(name); rel = related(name); R = {w: {"five": [], "best 50": []} for w in WAYS}; Z.setup(); o = Z.load(name, "pre"); o["first"] = o["entry"].min()
    for y in range(FIRST[name], 2026):
        S = scores(z, rel, mins(y))[0]; sets = getter(z, mins(y)); old = Z.scores(o, y, False)[0]["own record and similar settings"]; zs = Z.getter(o, mins(y))
        for w in WAYS:
            (v, ok), src, pk = (S[w], z, None) if w != WAYS[0] else (old, o, Z.first(old[0], old[1], zs)); pk = pk or first(v, ok, sets); top = np.argsort(-np.where(ok, v, -1e9), kind="stable")[:TOP]
            R[w]["five"].append(dict(year=y, admitted=int(ok.sum()), picks=pk, charts=[P[i]["chart"] for i in pk] if w != WAYS[0] else ["H1"] * len(pk), **result(src, pk, y))); R[w]["best 50"].append(dict(year=y, **result(src, top, y)))
    return R


def ratio(L):
    """average month divided by the usual swing of a month, per year (the higher, the more gain for the same ups and downs)"""
    m = np.concatenate([a["months"] for a in L]); return float(m.mean() / m.std(ddof=1) * 12 ** 0.5)


def decide(R):
    """WIDE.md: a new way replaces the old one only if it is better with five picks and with the best 50, on the average of Bitcoin and gold; of several, the best one with the best 50"""
    v = {w: [float(np.mean([ratio(R[m][w][k]) for m in RELATED])) for k in ("five", "best 50")] for w in WAYS}; good = [w for w in WAYS[1:] if v[w][0] > v[WAYS[0]][0] and v[w][1] > v[WAYS[0]][1]]
    return v, max(good, key=lambda w: v[w][1]) if good else None


def leads(R, w, k, draws=20000):
    """how sure the lead of a way over the old one is: the months are drawn again (the same ones for both ways); lead and the range that holds 9 of 10 draws, for both markets together and each alone"""
    g = np.random.default_rng(1); f = lambda v: v.mean(-1) / v.std(-1, ddof=1) * 12 ** 0.5; now, again = {}, {}
    for m in RELATED: a, b = (np.concatenate([x["months"] for x in R[m][v][k]]) for v in (w, WAYS[0])); q = g.integers(0, len(a), (draws, len(a))); now[m], again[m] = f(a) - f(b), f(a[q]) - f(b[q])
    now["both"], again["both"] = (sum(d[m] for m in RELATED) / len(RELATED) for d in (now, again)); return {m: [round(float(x), 2) for x in (now[m], *np.quantile(again[m], (0.05, 0.95)))] for m in ("both", *RELATED)}


def main_ways():
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(2, initializer=setup) as q: R = dict(zip(RELATED, q.map(yearly, RELATED)))
    v, best = decide(R); T = ["Ways to pick, tried on the years before 2026: at the start of each year (Bitcoin 2020 to 2025, gold 2011 to 2025) five settings were picked with what was known then and looked at in that year.",
                              "ratio: average month divided by the usual swing of a month, per year. PF: won per 1.00 lost. best 50: the 50 settings with the best scores instead of the five picks."]
    for w in WAYS:
        T.append(f"{w}: ratio on the average of both markets {v[w][0]:+.2f} (five picks), {v[w][1]:+.2f} (best 50)")
        for m in RELATED:
            for k in ("five", "best 50"):
                L = R[m][w][k]; a = lambda q: sum(x[q] for x in L); n = len(L) * (TOP if k == "best 50" else 5); T.append(f"    {m} {k:8s} ratio {ratio(L):+.2f}, PF {a('won') / a('lost'):.2f}, {(a('won') - a('lost')) / a('trades'):+.3f}R a trade, {a('trades')} trades, {(a('won') - a('lost')) / n:+.1f}R a year and setting, years above zero {sum(x['won'] > x['lost'] for x in L)} of {len(L)}")
    T.append(f"Used: {best or 'none of the new ways beats the old one on both'}"); L = {w: {k: leads(R, w, k) for k in ("five", "best 50")} for w in WAYS[1:]}; T.append("Lead of each new way over the old one in the ratio; in brackets the range that holds 9 of 10 draws when the months are drawn again:")
    T += [f"    {w}, {k}: " + ", ".join(f"{m} {a:+.2f} ({lo:+.2f} to {hi:+.2f})" for m, (a, lo, hi) in L[w][k].items()) for w in L for k in L[w]]
    os.makedirs(OUT, exist_ok=True); open(f"{OUT}/ways.txt", "w").write("\n".join(T) + "\n"); json.dump(dict(ratios=v, used=best, leads=L, years=R), open(f"{OUT}/ways.json", "w"), indent=0); print("\n".join(T))


# ----------------------------------------------------------------------------- the same trial on the twelve related markets (WIDE.md, section 6)
GROUPS = [(m, *RELATED[m]) for m in RELATED]; TWELVE = [m for g in GROUPS for m in g[1:]]; LEAST = (6, 20)       # smallest number of trades a year of the new ways: that of the trial above, that of the ten
SINCE = dict({m: 2012 for m in GROUPS[1]}, **FIRST, ETHUSD=2020, BNBUSD=2022, XRPUSD=2022, SOLUSD=2023)             # first year of the trial: two years of prices before it


def run_ten(name, end=Z.CUT):
    """the 1,600 one-hour settings of the ten with their fixed exit on one market, stored as best10.py stores them"""
    t0 = time.time(); Z.setup(); mk = Market(name, end); m = main_of(name); at = mk.atr_share("H1"); base = json.load(open(f"{K.HERE}/res/wide_atr.json"))[m]["H1"] if m else None; out = []
    for n, p in enumerate(Z.P):
        p = dict(p, chart="H1", sides=0, turn=0, hours=(0, 1440), weekend=0, hold=0, target="none", kind="R", ts=1.0, td=1.0, tp=0, skip_big=1); i, side, r = mk.trades(p, numbers(p, at, base, REF.get(name))); k = r[:, 0].astype(np.int64)
        out.append((np.full(len(r), n, np.int32), i[k], side[k].astype(np.int8), mk.t[r[:, 1].astype(np.int64)], mk.t[r[:, 2].astype(np.int64)], r[:, 3]))
    print(f"{name}: {sum(len(v[0]) for v in out)} trades of the {len(Z.P)} settings of the ten ({time.time() - t0:.0f}s)", flush=True); return dict(zip(("n", "bar", "side", "entry", "exit", "r"), (np.concatenate(v) for v in zip(*out))))


def elsewhere(job):
    """yearly(), unchanged, on any of the 14 markets: the related markets are the others of its group, and the new ways need at least so many trades a year"""
    global MINTR; name, MINTR = job; RELATED[name] = tuple(m for g in GROUPS if name in g for m in g if m != name); FIRST[name] = SINCE[name]; return yearly(name)


def more(R, draws=20000):
    """R: elsewhere() for every market and minimum. The four ways on the average of the twelve markets, the lead over the old way with the calendar months drawn again (the same months for all markets and both ways), and the rule of section 6"""
    g = np.random.default_rng(1); M0 = (min(SINCE.values()) - 1970) * 12; q = g.integers(0, (2026 - 1970) * 12 - M0, (draws, (2026 - 1970) * 12 - M0)); T = []; out = {}

    def line(m, least, w, k):
        x = np.full(q.shape[1], np.nan); v = np.concatenate([a["months"] for a in R[m, least][w][k]]); x[-len(v):] = v; return x
    f = lambda x: np.nanmean(x, -1) / np.nanstd(x, -1, ddof=1) * 12 ** 0.5; trade = lambda L: (sum(a["won"] - a["lost"] for a in L)) / max(sum(a["trades"] for a in L), 1)
    for ms, title in ((TWELVE, "twelve markets"), (list(RELATED)[:2], "Bitcoin and gold")):
        for least in LEAST:
            T.append(f"{title}, the new ways need {least} trades a year (the old way 20): averages over the markets; ratio, average trade, trades a year of one setting; lead in the ratio with the range that holds 9 of 10 draws"); base = {}
            for w in WAYS:
                for k in ("five", "best 50"):
                    X = {m: line(m, least, w, k) for m in ms}; now = np.mean([f(X[m]) for m in ms]); tr = np.mean([trade(R[m, least][w][k]) for m in ms]); n = np.mean([sum(a["trades"] for a in R[m, least][w][k]) / len(R[m, least][w][k]) / (TOP if k == "best 50" else 5) for m in ms])
                    again = np.mean([f(X[m][q]) for m in ms], 0); base.setdefault(k, (now, tr, again)); lo, hi = np.quantile(again - base[k][2], (0.05, 0.95)); out[f"{title}|{least}|{w}|{k}"] = dict(ratio=float(now), trade=float(tr), lead=float(now - base[k][0]), low=float(lo), high=float(hi), lead_trade=float(tr - base[k][1]))
                    T.append(f"    {w:42s}{k:8s} ratio {now:+.2f}, {tr:+.3f}R a trade, {n:.0f} trades a year" + (f", lead {now - base[k][0]:+.2f} ({lo:+.2f} to {hi:+.2f})" if w != WAYS[0] else ""))
    v = lambda least, w, k: out[f"twelve markets|{least}|{w}|{k}"]; good = [w for w in WAYS[1:] if all(v(n, w, "five")["lead"] > 0 and v(n, w, "best 50")["low"] > 0 and v(n, w, "best 50")["lead_trade"] > 0 for n in LEAST)]
    used = max(good, key=lambda w: v(LEAST[0], w, "best 50")["ratio"]) if good else None; T.append(f"Used after all: {used or 'none of the new ways'}"); return T, out, used


def main_more():
    import multiprocessing as mp
    jobs = [(m, least) for least in LEAST for g in GROUPS for m in g]
    with mp.get_context("spawn").Pool(3, initializer=setup) as q: R = dict(zip(jobs, q.map(elsewhere, jobs, chunksize=1)))
    T, out, used = more(R); short = lambda x: json.loads(json.dumps(x), parse_float=lambda v: round(float(v), 4)); json.dump(short(dict(used=used, table=out, years={f"{m}|{n}": R[m, n] for m, n in jobs})), open(f"{OUT}/more.json", "w"), separators=(",", ":")); open(f"{OUT}/more.txt", "w").write("\n".join(T) + "\n"); print("\n".join(T))


def main_inputs(deals=24):
    """what each input value did before 2026: the average trade with it against the average of all, in R, market by market. Counted three ways: every admitted setting once; every trade once;
    all input values side by side in one ridge regression over the settings, which takes out what comes from the other inputs. A value holds if all three ways agree: the same side on at least 10 of the 14 markets and 0.005R or more"""
    names = list(RELATED) + [m for v in RELATED.values() for m in v]; L = []
    for m in names: z = load(m); c = np.bincount(z["n"], minlength=N).astype(float); s = np.bincount(z["n"], z["r"], N); L.append((c, s, s / np.maximum(c, 1), c >= max(FEWEST, MINTR * (mins(2026) - z["first"]) / YEARMIN)))

    def effects(M):
        D = []; sizes = []
        for c, s, a, ok in L:
            X = M[ok]; Y = X - X.mean(0); size = X.sum(0); mean = a[ok].mean()
            d = np.array([X.T @ a[ok] / np.maximum(size, 1) - mean, M.T @ s / np.maximum(M.T @ c, 1) - s.sum() / c.sum(), np.linalg.solve(Y.T @ Y + 20 * np.eye(len(KEYS)), Y.T @ (a[ok] - mean))]); d[:, size < 20] = np.nan; D.append(d); sizes.append(size)
        D = np.array(D); better, known = (D > 0).sum(0), (~np.isnan(D)).sum(0); avg = np.nansum(D, 0) / np.maximum(known, 1); return D, sizes, better, known, avg, ((better >= 10) & (avg >= 0.005)).all(0) | ((known - better >= 10) & (avg <= -0.005)).all(0)
    D, sizes, better, known, avg, holds = effects(DM); mean = [a[ok].mean() for _, _, a, ok in L]; os.makedirs(OUT, exist_ok=True)
    with open(f"{OUT}/inputs.csv", "w") as g:
        g.write("input_value,settings_bitcoin,settings_gold,bitcoin,gold,average_14_markets,better_on,every_trade_once,better_on,side_by_side,better_on,holds_all_three_ways\n"); g.write(f"average setting,,,{mean[0]:.4f},{mean[1]:.4f},{np.mean(mean):.4f},{sum(v > 0 for v in mean)} of 14 above zero,,,,,\n")
        for i, k in enumerate(KEYS): g.write(f"\"{k}\",{int(sizes[0][i])},{int(sizes[1][i])},{D[0, 0, i]:+.4f},{D[1, 0, i]:+.4f}," + ",".join(f"{avg[j, i]:+.4f},{better[j, i]} of {known[j, i]}" for j in range(3)) + f",{'yes' if holds[i] else ''}\n")
    rng = np.random.default_rng(1); other = np.array([not k.startswith("chart=") for k in KEYS]); luck = [int(effects(DM[np.concatenate([rng.permutation(PER_CHART) + q * PER_CHART for q in range(len(CHARTS))])])[5][other].sum()) for _ in range(deals)]
    print(f"input values that hold, charts aside: {int(holds[other].sum())} of {int(other.sum())}; by luck {np.mean(luck):.1f} on average, {max(luck)} at most (the values dealt out {deals} times to other settings of the same chart)")


def picture():
    """the inputs whose effect holds in all three ways of counting, for a reader in a hurry"""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    d = pd.read_csv(f"{OUT}/inputs.csv", index_col=0); INK, SOFT, BLUE, RED = "#191919", "#666666", "#257de0", "#ec4647"; w, h = 7.2, 10.1
    row = [("target=none", "No real target: 10 to 20 times the risk"), ("target=5.0", "Far target: 5 times the risk"), ("macd=(16, 35)", "Slow MACD (16/35)"), ("max_signals=1", "Only one signal per big hump"), ("chart=M30", "30-minute chart"), ("target=hump", "Target at the previous hump")]
    rest = [k for k in d.index[d.holds_all_three_ways == "yes"] if k not in dict(row) and not k.startswith(("anticip", "min_rr"))]                 # anticip and min_rr belong to the hump target
    assert all(d.holds_all_three_ways[k] == "yes" for k, _ in row) and set(rest) == {"sides=1", "sides=-1", "trail=pivots,start=0.0", "trend=H6,ema=200"}, rest       # named in WIDE.md: the direction, and two rare choices
    left = -100 * float(d.average_14_markets["average setting"]) - 100 * float(d.average_14_markets["target=none"]); assert 0.4 < left < 0.6                                # what the average setting without a target still lost, in cents
    plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "text.parse_math": False}); f = plt.figure(figsize=(w, h), dpi=200, facecolor="#ffffff"); say = lambda y, text, **k: f.text(0.4 / w, 1 - y / h, text, **{"color": INK, "va": "center", "linespacing": 1.15, "fontsize": 16, **k})
    say(0.80, "Which inputs did better,\nand which did worse", fontsize=27, fontweight="bold"); say(1.72, "Cents per $1 risked, compared with the average\nsetting. Past prices of 14 markets, before 2026.", fontsize=15, color=SOFT)
    a = f.add_axes([0.4 / w, 1 - 8.35 / h, 6.4 / w, 6.05 / h]); a.set_xlim(-7.0, 4.0); a.set_ylim(-5.72, 0.62); a.axis("off"); a.plot([0, 0], [-5.3, 0.2], color=INK, lw=1.4, zorder=4)
    for y, (k, name) in enumerate(row):
        v = round(100 * float(d.average_14_markets[k]), 1); n = int(d.better_on[k].split()[0]); assert d.better_on[k].endswith("of 14"); up = v > 0; a.text(-7.0, -y + 0.36, name, fontsize=16, fontweight="semibold", color=INK, va="center", bbox=dict(fc="#ffffff", ec="none", pad=1.5), zorder=5)
        a.add_patch(FancyBboxPatch((min(0, v), -y - 0.2), abs(v), 0.36, boxstyle="square,pad=0", fc=BLUE if up else RED, lw=0, zorder=3)); a.annotate(("+" if up else "\u2212") + f"{abs(v):.1f}\u00a2", (v, -y - 0.02), xytext=(7 if up else -7, 0), textcoords="offset points", ha="left" if up else "right", va="center", fontsize=19, fontweight="bold", color=INK)
        odd = [m for m in ("bitcoin", "gold") if (float(d[m][k]) > 0) != up]; assert odd == (["gold"] if k.startswith("macd") else []); a.text(-0.2 if up else 0.2, -y - 0.02, (f"better on {n} of 14" if up else f"worse on {14 - n} of 14") + (", not on gold" if odd else ""), fontsize=13.5, color=SOFT, ha="right" if up else "left", va="center")
    say(8.72, "Averages only: no reason to change your presets.", fontsize=17, fontweight="bold"); say(9.35, "Blue is not profit: even with no real target, the average\nsetting still lost half a cent per $1 risked, after costs.", fontsize=15, linespacing=1.3)
    f.savefig(f"{OUT}/inputs_simple.png", facecolor="#ffffff"); plt.close(f)


if __name__ == "__main__":
    if sys.argv[1] == "atr":                                           # typical ATR of the two main markets, needed before the related ones are run
        json.dump({m: {c: v for mk in [Market(m, Z.CUT)] for c in CHARTS for v in [mk.atr_share(c)]} for m in RELATED}, open(f"{K.HERE}/res/wide_atr.json", "w"), indent=1); print(open(f"{K.HERE}/res/wide_atr.json").read())
    elif sys.argv[1] == "run": run(sys.argv[2])
    elif sys.argv[1] == "ways": main_ways()
    elif sys.argv[1] == "inputs": setup(); main_inputs()
    elif sys.argv[1] == "ten":
        assert sys.argv[2] in TWELVE; d = run_ten(sys.argv[2]); assert d["exit"].max() < mins(2026); np.savez_compressed(f"{K.HERE}/res/best10_{sys.argv[2]}_pre.npz", **d)
    else: dict(picture=picture, more=main_more)[sys.argv[1]]()
