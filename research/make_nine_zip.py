#!/usr/bin/env python3
"""
The nine combinations of the 2026 results page that were forward-tested (fwd_test_9.py, 14 Nov - 15 Dec 2026) as presets
for XAUUSD_Loma_TrendPullback.mq5 v1.35, with a guide and the zip.

The settings of every preset are the setup the forward test replayed: the pick of research/results/recal/
<sym>_successful_trailing.json through make_v135_presets.ea_inputs, asserted equal to
  - the replay's own setups (<replay dir>/<sym>_picks.json, the settings tick_replay.py ran),
  - the Loma_T15 preset of the same setup (BTC and gold zips) and, where there is one, the Loma_BT preset (best-trailing
    zip): every input but MagicNumber and TradeComment.
The figures in the headers and the CSV files are the forward test's, per setup, from the replay's trade files, with the
cost scenarios of fwd_test_9.py; the per-combination sums are asserted against research/results/tick/forward2026/combos.csv.
The earlier-data figures (2023 and 2024 for BTC, 15 Jul - 31 Dec 2024 for gold) are the tick replay's at the base costs,
per combination, from research/results/tick/tick_cells.csv (as on the 2026 results page and in the best-trailing guide),
their trade counts asserted equal to the study's one-minute backtest (successful_trailing.json "earlier").

Usage (repository root):
  python3 research/make_nine_zip.py <btc10_dir> <btc20_dir> <btc30_dir> <gold_dir>      (the directories of fwd_test_9.py)
  -> presets/nine2026/{btc,gold}/*.set, presets/nine2026/NINE_PRESETS.csv, presets/nine2026/NINE_COMBINATIONS.csv,
     packages/loma_nine2026/START_HERE.md, dist/Loma_Nine2026_v1_35.zip
"""
import json, os, shutil, sys, textwrap, zipfile
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
import make_v135_presets as MP                       # ea_inputs, write_set, defaults, plain, TRAIL_MODE, TRAIL_NAME, SESS_NAME, SIDE
import make_best_trailing as BT                      # describe, is_tie, never_trails, f2, to_csv, PERIOD_TEXT
import fwd_test_9 as F                               # load, with_swap, stats, NINE, NAME, SWAP_BTC, SWAP_GOLD

OUT_SETS = os.path.join(ROOT, "presets", "nine2026")
GUIDE = os.path.join(ROOT, "packages", "loma_nine2026", "START_HERE.md")
DIST = os.path.join(ROOT, "dist")
FWD = os.path.join(ROOT, "research", "results", "tick", "forward2026")
MAGIC0 = 26121700                                    # 26121701 - 26121732, free in the repository's presets (asserted)
TAG = {"BTCUSD": "BTC", "XAUUSD": "Gold"}
FOLDER = {"BTCUSD": "btc", "XAUUSD": "gold"}
SESS = {"all": "all day", "london_07-12": "07:00-12:00", "ldn_ny_07-20": "07:00-20:00", "ny_12-20": "12:00-20:00", "ny_12-1630": "12:00-16:30"}
EARLY_PERIODS = {"BTCUSD": ["2024", "2023"], "XAUUSD": ["earlier"]}             # tick_cells.csv periods; labels BT.PERIOD_TEXT
JSON_EARLY = {"2024": "y2024", "2023": "y2023", "earlier": "y2024H2"}            # the same periods in successful_trailing.json
WIDE = {"BTCUSD": "BTC at a 30 USD spread", "XAUUSD": "gold at Dukascopy's own spreads"}
LEVEL_KINDS = ("candles", "ema", "sma", "psar", "bollinger", "htfcandle", "pivots", "hump")


def fmt_r(x):
    return f"{x:+.1f}R"


def pf_txt(s):
    return "no trades" if s["trades"] == 0 else BT.f2(s["pf"])


def rule(p):
    """The trailing rule in words (make_best_trailing.describe), with the EA's ATR and the buffer of a level stop."""
    k, a, b, tf = p["trail_kind"], p["trail_start"], p["trail_dist"], p["tf"]
    if k == "atr":
        return (f"{b:g} x ATR(14) of {tf} at entry (Wilder's ATR of the {tf} signal bar, not MT5's ATR indicator) behind the best "
                f"price once the profit reaches {a:g} x that ATR, stop moved once per closed minute")
    txt = BT.describe(p)
    if k == "psar":                                  # the EA has no level while the SAR is on the other side (TrailLevel)
        assert f"of {tf}, " in txt, txt
        txt = txt.replace(f"of {tf}, ", f"of {tf} while the SAR is on the trade's side, ", 1)
    if k in LEVEL_KINDS:
        txt += f"; the stop sits SL_Buffer_Points ({p['buf']:g} USD) beyond the level, plus the spread on a sell"
    return txt


def wrap(lines, width=240):
    """Header lines of at most width characters (the presets MT5 has loaded had lines of up to 253)."""
    out = []
    for h in lines:
        out += textwrap.wrap(h, width, break_long_words=False, break_on_hyphens=False) or [""]
    return out


def late_entry(o):
    """True when a trade can open at or after EndOfDayTime (no session limit, or a session ending after it): the end-of-day
    close does not close it that day (TimeExitPositions closes only positions opened before today's EndOfDayTime)."""
    return o["CloseAtEndOfDay"] == "true" and (o["UseTradingHours"] != "true" or o["TradingHoursEnd"] > o["EndOfDayTime"])


def late_to_next_day(o):
    """For a late_entry preset: True when the next day's EndOfDayTime closes such a position at the latest (no maximum hold,
    or one of 1440 minutes or more); False when the maximum hold always comes first. An entry at or after EndOfDayTime is
    before midnight, and the maximum hold (minutes with prices) ends at most MaxHoldMinutes + 120 clock minutes later (gold's
    daily break is 60), so it comes first when that is at most the next day's EndOfDayTime in minutes after midnight."""
    mh = int(o["MaxHoldMinutes"])
    hh, mm = map(int, o["EndOfDayTime"].split(":"))
    if mh == 0 or mh >= 1440:
        return True
    assert mh + 120 <= hh * 60 + mm, (mh, o["EndOfDayTime"])   # else it would depend on the entry time: not worded
    return False


def exits(o, target):
    """The exits of a preset in words, from its inputs and the EA's rules (R10: the maximum hold counts M1 bars with prices)."""
    mh, e = int(o["MaxHoldMinutes"]), o["EndOfDayTime"]
    parts = [f"the stop, the {target} target, the trailing",
             f"a maximum hold of {mh} minutes (counted in one-minute bars with prices)" if mh > 0 else "no maximum hold",
             (f"a close at {e} server time" + ("" if not late_entry(o) else
                                                 f" (a position opened at or after {e} closes at the next day's {e} at the latest)"
                                                 if late_to_next_day(o) else
                                                 f" (a position opened at or after {e} is not closed by that day's close: its {mh}-minute maximum "
                                                 f"hold closes it at the latest)"))
             if o["CloseAtEndOfDay"] == "true" else "no end-of-day close"]
    if o.get("CloseBeforeWeekend") == "true":
        parts.append(f"a Friday close at {o['WeekendCloseTime']} server time")
    return ", ".join(parts)


def clock_inputs(o):
    """The inputs of a preset that depend on the server clock."""
    names = (["TradingHoursStart", "TradingHoursEnd"] if o["UseTradingHours"] == "true" else []) \
        + (["EndOfDayTime"] if o["CloseAtEndOfDay"] == "true" else []) + (["WeekendCloseTime"] if o.get("CloseBeforeWeekend") == "true" else [])
    d1h4 = o["UseHTFFilter"] == "true" and str(o["HTF_Timeframe"]) in (str(MP.TF["D1"]), str(MP.TF["H4"]))
    return names, d1h4


