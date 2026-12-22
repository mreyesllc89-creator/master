#!/usr/bin/env python3
"""
Write research/reports/loma_input_review.html, the review of the EA's inputs and presets, from the result files in
research/results/input_review (and the forward test's context2026.json). The figures come from those files. The text is in
research/input_review_page.html, that of the inputs table in GROUPS below; main() asserts the facts the text relies on. The
page is a fragment (title, style, markup, script), as the claude.ai page host expects it; a browser opens it as it is.

Usage (repository root):  python3 research/make_input_review.py [out.html]
"""
import collections, csv, html, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, "research", "results", "input_review")
PER = ["2023", "2024", "calib", "picked", "forward"]
LONG = PER[:4]
WHEN = {"2023": "2023, from 15 Jan", "2024": "2024", "calib": "Jan 2025 – 15 May 2026", "picked": "16 May – 13 Nov 2026", "forward": "14 Nov – 15 Dec 2026"}


def load(name):
    return json.load(open(os.path.join(IN, name), encoding="utf-8"))


AUDIT, SENS, COMB, SET = load("presets/preset_audit.json"), load("nine/sensitivity.json"), load("random/combinations.json"), load("set_review.json")
WARM = [load("warmup_btc.json"), load("warmup_gold.json")]
ASM = load("random/assembled_btc.json")
PAIRS = load("random/pairs_btc.json")
ALONE = PAIRS["costs"]["inputs"]
CHECKS = load("random/checks.json")                                     # input_combinations.py checks: what the sentences below rest on
WALK = load("random/walk_btc.json")                                      # input_combinations.py walk: choosing in the order of time
GROUPED = load("random/regions.json")                                    # input_combinations.py regions: groups of settings
SPREADS = load("nine/spread_btc.json")["all"]
TRAIL = load("nine/trailing_btc.json")
ALL = load("presets/all_presets.json")
PORT = load("hump_port.json")
CTX = json.load(open(os.path.join(ROOT, "research", "results", "tick", "forward2026", "context2026.json"), encoding="utf-8"))["rows"][0]
BTC, GOLD = COMB["BTCUSD"], COMB["XAUUSD"]
NINE = list(csv.DictReader(open(os.path.join(ROOT, "presets", "nine2026", "NINE_PRESETS.csv"), encoding="utf-8")))
COMBOS = {r["combination"]: r for r in csv.DictReader(open(os.path.join(ROOT, "presets", "nine2026", "NINE_COMBINATIONS.csv"), encoding="utf-8"))}
RUNS = load("nine/btc.json")["rows"]
BASE = {r["preset"]: r["per"] for r in RUNS if r["input"] == "base"}     # trades, won R, lost R; one-minute prices
FILES = list(csv.DictReader(open(os.path.join(IN, "presets", "preset_settings.csv"), encoding="utf-8")))
USED = [r for r in FILES if "nine2026" in r["file"]]
BY_PRESET = {(r["symbol"], r["preset"]): r for r in SENS["by_preset"]}


def sg(x, d=1, unit="R"):
    return ("+" if x > 0 else "−" if x < 0 else "") + f"{abs(x):.{d}f}{unit}"


def pf(x):
    x = float(x)
    return "no loss" if x == float("inf") else "–" if x != x else f"{x:.2f}"


def pc(x, d=0):
    return f"{100 * x:.{d}f}%"


# ----------------------------------------------------------------------------- the chart: presets against random settings like them
LO, HI = 0.33, 3.7                                                     # a ratio scale


def at(v):
    assert LO <= v <= HI, v
    return 100 * math.log(v / LO) / math.log(HI / LO)


def axis():
    ticks = "".join(f'<span style="left:{at(v):.2f}%">{t}</span>' for v, t in ((0.5, "0.50"), (0.75, "0.75"), (1, "1.00"), (1.5, "1.50"), (2, "2.00"), (3, "3.00")))
    return f'<li class="axis" aria-hidden="true"><div class="when"></div><div class="track">{ticks}</div><div class="val"></div></li>'


def ranges(sym, periods, price):
    out = []
    for n in periods:
        v = COMB[sym]["the_nine_against_random"][n]; x = CHECKS["sets"][sym][n]["copies"]; lo, hi = x["pf_5_95"]
        end = ("Your presets were chosen on these months, so this is not a test." if n in ("calib", "picked") else f"{often(x['as_good_pf'])} random sets had a profit factor as good.")
        tip = (f"{WHEN[n]}: your presets {v['pf']:.2f} on {v['trades']:,} trades ({sg(v['net_r'])}). Random sets like them: usually {x['pf']:.2f}, "
               f"nine in ten between {lo:.2f} and {hi:.2f}. {end}")
        out.append(f'<li tabindex="0" data-t="{html.escape(tip)}"><div class="when"><b>{WHEN[n]}</b><span>{price[n]}</span></div>'
                   f'<div class="track"><i class="one" style="left:{at(1):.2f}%"></i>'
                   f'<i class="r" style="left:{at(lo):.2f}%;width:{at(hi) - at(lo):.2f}%"></i>'
                   f'<i class="mid" style="left:{at(x["pf"]):.2f}%"></i><i class="dot{" seen" if n in ("calib", "picked") else ""}" style="left:{at(v["pf"]):.2f}%"></i></div>'
                   f'<div class="val"><b>{v["pf"]:.2f}</b><span>random {x["pf"]:.2f}</span></div></li>')
    return "\n".join(out)


def often(x):
    return "None in 1,000" if x < 0.0005 else f"{1000 * x:.0f} in 1,000" if x < 0.01 else f"{100 * x:.0f} in 100"


def shares(o, periods):
    out = []
    for n in periods:
        v = o["periods"][n]["profitable"]
        out.append(f'<li title="{html.escape(WHEN[n])}: {pc(v, 1)} of {o["periods"][n]["counted"]:,} combinations with enough trades"><span>{WHEN[n]}</span>'
                   f'<div class="bar"><i style="width:{100 * v:.1f}%"></i></div><b>{pc(v)}</b></li>')
    return "\n".join(out)


# ----------------------------------------------------------------------------- the 68 inputs
TF = {"1": "M1", "2": "M2", "3": "M3", "5": "M5", "10": "M10", "15": "M15", "30": "M30", "16385": "H1", "16388": "H4", "16408": "D1"}
STEP = {}
for r in SENS["by_input"]:
    if r["symbol"] == "BTCUSD":
        STEP.setdefault(r["input"], []).append(r)


def step(k, n):
    """Change of the average R per trade when the input is moved one step in the presets, all steps together."""
    v = STEP[k]; w = sum(r["presets"] for r in v)
    return sum((r[f"{n}_avg_r"] - r[f"{n}_base_avg_r"]) * r["presets"] for r in v) / w


def one_way(k, way, n):
    """The same for one direction only: one value lower (-1) or one higher (1)."""
    r = next(r for r in STEP[k] if str(r["step"]) == str(way))
    return r[f"{n}_avg_r"] - r[f"{n}_base_avg_r"]


