#!/usr/bin/env python3
"""
What do the inputs do over the whole grid, not only in the chosen presets? Random combinations of the EA's inputs.

For every trigger timeframe N combinations are drawn at random from the calibration's own grid (hump_search.SPACE with
HUMP_SPACE=2: 21 inputs, and the trailing grids of hump_tf_recal for the EA's trailing systems plus 'no trailing'). Each is run
on the periods, engine and realistic costs of nine_sensitivity.py, and once more without any cost. NOTHING IS CHOSEN HERE and
no preset is changed: the draw gives the base rates the chosen presets have to be compared with.

  base rates   how many combinations make money in a period: the chance level for any single preset
  by value     the average R per trade of all combinations with an input at a value, minus the average of all combinations;
               an effect that is real should keep its sign from period to period
  pairs        the same for two inputs together: what a pair adds to the sum of its two single effects
  selection    the best combinations by calibration profit factor, looked at on the other periods
  the nine     each of the 32 presets against its like: the random combinations of the same timeframe and direction that trade
               about as often (half to twice its trades in the calibration months; gold: in the picked months). The share of them
               it beats (average R per trade; 50% = no better than a random draw), and the whole set against SETS random sets,
               one like combination per preset. The presets of a cell share many trades and the random ones do not, so the
               spread of the random sets is a little too narrow for them (the sets of 'checks' take care of that).

  assembled    the setup a user would build from such tables: the best single value of every input put together, chosen on some
               periods (the same values on every timeframe; of the trailing systems the best one and its best numbers) and run
               on the others

  alone, pairs what an input does by itself, and what two inputs do together beyond that. Measured on the four long periods (the
               forward month is one month: it is kept apart), after taking out the timeframe's own effect, and compared with the
               same tables after shuffling an input's values among the combinations of each timeframe: what luck gives. For every
               pair also the plain test: choose the two values that fit together best on the calibration months, look at the rest

  seconds      a sample of the 'like' combinations replayed on one-second prices, against their one-minute figures: is the
               one-minute engine as fair to random settings as it is to the presets?

  checks       what the report's sentences rest on. choosing: the best combinations of the calibration months against random groups
               like them (same timeframe, half to twice the trades). same_sign (and same_sign_gold, two periods) and best_pairs: how many single values keep their sign
               in all five periods, and what the best pairs of the calibration months add elsewhere, by luck (shuffled as above).
               no_trailing: all combinations without a trailing stop against those with one. sets: the random sets again, once with
               unrelated settings and once with one setting for all presets of a cell and direction (copies): the presets are in
               between. all_periods, one_in_28, h1: the few combinations that gained in every period; the limits of the chance that
               one of 28 presets does; how an average H1 combination does and how often it trades

  walk         choosing in the order of time: the best 1% of the combinations (at least MIN_N trades in every period they are chosen on)
               by four rankings, chosen on all periods before or only on the last one before, then the next period. Against random
               groups like them, as in checks. And a model instead of a ranking: a shrunken additive model of the R per trade with
               all inputs (and one with all pairs of inputs too), fitted on the periods before; it scores only combinations it has
               not seen (five folds), and chooses under the same MIN_N rule. The shrinkage was set once and not tuned

  regions      groups of settings instead of single ones: all combinations that share the values of one, two or three inputs, or of
               the timeframe and three more. The ten best groups (at least 12 combinations, 300 trades in every period they are
               chosen on) by profit factor on the periods before, then the next period; against random groups with the same inputs
               fixed, and the same timeframe and direction where they are fixed. One lucky combination cannot make a group look good

Usage (repository root; environment as for nine_sensitivity.py):
  HUMP_SYMBOL=BTCUSD python3 research/input_combinations.py run <folder of BTC one-minute zips from 2022> <out.csv.gz> <TF,TF,...> <N> [workers]
  HUMP_SYMBOL=XAUUSD python3 research/input_combinations.py run span <out.csv.gz> <TF,TF,...> <N> [workers]
  HUMP_SYMBOL=... python3 research/input_combinations.py assembled <folder of zips, or span> <the symbol's csv.gz> <out.json>
  python3 research/input_combinations.py pairs <btc.csv.gz> <out.json> [shuffles, 200]                       # Bitcoin only: gold has two periods
  python3 research/input_combinations.py walk <btc.csv.gz> <out.json>                                        # Bitcoin only; about 2 minutes, 2 GB of memory
  python3 research/input_combinations.py regions <btc.csv.gz> <gold.csv.gz> <out.json>
  python3 research/input_combinations.py checks <btc.csv.gz> <gold.csv.gz> <btc.json> <gold.json> <out.json> [shuffles, 200]
  python3 research/input_combinations.py sample <btc.csv.gz> <btc.json> <dir> <combinations per preset>      # then, for the one-second prices:
      TICK_BTC_HALF=10 HUMP_SYMBOL=BTCUSD python3 research/tick_replay.py run <dir> fwd all vt     and     input_combinations.py seconds <dir> <out.json>
  python3 research/input_combinations.py report <btc.csv.gz> <gold.csv.gz> <btc.json> <gold.json> <out_dir>
      (the .json files: nine_sensitivity.py run)                                         -> combinations.json, by_value.csv, presets_vs_random.csv
"""
import collections, itertools, json, math, multiprocessing as mp, os, random, sys, time
import numpy as np, pandas as pd

