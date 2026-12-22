#!/usr/bin/env python3
"""
Audit of every Loma preset (.set) against the EA's own source: XAUUSD_Loma_TrendPullback.mq5 (v1.35, 68 inputs).

The inputs, their types, defaults and enum values are read from the .mq5, so nothing is typed in here twice. Each preset is
checked in five steps; a line is written for every finding:

  FILE      readable text, no duplicate, unknown or missing input. A missing input matters: MetaTrader's Load keeps the value
            that the Inputs tab showed before, so the result depends on what was loaded earlier.
  TYPE      every value parses as its input's type (bool, int, double, HH:MM text, enum member).
  ONINIT    the EA's own OnInit and TrailInputsOK rules (the EA would refuse to start).
  SILENT    settings that the EA accepts and that then never trade, or skip trades at random:
              TP_FIXED_RR with TP_RR < MinRewardRisk (no trade can pass) or equal to it (tick rounding decides),
              MaxSL_Points > 0 below MinSL_Points, an empty trading window (start = end), Stochastic levels no value can reach.
  EFFECT    inputs that cannot do anything in this combination (listed, not an error), and a trailing stop that cannot start
            before the fixed target (R-based systems with TrailStartR >= TP_RR).
  NAME      the file name's symbol, timeframe, trailing system, direction, session and trend filter equal the settings.

Across files: magic numbers used twice, the same setup under several names (all inputs that change trades equal), and the
values of the folder's CSV table against the .set files (nine2026: direction, session, target, minimum reward, risk, hold
time, end of day, magic number, trail mode and parameter).

Usage (repository root):  python3 -I research/preset_audit.py [out_dir]
  -> <out_dir>/preset_audit.json, preset_audit.csv (one line per finding) and preset_settings.csv (every preset, every input);
     default research/results/input_review/presets. Standard library only.
"""
import collections, csv, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EA = os.path.join(ROOT, "XAUUSD_Loma_TrendPullback.mq5")
TF_MIN = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 10: 10, 12: 12, 15: 15, 20: 20, 30: 30, 16385: 60, 16386: 120, 16387: 180, 16388: 240,
          16390: 360, 16392: 480, 16396: 720, 16408: 1440, 32769: 10080, 49153: 43200}
TF_NAME = {1: "M1", 2: "M2", 3: "M3", 5: "M5", 10: "M10", 15: "M15", 30: "M30", 16385: "H1", 16388: "H4", 16408: "D1"}
PERIOD = {"PERIOD_M1": 1, "PERIOD_M2": 2, "PERIOD_M5": 5, "PERIOD_M10": 10, "PERIOD_M15": 15, "PERIOD_M30": 30, "PERIOD_H1": 16385,
          "PERIOD_H4": 16388, "PERIOD_D1": 16408}
MODE = {"RISK": 0, "ATRentry": 1, "Percent": 2, "ProfitLock": 3, "Step": 4, "Chandelier": 5, "Candles": 6, "EMA": 7, "SMA": 8, "PSAR": 9,
        "Bollinger": 10, "HTFcandle": 11, "Pivots": 12, "Hump": 13}
LEVEL = set(range(6, 14))
#: inputs that do not change which trades are made or how they end (sizing, texts, drawing, logging)
NO_TRADE_EFFECT = {"MagicNumber", "TradeComment", "VerboseLog", "ShowLevels", "ShowStatusPanel", "MarkSignals", "ShowHumpLabels", "RiskPercent",
                   "MaxLotSize", "SkipIfBelowMinLot", "CommissionPerLot"}


# ----------------------------------------------------------------------------- the EA's inputs
def ea_inputs():
    src = open(EA, encoding="utf-8").read()
    enums = {}
    for m in re.finditer(r"enum\s+(\w+)\s*\{(.*?)\};", src, re.S):
        body = re.sub(r"//[^\n]*", "", m.group(2))
        enums[m.group(1)] = {k: int(v) for k, v in re.findall(r"(\w+)\s*=\s*(\d+)", body)}
    out = collections.OrderedDict()
    group = ""
    for line in src.splitlines():
        g = re.match(r'input group\s+"=== (.*?) ==="', line)
        if g:
            group = g.group(1)
            continue
        m = re.match(r"input\s+(\w+)\s+(\w+)\s*=\s*([^;]+);", line)
        if m:
            typ, name, default = m.group(1), m.group(2), m.group(3).strip()
            if typ in enums:
                default = str(enums[typ][default])
            elif typ == "ENUM_TIMEFRAMES":
                default = str(PERIOD[default])
            out[name] = dict(type=typ, default=default.strip('"'), group=group, enum=sorted(enums[typ].values()) if typ in enums else None)
    return out