def moved(k, n):
    """How many of the 28 BTC presets have a worse, a better and the same average trade when the input is changed (the mean over its changes)."""
    avg = lambda v: (v[1] - v[2]) / v[0]
    moves = collections.defaultdict(list)
    for r in RUNS:
        if r["input"] == k and r["per"][n][0]:
            moves[r["preset"]].append(avg(r["per"][n]))
    assert len(moves) == 28, (k, n)
    if (k, n) == ("sides", "forward"):                                 # unchanged average: the same trades, or no trade with buys only
        same = [p for p, v in moves.items() if abs(sum(v) / len(v) - avg(BASE[p][n])) <= 1e-9]
        for r in RUNS:
            if r["input"] == k and r["preset"] in same:
                assert r["per"][n] == BASE[r["preset"]][n] or (str(r["value"]) == "1" and r["per"][n][0] == 0), r
    d = [sum(v) / len(v) - avg(BASE[p][n]) for p, v in moves.items()]
    return sum(x < -1e-9 for x in d), sum(x > 1e-9 for x in d), sum(abs(x) <= 1e-9 for x in d)


def on(r, k):
    return r[k].lower() == "true"


def used(name, gate=None, show=None):
    """The values of an input in the 32 presets, the most frequent first. gate: the switch without which the input does nothing."""
    rows = [r for r in USED if not gate or on(r, gate)]
    num = lambda k: (0, float(k)) if re.fullmatch(r"[\d.]+", k) else (1, k)
    c = sorted(collections.Counter(show(r) if show else r[name] for r in rows).items(), key=lambda t: (-t[1], num(t[0])))
    if len(c) > 6:
        return f"{len(c)} different values"
    off = [f"off ({len(USED) - len(rows)})"] if len(rows) < len(USED) else []
    return ", ".join([k + (f" ({n})" if len(c) > 1 or off else "") for k, n in c] + off)


def hours(r):
    f = lambda t: t[:2] if t.endswith(":00") else t
    return f"{f(r['TradingHoursStart'])}–{f(r['TradingHoursEnd'])} h"


GROUPS = [
    ("Decides the most", "The only input with a large effect by itself.", [
        (["TriggerTimeframe"], used("TriggerTimeframe", show=lambda r: TF[r["TriggerTimeframe"]]), "TriggerTimeframe",
         "H1 lost the least, then M30, M10 and M15. M1 lost the most. On slow charts the spread is a smaller part of the risk: without costs no timeframe was better than average in all five periods. "
         "This is no advice to use H1: an average H1 trade still lost money, and an H1 setting trades only about {H1} times a year."),
    ]),
    ("Helped in the months they were chosen on", "WORSE", [
        (["UseTradingHours", "TradingHoursStart", "TradingHoursEnd"], used("", "UseTradingHours", hours).replace("off", "all day"), "TradingHoursStart / End",
         "07–20 h was slightly better than average in all five periods, all day slightly worse. 07–12 h was the best from 2024 to November 2026, but bad in 2023."),
        (["TradeDirection"], used("", show=lambda r: {"0": "both", "1": "sell only", "2": "buy only"}[r["TradeDirection"]]), "TradeDirection",
         "Follows the market: sells won in the last month, buys did better in 2023."),
        (["MACD_Fast", "MACD_Slow"], used("", show=lambda r: f"{r['MACD_Fast']}/{r['MACD_Slow']}"), "MACD_Fast / MACD_Slow",
         "The slow pair 16/35 was slightly better than average in all five periods, mostly because it pays less in costs. In the last month a faster pair cost your presets {MACD_LOW} per trade, a slower one gained {MACD_HIGH}."),
    ]),
    ("Small effect", "By itself each is worth 0.04R per trade or less. An average random trade lost LOSS in the four long periods and LAST in the last month.", [
        (["TP_Mode"], "fixed R in all 32", "TP_Mode", "The fixed target beat the previous-hump target in four of the five periods."),
        (["TP_RR"], used("TP_RR"), "TP_RR", "3R was slightly better than average in all five periods, 1R slightly worse."),
        (["UseHTFFilter", "HTF_Timeframe"], used("", "UseHTFFilter", lambda r: TF[r["HTF_Timeframe"]]), "HTF_Timeframe / UseHTFFilter",
         "H4 was slightly better than average in all five periods, no filter slightly worse."),
        (["HTF_EMA_Period"], used("HTF_EMA_Period", "UseHTFFilter"), "HTF_EMA_Period", "100 was slightly better than 20."),
        (["SL_Buffer_Points"], used("SL_Buffer_Points"), "SL_Buffer_Points",
         "A wide buffer makes the spread a smaller part of the risk. Without costs a narrow one is better. It is also the gap used by trailing systems 6 to 13."),
        (["MinSL_Points"], used("MinSL_Points"), "MinSL_Points", "The EA skips a trade when its stop is closer than this. A high value skips some trades that cost a lot."),
        (["BigHumpMultiplier"], used("BigHumpMultiplier"), "BigHumpMultiplier", "1 and 1.25 were slightly worse than average in all five periods, mostly because of costs."),
        (["MaxHoldMinutes"], used("MaxHoldMinutes"), "MaxHoldMinutes", "No limit (0) was slightly better than 1 to 4 hours, except in 2023."),
        (["BigHumpHistory"], used("BigHumpHistory"), "BigHumpHistory", "No value is better in general."),
        (["TrendMaxBars"], used("TrendMaxBars"), "TrendMaxBars", "No value is better in general."),
        (["PullbackMaxRatio"], used("PullbackMaxRatio"), "PullbackMaxRatio", "1.0 or more (8 presets) hardly limits anything. Where TrendBreakRatio is lower (3 presets), that one decides."),
        (["PullbackMinBars"], used("PullbackMinBars"), "PullbackMinBars", "No value is better in general."),
        (["MaxSignalsPerBigHump"], used("MaxSignalsPerBigHump"), "MaxSignalsPerBigHump", "99 is no limit in practice. No value is better in general."),
        (["TrailMode"], "7 of the 14 systems", ("TrailMode", None), "No system stands out. See the trailing stop section below."),
        (["TrailStartR", "TrailDistanceR", "TrailParam"], "depends on the system", "TrailStartR",
         "The figures are for TrailStartR. One step lower, so that the trailing starts sooner, cost {START_CALIB} in January 2025 to May 2026 and {START_LAST} in the last month. One step higher cost next to nothing in January 2025 to May 2026 and gained {START_GAIN} in the last month. In 2023 and 2024 neither mattered."),
    ]),
    ("Almost no effect", "You can stop tuning these.", [
        (["RequireStochLevel", "StochLow", "StochHigh"], used("", "RequireStochLevel", lambda r: f"{float(r['StochLow']):.0f}/{float(r['StochHigh']):.0f}"), "RequireStochLevel",
         "The figures are for switching the Stochastic level on or off."),
        (["Stoch_K"], used("Stoch_K", "RequireStochLevel"), "Stoch_K", "Only used when RequireStochLevel is on."),
        (["TrendBreakRatio"], used("TrendBreakRatio"), "TrendBreakRatio", "99 switches the rule off."),
        (["BigHumpMinBars"], used("BigHumpMinBars"), "BigHumpMinBars", "No value is better in general."),
        (["CloseAtEndOfDay", "EndOfDayTime"], used("EndOfDayTime", "CloseAtEndOfDay"), "EndOfDayTime / CloseAtEndOfDay", "Only {EOD} of the trades of the last month ended this way."),
    ]),
    ("No effect in these 32 presets", "Switched off, or made idle by another input.", [
        (["TP_Anticipation", "MinRewardRisk"], "idle", None, "TP_Anticipation only works with the previous-hump target. MinRewardRisk is 0.3 to 1.5 in your presets and does nothing as long as it is below TP_RR, so look at it before you lower TP_RR. If it is above, the EA never trades. If the two are equal, rounding decides, and the EA skips trades at random."),
        (["UseStochTurnFilter", "StochTurnBars", "StochTurnHigh", "StochTurnLow"], "off", None, "The Stochastic turn filter is not used by the nine."),
        (["ScaleWithPrice", "ReferencePrice"], "off", None, "The buffer and the smallest stop stay in fixed dollars when the price moves."),
        (["Stoch_D", "MACD_Signal", "TrailStep_Points", "MaxSL_Points", "MaxLotSize"], "idle, or 0 = off", None, "Stoch_D and MACD_Signal are used by no rule. TrailStep_Points only works with trailing systems 0 and 4."),
    ]),
    ("Money and safety", "A backtest does not judge these. Check them yourself.", [
        (["RiskPercent"], "0.5", None, "Per preset, not for the whole account."),
        (["CommissionPerLot"], "0", None, "Set it for gold, and for Bitcoin if your broker charges one. See above."),
        (["MaxSpread_Points"], "3000 = $30 on Bitcoin, 60 = $0.60 on gold", None, "With a wider spread the EA skips every entry."),
        (["SkipIfBelowMinLot"], "on", None, "Off would trade the minimum lot, as long as that risks no more than twice RiskPercent."),
        (["UseNewsFilter", "NewsCurrency", "NewsWindowMinutes"], "on, USD, 30 minutes", None, "Not part of any test, so live trades will differ around news."),
        (["CloseBeforeWeekend", "WeekendCloseTime"], "on for gold (Friday 23:00), off for Bitcoin", None, "Right for both, if your broker quotes Bitcoin at weekends."),
        (["MaxEntryDelaySeconds"], "0 = no limit", None, "If the EA starts in the middle of a bar, it can still enter on that bar, late."),
        (["MaxSlippage_Points"], "1000 on Bitcoin, 20 on gold", None, "Many brokers ignore it for market orders."),
        (["MagicNumber"], "32 different numbers", None, "Keep them. Two charts of one symbol with the same number would manage each other's trades."),
    ]),
    ("The same in all 32", "Leave them alone.", [
        (["HumpWarmupBars"], "3000", None, "WARMUP"),
        (["Stoch_Slowing", "SkipBigPullback", "AutoScalePoints"], "1, on, on", None, "Not varied in this review."),
        (["TradeComment", "VerboseLog", "ShowLevels", "ShowStatusPanel", "MarkSignals", "ShowHumpLabels"], "text and drawing", None, "They do not change a trade."),
    ]),
]