os.environ.setdefault("HUMP_SPACE", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nine_sensitivity as N

TFS = ["M1", "M2", "M3", "M5", "M10", "M15", "M30", "H1"]
#: the EA's 14 trailing systems (TrailMode 0-13) in the engine's names, and no trailing
EA_KINDS = ["none", "R", "atr", "percent", "profitlock", "step", "chandelier", "candles", "ema", "sma", "psar", "bollinger", "htfcandle", "pivots", "hump"]
#: the drawn inputs in the EA's names (the trailing system's own numbers are drawn too, but not compared across systems)
FACTORS = dict(N.INPUT, tf="TriggerTimeframe", tp_mode="TP_Mode", anticip="TP_Anticipation", min_rr="MinRewardRisk", trail_kind="TrailMode")
for _k in ("trail_start", "trail_dist", "trail_p", "trail_off"):
    FACTORS.pop(_k)
MIN_N = 20                                                             # trades in a period before a combination counts (forward month: 5)
SETS = 10_000                                                          # random sets of 28 (gold: 4) combinations


def draw(sym, tf, n, X, R):
    rng = random.Random(f"{sym}-{tf}-input-combinations-2026-12")
    keys = [k for k in X.SPACE if k not in ("tf", "htf", "trail_start", "trail_dist")]
    grid = dict(R.trail_space(), **R.trail_space_y(tf)); kinds = [k for k in EA_KINDS if grid[k]]
    seen, out = set(), []
    while len(out) < n:
        p = {k: rng.choice(X.SPACE[k]) for k in keys}
        p.update(tf=tf, htf=rng.choice(R.valid_htfs(tf)), trail_kind=rng.choice(kinds), trail_start=0.0, trail_dist=0.5, trail_p=0)
        p.update(rng.choice(grid[p["trail_kind"]]))
        key = json.dumps(p, sort_keys=True)
        if key not in seen:
            seen.add(key); out.append(p)
    return out


def _part(ps):
    out = []
    for p in ps:
        a = N._measure(p); b = N._measure(p, True)
        row = dict(p)
        for n, _, _ in N._G["per"]:
            row.update({f"{n}_n": a[0][n][0], f"{n}_win": a[0][n][1], f"{n}_loss": a[0][n][2],
                        f"{n}_free_n": b[0][n][0], f"{n}_free_win": b[0][n][1], f"{n}_free_loss": b[0][n][2]})
        out.append(row)
    return out


def run(data, out, tfs, n, workers=4):
    t0 = time.time()
    import hump_search as X, hump_tf_recal as R
    sym = X.H.SYMBOL
    draws = {tf: draw(sym, tf, n, X, R) for tf in tfs}
    N.setup(data, draws[tfs[-1]][0])
    # one part = one timeframe and MACD pair: its indicators are computed once per worker; the largest parts first
    parts = []
    for tf in tfs:
        g = collections.defaultdict(list)
        for p in draws[tf]:
            g[p["macd"]].append(p)
        parts += [sorted(v, key=lambda p: p["stoch_k"]) for v in g.values()]
    with mp.get_context("fork").Pool(workers, maxtasksperchild=2) as pool:
        res = [r for a in pool.imap_unordered(_part, parts, chunksize=1) for r in a]
    d = pd.DataFrame(res).sort_values(["tf", "macd", "session", "htf", "trail_kind"], kind="stable")
    d.to_csv(out, index=False, float_format="%.5g")
    print(f"{sym}: {len(d)} combinations on {','.join(tfs)} ({time.time() - t0:.0f}s) -> {out}", flush=True)


def assembled(data, table, out):
    """The best value of every input, chosen on the periods of one group, in one setup per timeframe; run on all periods."""
    t0 = time.time()
    import hump_search as X, hump_tf_recal as R
    d = pd.read_csv(table, low_memory=False); per = [n for n, _, _ in N.PERIODS if f"{n}_n" in d]
    res = {}
    keys = [k for k in X.SPACE if k not in ("tf", "htf", "trail_start", "trail_dist")]

    def best(x, k, on, allowed=None):
        """The value of k with the highest average R per trade over the periods in `on` (at least 1,000 trades behind it)."""
        g = pd.DataFrame(dict(v=x[k].values, r=sum(x[f"{n}_win"] - x[f"{n}_loss"] for n in on).values, n=sum(x[f"{n}_n"] for n in on).values)).groupby("v").sum()
        g = g[(g.n >= 1000) & (g.index.isin(allowed) if allowed else True)]
        v = (g.r / g.n).idxmax()
        return v.item() if hasattr(v, "item") else v
    ready = False
    for on in ((["calib"], ["2023", "2024"]) if "calib" in per else (["picked"],)):
        rows = []
        kind = best(d, "trail_kind", on); own = d[d.trail_kind == kind].assign(own=lambda x: list(zip(x.trail_start, x.trail_dist, x.trail_p)))
        cols = [f"{n}_{c}" for n in on for c in ("n", "win", "loss")]
        g = own.groupby("own")[cols].sum(); q = sum(g[f"{n}_win"] - g[f"{n}_loss"] for n in on) / sum(g[f"{n}_n"] for n in on)
        ts, td, tp_ = q[sum(g[f"{n}_n"] for n in on) >= 1000].idxmax()
        for tf in TFS:
            p = {k: best(d, k, on, X.SPACE[k]) for k in keys}
            p.update(tf=tf, htf=best(d, "htf", on, R.valid_htfs(tf)), trail_kind=kind, trail_start=float(ts), trail_dist=float(td), trail_p=tp_)
            if p["tp_mode"] == 1 and p["min_rr"] > p["tp_rr"]:
                p["min_rr"] = min(X.SPACE["min_rr"])                   # idle with a fixed target, but must not be above it
            if not ready:
                N.setup(data, p); ready = True
            rows.append(dict(tf=tf, params=p, per=N._measure(p)[0], free=N._measure(p, True)[0]))
        pool = {n: [sum(r["per"][n][i] for r in rows) for i in range(3)] for n in per}
        res["+".join(on)] = dict(chosen_on=on, rows=rows, pooled={n: dict(trades=int(v[0]), pf=pf(v[1], v[2]), net_r=v[1] - v[2]) for n, v in pool.items()},
                                 profitable_timeframes={n: sum(r["per"][n][1] > r["per"][n][2] for r in rows) for n in per})
    json.dump(res, open(out, "w"), indent=1, default=lambda v: v.item())
    for k, v in res.items():
        print(k, {n: (q["trades"], round(q["pf"], 2), round(q["net_r"], 1)) for n, q in v["pooled"].items()}, v["profitable_timeframes"])
    print(f"({time.time() - t0:.0f}s) -> {out}")


# ----------------------------------------------------------------------------- report
def pf(w, l):
    return float(w / l) if l > 0 else (float("inf") if w > 0 else float("nan"))


def effects(d, per, keys):
    """Average R per trade of the combinations that share a value (or a pair of values), minus the average of all."""
    R_, n = d[f"{per}_win"].values - d[f"{per}_loss"].values, d[f"{per}_n"].values
    tot = R_.sum() / n.sum()
    g = pd.DataFrame(dict(R=R_, n=n)).groupby([d[k].astype(str).values for k in keys]).sum()
    return g.R / g.n.where(g.n >= 200) - tot, g.n


def spear(a, b):
    m = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(pd.Series(a[m]).rank(), pd.Series(b[m]).rank())[0, 1]) if m.sum() > 5 else None


LONG = ["2023", "2024", "calib", "picked"]
_P = {}


def _fit(r, n, rounds=60):
    """Additive fit of two inputs in every period, weighted by trades: the first input's effects, and what the pair adds."""
    y = np.where(n > 0, r / np.maximum(n, 1e-9), 0.0); mu = (r.sum((1, 2)) / n.sum((1, 2)))[:, None, None]
    b = np.zeros((n.shape[0], n.shape[2]))
    for _ in range(rounds):
        a = ((y - mu - b[:, None, :]) * n).sum(2) / np.maximum(n.sum(2), 1e-9)
        b = ((y - mu - a[:, :, None]) * n).sum(1) / np.maximum(n.sum(1), 1e-9)
    return a, y - mu - a[:, :, None] - b[:, None, :]


def _cells(codes, j, k):
    """(period, value of j, value of k): R and trades."""
    J, K = len(_P["names"][j]), len(_P["names"][k]); c = codes[j] * K + codes[k]
    return tuple(np.stack([np.bincount(c, x, J * K) for x in _P[t]]).reshape(-1, J, K) for t in ("R", "n"))


