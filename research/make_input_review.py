#!/usr/bin/env python3
"""
Write research/reports/loma_input_review.html, the review of the EA's inputs and presets, from the result files in
research/results/input_review (and the forward test's context2026.json). The figures come from those files. The text is in
research/input_review_page.html, that of the inputs table in GROUPS below; main() asserts the facts the text relies on. The
page is a fragment (title, style, markup, script), as the claude.ai page host expects it; a browser opens it as it is.

Usage (repository root):  python3 research/make_input_review.py [out.html]
"""
import csv, html, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, "research", "results", "input_review")
PER = ["2023", "2024", "calib", "picked", "forward"]
WHEN = {"2023": "2023", "2024": "2024", "calib": "Jan 2025 – 15 May 2026", "picked": "16 May – 13 Nov 2026", "forward": "14 Nov – 15 Dec 2026"}


def load(name):
    return json.load(open(os.path.join(IN, name), encoding="utf-8"))


AUDIT, SENS, COMB, SET = load("presets/preset_audit.json"), load("nine/sensitivity.json"), load("random/combinations.json"), load("set_review.json")
WARM = [load("warmup_btc.json"), load("warmup_gold.json")]
ASM = load("random/assembled_btc.json")["calib"]["pooled"]
CTX = json.load(open(os.path.join(ROOT, "research", "results", "tick", "forward2026", "context2026.json"), encoding="utf-8"))["rows"][0]
BTC, GOLD = COMB["BTCUSD"], COMB["XAUUSD"]
NINE = list(csv.DictReader(open(os.path.join(ROOT, "presets", "nine2026", "NINE_PRESETS.csv"), encoding="utf-8")))
COMBOS = {r["combination"]: r for r in csv.DictReader(open(os.path.join(ROOT, "presets", "nine2026", "NINE_COMBINATIONS.csv"), encoding="utf-8"))}
BASE = {r["preset"]: r["per"] for r in load("nine/btc.json")["rows"] if r["input"] == "base"}     # trades, won R, lost R; one-minute prices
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
               f"nine in ten between {v['random_pf_5']:.2f} and {v['random_pf_95']:.2f}. {often(v['sets_as_good_pf'])} did as well.")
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
SPREAD = {}
for r in csv.DictReader(open(os.path.join(IN, "random", "by_value.csv"), encoding="utf-8")):
    if r["symbol"] == "BTCUSD":
        SPREAD.setdefault(r["input"], []).append((sum(float(r[f"{n}_effect_r"]) for n in PER) / len(PER), r["value"]))
SPREAD = {k: (max(v)[0] - min(v)[0], max(v), min(v)) for k, v in SPREAD.items()}
STEP = {}
for r in SENS["by_input"]:
    if r["symbol"] == "BTCUSD":
        STEP.setdefault(r["input"], []).append(r)


def step(k, n):
    """Change of the average R per trade when the input is moved one step in the presets, all steps together."""
    v = STEP[k]; w = sum(r["presets"] for r in v)
    return sum((r[f"{n}_avg_r"] - r[f"{n}_base_avg_r"]) * r["presets"] for r in v) / w


def values(name, names=None):
    v = AUDIT["nine_values"][name]
    top = sorted(v.items(), key=lambda t: -t[1])
    if len(top) > 6:
        return f"{len(top)} different values"
    f = names or (lambda x: {"True": "on", "False": "off"}.get(x, x))
    return ", ".join(f"{f(k)}" + (f" ({n})" if len(top) > 1 else "") for k, n in top)


