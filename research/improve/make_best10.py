"""The ten preset files of BEST10.md, their table and (with an output folder) the zip.
usage: make_best10.py          presets/best10_h1/btc and gold (*.set) and BEST10_PRESETS.csv, from research/results/best10
       make_best10.py zip DIR  DIR/Loma_Best10_H1_v1_35.zip with the EA, its include, the presets, the guide, the table and the trade lists
Needs numpy and pandas (make_v135_presets.py imports them). The settings come from picks.json (fixed before 2026 was opened), every other input is the EA's default."""
import csv, hashlib, json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(ROOT, "research"))
import make_v135_presets as MP
RES = os.path.join(ROOT, "research", "results", "best10"); DEST = os.path.join(ROOT, "presets", "best10_h1"); VER = MP.EA_VERSION
TF = {16388: "H4", 16408: "D1"}; NAME = {"BTCUSD": ("BTC", "Bitcoin", "btc", "BTCUSD", "GOLD"), "XAUUSD": ("Gold", "gold", "gold", "XAUUSD", "BTC")}
SPAN = {"BTCUSD": ("August 2017 to December 2025", "1 Jan to 16 Dec 2026"), "XAUUSD": ("March 2006 to December 2025", "2 Jan to 11 Dec 2026")}


def total(r):
    """sum of the results, from the average (4 decimals), so that it is rounded only once"""
    return r["average"] * r["trades"]


def words(x):
    """the settings of one preset in plain words"""
    big = f"MACD {x['MACD_Fast']}/{x['MACD_Slow']}; big hump {x['BigHumpMultiplier']:g}x the median of {x['BigHumpHistory']}, at least {x['BigHumpMinBars']} bars" + (f", Stochastic {x['Stoch_K']} at {x['StochLow']:g}/{x['StochHigh']:g}" if x["RequireStochLevel"] == "true" else "")
    top = f"at most {x['PullbackMaxRatio']:g}x the big hump" if x["PullbackMaxRatio"] <= x["TrendBreakRatio"] else f"less than {x['TrendBreakRatio']:g}x the big hump (TrendBreakRatio: there the EA ends the trend, so PullbackMaxRatio {x['PullbackMaxRatio']:g} is never reached)"
    return big + f"; pullback at least {x['PullbackMinBars']} bar{'s' if x['PullbackMinBars'] > 1 else ''} and {top}; " + (f"only in the direction of the {TF[x['HTF_Timeframe']]} EMA {x['HTF_EMA_Period']}" if x["UseHTFFilter"] == "true" else "no trend filter")


def rows():
    picks = json.load(open(os.path.join(RES, "picks.json"))); facts = json.load(open(os.path.join(RES, "facts_2026.json"))); out = []
    for sym, m in picks["markets"].items():
        chk = json.load(open(os.path.join(RES, f"check_{sym}.json"))); short, long, sub, code, other = NAME[sym]
        for a, c in zip(m["picks"], chk["picks"]):
            assert a["no"] == c["no"]; x = a["inputs"]; tail = TF[x["HTF_Timeframe"]] if x["UseHTFFilter"] == "true" else "NoFilter"
            out.append(dict(sym=sym, no=a["no"], x=x, c=c, five=chk["five"], pool=chk["pool"], f=facts, fine=json.load(open(os.path.join(RES, f"ticks_{sym}.json")))["five"], stem=f"Loma_{short}_H1_Best{a['no']}_Both_AllDay_{tail}", sub=sub, long=long, code=code, other=other))
    return out