def _persistent(e, n):
    """The part of an effect that comes back: the mean over pairs of long periods of the weighted product of the two."""
    out = []
    for p, q in itertools.combinations(range(len(LONG)), 2):
        w = np.sqrt(n[p] * n[q]) * ((n[p] >= 100) & (n[q] >= 100)); out.append((w * e[p] * e[q]).sum() / w.sum())
    return float(np.mean(out))


def _tables(codes, every=True):
    one, two = {}, {}
    for k in codes:                                                    # FACTORS, and trail_on in checks()
        if k == "tf":
            r, n = (np.stack([np.bincount(codes[k], x) for x in _P[t]]) for t in ("R", "n")); one[k] = r / n - (r.sum(1) / n.sum(1))[:, None]
        else:
            one[k] = _fit(*_cells(codes, k, "tf"))[0]
    for j, k in itertools.combinations(FACTORS, 2) if every else ():
        r, n = _cells(codes, j, k); e = _fit(r, n, 12)[1]; two[j, k] = (_persistent(e, n), e, n)
    return one, two


def _best_cell(e, n):
    """The two values of a pair that fit together best on the calibration months (200 trades or more in every long period)."""
    fit = np.where((n[: len(LONG)] >= 200).all(0), e[LONG.index("calib")], -np.inf)
    return np.unravel_index(fit.argmax(), fit.shape)


def _shuffle(rng):
    """Every input's values shuffled among the combinations of each timeframe."""
    tf = _P["codes"]["tf"]; rows = [np.flatnonzero(tf == t) for t in range(tf.max() + 1)]; codes = {}
    for k, c in _P["codes"].items():
        codes[k] = c.copy()
        for ix in rows if k != "tf" else ():
            codes[k][ix] = c[rng.permutation(ix)]
    return codes


def _shuffled(seed):
    rng = np.random.default_rng(seed); one, two = _tables(_shuffle(rng))
    one["tf"] = _tables(dict(_P["codes"], tf=rng.permutation(_P["codes"]["tf"])), False)[0]["tf"]
    gap = lambda e: float(np.ptp(e[: len(LONG)].mean(0)))
    return {k: gap(e) for k, e in one.items()}, {k: v[0] for k, v in two.items()}


def pairs(table, out, shuffles=200):
    d = pd.read_csv(table, low_memory=False); per = LONG + ["forward"]; res = {}
    names = {k: sorted(d[k].astype(str).unique()) for k in FACTORS}
    codes = {k: d[k].astype(str).map({v: i for i, v in enumerate(names[k])}).to_numpy(np.int64) for k in FACTORS}
    for lab, c in (("costs", ""), ("no_costs", "free_")):
        _P.update(names=names, codes=codes, R=np.stack([(d[f"{n}_{c}win"] - d[f"{n}_{c}loss"]).to_numpy(float) for n in per]),
                  n=np.stack([d[f"{n}_{c}n"].to_numpy(float) for n in per]))
        one, two = _tables(codes)
        with mp.get_context("fork").Pool(4) as p:
            luck = p.map(_shuffled, range(1, int(shuffles) + 1), chunksize=4)
        o = res[lab] = dict(average_r_per_trade={n: float(_P["R"][i].sum() / _P["n"][i].sum()) for i, n in enumerate(per)}, inputs={}, pairs=[])
        for k, name in FACTORS.items():
            e = one[k]; m = e[: len(LONG)].mean(0); hi, lo = int(m.argmax()), int(m.argmin()); g = np.array([x[0][k] for x in luck])
            o["inputs"][name] = dict(gap_r=float(m[hi] - m[lo]), gap_by_luck_95=float(np.percentile(g, 95)), luck_as_large=float((g >= m[hi] - m[lo]).mean()),
                                     best=names[k][hi], worst=names[k][lo], best_minus_worst={n: float(e[i, hi] - e[i, lo]) for i, n in enumerate(per)},
                                     effect_r={v: {n: float(e[i, j]) for i, n in enumerate(per)} for j, v in enumerate(names[k])})
        sd = {k: (np.mean(x), np.std(x)) for k in two for x in [[y[1][k] for y in luck]]}
        top = np.array([max((y[1][k] - sd[k][0]) / sd[k][1] for k in two) for y in luck])
        added = []
        for k, (s_, e, n) in two.items():
            c_ = _best_cell(e, n); added.append(e[(slice(None), *c_)])
            o["pairs"].append(dict(inputs=[FACTORS[k[0]], FACTORS[k[1]]], size_r=float(np.sign(s_) * np.sqrt(abs(s_))), times_luck_sd=float((s_ - sd[k][0]) / sd[k][1]),
                                   luck_as_large=float(np.mean([y[1][k] >= s_ for y in luck])), best_on_calib=[names[k[0]][c_[0]], names[k[1]][c_[1]]],
                                   that_cell_adds_r={x: float(v) for x, v in zip(per, added[-1])}))
        o["pairs"].sort(key=lambda r: -r["times_luck_sd"])
        o["pairs_summary"] = dict(pairs=len(two), beyond_luck_95=int(sum(r["times_luck_sd"] > np.percentile(top, 95) for r in o["pairs"])),
                                  largest_size_r=max(r["size_r"] for r in o["pairs"]),
                                  best_cells_chosen_on_calib_add_r={n: float(np.mean([a[i] for a in added])) for i, n in enumerate(per)})
        print(lab, json.dumps(o["pairs_summary"]), "average R per trade", {k: round(v, 3) for k, v in o["average_r_per_trade"].items()})
        for name, v in sorted(o["inputs"].items(), key=lambda t: -t[1]["gap_r"]):
            print(f"  {name:32s} gap {v['gap_r']:.3f}  luck {v['gap_by_luck_95']:.3f}  p {v['luck_as_large']:.3f}  best {v['best']:>12s} worst {v['worst']:>12s}  by period {[round(x, 3) for x in v['best_minus_worst'].values()]}")
        for r in o["pairs"][:12]:
            print(f"  {' x '.join(r['inputs']):60s} {r['size_r']:+.4f}  {r['times_luck_sd']:.1f} sd  chosen on calib {r['best_on_calib']} adds {[round(x, 3) for x in r['that_cell_adds_r'].values()]}")
    json.dump(dict(combinations=len(d), shuffles=int(shuffles), long_periods=LONG, **res), open(out, "w"), indent=1)


def _steady(one):
    """How many values (all inputs but the timeframe) are above, or below, the average in all periods."""
    return int(sum(((e > 0).all(0) | (e < 0).all(0)).sum() for k, e in one.items() if k in FACTORS and k != "tf"))


def _luck(seed):
    one, two = _tables(_shuffle(np.random.default_rng(seed)))
    return _steady(one), np.mean([e[(slice(None), *_best_cell(e, n))] for _, e, n in two.values()], axis=0), one["trail_on"]