def check_inputs():
    """What the table says about single values, against the measured effects (after costs unless said; '+' above average, '-' below)."""
    e = lambda name, v, n, c="costs": PAIRS[c]["inputs"][name]["effect_r"][v][n]
    always = lambda name, v, s, per=PER, c="costs": all((e(name, v, n, c) > 0) == (s > 0) for n in per)
    h, tf, m, d = "TradingHoursStart / End", "TriggerTimeframe", "MACD_Fast / MACD_Slow", "TradeDirection"
    mean = lambda name, v: sum(e(name, v, n) for n in LONG) / len(LONG)
    order = sorted(ALONE[tf]["effect_r"], key=lambda v: -mean(tf, v))
    assert order[:4] == ["H1", "M30", "M10", "M15"] and order[-1] == "M1", order
    assert not any(always(tf, v, 1, c="no_costs") for v in order)
    assert always(h, "ldn_ny_07-20", 1) and always(h, "all", -1) and e(h, "london_07-12", "2023") < 0 and max(ALONE[h]["effect_r"], key=lambda v: mean(h, v)) == "london_07-12"
    for n in ("2024", "calib", "picked"):
        assert max(ALONE[h]["effect_r"], key=lambda v: e(h, v, n)) == "london_07-12", n
    assert e(d, "-1", "forward") > 0 > e(d, "1", "forward") and e(d, "1", "2023") > 0 > e(d, "-1", "2023")
    assert always(m, "16-35", 1) and not always(m, "16-35", 1, c="no_costs") and sum(e(m, "16-35", n, "no_costs") for n in LONG) < 0
    assert [e("TP_Mode", "1", n) > e("TP_Mode", "0", n) for n in PER] == [True] * 4 + [False]
    assert always("TP_RR", "3.0", 1) and always("TP_RR", "1.0", -1)
    f = "HTF_Timeframe / UseHTFFilter"
    assert always(f, "H4", 1) and always(f, "none", -1) and always("HTF_EMA_Period", "100", 1) and always("HTF_EMA_Period", "20", -1)
    b = "SL_Buffer_Points"
    assert always(b, "50", 1) and always(b, "5", -1) and always(b, "5", 1, c="no_costs") and always(b, "50", -1, c="no_costs")
    b = "BigHumpMultiplier"
    total = lambda name, v, c: sum(e(name, v, n, c) for n in PER)
    mostly = lambda name, v: total(name, v, "no_costs") / total(name, v, "costs") < 0.5     # less than half of the effect is left without costs
    assert always(b, "1.0", -1) and always(b, "1.25", -1) and mostly(b, "1.0") and mostly(b, "1.25") and mostly(m, "16-35")
    x = "MaxHoldMinutes"
    assert [all(e(x, "0", n) > e(x, v, n) for v in ("60", "120", "240")) for n in PER] == [False] + [True] * 4
    for name in ("BigHumpHistory", "TrendMaxBars", "MaxSignalsPerBigHump", "PullbackMaxRatio", "TrendBreakRatio", "BigHumpMinBars", "TrailMode", "Stoch_K", "RequireStochLevel"):
        assert ALONE[name]["gap_r"] <= ALONE[name]["gap_by_luck_95"], (name, ALONE[name]["gap_r"])
    assert ALONE["PullbackMinBars"]["gap_r"] < 0.007                   # just beyond luck, and too small to matter
    assert max(v["gap_r"] for k, v in ALONE.items() if k != tf) < 0.04
    luck = {k: v["gap_by_luck_95"] for k, v in ALONE.items()}          # "about 0.01R" for these two, "up to 0.007R" for the others
    assert all(0.0095 < luck.pop(k) < 0.0125 for k in (tf, "TrailMode")) and 0.0065 < max(luck.values()) <= 0.00705
    assert ALONE["MinSL_Points"]["gap_r"] > 2 * ALONE["MinSL_Points"]["gap_by_luck_95"]
    assert [moved(k, "calib")[0] for k in ("session", "sides", "macd")] == [23, 24, 28]
    assert all(abs(one_way("TrailStartR", w, n)) < 0.02 for w in (-1, 1) for n in ("2023", "2024")) and -0.005 < one_way("TrailStartR", 1, "calib") < 0 and one_way("TrailStartR", 1, "forward") > 0.03
    r = CHECKS["h1"]["r_per_trade"]; assert sum(r[n] for n in LONG) / 4 < -0.02


def lost_after_restart(bars):
    """Share of the 32 presets' signals since 16 May that an EA started so many bars earlier would miss (HumpWarmupBars and the bars since the start together)."""
    return sum(p[f"missed_{bars}"] for w in WARM for p in w["presets"]) / sum(p["signals"] for w in WARM for p in w["presets"])


def warmup():
    diff = lambda n: sum(p[f"missed_{n}"] + p[f"extra_{n}"] for w in WARM for p in w["presets"])
    assert diff(3000) == 0 and diff(2000) == 0 and diff(1000) > 0
    sig = sum(p["signals"] for w in WARM for p in w["presets"])
    return f"Enough: right after a restart all {sig:,} signals since 16 May would be the same. With 200, which the EA also accepts, it would first miss {pc(lost_after_restart(200))} of them."


