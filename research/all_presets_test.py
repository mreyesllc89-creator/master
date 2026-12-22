#!/usr/bin/env python3
"""
All 158 Loma preset files in one test: the settings are read from the .set files themselves (preset_settings.csv of
preset_audit.py), not from the study's stored setups, and run through the same engine, prices and realistic costs as the 32
presets of the nine combinations (nine_sensitivity.py: one-minute bars; BTC 20 USD spread and an assumed overnight charge of
20% a year, gold VT's spread, 0.60 USD commission per ounce and 6% a year). Nothing is chosen here and no preset is changed.

Periods as in nine_sensitivity.py; gold prices are only at hand since 16 May 2026. What each family was chosen on (from the
headers of its files and the guides) is in CHOSEN: those periods are no test for it.

Two rules only the year-by-year presets (btc_wf) use are added here: the Stochastic turn filter (UseStochTurnFilter) and the
distances that follow the price (ScaleWithPrice). The news filter is not part of the test.

Usage (repository root; NUMBA_CACHE_DIR and PYTHONDONTWRITEBYTECODE=1 as for the replay):
  HUMP_SYMBOL=BTCUSD python3 research/all_presets_test.py run <folder of BTC one-minute zips from 2022> <out.json> [workers]
  HUMP_SYMBOL=XAUUSD python3 research/all_presets_test.py run span <out.json> [workers]                 # gold ticks as for tick_replay.py
  HUMP_SYMBOL=BTCUSD (or XAUUSD) python3 research/all_presets_test.py headers <zips, or span> <out.json>      # the figures written in the files' own
      headers (trailing15, btc and btc_wf; the study's costs, no overnight charge) against this test's run of the same files
  python3 research/all_presets_test.py report <btc.json> <gold.json> <nine/btc.json> <nine/gold.json> <headers_btc.json> <headers_gold.json> <out.json>
"""
import collections, csv, json, multiprocessing as mp, os, re, sys, time
import numpy as np, pandas as pd

os.environ.setdefault("HUMP_SPACE", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nine_sensitivity as N

SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "input_review", "presets", "preset_settings.csv")
TF = {"1": "M1", "2": "M2", "3": "M3", "5": "M5", "10": "M10", "15": "M15", "30": "M30", "16385": "H1", "16388": "H4", "16408": "D1"}
MODE = ["R", "atr", "percent", "profitlock", "step", "chandelier", "candles", "ema", "sma", "psar", "bollinger", "htfcandle", "pivots", "hump"]
#: family -> the periods its setups, its trailing system or its timeframe were chosen on
CHOSEN = {"presets": ["calib"], "presets/top10": ["calib"], "presets/trailing15/gold": ["calib", "picked"], "presets/best_trailing/gold": ["calib", "picked"],
          "presets/nine2026/gold": ["calib", "picked"], "presets/btc": ["calib", "picked"], "presets/btc_wf": ["2023", "2024", "calib", "picked"],
          "presets/btc_withdrawn": ["calib"], "presets/trailing15/btc": ["calib", "picked"], "presets/best_trailing/btc": ["calib", "picked"],
          "presets/nine2026/btc": ["calib", "picked"]}


def family(f):
    return f.rsplit("/", 1)[0]


def is_btc(f):
    return "BTC" in os.path.basename(f)


