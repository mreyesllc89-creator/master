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
LO, HI = 0.4, 2.5                                                      # a ratio scale: 1.00 is in the middle


def at(v):
    assert LO <= v <= HI, v
    return 100 * math.log(v / LO) / math.log(HI / LO)


def axis():
    ticks = "".join(f'<span style="left:{at(v):.2f}%">{t}</span>' for v, t in ((0.5, "0.50"), (0.75, "0.75"), (1, "1.00"), (1.5, "1.50"), (2, "2.00")))
    return f'<li class="axis" aria-hidden="true"><div class="when"></div><div class="track">{ticks}</div><div class="val"></div></li>'


def ranges(o, periods, price):
    out = []
    for n in periods:
        v = o["the_nine_against_random"][n]
        tip = (f"{WHEN[n]}: your presets {v['pf']:.2f} on {v['trades']:,} trades ({sg(v['net_r'])}). Random sets like them: usually {v['random_pf']:.2f}, "
               f"nine in ten between {v['random_pf_5']:.2f} and {v['random_pf_95']:.2f}. {often(v['sets_as_good_pf'])} had a profit factor as good.")
        out.append(f'<li tabindex="0" data-t="{html.escape(tip)}"><div class="when"><b>{WHEN[n]}</b><span>{price[n]}</span></div>'
                   f'<div class="track"><i class="one" style="left:{at(1):.2f}%"></i>'
                   f'<i class="r" style="left:{at(v["random_pf_5"]):.2f}%;width:{at(v["random_pf_95"]) - at(v["random_pf_5"]):.2f}%"></i>'
                   f'<i class="mid" style="left:{at(v["random_pf"]):.2f}%"></i><i class="dot{" seen" if n in ("calib", "picked") else ""}" style="left:{at(v["pf"]):.2f}%"></i></div>'
                   f'<div class="val"><b>{v["pf"]:.2f}</b><span>random {v["random_pf"]:.2f}</span></div></li>')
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