def inputs_table():
    check_inputs()
    names = [n for _, _, rows in GROUPS for r in rows for n in r[0]]
    assert sorted(names) == sorted(AUDIT["nine_values"]) and len(names) == 68, set(AUDIT["nine_values"]) ^ set(names)
    eod = SET["exits"]["forward"]["end of day"]["share"]
    out = []; (hw, hb, hs), (dw, db, ds), (mw, mb, ms) = (moved(k, "forward") for k in ("session", "sides", "macd")); assert hs == ms == 0
    fill = {"{EOD}": pc(eod), "{H1}": f"{CHECKS['h1']['median_trades_a_year']:.0f}", "{MACD_LOW}": f"{-one_way('MACD_Fast / MACD_Slow', -1, 'forward'):.2f}R", "{MACD_HIGH}": f"{one_way('MACD_Fast / MACD_Slow', 1, 'forward'):.2f}R",
            "{START_CALIB}": f"{-one_way('TrailStartR', -1, 'calib'):.2f}R", "{START_LAST}": f"{-one_way('TrailStartR', -1, 'forward'):.2f}R", "{START_GAIN}": f"{one_way('TrailStartR', 1, 'forward'):.2f}R"}
    for title, note, rows in GROUPS:
        note = note.replace("LOSS", random_loss()).replace("LAST", f"{-PAIRS['costs']['average_r_per_trade']['forward']:.2f}R").replace(
            "WORSE", "Change one of these in your presets and January 2025 to May 2026 gets clearly worse. In 2023 and 2024 the same change made almost no difference. "
            f"The last month is mixed. On average it got worse, but for hours only in {hw} of the 28 presets and for MACD in {mw}. For direction {dw} got worse and {db} got better. The other {ds} made the same trades, or none at all with buys only. "
            "16 May to 13 November 2026 is left out, because the nine were picked on it.")
        out.append(f'<tbody><tr class="g"><th colspan="7">{title}' + (f"<span>{note}</span>" if note else "") + "</th></tr>")
        for nm, val, key, text in rows:
            text = warmup() if text == "WARMUP" else re.sub(r"\{\w+\}", lambda m: fill[m[0]], text)
            alone, near = key if isinstance(key, tuple) else (key, key)
            a = f"{ALONE[alone]['gap_r']:.2f}R" if alone in ALONE else ""
            b = c = l = ""
            if near in STEP:
                x = [step(near, "calib"), step(near, "forward"), (step(near, "2023") + step(near, "2024")) / 2]
                b, l, c = (f'<span class="hot">{sg(v, 2)}</span>' if v <= -0.07 else sg(v, 2) for v in (round(v, 2) + 0.0 for v in x))
            n = lambda v, lab: f'<td class="n{"" if v else " e"}" data-l="{lab}">{v or "–"}</td>'
            code = "".join(f"<code>{k}</code>" for k in nm)
            out.append(f'<tr><td class="w">{code}</td><td class="w">{html.escape(val)}</td>{n(a, "By itself")}{n(b, "2025–26")}{n(l, "Last month")}{n(c, "2023–24")}<td class="w">{text}</td></tr>')
        out.append("</tbody>")
    return "\n".join(out)


def random_loss():
    """What an average random trade lost in the four long periods, after costs."""
    v = [-PAIRS["costs"]["average_r_per_trade"][n] for n in LONG]
    assert min(v) > 0
    return f"{min(v):.2f}R to {max(v):.2f}R"


# ----------------------------------------------------------------------------- ways to choose a combination
def combos_table():
    """Profit factors on Bitcoin, one-minute prices, 20 USD spread. A grey cell: the settings were chosen on it."""
    sel = {r["group"]: r for r in BTC["selection"]["rows"]}; nine = BTC["the_nine_against_random"]; ch = CHECKS["choosing"]
    group = lambda g: {n: (sel[g][f"{n}_pf"], None) for n in PER}
    built = lambda k: {n: (v["pf"], v["trades"]) for n, v in ASM[k]["pooled"].items()}
    rows = [(f"All {sel['all']['combinations']:,} random combinations with at least 60 trades from January 2025 to May 2026", group("all"), ()),
            ("The best 1% of them, ranked on January 2025 to May 2026", group("best 1%"), ("calib",)),
            ("For comparison: random ones on the same timeframes with about as many trades", {n: (ch["best 1%"][n]["like_them_pf"], None) for n in PER}, ()),
            ("Every input at its best value, on all eight timeframes. Values from January 2025 to May 2026", built("calib"), ("calib",)),
            ("The same, with values from 2023 and 2024", built("2023+2024"), ("2023", "2024")),
            ("Your 28 Bitcoin presets", {n: (nine[n]["pf"], None) for n in PER}, ("calib", "picked"))]
    out = []
    for name, v, chosen in rows:
        cell = lambda n: f'{pf(v[n][0])}' + (f' <small>({v[n][1]})</small>' if v[n][1] and v[n][1] < 100 else "")
        out.append(f"<tr><td>{name}</td>" + "".join(f'<td class="n{" own" if n in chosen else ""}" data-l="{SHORT[n]}">' + (f"<b>{cell(n)}</b>" if round(v[n][0], 2) > 1 and n not in chosen else cell(n)) + "</td>"
                                                    for n in PER) + "</tr>")
    # what the text under the table says
    a, b = ch["best 1%"], ch["best 20%"]; test = [n for n in PER if n != "calib"]
    assert all(abs(a[n]["pf"] - sel["best 1%"][f"{n}_pf"]) < 1e-9 for n in PER) and all(a[n]["groups_as_good"] > 0.3 for n in ("2023", "2024", "picked"))
    assert all(b[n]["groups_as_good"] < 0.01 and 0 < b[n]["pf"] - b[n]["like_them_pf"] < 0.11 for n in test) and all(b[n]["pf"] < 1 for n in ("2023", "2024", "picked")) and 0.05 < a["forward"]["groups_as_good"] < 0.15
    assert ASM["calib"]["pooled"]["calib"]["pf"] < 1 and all(ASM["2023+2024"]["pooled"][n]["pf"] < 1 for n in ("2023", "2024"))
    assert ASM["calib"]["pooled"]["picked"]["pf"] < 1 < ASM["2023+2024"]["pooled"]["picked"]["pf"]
    p_ = CHECKS["best_pairs"]; assert all(p_["average"][n] <= p_["average_by_luck"][n] + 0.0001 for n in test)
    return "\n".join(out)


