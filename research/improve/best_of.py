"""Which setup is the best? The rule and the result are in WHICH_BEST.md; this program runs its tests.
usage: best_of.py families                 the ten 1-hour presets against the nine older combinations, only on times they were not picked on
       best_of.py minutes SYMBOL [FOLDER]  tests 2, 3, 5 and 7 on one-minute prices; FOLDER: Binance's futures files BTCUSDT-1m-*.zip from December 2025 on (Bitcoin only)
       best_of.py first                    how the first pick of each earlier year did against picks two to five in that year (added after the rule; decides nothing)
       best_of.py points                   tests 1, 4 and 6, the points, the new days, how sure the order is, and each preset alone on $10,000
LOMA_IMPROVE as for best10.py, with a Bitcoin table to 26 December. Run best10_ticks.py SYMBOL until=2026-12-27 for both markets, and for Bitcoin also with weekdays, before points. Results: research/results/best_of/."""
import json, os, sys, numpy as np, pandas as pd
import core as K, best10 as Z
UNTIL = "2026-12-27"; NEW = pd.Timestamp("2026-12-16"); OUT = os.path.join(Z.OUT, "..", "best_of"); TICK = os.path.join(Z.OUT, "..", "tick"); NAME = dict(BTCUSD="Bitcoin", XAUUSD="Gold")
NINE = dict(BTCUSD=[("M2", "atr"), ("M10", "ema"), ("M5", "candles"), ("M5", "htfcandle"), ("M10", "pivots"), ("M5", "sma"), ("M3", "candles"), ("M2", "psar")], XAUUSD=[("M10", "atr")])
PICKS = json.load(open(f"{Z.OUT}/picks.json"))["markets"]
save = lambda name, d: (os.makedirs(OUT, exist_ok=True), json.dump(d, open(f"{OUT}/{name}.json", "w"), indent=1))
both = lambda r: (float(np.maximum(r, 0).sum()), float(np.maximum(-r, 0).sum()))      # money won and lost, in R
year_of = lambda t: t.astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970


def growth(r, x):
    """closed trades one after the other at 0.5% risk of the balance: growth and largest drop in percent, and when"""
    o = np.argsort(x, kind="stable"); e = np.r_[1.0, np.cumprod(1 + 0.005 * r[o])]; d = 1 - e / np.maximum.accumulate(e); j = int(d.argmax()); i = int(e[:j + 1].argmax()); t = x[o].astype("datetime64[m]").astype("datetime64[D]"); return dict(growth_percent=round(100 * float(e[-1] - 1), 1), drop_percent=round(100 * float(d[j]), 1), drop_from=str(t[max(i - 1, 0)]), drop_to=str(t[j - 1]), made_good=bool((e[j:] >= e[i]).any()))