def setups():
    """The 32 setups of the nine, in the page's order: (row, sym, tf, kind, k, n, pick of successful_trailing.json, combination)."""
    src = {s: json.load(open(os.path.join(ROOT, "research", "results", "recal", f"{s.lower()}_successful_trailing.json"))) for s in TAG}
    out = []
    for row, (sym, tf, kind) in enumerate(F.NINE, 1):
        c = [c for c in src[sym]["combinations"] if c["timeframe"] == tf and c["trailing"] == kind]
        assert len(c) == 1, (sym, tf, kind)
        c = c[0]
        assert c["setups"] == len(c["picks"])
        for k, q in enumerate(c["picks"], 1):
            assert q["params"]["tf"] == tf and q["params"]["trail_kind"] == kind, (sym, tf, kind, k)
            out.append(dict(row=row, sym=sym, tf=tf, kind=kind, k=k, n=len(c["picks"]), pick=q, combo=c))
    return out


def earlier_tick(S):
    """Per combination: the tick replay's earlier-data figures at the base costs (model vt), trade counts = the JSON's."""
    tc = pd.read_csv(os.path.join(ROOT, "research", "results", "tick", "tick_cells.csv"))
    out = {}
    for row, (sym, tf, kind) in enumerate(F.NINE, 1):
        c = next(s["combo"] for s in S if s["row"] == row)
        e = {}
        for per in EARLY_PERIODS[sym]:
            x = tc[(tc.symbol == sym) & (tc.tf == tf) & (tc.trailing == kind) & (tc.model == "vt") & (tc.period == per)]
            assert len(x) == 1, (sym, tf, kind, per)
            x = x.iloc[0]
            assert int(x.setups) == c["setups"] and int(x.tick_trades) == c["earlier"][JSON_EARLY[per]]["trades"], (sym, tf, kind, per)
            e[per] = dict(trades=int(x.tick_trades), pf=float(x.tick_pf), net_r=float(x.tick_net_r), one_minute_pf=float(x.one_minute_pf))
        assert set(JSON_EARLY[p] for p in e) == set(c["earlier"]), (sym, tf, kind)
        out[row] = e
    return out


def early_txt(e):
    return "; ".join(f"{BT.PERIOD_TEXT[per]}: PF {v['pf']:.2f} ({v['trades']} trades)" for per, v in e.items())


def check_replay_setups(S, rdirs):
    """The replay ran exactly these settings: every replay directory's picks equal successful_trailing.json's, key tf:kind:k."""
    for sym, dirs in rdirs.items():
        for d in dirs:
            pk = json.load(open(os.path.join(d, f"{sym.lower()}_picks.json")))
            assert pk["symbol"] == sym and pk["source"] == f"research/results/recal/{sym.lower()}_successful_trailing.json", (d, pk.get("source"))
            got = {q["key"]: q for c in pk["cells"] for q in c["picks"]}
            want = {f"{s['tf']}:{s['kind']}:{s['k']}": s for s in S if s["sym"] == sym}
            assert set(got) == set(want), (d, sorted(set(got) ^ set(want)))
            for key, s in want.items():
                assert got[key]["params"] == s["pick"]["params"], (d, key)
                assert got[key]["rank"] == s["k"], (d, key, got[key]["rank"])


def scenarios(b10, b20, b30, g):
    """fwd_test_9.main's cost scenarios (asserted against its combos.csv below); 'wide' = BTC spread30 / gold dukascopy."""
    return {"BTCUSD": {"base": b10[b10.model == "vt"], "realistic": F.with_swap(b20[b20.model == "vt"], F.SWAP_BTC, False),
                       "stressed": b20[b20.model == "vt_stress"], "wide": b30[b30.model == "vt"]},
            "XAUUSD": {"base": g[g.model == "vt"], "realistic": F.with_swap(g[g.model == "vt"], F.SWAP_GOLD, True),
                       "stressed": g[g.model == "vt_stress"], "wide": g[g.model == "duk_raw"]}}


def figures(scen, keys, period):
    return {sc: F.stats(t[t.key.isin(keys) & (t.period == period)].r.values) for sc, t in scen.items()}


def check_combos(scen, S):
    """Per combination and period, the sums of the setups equal fwd_test_9.py's combos.csv (written from the same files)."""
    cc = pd.read_csv(os.path.join(FWD, "combos.csv"))
    name = {"wide": {"BTCUSD": "spread30", "XAUUSD": "dukascopy"}}
    n = 0
    for row, (sym, tf, kind) in enumerate(F.NINE, 1):
        keys = [f"{tf}:{kind}:{s['k']}" for s in S if s["row"] == row]
        for per in ("unseen", "forward"):
            fig = figures(scen[sym], keys, per)
            for sc, v in fig.items():
                c = cc[(cc.symbol == sym) & (cc.tf == tf) & (cc.trailing == kind) & (cc.scenario == name.get(sc, {}).get(sym, sc)) & (cc.period == per)]
                assert len(c) == 1, (sym, tf, kind, sc, per)
                c = c.iloc[0]
                assert int(c.trades) == v["trades"] and int(c.setups) == len(keys), (sym, tf, kind, sc, per, c.trades, v["trades"])
                assert abs(c.net_r - v["net_r"]) < 6e-5, (sym, tf, kind, sc, per, c.net_r, v["net_r"])
                assert (np.isinf(c.pf) and np.isinf(v["pf"])) or abs(c.pf - v["pf"]) < 6e-5, (sym, tf, kind, sc, per, c.pf, v["pf"])
                n += 1
    return n


def max_open(t):
    """Most positions open at once (a position counts from its entry to its exit; an exit before an entry at the same time)."""
    ev = sorted([(a, 1) for a in t.entry_ms] + [(b, -1) for b in t.exit_ms], key=lambda x: (x[0], x[1]))
    cur = best = 0
    for _, d in ev:
        cur += d; best = max(best, cur)
    return best


def read_set(path):
    return dict(x.split("=", 1) for x in open(path, encoding="ascii").read().splitlines() if x and not x.startswith(";"))


def put(r, prefix, fig, scs):
    for sc in scs:
        r[f"{prefix}_{sc}_trades"] = fig[sc]["trades"]; r[f"{prefix}_{sc}_pf"] = fig[sc]["pf"]; r[f"{prefix}_{sc}_net_r"] = fig[sc]["net_r"]