def walk_table():
    """The best 1% of the random Bitcoin combinations chosen on all the months before, then the next period; and what the text around the table says."""
    every = [r for r in WALK["ranked"] if r["chosen_on"][0] == "2023"]; by = lambda rows, k: [r for r in rows if r["by"] == k]; out = []
    for name, r in zip(("2023", "2023 and 2024", "2023 to 15 May 2026", "2023 to 13 Nov 2026"), by(every, "profit factor")):
        cell = lambda x, lab: f'<td class="n" data-l="{lab}">' + (f"<b>{pf(x)}</b>" if round(x, 2) > 1 else pf(x)) + "</td>"
        out.append(f'<tr><td>Chosen on {name}, then {WHEN[r["next"]]}</td><td class="n own" data-l="Before">{pf(r["chosen_on_pf"])}</td>{cell(r["pf"], "Next period")}{cell(r["like_them_pf"], "Random")}'
                   f'<td class="n" data-l="As good">{often(r["groups_as_good"])}</td></tr>')
    main_, last = by(every, "profit factor"), by([r for r in WALK["ranked"] if r["chosen_on"][0] != "2023"], "profit factor")
    assert [r["next"] for r in main_] == PER[1:] and [r["next"] for r in last] == PER[2:]
    assert all(r["pf"] > r["like_them_pf"] and r["pf"] < 1.005 for r in main_[:3]) and main_[3]["pf"] < main_[3]["like_them_pf"]
    assert all(a["pf"] < b["pf"] for a, b in zip(last[:2], main_[1:3])) and last[2]["pf"] > main_[3]["pf"] and 0.92 < min(r["pf"] for r in main_[:3])
    other = [r["pf"] for r in every if r["by"] != "profit factor" and r["next"] != "forward"]; model = [r for r in WALK["model"] if r["next"] != "forward"]
    assert len(other) == 9 and len(model) == 6 and max(r["pf"] for r in model) < 0.995, [r["pf"] for r in model]
    return dict(WALK="\n".join(out), WALK_OTHER=f"{min(other):.2f} to {max(other):.2f}", WALK_LAST=f"{last[0]['pf']:.2f} and {last[1]['pf']:.2f}", WALK_LAST_MONTH=pf(last[2]["pf"]), WALK_ALL_MONTH=pf(main_[3]["pf"]),
                WALK_MODEL=f"{min(r['pf'] for r in model):.2f} to {max(r['pf'] for r in model):.2f}")


def groups_text():
    """What the page says about whole groups of settings."""
    b, g = GROUPED["BTCUSD"], GROUPED["XAUUSD"]["chosen"][0]; c = {r["next"]: r for r in b["chosen"]}; every = b["gain_in_all_four_long_periods"]
    has = lambda r, *w: sum(all(x in q["group"] + "," for x in w) for q in r["best"])
    assert has(c["2024"], "TriggerTimeframe=H1,", "TradeDirection=1,") == has(c["calib"], "TriggerTimeframe=H1,", "TradeDirection=1,") == 10
    assert c["2024"]["pf"] > 1 and c["calib"]["pf"] < 1 and c["picked"]["pf"] < 1 < c["forward"]["pf"] and g["pf"] < 1
    sells = [q for q in c["forward"]["best"] if "TriggerTimeframe=M10," in q["group"] and "TradeDirection=-1," in q["group"]]; assert len(sells) == 2 and all(q["pf"][n] < 1 for q in sells for n in ("2023", "2024"))
    s, a = sum(q["net_r_next"] for q in sells), sum(q["net_r_next"] for q in c["forward"]["best"]); assert s > 0.95 * a > 200
    assert every["groups"] == 1 and every["found"][0]["group"] == "TriggerTimeframe=M30, MACD_Fast / MACD_Slow=12-26, TradingHoursStart / End=ny_12-1630"
    near = every["found"][0]["neighbours"]["MACD_Fast / MACD_Slow"]; assert max(near["10-22"]["2023"], near["16-35"]["calib"]) < 0.6
    return dict(REG_24=pf(c["2024"]["pf"]), REG_CALIB=pf(c["calib"]["pf"]), REG_PICKED=pf(c["picked"]["pf"]), REG_SELLS=sg(s, 0), REG_ALL=sg(a, 0), REG_GOLD=pf(g["chosen_on_pf"]), REG_GOLD_NEXT=pf(g["pf"]),
                REG_N="one million" if 0.95e6 < every["of"] < 1.05e6 else None, REG_NEAR_1=pf(near["10-22"]["2023"]), REG_NEAR_2=pf(near["16-35"]["calib"]))


SHORT = {"2023": "2023", "2024": "2024", "calib": "Jan 25 – May 26", "picked": "May–Nov 26", "forward": "Last month"}


def spreads_table():
    """The 28 Bitcoin presets at other spreads (nine_sensitivity.py spread)."""
    out = []
    for k, name in (("10", "$10"), ("20", "$20, as in this review"), ("30", "$30"), ("in proportion", "Grows with the price: $20 at $70,000")):
        v = SPREADS[k]
        out.append(f"<tr><td>{name}</td>" + "".join(f'<td class="n" data-l="{SHORT[n]}">' + (f"<b>{pf(v[n]['pf'])}</b>" if v[n]["net_r"] > 0 else pf(v[n]["pf"])) + "</td>" for n in ("2023", "2024", "forward")) + "</tr>")
    each = lambda k, n: SPREADS[k][n]["net_r"] / SPREADS[k][n]["trades"]
    gap = sum(each("10", n) - each("30", n) for n in LONG) / len(LONG)   # R per trade between $10 and $30, against the inputs by themselves
    assert [k for k, v in ALONE.items() if v["gap_r"] > gap] == ["TriggerTimeframe"], gap
    assert all(SPREADS[k]["2023"]["net_r"] < 0 for k in SPREADS) and [k for k in SPREADS if SPREADS[k]["2024"]["net_r"] > 0] == ["10"]
    return "\n".join(out)


#: folder -> name on the page, how its file names begin
FAMILIES = {"Bitcoin": [("nine2026/btc", "The nine", "Loma_N9_"), ("best_trailing/btc", "Best trailing", "Loma_BT_"), ("trailing15/btc", "T15 trailing", "Loma_T15_"),
                        ("btc", "M5 re-calibration", "Loma_BTC_M5_"), ("btc_wf", "M30 year by year", "Loma_WF_"), ("btc_withdrawn", "Withdrawn", "Loma_BTC0")],
            "Gold": [("nine2026/gold", "The nine", "Loma_N9_"), ("best_trailing/gold", "Best trailing", "Loma_BT_"), ("trailing15/gold", "T15 trailing", "Loma_T15_"),
                     ("top10", "Top 10", "Loma_Top"), ("", "First gold presets", "Loma_Gold_")]}


