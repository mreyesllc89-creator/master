"""The best 30 (BEST30.md): the list of BEST10.md with fifteen places per market instead of five. Places 1 to 5 are the ten presets of BEST10.md, places 6 to 15 are new.
usage: best30.py pick          from the years before 2026 only: the thirty -> picks.json; what places 6 to 15 made in earlier years, and seven limits for shared trades -> before.json, limits.txt
       best30.py ticks SYM     the fifteen of a market in 2026: one-minute prices next to all 1,600 settings, then the finest prices (best10.py check, best10_ticks.py SYM until=2026-12-27; Bitcoin also without weekend prices)
       best30.py tests SYM [F] the tests of WHICH_BEST.md on one-minute prices (best_of.py minutes; F as there, Bitcoin only)
       best30.py account       every one alone and all together on $10,000, the points -> account.json, BEST30.csv
LOMA_IMPROVE and TICK_DIR as for best10.py and best10_ticks.py (best10.py pool pre must have been run). Results go to research/results/best30."""
import json, os, subprocess, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results"); OUT = os.environ["LOMA_BEST_OUT"] = os.path.join(RES, "best30"); os.makedirs(OUT, exist_ok=True)
import best10 as Z
PLACES, LIMIT, UNTIL, NAME, Y0 = 15, 0.75, "2026-12-27", dict(BTCUSD="Bitcoin", XAUUSD="Gold"), dict(BTCUSD=2020, XAUUSD=2011); load = lambda *p: json.load(open(os.path.join(RES, *p))); year_of = lambda t: t.astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970
save = lambda name, d: json.dump(d, open(os.path.join(OUT, name), "w"), indent=1)


def go_on(score, ok, sets, first, limit=LIMIT):
    """places 6 to 15: down the ranking from its top; a setting is left out when it shares more than LIMIT of its trades (of the shorter list of the two) with one that is already on the list"""
    out = [int(i) for i in first]
    for i in np.argsort(-np.where(ok, score, -1e9), kind="stable"):
        if not ok[i] or len(out) == PLACES: break
        if i not in out and all(len(sets(i) & sets(j)) <= limit * min(len(sets(i)), len(sets(j))) for j in out): out.append(int(i))
    return out