def presets(S, scen, early):
    shutil.rmtree(OUT_SETS, ignore_errors=True)
    for f in FOLDER.values():
        os.makedirs(os.path.join(OUT_SETS, f))
    used = set()                                     # magic numbers of every other preset in the repository
    for dp, _, fs in os.walk(os.path.join(ROOT, "presets")):
        for fn in fs:
            if fn.endswith(".set"):
                v = read_set(os.path.join(dp, fn)).get("MagicNumber")
                if v:
                    used.add(int(v))
    rows, comments = [], set()
    for i, s in enumerate(S, 1):
        sym, tf, kind, k, n, row, q = s["sym"], s["tf"], s["kind"], s["k"], s["n"], s["row"], s["pick"]
        p = dict(q["params"]); btc = sym == "BTCUSD"
        key = f"{tf}:{kind}:{k}"
        keys_combo = [f"{tf}:{kind}:{x['k']}" for x in S if x["row"] == row]
        magic = MAGIC0 + i
        assert magic not in used, magic
        name = MP.TRAIL_NAME[kind]; mode = MP.TRAIL_MODE[kind]
        side = MP.SIDE[p["sides"]]; sess = MP.SESS_NAME[p["session"]]; filt = p["htf"] if p["htf"] != "none" else "NoFilter"
        stem = f"{TAG[sym]}_{tf}_{name}_{k}of{n}_{side}_{sess}_{filt}"
        fname = f"Loma_N9_{row}_{stem}"
        comment = f"LOMA_N{row}{tf}{name[:4]}{k}"
        assert comment not in comments and len(comment) <= 31, comment
        comments.add(comment)
        o = MP.ea_inputs(p, btc, magic, comment)
        rr = round(p["tp_rr"] - 0.05, 2) if BT.is_tie(p) else p["min_rr"]          # tick_replay.preset_rr: the replay's setting
        assert abs(o["MinRewardRisk"] - rr) < 1e-9 and o["TrailMode"] == mode, (key, o["MinRewardRisk"], rr)
        vo = {nm: str(o.get(nm, v)) for nm, v in MP.defaults()}
        same = {}
        for tag, folder, zipname in (("T15", "trailing15", f"Loma_{sym}_v1_35.zip"), ("BT", "best_trailing", "Loma_BestTrailing_v1_35.zip")):
            other = os.path.join(ROOT, "presets", folder, FOLDER[sym], f"Loma_{tag}_{stem}.set")
            if os.path.exists(other):
                vt = read_set(other)
                diff = [nm for nm in vo if nm not in ("MagicNumber", "TradeComment") and str(vt.get(nm)) != vo[nm]]
                assert not diff and set(vt) == set(vo), (fname, tag, diff)
                same[tag] = (os.path.basename(other)[:-4], zipname)
        assert "T15" in same, fname                   # every one of the 32 shipped before as a Loma_T15 preset
        un, fw = figures(scen[sym], [key], "unseen"), figures(scen[sym], [key], "forward")
        cu, cf = figures(scen[sym], keys_combo, "unseen"), figures(scen[sym], keys_combo, "forward")
        trend = "none" if p["htf"] == "none" else f"{p['htf']} EMA {p['htf_ema']}"
        target = f"{p['tp_rr']:g}R" if p["tp_mode"] == 1 else "previous hump"
        e = early[row]
        held = all(v["pf"] >= 1.3 for v in e.values())
        costs_real = ("20 USD spread and an assumed overnight charge of 20% a year" if btc else
                      "VT costs and an assumed overnight charge of 6% a year")
        costs_base = "10 USD spread" if btc else "VT costs, no overnight charge"
        label = f"{TAG[sym]} {tf} {F.NAME[kind]}"
        when = "no session limit" if p["session"] == "all" else f"session {sess} server time"
        cnt = lambda sc: f" on {fw[sc]['trades']} trades" if fw[sc]["trades"] != fw["realistic"]["trades"] else ""
        clk, d1h4 = clock_inputs(vo)
        head = [f"XAUUSD_Loma_TrendPullback v{MP.EA_VERSION} preset for {sym} only: " + ("DO NOT LOAD ON GOLD." if btc else "DO NOT LOAD ON BTC."),
                MP.plain(f"Forward-tested nine, row {row} of 9 ({label}): {name} trailing (TrailMode {mode}), setup {k} of {n}: {side.lower()}, "
                         f"{when}, trend filter {trend}, target {target}."),
                MP.plain(f"Trailing: {rule(p)}. If the price is already through the new stop, the EA closes at market. Needs EA v1.35 or "
                         f"later (TrailMode {mode}, TrailParam {int(p.get('trail_p', 0))})."
                         + (f" Its trailing starts at or beyond its {target} target, so the stop never moves before the target." if BT.never_trails(p) else "")),
                MP.plain(f"Exits: {exits(vo, target)}."),
                MP.plain(f"Same setup as {same['T15'][0]} in {same['T15'][1]}"
                         + (f" and {same['BT'][0]} in {same['BT'][1]}" if "BT" in same else "")
                         + " (only the magic number and the trade comment differ): run one copy of each setup, not two. The Loma_T15 header "
                           "gives the one-minute backtest's figures" + ("" if btc else " (at FTMO spreads without commission, the score and the "
                           "stressed figures aside, and in one line at a fixed 1.5-pip spread with commission)") + "; here every figure but the setup-pick line is the tick replay's."),
                MP.plain(f"Setup picked on 1 Jan 2025 - 15 May 2026 only (one-minute backtest at the study's costs: "
                         f"{'10 USD spread' if btc else 'FTMO spreads, no commission'}): {q['in_sample_trades']} trades, PF {q['in_sample_pf']:.2f}; "
                         f"score {q['in_sample_score']:.2f} = its lowest PF over the three in-sample blocks (2025 H1, 2025 H2, 2026 to 15 May), at "
                         f"these costs and at the study's stressed costs (see START_HERE.md)."),
                MP.plain(f"16 May - 13 Nov 2026, the months the nine combinations were picked out on (tick replay, {costs_base}): this setup "
                         f"{un['base']['trades']} trades, PF {pf_txt(un['base'])}, net {fmt_r(un['base']['net_r'])}; the {n} setups of row {row} "
                         f"together {cu['base']['trades']} trades, PF {pf_txt(cu['base'])}, net {fmt_r(cu['base']['net_r'])}."),
                MP.plain(f"FORWARD TEST 14 Nov - 15 Dec 2026, new data used for no choice (tick replay; realistic costs = {costs_real}): "
                         + (f"this setup {fw['realistic']['trades']} trades, PF {pf_txt(fw['realistic'])}, net {fmt_r(fw['realistic']['net_r'])} "
                            f"(at the {costs_base}: PF {pf_txt(fw['base'])}{cnt('base')}, net {fmt_r(fw['base']['net_r'])}; stressed PF "
                            f"{pf_txt(fw['stressed'])}{cnt('stressed')}; {WIDE[sym]} PF {pf_txt(fw['wide'])}{cnt('wide')})"
                            if fw["realistic"]["trades"] else "this setup took no trade")
                         + f". The {n} setups of row {row} together: {cf['realistic']['trades']} trades, PF {pf_txt(cf['realistic'])}, "
                           f"net {fmt_r(cf['realistic']['net_r'])} at realistic costs. One month: not proof."),
                MP.plain(f"EARLIER DATA (tick replay at the {costs_base}, used for no choice): the {n} setups together {early_txt(e)}. "
                         + ("They held (PF 1.3 or more in every earlier period)." if held else
                            "They did NOT hold (PF under 1.3): unproven, Strategy Tester and demo first.")),
                ("Data: Binance BTCUSDT one-second prices, broker server time. Points are 0.01 USD: 2000 points = 20 USD. "
                 "The spread and the overnight charge are assumptions: check BTCUSD in MT5's symbol specification." if btc else
                 "Data: Dukascopy XAUUSD ticks, broker server time. The tick-replay figures above include 0.60 USD commission per ounce (the "
                 "setup-pick figures do not): set CommissionPerLot to your round-trip commission per lot."),
                "Times are BROKER SERVER TIME, New York + 7 h (GMT+2 in the US winter, GMT+3 in the US summer), the clock of VT Markets. "
                + (f"On another clock shift {' and '.join([', '.join(clk[:-1]), clk[-1]] if len(clk) > 1 else clk)} by the difference" if clk else
                   "This preset has no time setting to shift")
                + (f"; its {p['htf']} trend filter also depends on the clock and cannot be shifted" if d1h4 else "")
                + " (see START_HERE.md).",
                "UseNewsFilter is on: on demo or live the EA skips entries within 30 minutes of high-impact USD news, which the tests did not do "
                "(no effect in the Strategy Tester). Set it to false to trade exactly what was tested.",
                "RiskPercent=0.5 as in the forward test's account simulation of all 32 presets together: read START_HERE.md before running them."]
        MP.write_set(os.path.join(OUT_SETS, FOLDER[sym], fname + ".set"), wrap(head), o)
        r = dict(file=fname, row=row, combination=label, symbol=sym, timeframe=tf, trailing=name, trail_mode=mode,
                 trail_param=int(p.get("trail_p", 0)), trailing_rule=rule(p), setup=f"{k} of {n}", direction=side.lower(),
                 session=SESS[p["session"]], trend_filter=trend, target=target, min_reward_risk=o["MinRewardRisk"], risk_percent=o["RiskPercent"],
                 max_hold_minutes=int(vo["MaxHoldMinutes"]) or "", end_of_day_close=vo["EndOfDayTime"] if vo["CloseAtEndOfDay"] == "true" else "",
                 friday_close=vo["WeekendCloseTime"] if vo["CloseBeforeWeekend"] == "true" else "",
                 magic=magic, trade_comment=comment, same_setup_as_t15=same["T15"][0], same_setup_as_bt=same.get("BT", ("",))[0],
                 setup_pick_score=q["in_sample_score"], setup_pick_trades=q["in_sample_trades"], setup_pick_pf=q["in_sample_pf"])
        put(r, "may_nov_2026", un, ("base", "realistic"))
        put(r, "forward", fw, ("realistic", "base", "stressed", "wide"))
        r["key"] = key
        rows.append(r)
    out = pd.DataFrame(rows)
    assert out.magic.is_unique and out.file.is_unique and len(out) == 32
    BT.to_csv(out, os.path.join(OUT_SETS, "NINE_PRESETS.csv"), ["row", "trail_mode", "trail_param", "magic"] + [c for c in out if c.endswith("_trades")])
    return out


