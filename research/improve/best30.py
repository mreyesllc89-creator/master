"""The best 30 (BEST30.md): the list of BEST10.md with fifteen places per market instead of five. Places 1 to 5 are the ten presets of BEST10.md, places 6 to 15 are new.
usage: best30.py pick          from the years before 2026 only: the thirty -> picks.json; what places 6 to 15 made in earlier years, and seven limits for shared trades -> before.json, limits.txt
       best30.py ticks SYM     the fifteen of a market in 2026: one-minute prices next to all 1,600 settings, then the finest prices (best10.py check, best10_ticks.py SYM until=2026-12-27; Bitcoin also without weekend prices)
       best30.py tests SYM [F] the tests of WHICH_BEST.md on one-minute prices (best_of.py minutes; F as there, Bitcoin only)
       best30.py yardstick SYM [F] how many of all settings with enough trades pass the same tests on one-minute prices -> yardstick_SYM.json
       best30.py account       every one alone and all together on $10,000, the points -> account.json, BEST30.csv
       best30.py facts         the groups of section 4, and ten against thirty settings in 2020 to 2025 -> facts.json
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


def yardstick(sym, folder=None):
    """the tests of WHICH_BEST.md for every setting that could have been picked: how much does it say to pass them all? One-minute prices, so on gold tests 1 and 2 are the same"""
    import core as K
    Z.setup(); mk = Z.Hour(sym); ref = Z.SYM[sym]["ref"]; at = mk.atr_share(); go = lambda m: int(np.searchsorted(m.t, np.datetime64(Z.CUT))); run = lambda m, p, d: m.trades(p, d, go(m))[2][:, 3]; good = lambda r: len(r) > 0 and Z.record(r)["pf"] >= 1.3
    late = Z.Hour(sym); late.bps *= 2; late.er = np.where((late.er >= 0) & (late.er + 1 < len(late.t)), late.er + 1, -1); second = week = None
    if sym == "BTCUSD": o = Z.minutes(sym); f = K.coin("BTCUSDT", "1m", folder); f = f[f.index <= o.index[-1]]; second = Z.Hour(sym, bars=pd.concat([o[o.index < f.index[0]], f])); week = Z.Hour(sym, bars=o[o.index.dayofweek < 5])
    z = Z.load(sym, "pre"); ok = Z.scores(z, 2026, False)[0][Z.RULE][1]; yr = year_of(z["entry"]); n = [0] * 8; names = ["settings with enough trades", "test 1 (PF 1.3 or more)", "and test 4 (a profit without the best trade)", "and test 3 (twice the costs, one minute late)", "and test 2 (second price source)", "and test 7 (no weekend prices, Bitcoin only)", "and test 6 (years before)", "and test 5 (one input changed): all tests"]
    for i in np.flatnonzero(ok):
        p = Z.P[i]; d = Z.points(p, at, ref); r = run(mk, p, d); steps = [lambda: good(r), lambda: r.sum() - r.max() > 0, lambda: good(run(late, p, d)), lambda: second is None or good(run(second, p, d)), lambda: week is None or run(week, p, d).sum() > 0]
        def before(): q = z["n"] == i; s = np.array([z["r"][q][yr[q] == y].sum() for y in np.unique(yr[q])]); return (s > 0).sum() >= 2 / 3 * len(s)
        def near():
            base = mk.trades(p, d, go(mk))[2]; s = []
            for k in Z.KEYS:
                for v in K.GRID[k]:
                    if v == p[k]: continue
                    q = dict(p, **{k: v}); t = mk.trades(q, Z.points(q, at, ref), go(mk))[2]
                    if len(t) == len(base) and (t[:, 1:3] == base[:, 1:3]).all() and np.abs(t[:, 3] - base[:, 3]).max() < 1e-9: continue
                    s.append(round(float(t[:, 3].sum()), 2) if len(t) else 0.0)
            return (np.array(s) > 0).sum() >= 2 / 3 * len(s)
        n[0] += 1
        for k, f in enumerate([*steps, before, near], 1):
            if not f(): break
            n[k] += 1
    save(f"yardstick_{sym}.json", dict(zip(names, n))); print(NAME[sym], dict(zip(names, n)), flush=True)


def account():
    import account_best10 as A
    P = load("best30", "picks.json")["markets"]; old = load("best_of", "points.json")["markets"]; rows = []; have = lambda f: os.path.exists(os.path.join(OUT, f))
    def run(want, risk=0.5, most=None):
        M = {s: A.Market(s, f"_until_{UNTIL}") for s in want}
        for s, nos in want.items(): M[s].sig = M[s].sig[M[s].sig.no.isin(nos)]
        h, T, _, _, fall = A.account(M, risk, last=f"{UNTIL} 02:00", most_at_once=most); return dict(end=h["end"], result_percent=h["result_percent"], trades=h["trades"], won_percent=h["won_percent"], pf=h["pf"], drop_percent=h["biggest_drop"]["percent"], drop_from=h["biggest_drop"]["top"][:10], drop_to=h["biggest_drop"]["low"][:10], worst_day_percent=h["worst_day_percent"], most_open=h["most_open"], skipped=len(h["skipped"])), T, round(float(fall.max()), 4)
    old_r = {(s, a["index"]): (lambda z: z["r"][z["n"] == a["index"]])(z) for s in NAME for z in [Z.load(s, "pre")] for a in P[s]["picks"]}
    for s in NAME:
        T = pd.read_csv(f"{OUT}/ticks_2026_{s}_until_{UNTIL}.csv", parse_dates=["entry", "exit"]); E = load("best30", f"minutes_{s}.json")["picks"] if have(f"minutes_{s}.json") else [None] * PLACES; ten = set(zip(T.entry[T.preset <= 5].dt.floor("h"), T.side[T.preset <= 5]))
        for a, e in zip(P[s]["picks"], E):
            g = T[T.preset == a["no"]]; r = g.result_R.values; h, _, drop = run({s: [a["no"]]}); rec = Z.record(r); up, of = map(int, a["years_with_profit"].split(" of ")); points = None
            if e:                                                               # the seven tests of WHICH_BEST.md, section 1
                assert e["no"] == a["no"]; w = [rec["pf"] >= 1.3, e["second_source"]["pf"] >= 1.3, e["twice_the_costs_one_minute_late"]["pf"] >= 1.3, r.sum() - r.max() > 0, e["neighbours"]["with_profit"] >= 2 / 3 * e["neighbours"]["changed"], up >= 2 / 3 * of] + ([e["no_weekend_prices"]["sum"] > 0] if s == "BTCUSD" else []); points = f"{sum(map(bool, w))} of {len(w)}"
            if a["no"] <= 5: o = next(v for v in old[s]["presets"] if v["no"] == a["no"]); assert abs(o["alone"]["end"] - h["end"]) < 0.011 and o["alone"]["trades"] == h["trades"] and (not e or f"{o['points']} of {o['of']}" == points), ("the ten must come out as published", s, a["no"], o["alone"], h, points)
            rows.append(dict(market=NAME[s], no=a["no"], place_in_ranking=a["rank"], trades=h["trades"], won_percent=h["won_percent"], result_R=round(float(r.sum()), 4), profit_factor=round(float(np.maximum(r, 0).sum() / np.maximum(-r, 0).sum()), 4), profit_usd=round(h["end"] - 10000, 2), largest_drop_percent=drop, tests_passed=points, without_best_trade_R=round(float(r.sum() - r.max()), 2), same_signal_as_the_ten=int(sum((u, v) in ten for u, v in zip(g.entry.dt.floor("h"), g.side))), before_2026_trades=a["calibration"]["trades"], before_2026_pf=round(float(np.maximum(old_r[s, a["index"]], 0).sum() / np.maximum(-old_r[s, a["index"]], 0).sum()), 4), years_before_with_profit=a["years_with_profit"]))
    f = pd.DataFrame(rows); f.to_csv(f"{OUT}/BEST30.csv", index=False); full = {s: list(range(1, PLACES + 1)) for s in NAME}; R = {}
    for name, want, risks in (("all_thirty", full, (0.5, 0.25, 0.17)), ("the_ten", {s: [1, 2, 3, 4, 5] for s in NAME}, (0.5,)), ("the_twenty_new", {s: list(range(6, PLACES + 1)) for s in NAME}, (0.5, 0.25))): R[name] = {f"{q:g}%": run(want, q)[0] for q in risks}
    R["all_thirty_with_at_most_ten_trades_at_once"] = {f"{q:g}%": run(full, q, 10)[0] for q in (0.5,)}; R["the_ten_with_at_most_ten_trades_at_once"] = {"0.5%": run({s: [1, 2, 3, 4, 5] for s in NAME}, 0.5, 10)[0]}; save("account.json", R); print("\n".join(f"| {a.market} {a.no} | {a.place_in_ranking} | {a.trades} | {a.result_R:+.1f}R | {a.profit_factor:.2f} | {'-' if a.profit_usd < 0 else '+'}${abs(a.profit_usd):,.0f} | {a.largest_drop_percent:.1f}% | {a.tests_passed} | {a.same_signal_as_the_ten if a.no > 5 else ''} | {a.before_2026_pf:.2f} |" for a in f.itertuples())); print(f.to_string()); print(json.dumps(R, indent=1))


def facts():
    import account_best10 as A
    Z.setup(); out = {}; num = lambda r: {k: v for k, v in Z.record(np.asarray(r, float)).items()}; aug = lambda g: (g.entry.dt.date.astype(str) == "2026-08-19") & (g.side == "buy")
    for s in NAME:
        T = pd.read_csv(f"{OUT}/ticks_2026_{s}_until_{UNTIL}.csv", parse_dates=["entry", "exit"]); key = list(zip(T.entry.dt.floor("h"), T.side)); T["key"] = key; ten = set(T.key[T.preset <= 5]); d = out[s] = dict(average_of_all_1600_one_minute={k: v for k, v in load("best30", f"check_{s}.json")["pool"].items()})
        for n, g in (("1 to 5", T[T.preset <= 5]), ("6 to 15", T[T.preset > 5]), ("1 to 15", T)):
            r = g.result_R; end = g.entry.dt.dayofweek >= 5; jan = (g.entry >= "2026-01-18") & (g.entry < "2026-01-20") & (g.side == "buy")
            d[n] = dict(num(r), different_trades=int(g.key.nunique()), with_profit=f"{int((g.groupby('preset').result_R.sum() > 0).sum())} of {g.preset.nunique()}", open_at_end=int((g.ended == "still open").sum()), months={int(m): round(float(v), 1) for m, v in r.groupby(g.entry.dt.month).sum().items()}, **(dict(opened_on_weekends=num(r[end]), opened_on_weekdays=num(r[~end]), buys_of_19_August=dict(trades=int(aug(g).sum()), sum=round(float(r[aug(g)].sum()), 2)), all_others=num(r[~aug(g)]), other_weekdays=num(r[~end & ~aug(g)])) if s == "BTCUSD" else dict(buys_of_19_January=dict(trades=int(jan.sum()), sum=round(float(r[jan].sum()), 2)), all_others=num(r[~jan]))))
        g = T[T.preset > 5]; same = g.key.isin(ten); d["6 to 15, same signal as one of the first five"] = num(g.result_R[same]); d["6 to 15, own signals"] = dict(num(g.result_R[~same]), different_trades=int(g.key[~same].nunique()))
        o, f = g[~same], T[T.preset <= 5]; d["6 to 15, own signals, how many were open beside a trade of the first five in the same direction"] = int(sum(((f.side == a.side) & (f.entry < a.exit) & (f.exit > a.entry)).any() for a in o.itertuples()))       # only the number: winners stay open longer, so their results would favour this group
        apart = np.array([not ((f.side == a.side) & ((f.entry <= a.entry) & (f.exit > a.entry) | ((f.entry - a.entry).abs() <= pd.Timedelta(hours=3)))).any() for a in o.itertuples()]); d["6 to 15, own signals, begun while no such trade was open and none began within three hours"] = num(o.result_R[apart])
        w = Z.load(s, "2026")["A"]; rs = [w[w[:, 0] == n, 2] for n in range(1600)]; d["all_1600_one_minute, PF 1.3 and a profit without the best trade"] = int(sum(len(q) > 0 and np.maximum(q, 0).sum() >= 1.3 * np.maximum(-q, 0).sum() and q.sum() > q.max() for q in rs))
        if s == "BTCUSD": w = pd.read_csv(f"{OUT}/ticks_2026_{s}_weekdays_until_{UNTIL}.csv", parse_dates=["entry"]); d["no weekend prices, 1 to 5"], d["no weekend prices, 6 to 15"], d["no weekend prices, 6 to 15, without the buys of 19 August"] = num(w.result_R[w.preset <= 5]), num(w.result_R[w.preset > 5]), num(w.result_R[(w.preset > 5) & ~aug(w)])
        day, what = (aug(T), "without the buys of 19 August") if s == "BTCUSD" else ((T.entry >= "2026-01-18") & (T.entry < "2026-01-20") & (T.side == "buy"), "without the buys of 19 January"); left = {int(k): Z.record(g.result_R[~day[g.index]].values) for k, g in T.groupby("preset")}
        d["each_one_" + what.replace(" ", "_")] = {k: dict(sum=v["sum"], pf=v["pf"]) for k, v in left.items()}; d["with_profit_" + what.replace(" ", "_")] = [k for k, v in left.items() if v["sum"] > 0]; d["each_one_without_its_best_trade_pf"] = {int(k): Z.record(np.sort(g.result_R.values)[:-1])["pf"] for k, g in T.groupby("preset")}; d["still_open_on_26_December"] = dict(trades=int((T.ended == "still open").sum()), presets=[int(k) for k in T.preset[T.ended == "still open"]], sum=round(float(T.result_R[T.ended == "still open"].sum()), 2))
        c = pd.read_csv(f"{OUT}/BEST30.csv"); c = c[c.market == NAME[s]]; d["average_profit_alone_usd"] = {"1 to 5": round(float(c.profit_usd[c.no <= 5].mean()), 2), "6 to 15": round(float(c.profit_usd[c.no > 5].mean()), 2)}
    E, X, R, Y, N = [], [], [], [], []                                          # 2020 to 2025: the settings picked at the start of each year, traded in that year (closed trades on one account, as account_best10.py years_before)
    for s in NAME:
        z = Z.load(s, "pre"); yr = year_of(z["entry"])
        for y in range(2020, 2026):
            v, ok = Z.scores(z, y, False)[0][Z.RULE]; G = Z.getter(z, Z.mins(y)); p = go_on(v, ok, G, Z.first(v, ok, G)); k = (yr == y) & np.isin(z["n"], p); E.append(z["entry"][k]); X.append(z["exit"][k]); R.append(z["r"][k]); Y.append(yr[k]); N.append(np.array([p.index(n) for n in z["n"][k]]))
        q = len(E) - 6; a, b, c = (np.concatenate(v[q:]) for v in (R, Y, N)); end = pd.DatetimeIndex(np.concatenate(E[q:]).astype("datetime64[m]").astype("datetime64[ns]")).dayofweek.values >= 5
        out[s]["picked_before_each_year_1_to_15_sums"] = {int(y): round(float(a[b == y].sum()), 1) for y in range(2020, 2026)}
        if s == "BTCUSD": out[s]["picked_before_each_year_1_to_15"] = dict(opened_on_weekends=num(a[end]), opened_on_weekdays=num(a[~end]))
        out[s]["picked_before_each_year"] = {w: {g: num(a[k & v]) for g, v in (("1 to 5", c < 5), ("6 to 15", c >= 5), ("1 to 15", c >= 0))} for w, k in (("2020", b == 2020), ("2021 to 2025", b > 2020))}; out[s]["average_of_all_1600_2020_to_2025"] = num(z["r"][(yr >= 2020) & (yr < 2026)])
    E, X, R, Y, N = map(np.concatenate, (E, X, R, Y, N)); run = lambda k, risk: A.compounded(E[k], X[k], R[k], risk); five = N < 5; all_ = N >= 0
    B = dict(ten_at_half_a_percent=run(five, 0.5), thirty_at_a_sixth_of_a_percent=run(all_, 0.5 / 3), thirty_at_half_a_percent=run(all_, 0.5)); old = load("best10", "account", "results.json")["picked_before_each_year"]["0.5"]["all_2020_to_2025"]; assert B["ten_at_half_a_percent"] == old, (B["ten_at_half_a_percent"], old)
    for y0, name in ((2021, "2021_to_2025"),): B[name] = dict(ten_at_half_a_percent=run(five & (Y >= y0), 0.5), thirty_at_a_sixth_of_a_percent=run(Y >= y0, 0.5 / 3))
    busy = lambda k: int(np.max([((E[k] <= e) & (X[k] > e)).sum() for e in np.unique(E[k])])); B["most_trades_open_at_once"] = dict(ten=busy(five), thirty=busy(all_))
    B["years"] = {y: dict(ten_at_half_a_percent=run(five & (Y == y), 0.5)["result_percent"], thirty_at_a_sixth_of_a_percent=run(Y == y, 0.5 / 3)["result_percent"]) for y in range(2020, 2026)}; out["picked_before_each_year_2020_to_2025"] = B; save("facts.json", out); print(json.dumps(out, indent=1))


if __name__ == "__main__": dict(pick=pick, ticks=ticks, tests=tests, yardstick=yardstick, account=account, facts=facts)[sys.argv[1]](*sys.argv[2:])