def minutes(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def params(r):
    """A preset file's inputs in the engine's names. Everything that the engine cannot do must stop the run."""
    import hump_engine as H
    on = lambda k: {"true": True, "false": False}[r[k].lower()]
    f = lambda k: float(r[k])
    assert on("AutoScalePoints"), r["file"]                             # so a point is 0.01 USD on both markets
    a, b = (minutes(r["TradingHoursStart"]), minutes(r["TradingHoursEnd"])) if on("UseTradingHours") else (0, 1440)
    session = [k for k, v in H.SESSIONS.items() if v == (a, b)]
    assert len(session) == 1 and int(r["Stoch_Slowing"]) == 1 and int(r["MACD_Signal"]) == 9, r["file"]
    assert int(r["TP_Mode"]) == 0 or f("MinRewardRisk") < f("TP_RR"), r["file"]    # else the EA's tick rounding would decide
    p = dict(tf=TF[r["TriggerTimeframe"]], macd=f"{int(r['MACD_Fast'])}-{int(r['MACD_Slow'])}", stoch_k=int(r["Stoch_K"]),
             stoch_lv=f"{int(f('StochLow'))}-{int(f('StochHigh'))}", hist=int(r["BigHumpHistory"]), big_mult=f("BigHumpMultiplier"), big_min_bars=int(r["BigHumpMinBars"]),
             stoch_req=int(on("RequireStochLevel")), break_ratio=f("TrendBreakRatio"), max_signals=int(r["MaxSignalsPerBigHump"]), trend_max_bars=int(r["TrendMaxBars"]),
             pb_min_bars=int(r["PullbackMinBars"]), pb_max_ratio=f("PullbackMaxRatio"), skip_big_pb=int(on("SkipBigPullback")), sides={0: 0, 1: -1, 2: 1}[int(r["TradeDirection"])],
             session=session[0], buf=f("SL_Buffer_Points") / 100, min_risk=f("MinSL_Points") / 100, max_risk=f("MaxSL_Points") / 100 or 1e9, tp_mode=int(r["TP_Mode"]),
             anticip=f("TP_Anticipation"), tp_rr=f("TP_RR"), min_rr=f("MinRewardRisk"), htf=TF[r["HTF_Timeframe"]] if on("UseHTFFilter") else "none", htf_ema=int(r["HTF_EMA_Period"]),
             max_hold=int(r["MaxHoldMinutes"]), eod=minutes(r["EndOfDayTime"]) if on("CloseAtEndOfDay") else -1, weekend_close=int(on("CloseBeforeWeekend")),
             weekend_min=minutes(r["WeekendCloseTime"]), max_spread=f("MaxSpread_Points") / 100, trail_kind=MODE[int(r["TrailMode"])], trail_start=f("TrailStartR"),
             trail_dist=f("TrailDistanceR"), trail_p=int(r["TrailParam"]))
    special = {}
    if on("UseStochTurnFilter"):
        special["turn"] = (int(r["StochTurnBars"]), f("StochTurnLow"), f("StochTurnHigh"))
    if on("ScaleWithPrice"):
        special["reference"] = f("ReferencePrice")
    return p, special


def turn_filter(mk, tf, sg, bars, low, high):
    """UseStochTurnFilter: Stochastic(7,1,7) of the trigger timeframe came from the extreme on one of the last bars and turned."""
    b = mk._tf[tf]["t"]; top, bot = b["high"].rolling(7).max(), b["low"].rolling(7).min()
    main = (100 * (b["close"] - bot) / (top - bot)).where(top > bot, 100.0).where(top.notna()); sig = main.rolling(7).mean().values
    hi, lo, m = main.rolling(bars).max().values, main.rolling(bars).min().values, main.values
    i = sg[:, 0].astype(np.int64)
    with np.errstate(invalid="ignore"):
        ok = np.where(sg[:, 1] < 0, (hi[i] >= high) & ((m[i] < sig[i]) | (m[i] < high)), (lo[i] <= low) & ((m[i] > sig[i]) | (m[i] > low)))
    return ok.astype(bool)


def run_special(mk, cfg, special):
    """The engine's run with the two extra rules: the turn filter on the signals, and distances x bid / ReferencePrice, one signal at a time."""
    K = N._G["K"]
    pr = K.prepare(mk, cfg); c = pr["c"]
    if "turn" in special and len(pr["sg"]):
        ok = turn_filter(mk, c["tf"], pr["sg"], *special["turn"]); pr = dict(pr, sg=np.ascontiguousarray(pr["sg"][ok]), er=np.ascontiguousarray(pr["er"][ok]))
    if "reference" not in special:
        return K.run_y(mk, pr)
    assert pr["tk"] == 1 or c["trail_start"] == 0                        # the other systems would also scale the trailing's buffer
    out, busy = [], -1
    for k in range(len(pr["sg"])):
        e = int(pr["er"][k])
        if e < 0 or e <= busy:
            continue
        s = float(mk.o[e] - mk.hs[e]) / special["reference"]
        one = K.run_y(mk, dict(pr, sg=pr["sg"][k:k + 1], er=pr["er"][k:k + 1], c=dict(c, buf=c["buf"] * s, min_risk=c["min_risk"] * s, max_risk=c["max_risk"] * s)))
        if len(one):
            busy = int(one.exit_row.iloc[0]); out.append(one)
    return pd.concat(out, ignore_index=True) if out else K.run_y(mk, dict(pr, sg=pr["sg"][:0], er=pr["er"][:0]))


def measure(p, special):
    """nine_sensitivity._measure for a preset file: per period trades, gross profit and gross loss in R, realistic costs; and the trades."""
    return N._measure(p, engine=(lambda mk, cfg: run_special(mk, cfg, special)) if special else None)


def _job(r):
    p, special = params(r)
    per, df = measure(p, special)
    t = df[["te", "tx", "side", "r_net"]].to_numpy(float) if len(df) else np.zeros((0, 4))
    return r["file"], dict(per=per, special=sorted(special)), t


def run(data, out, workers=4):
    t0 = time.time()
    rows = list(csv.DictReader(open(SETTINGS, encoding="utf-8")))
    import hump_engine as H
    btc = H.SYMBOL == "BTCUSD"; rows = [r for r in rows if is_btc(r["file"]) == btc]
    N.setup(data, params(next(r for r in rows if r["UseStochTurnFilter"].lower() == "false"))[0])
    rows.sort(key=lambda r: (r["UseStochTurnFilter"].lower() == "false", r["TriggerTimeframe"], r["MACD_Fast"]))
    with mp.get_context("fork").Pool(workers) as pool:
        res = pool.map(_job, rows, chunksize=1)
    d = dict(symbol=H.SYMBOL, periods=[n for n, _, _ in N._G["per"]], presets={f: x for f, x, _ in res})
    json.dump(d, open(out, "w"), indent=0)
    np.savez_compressed(os.path.splitext(out)[0] + "_trades.npz", **{f: t for f, _, t in res})
    print(f"{H.SYMBOL}: {len(res)} preset files ({time.time() - t0:.0f}s) -> {out}")


def headers(data, out):
    """The older files' headers hold the figures of the study that made them. This test's run of the same files, at that study's costs."""
    import hump_engine as H
    btc = H.SYMBOL == "BTCUSD"; root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rows = [r for r in csv.DictReader(open(SETTINGS, encoding="utf-8")) if is_btc(r["file"]) == btc and family(r["file"]) in ("presets/trailing15/btc", "presets/trailing15/gold", "presets/btc", "presets/btc_wf")]
    N.setup(data); mk = N._G["mk"]; N._G["rate"] = 0.0; N._G["mk0"] = None
    num = r"(\d+) trades,? PF (\d+\.\d+)"; res = []
    ms = lambda t: int(pd.Timestamp(t).value // 10**6)
    P = {n: (a, b) for n, a, b in N._G["per"]}
    for r in rows:
        h = "".join(x for x in open(os.path.join(root, r["file"]), encoding="latin-1") if x.startswith(";")); fam = family(r["file"]); find = lambda x: re.search(x, h).groups()
        if fam == "presets/btc_wf":
            mk.hs = 5.0 * mk.o / float(r["ReferencePrice"])              # 10 USD at the reference price
            v = find(f"2024: {num}, 2025: {num}, 2026: {num}")
            want = [(y, (ms(f"{y}-01-01"), ms(e)), *v[2 * i:2 * i + 2]) for i, (y, e) in enumerate((("2024", "2025-01-01"), ("2025", "2026-01-01"), ("2026", "2026-11-14 02:00")))]
        elif btc:
            mk.hs = np.full_like(mk.o, 5.0)                              # 10 USD
            if fam == "presets/btc":
                v = find(num)[:2], find(rf"never used to pick it\): {num}"), find(f"2024 {num}"), find(f"2023 {num}")
            else:
                v = find(num)[:2], find(f"this setup {num}, net"), find(f"2024: this setup {num}"), find(f"2023: this setup {num}")
            want = [(n, P[n], *x) for n, x in zip(("calib", "picked", "2024", "2023"), v)]
        else:                                                           # gold at VT's costs
            want = [("picked", P["picked"], *find(f"At VT Markets' costs .*? on the same months: this setup {num}"))]
        p, special = params(r); df = measure(p, special)[1]
        for n, (a, b), t, q in want:
            x = df.r_net.values[(df.te.values >= a) & (df.te.values < b)]; me = N.pf(float(x[x > 0].sum()), float(-x[x < 0].sum()))
            res.append(dict(file=r["file"], period=n, header=[int(t), float(q)], here=[len(x), round(me, 4)], same=bool(len(x) == int(t) and abs(me - float(q)) < 0.0101)))
    fam = collections.Counter((family(x["file"]), x["same"]) for x in res)
    d = dict(compared=len(res), same=sum(x["same"] for x in res), by_family={f: [fam[(f, True)], fam[(f, True)] + fam[(f, False)]] for f, _ in fam},
             other=[x for x in res if not x["same"]])
    json.dump(d, open(out, "w"), indent=0); print({k: v for k, v in d.items() if k != "other"}); [print("  ", x) for x in d["other"]]


def report(btc, gold, nine_btc, nine_gold, headers_btc, headers_gold, out):
    D = [json.load(open(btc)), json.load(open(gold))]
    allp = {f: dict(x["per"]) for d in D for f, x in d["presets"].items()}
    # the 32 presets read from their files must give exactly what the stored setups gave
    key = lambda per: json.dumps({n: [v[0], round(v[1], 6), round(v[2], 6)] for n, v in per.items()})
    stored = collections.Counter(key(r["per"]) for p in (nine_btc, nine_gold) for r in json.load(open(p))["rows"] if r["input"] == "base")
    assert collections.Counter(key(x) for f, x in allp.items() if "/nine2026/" in f) == stored and sum(stored.values()) == 32, "the 32 presets differ from the stored run"
    fam = collections.defaultdict(list); again = {f for g in json.load(open(os.path.join(os.path.dirname(SETTINGS), "preset_audit.json")))["same_setup"] for f in g[1:]}
    for f in allp:
        fam[family(f)].append(f)

    def pooled(fs, chosen=()):
        per = {}
        for n in allp[fs[0]]:
            v = np.array([allp[f][n] for f in fs], float); t = v.sum(0)
            per[n] = dict(trades=int(t[0]), pf=N.pf(t[1], t[2]), net_r=float(t[1] - t[2]), made_money=int((v[:, 1] > v[:, 2]).sum()), chosen_on=n in chosen)
        return dict(presets=len(fs), periods=per)
    res = {g: pooled(sorted(fs), CHOSEN[g]) for g, fs in sorted(fam.items())}
    one = {m: pooled(sorted(f for f in allp if is_btc(f) == (m == "BTCUSD") and f not in again)) for m in ("BTCUSD", "XAUUSD")}
    every = sorted(f for f, x in allp.items() if f not in again and is_btc(f) and all(v[1] > v[2] for v in x.values()))
    H_ = [json.load(open(p)) for p in (headers_btc, headers_gold)]; other = sorted((x for h in H_ for x in h["other"]), key=lambda x: -abs(x["header"][1] - x["here"][1]))
    d = dict(files=len(allp), different_setups=len(allp) - len(again), families=res, different=one, btc_setups_with_a_gain_in_every_period=every,
             header_figures=dict(compared=sum(h["compared"] for h in H_), same=sum(h["same"] for h in H_), by_family={k: v for h in H_ for k, v in h["by_family"].items()},
                                 within_010=sum(abs(x["header"][1] - x["here"][1]) <= 0.10 for x in other), other=other),
             by_preset={f: {n: [v[0], round(v[1], 4), round(v[2], 4)] for n, v in allp[f].items()} for f in sorted(allp)})
    json.dump(d, open(out, "w"), separators=(",", ":"))
    for g, x in list(res.items()) + [(f"{m}, each setup once", v) for m, v in one.items()]:
        print(f"{g:28s} {x['presets']:3d}  " + "  ".join(f"{n} {v['pf']:.2f}{'*' if v['chosen_on'] else ' '}({v['trades']}, {v['net_r']:+.1f}R, {v['made_money']}/{x['presets']})" for n, v in x["periods"].items()))
    print(d["files"], "files,", d["different_setups"], "different setups; figures in the headers:", {k: v for k, v in d["header_figures"].items() if k != "other"}); print("Bitcoin setups with a gain in every period:", every)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 4)
    elif len(sys.argv) == 4 and sys.argv[1] == "headers":
        headers(*sys.argv[2:4])
    elif len(sys.argv) == 9 and sys.argv[1] == "report":
        report(*sys.argv[2:9])
    else:
        sys.exit(__doc__)