def combinations(S, scen, early):
    rows = []
    for row, (sym, tf, kind) in enumerate(F.NINE, 1):
        keys = [f"{tf}:{kind}:{s['k']}" for s in S if s["row"] == row]
        un, fw = figures(scen[sym], keys, "unseen"), figures(scen[sym], keys, "forward")
        r = dict(row=row, combination=f"{TAG[sym]} {tf} {F.NAME[kind]}", symbol=sym, timeframe=tf, trailing=MP.TRAIL_NAME[kind],
                 presets=len(keys), files=f"Loma_N9_{row}_{TAG[sym]}_{tf}_{MP.TRAIL_NAME[kind]}_*.set", wide_spread=WIDE[sym])
        put(r, "may_nov_2026", un, ("base", "realistic"))
        put(r, "forward", fw, ("realistic", "base", "stressed", "wide"))
        for per in ("2024", "2023", "earlier"):
            v = early[row].get(per)
            col = {"2024": "earlier_2024", "2023": "earlier_2023_from_15_jan", "earlier": "earlier_15_jul_31_dec_2024"}[per]
            r[f"{col}_trades"] = v["trades"] if v else None; r[f"{col}_pf"] = v["pf"] if v else None
            r[f"{col}_net_r"] = v["net_r"] if v else None
        rows.append(r)
    out = pd.DataFrame(rows)
    BT.to_csv(out, os.path.join(OUT_SETS, "NINE_COMBINATIONS.csv"), ["row", "presets"] + [c for c in out if c.endswith("_trades")])
    return out


