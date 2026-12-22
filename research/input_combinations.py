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
               spread of the random sets is a little too narrow for them.

  assembled    the setup a user would build from such tables: the best single value of every input put together, chosen on some
               periods (the same values on every timeframe; of the trailing systems the best one and its best numbers) and run
               on the others

  seconds      a sample of the 'like' combinations replayed on one-second prices, against their one-minute figures: is the
               one-minute engine as fair to random settings as it is to the presets?

Usage (repository root; environment as for nine_sensitivity.py):
  HUMP_SYMBOL=BTCUSD python3 research/input_combinations.py run <folder of BTC one-minute zips from 2022> <out.csv.gz> <TF,TF,...> <N> [workers]
  HUMP_SYMBOL=XAUUSD python3 research/input_combinations.py run span <out.csv.gz> <TF,TF,...> <N> [workers]
  HUMP_SYMBOL=... python3 research/input_combinations.py assembled <folder of zips, or span> <the symbol's csv.gz> <out.json>
  python3 research/input_combinations.py sample <btc.csv.gz> <btc.json> <dir> <combinations per preset>      # then, for the one-second prices:
      TICK_BTC_HALF=10 HUMP_SYMBOL=BTCUSD python3 research/tick_replay.py run <dir> fwd all vt     and     input_combinations.py seconds <dir> <out.json>
  python3 research/input_combinations.py report <btc.csv.gz> <gold.csv.gz> <btc.json> <gold.json> <out_dir>
      (the .json files: nine_sensitivity.py run)                                         -> combinations.json, by_value.csv, presets_vs_random.csv
"""
import collections, itertools, json, multiprocessing as mp, os, random, sys, time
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
    elif len(sys.argv) == 6 and sys.argv[1] == "sample":
        sample(*sys.argv[2:6])
    elif len(sys.argv) == 4 and sys.argv[1] == "seconds":
        seconds(*sys.argv[2:4])
    elif len(sys.argv) == 7 and sys.argv[1] == "report":
        report(*sys.argv[2:7])
    else:
        sys.exit(__doc__)