def head(w):
    c, five, p, x = w["c"], w["five"], w["pool"], w["x"]; f = w["f"][w["sym"]]; btc = w["sym"] == "BTCUSD"; fmt = lambda r: f"{r['trades']} trades, {total(r):+.1f}R, profit factor {r['pf']:.2f}"
    end = w["f"]["weekends"]
    warn = (f"WARNING: the profit of the five came from trades opened on a Saturday or Sunday ({fmt(end['opened_on_weekends'])}). Trades opened on weekdays: {fmt(end['opened_on_weekdays'])}. Check that your broker quotes {w['code']} on weekends."
            if btc else f"WARNING: the profit of the five came from one move, all five bought on 19 January and sold on 29 January ({f['best_move']['sum']:+.1f}R). All other trades: {fmt(f['without_best_move'])}.")
    return [f"XAUUSD_Loma_TrendPullback v{VER} preset for {w['code']} only: DO NOT LOAD ON {w['other']}. Chart: H1 (1 hour).",
            f"Best ten, {w['long']} no. {w['no']} of 5: {words(x)}.",
            "Exit: no profit target (TP_RR 20 is far out of reach on purpose). Once a trade is 1R ahead, the stop follows 1R behind the best price. R = the amount risked.",
            f"Picked from 1,600 random settings on {SPAN[w['sym']][0]} only. The figures below are for 2026, which played no part in this pick. The 1-hour chart and the exit come from earlier tests that included 2026.",
            f"TEST {SPAN[w['sym']][1]} (one-minute prices, costs included): {fmt(c)}. The five {w['long']} presets together: {fmt(five)} ({w['fine']['pf']:.2f} on {'one-second prices' if btc else 'ticks from a second price source'}). All 1,600 settings: average {p['average']:+.2f}R a trade, profit factor {p['pf']:.2f}.",
            warn,
            "One year is not proof, and this preset has never run in MetaTrader: Strategy Tester and demo account only. Read START_HERE.md first.",
            f"Costs in the test: {'0.0286% of the price for spread and commission together (12 to 28 USD per Bitcoin in 2026) and 20% a year overnight' if btc else '0.03% of the price for spread and commission together (1.0 to 1.7 USD per ounce in 2026) and 6% a year overnight'}.",
            f"Distances in points follow the price (ScaleWithPrice, ReferencePrice {x['ReferencePrice']:g}). No trading hours, no weekend, end-of-day or time close, news filter off: as tested.",
            "Set CommissionPerLot to your round-trip commission per lot in the account's currency. RiskPercent=0.5 is per trade; several of the ten can be open at once."]


def write():
    w = rows(); inputs = [k for k, _ in MP.defaults()]
    for sub in ("btc", "gold"):
        os.makedirs(os.path.join(DEST, sub), exist_ok=True); [os.remove(os.path.join(DEST, sub, f)) for f in os.listdir(os.path.join(DEST, sub)) if f.startswith("Loma_") and f.endswith(".set")]
    with open(os.path.join(DEST, "BEST10_PRESETS.csv"), "w", newline="") as g:
        o = csv.writer(g, lineterminator="\n"); o.writerow(["file", "symbol", "number", "chart", "magic", "trade_comment", "settings", "test_period", "trades", "total_R", "average_R", "profit_factor", "won_percent", "largest_drop_R", "better_than_percent_of_1600_settings"])
        for a in w:
            MP.write_set(os.path.join(DEST, a["sub"], a["stem"] + ".set"), head(a), {k: str(v) for k, v in a["x"].items()}); c = a["c"]
            o.writerow([a["stem"], a["code"], a["no"], "H1", a["x"]["MagicNumber"], a["x"]["TradeComment"], words(a["x"]), SPAN[a["sym"]][1], c["trades"], f"{total(c):.1f}", f"{c['average']:.3f}", f"{c['pf']:.2f}", f"{c['won']:.1f}", f"{c['drop']:.1f}", f"{c['better_than']:.0f}"])
    print(len(w), "presets,", len(inputs), "inputs each")


def make_zip(folder):
    name = f"Loma_Best10_H1_v{VER.replace('.', '_')}"; z = os.path.join(folder, name + ".zip"); L = [("XAUUSD_Loma_TrendPullback.mq5", "MQL5/Experts/XAUUSD_Loma_TrendPullback.mq5"), ("EVK/MQL5/Include/EVK/EVK.mqh", "MQL5/Include/EVK/EVK.mqh"), ("presets/best10_h1/START_HERE.md", "START_HERE.md"), ("presets/best10_h1/BEST10_PRESETS.csv", "BEST10_PRESETS.csv")]
    for sub in ("btc", "gold"): L += [(f"presets/best10_h1/{sub}/{f}", f"MQL5/Presets/{f}") for f in sorted(os.listdir(os.path.join(DEST, sub))) if f.endswith(".set")]
    L += [(f"research/results/best10/trades_2026_{s}.csv", f"expected_trades/trades_2026_{s}.csv") for s in ("BTCUSD", "XAUUSD")]; assert len(L) == 16, len(L)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for src, dst in L: f.writestr(zipfile.ZipInfo(f"{name}/{dst}", (2026, 12, 25, 0, 0, 0)), open(os.path.join(ROOT, src), "rb").read(), zipfile.ZIP_DEFLATED)
    print(z, os.path.getsize(z), hashlib.sha256(open(z, "rb").read()).hexdigest())


if __name__ == "__main__":
    make_zip(sys.argv[2]) if sys.argv[1:2] == ["zip"] else write()