def families():
    """profit factor over all trades from times a family was not picked on"""
    T = pd.read_csv(f"{TICK}/tick_cells.csv"); T = T[T.model == "vt"]; F = pd.read_csv(f"{TICK}/forward2026/combos.csv"); F = F[(F.scenario == "realistic") & (F.period == "forward")]; W = json.load(open(f"{Z.OUT}/ways.json"))[Z.RULE]; out = {}
    for s in NAME:
        rows = []; add = lambda family, what, n, won, lost: rows.append(dict(family=family, what=what, trades=int(n), sum=round(won - lost, 2), pf=round(won / lost, 3) if lost > 1e-9 else None, won=won, lost=lost))
        split = lambda pf, net: (net * pf / (pf - 1), net / (pf - 1)) if np.isfinite(pf) else (net, 0.0)      # won and lost from PF and result
        for per in ("2023", "2024", "earlier"):
            c = [T[(T.symbol == s) & (T.tf == a) & (T.trailing == b) & (T.period == per)] for a, b in NINE[s]]; c = [split(v.tick_pf.iloc[0], v.tick_net_r.iloc[0]) + (v.tick_trades.iloc[0],) for v in c if len(v)]
            if c: assert len(c) == len(NINE[s]); w, l, n = np.array(c).sum(0); add("nine", "15 July to 31 December 2024" if per == "earlier" else per, n, w, l)
        c = F[F.symbol == s]; assert len(c) == len(NINE[s]); w, l = np.array([split(a, b) for a, b in zip(c.pf, c.net_r)]).sum(0); add("nine", "14 November to 15 December 2026", c.trades.sum(), w, l)
        y = [a for a in W if a["market"] == s]; add("ten", f"{y[0]['year']} to {y[-1]['year']}, five picked before each year", sum(a["trades"] for a in y), sum(a["won"] for a in y), sum(a["lost"] for a in y))
        r = pd.read_csv(f"{Z.OUT}/ticks_2026_{s}.csv", parse_dates=["entry"]); add("ten", "1 January to 15 December 2026", len(r), *both(r.result_R.values)); m = r[(r.entry >= "2026-11-14") & (r.entry < NEW)]
        total = {f: dict(trades=sum(a["trades"] for a in rows if a["family"] == f), pf=round(sum(a["won"] for a in rows if a["family"] == f) / sum(a["lost"] for a in rows if a["family"] == f), 3)) for f in ("nine", "ten")}
        month = dict(ten=[dict(preset=int(k), trades=int(len(g)), sum=round(float(g.result_R.sum()), 2)) for k, g in m.groupby("preset")], ten_together=Z.record(m.result_R.values), nine=[dict(setup=a.label, presets=int(a.setups), trades=int(a.trades), sum=round(float(a.net_r), 2), per_preset=round(float(a.net_r / a.setups), 2)) for a in c.itertuples()])
        out[s] = dict(total=total, goes_on=max(total, key=lambda f: total[f]["pf"]), parts=[{k: v for k, v in a.items() if k not in ("won", "lost")} for a in rows], month_new_for_both=month)
        print(NAME[s], total, "->", out[s]["goes_on"]); [print("  ", a) for a in out[s]["parts"]]; print("   14 November to 15 December:", month)
    save("families", out)


def minutes(sym, folder=None):
    Z.setup(); mk = Z.Hour(sym); ref = Z.SYM[sym]["ref"]; at = mk.atr_share(); go = lambda m: int(np.searchsorted(m.t, np.datetime64(Z.CUT))); L = PICKS[sym]["picks"]; run = lambda m, p, d: m.trades(p, d, go(m))[2]; out = {}
    if sym == "BTCUSD":                                                # tests 2 and 7
        o = Z.minutes(sym); f = K.coin("BTCUSDT", "1m", folder); f = f[f.index <= o.index[-1]]; second = Z.Hour(sym, bars=pd.concat([o[o.index < f.index[0]], f])); week = Z.Hour(sym, bars=o[o.index.dayofweek < 5]); out["second_ends"] = str(f.index[-1]); assert np.diff(f.index.values).max() <= np.timedelta64(120, "m")
    late = Z.Hour(sym); late.bps *= 2; late.er = np.where((late.er >= 0) & (late.er + 1 < len(late.t)), late.er + 1, -1)      # test 3: twice the spread and commission, one minute late
    out |= dict(first=str(mk.t[go(mk)])[:16], last=str(mk.t[-1])[:16], picks=[])
    for a in L:
        p = Z.P[a["index"]]; base = run(mk, p, a["inputs"]); assert Z.points(p, at, ref) == {k: a["inputs"][k] for k in ("SL_Buffer_Points", "MinSL_Points", "MaxSL_Points")}; d = dict(no=a["no"], main=Z.record(base[:, 3]), twice_the_costs_one_minute_late=Z.record(run(late, p, a["inputs"])[:, 3]))
        if sym == "BTCUSD": d |= dict(second_source=Z.record(run(second, p, a["inputs"])[:, 3]), no_weekend_prices=Z.record(run(week, p, a["inputs"])[:, 3]))
        else: d["second_source"] = d["main"]                            # gold: test 1 uses Dukascopy, so OANDA, the main test of BEST10.md, is the second source
        near = []; same = 0
        for k in Z.KEYS:                                               # test 5: one input changed to another value of its menu
            for v in K.GRID[k]:
                if v == p[k]: continue
                q = dict(p, **{k: v}); t = run(mk, q, Z.points(q, at, ref))
                if len(t) == len(base) and (t[:, 1:3] == base[:, 1:3]).all() and np.abs(t[:, 3] - base[:, 3]).max() < 1e-9: same += 1; continue
                near.append(dict(input=k, value=v, **Z.record(t[:, 3])))
        s = np.array([n.get("sum", 0.0) for n in near]); d["neighbours"] = dict(changed=len(near), without_effect=same, with_profit=int((s > 0).sum()), share=round(float((s > 0).mean()), 3), middle_sum=round(float(np.median(s)), 2), pf_1_3=int(sum(n.get("pf", 0) >= 1.3 for n in near)), better_than_the_preset=int((s > d["main"]["sum"]).sum()), all=near)
        out["picks"].append(d); print(NAME[sym], a["no"], {k: v if k != "neighbours" else {x: y for x, y in v.items() if x != "all"} for k, v in d.items() if k != "no"}, flush=True)
    save(f"minutes_{sym}", out)