def _limits(k, n, tail=0.05):
    """Clopper-Pearson limits of a share, k of n; 5% in each tail."""
    cdf = lambda p, m: sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(m + 1))

    def root(f):
        a, b = 0.0, 1.0
        for _ in range(60):
            m = (a + b) / 2; a, b = (m, b) if f(m) > 0 else (a, m)
        return a
    return root(lambda p: tail - (1 - cdf(p, k - 1))), root(lambda p: cdf(p, k) - tail)


def sets(d, sens, per, draws=200_000):
    """Random sets as in against_random(), with unrelated settings and with one setting for all presets of a cell and direction."""
    base = {r["preset"]: r["per"] for r in sens["rows"] if r["input"] == "base"}; out = {n: {} for n in per}
    pools = [alike(d, i, base, "calib" if "calib" in per else "picked").index.to_numpy() for i in sens["info"]]
    kin = [(i["preset"].rsplit(":", 1)[0], i["sides"]) for i in sens["info"]]
    for lab, copies in (("unrelated", False), ("copies", True)):
        rng = np.random.default_rng(20261222); first = {}; w, l = ({n: np.zeros(draws) for n in per} for _ in range(2))
        for pool, k in zip(pools, kin):
            q = first[k] if copies and k in first else pool[rng.integers(len(pool), size=draws)]; first.setdefault(k, q)
            for n in per:
                w[n] += d[f"{n}_win"].to_numpy()[q]; l[n] += d[f"{n}_loss"].to_numpy()[q]
        for n in per:
            _, a, b = np.array([base[i["preset"]][n] for i in sens["info"]], float).sum(0)
            r = w[n] / np.maximum(l[n], 1e-9)
            out[n][lab] = dict(as_good_pf=float(np.mean(r >= a / b)), as_good_net=float(np.mean(w[n] - l[n] >= a - b)), pf=float(np.median(r)),
                               pf_5_95=[float(v) for v in np.percentile(r, [5, 95])], net_r=float(np.median(w[n] - l[n])))
        if "2023" in per:                                              # all months that were used for no choice, together
            free = ("2023", "2024", "forward"); x = sum(w[n] - l[n] for n in free); mine = sum(base[i["preset"]][n][1] - base[i["preset"]][n][2] for i in sens["info"] for n in free)
            out.setdefault("no_choice_months", dict(periods=free, net_r=float(mine)))[lab] = dict(net_r=float(np.median(x)), as_good_net=float(np.mean(x >= mine)), made_money=float(np.mean(x > 0)))
    return dict(presets=len(kin), groups=len(set(kin)), **out)


def _luck_steady(seed):
    return _steady(_tables(_shuffle(np.random.default_rng(seed)), False)[0])


