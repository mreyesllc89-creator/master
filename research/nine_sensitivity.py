#!/usr/bin/env python3
"""
How much does each input matter? One-step changes around the 32 presets of the nine forward-tested combinations.

Every preset is run as it is, then once for every neighbouring value of every input that has an effect in it (one input
changed at a time, the values of the calibration's own grid: hump_search.SPACE with HUMP_SPACE=2 and the trailing grids of
hump_tf_recal). Nothing is chosen here and no preset is changed: the run shows whether a preset sits on a broad plateau or on
a lucky point, and which inputs move the result.

Engine: hump_trail2.simulate_y on one-minute bars (the signals and exits the EA's code was compared with trade for trade in
ea_checks/), realistic costs of fwd_test_9.py: BTC 20 USD spread and an assumed overnight charge of 20% a year; gold VT's
spread, 0.60 USD commission per ounce and 6% a year. The presets' reward rule (tick_replay.preset_rr) is kept.

Periods (entry time, server clock):
  2023, 2024   BTC only, from 15 Jan 2023: earlier data, used for no choice
  calib        BTC only, 1 Jan 2025 - 15 May 2026: what the 32 setups were chosen on (never a test result)
  picked       16 May - 13 Nov 2026: what the nine combinations were chosen on
  forward      14 Nov - 15 Dec 2026: used for no choice
The BTC series starts in 2022, so that the trend filters (up to the 200-day EMA) and the hump state are settled, as in a
terminal with history. The study's own series started on 1 Jan 2025: its calibration months hold a few other trades.

Usage (repository root; NUMBA_CACHE_DIR and PYTHONDONTWRITEBYTECODE=1 as for the replay):
  HUMP_SYMBOL=BTCUSD python3 research/nine_sensitivity.py run <btcusd_picks.json> <folder of BTC one-minute zips from 2022> <out.json> [workers]
  HUMP_SYMBOL=XAUUSD python3 research/nine_sensitivity.py run <xauusd_picks.json> span <out.json> [workers]      # gold ticks as for tick_replay.py
  python3 research/nine_sensitivity.py spread <btcusd_picks.json> <folder of BTC one-minute zips from 2022> <out.json> [workers]      # the 28 BTC presets at
      other spreads: 10, 20 and 30 USD, and a spread in proportion to the price (20 USD at the average price since 16 May 2026)
  python3 research/nine_sensitivity.py trailing <btcusd_picks.json> <folder of BTC one-minute zips from 2022> <out.json> [workers]    # the 28 BTC presets with
      their trailing stop and without it: result and deepest fall of the summed R (by exit time) in every period
  python3 research/nine_sensitivity.py report <btc.json> <gold.json> <out_dir>      -> sensitivity.json, by_input.csv, by_value.csv, by_preset.csv
  python3 research/nine_sensitivity.py variants <btcusd_picks.json> <dir> <input,input,...>      # the changed setups as a picks file, for
      TICK_BTC_HALF=10 HUMP_SYMBOL=BTCUSD python3 research/tick_replay.py run <dir> fwd all vt     # one-second prices, then
  python3 research/nine_sensitivity.py ticks <dir of the 32 presets' replay> <dir>                 # pooled PF with the change and without it
"""
import collections, copy, csv, json, multiprocessing as mp, os, sys, time
import numpy as np, pandas as pd