def worse(k, n):
    """How many of the 28 BTC presets have a worse average trade when the input is changed (the mean over its changes)."""
    avg = lambda v: (v[1] - v[2]) / v[0]
    moves = collections.defaultdict(list)
    for r in RUNS:
        if r["input"] == k and r["per"][n][0]:
            moves[r["preset"]].append(avg(r["per"][n]))
    assert len(moves) == 28, (k, n)
    return sum(sum(v) / len(v) < avg(BASE[p][n]) for p, v in moves.items())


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
         "H1 did best, then M30, M10 and M15. M1 was worst. On slow charts the spread is a smaller part of the risk: without costs no timeframe was better than average in all five periods."),
    ]),
    ("Fit the months they were chosen on", "WORSE", [
        (["UseTradingHours", "TradingHoursStart", "TradingHoursEnd"], used("", "UseTradingHours", hours).replace("off", "all day"), "TradingHoursStart / End",
         "07–20 h was slightly better than average in all five periods, all day slightly worse. 07–12 h was the best from 2024 to November 2026, but bad in 2023."),
        (["TradeDirection"], used("", show=lambda r: {"0": "both", "1": "sell only", "2": "buy only"}[r["TradeDirection"]]), "TradeDirection",
         "Follows the market: sells won in the last month, buys did better in 2023."),
        (["MACD_Fast", "MACD_Slow"], used("", show=lambda r: f"{r['MACD_Fast']}/{r['MACD_Slow']}"), "MACD_Fast / MACD_Slow",
         "The slow pair 16/35 was slightly better than average in all five periods, but only because it pays less in costs."),
    ]),
    ("Small effect", "By itself each is worth 0.04R per trade or less. An average random trade lost LOSS.", [
        (["TP_Mode"], "fixed R in all 32", "TP_Mode", "The fixed target beat the previous-hump target in four of the five periods."),
        (["TP_RR"], used("TP_RR"), "TP_RR", "3R was slightly better than average in all five periods, 1R slightly worse."),
        (["UseHTFFilter", "HTF_Timeframe"], used("", "UseHTFFilter", lambda r: TF[r["HTF_Timeframe"]]), "HTF_Timeframe / UseHTFFilter",
         "H4 was slightly better than average in all five periods, no filter slightly worse."),
        (["HTF_EMA_Period"], used("HTF_EMA_Period", "UseHTFFilter"), "HTF_EMA_Period", "100 was slightly better than 20."),
        (["SL_Buffer_Points"], used("SL_Buffer_Points"), "SL_Buffer_Points",
         "A wide buffer makes the spread a smaller part of the risk. Without costs a narrow one is better. It is also the gap used by trailing systems 6 to 13."),
        (["BigHumpMultiplier"], used("BigHumpMultiplier"), "BigHumpMultiplier", "1 and 1.25 were slightly worse than average in all five periods, but only because of costs."),
        (["MaxHoldMinutes"], used("MaxHoldMinutes"), "MaxHoldMinutes", "No limit (0) was slightly better than 1 to 4 hours, except in 2023."),
        (["BigHumpHistory"], used("BigHumpHistory"), "BigHumpHistory", "No value is better in general."),
        (["TrendMaxBars"], used("TrendMaxBars"), "TrendMaxBars", "No value is better in general."),
        (["PullbackMaxRatio"], used("PullbackMaxRatio"), "PullbackMaxRatio", "1.0 or more (8 presets) hardly limits anything. Where TrendBreakRatio is lower (3 presets), that one decides."),
        (["PullbackMinBars"], used("PullbackMinBars"), "PullbackMinBars", "No value is better in general."),
        (["MaxSignalsPerBigHump"], used("MaxSignalsPerBigHump"), "MaxSignalsPerBigHump", "99 is no limit in practice. No value is better in general."),
        (["TrailMode"], "7 of the 14 systems", ("TrailMode", None), "No system stands out. See the trailing stop section below."),
        (["TrailStartR", "TrailDistanceR", "TrailParam"], "depends on the system", "TrailStartR", "The figures are for TrailStartR."),
    ]),
    ("Almost no effect", "You can stop tuning these.", [
        (["RequireStochLevel", "StochLow", "StochHigh"], used("", "RequireStochLevel", lambda r: f"{float(r['StochLow']):.0f}/{float(r['StochHigh']):.0f}"), "RequireStochLevel",
         "The figures are for switching the Stochastic level on or off."),
        (["Stoch_K"], used("Stoch_K", "RequireStochLevel"), "Stoch_K", "Only used when RequireStochLevel is on."),
        (["TrendBreakRatio"], used("TrendBreakRatio"), "TrendBreakRatio", "99 switches the rule off."),
        (["BigHumpMinBars"], used("BigHumpMinBars"), "BigHumpMinBars", "No value is better in general."),
        (["MinSL_Points"], used("MinSL_Points"), "MinSL_Points", "The EA skips a trade when its stop is closer than this. A high value skips some trades that cost a lot."),
        (["CloseAtEndOfDay", "EndOfDayTime"], used("EndOfDayTime", "CloseAtEndOfDay"), "EndOfDayTime / CloseAtEndOfDay", "Only {EOD} of the trades of the last month ended this way."),
    ]),
    ("No effect in these 32 presets", "Switched off, or made idle by another input.", [
        (["TP_Anticipation", "MinRewardRisk"], "idle", None, "They only matter with the previous-hump target. With a fixed target MinRewardRisk must not be above TP_RR, or the EA never trades."),
        (["UseStochTurnFilter", "StochTurnBars", "StochTurnHigh", "StochTurnLow"], "off", None, "The Stochastic turn filter is not used by the nine."),
        (["ScaleWithPrice", "ReferencePrice"], "off", None, "The buffer and the smallest stop stay in fixed dollars when the price moves."),
        (["Stoch_D", "TrailStep_Points", "MaxSL_Points", "MaxLotSize"], "idle, or 0 = off", None, "Stoch_D is used by no rule. TrailStep_Points only works with trailing systems 0 and 4."),
    ]),
    ("Money and safety", "A backtest does not judge these. Check them yourself.", [
        (["RiskPercent"], "0.5", None, "Per preset, not for the whole account."),
        (["CommissionPerLot"], "0", None, "Set it for gold, see above."),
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
        (["MACD_Signal", "Stoch_Slowing", "SkipBigPullback", "AutoScalePoints"], "9, 1, on, on", None, "Not varied in this review."),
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
    assert always(b, "1.0", -1) and always(b, "1.25", -1) and sum(e(b, "1.0", n, "no_costs") + e(b, "1.25", n, "no_costs") for n in LONG) > 0
    x = "MaxHoldMinutes"
    assert [all(e(x, "0", n) > e(x, v, n) for v in ("60", "120", "240")) for n in PER] == [False] + [True] * 4
    for name in ("BigHumpHistory", "TrendMaxBars", "MaxSignalsPerBigHump", "PullbackMaxRatio", "TrendBreakRatio", "BigHumpMinBars", "TrailMode", "Stoch_K", "RequireStochLevel"):
        assert ALONE[name]["gap_r"] <= ALONE[name]["gap_by_luck_95"], (name, ALONE[name]["gap_r"])
    assert ALONE["PullbackMinBars"]["gap_r"] < 0.007                   # just beyond luck, and too small to matter
    assert max(v["gap_r"] for k, v in ALONE.items() if k != tf) < 0.04 and max(v["gap_by_luck_95"] for v in ALONE.values()) < 0.0135
    assert [worse(k, "calib") for k in ("session", "sides", "macd")] == [23, 24, 28]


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
    out = []; w = [worse(k, "forward") for k in ("session", "sides", "macd")]
    for title, note, rows in GROUPS:
        note = note.replace("LOSS", random_loss()).replace("WORSE", "Change one of these in your presets and January 2025 to May 2026 gets clearly worse. In 2023 and 2024 the same change made almost "
                            f"no difference. The last month is mixed: the average got worse, but only in {w[0]}, {w[1]} and {w[2]} of the 28 presets.")
        out.append(f'<tbody><tr class="g"><th colspan="7">{title}' + (f"<span>{note}</span>" if note else "") + "</th></tr>")
        for nm, val, key, text in rows:
            text = warmup() if text == "WARMUP" else text.replace("{EOD}", pc(eod))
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
    sel = {r["group"]: r for r in BTC["selection"]["rows"]}; nine = BTC["the_nine_against_random"]
    group = lambda g: {n: (sel[g][f"{n}_pf"], None) for n in PER}
    built = lambda k: {n: (v["pf"], v["trades"]) for n, v in ASM[k]["pooled"].items()}
    rows = [(f"All {sel['all']['combinations']:,} random combinations that trade often enough", group("all"), ()),
            ("The best 1% of them, ranked on January 2025 to May 2026", group("best 1%"), ("calib",)),
            ("The best value of every input, put together. Values from January 2025 to May 2026", built("calib"), ("calib",)),
            ("The same, with values from 2023 and 2024", built("2023+2024"), ("2023", "2024")),
            ("Your 28 Bitcoin presets", {n: (nine[n]["pf"], None) for n in PER}, ("calib", "picked"))]
    out = []
    for name, v, chosen in rows:
        cell = lambda n: f'{pf(v[n][0])}' + (f' <small>({v[n][1]})</small>' if v[n][1] and v[n][1] < 100 else "")
        out.append(f"<tr><td>{name}</td>" + "".join(f'<td class="n{" own" if n in chosen else ""}" data-l="{SHORT[n]}">' + (f"<b>{cell(n)}</b>" if round(v[n][0], 2) > 1 and n not in chosen else cell(n)) + "</td>"
                                                    for n in PER) + "</tr>")
    # what the text under the table says
    a, b = sel["all"], sel["best 1%"]
    assert all(b[f"{n}_pf"] >= a[f"{n}_pf"] for n in PER) and all(b[f"{n}_pf"] < 1 for n in ("2023", "2024", "picked"))
    assert ASM["calib"]["pooled"]["calib"]["pf"] < 1 and all(ASM["2023+2024"]["pooled"][n]["pf"] < 1 for n in ("2023", "2024"))
    assert ASM["calib"]["pooled"]["picked"]["pf"] < 1 < ASM["2023+2024"]["pooled"]["picked"]["pf"]
    return "\n".join(out)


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
            out.append(f"<tr><td>{name}, {v['presets']} files<code>{begins}</code></td>" + "".join(cell(n) for n in PER) + "</tr>")
    # what the text around the table says
    fam = ALL["families"]; test = [x["pf"] for v in fam.values() for n, x in v["periods"].items() if not x["chosen_on"] and n != "forward"]
    assert seen == ALL["files"] == AUDIT["presets"] == 158 and len(test) == 13 and max(test) < 1.025 and sum(t < 1 for t in test) == 11
    assert sum(v["periods"]["forward"]["net_r"] > 0 for v in fam.values()) == 10 and abs(fam["presets/btc_wf"]["periods"]["forward"]["net_r"]) < 0.1
    a, b = (BTC, GOLD); assert all(d["the_nine_against_random"]["forward"]["random_pf"] > 1.1 for d in (a, b))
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
        def cell(text, gain, lab):
            return f'<td class="n" data-l="{lab}">' + (f"<b>{text}</b>" if gain else f'<span class="soft">{text}</span>') + "</td>"
        old = ""
        for n in ("2023", "2024"):
            if r["symbol"] == "BTCUSD":
                old += cell(pf(pooled(keys, n)[0]), pooled(keys, n)[1] > 0, n)
            elif n == "2024" and r.get("earlier_15_jul_31_dec_2024_pf"):
                old += cell(pf(r["earlier_15_jul_31_dec_2024_pf"]) + "*", float(r["earlier_15_jul_31_dec_2024_net_r"]) > 0, n)
            else:
                old += f'<td class="n" data-l="{n}">–</td>'
        x, y = float(r["may_nov_2026_realistic_net_r"]), float(r["forward_realistic_net_r"])
        return old + cell(pf(r["may_nov_2026_realistic_pf"]), x > 0, "May–Nov") + cell(f'{sg(y)} ({r["forward_realistic_trades"]})', y > 0, "Last month")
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
        assert not (r["TP_Mode"] == "1" and f(r, "TP_RR") < f(r, "MinRewardRisk")), r["file"]
        assert f(r, "MaxSL_Points") == 0 and f(r, "MaxSpread_Points") > 0 and f(r, "MagicNumber") > 0 and r["HumpWarmupBars"] == "3000", r["file"]
        assert not on(r, "UseTradingHours") or r["TradingHoursStart"] != r["TradingHoursEnd"], r["file"]
        assert not on(r, "CloseAtEndOfDay") or minute(r["EndOfDayTime"]) <= 23 * 60, r["file"]
        assert r["MaxEntryDelaySeconds"] == "0", r["file"]
    nine = USED
    assert len(rows) == 158 and len(nine) == 32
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
        out.append(f'<tr><td>{WHEN[n]}</td><td class="n{c}" data-l="Net, on">{sg(a["net_r"], 0)}</td><td class="n{c}" data-l="Net, off">{sg(b["net_r"], 0)}</td>'
                   f'<td class="n{c}" data-l="Fall, on">{a["deepest_fall_r"]:.0f}R</td><td class="n{c}" data-l="Fall, off">{b["deepest_fall_r"]:.0f}R</td></tr>')
        assert 0.45 < SENS["total"]["BTCUSD"][n]["trailing_changed"] < 0.6, n
        assert (a["net_r"] < b["net_r"] and 0.98 < a["deepest_fall_r"] / b["deepest_fall_r"] < 1.25) if n not in own else a["deepest_fall_r"] < 0.62 * b["deepest_fall_r"], n
        assert a["average_fall_of_one_preset_r"] < b["average_fall_of_one_preset_r"], n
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
    skip = lambda eq: pc(acc["below_min_lot"][eq]["0.5"]); late = lambda eq: pc(acc["below_min_lot_forward"][eq])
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
    assert len(groups) == 8 and lost == {"2023": 8, "2024": 5} and sum(float(r["forward_realistic_net_r"]) > 0 for r in COMBOS.values()) == 7
    assert sum(0.94 <= round(pooled(g, "2024")[0], 2) < 1 for g in groups) == 3
    au = next(r for r in COMBOS.values() if r["symbol"] == "XAUUSD"); assert float(au["earlier_15_jul_31_dec_2024_net_r"]) < -20
    side = SET["sides_forward"]; m10 = BTC["m10_last_month_by_direction"]; pairs = PAIRS["costs"]["pairs_summary"]; add = pairs["best_cells_chosen_on_calib_add_r"]
    rest = sorted(round(add[n], 3) for n in PER if n != "calib"); assert pairs["pairs"] == 325 and PAIRS["combinations"] == BTC["combinations"] and rest[-1] < 0.004
    sec = load("random/seconds_check.json"); assert sec["combinations"] == 168
    assert PORT["presets"] == AUDIT["presets"] == 158 and PORT["presets_that_differ"] == 0
    d = dict(
        AXIS=axis(), RANGES=ranges(BTC, PER, price), RANGES_GOLD=ranges(GOLD, ["picked", "forward"], gprice), SHARES=shares(BTC, PER),
        SHARES_GOLD=shares(GOLD, ["picked", "forward"]), INPUTS=inputs_table(), PRESETS=presets_table(), TRAILING=trailing_rows(), COMBOS=combos_table(), SPREADS=spreads_table(), FAMILIES=families_table(),
        DIFFERENT=ALL["different_setups"], OLD5=pf(old("presets")["pf"]), OLD5_N=old("presets")["trades"], TOP10=pf(old("presets/top10")["pf"]), TOP10_N=old("presets/top10")["trades"],
        WF1_N=ALL["by_preset"][ALL["btc_setups_with_a_gain_in_every_period"][1]]["forward"][0], BTC_DIFFERENT=ALL["different"]["BTCUSD"]["presets"],
        HEAD_SAME=ALL["header_figures"]["same"], HEAD_N=ALL["header_figures"]["compared"], LIKE_BTC=pf(f["random_pf"]), LIKE_GOLD=pf(gf["random_pf"]),
        LOST_200=pc(lost_after_restart(200)), LOST_500=pc(lost_after_restart(500)), THIRD=check_presets(),
        FIRST_BAR=pc(sum(v["on_first_bar"] for v in SET["first_bar"].values()) / sum(v["trades"] for v in SET["first_bar"].values())),
        PORT_N=f"{PORT['signals']:,}",
        AGAINST=ov["picked"]["opened_against"] + ov["forward"]["opened_against"], AGAINST_N=f"{ov['picked']['trades'] + ov['forward']['trades']:,}",
        N_PRESETS=AUDIT["presets"], MOST=most, MOST_05=f"{0.5 * most:.1f}%", MOST_1=f"{most}%", TRADES=ov["forward"]["trades"], ENTRIES=ov["forward"]["distinct_entries"],
        F_R=sg(f["net_r"], 0), F_RANDOM_R=sg(f["random_net_r"], 0), F_GOOD=often(f["sets_as_good_net"]), F_GOOD_PF=often(f["sets_as_good_pf"]).split(" ")[0],
        M10_SELL=f"{m10['sell']['profitable']} of {m10['sell']['counted']}", M10_BUY=f"{m10['buy']['profitable']} of {m10['buy']['counted']}",
        SELLS_R=sg(side["BTCUSD sells"]["net_r"], 0), BUYS_R=sg(side["BTCUSD buys"]["net_r"], 0),
        PF23=f"{tot['2023']['base_pf']:.2f}", PF24=f"{tot['2024']['base_pf']:.2f}", PF23_FREE=f"{tot['2023']['no_costs_pf']:.2f}", PF24_FREE=f"{tot['2024']['no_costs_pf']:.2f}",
        AU24=pf(au["earlier_15_jul_31_dec_2024_pf"]), AU24_N=au["earlier_15_jul_31_dec_2024_trades"],
        SKIP_2000=skip("2000"), SKIP_1000=skip("1000"), SKIP_500=skip("500"), LATE_2000=late("2000"), LATE_1000=late("1000"), LATE_500=late("500"),
        COMM=pc(acc["gold_commission_share_of_risk"]), ALL5=BTC["all_periods"]["profitable_in_all"], ALL5_N=f"{BTC['all_periods']['counted']:,}",
        LOSS=random_loss(), PAIR_IN=f"{add['calib']:.3f}R", PAIR_OUT=f"{rest[0]:.3f}R to {rest[-1]:.3f}R",
        TRAIL_SPREAD=f"{trailing_gap():.2f}R", ENG_1M=sg(f["net_r"] + gf["net_r"]), ENG_TICK=sg(CTX["all_real_net_r"]),
        LUCK_1=f"{10 * one['chance_of_at_least_one']:.0f}", LUCK_2=f"{10 * one['chance_of_at_least_one_then']:.0f}",
        ONE_23=f"{k['2023_pf']:.2f}", ONE_24=f"{k['2024_pf']:.2f}", ONE_N=kt["forward_realistic_trades"],
        SEC_1M=f"{sec['periods']['forward']['pf_1m']:.2f}", SEC_1S=f"{sec['periods']['forward']['pf_1s']:.2f}",
        SHUFFLES=PAIRS["shuffles"], ALONE_ON=f"{TRAIL['2024']['on']['average_fall_of_one_preset_r']:.0f}R", ALONE_OFF=f"{TRAIL['2024']['off']['average_fall_of_one_preset_r']:.0f}R",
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