def checks(table, gold, sens, sens_gold, out, shuffles=200):
    t0 = time.time(); d = pd.read_csv(table, low_memory=False); s = json.load(open(sens)); per = LONG + ["forward"]
    W, L, C = ({n: d[f"{n}_{x}"].to_numpy(float) for n in per} for x in ("win", "loss", "n"))
    share = lambda x: float(np.mean(x))
    res = dict(combinations=len(d), shuffles=int(shuffles))
    # choosing: the best of the calibration months against random groups of the same timeframes that trade about as often
    ok = np.flatnonzero(C["calib"] >= 3 * MIN_N); tf = d.tf.to_numpy(); order = ok[np.argsort(-(W["calib"] / np.maximum(L["calib"], 1e-9))[ok], kind="stable")]
    rng = np.random.default_rng(20261222); res["choosing"] = {}
    for lab, best in (("best 1%", order[: len(order) // 100]), ("best 20%", order[: len(order) // 5])):
        w, l = ({n: np.zeros(2000) for n in per} for _ in range(2))
        for i in best:
            c = C["calib"][i]; pool = ok[(tf[ok] == tf[i]) & (C["calib"][ok] >= c / 2) & (C["calib"][ok] <= 2 * c)]; q = pool[rng.integers(len(pool), size=2000)]
            for n in per:
                w[n] += W[n][q]; l[n] += L[n][q]
        res["choosing"][lab] = dict(combinations=len(best), average_trades_calib=float(C["calib"][best].mean()), average_trades_calib_all=float(C["calib"][ok].mean()), **{
            n: dict(pf=pf(W[n][best].sum(), L[n][best].sum()), like_them_pf=float(np.median(w[n] / l[n])), groups_as_good=share(w[n] / l[n] >= W[n][best].sum() / L[n][best].sum())) for n in per})
    # single values, pairs and the trailing stop: what luck gives
    d["trail_on"] = d.trail_kind != "none"; keys = list(FACTORS) + ["trail_on"]
    names = {k: sorted(d[k].astype(str).unique()) for k in keys}
    codes = {k: d[k].astype(str).map({v: i for i, v in enumerate(names[k])}).to_numpy(np.int64) for k in keys}
    _P.update(names=names, codes=codes, R=np.stack([W[n] - L[n] for n in per]), n=np.stack([C[n] for n in per]))
    one, two = _tables(codes)
    with mp.get_context("fork").Pool(4) as p:
        luck = p.map(_luck, range(1, int(shuffles) + 1), chunksize=4)
    g = np.array([x[0] for x in luck])
    res["same_sign"] = dict(values=sum(len(names[k]) for k in FACTORS if k != "tf"), in_all_periods=_steady(one), by_luck=float(g.mean()), by_luck_5_95=[float(v) for v in np.percentile(g, [5, 95])])
    by = lambda v: {n: float(x) for n, x in zip(per, v)}
    cells = {k: e[(slice(None), *_best_cell(e, n))] for k, (_, e, n) in two.items()}; ten = sorted(cells, key=lambda k: -cells[k][per.index("calib")])[:10]
    res["best_pairs"] = dict(pairs=len(cells), average=by(np.mean(list(cells.values()), axis=0)), average_by_luck=by(np.mean([x[1] for x in luck], axis=0)),
                             ten_best=by(np.mean([cells[k] for k in ten], axis=0)), best=dict(inputs=[FACTORS[k] for k in ten[0]], adds_r=by(cells[ten[0]])))
    off = codes["trail_on"] == names["trail_on"].index("False"); gap = lambda e: e[:, names["trail_on"].index("False")] - e[:, names["trail_on"].index("True")]
    m = gap(one["trail_on"]); x = np.array([gap(v[2])[: len(LONG)].mean() for v in luck])
    res["no_trailing"] = dict(combinations=int(off.sum()), more_r_per_trade_without=by(m), average_of_long_periods=float(m[: len(LONG)].mean()), luck_as_low=share(x <= m[: len(LONG)].mean()),
                              pf_without={n: pf(W[n][off].sum(), L[n][off].sum()) for n in per}, pf_with={n: pf(W[n][~off].sum(), L[n][~off].sum()) for n in per})
    x = pd.read_csv(gold, low_memory=False); two_ = ["picked", "forward"]
    res["sets"] = dict(BTCUSD=sets(d, s, per), XAUUSD=sets(x, json.load(open(sens_gold)), two_))
    gw, gl, gc, gt = (x[k].to_numpy() for k in ("picked_win", "picked_loss", "picked_n", "tf")); ok = np.flatnonzero(gc >= 3 * MIN_N); best = ok[np.argsort(-(gw / np.maximum(gl, 1e-9))[ok], kind="stable")][: len(ok) // 100]
    fw, fl = x.forward_win.to_numpy(float), x.forward_loss.to_numpy(float); a, b = np.zeros(2000), np.zeros(2000)
    for i in best:
        like = ok[(gt[ok] == gt[i]) & (gc[ok] >= gc[i] / 2) & (gc[ok] <= 2 * gc[i])]; q = like[rng.integers(len(like), size=2000)]; a += fw[q]; b += fl[q]
    res["choosing_gold"] = dict(combinations=len(best), of=len(ok), picked_pf=pf(gw[best].sum(), gl[best].sum()), forward_pf=pf(fw[best].sum(), fl[best].sum()), like_them_pf=float(np.median(a / b)),
                                groups_as_good=share(a / b >= fw[best].sum() / fl[best].sum()))
    names = {k: sorted(x[k].astype(str).unique()) for k in FACTORS}; codes = {k: x[k].astype(str).map({v: i for i, v in enumerate(names[k])}).to_numpy(np.int64) for k in FACTORS}
    _P.update(names=names, codes=codes, R=np.stack([(x[f"{n}_win"] - x[f"{n}_loss"]).to_numpy(float) for n in two_]), n=np.stack([x[f"{n}_n"].to_numpy(float) for n in two_]))
    with mp.get_context("fork").Pool(4) as p:
        g = np.array(p.map(_luck_steady, range(1, int(shuffles) + 1), chunksize=4))
    res["same_sign_gold"] = dict(values=sum(len(v) for k, v in names.items() if k != "tf"), in_both_periods=_steady(_tables(codes, False)[0]), by_luck=float(g.mean()), by_luck_5_95=[float(v) for v in np.percentile(g, [5, 95])])
    # gains in every period
    cnt = np.all([C[n] >= (5 if n == "forward" else MIN_N) for n in per], axis=0); good = np.all([W[n] > L[n] for n in per], axis=0)
    res["all_periods"] = dict(counted=int(cnt.sum()), gained=int((cnt & good).sum()), by_luck=float(sum(((tf == t) & cnt).sum() * np.prod([share((W[n] > L[n])[(tf == t) & cnt]) for n in per]) for t in TFS if ((tf == t) & cnt).any())),
                              net_r=[{n: float(W[n][i] - L[n][i]) for n in per} for i in np.flatnonzero(cnt & good)])
    sel = (C["calib"] >= 60) & (W["calib"] >= 1.3 * L["calib"]); rest = np.all([W[n] > L[n] for n in per if n != "calib"], axis=0); res["one_in_28"] = {}
    for lab, a in (("random settings good on calib", sel), ("also good on picked", sel & (W["picked"] > L["picked"]))):
        k, n = int((a & rest).sum()), int(a.sum()); lo, hi = _limits(k, n); f = lambda q: float(1 - (1 - q) ** len(s["info"]))
        res["one_in_28"][lab] = dict(of=n, gained_in_all=k, chance=f(k / n), limits_90=[f(lo), f(hi)])
    h = tf == "H1"; days = {n: (pd.Timestamp(b) - pd.Timestamp(a)).days for n, a, b in N.PERIODS}
    res["h1"] = dict(r_per_trade={n: float((W[n] - L[n])[h].sum() / C[n][h].sum()) for n in per}, median_trades_a_year=float(np.median(sum(C[n][h] for n in LONG) / sum(days[n] for n in LONG) * 365.25)))
    json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1)); print(f"({time.time() - t0:.0f}s) -> {out}")


def walk(table, out, draws=2000):
    t0 = time.time(); d = pd.read_csv(table, low_memory=False); per = LONG + ["forward"]; tf = d.tf.to_numpy()
    W, L, C = ({n: d[f"{n}_{x}"].to_numpy(float) for n in per} for x in ("win", "loss", "n"))
    rng = np.random.default_rng(20261222); res = dict(combinations=len(d), ranked=[], model=[])

    def result(best, pool, c, to):
        w, l = np.zeros(draws), np.zeros(draws)
        for i in best:
            like = pool[(tf[pool] == tf[i]) & (c[pool] >= c[i] / 2) & (c[pool] <= 2 * c[i])]; q = like[rng.integers(len(like), size=draws)]; w += W[to][q]; l += L[to][q]
        a, b = W[to][best].sum(), L[to][best].sum()
        return dict(combinations=len(best), trades=int(C[to][best].sum()), net_r=float(a - b), pf=pf(a, b), like_them_pf=float(np.median(w / l)), groups_as_good=float(np.mean(w / l >= a / b)))
    cuts = [(per[:k], per[k]) for k in range(1, 5)] + [(per[k - 1:k], per[k]) for k in range(2, 5)]
    for on, to in cuts:
        ok = np.flatnonzero(np.all([C[n] >= MIN_N for n in on], axis=0)); w, l, c = (sum(x[n] for n in on) for x in (W, L, C))
        rank = {"profit factor": w / np.maximum(l, 1e-9), "lowest profit factor of the periods": np.min([W[n] / np.maximum(L[n], 1e-9) for n in on], axis=0),
                "R per trade": (w - l) / np.maximum(c, 1), "net R / root of trades": (w - l) / np.sqrt(np.maximum(c, 1))}
        for name, x in rank.items():
            best = ok[np.argsort(-x[ok], kind="stable")][: len(ok) // 100]
            res["ranked"].append(dict(chosen_on=on, next=to, by=name, chosen_on_pf=pf(w[best].sum(), l[best].sum()), **result(best, ok, c, to)))
    keys = list(FACTORS); code = {k: pd.factorize(d[k].astype(str))[0] for k in keys}; fold = np.random.default_rng(11).integers(5, size=len(d))
    one = [code[k] == v for k in keys for v in range(code[k].max() + 1)]
    two = [c == v for a, b in itertools.combinations(keys, 2) for c in [code[a] * (code[b].max() + 1) + code[b]] for v in np.unique(c)]
    for name, cols, shrink in (("all inputs", one, 3000.0), ("all inputs and all pairs", one + two, 20000.0)):
        X = np.stack(cols, 1).astype(np.float32)
        for on, to in cuts[:4]:
            w, l, c = (sum(x[n] for n in on) for x in (W, L, C)); y = (w - l) / np.maximum(c, 1); weight = np.minimum(c, 400.0); score = np.zeros(len(d))
            for f in range(5):
                t = (fold != f) & (weight > 0); m = np.average(y[t], weights=weight[t]); A = X[t] * np.sqrt(weight[t])[:, None].astype(np.float32); G = (A.T @ A).astype(float); G[np.diag_indices_from(G)] += shrink
                score[fold == f] = X[fold == f] @ np.linalg.solve(G, A.T @ ((y[t] - m) * np.sqrt(weight[t]))) + m
            ok = np.flatnonzero(np.all([C[n] >= MIN_N for n in on], axis=0)); best = ok[np.argsort(-score[ok], kind="stable")][: len(ok) // 100]
            res["model"].append(dict(chosen_on=on, next=to, by=name, chosen_on_pf=pf(w[best].sum(), l[best].sum()), timeframes=dict(collections.Counter(tf[best]).most_common()), **result(best, ok, c, to)))
    json.dump(res, open(out, "w"), indent=1)
    for r in res["ranked"] + res["model"]:
        print(f"{'+'.join(r['chosen_on']):25s} -> {r['next']:8s} {r['by']:36s} {r['chosen_on_pf']:.2f} -> {r['pf']:.2f} ({r['trades']} trades, {r['net_r']:+.0f}R); like them {r['like_them_pf']:.2f}, as good {100 * r['groups_as_good']:.0f}%", r.get("timeframes", ""))
    print(f"({time.time() - t0:.0f}s) -> {out}")


def regions(btc, gold, out, draws=2000, least=12, trades=300):
    t0 = time.time(); keys = ["tf", "sides"] + [k for k in FACTORS if k not in ("tf", "sides")]; rng = np.random.default_rng(20261222); res = {}       # timeframe and direction first
    groups = [s for r in (1, 2, 3) for s in itertools.combinations(keys, r)] + [("tf",) + s for s in itertools.combinations(keys[1:], 3)]
    for sym, table, per in (("BTCUSD", btc, LONG + ["forward"]), ("XAUUSD", gold, ["picked", "forward"])):
        d = pd.read_csv(table, low_memory=False); code = {k: pd.factorize(d[k].astype(str), sort=True) for k in keys}
        M = [d[f"{n}_{x}"].to_numpy(float) for x in ("win", "loss", "n") for n in per]; T, where, frame = [], [], []
        for g, s in enumerate(groups):
            c = np.zeros(len(d), np.int64)
            for k in s:
                c = c * len(code[k][1]) + code[k][0]
            size = np.bincount(c); keep = np.flatnonzero(size >= least)
            T.append(np.stack([np.bincount(c, weights=m, minlength=len(size))[keep] for m in M])); where.append(np.stack([np.full(len(keep), g), keep]))
            lead = sum(k in ("tf", "sides") for k in s); frame.append(keep // int(np.prod([len(code[k][1]) for k in s[lead:]])))     # the values of timeframe and direction, where fixed
        T, where, frame = np.concatenate(T, 1), np.concatenate(where, 1), np.concatenate(frame); P = len(per); W, L, C = T[:P], T[P:2 * P], T[2 * P:]

        def name(i):
            s, c, v = groups[where[0, i]], int(where[1, i]), []
            for k in reversed(s):
                c, r = divmod(c, len(code[k][1])); v.append(f"{FACTORS[k]}={code[k][1][r]}")
            return ", ".join(reversed(v))
        def settings(best):
            """How many different combinations the groups hold together: the best groups overlap."""
            hit = np.zeros(len(d), bool)
            for i in best:
                c = np.zeros(len(d), np.int64)
                for k in groups[where[0, i]]:
                    c = c * len(code[k][1]) + code[k][0]
                hit |= c == where[1, i]
            return hit.sum()
        q = W / np.maximum(L, 1e-9); one = dict(groups=int(T.shape[1]), chosen=[])
        for k in range(1, P):
            ok = np.flatnonzero(np.all(C[:k] >= trades, axis=0)); w, l = W[:k].sum(0), L[:k].sum(0); best = ok[np.argsort(-(w / np.maximum(l, 1e-9))[ok], kind="stable")][:10]; a, b = np.zeros(draws), np.zeros(draws)
            for i in best:
                like = ok[(where[0, ok] == where[0, i]) & (frame[ok] == frame[i])]; r = like[rng.integers(len(like), size=draws)]; a += W[k][r]; b += L[k][r]
            x, y = W[k][best].sum(), L[k][best].sum()
            one["chosen"].append(dict(chosen_on=per[:k], next=per[k], groups=len(ok), chosen_on_pf=pf(w[best].sum(), l[best].sum()), pf=pf(x, y), trades=int(C[k][best].sum()), different_combinations=int(settings(best)), like_them_pf=float(np.median(a / np.maximum(b, 1e-9))), as_good=float(np.mean(a / np.maximum(b, 1e-9) >= x / y)), net_r=float(x - y),
                                      best=[dict(group=name(i), pf={n: float(q[j][i]) for j, n in enumerate(per)}, trades={n: int(C[j][i]) for j, n in enumerate(per)}, net_r_next=float(W[k][i] - L[k][i])) for i in best]))
        if sym == "BTCUSD":
            big = np.all(C[:4] >= trades, axis=0); every = big & np.all(W[:4] > L[:4], axis=0)
            one["gain_in_all_four_long_periods"] = dict(of=int(big.sum()), groups=int(every.sum()), found=[])
            for i in np.flatnonzero(every)[:20]:                        # each with its neighbours: one of its inputs at another value
                s, c, v = groups[where[0, i]], int(where[1, i]), {}
                for k in reversed(s):
                    c, v[k] = divmod(c, len(code[k][1]))
                near = {}
                for k in s:
                    m = np.all([code[j][0] == v[j] for j in s if j != k], axis=0); near[FACTORS[k]] = {}
                    for x, lab in enumerate(code[k][1]):
                        h = m & (code[k][0] == x); near[FACTORS[k]][str(lab)] = {n: pf(d.loc[h, f"{n}_win"].sum(), d.loc[h, f"{n}_loss"].sum()) for n in per}
                one["gain_in_all_four_long_periods"]["found"].append(dict(group=name(i), combinations=int(np.all([code[j][0] == v[j] for j in s], axis=0).sum()), neighbours=near))
        res[sym] = one; print(sym, f"{one['groups']:,} groups of {least} or more combinations", one.get("gain_in_all_four_long_periods", ""))
        for r in one["chosen"]:
            print(f"  {'+'.join(r['chosen_on']):25s} -> {r['next']:8s} {r['chosen_on_pf']:.2f} -> {r['pf']:.2f}; like them {r['like_them_pf']:.2f}, as good {100 * r['as_good']:.0f}%  of {r['groups']:,}; {r['trades']:,} trades, {r['different_combinations']} different combinations"); [print("      ", b["group"], {n: round(v, 2) for n, v in b["pf"].items()}, b["trades"][r["next"]], f"{b['net_r_next']:+.0f}R") for b in r["best"]]
    json.dump(res, open(out, "w"), indent=1); print(f"({time.time() - t0:.0f}s) -> {out}")


def alike(d, i, base, ref):
    """The random combinations like a preset: same timeframe and direction, half to twice its trades in the period ref."""
    c = base[i["preset"]][ref][0]; m = d[f"{ref}_n"]
    return d[(d.tf == i["tf"]) & (d.sides == i["sides"]) & (m >= 0.5 * c) & (m <= 2 * c)]


def sample(table, sens, out_dir, k):
    """k random 'like' combinations of every BTC preset, in the form tick_replay.py reads, with their one-minute figures."""
    d = pd.read_csv(table, low_memory=False); s = json.load(open(sens)); base = {r["preset"]: r["per"] for r in s["rows"] if r["input"] == "base"}
    cols = [c for c in d.columns if not c.endswith(("_n", "_win", "_loss"))]; cells = []
    for j, i in enumerate(s["info"]):
        for ix, r in alike(d, i, base, "calib").sample(int(k), random_state=20261222 + j).iterrows():
            p = {c: (r[c].item() if hasattr(r[c], "item") else r[c]) for c in cols}
            minute = {n: [int(r[f"{n}_n"]), float(r[f"{n}_win"]), float(r[f"{n}_loss"])] for n in s["periods"]}
            cells.append(dict(tf=p["tf"], kind=p["trail_kind"], picks=[dict(key=f"{i['preset']}|{ix}", params=p, minute=minute)]))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(dict(symbol="BTCUSD", cells=cells), open(os.path.join(out_dir, "btcusd_picks.json"), "w"))
    print(len(cells), "combinations")


def seconds(folder, out):
    import fwd_test_9 as F
    t = F.load(folder, "BTCUSD", N.HALF); t = F.with_swap(t[t.model == "vt"], F.SWAP_BTC, False)
    m = {q["key"]: q["minute"] for c in json.load(open(os.path.join(folder, "btcusd_picks.json")))["cells"] for q in c["picks"]}
    res = dict(combinations=len(m), periods={})
    for p, n in dict(calibration="calib", unseen="picked", forward="forward").items():
        x = t[t.period == p]; a = np.array([v[n] for v in m.values()]).sum(0); own = x.groupby("key").r.sum()
        both = np.array([[v[n][1] - v[n][2], own.get(k, 0.0)] for k, v in m.items()])
        res["periods"][n] = dict(trades_1m=int(a[0]), trades_1s=len(x), pf_1m=pf(a[1], a[2]), pf_1s=float(F.pf(x.r)), net_1m=float(a[1] - a[2]), net_1s=float(x.r.sum()),
                                 profitable_1m=float((both[:, 0] > 0).mean()), profitable_1s=float((both[:, 1] > 0).mean()), correlation=float(np.corrcoef(both.T)[0, 1]))
    json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1))


def against_random(d, sens, per):
    """Every preset of the nine, and the whole set, against random combinations like them (see the docstring)."""
    base = {r["preset"]: r["per"] for r in sens["rows"] if r["input"] == "base"}
    ref = "calib" if "calib" in per else "picked"
    rows, like = [], {}
    for i in sens["info"]:
        g = like[i["preset"]] = alike(d, i, base, ref)
        row = dict(symbol=sens["symbol"], preset=i["preset"], timeframe=i["tf"], direction={0: "both", -1: "sell", 1: "buy"}[i["sides"]], random=len(g))
        for n in per:
            c, w, l = base[i["preset"]][n]
            q = g[g[f"{n}_n"] > 0]; x = q[f"{n}_win"] - q[f"{n}_loss"]
            row.update({f"{n}_trades": c, f"{n}_pf": pf(w, l), f"{n}_net_r": w - l, f"{n}_random_pf": pf(q[f"{n}_win"].sum(), q[f"{n}_loss"].sum()),
                        f"{n}_random_profitable": float((x > 0).mean()), f"{n}_beats": float((x / q[f"{n}_n"] < (w - l) / c).mean()) if c else None})
        rows.append(row)
    out = {}
    for n in per:
        rng = np.random.default_rng(20261222)
        t, w, l = np.array([base[i["preset"]][n] for i in sens["info"]], float).sum(0)
        A = [like[i["preset"]][[f"{n}_n", f"{n}_win", f"{n}_loss"]].values for i in sens["info"]]
        S = sum(a[rng.integers(len(a), size=SETS)] for a in A)
        p_, net = S[:, 1] / S[:, 2], S[:, 1] - S[:, 2]
        b = [r[f"{n}_beats"] for r in rows if r[f"{n}_beats"] is not None]
        out[n] = dict(presets=len(b), beats_mean=float(np.mean(b)), better_than_half=int(sum(x > 0.5 for x in b)), trades=int(t), pf=pf(w, l), net_r=float(w - l),
                      random_sets=SETS, random_trades=float(np.median(S[:, 0])), random_pf=float(np.median(p_)), random_pf_5=float(np.percentile(p_, 5)),
                      random_pf_95=float(np.percentile(p_, 95)), random_net_r=float(np.median(net)), sets_as_good_pf=float((p_ >= pf(w, l)).mean()),
                      sets_as_good_net=float((net >= w - l).mean()))
    return rows, out


def report(btc, gold, sens_btc, sens_gold, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    out, table, versus = {}, [], []
    for sym, fn, sf in (("BTCUSD", btc, sens_btc), ("XAUUSD", gold, sens_gold)):
        d = pd.read_csv(fn, low_memory=False)
        per = [n for n, _, _ in N.PERIODS if f"{n}_n" in d]
        dead = (d[[f"{n}_n" for n in per]].sum(axis=1) == 0)
        o = dict(combinations=len(d), timeframes={k: int(v) for k, v in d.tf.value_counts().items()}, never_trade=int(dead.sum()),
                 never_trade_target_below_minimum=int((dead & (d.tp_mode == 1) & (d.tp_rr < d.min_rr)).sum()), periods={})
        net = {n: d[f"{n}_win"] - d[f"{n}_loss"] for n in per}
        for n in per:
            k = 5 if n == "forward" else MIN_N
            for c in ("", "free_"):
                w, l, m = d[f"{n}_{c}win"], d[f"{n}_{c}loss"], d[f"{n}_{c}n"]
                ok = m >= k; p_ = np.where(l > 0, w / l.where(l > 0), np.inf)
                q = o["periods"].setdefault(n, {})
                q.update({f"{c}counted": int(ok.sum()), f"{c}profitable": float((w[ok] > l[ok]).mean()), f"{c}pf13": float((p_[ok] >= 1.3).mean()),
                          f"{c}median_pf": float(np.median(p_[ok])), f"{c}pooled_pf": pf(w.sum(), l.sum()), f"{c}trades": int(m.sum())})
            for lab, s in (("both", 0), ("sell", -1), ("buy", 1)):
                x = d[(d.sides == s) & (d[f"{n}_n"] >= k)]
                o["periods"][n][f"profitable_{lab}"] = float((x[f"{n}_win"] > x[f"{n}_loss"]).mean())
            o["periods"][n]["profitable_by_tf"] = {tf: float((x[f"{n}_win"] > x[f"{n}_loss"]).mean()) for tf in TFS
                                                   for x in [d[(d.tf == tf) & (d[f"{n}_n"] >= k)]] if len(x) >= 30}
        # single inputs
        eff = {n: {} for n in per}
        for k, name in FACTORS.items():
            e = {n: effects(d, n, [k]) for n in per}
            for v in e[per[0]][0].index:
                row = dict(symbol=sym, input=name, value=v)
                for n in per:
                    x = e[n][0].get(v, np.nan); eff[n][(k, v)] = x
                    row.update({f"{n}_effect_r": x, f"{n}_trades": int(e[n][1].get(v, 0))})
                sg = [np.sign(row[f"{n}_effect_r"]) for n in per]
                row["same_sign"] = bool(np.isfinite(sg).all() and abs(sum(sg)) == len(sg)); table.append(row)
        a = {n: np.array(list(eff[n].values()), float) for n in per}
        o["values"] = len(a[per[0]]); o["values_same_sign"] = int(sum(r["same_sign"] for r in table if r["symbol"] == sym))
        o["values_same_sign_by_chance"] = 2.0 ** (1 - len(per)) * o["values"]
        o["effect_rank_correlation"] = {f"{x}~{y}": spear(a[x], a[y]) for x, y in itertools.combinations(per, 2)}
        # pairs: what two values together add to their single effects
        pr = {n: [] for n in per}
        for k1, k2 in itertools.combinations(FACTORS, 2):
            e = {n: effects(d, n, [k1, k2])[0] for n in per}
            for ix in e[per[0]].index:
                for n in per:
                    pr[n].append(e[n].get(ix, np.nan) - eff[n][(k1, ix[0])] - eff[n][(k2, ix[1])])
        b = {n: np.array(pr[n], float) for n in per}
        o["pairs"] = len(b[per[0]]); o["pair_rank_correlation"] = {f"{x}~{y}": spear(b[x], b[y]) for x, y in itertools.combinations(per, 2)}
        # whole combinations: does a good one stay good, and what does choosing on the calibration buy
        q = {n: (net[n] / d[f"{n}_n"].where(d[f"{n}_n"] >= (5 if n == "forward" else MIN_N))).values.astype(float) for n in per}
        o["combination_rank_correlation"] = {f"{x}~{y}": spear(q[x], q[y]) for x, y in itertools.combinations(per, 2)}
        rank_on = "calib" if "calib" in per else "picked"
        ok = d[f"{rank_on}_n"] >= 3 * MIN_N
        s = (d[f"{rank_on}_win"] / d[f"{rank_on}_loss"].clip(lower=1e-9))[ok].sort_values(ascending=False)
        o["selection"] = dict(ranked_on=rank_on, ranked=int(ok.sum()), rows=[])
        for lab, idx in (("best 1%", s.index[: max(1, len(s) // 100)]), ("best 5%", s.index[: len(s) // 20]), ("best 20%", s.index[: len(s) // 5]),
                         ("all", s.index), ("worst 20%", s.index[-(len(s) // 5):])):
            x = d.loc[idx]
            o["selection"]["rows"].append(dict(group=lab, combinations=len(x), **{f"{n}_pf": pf(x[f"{n}_win"].sum(), x[f"{n}_loss"].sum()) for n in per},
                                               **{f"{n}_profitable": float((x[f"{n}_win"] > x[f"{n}_loss"]).mean()) for n in per}))
        cnt = np.all([d[f"{n}_n"] >= (5 if n == "forward" else MIN_N) for n in per], axis=0); good = np.all([net[n] > 0 for n in per], axis=0)
        o["all_periods"] = dict(counted=int(cnt.sum()), profitable_in_all=int((cnt & good).sum()),
                                expected_if_unrelated=float(cnt.sum() * np.prod([(net[n][cnt] > 0).mean() for n in per])))
        rows, o["the_nine_against_random"] = against_random(d, json.load(open(sf)), per); versus += rows
        if "calib" in per:                                             # how often luck gives one preset that made money in every other period
            sel = (d.calib_n >= 60) & (d.calib_win >= 1.3 * d.calib_loss); other = [n for n in per if n != "calib"]
            k = int((sel & np.all([net[n] > 0 for n in other], axis=0)).sum()); c = int(sel.sum())
            o["pass_every_other_period"] = dict(random_with_calib_pf13_and_60_trades=c, of_these_profitable_in_all_others=k,
                                                presets=[r["preset"] for r in rows if all(r[f"{n}_net_r"] > 0 for n in other)], presets_tested=len(rows),
                                                chance_of_at_least_one=float(1 - (1 - k / c) ** len(rows)))
            also = sel & (net["picked"] > 0)                           # the nine were picked on these months too
            o["pass_every_other_period"].update(random_also_profitable_when_picked=int(also.sum()),
                                                chance_of_at_least_one_then=float(1 - (1 - k / int(also.sum())) ** len(rows)))
        x = d[(d.tf == "M10") & (d.forward_n >= 5)]
        o["m10_last_month_by_direction"] = {lab: dict(counted=int((x.sides == s_).sum()), profitable=int(((x.sides == s_) & (x.forward_win > x.forward_loss)).sum()))
                                            for lab, s_ in (("sell", -1), ("both", 0), ("buy", 1))}
        out[sym] = o
    pd.DataFrame(table).to_csv(os.path.join(out_dir, "by_value.csv"), index=False, float_format="%.4f")
    pd.DataFrame(versus).to_csv(os.path.join(out_dir, "presets_vs_random.csv"), index=False, float_format="%.4f")
    json.dump(out, open(os.path.join(out_dir, "combinations.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) >= 6 and sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3], sys.argv[4].split(","), int(sys.argv[5]), int(sys.argv[6]) if len(sys.argv) > 6 else 4)
    elif len(sys.argv) == 5 and sys.argv[1] == "assembled":
        assembled(*sys.argv[2:5])
    elif len(sys.argv) in (4, 5) and sys.argv[1] == "pairs":
        pairs(*sys.argv[2:5])
    elif len(sys.argv) == 5 and sys.argv[1] == "regions":
        regions(*sys.argv[2:5])
    elif len(sys.argv) == 4 and sys.argv[1] == "walk":
        walk(*sys.argv[2:4])
    elif len(sys.argv) in (7, 8) and sys.argv[1] == "checks":
        checks(*sys.argv[2:8])
    elif len(sys.argv) == 6 and sys.argv[1] == "sample":
        sample(*sys.argv[2:6])
    elif len(sys.argv) == 4 and sys.argv[1] == "seconds":
        seconds(*sys.argv[2:4])
    elif len(sys.argv) == 7 and sys.argv[1] == "report":
        report(*sys.argv[2:7])
    else:
        sys.exit(__doc__)