def first():
    """five picked at the start of each year by the way of the ten (BEST10.md, section 2): is the first one also the best of the five in that year?"""
    Z.setup(); out = {}
    for s, y0 in (("BTCUSD", 2020), ("XAUUSD", 2011)):
        z = Z.load(s, "pre"); yr = year_of(z["entry"]); L = []; R, X, F, W = [], [], [], []; end = (z["entry"].astype("datetime64[m]").astype("datetime64[D]").astype(int) + 3) % 7 >= 5
        for y in range(y0, 2026):
            v, ok = Z.scores(z, y, False)[0][Z.RULE]; k = [(yr == y) & (z["n"] == i) for i in Z.first(v, ok, Z.getter(z, Z.mins(y)))]; r = [z["r"][q] for q in k]; L.append(dict(year=y, sum=[round(float(q.sum()), 2) for q in r], trades=[int(len(q)) for q in r])); R.append(r[0]); X.append(z["exit"][k[0]]); F.append(np.concatenate(r)); W.append(np.concatenate([end[q] for q in k]))
        S = np.array([a["sum"] for a in L]); C = np.array([a["trades"] for a in L])
        out[s] = dict(years=len(L), first_was_the_best=int((S.argmax(1) == 0).sum()), first_with_profit=int((S[:, 0] > 0).sum()), others_with_profit=int((S[:, 1:] > 0).sum()), others=int(S[:, 1:].size), first_average=round(float(S[:, 0].sum() / C[:, 0].sum()), 4), others_average=round(float(S[:, 1:].sum() / C[:, 1:].sum()), 4), by_year=L,
                      first_pick_alone_at_half_a_percent=growth(np.concatenate(R), np.concatenate(X)), five_2021_to_2025=Z.record(np.concatenate(F[-5:])), first_pick_2021_to_2025=Z.record(np.concatenate(R[-5:])))
        q = z["n"] == PICKS[s]["picks"][0]["index"]; out[s]["preset_1_before_2026_not_a_test"] = dict(**Z.record(z["r"][q]), **growth(z["r"][q], z["exit"][q]))      # the years it was picked on
        if s == "BTCUSD": out[s]["weekends_before_2026"] = {"preset 1, 2020 to 2025, opened on a weekend": Z.record(z["r"][q & end & (yr >= 2020)]), "preset 1, 2020 to 2025, opened on a weekday": Z.record(z["r"][q & ~end & (yr >= 2020)]), "five picks a year, 2020 to 2025, opened on a weekend": Z.record(np.concatenate(F)[np.concatenate(W)])}
        print(NAME[s], {k: v for k, v in out[s].items() if k != "by_year"})
    save("first", out)