def families_table():
    """All preset files by family (all_presets_test.py): profit factors, one-minute prices, realistic costs. A grey cell: chosen on it."""
    out, seen = [], 0
    for market, rows in FAMILIES.items():
        out.append(f'<tr class="g"><th colspan="6">{market}</th></tr>')
        for folder, name, begins in rows:
            v = ALL["families"][("presets/" + folder).rstrip("/")]; seen += v["presets"]
            files = [f.rsplit("/", 1) for f in ALL["by_preset"]]; mine = [b for a, b in files if a == ("presets/" + folder).rstrip("/")]
            assert len(mine) == v["presets"] and all(b.startswith(begins) for b in mine), (folder, mine[:2])

            def cell(n):
                x = v["periods"].get(n)
                if not x:
                    return '<td class="n soft e">–</td>'
                t = pf(x["pf"]) + (f' <small>({x["trades"]})</small>' if x["trades"] < 100 else "")
                return f'<td class="n{" own" if x["chosen_on"] else ""}" data-l="{SHORT[n]}">' + (f"<b>{t}</b>" if x["net_r"] > 0 and not x["chosen_on"] else t) + "</td>"
            out.append(f"<tr><td>{name}, {v['presets']} files<code>{begins}</code>{'<small>wrong clock, do not use</small>' if name == 'Withdrawn' else ''}</td>" + "".join(cell(n) for n in PER) + "</tr>")
    # what the text around the table says
    fam = ALL["families"]; test = [x["pf"] for v in fam.values() for n, x in v["periods"].items() if not x["chosen_on"] and n != "forward"]
    assert seen == ALL["files"] == AUDIT["presets"] == 158 and len(test) == 13 and max(test) < 1.025 and sum(t < 1 for t in test) == 11
    assert sum(v["periods"]["forward"]["net_r"] > 0 for v in fam.values()) == 10 and abs(fam["presets/btc_wf"]["periods"]["forward"]["net_r"]) < 0.1
    assert all(CHECKS["sets"][k]["forward"]["copies"]["pf"] > 1.1 for k in ("BTCUSD", "XAUUSD"))
    w = fam["presets/btc_withdrawn"]["periods"]; assert all(0.99 < w[n]["pf"] < 1.03 for n in ("2024", "picked"))
    twin = {b[:19]: ALL["by_preset"][f"{a}/{b}"] for a, b in files if b.startswith(("Loma_Top07_Gold_M5_", "Loma_Gold_M5_Buy_H1"))}
    assert len(twin) == 2 and twin["Loma_Top07_Gold_M5_"] == twin["Loma_Gold_M5_Buy_H1"], twin
    for x, want in (("trailing15/btc", 38), ("trailing15/gold", 16), ("btc", 4)):   # files whose header calls 16 May - 13 Nov 2026 unseen
        assert sum("UNSEEN May 16 - Nov 13 2026" in open(os.path.join(ROOT, a, b), encoding="latin-1").read() for a, b in files if a == "presets/" + x) == want, x
    assert [f.split("/")[-1][:30] for f in ALL["btc_setups_with_a_gain_in_every_period"]] == ["Loma_BT_BTC_M10_EMA_1of2_Sell_", "Loma_WF_BTC_M30_xlzc_stoch_01_"]
    return "\n".join(out)


# ----------------------------------------------------------------------------- the 32 presets
def pooled(keys, n):
    t, w, l = (sum(BASE[k][n][i] for k in keys) for i in range(3))
    return w / l, w - l


def presets_table():
    """2023 and 2024: one-minute prices (nine_sensitivity.py); 2026: the one-second / tick replay at realistic costs, as in the guide."""
    out, last = [], None
    star = BTC["pass_every_other_period"]["presets"]

    def cells(r, keys):
        def cell(text, gain, lab, own=False):
            return f'<td class="n{" own" if own else ""}" data-l="{lab}">' + (text if own else f"<b>{text}</b>" if gain else f'<span class="soft">{text}</span>') + "</td>"
        old = ""
        for n in ("2023", "2024"):
            if r["symbol"] == "BTCUSD":
                old += cell(pf(pooled(keys, n)[0]), pooled(keys, n)[1] > 0, n)
            elif n == "2024" and r.get("earlier_15_jul_31_dec_2024_pf"):
                old += cell(pf(r["earlier_15_jul_31_dec_2024_pf"]) + "*", float(r["earlier_15_jul_31_dec_2024_net_r"]) > 0, n)
            else:
                old += f'<td class="n" data-l="{n}">–</td>'
        x, y = float(r["may_nov_2026_realistic_net_r"]), float(r["forward_realistic_net_r"])
        return old + cell(pf(r["may_nov_2026_realistic_pf"]), x > 0, "May–Nov", True) + cell(f'{sg(y)} ({r["forward_realistic_trades"]})', y > 0, "Last month")
    for r in NINE:
        if r["combination"] != last:
            last = r["combination"]; c = COMBOS[last]
            keys = [q["key"] for q in NINE if q["combination"] == last]
            out.append(f'<tr class="c"><td>{html.escape(last)}</td>{cells(c, keys)}</tr>')
        name = f'{r["setup"].split(" of ")[0]}. {r["direction"]}, {r["session"]}, {r["trend_filter"].replace("none", "no trend filter")}'
        name = f"<b>{html.escape(name)}</b>" if r["symbol"] == "BTCUSD" and r["key"] in star else html.escape(name)
        out.append(f'<tr><td>{name}</td>{cells(r, [r["key"]])}</tr>')
    return "\n".join(out)


def check_presets():
    """No preset file has a setting that the page lists as wrongly accepted; the counts the page gives."""
    rows = FILES
    f = lambda r, k: float(r[k])
    minute = lambda t: int(t[:2]) * 60 + int(t[3:])
    for r in rows:
        assert not (r["TP_Mode"] == "1" and f(r, "TP_RR") <= f(r, "MinRewardRisk")), r["file"]     # above: never trades; equal: rounding decides
        assert f(r, "MaxSL_Points") == 0 and f(r, "MaxSpread_Points") > 0 and f(r, "MagicNumber") > 0 and r["HumpWarmupBars"] == "3000", r["file"]
        assert not on(r, "UseTradingHours") or r["TradingHoursStart"] != r["TradingHoursEnd"], r["file"]
        assert not on(r, "CloseAtEndOfDay") or minute(r["EndOfDayTime"]) <= 23 * 60, r["file"]
        assert r["MaxEntryDelaySeconds"] == "0", r["file"]
    nine = USED; mrr = [f(r, "MinRewardRisk") for r in nine]
    assert len(rows) == 158 and len(nine) == 32 and min(mrr) == 0.3 and max(mrr) == 1.5 and all(f(r, "TP_RR") > f(r, "MinRewardRisk") for r in nine)
    assert sum(f(r, "TrailMode") >= 5 and f(r, "TrailStartR") == 0 for r in nine) == 9
    assert sum(f(r, "PullbackMaxRatio") >= 1 for r in nine) == 8 and sum(f(r, "TrendBreakRatio") < f(r, "PullbackMaxRatio") for r in nine) == 3
    idle = sorted(x["file"].split("/")[-1] for x in AUDIT["findings"] if x["step"] == "EFFECT")
    assert [x.split("_Sell")[0] for x in idle] == ["Loma_BTC_M5_R02", "Loma_BT_Gold_M2_Step_2of2", "Loma_Top06_Gold_M2", "Loma_WF_BTC_M30_xlzc_stoch_02"], idle
    third = sum(any("nine2026" in x for x in g) and any("best_trailing" in x for x in g) for g in AUDIT["same_setup"])
    assert sum(any("nine2026" in x for x in g) and any("trailing15" in x for x in g) for g in AUDIT["same_setup"]) == 32
    return third


def trailing_gap():
    """Best minus worst of the 14 trailing systems by itself (no trailing left out), on average over the four long periods."""
    m = [sum(v[n] for n in LONG) / len(LONG) for k, v in ALONE["TrailMode"]["effect_r"].items() if k != "none"]
    assert len(m) == 14 and max(m) - min(m) < ALONE["TrailMode"]["gap_by_luck_95"]
    return max(m) - min(m)