def guide(S, scen, sets, combos, early):
    sm = json.load(open(os.path.join(FWD, "summary.json")))
    tg = {(x["scenario"], x["period"]): x for x in sm["together"]}
    acc, mk, sd, wk, bt = sm["account"], sm["markets"], sm["sides"]["realistic"], sm["weekday_weekend_btc"], sm["forward_day_bootstrap"]
    allreal = pd.concat([scen[s]["realistic"] for s in scen])
    fwd_real = allreal[allreal.period == "forward"]
    since = allreal[allreal.period.isin(["unseen", "forward"])]
    mo_f, mo_s = max_open(fwd_real), max_open(since)
    mo_fb, mo_fg = max_open(fwd_real[fwd_real.symbol == "BTCUSD"]), max_open(fwd_real[fwd_real.symbol == "XAUUSD"])
    n_btc, n_gold = int((sets.symbol == "BTCUSD").sum()), int((sets.symbol == "XAUUSD").sum())
    won = combos[combos.forward_realistic_net_r > 0]
    lost = combos[combos.forward_realistic_net_r <= 0]
    # trades that paid an overnight charge (realistic scenario)
    nights_fb = int((fwd_real[fwd_real.symbol == "BTCUSD"].nights > 0).sum())
    nights_fg = int((fwd_real[fwd_real.symbol == "XAUUSD"].nights > 0).sum())
    n_fg = int((fwd_real.symbol == "XAUUSD").sum())
    # stop sizes (1R per unit) of the realistic trades
    btc_since = since[since.symbol == "BTCUSD"]
    gold_f, gold_s = fwd_real[fwd_real.symbol == "XAUUSD"], since[since.symbol == "XAUUSD"]
    btc_max_stop = float(btc_since.risk.max())
    dep = lambda rp: btc_max_stop * 0.01 / (rp / 100.0)                    # equity that fits 0.01 lot of the widest BTC stop
    g10_f, g10_s = int((gold_f.risk > 10).sum()), int((gold_s.risk > 10).sum())
    g50_s = int((gold_s.risk > 50).sum())
    # presets whose results depend on the server clock
    o = {r.file: read_set(os.path.join(OUT_SETS, FOLDER[r.symbol], r.file + ".set")) for r in sets.itertuples()}
    n_sess = sum(v["UseTradingHours"] == "true" for v in o.values())
    n_eod = sum(v["CloseAtEndOfDay"] == "true" for v in o.values())
    n_d1h4 = sum(v["UseHTFFilter"] == "true" and v["HTF_Timeframe"] in (str(MP.TF["D1"]), str(MP.TF["H4"])) for v in o.values())
    n_wkc = sum(v["CloseBeforeWeekend"] == "true" for v in o.values())
    n_late = sum(late_entry(v) for v in o.values())
    n_late_next = sum(late_entry(v) and late_to_next_day(v) for v in o.values())
    # the study's stress (hump_tf_recal.STRESS), as worded in the NINE_PRESETS.csv row
    src = open(os.path.join(ROOT, "research", "hump_tf_recal.py")).read()
    assert "dict(trail_worst=1, delay=1, slip=3.0, comm=2.0, max_spread=1e9) if SYM == \"BTCUSD\"" in src
    assert "dict(trail_worst=1, delay=1, slip=0.10, comm=0.07, max_spread=5.0))" in src
    assert n_late == sum(late_entry(v) and v["UseTradingHours"] != "true" for v in o.values())   # only presets without a session limit
    n_held = sum(all(v["pf"] >= 1.3 for v in early[row].values()) for row in early)
    btc_rows = [row for row, (sym, _, _) in enumerate(F.NINE, 1) if sym == "BTCUSD"]
    lost23 = sum(early[row]["2023"]["pf"] < 1.0 for row in btc_rows)
    lost24 = sum(early[row]["2024"]["pf"] < 1.0 for row in btc_rows)
    gold_row = next(row for row, (sym, _, _) in enumerate(F.NINE, 1) if sym == "XAUUSD")
    gold_e = early[gold_row]["earlier"]
    # the study's one-minute earlier figures (successful_trailing.json): similar or slightly higher on BTC, gold's at FTMO spreads
    # without commission, and the same verdict for every combination
    for s in S:
        if s["k"] == 1:
            for per, v in early[s["row"]].items():
                d = s["combo"]["earlier"][JSON_EARLY[per]]["pf"] - v["pf"]
                assert -0.01 <= d <= (0.07 if s["sym"] == "BTCUSD" else 0.15), (s["row"], per, d)
            assert all(x["pf"] >= 1.3 for x in s["combo"]["earlier"].values()) == all(v["pf"] >= 1.3 for v in early[s["row"]].values())
    gold_study_pf = next(s["combo"] for s in S if s["row"] == gold_row)["earlier"]["y2024H2"]["pf"]
    # gold's spread limit: the base-case entries missing at Dukascopy's own spreads (each had a Dukascopy spread over 0.60 at
    # its entry: checked on the tick files, 98 of 98 on 16 May - 13 Nov and 1 of 1 in the new month)
    gold_t = scen["XAUUSD"]
    gmiss = {per: int((~gold_t["base"][gold_t["base"].period == per].set_index(["key", "entry_ms"]).index.isin(
        gold_t["wide"][gold_t["wide"].period == per].set_index(["key", "entry_ms"]).index)).sum()) for per in ("unseen", "forward")}
    gold_keys = list(sets[sets.symbol == "XAUUSD"].key)
    gu, gfw = figures(gold_t, gold_keys, "unseen"), figures(gold_t, gold_keys, "forward")
    # the earlier VT tester run charged 6 USD per lot (1 ounce) on XAUUSD-ECNc instead of 0.60 (make_loma_report_data.py):
    # the gold row at VT's costs (base) with 5.40 USD more per ounce, in R of each trade's stop
    gb = gold_t["base"]
    g6 = {per: F.stats((x.r - 5.40 / x.risk).values) for per, x in ((per, gb[gb.key.isin(gold_keys) & (gb.period == per)])
                                                                    for per in ("forward", "unseen"))}
    g06 = {per: figures(gold_t, gold_keys, per)["base"] for per in ("forward", "unseen")}
    assert all(g6[per]["trades"] == g06[per]["trades"] and g6[per]["pf"] < g06[per]["pf"] for per in g6)
    assert 0.4 <= gmiss["unseen"] / gu["base"]["trades"] <= 0.6, gmiss                  # "about half"
    # all nine at the wide spreads (BTC 30 USD, gold Dukascopy's own)
    wall = pd.concat([scen[s]["wide"] for s in scen])
    W = F.stats(wall[wall.period == "forward"].r.values)
    # entries shared by several presets (same symbol, entry time and direction), realistic costs, new month
    ent = fwd_real.groupby(["symbol", "entry_ms", "side"]).r.agg(n="size", net="sum", wins=lambda x: int((x > 0).sum()))
    assert len(ent) == sm["forward_distinct_entries"], (len(ent), sm["forward_distinct_entries"])
    sh, one = ent[ent.n > 1], ent[ent.n == 1]
    sh_win, sh_lose = int((sh.wins == sh.n).sum()), int((sh.wins == 0).sum())
    # 100-ounce gold lots: 0.01 lot risks the stop in dollars plus the commission per ounce once CommissionPerLot is set
    gc = 0.60
    g10c_f, g10c_s = int((gold_f.risk > 10 - gc).sum()), int((gold_s.risk > 10 - gc).sum())
    g50_f, g50c_f, g50c_s = int((gold_f.risk > 50).sum()), int((gold_f.risk > 50 - gc).sum()), int((gold_s.risk > 50 - gc).sum())
    # at 1 ounce per lot 0.01 lot of gold risks under 1 USD: every trade skipped at 0.1% is a BTC trade
    assert (gold_s.risk.max() + gc) * 0.01 < 1.0
    # no preset uses TrailStep_Points (read only by TrailMode 0 and 4)
    assert not set(sets.trail_mode) & {0, 4}
    # 16 May - 13 Nov at the base costs against the 2026 results page (tick_cells.csv): BTC equal, gold within a rounded-up gap
    tc = pd.read_csv(os.path.join(ROOT, "research", "results", "tick", "tick_cells.csv"))
    page_gap = 0.0
    for row, (sym, tf, kind) in enumerate(F.NINE, 1):
        x = tc[(tc.symbol == sym) & (tc.tf == tf) & (tc.trailing == kind) & (tc.model == "vt") & (tc.period == "unseen")]
        assert len(x) == 1, (row, len(x))
        x, c = x.iloc[0], combos[combos.row == row].iloc[0]
        gap = abs(float(x.tick_net_r) - float(c.may_nov_2026_base_net_r))
        assert int(x.tick_trades) == int(c.may_nov_2026_base_trades) and gap < (1e-3 if sym == "BTCUSD" else 0.02), (row, gap)
        if sym == "XAUUSD":
            page_gap = max(page_gap, gap)
    page_gap = float(np.ceil(page_gap * 100) / 100)
    a = lambda k: acc[k]

    def pct(x):
        return f"{x:+.1f}%"

    def dd(x):
        return f"{x:.2f}%" if x < 1 else f"{x:.1f}%"

    def rpf(x):
        return "no losses" if np.isinf(x) else f"{x:.2f}"

    t = ["| Row | Combination | Presets | Trades | PF realistic | Net R realistic | PF base costs | PF stressed | PF wide spread | 16 May – 13 Nov (the months the nine were picked on): PF base costs (trades) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in combos.itertuples():
        t.append(f"| {r.row} | {r.combination} | {r.presets} | {r.forward_realistic_trades} | {rpf(r.forward_realistic_pf)} | "
                 f"{r.forward_realistic_net_r:+.1f} | {rpf(r.forward_base_pf)} | {rpf(r.forward_stressed_pf)} | {rpf(r.forward_wide_pf)} | "
                 f"{rpf(r.may_nov_2026_base_pf)} ({r.may_nov_2026_base_trades}) |")
    R, B, ST, U = tg[("realistic", "forward")], tg[("base", "forward")], tg[("stressed", "forward")], tg[("base", "unseen")]
    t.append(f"| | **All nine** | **{len(sets)}** | **{R['trades']}** | **{R['pf']:.2f}** | **{R['net_r']:+.1f}** | **{B['pf']:.2f}** | "
             f"**{ST['pf']:.2f}** | **{W['pf']:.2f}** | **{U['pf']:.2f} ({U['trades']})** |")
    other_n = [f"row {r.row} {nm}: {n} trades" for r in combos.itertuples()
               for nm, n in (("stressed", r.forward_stressed_trades), ("wide spread", r.forward_wide_trades)) if n != r.forward_realistic_trades]
    for nm, x in (("stressed", ST), ("wide spread", W)):
        if x["trades"] != R["trades"]:
            other_n.append(f"all nine {nm}: {x['trades']} trades")
    STU, RU = tg[("stressed", "unseen")], tg[("realistic", "unseen")]
    assert ST["pf"] > R["pf"] and STU["pf"] < RU["pf"] < U["pf"]                     # the wording of the Stressed bullet
    mid_f, mid_s, s01 = a("forward_0.5_mid"), a("since_16_may_0.5_mid"), a("since_16_may_0.1_broker")
    assert mid_s["leverage"] == {"BTCUSD": 20.0, "XAUUSD": 100.0} and mid_s["skipped_min_lot"] + mid_s["skipped_margin"] == 0
    assert mid_f["skipped_min_lot"] + mid_f["skipped_margin"] + mid_f["cut_for_margin"] == 0 and s01["skipped_margin"] == 0
    assert abs(mid_s["return_pct"] - acc["since_16_may_0.5_broker"]["return_pct"]) < 0.5                   # "almost the same as at 1:100"
    assert abs(mid_f["return_pct"] - acc["forward_0.5_broker"]["return_pct"]) < 0.5
    held_txt = "none held" if n_held == 0 else f"{n_held} of the nine held"
    wf = wk["spread20_forward"]                       # "the new month's BTC profit came from weekend entries"
    assert wf["weekend"]["net_r"] > 0.8 * (wf["weekend"]["net_r"] + wf["weekday"]["net_r"]) and abs(wf["weekday"]["net_r"]) < 1.0
    early_t = ["| Row | Combination | Earlier data (tick replay at the base costs) |", "|---|---|---|"]
    for row, (sym, tf, kind) in enumerate(F.NINE, 1):
        early_t.append(f"| {row} | {TAG[sym]} {tf} {F.NAME[kind]} | {early_txt(early[row])} |")
    acc_t = ["| Period | Risk per preset | End balance | Return | Biggest equity drop | Trades | Skipped |", "|---|---|---|---|---|---|---|"]
    for per, lab in (("forward", "14 Nov – 15 Dec 2026 (the new month)"), ("since_16_may", "16 May – 15 Dec 2026 (mostly the months the nine were picked on)")):
        for rp in (0.5, 0.1):
            x = a(f"{per}_{rp}_broker")
            acc_t.append(f"| {lab} | {rp}% | ${x['end_balance']:,.0f} | {pct(x['return_pct'])} | {dd(x['max_drawdown_equity_pct'])} | {x['trades']} | "
                         f"{x['skipped_min_lot'] + x['skipped_margin']} |")
    lo, los = a("forward_0.5_retail_eu_au"), a("since_16_may_0.5_retail_eu_au")
    hi_f, hi_s = a("forward_0.5_broker"), a("since_16_may_0.5_broker")
    f01 = a("forward_0.1_broker")
    assert lo["leverage"] == {"BTCUSD": 2.0, "XAUUSD": 20.0} and hi_f["leverage"] == {"BTCUSD": 100.0, "XAUUSD": 100.0}
    assert f01["skipped_margin"] == 0 and f01["skipped_min_lot"] > 0
    low_margin = min(lo["lowest_margin_level_pct"], los["lowest_margin_level_pct"])
    g = [f"# Loma EA v{MP.EA_VERSION}: the nine forward-tested combinations, start here", "",
         f"`XAUUSD_Loma_TrendPullback.mq5` v{MP.EA_VERSION} (the same file as in the other Loma zips) with {len(sets)} presets: every setup of the "
         "first nine combinations of the 2026 results page, from BTC M2 ATR at entry to BTC M2 Parabolic SAR, the combinations that were "
         f"forward-tested on 14 Nov – 15 Dec 2026. {n_btc} presets are for BTCUSD and {n_gold} for XAUUSD (gold). **The file names say BTC or Gold: "
         "do not load BTC presets on gold or gold presets on BTC.**", "",
         "> **One month of new data is not proof. Strategy Tester and demo first.**",
         "> - Two choices came before the test: each setup was picked on 1 Jan 2025 – 15 May 2026, and the nine combinations were picked out "
         "on their results in 16 May – 13 Nov 2026. The forward test is the month after, 14 Nov – 15 Dec 2026: new data that played no part "
         "in any choice, but only one month.",
         f"> - BTC fell {abs(mk['btc']['change_pct']):.0f}% in that month ({mk['btc']['start']:,.0f} to {mk['btc']['end']:,.0f} USD) and gold "
         f"{abs(mk['gold']['change_pct']):.1f}%. At realistic costs the {sd['all_sells']['trades']} sells made {sd['all_sells']['net_r']:+.1f}R "
         f"(PF {sd['all_sells']['pf']:.2f}) and the {sd['all_buys']['trades']} buys {sd['all_buys']['net_r']:+.1f}R (PF {sd['all_buys']['pf']:.2f}): "
         "a month that moves differently may not repeat this.",
         f"> - At a 20 USD spread the {wk['spread20_forward']['weekend']['trades']} BTC trades entered on weekends made "
         f"{wk['spread20_forward']['weekend']['net_r']:+.1f}R (PF {wk['spread20_forward']['weekend']['pf']:.2f}) and the "
         f"{wk['spread20_forward']['weekday']['trades']} on weekdays {wk['spread20_forward']['weekday']['net_r']:+.1f}R "
         f"(PF {wk['spread20_forward']['weekday']['pf']:.2f}). On 16 May – 13 Nov 2026 it was the other way round (weekdays "
         f"{wk['spread20_unseen']['weekday']['pf']:.2f}, weekends {wk['spread20_unseen']['weekend']['pf']:.2f}). The prices are Binance's; your "
         "broker's weekend BTC prices and spreads may differ.",
         f"> - At realistic costs, resampling the month's {bt['days']} days with trades gives a profit factor from {bt['pf_p05']:.2f} to "
         f"{bt['pf_p95']:.2f} (90% of resamples); without the three best days it is {bt['pf_without_best_3_days']:.2f}. Many presets enter at "
         f"the same moment: the {R['trades']} trades came from {len(ent)} distinct entries (same symbol, time and direction). In {len(sh)} of "
         f"them several presets entered together ({int(sh.n.sum())} trades): every one won in {sh_win}, every one lost in {sh_lose}, and the "
         f"results were mixed in {len(sh) - sh_win - sh_lose}. These shared entries made {sh.net.sum():+.1f}R; the {len(one)} entries of a "
         f"single preset made {one.net.sum():+.1f}R.",
         f"> - On the earlier data, which played no part in any choice, {'none' if n_held == 0 else n_held} of the nine held there (held = profit "
         f"factor 1.3 or more in every earlier period). On the tick replay "
         f"{f'all {lost23}' if lost23 == len(btc_rows) else f'{lost23} of the {len(btc_rows)}'} BTC combinations lost money in 2023 and "
         f"{lost24} in 2024, and the gold combination lost money from 15 Jul to 31 Dec 2024 (PF {gold_e['pf']:.2f}; table below).",
         "> - The BTC spread (20 USD) and the overnight charges (20% a year on BTC, 6% on gold) are assumptions: VT's own figures were not "
         "found. Check BTCUSD and XAUUSD in MT5's symbol specification (spread, swap, commission, contract size, minimum lot, stops level). "
         "The new month's BTC profit came from weekend entries (above), so also check that your broker quotes BTCUSD on Saturday and "
         "Sunday, with a spread no wider than the presets' $30 limit.",
         "> - The presets assume a broker server clock of New York + 7 h (VT Markets). On another clock see *Server time* below.",
         f"> - These {len(sets)} presets are the same setups as `Loma_T15` presets of the BTC and gold zips "
         f"({int((sets.same_setup_as_bt != '').sum())} of them also as `Loma_BT` presets of the best-trailing zip), with other magic numbers. "
         "Run one copy of each setup, or every trade is taken twice.",
         "> - The EA v1.35 has not been compiled or run in MetaTrader yet: its trailing systems were checked only in a simulated terminal. If the "
         "compiler reports anything, send the log.", "",
         "## The nine in the forward month", "",
         f"Tick replay of every setup with the EA's rules on new data, 14 Nov – 15 Dec 2026 (BTC: Binance one-second prices; gold: Dukascopy ticks). "
         f"Together at realistic costs: {R['trades']} trades, profit factor {R['pf']:.2f}, net {R['net_r']:+.1f}R (R = the amount risked on one "
         f"trade). {len(won)} of the 9 made money; {' and '.join(lost.combination)} did not.", "",
         *t, "",
         "- **Realistic:** BTC at a 20 USD spread with an assumed overnight charge of 20% a year on the position's value, both sides, every night "
         "held; gold at VT's costs (VT's 0.15 USD spread scaled by Dukascopy's own spread, 0.60 USD commission per ounce) with an assumed 6% a "
         f"year, three nights on Wednesdays. Few positions were open at a server midnight ({nights_fb} BTC trades and {nights_fg} of the {n_fg} gold "
         "trades in the new month), so the overnight-charge assumption barely changes these figures.",
         "- **Base costs:** BTC at a 10 USD spread, gold at VT's costs without overnight charges: the costs of the 2026 results page.",
         "- **Stressed:** BTC at a 20 USD spread, every entry one minute late, 3 USD worse fills and 2 USD commission per BTC; gold one minute late, "
         f"0.10 USD worse fills and 0.67 USD commission per ounce. In the new month the one-minute delay happened to help (all nine: stressed "
         f"PF {ST['pf']:.2f} against {R['pf']:.2f} realistic). On 16 May – 13 Nov 2026 the stressed PF was {STU['pf']:.2f}, against "
         f"{RU['pf']:.2f} realistic and {U['pf']:.2f} at the base costs.",
         "- **Wide spread:** BTC at a 30 USD spread; gold at Dukascopy's own spreads, where the gold presets' $0.60 spread limit skips more "
         "entries (see *Gold* below).",
         "- Each cost case has its own trades: a late entry or a wider spread can remove a trade or let in another"
         + (f" ({'; '.join(other_n)})" if other_n else "") + ". The counts are in `NINE_COMBINATIONS.csv`.",
         "- *no losses* = no losing trade in the month. Each preset's own figures are in its header and in `NINE_PRESETS.csv`.", "",
         "Earlier data, before the months the setups and the nine were picked on: tick replay at the base costs, as on the 2026 results page. "
         f"The study's one-minute backtest of the same trades gave similar or slightly higher figures (gold's study figure, PF "
         f"{gold_study_pf:.2f}, is at FTMO spreads without commission) and the same conclusion: {held_txt}.", "",
         *early_t, "",
         f"## One account running all {len(sets)}", "",
         f"A simulated $10,000 hedging account with every preset as its own EA, sized as the EA sizes trades (lots from the equity and "
         f"`RiskPercent`, cut to fit 95% of the free margin, skipped under 0.01 lot), at realistic costs, BTC and gold at leverage 1:100, 1 BTC "
         f"per lot (assumed) and 1 ounce of gold per lot (VT's XAUUSD-ECNc, as you reported it). Check the contract sizes, minimum lots and "
         f"leverage in MT5's symbol specification.", "",
         *acc_t, "",
         "- The 16 May – 15 Dec rows are mostly the months the nine were picked on: they are flattered by that choice and are not an estimate "
         "of future returns. Figures with skipped trades are approximate: a live preset could take a later signal instead.",
         f"- At leverage 1:2 on BTC and 1:20 on gold (the EU and Australian retail limits) the new month at 0.5% made {pct(lo['return_pct'])}: the "
         f"margin limit skipped {lo['skipped_min_lot'] + lo['skipped_margin']} trades and cut the size of {lo['cut_for_margin']} others. From 16 May "
         f"it made {pct(los['return_pct'])} instead of {pct(hi_s['return_pct'])} ({los['skipped_min_lot'] + los['skipped_margin']} skipped, "
         f"{los['cut_for_margin']} cut), and the margin level, measured at each entry, fell to {low_margin:.0f}%, where brokers usually call "
         "margin.",
         f"- At leverage 1:20 on BTC (gold at 1:100) the returns were almost the same as at 1:100 ({pct(mid_s['return_pct'])} from 16 May, "
         f"{pct(mid_f['return_pct'])} in the new month), but from 16 May the margin level, measured at "
         f"each entry, fell to {mid_s['lowest_margin_level_pct']:.0f}% ({mid_s['cut_for_margin']} trades cut to fit the margin). In the new "
         f"month its lowest was {mid_f['lowest_margin_level_pct']:.0f}%.",
         f"- At 0.1% risk, {f01['skipped_min_lot']} BTC trades were skipped in the new month ({s01['skipped_min_lot']} from 16 May). A trade is "
         f"skipped when 0.01 lot risks more than `RiskPercent` of the equity: at 0.1% of about $10,000 that is a stop wider than about $1,000 "
         f"per BTC. Since 16 May the widest BTC stop was ${btc_max_stop:,.0f} per BTC, so taking every BTC trade needs about "
         f"${dep(0.5):,.0f} of equity at 0.5% and ${dep(0.1):,.0f} at 0.1%.",
         f"- On a broker where a gold lot is 100 ounces (0.01 lot = 1 ounce), 0.01 lot risks the whole stop in dollars, plus the commission "
         f"once `CommissionPerLot` is set: gold stops were ${gold_f.risk.min():.2f} to ${gold_f.risk.max():.2f} per ounce in the new month "
         f"(median ${gold_f.risk.median():.2f}). At 0.1% of about $10,000 ($10) a trade is skipped when its stop is over ${10 - gc:.2f} with "
         f"${gc:.2f} commission per ounce (over $10 without): {g10c_f} ({g10_f}) of the {len(gold_f)} gold trades in the new month and "
         f"{g10c_s} ({g10_s}) of {len(gold_s)} from 16 May. At 0.5% ($50): "
         + (f"{'none' if g50c_f == 0 else g50c_f} in the new month and {g50c_s} from 16 May." if (g50c_f, g50c_s) == (g50_f, g50_s) else
            f"{g50c_f} ({g50_f}) in the new month and {g50c_s} ({g50_s}) from 16 May."),
         f"- The most positions open at once were {mo_f} in the new month (at most {mo_fb} on BTC and {mo_fg} on gold, not at the same "
         f"time) and {mo_s} from 16 May: with `RiskPercent=0.5` that is up to {mo_f * 0.5:.1f}% and {mo_s * 0.5:.1f}% of the account at risk at "
         f"once if every stop fills at its price. All {len(sets)} presets could hold {len(sets) * 0.5:.0f}% at once. At 1:100 the open positions "
         f"reached about {hi_f['peak_exposure_x_equity']:.0f} times the equity in value in the new month ({hi_s['peak_exposure_x_equity']:.0f} "
         "times from 16 May): a price gap through the stops costs more than the risk.", "",
         "## Test before trading live", "",
         "1. **Strategy Tester** (after the install steps at the end): \"Every tick based on real ticks\" on your broker's symbol, 14 Nov – "
         "15 Dec 2026, one preset at a time, with a deposit and currency like your account's; compare each run with its preset's header or "
         "`NINE_PRESETS.csv`. Your broker's prices and spreads are not Binance's or Dukascopy's: expect some other trades and figures. In the "
         "tester the Load dialog usually opens in `MQL5\\Profiles\\Tester`; browse to `MQL5\\Presets`.",
         f"   The tester may charge another commission than your account: the earlier VT Markets tester run charged $6 per lot on XAUUSD-ECNc, "
         f"ten times the $0.60 the account pays. At $6 per ounce the gold row would have made PF {g6['forward']['pf']:.2f} instead of "
         f"{g06['forward']['pf']:.2f} in the new month ({g6['unseen']['pf']:.2f} instead of {g06['unseen']['pf']:.2f} on 16 May – 13 Nov), at "
         "VT's costs otherwise. Compare each run's profit before commission, its commission and its swap separately: the tester report's "
         "list of deals shows them.",
         "2. **Then demo.** A tester run that matches shows that the EA trades its backtest, not that the edge is real.", "",
         "## How to run the presets", "",
         f"- **One chart per preset:** {n_btc} BTCUSD charts and {n_gold} XAUUSD charts, on a **hedging** account (on a netting account the "
         "presets on one symbol share one position). The chart's timeframe does not matter: each preset sets its own (`TriggerTimeframe`). "
         "Your broker's symbol may have a suffix (VT's gold is XAUUSD-ECNc): the EA trades the chart's symbol.",
         "- **Keep MT5 running 24/7** (a VPS), weekends included for BTC: the EA sends the entries, the trailing moves, the trailing closes "
         "at market (when the price is already through the new stop), the end-of-day close, the maximum-hold close and gold's Friday close. "
         "With the terminal off only the last stop and target stay on the server.",
         f"- **Time exits** (each preset's `Exits:` header line): the maximum hold counts one-minute bars with prices, so minutes without "
         f"prices (a daily break, a weekend) do not count. The end-of-day close closes the positions opened before that day's close time. "
         f"In the {n_late} presets without a session limit a position opened at or after that time is not closed by that day's close: in "
         f"{n_late_next} of them the next day's close closes it at the latest, in the other {n_late - n_late_next} its maximum hold, hours "
         f"before the next day's close.",
         "- **Risk:** every preset has `RiskPercent=0.5`, the setting of the account simulation. For a first month on a live account a lower "
         "setting such as 0.1 is safer, at the price of the skipped trades above. Lower it on every preset, not on some.",
         "- **BTC:** points are 0.01 USD (`AutoScalePoints=true`); `MaxSpread_Points=3000` ($30): when the spread is wider the EA skips the "
         "entry (the tests had no spread limit; at the tested 10 to 30 USD spreads it removes no entry); `TrailStep_Points=200` is in the "
         "presets but not used by their trailing systems (only TrailMode 0 and 4 read it); no weekend close. The BTC figures assume no "
         "commission (2 USD per BTC only in the stressed case): if your broker charges commission on BTCUSD, set `CommissionPerLot` on the "
         f"{n_btc} BTC presets too, and expect lower results.",
         "- **Gold:** set `CommissionPerLot` to your round-trip commission per lot in the account currency (0.6 on a USD account with "
         "$0.60 per ounce and 1 ounce per lot, 60 on a USC cent account, doubled if your broker quotes it per side), so a stop-out costs "
         "`RiskPercent` including commission; the simulation sized lots without it, and the figures include $0.60 per ounce. "
         f"`MaxSpread_Points=60`: when the spread is over $0.60 the EA skips the entry. Dukascopy's own gold spreads (the wide-spread case) "
         f"were often over $0.60 from May to September 2026, and there the limit skipped {gmiss['unseen']} of the {gu['base']['trades']} "
         f"gold entries of 16 May – 13 Nov ({gmiss['forward']} of {gfw['base']['trades']} in the new month). Check that your gold spread is "
         f"well under $0.60. Positions close on Friday at 23:00 server time ({n_wkc} presets).",
         "- **Stops level:** the tests assumed a stops level and freeze level of 0. With a larger level the EA does not open a trade whose "
         "stop or target would be that close to the price (the signal is dropped), and keeps the previous stop when a trailing move would "
         "land that close. A trade is never opened without a stop. Check both levels in the symbol specification.",
         f"- **Server time:** every preset assumes a broker server clock of New York + 7 h (GMT+2 in the US winter, GMT+3 in the US summer), "
         f"the clock of VT Markets. The sessions ({n_sess} presets), the end-of-day close ({n_eod}), gold's Friday close ({n_wkc}) and the D1 and "
         f"H4 trend filters ({n_d1h4}) depend on it. On a broker with another clock, shift `TradingHoursStart`, `TradingHoursEnd`, "
         "`EndOfDayTime` and `WeekendCloseTime` by the difference in every preset, and check the difference again when daylight saving time "
         "changes; the D1 and H4 trend filters will still see other bars, so the results will differ. A New York + 7 h broker is the closer "
         "match.",
         "- **News filter:** `UseNewsFilter` is on: on demo or live the EA skips entries within 30 minutes of high-impact USD news (BTC too), "
         "which the tests did not do. It does nothing in the Strategy Tester. Set it to false to trade exactly what was tested.", "",
         "## What is in the zip", "", "| File | What it is |", "|---|---|",
         f"| `MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5` | The EA, v{MP.EA_VERSION}. |",
         "| `MQL5/Include/EVK/EVK.mqh` | Records trades in the Strategy Tester only (EA Validation Kit). The EA needs it to compile. |",
         f"| `MQL5/Presets/Loma_N9_*_BTC_*.set` | {n_btc} BTC presets. The number after `N9_` is the combination's row in the table above. |",
         f"| `MQL5/Presets/Loma_N9_*_Gold_*.set` | {n_gold} gold presets (row {gold_row}). |",
         "| `NINE_PRESETS.csv` | Every preset: settings in words (time exits included; empty = none), magic number, and its figures: "
         "`setup_pick_trades` and `setup_pick_pf` = 1 Jan 2025 – 15 May 2026 (one-minute backtest at the study's costs: BTC 10 USD spread, "
         "gold FTMO spreads without commission; the setup's own pick), `setup_pick_score` = the lowest PF over its three in-sample blocks "
         "(2025 H1, 2025 H2, 1 Jan – 15 May 2026) at these costs and at the study's stressed costs (every entry one minute late, worse fills "
         "and commission: 3 + 2 USD per BTC, 0.10 + 0.07 USD per ounce of gold; a stop moved within a minute counted as hit if that minute "
         "reached it); `may_nov_2026_*` = 16 May – 13 Nov 2026 "
         "(tick replay, the months the nine were picked out on; gold within "
         f"{page_gap:.2f}R of the results page, from a slightly different November spread); `forward_*` = 14 Nov – 15 Dec 2026 at each cost "
         "(`inf` = no losing trade). |",
         "| `NINE_COMBINATIONS.csv` | The nine combinations: the table above with net R at every cost, and the earlier data. |", "",
         "## Install", "",
         "1. In MT5 choose **File > Open Data Folder**.",
         "2. Copy the zip's `MQL5` folder over the data folder's `MQL5` folder.",
         "3. In MetaEditor open `MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5` and press **F7** (compile). If the compiler reports anything, send "
         "the log rather than editing the file.",
         "4. **On a demo account first**, attach the EA to your broker's BTCUSD or XAUUSD chart. In **Inputs** click **Load** and pick a "
         "preset of that symbol.",
         f"5. Still in **Inputs**: set `CommissionPerLot` on the {n_gold} gold presets (and on the BTC presets if your broker charges "
         "commission on BTCUSD; see *Gold* and *BTC* above), choose `UseNewsFilter` (see *News filter*), and on a live account consider a "
         "lower `RiskPercent` on every preset (see *Risk*). In the **Common** tab tick **Allow Algo Trading**.",
         "6. Enable **Algo Trading** on the toolbar.",
         f"7. With {len(sets)} charts open, save them as a profile (**File > Profiles > Save As**) so they come back after a restart.", ""]
    os.makedirs(os.path.dirname(GUIDE), exist_ok=True)
    open(GUIDE, "w", encoding="utf-8", newline="\n").write("\n".join(g))
    return dict(max_open_forward=mo_f, max_open_since=mo_s, sessions=n_sess, eod=n_eod, d1h4=n_d1h4, btc_max_stop=btc_max_stop)


def make_zip(sets):
    ver = MP.EA_VERSION
    name = f"Loma_Nine2026_v{ver.replace('.', '_')}"
    build = os.path.join(DIST, "_build_nine")
    root = os.path.join(build, name)
    shutil.rmtree(build, ignore_errors=True)
    for d in ("MQL5/Experts", "MQL5/Include/EVK", "MQL5/Presets"):
        os.makedirs(os.path.join(root, d))
    shutil.copy(MP.EA, os.path.join(root, "MQL5/Experts", os.path.basename(MP.EA)))
    shutil.copy(os.path.join(ROOT, "EVK/MQL5/Include/EVK/EVK.mqh"), os.path.join(root, "MQL5/Include/EVK/EVK.mqh"))
    n = 0
    for sub in FOLDER.values():
        for f in sorted(os.listdir(os.path.join(OUT_SETS, sub))):
            if f.endswith(".set"):
                head = open(os.path.join(OUT_SETS, sub, f), encoding="ascii").readline()
                assert f"v{ver}" in head, (f, head)
                shutil.copy(os.path.join(OUT_SETS, sub, f), os.path.join(root, "MQL5/Presets", f)); n += 1
    assert n == len(sets) == 32, (n, len(sets))
    shutil.copy(GUIDE, os.path.join(root, "START_HERE.md"))
    for f in ("NINE_PRESETS.csv", "NINE_COMBINATIONS.csv"):
        shutil.copy(os.path.join(OUT_SETS, f), os.path.join(root, f))
    z = os.path.join(DIST, name + ".zip")
    if os.path.exists(z):
        os.remove(z)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for dp, _, fs in sorted(os.walk(root)):
            for fn in sorted(fs):
                full = os.path.join(dp, fn)
                f.write(full, os.path.relpath(full, build))
    shutil.rmtree(build)
    print(z)
    for i in zipfile.ZipFile(z).infolist():
        print(f"  {i.file_size:9d}  {i.filename}")
    return z


def main(btc10, btc20, btc30, gold):
    S = setups()
    assert len(S) == 32, len(S)
    check_replay_setups(S, {"BTCUSD": [btc10, btc20, btc30], "XAUUSD": [gold]})
    scen = scenarios(F.load(btc10, "BTCUSD", 5.0), F.load(btc20, "BTCUSD", 10.0), F.load(btc30, "BTCUSD", 15.0), F.load(gold, "XAUUSD"))
    n = check_combos(scen, S)
    early = earlier_tick(S)
    print(f"32 setups = the replay's settings in all 4 directories; {n} combination figures = combos.csv; earlier data from tick_cells.csv")
    sets = presets(S, scen, early)
    combos = combinations(S, scen, early)
    info = guide(S, scen, sets, combos, early)
    make_zip(sets)
    print(info)
    pd.set_option("display.width", 250)
    print(combos[["row", "combination", "presets", "forward_realistic_trades", "forward_realistic_pf", "forward_realistic_net_r",
                  "forward_stressed_pf", "may_nov_2026_base_pf"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:5])