def points():
    import account_best10 as A
    out = dict(markets={})
    def alone(want, kind=""):
        """the presets in want ({market: numbers}) alone on one $10,000 account at 0.5% risk; kind "_weekdays": at a broker without Bitcoin prices on weekends (needs best10_ticks.py BTCUSD weekdays until=...)"""
        m = {}
        for s, nos in want.items(): m[s] = A.Market(s, f"{kind}_until_{UNTIL}"); m[s].sig = m[s].sig[m[s].sig.no.isin(nos)]
        h = A.account(m, 0.5, last=f"{UNTIL} 02:00")[0]; return dict(end=h["end"], trades=h["trades"], won_percent=h["won_percent"], drop_percent=h["biggest_drop"]["percent"], drop_from=h["biggest_drop"]["top"][:10], drop_to=h["biggest_drop"]["low"][:10], open_at_end=h["open_at_end"], skipped=len(h["skipped"]))
    for s in NAME:
        z = Z.load(s, "pre"); zy = year_of(z["entry"]); T = pd.read_csv(f"{Z.OUT}/ticks_2026_{s}_until_{UNTIL}.csv", parse_dates=["entry", "exit"]); old = pd.read_csv(f"{Z.OUT}/ticks_2026_{s}.csv", parse_dates=["entry", "exit"]); E = json.load(open(f"{OUT}/minutes_{s}.json"))["picks"]; rows = []
        k = old[old.ended != "still open"]; q = T[T.entry.isin(k.entry)].merge(k, on=["preset", "entry", "side"], suffixes=("", "_old")); assert len(q) == len(k) and np.abs(q.result_R - q.result_R_old).max() < 0.0011, "the published trades must come out again"
        mo = T.entry.values.astype("datetime64[M]").astype(int); u = np.unique(mo); S = np.array([[T.result_R.values[(mo == v) & (T.preset == n)].sum() for v in u] for n in range(1, 6)]); w = np.random.default_rng(5).integers(0, len(u), (10000, len(u))); first = np.bincount(S[:, w].sum(2).argmax(0), minlength=5) / 10000
        for a, e in zip(PICKS[s]["picks"], E):
            assert a["no"] == e["no"]; g = T[T.preset == a["no"]]; r = g.result_R.values; q = z["n"] == a["index"]; y = {str(v): float(z["r"][q & (zy == v)].sum()) for v in np.unique(zy[q])}; assert y.keys() == a["years"].keys() and all(abs(v - a["years"][k]) < 0.0501 for k, v in y.items()); rec = Z.record(r); new = g[g.entry >= NEW]
            t = {"1 finest prices": rec["pf"] >= 1.3, "2 second source": e["second_source"]["pf"] >= 1.3, "3 twice the costs, late": e["twice_the_costs_one_minute_late"]["pf"] >= 1.3, "4 without the best trade": float(r.sum() - r.max()) > 0, "5 one input changed": e["neighbours"]["with_profit"] >= 2 / 3 * e["neighbours"]["changed"], "6 years before": sum(v > 0 for v in y.values()) >= 2 / 3 * len(y)}
            if s == "BTCUSD": t["7 no weekend prices"] = e["no_weekend_prices"]["sum"] > 0
            rows.append(dict(no=a["no"], points=int(sum(t.values())), of=len(t), rank_before=a["rank"], tests={k: bool(v) for k, v in t.items()}, year=dict(**rec, drop=Z.drop(g.sort_values("exit", kind="stable").result_R.values), best_trade=round(float(r.max()), 2), without_best_trade=round(float(r.sum() - r.max()), 2)), second_source=e["second_source"], twice_the_costs_late=e["twice_the_costs_one_minute_late"],
                             neighbours={k: v for k, v in e["neighbours"].items() if k != "all"}, years_up=f"{sum(v > 0 for v in y.values())} of {len(y)}", no_weekend_prices=e.get("no_weekend_prices"), new_days=dict(trades=int(len(new)), sum=round(float(new.result_R.sum()), 2)), first_place_in_draws=round(float(first[a["no"] - 1]), 3), alone=alone({s: [a["no"]]})))
        order = sorted(rows, key=lambda v: (-v["points"], v["rank_before"])); out["markets"][s] = dict(best=order[0]["no"], order=[v["no"] for v in order], new_days=dict(**{k: v for k, v in Z.record(T[T.entry >= NEW].result_R.values).items() if k != "pf" or v < 1e6}, open=int((T.ended == "still open").sum())), five=Z.record(T.result_R.values), presets=rows)
        print(NAME[s], "best:", order[0]["no"], "order:", [(v["no"], v["points"]) for v in order], "new days:", out["markets"][s]["new_days"], "five in 2026:", out["markets"][s]["five"]); [print("  ", v) for v in rows]; print(T[T.entry >= NEW].to_string(index=False))
    b = {s: [out["markets"][s]["best"]] for s in NAME}; out["the_two_best_on_one_account"] = alone(b); out["all_ten_on_one_account"] = alone({s: [1, 2, 3, 4, 5] for s in NAME}); print("the two best together:", out["the_two_best_on_one_account"]); print("all ten:", out["all_ten_on_one_account"])
    out["the_best_on_Bitcoin_without_weekend_prices"] = alone({"BTCUSD": b["BTCUSD"]}, "_weekdays"); print("the best on Bitcoin without weekend prices:", out["the_best_on_Bitcoin_without_weekend_prices"]); save("points", out)


if __name__ == "__main__": dict(families=families, minutes=minutes, first=first, points=points)[sys.argv[1]](*sys.argv[2:])
