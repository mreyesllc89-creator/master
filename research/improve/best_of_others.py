"""Added to WHICH_BEST.md after its rule was written (section 2 there): the other preset families of the repository, so that nothing tested before is left out.
usage: best_of_others.py cells   every older family on times it was not picked on, from the stored tests (all_presets.json, tick_cells.csv)
       best_of_others.py m30     the Bitcoin 30-minute family, the only older one that had passed a test on unseen years: its ten preset files and its ten picks for 2026, at the costs
                                 of best10.py (before 2026 a share of the price, in 2026 a 20 USD spread, 20% a year for nights), 2018 to 26 December 2026. As in best10.py the presets' spread
                                 limit of 30 USD is lifted: the cost assumed before 2026 grows with the price and would pass it above about 104,900 USD, in 45% of the minutes of 2025
       best_of_others.py seven FOLDER   the seven tests of WHICH_BEST.md on the 30-minute family's ten picks for 2026; FOLDER: Binance's futures files as for best_of.py minutes. Needs TICK_DIR
       best_of_others.py two            Bitcoin's two families with a profit on times they were not picked on, side by side (after m30, seven and best_of.py families)
LOMA_IMPROVE as for best10.py with a Bitcoin table to 26 December. Results: research/results/best_of/others.json, m30.json, seven_m30.json and two.json."""
import csv, glob, json, os, re, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results"); OUT = f"{RES}/best_of"; ROOT = os.path.join(HERE, "..", "..")
TRAIL = dict(ATRentry="atr", Bollinger="bollinger", Candles="candles", Chandelier="chandelier", EMA="ema", HTFcandle="htfcandle", Hump="hump", Percent="percent", Pivots="pivots", ProfitLock="profitlock", PSAR="psar", SMA="sma", Step="step", R="R")
save = lambda name, d: json.dump(d, open(f"{OUT}/{name}.json", "w"), indent=1)


def split(pf, net): return (net * pf / (pf - 1), net / (pf - 1)) if np.isfinite(pf) and abs(pf - 1) > 1e-9 else (max(net, 0.0), max(-net, 0.0))


def cells():
    A = json.load(open(f"{RES}/input_review/presets/all_presets.json"))["families"]; T = [r for r in csv.DictReader(open(f"{RES}/tick/tick_cells.csv")) if r["model"] == "vt"]; out = {}
    for f, v in A.items():
        P = [(k, p["trades"], *split(p["pf"], p["net_r"])) for k, p in v["periods"].items() if not p["chosen_on"]]; note = ""
        if f.endswith("/gold"):                                         # gold's older half year is in the tick test, by time frame and trailing system
            c = sorted({re.match(r"Loma_(?:T15|BT|N9_\d)_Gold_(M\d+)_([A-Za-z]+)_\d+of\d+_", os.path.basename(x)).groups() for x in glob.glob(f"{ROOT}/{f}/*.set")}); q = [r for r in T if r["symbol"] == "XAUUSD" and r["period"] == "earlier" and (r["tf"], r["trailing"]) in {(a, TRAIL[b]) for a, b in c}]
            assert len(q) == len(c) and sum(int(r["setups"]) for r in q) == v["presets"], (f, c, len(q)); w = np.array([split(float(r["tick_pf"]), float(r["tick_net_r"])) for r in q]).sum(0); P.insert(0, ("15 July to 31 December 2024", sum(int(r["tick_trades"]) for r in q), *w))
        n, w, l = sum(p[1] for p in P), sum(p[2] for p in P), sum(p[3] for p in P); out[f] = dict(presets=v["presets"], trades=n, pf=round(w / l, 3), sum=round(w - l, 1), parts=[dict(what=p[0], trades=p[1], pf=round(p[2] / p[3], 3) if p[3] else None, sum=round(p[2] - p[3], 1)) for p in P])
        print(f"{f:30s} {v['presets']:3d} presets, {n:5d} trades, won per 1.00 lost {w / l:.2f}, {w - l:+.1f}R |", "; ".join(f"{p['what']} {p['trades']} {p['pf']} {p['sum']:+}" for p in out[f]["parts"]))
    save("others", out)


def table():
    """Bitcoin's one-minute prices from August 2017 to 26 December 2026, server time"""
    H = os.environ["LOMA_IMPROVE"]; a, b = pd.read_pickle(f"{H}/BTCUSDT_2017_m1.pkl"), pd.read_pickle(f"{H}/btc_m1.pkl"); bars = pd.concat([a[a.index < b.index[0]], b])[["open", "high", "low", "close"]].astype(float); bars["volume"] = 0.0
    assert bars.index.is_monotonic_increasing and bars.index.is_unique; return bars