def parse_value(inp, raw):
    """The value as the input's type; ValueError when it is not one."""
    t = inp["type"]
    if t == "bool":
        if raw.lower() not in ("true", "false", "1", "0"):
            raise ValueError(f"not a bool: {raw}")
        return raw.lower() in ("true", "1")
    if t in ("int", "ulong", "uint", "long"):
        v = int(raw)
        if t[0] == "u" and v < 0:
            raise ValueError("negative")
        return v
    if t == "double":
        return float(raw)
    if t == "ENUM_TIMEFRAMES":
        v = int(raw)
        if v not in TF_MIN:
            raise ValueError(f"not a timeframe: {raw}")
        return v
    if inp["enum"] is not None:
        v = int(raw)
        if v not in inp["enum"]:
            raise ValueError(f"not a member of {t}: {raw}")
        return v
    return raw


def hhmm(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s.strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


# ----------------------------------------------------------------------------- one preset
def read_set(path):
    raw = open(path, "rb").read()
    for enc in ("utf-16", "utf-8-sig"):
        if enc == "utf-16" and raw[:2] not in (b"\xff\xfe", b"\xfe\xff"):
            continue
        text = raw.decode(enc)
        break
    kv = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith(";"):
            continue
        k, _, v = line.partition("=")
        kv.append((k.strip(), v.split("||")[0].strip()))                  # optimizer fields, if any, follow ||
    return text, kv


def oninit(p):
    """The EA's OnInit and TrailInputsOK rules; one text per rule the settings break."""
    e = []
    if not 0 < p["RiskPercent"] <= 5: e.append("RiskPercent must be in (0, 5]")
    if p["MACD_Fast"] >= p["MACD_Slow"]: e.append("MACD_Fast must be < MACD_Slow")
    if p["BigHumpHistory"] < 5 or p["BigHumpMultiplier"] <= 0 or p["BigHumpMinBars"] < 1: e.append("big hump inputs")
    if p["PullbackMinBars"] < 1 or p["PullbackMaxRatio"] <= 0 or p["TrendBreakRatio"] <= 0 or p["MaxSignalsPerBigHump"] < 1 or p["TrendMaxBars"] < 1:
        e.append("pullback / trend inputs must be positive")
    if p["HumpWarmupBars"] < 200: e.append("HumpWarmupBars must be >= 200")
    if not 0 <= p["TP_Anticipation"] < 1: e.append("TP_Anticipation must be in [0, 1)")
    if p["TP_Mode"] == 1 and p["TP_RR"] <= 0: e.append("TP_RR must be > 0")
    m, st, di, pa = p["TrailMode"], p["TrailStartR"], p["TrailDistanceR"], p["TrailParam"]
    if m == 0:
        if st > 0 and di <= 0: e.append("TrailDistanceR must be > 0")
    else:
        trig = TF_MIN[p["TriggerTimeframe"]]
        if st < 0: e.append("TrailStartR must be >= 0")
        if m in (1, 2, 3, 4) and st <= 0: e.append("TrailStartR must be > 0 with this TrailMode")
        if m in (1, 2, 5) and di <= 0: e.append("TrailDistanceR must be > 0 with this TrailMode")
        if m == 3 and not 0 <= di <= 1: e.append("PROFIT_LOCK share must be in [0, 1]")
        if m in (6, 7, 8) and not 1 <= pa <= 1000: e.append("TrailParam must be 1 .. 1000")
        if m == 12 and not 1 <= pa <= 100: e.append("TrailParam must be 1 .. 100")
        if m == 9 and not 0 <= pa <= 2: e.append("TrailParam must be 0 .. 2")
        if m == 10 and not 0 <= pa <= 1: e.append("TrailParam must be 0 .. 1")
        if m == 11 and (pa not in (15, 30, 60, 240) or pa <= trig or pa % trig): e.append("TrailParam: candle minutes")
    if p["UseStochTurnFilter"] and (not 1 <= p["StochTurnBars"] <= 1000 or p["StochTurnLow"] < 0 or p["StochTurnHigh"] > 100): e.append("turn filter")
    if p["ScaleWithPrice"] and p["ReferencePrice"] <= 0: e.append("ScaleWithPrice needs ReferencePrice")
    if p["UseTradingHours"] and None in (hhmm(p["TradingHoursStart"]), hhmm(p["TradingHoursEnd"])): e.append("TradingHours HH:MM")
    if p["CloseBeforeWeekend"] and hhmm(p["WeekendCloseTime"]) is None: e.append("WeekendCloseTime HH:MM")
    if p["MaxHoldMinutes"] < 0: e.append("MaxHoldMinutes must be >= 0")
    if p["CloseAtEndOfDay"] and hhmm(p["EndOfDayTime"]) is None: e.append("EndOfDayTime HH:MM")
    if p["UseHTFFilter"] and (TF_MIN[p["HTF_Timeframe"]] <= TF_MIN[p["TriggerTimeframe"]] or p["HTF_Timeframe"] == 49153): e.append("HTF_Timeframe")
    return e


def silent(p):
    """Settings the EA accepts without a word and that then never trade, or skip trades at random."""
    e = []
    if p["TP_Mode"] == 1 and p["TP_RR"] < p["MinRewardRisk"] - 1e-12:
        e.append(f"never trades: TP_RR {p['TP_RR']} < MinRewardRisk {p['MinRewardRisk']}")
    if p["TP_Mode"] == 1 and abs(p["TP_RR"] - p["MinRewardRisk"]) <= 1e-12:
        e.append(f"skips trades at random: TP_RR = MinRewardRisk = {p['TP_RR']} (tick rounding decides)")
    if 0 < p["MaxSL_Points"] < p["MinSL_Points"]:
        e.append("never trades: MaxSL_Points below MinSL_Points")
    if p["UseTradingHours"] and hhmm(p["TradingHoursStart"]) == hhmm(p["TradingHoursEnd"]):
        e.append("never trades: trading window is empty (start = end)")
    if p["RequireStochLevel"] and (p["StochLow"] < 0 or p["StochHigh"] > 100):
        e.append("a big hump can never qualify: Stochastic level out of 0 .. 100")
    if p["MaxSpread_Points"] < 1:
        e.append("never trades: MaxSpread_Points below 1")
    return e


def inert(p):
    """Inputs that cannot have an effect in this combination."""
    m = p["TrailMode"]
    out = []
    trailing_on = m != 0 or p["TrailStartR"] > 0
    if not p["RequireStochLevel"]: out += ["StochLow", "StochHigh", "Stoch_K", "Stoch_Slowing"]
    out.append("Stoch_D")                                             # only the %K line of this handle is read
    if p["TP_Mode"] == 1:
        out.append("TP_Anticipation")
        if p["TP_RR"] > p["MinRewardRisk"]: out.append("MinRewardRisk")   # the reward is always TP_RR times the risk
    else: out.append("TP_RR")
    if not p["UseHTFFilter"]: out += ["HTF_Timeframe", "HTF_EMA_Period"]
    if not p["UseStochTurnFilter"]: out += ["StochTurnBars", "StochTurnHigh", "StochTurnLow"]
    if not p["ScaleWithPrice"]: out.append("ReferencePrice")
    if not trailing_on: out += ["TrailDistanceR", "TrailStep_Points", "TrailParam"]
    else:
        if m not in (0, 4): out.append("TrailStep_Points")
        if m == 4 or m in LEVEL: out.append("TrailDistanceR")
        if m not in (6, 7, 8, 9, 10, 11, 12): out.append("TrailParam")
    if not p["UseTradingHours"]: out += ["TradingHoursStart", "TradingHoursEnd"]
    if not p["CloseBeforeWeekend"]: out.append("WeekendCloseTime")
    if not p["UseNewsFilter"]: out += ["NewsCurrency", "NewsWindowMinutes"]
    if not p["CloseAtEndOfDay"]: out.append("EndOfDayTime")
    if p["MaxLotSize"] <= 0: out.append("MaxLotSize")
    return out


def trail_start_r(p):
    """The profit in R at which the trailing can start, for the systems whose start is written in R; None otherwise."""
    m = p["TrailMode"]
    if m in (1, 2):
        return None                                                   # in ATR or in percent of the price
    return p["TrailStartR"]


NAME_RE = re.compile(r"Loma_(?:(?P<fam>N9_\d|BT|T15|WF)_)?(?:Top\d+_)?(?P<sym>BTC\d*|Gold)_(?P<tf>[MH]\d+)_(?P<rest>.+)$")


def name_check(stem, p):
    e = []
    m = NAME_RE.match(stem)
    if not m:
        return ["file name not in the usual form"]
    sym = "BTC" if m["sym"].startswith("BTC") else "Gold"
    if (p["MaxSpread_Points"] >= 500) != (sym == "BTC"):
        e.append(f"named {sym}, MaxSpread_Points {p['MaxSpread_Points']}")
    if TF_NAME.get(p["TriggerTimeframe"]) != m["tf"]:
        e.append(f"named {m['tf']}, TriggerTimeframe {TF_NAME.get(p['TriggerTimeframe'])}")
    rest = m["rest"].split("_")
    for r in rest:
        if r in MODE and p["TrailMode"] != MODE[r]:
            e.append(f"named {r}, TrailMode {p['TrailMode']}")
    d = [r for r in rest if r in ("Both", "Sell", "Buy")]
    if d and {"Both": 0, "Sell": 1, "Buy": 2}[d[0]] != p["TradeDirection"]:
        e.append(f"named {d[0]}, TradeDirection {p['TradeDirection']}")
    ses = [r for r in rest if re.fullmatch(r"\d{4}-\d{4}|AllDay|London|NY", r)]
    if ses:
        s = ses[0]
        if s == "AllDay" and p["UseTradingHours"]:
            e.append("named AllDay, UseTradingHours true")
        if re.fullmatch(r"\d{4}-\d{4}", s):
            want = f"{s[:2]}:{s[2:4]}-{s[5:7]}:{s[7:]}"
            have = f"{p['TradingHoursStart']}-{p['TradingHoursEnd']}" if p["UseTradingHours"] else "all day"
            if want != have:
                e.append(f"named {want}, hours {have}")
    tail = rest[-1]
    if tail == "NoFilter" and p["UseHTFFilter"]:
        e.append("named NoFilter, UseHTFFilter true")
    if re.fullmatch(r"M15|M30|H1|H4|D1", tail) and (not p["UseHTFFilter"] or TF_NAME.get(p["HTF_Timeframe"]) != tail):
        e.append(f"named {tail}, trend filter {TF_NAME.get(p['HTF_Timeframe']) if p['UseHTFFilter'] else 'off'}")
    return e


# ----------------------------------------------------------------------------- the audit
def canon(p, defaults):
    """The settings that decide the trades, inert inputs left out: equal tuples = the same setup."""
    skip = set(inert(p)) | NO_TRADE_EFFECT
    return tuple((k, p[k]) for k in defaults if k not in skip and k in p)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "research", "results", "input_review", "presets")
    os.makedirs(out_dir, exist_ok=True)
    inp = ea_inputs()
    assert len(inp) == 68, f"{len(inp)} inputs parsed from the EA, 68 expected"
    files = sorted(f for f in glob.glob(os.path.join(ROOT, "presets", "**", "*.set"), recursive=True) if os.path.basename(f).startswith("Loma_"))
    finds, P, fam = [], {}, collections.Counter()
    defaults = collections.OrderedDict((k, parse_value(v, v["default"])) for k, v in inp.items())

    def add(f, step, text):
        finds.append(dict(file=os.path.relpath(f, ROOT), step=step, finding=text))
    for t in oninit(defaults) + silent(defaults):
        add(EA, "DEFAULTS", t)
    for f in files:
        fam[os.path.relpath(os.path.dirname(f), os.path.join(ROOT, "presets"))] += 1
        text, kv = read_set(f)
        names = [k for k, _ in kv]
        dup = [k for k, n in collections.Counter(names).items() if n > 1]
        if dup: add(f, "FILE", "input twice: " + ", ".join(dup))
        unk = [k for k in names if k not in inp]
        if unk: add(f, "FILE", "unknown input: " + ", ".join(unk))
        mis = [k for k in inp if k not in names]
        if mis: add(f, "FILE", f"{len(mis)} inputs missing (MetaTrader keeps the value shown before): " + ", ".join(mis))
        p = collections.OrderedDict(defaults)
        bad = False
        for k, v in kv:
            if k in inp:
                try:
                    p[k] = parse_value(inp[k], v)
                except ValueError as err:
                    add(f, "TYPE", f"{k}={v}: {err}"); bad = True
        if bad:
            continue
        P[f] = p
        for t in oninit(p): add(f, "ONINIT", t)
        for t in silent(p): add(f, "SILENT", t)
        s = trail_start_r(p)
        if p["TP_Mode"] == 1 and s is not None and s >= p["TP_RR"]:
            add(f, "EFFECT", f"the trailing cannot start before the target: TrailStartR {s} >= TP_RR {p['TP_RR']}")
        for t in name_check(os.path.splitext(os.path.basename(f))[0], p): add(f, "NAME", t)
    # across files
    by_magic, by_setup = collections.defaultdict(list), collections.defaultdict(list)
    for f, p in P.items():
        by_magic[p["MagicNumber"]].append(os.path.relpath(f, ROOT))
        by_setup[canon(p, defaults)].append(os.path.relpath(f, ROOT))
    for m, fs in sorted(by_magic.items()):
        if len(fs) > 1:
            for f in fs: finds.append(dict(file=f, step="MAGIC", finding=f"magic number {m} also in " + ", ".join(x for x in fs if x != f)))
        if m == defaults["MagicNumber"]:
            for f in fs: finds.append(dict(file=f, step="MAGIC", finding="uses the EA's default magic number"))
    dups = [fs for fs in by_setup.values() if len(fs) > 1]
    # the table of the nine against its presets
    table = os.path.join(ROOT, "presets", "nine2026", "NINE_PRESETS.csv")
    rows = list(csv.DictReader(open(table, encoding="utf-8")))
    seen = 0
    for r in rows:
        f = [x for x in P if os.path.splitext(os.path.basename(x))[0] == r["file"]]
        if len(f) != 1:
            finds.append(dict(file=r["file"], step="TABLE", finding="in NINE_PRESETS.csv, no such preset")); continue
        p, f = P[f[0]], f[0]; seen += 1
        want = dict(direction={0: "both", 1: "sell", 2: "buy"}[p["TradeDirection"]],
                    session=f"{p['TradingHoursStart']}-{p['TradingHoursEnd']}" if p["UseTradingHours"] else "all day",
                    trend_filter=f"{TF_NAME[p['HTF_Timeframe']]} EMA {p['HTF_EMA_Period']}" if p["UseHTFFilter"] else "none",
                    target=f"{p['TP_RR']:g}R" if p["TP_Mode"] == 1 else "previous hump", min_reward_risk=p["MinRewardRisk"], risk_percent=p["RiskPercent"],
                    max_hold_minutes=p["MaxHoldMinutes"], end_of_day_close=p["EndOfDayTime"] if p["CloseAtEndOfDay"] else "", magic=p["MagicNumber"],
                    trail_mode=p["TrailMode"], trail_param=p["TrailParam"], trade_comment=p["TradeComment"])
        for k, v in want.items():
            have = r[k]
            same = abs(float(have or 0) - float(v)) < 1e-9 if isinstance(v, (int, float)) else have.strip().lower() == str(v).lower()
            if not same: add(f, "TABLE", f"{k}: table {have!r}, preset {v!r}")
    # what the nine's 32 presets hold, input by input
    nine = {f: p for f, p in P.items() if "nine2026" in f}
    values = {k: collections.Counter(str(p[k]) for p in nine.values()) for k in inp}
    inert_nine = collections.Counter(k for p in nine.values() for k in inert(p))
    with open(os.path.join(out_dir, "preset_settings.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["file"] + list(inp))
        for f, p in P.items(): w.writerow([os.path.relpath(f, ROOT)] + [p[k] for k in inp])
    with open(os.path.join(out_dir, "preset_audit.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["file", "step", "finding"], lineterminator="\n"); w.writeheader(); w.writerows(finds)
    res = dict(ea=os.path.basename(EA), inputs=len(inp), presets=len(files), parsed=len(P), families=dict(fam),
               findings_by_step=dict(collections.Counter(x["step"] for x in finds)), findings=finds,
               same_setup_groups=len(dups), same_setup=dups, nine_table_rows_checked=seen,
               nine_values={k: dict(v) for k, v in values.items()}, nine_inert=dict(inert_nine))
    json.dump(res, open(os.path.join(out_dir, "preset_audit.json"), "w"), indent=1)
    print(f"{len(files)} presets, {len(inp)} inputs, {len(finds)} findings:", dict(collections.Counter(x["step"] for x in finds)))
    print("families:", dict(fam))
    for (step, text), n in collections.Counter((x["step"], re.sub(r" also in .*", " also in ...", x["finding"])) for x in finds).most_common():
        print(f"  {n:3d} x {step}: {text[:200]}")
    print(f"the same setup under several names: {len(dups)} groups")
    return res


if __name__ == "__main__":
    main()