def trailing_rows():
    """The 28 Bitcoin presets with and without their trailing stop, one-minute prices; and what the text around the table says."""
    out = []; own = ("calib", "picked")
    for n in PER:
        a, b = TRAIL[n]["on"], TRAIL[n]["off"]; c = " own" if n in own else ""
        out.append(f'<tr><td>{WHEN[n]}</td><td class="n{c}" data-l="Net result, on">{sg(a["net_r"], 0)}</td><td class="n{c}" data-l="Net result, off">{sg(b["net_r"], 0)}</td>'
                   f'<td class="n{c}" data-l="Losing trade, on">{-a["average_loss_r"]:.2f}R</td><td class="n{c}" data-l="Losing trade, off">{-b["average_loss_r"]:.2f}R</td>'
                   f'<td class="n{c}" data-l="Deepest fall, on">{a["deepest_fall_r"]:.0f}R</td><td class="n{c}" data-l="Deepest fall, off">{b["deepest_fall_r"]:.0f}R</td></tr>')
        assert 0.45 < SENS["total"]["BTCUSD"][n]["trailing_changed"] < 0.6, n
        assert (a["net_r"] < b["net_r"] and 0.98 < a["deepest_fall_r"] / b["deepest_fall_r"] < 1.25) if n not in own else a["deepest_fall_r"] < 0.62 * b["deepest_fall_r"], n
        assert a["average_fall_of_one_preset_r"] < b["average_fall_of_one_preset_r"], n
    assert TRAIL["calib"]["on"]["net_r"] < 1.02 * TRAIL["calib"]["off"]["net_r"] and abs(TRAIL["2023"]["on"]["deepest_fall_r"] / TRAIL["2023"]["on"]["net_r"]) < 1.05
    x = CHECKS["no_trailing"]; assert all(x["pf_without"][n] > x["pf_with"][n] for n in PER) and x["luck_as_low"] < 0.05
    for n in ("calib", "picked", "forward"):                           # one-second prices: the same picture
        v = SET["trailing"][n]; assert (v["on"]["max_drawdown_r"] < 0.62 * v["off"]["max_drawdown_r"]) == (n in own), n
    return "\n".join(out)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "research", "reports", "loma_input_review.html")
    f = BTC["the_nine_against_random"]["forward"]; gf = GOLD["the_nine_against_random"]["forward"]
    ov, acc, tot, one = SET["overlap"], SET["account"], SENS["total"]["BTCUSD"], BTC["pass_every_other_period"]
    most = max(ov[n]["most_open_same_direction"] for n in ("calib", "picked", "forward"))
    price = {"2023": "Bitcoin +103%", "2024": "Bitcoin +121%", "calib": "Bitcoin −16%", "picked": "Bitcoin −14%", "forward": "Bitcoin −35%"}
    gprice = {"picked": "Gold −14%", "forward": "Gold −5%"}
    old = lambda g: ALL["families"][g]["periods"]["picked"]
    skip = lambda eq, risk="0.5": pc(acc["below_min_lot"][eq][risk]); assert acc["below_min_lot"]["5000"]["0.5"] == acc["below_min_lot"]["25000"]["0.1"] == 0
    luck = CHECKS["sets"]["BTCUSD"]["forward"]["copies"]; steady, bp, off, every = (CHECKS[k] for k in ("same_sign", "best_pairs", "no_trailing", "all_periods"))
    assert 0.5 < every["by_luck"] < 1.5                                 # "luck alone gives about one"
    chance = [v["chance"] for v in CHECKS["one_in_28"].values()] + [x for v in CHECKS["one_in_28"].values() for x in v["limits_90"]]
    loser = [1 - TRAIL[n]["on"]["average_loss_r"] / TRAIL[n]["off"]["average_loss_r"] for n in PER]
    gsel = {r["group"]: r for r in GOLD["selection"]["rows"]}; best, top = CHECKS["choosing"]["best 20%"]["2024"], CHECKS["choosing"]["best 1%"]["forward"]
    steady_gold, head = CHECKS["same_sign_gold"], ALL["header_figures"]; far = head["other"][0]; assert head["within_010"] + head["same"] < head["compared"] == head["same"] + len(head["other"])
    lev = json.load(open(os.path.join(ROOT, "research", "results", "tick", "forward2026", "summary.json"), encoding="utf-8"))     # the account simulation at low leverage
    assert lev["assumptions"]["leverage"]["retail_eu_au"] == {"BTCUSD": 2.0, "XAUUSD": 20.0}; all_ = ov["picked"]["trades"] + ov["forward"]["trades"]
    low = {r: sum(lev["account"][f"since_16_may_{r}_retail_eu_au"][k] for k in ("skipped_margin", "cut_for_margin")) / all_ for r in ("0.5", "0.1")}
    free, cg = CHECKS["sets"]["BTCUSD"]["no_choice_months"], CHECKS["choosing_gold"]; assert free["copies"]["made_money"] == 0 and free["copies"]["as_good_net"] < 0.1 and 0.1 < cg["groups_as_good"] < 0.3
    all_day = [r for r in USED if "XAU" in r["file"].upper() or "gold" in r["file"].lower()]; assert len(all_day) == 4 and sum(not on(r, "UseTradingHours") for r in all_day) == 2
    # facts the fixed text relies on
    assert AUDIT["findings_by_step"] == {"FILE": 4, "EFFECT": 4}
    assert one["presets"] == ["M10:ema:1"] and one["of_these_profitable_in_all_others"] == 2 and BTC["combinations"] + GOLD["combinations"] == 24000 and round(CTX["btc_change_pct"]) == -35
    assert f["trades"] + gf["trades"] == ov["forward"]["trades"] == CTX["all_real_trades"] and round(CTX["gold_change_pct"]) == -5
    assert CTX["wkend_net_r"] > 0.99 * (CTX["wkend_net_r"] + CTX["wkday_net_r"]) > 30     # all of the last month's Bitcoin profit
    assert CTX["wkday_2026_pf"] > CTX["wkend_2026_pf"]
    k = BY_PRESET[("BTCUSD", "M10:ema:1")]; kt = next(r for r in NINE if r["key"] == "M10:ema:1" and r["symbol"] == "BTCUSD")
    assert float(kt["may_nov_2026_realistic_net_r"]) > 0 and float(kt["forward_realistic_net_r"]) > 0
    groups = [[q["key"] for q in NINE if q["combination"] == c] for c, r in COMBOS.items() if r["symbol"] == "BTCUSD"]
    lost = {n: sum(pooled(g, n)[1] < 0 for g in groups) for n in ("2023", "2024")}
    guide = [(float(r[f"earlier_{k}_pf"]), pooled(g, n)[0]) for g, r in zip(groups, (r for r in COMBOS.values() if r["symbol"] == "BTCUSD")) for n, k in (("2023", "2023_from_15_jan"), ("2024", "2024"))]
    assert sum(a > b for a, b in guide) == len(guide) == 16 and sum(a < 1 for a, _ in guide[1::2]) == 3, guide      # the guide: $10 spread, no overnight charge
    assert len(groups) == 8 and lost == {"2023": 8, "2024": 5} and sum(float(r["forward_realistic_net_r"]) > 0 for r in COMBOS.values()) == 7
    assert sum(0.94 <= round(pooled(g, "2024")[0], 2) < 1 for g in groups) == 3
    au = next(r for r in COMBOS.values() if r["symbol"] == "XAUUSD"); assert float(au["earlier_15_jul_31_dec_2024_net_r"]) < -20
    side = SET["sides_forward"]; m10 = BTC["m10_last_month_by_direction"]; pairs = PAIRS["costs"]["pairs_summary"]; add = pairs["best_cells_chosen_on_calib_add_r"]
    rest = sorted(round(add[n], 3) for n in PER if n != "calib"); assert pairs["pairs"] == 325 and PAIRS["combinations"] == BTC["combinations"] and rest[-1] < 0.004
    sec = load("random/seconds_check.json"); assert sec["combinations"] == 168
    assert PORT["presets"] == AUDIT["presets"] == 158 and PORT["presets_that_differ"] == 0
    d = dict(
        AXIS=axis(), RANGES=ranges("BTCUSD", PER, price), RANGES_GOLD=ranges("XAUUSD", ["picked", "forward"], gprice), SHARES=shares(BTC, PER),
        SHARES_GOLD=shares(GOLD, ["picked", "forward"]), INPUTS=inputs_table(), PRESETS=presets_table(), TRAILING=trailing_rows(), COMBOS=combos_table(), SPREADS=spreads_table(), FAMILIES=families_table(),
        DIFFERENT=ALL["different_setups"], OLD5=pf(old("presets")["pf"]), OLD5_N=old("presets")["trades"], TOP10=pf(old("presets/top10")["pf"]), TOP10_N=old("presets/top10")["trades"],
        WF1_N=ALL["by_preset"][ALL["btc_setups_with_a_gain_in_every_period"][1]]["forward"][0], BTC_DIFFERENT=ALL["different"]["BTCUSD"]["presets"],
        HEAD_SAME=head["same"], HEAD_N=head["compared"], HEAD_NEAR=head["within_010"], HEAD_WAS=pf(far["header"][1]), HEAD_IS=pf(far["here"][1]), LIKE_BTC=pf(luck["pf"]), LIKE_GOLD=pf(CHECKS["sets"]["XAUUSD"]["forward"]["copies"]["pf"]),
        GROUPS=CHECKS["sets"]["BTCUSD"]["groups"], GROUPS_GOLD=CHECKS["sets"]["XAUUSD"]["groups"], LOOSE=f"{100 * CHECKS['sets']['BTCUSD']['forward']['unrelated']['as_good_pf']:.0f}",
        LOOSE_R=f"{100 * CHECKS['sets']['BTCUSD']['forward']['unrelated']['as_good_net']:.0f}",
        VALUES=steady["values"], STEADY=steady["in_all_periods"], STEADY_LUCK=f"{steady['by_luck']:.0f}",
        TEN_IN=f"{bp['ten_best']['calib']:.2f}R", TEN_LOW=sg(min(bp["ten_best"][n] for n in PER if n != "calib"), 2), TEN_HIGH=sg(max(bp["ten_best"][n] for n in PER if n != "calib"), 2),
        TOP20=pf(best["pf"]), TOP20_LIKE=pf(best["like_them_pf"]), TOP1=pf(top["pf"]), TOP1_LIKE=pf(top["like_them_pf"]), TOP1_GOOD=often(top["groups_as_good"]), OFF_R=f"{-off['average_of_long_periods']:.3f}R", LOSER_LOW=pc(min(loser)), LOSER_HIGH=pc(max(loser)),
        ALL5_LOW=f"{min(r['2023'] for r in every['net_r']):.1f}R", ALL5_HIGH=f"{max(r['2023'] for r in every['net_r']):.1f}R",
        GOLD_VALUES=steady_gold["values"], GOLD_SAME=steady_gold["in_both_periods"], GOLD_LUCK=f"{steady_gold['by_luck']:.0f}", GOLD_TOP=pf(gsel["best 1%"]["picked_pf"]), GOLD_TOP_LAST=pf(gsel["best 1%"]["forward_pf"]),
        LOST_200=pc(lost_after_restart(200)), LOST_500=pc(lost_after_restart(500)), THIRD=check_presets(),
        FIRST_BAR=pc(sum(v["on_first_bar"] for v in SET["first_bar"].values()) / sum(v["trades"] for v in SET["first_bar"].values())),
        PORT_N=f"{PORT['signals']:,}",
        AGAINST=ov["picked"]["opened_against"] + ov["forward"]["opened_against"], AGAINST_N=f"{ov['picked']['trades'] + ov['forward']['trades']:,}",
        N_PRESETS=AUDIT["presets"], MOST=most, MOST_05=f"{0.5 * most:.1f}%", MOST_1=f"{most}%", TRADES=ov["forward"]["trades"], ENTRIES=ov["forward"]["distinct_entries"],
        F_R=sg(f["net_r"], 0), F_RANDOM_R=sg(luck["net_r"], 0), F_GOOD=often(luck["as_good_net"]), F_GOOD_PF=often(luck["as_good_pf"]).split(" ")[0], F_GOOD_N=often(luck["as_good_net"]).split(" ")[0],
        M10_SELL=f"{m10['sell']['profitable']} of {m10['sell']['counted']}", M10_BUY=f"{m10['buy']['profitable']} of {m10['buy']['counted']}",
        SELLS_R=sg(side["BTCUSD sells"]["net_r"], 0), BUYS_R=sg(side["BTCUSD buys"]["net_r"], 0),
        PF23=f"{tot['2023']['base_pf']:.2f}", PF24=f"{tot['2024']['base_pf']:.2f}", PF23_FREE=f"{tot['2023']['no_costs_pf']:.2f}", PF24_FREE=f"{tot['2024']['no_costs_pf']:.2f}",
        AU24=pf(au["earlier_15_jul_31_dec_2024_pf"]), AU24_N=au["earlier_15_jul_31_dec_2024_trades"],
        SKIP_1000=skip("1000"), SKIP_500=skip("500"), SKIP_10000=skip("10000", "0.1"), SKIP_GOLD=pc(acc["gold_below_min_lot_at_100_ounces"]["5000"]), MARGIN=pc(low["0.5"]), MARGIN_01=pc(low["0.1"]), FREE_R=f"{-free['net_r']:.0f}R", FREE_RANDOM=f"{-free['copies']['net_r']:.0f}R", FREE_GOOD=often(free["copies"]["as_good_net"]),
        GOLD_LIKE=pf(cg["like_them_pf"]), GOLD_GOOD=often(cg["groups_as_good"]), **groups_text(),
        COMM=f"{0.5 * (1 + acc['gold_commission_share_of_risk']):.2f}%", ALL5=every["gained"], ALL5_N=f"{every['counted']:,}",
        PAIR_IN=f"{add['calib']:.3f}R", PAIR_OUT=f"{rest[0]:.3f}R to {rest[-1]:.3f}R",
        TRAIL_SPREAD=f"{trailing_gap():.2f}R", ENG_1M=sg(f["net_r"] + gf["net_r"]), ENG_TICK=sg(CTX["all_real_net_r"]),
        LUCK_1=f"{10 * chance[0]:.0f}", LUCK_2=f"{10 * chance[1]:.0f}", LUCK_LOW=f"{10 * min(chance):.0f}", LUCK_HIGH=f"{10 * max(chance):.0f}",
        ONE_23=f"{k['2023_pf']:.2f}", ONE_24=f"{k['2024_pf']:.2f}", ONE_N=kt["forward_realistic_trades"],
        SEC_1M=f"{sec['periods']['forward']['pf_1m']:.2f}", SEC_1S=f"{sec['periods']['forward']['pf_1s']:.2f}",
        SHUFFLES=PAIRS["shuffles"], **walk_table(),
    )
    page = TEMPLATE
    for key, v in d.items():
        page = page.replace("{{" + key + "}}", str(v))
    left = re.findall(r"\{\{\w+\}\}", page)
    assert not left, left
    open(out, "w", encoding="utf-8").write(page)
    print(f"{out}: {len(page):,} characters; figures not used: {[x for x in d if '{{' + x + '}}' not in TEMPLATE]}")


TEMPLATE = open(os.path.join(ROOT, "research", "input_review_page.html"), encoding="utf-8").read()

if __name__ == "__main__":
    main()