os.environ.setdefault("HUMP_SPACE", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SWAP = {"BTCUSD": 0.20, "XAUUSD": 0.06}
HALF = 10.0                                                            # BTC: half of the 20 USD spread
PERIODS = [("2023", "2023-01-15", "2024-01-01"), ("2024", "2024-01-01", "2025-01-01"), ("calib", "2025-01-01", "2026-05-16 03:00"),
           ("picked", "2026-05-16 03:00", "2026-11-14 02:00"), ("forward", "2026-11-14 02:00", "2026-12-16 02:00")]
GOLD_PERIODS = [("picked", "2026-05-16 03:00", "2026-11-14 00:00"), ("forward", "2026-11-14 00:00", "2026-12-16 02:00")]
#: engine key -> the EA's input
INPUT = dict(big_mult="BigHumpMultiplier", hist="BigHumpHistory", big_min_bars="BigHumpMinBars", stoch_req="RequireStochLevel", stoch_k="Stoch_K",
             stoch_lv="StochLow / StochHigh", macd="MACD_Fast / MACD_Slow", pb_min_bars="PullbackMinBars", pb_max_ratio="PullbackMaxRatio",
             break_ratio="TrendBreakRatio", max_signals="MaxSignalsPerBigHump", trend_max_bars="TrendMaxBars", session="TradingHoursStart / End",
             htf="HTF_Timeframe / UseHTFFilter", htf_ema="HTF_EMA_Period", buf="SL_Buffer_Points", min_risk="MinSL_Points", tp_rr="TP_RR",
             max_hold="MaxHoldMinutes", eod="EndOfDayTime / CloseAtEndOfDay", sides="TradeDirection", trail_start="TrailStartR",
             trail_dist="TrailDistanceR", trail_p="TrailParam", trail_off="TrailMode (trailing off)")
CATEGORICAL = ("stoch_req", "stoch_lv", "session", "htf", "eod", "sides")
MACD_ORDER = ["8-17", "10-22", "12-26", "16-35"]                       # fast to slow


def neighbours(p, X, R):
    """(input key, step, setup) of every one-step change that has an effect in this setup. Step: -1 / +1 along the ordered
    values, 0 for another value of a category."""
    kind, tf = p["trail_kind"], p["tf"]
    out = []

    def put(k, step, v, **more):
        q = dict(p); q[k] = v; q.update(more)
        if k == "tp_rr" and q["min_rr"] > v - 0.05 + 1e-9:
            q["min_rr"] = round(v - 0.05, 2)                           # else the EA would refuse every trade
        out.append((k, step, q))
    for k in ("big_mult", "hist", "big_min_bars", "pb_min_bars", "pb_max_ratio", "break_ratio", "max_signals", "trend_max_bars", "buf", "min_risk", "tp_rr",
              "htf_ema", "stoch_k", "max_hold", "macd"):
        if k == "htf_ema" and p["htf"] == "none" or k == "stoch_k" and not p["stoch_req"]:
            continue
        vals = list(X.SPACE[k])
        if k == "max_hold":
            vals = [v for v in vals if v > 0] + [0]                    # 0 = no limit: the longest
        if k == "macd":
            assert sorted(vals) == sorted(MACD_ORDER)
            vals = MACD_ORDER
        i = vals.index(p[k])
        for d in (-1, 1):
            if 0 <= i + d < len(vals):
                put(k, d, vals[i + d])
    for k in CATEGORICAL:
        if k == "stoch_lv" and not p["stoch_req"]:
            continue
        vals = R.valid_htfs(tf) if k == "htf" else list(X.SPACE[k])
        for v in vals:
            if v != p[k]:
                put(k, 0, v)
    grid = dict(R.trail_space(), **R.trail_space_y(tf))[kind]
    for k in ("trail_start", "trail_dist", "trail_p"):
        vals = sorted({g[k] for g in grid if k in g})
        if p[k] not in vals:
            continue
        i = vals.index(p[k])
        for d in (-1, 1):
            if 0 <= i + d < len(vals):
                put(k, d, vals[i + d])
    q = dict(p, trail_kind="none", trail_start=0.0)
    out.append(("trail_off", 0, q))
    return out


_G = {}


def _measure(p, free=False, engine=None):
    """Per period: trades, gross profit and gross loss in R (realistic costs; free: none at all) of a setup; and its trades.
    engine: another function (market, settings) -> trades in place of the engine's own run (all_presets_test.py)."""
    T, K, mk, per, extra, rate, sym = (_G[k] for k in ("T", "K", "mk", "per", "extra", "rate", "sym"))
    if free:
        mk, extra, rate = _G["mk0"], {}, 0.0
    cfg = T.engine_cfg(p, extra)
    df = engine(mk, cfg) if engine else K.run_y(mk, K.prepare(mk, cfg))
    e, x = df.entry_row.values.astype(np.int64), df.exit_row.values.astype(np.int64)
    if not len(df):
        return {n: (0, 0.0, 0.0) for n, _, _ in per}, df
    te = mk.t[e].astype("datetime64[ms]").astype(np.int64); tx = mk.t[x].astype("datetime64[ms]").astype(np.int64)
    if sym == "BTCUSD":
        nights = tx // 86400000 - te // 86400000                       # every server midnight held
    else:
        nights = _G["F"].nights(te, tx, True)
    r = df.r.values - mk.o[e] * rate / 365.0 * nights / df.risk.values
    df = df.assign(r_net=r, te=te, tx=tx)
    out = {}
    for n, a, b in per:
        m = (te >= a) & (te < b)
        out[n] = (int(m.sum()), float(r[m & (r > 0)].sum()), float(-r[m & (r < 0)].sum()))
    return out, df


def _job(pick):
    key, p = pick["key"], pick["params"]
    X, R = _G["X"], _G["R"]
    base, df = _measure(p)
    rows = [dict(preset=key, input="base", step=0, value=None, per=base), dict(preset=key, input="no_costs", step=0, value=None, per=_measure(p, True)[0])]
    moved = {}
    for k, step, q in neighbours(p, X, R):
        m, o = _measure(q)
        if k == "trail_off":                                           # how many trades the trailing stop ends differently
            j = df.merge(o[["te", "side", "tx", "r_net"]], on=["te", "side"], how="left", suffixes=("", "_o"))
            ch = (j.tx != j.tx_o) | ((j.r_net - j.r_net_o).abs() > 1e-9)
            moved = {n: (int(((j.te >= a) & (j.te < b)).sum()), int((ch & (j.te >= a) & (j.te < b)).sum())) for n, a, b in _G["per"]}
        rows.append(dict(preset=key, input=k, step=step, value=(q[k] if k != "trail_off" else "off"), was=(p[k] if k != "trail_off" else p["trail_kind"]), per=m))
    risk = df.risk.values
    cost = (2 * _G["mk"].hs[df.entry_row.values.astype(np.int64)] + _G["extra"].get("comm", 0.0)) / risk
    med = lambda v, a, b: (lambda m: float(np.median(v[m])) if m.any() else None)((df.te.values >= a) & (df.te.values < b))
    info = dict(preset=key, tf=p["tf"], sides=int(p["sides"]), trailing_changed=moved, median_risk={n: med(risk, a, b) for n, a, b in _G["per"]},
                median_cost_r={n: med(cost, a, b) for n, a, b in _G["per"]})
    trades = np.column_stack([df.te.values, df.tx.values, df.side.values, df.r_net.values, df.risk.values]) if len(df) else np.zeros((0, 5))
    return rows, info, key, trades


def setup(data, warm=None):
    """The symbol's bars, periods and costs into _G, before the workers are forked. data: the folder of BTC one-minute zips, or
    'span' for the gold ticks. warm: a setup to run once, so that the engine is compiled before the fork."""
    t0 = time.time()
    import hump_search as X, hump_tf_recal as R, hump_tick as K, tick_replay as T, hump_trail2 as T2
    sym = T.SYM
    if sym == "BTCUSD":
        import tick_data as D
        bars = D.btc_minutes_from_zips(data)
        bars = bars[bars.index < pd.Timestamp("2026-12-16 02:00")]
        print(f"{len(bars):,} minutes {bars.index[0]} .. {bars.index[-1]} ({time.time() - t0:.0f}s)", flush=True)
        R.clock_check(bars[bars.index >= pd.Timestamp("2025-01-01")], "BTC one-minute bars")
        mk = T2.MarketY(m1=bars, half_spread=np.full(len(bars), HALF)); extra = {}; per = PERIODS
    else:
        sp = T.GoldSpan("fwd")
        mk = T2.MarketY(m1=sp.bars, half_spread=sp.facts["vt"]["hs"]); extra = dict(comm=R.VT_COMM); per = GOLD_PERIODS
        import fwd_test_9 as F
        _G["F"] = F
    per = [(n, int(pd.Timestamp(a).value // 10**6), int(pd.Timestamp(b).value // 10**6)) for n, a, b in per]
    mk0 = copy.copy(mk); mk0.hs = np.zeros_like(mk.hs)                  # the same bars and indicators, no spread
    _G.update(T=T, K=K, X=X, R=R, mk=mk, mk0=mk0, per=per, extra=extra, rate=SWAP[sym], sym=sym)
    if warm:
        _measure(warm)
    return sym


def run(picks, data, out, workers=4):
    t0 = time.time()
    allp = [q for c in json.load(open(picks))["cells"] for q in c["picks"]]
    sym = setup(data, allp[0]["params"]); mk, per = _G["mk"], _G["per"]
    order = sorted(allp, key=lambda q: (q["params"]["tf"], q["params"]["macd"]))
    with mp.get_context("fork").Pool(workers) as pool:
        res = pool.map(_job, order, chunksize=max(1, len(order) // (workers * 3)))
    rows = [r for a, _, _, _ in res for r in a]
    d = dict(symbol=sym, periods=[n for n, _, _ in per], rows=rows, info=[i for _, i, _, _ in res], first=str(mk.m1.index[0]), last=str(mk.m1.index[-1]))
    json.dump(d, open(out, "w"))
    np.savez_compressed(os.path.splitext(out)[0] + "_trades.npz", **{k: t for _, _, k, t in res})
    print(f"{sym}: {len(allp)} presets, {len(rows)} runs ({time.time() - t0:.0f}s) -> {out}", flush=True)


def pf(w, l):
    return w / l if l > 0 else (float("inf") if w > 0 else float("nan"))


def _spread_job(pick):
    out = {}
    for name, m in _G["spreads"]:
        _G["mk"] = m; out[name] = _measure(pick["params"])[0]
    return pick["key"], out


def spread(picks, data, out, workers=4):
    allp = [q for c in json.load(open(picks))["cells"] for q in c["picks"]]
    setup(data, allp[0]["params"]); mk = _G["mk"]
    ref = float(mk.o[mk.t >= np.datetime64(PERIODS[3][1])].mean()); spreads = [("10", 5.0), ("20", HALF), ("30", 15.0), ("in proportion", HALF * mk.o / ref)]
    _G["spreads"] = []
    for name, hs in spreads:
        m = copy.copy(mk); m.hs = np.zeros_like(mk.hs) + hs; _G["spreads"].append((name, m))
    with mp.get_context("fork").Pool(workers) as pool:
        res = dict(pool.map(_spread_job, allp, chunksize=1))
    names = [n for n, _, _ in _G["per"]]; mid = {n: 2 * HALF * float(mk.o[(mk.t >= np.datetime64(a)) & (mk.t < np.datetime64(b))].mean()) / ref for n, a, b in PERIODS}
    pool_ = lambda keys, sp: {n: (lambda v: dict(trades=int(v[0]), pf=pf(v[1], v[2]), net_r=float(v[1] - v[2])))(np.array([res[k][sp][n] for k in keys], float).sum(0)) for n in names}
    cells = list(dict.fromkeys(k.rsplit(":", 1)[0] for k in res))
    d = dict(reference_price=ref, average_spread_in_proportion=mid, all={sp: pool_(list(res), sp) for sp, _ in spreads},
             combinations={c: {sp: pool_([k for k in res if k.rsplit(":", 1)[0] == c], sp) for sp, _ in spreads} for c in cells})
    json.dump(d, open(out, "w"), indent=1)
    print(f"20 USD at {ref:,.0f} USD; in proportion, on average: " + ", ".join(f"{n} {v:.1f} USD" for n, v in mid.items()))
    for sp, _ in spreads:
        print(f"{sp:>14s}", "  ".join(f"{n} {v['pf']:.2f} ({v['trades']}, {v['net_r']:+.1f}R)" for n, v in d["all"][sp].items()),
              " combinations that lost:", {n: sum(d["combinations"][c][sp][n]["net_r"] < 0 for c in cells) for n in names})


def _trailing_job(pick):
    p = pick["params"]; cols = ["te", "tx", "r_net"]
    return [_measure(q)[1][cols].to_numpy(float) for q in (p, dict(p, trail_kind="none", trail_start=0.0))]


def _fall(t):
    s = t[np.argsort(t[:, 1], kind="stable"), 2].cumsum()
    return float((np.maximum.accumulate(np.concatenate([[0.0], s]))[1:] - s).max()) if len(s) else 0.0


def trailing(picks, data, out, workers=4):
    allp = [q for c in json.load(open(picks))["cells"] for q in c["picks"]]
    setup(data, allp[0]["params"])
    with mp.get_context("fork").Pool(workers) as pool:
        res = pool.map(_trailing_job, allp, chunksize=1)
    d = {}
    for n, a, b in _G["per"]:
        d[n] = {}
        for i, lab in enumerate(("on", "off")):
            cut = [r[i][(r[i][:, 0] >= a) & (r[i][:, 0] < b)] for r in res]; t = np.vstack(cut); r = t[:, 2]
            d[n][lab] = dict(trades=len(t), pf=pf(float(r[r > 0].sum()), float(-r[r < 0].sum())), net_r=float(r.sum()), deepest_fall_r=_fall(t),
                             average_loss_r=float(r[r < 0].mean()), average_fall_of_one_preset_r=float(np.mean([_fall(c) for c in cut])))
        print(n, {k: {q: round(x, 2) for q, x in v.items()} for k, v in d[n].items()})
    json.dump(d, open(out, "w"), indent=1)


def report(btc, gold, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    D = [json.load(open(btc)), json.load(open(gold))]
    by_preset, by_input, by_value = [], [], []
    for d in D:
        base = {r["preset"]: r["per"] for r in d["rows"] if r["input"] == "base"}
        nb = collections.defaultdict(list)
        for r in d["rows"]:
            if r["input"] not in ("base", "no_costs"):
                nb[r["preset"]].append(r)
        info = {i["preset"]: i for i in d["info"]}
        for k, b in base.items():
            row = dict(symbol=d["symbol"], preset=k, neighbours=len(nb[k]))
            for n in d["periods"]:
                x = [pf(*q["per"][n][1:]) for q in nb[k] if q["per"][n][0] >= 5]
                net = [q["per"][n][1] - q["per"][n][2] for q in nb[k]]
                me = b[n][1] - b[n][2]
                mv = info[k]["trailing_changed"][n]
                row.update({f"{n}_trades": b[n][0], f"{n}_pf": pf(*b[n][1:]), f"{n}_net_r": me, f"{n}_nb_median_pf": float(np.median(x)) if x else None,
                            f"{n}_nb_profitable": float(np.mean([v > 0 for v in net])), f"{n}_better_than": sum(me > v + 1e-9 for v in net),
                            f"{n}_worse_than": sum(me < v - 1e-9 for v in net), f"{n}_trailing_changed": mv[1] / mv[0] if mv[0] else None,
                            f"{n}_median_risk": info[k]["median_risk"][n], f"{n}_median_cost_r": info[k]["median_cost_r"][n]})
            by_preset.append(row)
    # one input, one step, over every preset where that step exists: the pooled result against the same presets unchanged
    for d in D:
        base = {r["preset"]: r["per"] for r in d["rows"] if r["input"] == "base"}
        g, gv = collections.defaultdict(list), collections.defaultdict(list)
        for r in d["rows"]:
            if r["input"] not in ("base", "no_costs"):
                step = r["step"] if r["step"] else "other"
                if r["input"] == "htf":
                    step = "off" if r["value"] == "none" else ("on" if r["was"] == "none" else "other")
                g[(r["input"], step)].append(r)
                if not r["step"] or r["input"] == "macd":
                    gv[(r["input"], f"{r['was']} -> {r['value']}")].append(r)
        for (k, step), rs, dest in [(a, b, by_input) for a, b in g.items()] + [(a, b, by_value) for a, b in gv.items()]:
            row = dict(symbol=d["symbol"], input=INPUT[k], key=k, step=step, presets=len({r["preset"] for r in rs}), runs=len(rs))
            for n in d["periods"]:
                cnt = collections.Counter(r["preset"] for r in rs)
                v = np.array([[r["per"][n][q] / cnt[r["preset"]] for q in (0, 1, 2)] for r in rs]).sum(0)      # several other values of a category: their mean
                b = np.array([[base[p][n][q] for q in (0, 1, 2)] for p in cnt]).sum(0)
                row.update({f"{n}_base_pf": pf(b[1], b[2]), f"{n}_pf": pf(v[1], v[2]), f"{n}_base_avg_r": (b[1] - b[2]) / b[0] if b[0] else None,
                            f"{n}_avg_r": (v[1] - v[2]) / v[0] if v[0] else None, f"{n}_trades": float(v[0]), f"{n}_base_trades": int(b[0]),
                            f"{n}_net_r": v[1] - v[2], f"{n}_base_net_r": b[1] - b[2]})
            dest.append(row)
    for name, rows in (("by_preset", by_preset), ("by_input", by_input), ("by_value", by_value)):
        keys = list(collections.OrderedDict((k, 0) for r in rows for k in r))
        with open(os.path.join(out_dir, name + ".csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, keys, lineterminator="\n"); w.writeheader()
            for r in rows:
                w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
    # the whole set: chosen settings against their neighbours
    tot = {}
    for d in D:
        s = {}
        base = {r["preset"]: r["per"] for r in d["rows"] if r["input"] == "base"}
        for n in d["periods"]:
            b = np.array([v[n] for v in base.values()], float).sum(0)
            f = np.array([r["per"][n] for r in d["rows"] if r["input"] == "no_costs"], float).sum(0)
            vs = [r for r in d["rows"] if r["input"] not in ("base", "no_costs")]
            v = np.array([r["per"][n] for r in vs], float).sum(0)
            rows = [r for r in by_preset if r["symbol"] == d["symbol"]]
            s[n] = dict(base_trades=int(b[0]), base_pf=pf(b[1], b[2]), base_net_r=b[1] - b[2], neighbours_pf=pf(v[1], v[2]), neighbours=len(vs),
                        neighbours_profitable=float(np.mean([r["per"][n][1] > r["per"][n][2] for r in vs])),
                        better_than=int(sum(r[f"{n}_better_than"] for r in rows)), worse_than=int(sum(r[f"{n}_worse_than"] for r in rows)),
                        presets_profitable=int(sum(v[n][1] > v[n][2] for v in base.values())), presets=len(base),
                        no_costs_trades=int(f[0]), no_costs_pf=pf(f[1], f[2]), no_costs_net_r=f[1] - f[2],
                        trailing_changed=float(sum(i["trailing_changed"][n][1] for i in d["info"]) / max(1, sum(i["trailing_changed"][n][0] for i in d["info"]))))
        tot[d["symbol"]] = s
    json.dump(dict(total=tot, by_preset=by_preset, by_input=by_input, by_value=by_value, periods=dict((n, [a, b]) for n, a, b in PERIODS)),
              open(os.path.join(out_dir, "sensitivity.json"), "w"), indent=1)
    for s, x in tot.items():
        for n, v in x.items():
            print(s, n, {k: (round(q, 3) if isinstance(q, float) else q) for k, q in v.items()})


# ----------------------------------------------------------------------------- the same changes on one-second prices
def variants(picks, out_dir, inputs):
    """The chosen inputs' changed setups in the form tick_replay.py reads (key: preset|input|value)."""
    import hump_search as X, hump_tf_recal as R
    d = json.load(open(picks)); want = inputs.split(","); cells = []
    for c in d["cells"]:
        for q in c["picks"]:
            for k, step, v in neighbours(q["params"], X, R):
                if k in want:
                    val = "off" if k == "trail_off" else v[k]
                    cells.append(dict(tf=c["tf"], kind=v["trail_kind"], picks=[dict(key=f"{q['key']}|{k}|{val}", params=v)]))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(dict(symbol=d["symbol"], cells=cells), open(os.path.join(out_dir, os.path.basename(picks)), "w"))
    print(len(cells), "changed setups")


def ticks(base_dir, var_dir):
    import fwd_test_9 as F
    sel = lambda t: F.with_swap(t[t.model == "vt"], F.SWAP_BTC, False)
    b, v = sel(F.load(base_dir, "BTCUSD", HALF)), sel(F.load(var_dir, "BTCUSD", HALF))
    v[["preset", "input", "value"]] = v.key.str.split("|", expand=True)
    name = dict(calibration="calib", unseen="picked", forward="forward"); out = []
    for k in v.input.unique():
        w = v[v.input == k]; runs = w.drop_duplicates(["preset", "value"]).preset.value_counts()
        row = dict(input=INPUT[k], key=k, presets=len(runs), runs=int(runs.sum()))
        for p, n in name.items():
            x, y = b[(b.period == p) & b.key.isin(runs.index)], w[w.period == p]
            wt = 1.0 / y.preset.map(runs).values
            g = [float((y.r.values * wt)[s].sum()) for s in (y.r.values > 0, y.r.values < 0)]
            row.update({f"{n}_base_pf": F.pf(x.r), f"{n}_pf": pf(g[0], -g[1]), f"{n}_base_net_r": float(x.r.sum()), f"{n}_net_r": g[0] + g[1]})
        out.append(row); print({a: (round(q, 2) if isinstance(q, float) else q) for a, q in row.items()})
    json.dump(out, open(os.path.join(var_dir, "ticks.json"), "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 4)
    elif len(sys.argv) >= 5 and sys.argv[1] in ("spread", "trailing"):
        globals()[sys.argv[1]](sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 4)
    elif len(sys.argv) == 5 and sys.argv[1] in ("report", "variants"):
        globals()[sys.argv[1]](*sys.argv[2:5])
    elif len(sys.argv) == 4 and sys.argv[1] == "ticks":
        ticks(*sys.argv[2:4])
    else:
        sys.exit(__doc__)