def lists(A, W):
    """the family's ten preset files, its ten picks for 2026 (picked on 2023 to 2025 only) in the engine's names, and a function for the picks of another year (each picked on the three years before)"""
    rows = [r for r in csv.DictReader(open(A.SETTINGS, encoding="utf-8")) if A.family(r["file"]) == "presets/btc_wf"]; D = json.load(open(f"{RES}/wf/btcusd_M30_xlzc_stoch_detail.json")); C = W.candidates("M30", 12000); base, special = A.params(rows[0]); files = [(os.path.basename(r["file"])[:-4], *A.params(r)) for r in rows]
    def picked(year):
        own = sorted((p for p in D["picks"] if p["year"] == year), key=lambda p: -p["score"]); picks = []
        for p in own:
            c = C[p["pick"]]; assert all(c[k] == v for k, v in p["setup"].items()), p; q = dict(base, **{k: c[k] for k in base if k in c}, trail_kind="R", trail_p=0, weekend_close=0); q["min_rr"] = min(q["min_rr"], q["tp_rr"] - 0.05); picks.append((f"pick {p['pick']}", q, special))
        return own, picks
    own, picks = picked(2026); assert len(rows) == len(own) == 10; return files, own, picks, special, picked


def m30():
    os.environ.update(HUMP_SYMBOL="BTCUSD", HUMP_SPACE="2"); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(1, HERE)
    import all_presets_test as A, nine_sensitivity as N, hump_search as X, hump_tf_recal as R, hump_tick as K, tick_replay as T, hump_trail2 as T2, hump_wf as W, core
    bars = table(); now = bars.index >= pd.Timestamp("2026-01-01"); price = bars.open.values; spread = np.where(now, 20.0, price * core.COST["BTCUSDT"][0] * core.BPS); ms = lambda x: int(pd.Timestamp(x).value // 10**6)
    Y = [(str(y), f"{y}-01-01", f"{y + 1}-01-01") for y in range(2018, 2026)] + [("2026 to 13 November", "2026-01-01", "2026-11-14 02:00"), ("14 November to 26 December 2026", "2026-11-14 02:00", "2026-12-27 02:00")]
    def ready(half, rate): mk = T2.MarketY(m1=bars, half_spread=half); N._G.update(T=T, K=K, X=X, R=R, mk=mk, mk0=mk, per=[(n, ms(p), ms(q)) for n, p, q in Y], extra={}, rate=rate, sym="BTCUSD")
    files, own, picks, special, picked = lists(A, W)
    same = 0; ready(price * 5.0 / special["reference"], 0.0)              # the study's own costs: 10 USD at its reference price, nothing for nights
    for p, (name, c, s) in zip(own, picks): t = A.measure(c, s)[0]["2026 to 13 November"]; same += t[0] == p["n"] and abs(t[1] - t[2] - p["net_r"]) < 0.02; print("  the study's own figures:", p["n"], round(p["net_r"], 2), "| here", t[0], round(t[1] - t[2], 2))
    total = lambda v: dict(trades=int(v[0]), pf=round(float(v[1] / v[2]), 3) if v[2] else None, sum=round(float(v[1] - v[2]), 2), won=round(float(v[1]), 3), lost=round(float(v[2]), 3))
    out = dict(picks_equal_to_the_study=same); ready(spread / 2, core.COST["BTCUSDT"][1])
    for what, L in (("preset files", files), ("picks for 2026", picks)):
        S = {n: np.zeros(3) for n, _, _ in Y}; each = []
        for name, c, s in L:
            m = A.measure(dict(c, max_spread=1e9), s)[0]; each.append(dict(name=name, parts={n: [int(m[n][0]), round(m[n][1] - m[n][2], 2)] for n in m}))
            for n in m: S[n] += m[n]
        out[what] = dict(total={n: total(v) for n, v in S.items()}, each=each); print(what); [print("  ", n, v) for n, v in out[what]["total"].items()]
        for e in each: print("     ", e["name"][:58], {k[:7]: v for k, v in e["parts"].items()})
    out["picked before each year"] = {str(y): total(sum(np.array(A.measure(dict(c, max_spread=1e9), q)[0][str(y)]) for _, c, q in picked(y)[1])) for y in (2023, 2024, 2025)}; print("picked on the three years before each year (the entry rule was chosen because of these three years, so this is no test):", out["picked before each year"]); save("m30", out)


def seven(folder):
    os.environ.update(HUMP_SYMBOL="BTCUSD", HUMP_SPACE="2"); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(1, HERE)
    import all_presets_test as A, nine_sensitivity as N, hump_search as X, hump_tf_recal as R, hump_tick as K, tick_data as D, hump_trail2 as T2, hump_wf as W, core, best10 as Z, account_best10 as AB
    files, own, picks, _, _ = lists(A, W); X.SPACE["min_risk"] = sorted({*X.SPACE["min_risk"], *W.EXTRA_MIN_RISK}); share = core.COST["BTCUSDT"][0] * core.BPS; rate = core.COST["BTCUSDT"][1]; Y0 = pd.Timestamp("2026-01-01"); start = Y0 - pd.Timedelta(days=500); full = table(); bars = full[full.index >= start]
    def market(b, half): return T2.MarketY(m1=b, half_spread=half if np.ndim(half) else np.full(len(b), half))
    def signals(mk, c, sp):
        pr = K.prepare(mk, dict(X.engine_cfg(dict(X.BASE, **c)))); ok = A.turn_filter(mk, c["tf"], pr["sg"], *sp["turn"]); return dict(pr, sg=np.ascontiguousarray(pr["sg"][ok]), er=np.ascontiguousarray(pr["er"][ok]))
    def go(mk, c, sp, late=0, stream=None):
        """trades opened in 2026: entry, exit (ms), result in R after nights, side, entry price, first stop's distance; distances follow the price, one position at a time"""
        pr = signals(mk, c, sp); first = int(np.searchsorted(mk.t, np.datetime64(Y0))); out = []; busy = -1; until = -1
        for k in range(len(pr["sg"])):
            e = int(pr["er"][k]); e = e + late if e >= 0 else e
            if e < first or e <= busy or e >= len(mk.t): continue
            f = float(mk.o[e] - mk.hs[e]) / sp["reference"]; one = dict(pr, sg=pr["sg"][k:k + 1], er=np.array([e], np.int64), c=dict(pr["c"], buf=pr["c"]["buf"] * f, min_risk=pr["c"]["min_risk"] * f, max_risk=pr["c"]["max_risk"] * f, max_spread=1e9))
            more = 0.0
            if stream is None:
                t = K.run_y(mk, one)
                if not len(t): continue
                a = t.iloc[0]; x = int(a.exit_row); en, ex = (int(mk.t[int(i)].astype("datetime64[ms]").astype(np.int64)) for i in (a.entry_row, x))
            else:
                t = K.run_tick(mk, one, stream, ea=dict(step=2.0, point=0.01, tick=0.01))
                if not len(t): continue
                a = t.iloc[0]; x = int(a.exit_row); en, ex = int(a.entry_ms), int(a.exit_ms)
                if int(a.reason) == 2: more = int(a.side) * (float(a.exit_px) - float(a.tp)) / float(a.risk); assert 0 <= more < 1      # the engine books a target at the best price of that second; here it is filled at the target
            busy = x; out.append((en, ex, float(a.r) - more - mk.o[e] * rate / 365 * (ex // 86400000 - en // 86400000) / float(a.risk), int(a.side), float(a.entry_px) if stream is not None else np.nan, float(a.risk)))
        return np.array(out).reshape(-1, 6)
    def alone(t):
        """the preset alone on $10,000 at 0.5% risk, in the account simulation of the ten"""
        m = AB.Market("BTCUSD", "_until_2026-12-27"); m.sig = pd.DataFrame(dict(no=6, side=t[:, 3].astype(int), entry_ms=t[:, 0].astype(np.int64), exit_ms=t[:, 1].astype(np.int64), entry_q=t[:, 0].astype(np.int64), exit_q=t[:, 1].astype(np.int64), entry_px=t[:, 4], exit_px=np.nan, sl0=np.nan, risk=t[:, 5], r=t[:, 2], net=t[:, 2], reason=1, sym="BTCUSD", half=10.0))
        h = AB.account(dict(BTCUSD=m), 0.5, last="2026-12-27 02:00")[0]; return dict(end=h["end"], trades=h["trades"], won_percent=h["won_percent"], drop_percent=h["biggest_drop"]["percent"], skipped=len(h["skipped"]), lots=h["presets"][0]["lots"])
    rec = lambda t: Z.record(t[:, 2]); wide = np.where(bars.index >= Y0, 20.0, bars.open.values * share)
    main = market(bars, wide / 2); dear = market(bars, wide); wk = bars[bars.index.dayofweek < 5]; week = market(wk, 10.0); f = core.coin("BTCUSDT", "1m", folder); f = f[["open", "high", "low", "close"]].astype(float); f["volume"] = 0.0; f = f[f.index <= bars.index[-1]]; two = market(pd.concat([bars[bars.index < f.index[0]], f]), 10.0)
    sec = D.load_btc(str(Y0), str(bars.index[-1] + pd.Timedelta(minutes=1)), full[(full.index >= Y0)][["open", "high", "low", "close"]]); m1, st, en = D.btc_m1(sec); here = bars[bars.index >= Y0]; assert len(m1) == len(here) and (m1.index == here.index).all() and (np.abs(m1.values / 100 - here[["open", "high", "low", "close"]].values).max() < 0.006); print(len(m1), "minutes of one-second prices equal to the one-minute table")
    pad = np.zeros(len(bars) - len(m1), np.int64); stream = K.second_stream(sec, np.r_[pad, st], np.r_[pad, en], 10.0); M = json.load(open(f"{OUT}/m30.json"))["picks for 2026"]["each"]; before = {e["name"]: {k: v[1] for k, v in e["parts"].items() if len(k) == 4} for e in M}; out = dict(futures_end=str(f.index[-1]), picks=[])
    for place, (name, c, sp) in enumerate(picks, 1):
        t = go(main, c, sp, stream=stream); one = go(main, c, sp); r = t[:, 2]; near = []; same = 0
        for k, step, q in N.neighbours(c, X, R):
            u = go(main, q, sp)
            if len(u) == len(one) and (u[:, :2] == one[:, :2]).all() and np.abs(u[:, 2] - one[:, 2]).max() < 1e-9: same += 1; continue
            near.append(dict(input=k, value=q.get(k) if k != "trail_off" else None, **rec(u)))
        s = np.array([n.get("sum", 0.0) for n in near]); y = before[name]; twin = [n for n, p, _ in files if all(p[k] == c[k] for k in p)]; d = dict(place=place, name=name, preset_file=twin[0] if twin else None, year=dict(**rec(t), without_best_trade=round(float(r.sum() - r.max()), 2), drop=Z.drop(r[np.argsort(t[:, 1], kind="stable")])), one_minute=rec(one), second_source=rec(go(two, c, sp)), twice_the_costs_late=rec(go(dear, c, sp, late=1)), no_weekend_prices=rec(go(week, c, sp)),
                 neighbours=dict(changed=len(near), without_effect=same, with_profit=int((s > 0).sum()), pf_1_3=int(sum(n.get("pf", 0) >= 1.3 for n in near)), all=near), years_up=f"{sum(v > 0 for v in y.values())} of {len(y)}", trades=[[str(pd.to_datetime(int(a), unit="ms"))[:19], str(pd.to_datetime(int(b), unit="ms"))[:19], "buy" if q > 0 else "sell", round(float(v), 3)] for a, b, v, q in t[:, :4]])
        if twin: d["alone"] = alone(t)
        x = {"1 finest prices": d["year"]["pf"] >= 1.3, "2 second source": d["second_source"]["pf"] >= 1.3, "3 twice the costs, late": d["twice_the_costs_late"]["pf"] >= 1.3, "4 without the best trade": d["year"]["without_best_trade"] > 0, "5 one input changed": d["neighbours"]["with_profit"] >= 2 / 3 * len(near), "6 years before": sum(v > 0 for v in y.values()) >= 2 / 3 * len(y), "7 no weekend prices": d["no_weekend_prices"]["sum"] > 0}
        d["tests"] = {k: bool(v) for k, v in x.items()}; d["points"] = sum(d["tests"].values()); out["picks"].append(d); print(place, name, d["preset_file"], "| points", d["points"], "| 2026", d["year"], "| one-minute", d["one_minute"], "| futures", d["second_source"], "| dear, late", d["twice_the_costs_late"], "| no weekend", d["no_weekend_prices"], "|", {k: v for k, v in d["neighbours"].items() if k != "all"}, d["years_up"], flush=True)
    save("seven_m30", out)


def two():
    """the two families period by period; money won and lost in R"""
    W = {a["year"]: (a["trades"], a["won"], a["lost"]) for a in json.load(open(f"{RES}/best10/ways.json"))["own record and similar settings"] if a["market"] == "BTCUSD"}; M = json.load(open(f"{OUT}/m30.json")); g = lambda d: (d["trades"], d["won"], d["lost"]); F, P, B = ({int(k): g(v) for k, v in d.items() if len(k) == 4} for d in (M["preset files"]["total"], M["picks for 2026"]["total"], M["picked before each year"]))
    T = pd.read_csv(f"{RES}/best10/ticks_2026_BTCUSD_until_2026-12-27.csv"); r = np.array([t[3] for d in json.load(open(f"{OUT}/seven_m30.json"))["picks"] for t in d["trades"]]); now = lambda r: (len(r), float(r[r > 0].sum()), float(-r[r < 0].sum())); h, m = now(T.result_R.values), now(r)
    add = lambda *v: tuple(sum(q[i] for q in v) for i in range(3)); show = lambda v: dict(trades=int(v[0]), pf=round(v[1] / v[2], 3), sum=round(v[1] - v[2], 1)); of = lambda d, a, b: add(*(d[y] for y in range(a, b + 1)))
    out = {"five 1-hour presets, picked before each year": {"2020 to 2022": of(W, 2020, 2022), "2023 to 2025": of(W, 2023, 2025), "2021 to 2025": of(W, 2021, 2025), "2026 to 26 December": h, "2020 to 2026, all of it": add(of(W, 2020, 2025), h), "2020 to 2022 and 2026": add(of(W, 2020, 2022), h), "2023 to 2026": add(of(W, 2023, 2025), h)},
           "ten 30-minute presets": {"2018 to 2022, the ten files": of(F, 2018, 2022), "2020 to 2022, the ten files": of(F, 2020, 2022), "2023 to 2025, picked before each year; no test, the entry rule was chosen because of these years": of(B, 2023, 2025), "2026 to 26 December, the ten picks for 2026": m, "2018 to 2022 and 2026, all of it": add(of(F, 2018, 2022), m), "2020 to 2022 and 2026": add(of(F, 2020, 2022), m), "2023 to 2026, picked before each year": add(of(B, 2023, 2025), m)},
           "the ten 30-minute picks for 2026 alone": {"2018 to 2022": of(P, 2018, 2022), "2018 to 2022 and 2026": add(of(P, 2018, 2022), m)}}
    out = {k: {q: show(v) for q, v in d.items()} for k, d in out.items()}; [print(k, *(f"\n   {q}: {v}" for q, v in d.items())) for k, d in out.items()]
    # no figure above holds the presets' spread limit (MaxSpread_Points=3000: 30 USD). At the cost assumed before 2026 it would refuse trades above a price of about 104,900 USD, so in 2025; here the 1-hour presets with it. It does not touch 2018 to 2022
    import best10 as Z, core as K
    Z.setup(); z = Z.load("BTCUSD", "pre"); year = lambda t: t.astype("datetime64[Y]").astype(int) + 1970; mk = Z.Hour("BTCUSD", "2026-01-01"); at = mk.atr_share(); er = mk.er.copy(); wide = mk.o[np.clip(er, 0, None)] * mk.bps * K.BPS > 30.0; got = {}
    for y in range(2020, 2026):
        v, ok = Z.scores(z, y, False)[0][Z.RULE]
        for i in Z.first(v, ok, Z.getter(z, Z.mins(y))):
            for lim in (False, True): mk.er = np.where(wide & lim, -1, er); _, _, t = mk.trades(Z.P[i], Z.points(Z.P[i], at, Z.SYM["BTCUSD"]["ref"])); got.setdefault((lim, y), []).append(t[year(mk.t[t[:, 1].astype(np.int64)]) == y, 3])
    rec = lambda r: dict(trades=int(len(r)), pf=round(float(np.maximum(r, 0).sum() / np.maximum(-r, 0).sum()), 3), sum=round(float(r.sum()), 1)); q = lambda lim, ys: np.concatenate([v for y in ys for v in got[lim, y]])
    assert rec(q(False, range(2020, 2026))) == show(of(W, 2020, 2025)) and all(rec(q(False, [y])) == rec(q(True, [y])) for y in range(2020, 2025))      # the stored figures come out again; only 2025 changes
    out["five 1-hour presets with the presets' spread limit"] = {"2025 without it": rec(q(False, [2025])), "2025 with it": rec(q(True, [2025])), "2020 to 2025 with it": rec(q(True, range(2020, 2026))), "together with 2026": rec(np.r_[q(True, range(2020, 2026)), T.result_R.values])}
    for k, v in out["five 1-hour presets with the presets' spread limit"].items(): print("with the limit of 30 USD:", k, v)
    save("two", out)


if __name__ == "__main__": dict(cells=cells, m30=m30, seven=seven, two=two)[sys.argv[1]](*sys.argv[2:])