GROUPS = [
    ("Decides the most", "The only input with a large effect by itself.", [
        (["TriggerTimeframe"], values("TriggerTimeframe", TF.get), "TriggerTimeframe",
         "M10, M15 and H1 did best, M1 worst, because on slow charts the spread is a smaller part of the risk. Without costs no timeframe was better in all five periods."),
    ]),
    ("Fit the market since 2025", "Move one of these in your presets and 2025–26 gets clearly worse, the last month too. In 2023 and 2024 the same move made almost no difference. So the values fit the market since 2025, not every market.", [
        (["UseTradingHours", "TradingHoursStart", "TradingHoursEnd"], "07–20 h, 12–20 h, 07–12 h, 12–16:30 h or all day", "TradingHoursStart / End",
         "By itself 07–20 h was slightly better than average in all five periods, and all day slightly worse."),
        (["TradeDirection"], "sell only (16), both (10), buy only (6)", "TradeDirection", "Follows the market: sells won in the last month, buys did better in 2023."),
        (["MACD_Fast", "MACD_Slow"], "16/35 (13), 12/26 (9), 10/22 (6), 8/17 (4)", "MACD_Fast / MACD_Slow", "By itself the slow pair 16/35 was slightly better than average in all five periods."),
    ]),
    ("Small effect", "", [
        (["UseHTFFilter", "HTF_Timeframe"], "H4 (10), D1 (6), M30 (6), H1 (5), M15 (5); on in 28", "HTF_Timeframe / UseHTFFilter",
         "H4 and H1 helped a little in all five periods. M15 and no filter hurt a little."),
        (["BigHumpHistory"], values("BigHumpHistory"), "BigHumpHistory", "No value is better in general."),
        (["BigHumpMultiplier"], values("BigHumpMultiplier"), "BigHumpMultiplier", "2 to 3 times was slightly better than 1 to 1.25 times."),
        (["TrailMode"], "7 of the 14 systems", ("TrailMode", None), "No system stands out. See the trailing stop section below."),
        (["TrailStartR", "TrailDistanceR", "TrailParam"], "depends on the system", "TrailStartR", "The figures are for TrailStartR."),
        (["HTF_EMA_Period"], values("HTF_EMA_Period"), "HTF_EMA_Period", "100 and 200 were slightly better than 20."),
        (["TrendMaxBars"], values("TrendMaxBars"), "TrendMaxBars", "120 or 240 bars were slightly better than no limit (100000)."),
        (["TP_Mode"], "fixed R in all 32", "TP_Mode", "The fixed target beat the previous-hump target in four of the five periods."),
        (["TP_RR"], values("TP_RR"), "TP_RR", "2R and 3R were slightly better than 1R in all five periods."),
        (["SL_Buffer_Points"], values("SL_Buffer_Points"), "SL_Buffer_Points",
         "A wide buffer makes the spread a smaller part of the risk. Without costs a narrow one is better. It is also the gap used by trailing systems 6 to 13."),
        (["PullbackMaxRatio"], values("PullbackMaxRatio"), "PullbackMaxRatio", "1.0 or more (8 presets) hardly limits anything. Where TrendBreakRatio is lower (3 presets), that one decides."),
        (["PullbackMinBars"], values("PullbackMinBars"), "PullbackMinBars", "No value is better in general."),
        (["MaxHoldMinutes"], values("MaxHoldMinutes"), "MaxHoldMinutes", "No limit (0) or a day was slightly better than 1 to 4 hours, except in 2023."),
        (["MaxSignalsPerBigHump"], values("MaxSignalsPerBigHump"), "MaxSignalsPerBigHump", "99 is no limit in practice, and was slightly better in all five periods."),
    ]),
    ("Almost no effect", "You can stop tuning these.", [
        (["RequireStochLevel", "StochLow", "StochHigh"], "on in 19, off in 13", "RequireStochLevel", "The figures are for switching the Stochastic level on or off."),
        (["Stoch_K"], values("Stoch_K"), "Stoch_K", "Only used when RequireStochLevel is on."),
        (["TrendBreakRatio"], values("TrendBreakRatio"), "TrendBreakRatio", "99 (8 presets) switches the rule off."),
        (["BigHumpMinBars"], values("BigHumpMinBars"), "BigHumpMinBars", "No value is better in general."),
        (["MinSL_Points"], values("MinSL_Points"), "MinSL_Points", "The EA skips a trade when its stop is closer than this."),
        (["CloseAtEndOfDay", "EndOfDayTime"], "on in 27: 21:00, 22:00 or 23:00", "EndOfDayTime / CloseAtEndOfDay", "Only {EOD} of the trades of the last month ended this way."),
    ]),
    ("No effect in these 32 presets", "Switched off, or made idle by another input.", [
        (["TP_Anticipation", "MinRewardRisk"], "idle", None, "They only matter with the previous-hump target. With a fixed target MinRewardRisk must not be above TP_RR, or the EA never trades."),
        (["UseStochTurnFilter", "StochTurnBars", "StochTurnHigh", "StochTurnLow"], "off", None, "The Stochastic turn filter is not used by the nine."),
        (["ScaleWithPrice", "ReferencePrice"], "off", None, "Stop distances stay in fixed dollars when the price moves."),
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


def lost_after_restart():
    """Share of the 32 presets' signals that a freshly started EA would miss with HumpWarmupBars = 200, and their number."""
    sig = sum(p["signals"] for w in WARM for p in w["presets"])
    return sum(p["missed_200"] for w in WARM for p in w["presets"]) / sig, sig


def warmup():
    miss = lambda n: sum(p.get(f"missed_{n}", 0) + p.get(f"extra_{n}", 0) for w in WARM for p in w["presets"])
    assert miss(3000) == 0 and miss(2000) == 0 and miss(200) > 0
    lost, sig = lost_after_restart()
    return f"Enough: after a restart all {sig:,} signals since 16 May would be the same. With 200, which the EA also accepts, {pc(lost)} of them would be lost."


def inputs_table():
    names = [n for _, _, rows in GROUPS for r in rows for n in r[0]]
    assert sorted(names) == sorted(AUDIT["nine_values"]) and len(names) == 68, set(AUDIT["nine_values"]) ^ set(names)
    eod = SET["exits"]["forward"]["end of day"]["share"]
    out = []
    for title, note, rows in GROUPS:
        out.append(f'<tbody><tr class="g"><th colspan="7">{title}' + (f"<span>{note}</span>" if note else "") + "</th></tr>")
        for nm, val, key, text in rows:
            text = warmup() if text == "WARMUP" else text.replace("{EOD}", pc(eod))
            alone, near = key if isinstance(key, tuple) else (key, key)
            a = f"{SPREAD[alone][0]:.2f}R" if alone in SPREAD else ""
            b = c = l = ""
            if near in STEP:
                x = [step(near, "calib"), step(near, "forward"), (step(near, "2023") + step(near, "2024")) / 2]
                b, l, c = (f'<span class="hot">{sg(v, 2)}</span>' if v <= -0.07 else sg(v, 2) for v in (round(v, 2) + 0.0 for v in x))
            n = lambda v, lab: f'<td class="n{"" if v else " e"}" data-l="{lab}">{v or "–"}</td>'
            code = "".join(f"<code>{k}</code>" for k in nm)
            out.append(f'<tr><td class="w">{code}</td><td class="w">{html.escape(val)}</td>{n(a, "By itself")}{n(b, "2025–26")}{n(l, "Last month")}{n(c, "2023–24")}<td class="w">{text}</td></tr>')
        out.append("</tbody>")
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
            old += cell(pf(pooled(keys, n)[0]), pooled(keys, n)[1] > 0, n) if r["symbol"] == "BTCUSD" else f'<td class="n" data-l="{n}">–</td>'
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


def first_bar_trades():
    """Trades of the last month that opened on the first bar of their preset's trading hours."""
    start = {(r["symbol"], r["key"]): r["session"][:5] for r in NINE}
    with open(os.path.join(ROOT, "research", "results", "tick", "forward2026", "account_nine", "positions_forward.csv"), encoding="utf-8") as f:
        return sum(r["entry_t"][11:16] == start[r["symbol"], r["key"]] for r in csv.DictReader(f))


def trailing_rows():
    out = []
    for n in ("calib", "picked", "forward"):
        a, b = SET["trailing"][n]["on"], SET["trailing"][n]["off"]
        out.append(f'<tr><td>{WHEN[n]}</td><td class="n" data-l="Net, on">{sg(a["net_r"], 0)}</td><td class="n" data-l="Net, off">{sg(b["net_r"], 0)}</td>'
                   f'<td class="n" data-l="Fall, on">{a["max_drawdown_r"]:.0f}R</td><td class="n" data-l="Fall, off">{b["max_drawdown_r"]:.0f}R</td></tr>')
    return "\n".join(out)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "research", "reports", "loma_input_review.html")
    f = BTC["the_nine_against_random"]["forward"]; gf = GOLD["the_nine_against_random"]["forward"]
    ov, acc, tot, one = SET["overlap"], SET["account"], SENS["total"]["BTCUSD"], BTC["pass_every_other_period"]
    sel = {r["group"]: r for r in BTC["selection"]["rows"]}
    most = max(ov[n]["most_open_same_direction"] for n in ("calib", "picked", "forward"))
    price = {"2023": "Bitcoin +103%", "2024": "Bitcoin +121%", "calib": "Bitcoin −16%", "picked": "Bitcoin −14%", "forward": "Bitcoin −35%"}
    gprice = {"picked": "Gold −14%", "forward": "Gold −5%"}
    skip = lambda eq: pc(acc["below_min_lot"][eq]["0.5"])
    # facts the fixed text relies on
    assert AUDIT["findings_by_step"] == {"FILE": 4, "EFFECT": 4} and sum(any("nine2026" in x for x in g) for g in AUDIT["same_setup"]) == 32
    assert one["presets"] == ["M10:ema:1"] and BTC["combinations"] + GOLD["combinations"] == 24000 and round(CTX["btc_change_pct"]) == -35
    assert f["trades"] + gf["trades"] == ov["forward"]["trades"] == CTX["all_real_trades"] and round(CTX["gold_change_pct"]) == -5
    assert CTX["wkend_net_r"] > 0.99 * (CTX["wkend_net_r"] + CTX["wkday_net_r"]) > 30     # all of the last month's Bitcoin profit
    assert CTX["wkday_2026_pf"] > CTX["wkend_2026_pf"]
    for n in ("calib", "picked", "forward"):
        assert 0.45 < SET["trailing"][n]["changed_share"] < 0.6, n
    k = BY_PRESET[("BTCUSD", "M10:ema:1")]; kt = next(r for r in NINE if r["key"] == "M10:ema:1" and r["symbol"] == "BTCUSD")
    assert float(kt["may_nov_2026_realistic_net_r"]) > 0 and float(kt["forward_realistic_net_r"]) > 0
    groups = [[q["key"] for q in NINE if q["combination"] == c] for c, r in COMBOS.items() if r["symbol"] == "BTCUSD"]
    lost = {n: sum(pooled(g, n)[1] < 0 for g in groups) for n in ("2023", "2024")}
    assert len(groups) == 8 and lost == {"2023": 8, "2024": 5} and sum(float(r["forward_realistic_net_r"]) > 0 for r in COMBOS.values()) == 7
    sec = load("random/seconds_check.json"); assert sec["combinations"] == 168
    d = dict(
        AXIS=axis(), RANGES=ranges(BTC, PER, price), RANGES_GOLD=ranges(GOLD, ["picked", "forward"], gprice), SHARES=shares(BTC, PER),
        SHARES_GOLD=shares(GOLD, ["picked", "forward"]), INPUTS=inputs_table(), PRESETS=presets_table(), TRAILING=trailing_rows(), LOST_200=pc(lost_after_restart()[0]), FIRST_BAR=first_bar_trades(),
        AGAINST=ov["picked"]["opened_against"] + ov["forward"]["opened_against"], AGAINST_N=f"{ov['picked']['trades'] + ov['forward']['trades']:,}",
        N_PRESETS=AUDIT["presets"], MOST=most, MOST_05=f"{0.5 * most:.1f}%", MOST_1=f"{most}%", TRADES=ov["forward"]["trades"], ENTRIES=ov["forward"]["distinct_entries"],
        F_R=sg(f["net_r"], 0), F_RANDOM_R=sg(f["random_net_r"], 0), F_GOOD=often(f["sets_as_good_net"]), M10_SHARE=pc(BTC["periods"]["forward"]["profitable_by_tf"]["M10"]),
        PF23=f"{tot['2023']['base_pf']:.2f}", PF24=f"{tot['2024']['base_pf']:.2f}", PF23_FREE=f"{tot['2023']['no_costs_pf']:.2f}", PF24_FREE=f"{tot['2024']['no_costs_pf']:.2f}",
        SKIP_2000=skip("2000"), SKIP_1000=skip("1000"), SKIP_500=skip("500"), COMM=pc(acc["gold_commission_share_of_risk"]),
        BEST_CAL=f"{sel['best 1%']['calib_pf']:.2f}", BEST_NEXT=f"{sel['best 1%']['picked_pf']:.2f}", BEST_24=f"{sel['best 1%']['2024_pf']:.2f}",
        ASM_CAL=f"{ASM['calib']['pf']:.2f}", ASM_NEXT=f"{ASM['picked']['pf']:.2f}", ALL5=BTC["all_periods"]["profitable_in_all"], ALL5_N=f"{BTC['all_periods']['counted']:,}",
        TRAIL_SPREAD=f"{SPREAD['TrailMode'][0]:.2f}R", ENG_1M=sg(f["net_r"] + gf["net_r"]), ENG_TICK=sg(CTX["all_real_net_r"]),
        SELLS_R=sg(CTX["sells_net_r"], 0), BUYS_R=sg(CTX["buys_net_r"], 0),
        ONE_LUCK=f"{10 * one['chance_of_at_least_one']:.0f} in 10", ONE_23=f"{k['2023_pf']:.2f}", ONE_24=f"{k['2024_pf']:.2f}", ONE_N=kt["forward_realistic_trades"],
        SEC_1M=f"{sec['periods']['forward']['pf_1m']:.2f}", SEC_1S=f"{sec['periods']['forward']['pf_1s']:.2f}",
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