def pick():
    Z.setup(); out = dict(rule=Z.RULE, places=PLACES, limit_first_five=0.5, limit_after=LIMIT, before=str(Z.CUT.date()), markets={}); before = {}; T = ["Places 6 to 15 with seven limits for shared trades, only years before 2026: picked at the start of each year, looked at in that year"]
    for sym, y0 in Y0.items():
        z = Z.load(sym, "pre"); assert z["exit"].max() < Z.mins(2026); yr = year_of(z["entry"]); key = z["bar"] * 2 + (z["side"] > 0); S = {y: Z.scores(z, y, False) for y in range(y0, 2027)}; G = {y: Z.getter(z, Z.mins(y)) for y in S}; F = {y: Z.first(*S[y][0][Z.RULE], G[y]) for y in S}
        for limit in (0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0):
            rows = []; diff = [0, 0, 0]
            for y in S:
                v, ok = S[y][0][Z.RULE]; p = go_on(v, ok, G[y], F[y], limit)
                if y == 2026: ranks = [int((v[ok] > v[i]).sum()) + 1 for i in p]; continue
                te = yr == y; diff[0] += len(np.unique(key[te & np.isin(z["n"], p)])); diff[1] += int((te & np.isin(z["n"], p)).sum()); diff[2] += len(np.unique(key[te & np.isin(z["n"], p[:5])]))
                for a, b in ((0, 5), (5, PLACES)): r = z["r"][te & np.isin(z["n"], p[a:b])]; rows.append(dict(year=y, places=f"{a + 1} to {b}", settings=len(p[a:b]), **Z.record(r), won_R=float(np.maximum(r, 0).sum()), lost_R=float(np.maximum(-r, 0).sum()), settings_with_profit=int(sum(z["r"][te & (z["n"] == n)].sum() > 0 for n in p[a:b]))))
            f = pd.DataFrame(rows); f["total"] = f.won_R - f.lost_R; q = {n: dict(trades=int(g.trades.sum()), average=round(float(g.total.sum() / g.trades.sum()), 4), sum=round(float(g.total.sum()), 1), pf=round(float(g.won_R.sum() / g.lost_R.sum()), 3), years_with_profit=f"{int((g.total > 0).sum())} of {len(g)}", settings_with_profit=f"{int(g.settings_with_profit.sum())} of {int(g.settings.sum())}") for n, g in f.groupby("places", sort=False)}
            T.append(f"{NAME[sym]:8s} limit {limit:4.2f}: {q['6 to 15']['trades']} trades {q['6 to 15']['average']:+.3f}R PF {q['6 to 15']['pf']:.2f}, years with profit {q['6 to 15']['years_with_profit']}, settings with profit {q['6 to 15']['settings_with_profit']}; places in the ranking for 2026: {ranks[5:]}")
            if limit == LIMIT: before[sym] = dict(together=q, different_trades=dict(fifteen=diff[0], fifteen_trades=diff[1], first_five=diff[2]), years=[{k: v for k, v in a.items() if k not in ("won_R", "lost_R")} for a in rows])
        sc, _, t, c, su = S[2026]; v, ok = sc[Z.RULE]; sets = G[2026]; pk = go_on(v, ok, sets, F[2026]); assert pk[:5] == [a["index"] for a in load("best10", "picks.json")["markets"][sym]["picks"]] and len(pk) == PLACES, "places 1 to 5 must be the ten"; L = []
        for no, i in enumerate(pk, 1):
            q = z["n"] == i; r = z["r"][q]; x = Z.ea_inputs(Z.P[i], sym, float(z["atr"]), no); place = lambda s: int((s[ok] > s[i]).sum()) + 1; y = {int(u): float(r[yr[q] == u].sum()) for u in np.unique(yr)}; near = max(((len(sets(i) & sets(j)) / min(len(sets(i)), len(sets(j))), -n) for n, j in enumerate(pk[:no - 1], 1)), default=(0, 0))
            if no > 5: x["MagicNumber"] = (26122700 if sym == "BTCUSD" else 26122750) + no                       # the numbers right after the ten's are in use
            else: assert x == load("best10", "picks.json")["markets"][sym]["picks"][no - 1]["inputs"], no
            L.append(dict(no=no, draw=i // 400 + 1, setting=i % 400, index=i, rank=place(v), rank_own=place(t), rank_similar=place(su), calibration=Z.record(r), years={k: round(w, 1) for k, w in y.items()}, years_with_profit=f"{sum(w > 0 for w in y.values())} of {len(y)}", most_shared_with=dict(place=-near[1], share=round(near[0], 2)) if no > 1 else None, settings={k: Z.P[i][k] for k in Z.KEYS}, inputs=x))
        out["markets"][sym] = dict(typical_atr_percent=round(100 * float(z["atr"]), 4), settings_with_enough_trades=int(ok.sum()), picks=L); print(NAME[sym], [(a["no"], a["rank"], a["calibration"]["pf"], a["most_shared_with"]) for a in L]); print("  ", before[sym]["together"], before[sym]["different_trades"])
    save("picks.json", out); save("before.json", before); open(os.path.join(OUT, "limits.txt"), "w").write("\n".join(T) + "\n"); print("\n".join(T))


def ticks(sym):
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=HERE, check=True, env=dict(os.environ)); run("best10.py", "check", sym); run("best10_ticks.py", sym, f"until={UNTIL}")
    if sym == "BTCUSD": run("best10_ticks.py", sym, "10", "weekdays", f"until={UNTIL}")
    for f in sorted(os.listdir(OUT)):                                           # the programs of the ten call all presets of a market "five"
        if f.endswith(".json") and sym in f and f.split("_")[0] in ("check", "ticks", "second"): d = load("best30", f); save(f, {("fifteen" if k == "five" else k): v for k, v in d.items()})


def tests(sym, folder=None):
    import best_of as B
    B.OUT = OUT; B.minutes(sym, folder)


def account():
    import account_best10 as A
    P = load("best30", "picks.json")["markets"]; old = load("best_of", "points.json")["markets"]; rows = []; have = lambda f: os.path.exists(os.path.join(OUT, f))
    def run(want, risk=0.5):
        M = {s: A.Market(s, f"_until_{UNTIL}") for s in want}
        for s, nos in want.items(): M[s].sig = M[s].sig[M[s].sig.no.isin(nos)]
        h, T = A.account(M, risk, last=f"{UNTIL} 02:00")[:2]; return dict(end=h["end"], result_percent=h["result_percent"], trades=h["trades"], won_percent=h["won_percent"], pf=h["pf"], drop_percent=h["biggest_drop"]["percent"], drop_from=h["biggest_drop"]["top"][:10], drop_to=h["biggest_drop"]["low"][:10], worst_day_percent=h["worst_day_percent"], most_open=h["most_open"], skipped=len(h["skipped"])), T
    for s in NAME:
        T = pd.read_csv(f"{OUT}/ticks_2026_{s}_until_{UNTIL}.csv", parse_dates=["entry", "exit"]); E = load("best30", f"minutes_{s}.json")["picks"] if have(f"minutes_{s}.json") else [None] * PLACES; ten = set(zip(T.entry[T.preset <= 5].dt.floor("h"), T.side[T.preset <= 5]))
        for a, e in zip(P[s]["picks"], E):
            g = T[T.preset == a["no"]]; r = g.result_R.values; h = run({s: [a["no"]]})[0]; rec = Z.record(r); up, of = map(int, a["years_with_profit"].split(" of ")); points = None
            if e:                                                               # the seven tests of WHICH_BEST.md, section 1
                assert e["no"] == a["no"]; w = [rec["pf"] >= 1.3, e["second_source"]["pf"] >= 1.3, e["twice_the_costs_one_minute_late"]["pf"] >= 1.3, r.sum() - r.max() > 0, e["neighbours"]["with_profit"] >= 2 / 3 * e["neighbours"]["changed"], up >= 2 / 3 * of] + ([e["no_weekend_prices"]["sum"] > 0] if s == "BTCUSD" else []); points = f"{sum(map(bool, w))} of {len(w)}"
            if a["no"] <= 5: o = next(v for v in old[s]["presets"] if v["no"] == a["no"]); assert abs(o["alone"]["end"] - h["end"]) < 0.011 and o["alone"]["trades"] == h["trades"] and (not e or f"{o['points']} of {o['of']}" == points), ("the ten must come out as published", s, a["no"], o["alone"], h, points)
            rows.append(dict(market=NAME[s], no=a["no"], place_in_ranking=a["rank"], trades=h["trades"], won_percent=h["won_percent"], result_R=round(float(r.sum()), 2), profit_factor=rec["pf"], profit_usd=round(h["end"] - 10000, 2), largest_drop_percent=h["drop_percent"], tests_passed=points, without_best_trade_R=round(float(r.sum() - r.max()), 2), same_signal_as_the_ten=int(sum((u, v) in ten for u, v in zip(g.entry.dt.floor("h"), g.side))), before_2026_trades=a["calibration"]["trades"], before_2026_pf=a["calibration"]["pf"], years_before_with_profit=a["years_with_profit"]))
    f = pd.DataFrame(rows); f.to_csv(f"{OUT}/BEST30.csv", index=False); full = {s: list(range(1, PLACES + 1)) for s in NAME}; R = {}
    for name, want, risks in (("all_thirty", full, (0.5, 0.25, 0.17)), ("the_ten", {s: [1, 2, 3, 4, 5] for s in NAME}, (0.5,)), ("the_twenty_new", {s: list(range(6, PLACES + 1)) for s in NAME}, (0.5, 0.25))): R[name] = {f"{q:g}%": run(want, q)[0] for q in risks}
    save("account.json", R); print(f.to_string()); print(json.dumps(R, indent=1))


if __name__ == "__main__": dict(pick=pick, ticks=ticks, tests=tests, account=account)[sys.argv[1]](*sys.argv[2:])
