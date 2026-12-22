#!/usr/bin/env python3
"""
The nine combinations' 32 presets as one set: what ends the trades, what the trailing stop adds, and how much the presets repeat
each other. Read from the stored one-second / tick replays at realistic costs (fwd_test_9.py); nothing is chosen here.

  exits      trades and R by the way they ended
  trailing   the 28 BTC presets with their trailing stop against the same presets with TrailMode off (nine_sensitivity.py variants,
             replayed by tick_replay.py): the trades both take, how many the trailing stop ends differently, R of both
  overlap    distinct entries, presets per entry, positions and risk open at once, same-direction share, trades opened while
             another preset held the opposite position in that market, average correlation of the presets' daily results
  account    how many of the BTC trades since 16 May 2026 (and in the last month alone, at 0.5% risk) would need less than 0.01 lot (1 BTC per
             lot is an assumption), by equity: the EA skips them; gold: the same at 0.5% risk where a lot is 100 ounces (0.01 lot = 1 ounce), and
             0.60 USD commission per ounce (per lot at VT) as a share of the trade's risk. The worst and best days of the 32 presets together
  sides_forward   the last month's sells and buys, per market
  first_bar  trades that opened on the first bar of their preset's trading hours: the EA would miss them on a PC whose clock runs slow
             (SessionOK() asks TimeTradeServer(), the terminal's own estimate)
Drawdown: the deepest fall of the summed R (every trade 1R of risk), by exit time.

Usage (repository root): python3 research/nine_set_review.py <btc20 replay dir> <gold replay dir> <changed-setups replay dir> <out.json>
"""
import csv, json, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
import fwd_test_9 as F

NAME = dict(calibration="calib", unseen="picked", forward="forward")
WHY = {1: "stop", 2: "target", 3: "stop", 4: "max hold", 5: "end of day", 6: "Friday close", 7: "still open"}   # 3: the EA closes at market when
                                                                       # the price is already through the new trailing stop


def dd(t):
    s = t.sort_values(["exit_ms", "key"]).r.cumsum().values
    return float((np.maximum.accumulate(np.concatenate([[0.0], s]))[1:] - s).max()) if len(s) else 0.0


def stat(t):
    return dict(trades=len(t), pf=F.pf(t.r), net_r=float(t.r.sum()), win_pct=float(100 * (t.r > 0).mean()), avg_win=float(t.r[t.r > 0].mean()),
                avg_loss=float(t.r[t.r < 0].mean()), max_drawdown_r=dd(t))


def against(t):
    """Trades that opened while another preset had the opposite position open in the same market."""
    n = 0
    for _, q in t.groupby("symbol"):
        e, x, s = q.entry_ms.values, q.exit_ms.values, q.side.values
        n += sum(bool(np.any((e <= a) & (x > a) & (s != d))) for a, d in zip(e, s))
    return n


def main(btc, gold, changed, out):
    b = F.with_swap(F.load(btc, "BTCUSD", 10.0).query("model == 'vt'"), F.SWAP_BTC, False)
    g = F.with_swap(F.load(gold, "XAUUSD").query("model == 'vt'"), F.SWAP_GOLD, True)
    v = F.with_swap(F.load(changed, "BTCUSD", 10.0).query("model == 'vt'"), F.SWAP_BTC, False)
    v = v[v.key.str.contains("|trail_off|", regex=False)].copy(); v["key"] = v.key.str.split("|").str[0]
    assert v.key.nunique() == b.key.nunique() == 28
    res = dict(exits={}, trailing={}, overlap={})
    for p, n in NAME.items():
        t = pd.concat([x for x in (b[b.period == p], g[g.period == p]) if len(x)])
        t = t.assign(why=t.reason.map(WHY))
        # a stop that was moved: closed better than the initial stop less the costs
        t.loc[(t.why == "stop") & (t.r > -0.95), "why"] = "moved stop"
        e = t.groupby("why").r.agg(["size", "sum", "mean"])
        res["exits"][n] = {k: dict(trades=int(r["size"]), share=float(r["size"] / len(t)), net_r=float(r["sum"]), avg_r=float(r["mean"])) for k, r in e.iterrows()}
        x, y = b[b.period == p], v[v.period == p]
        j = x.merge(y, on=["key", "entry_ms", "side"], suffixes=("", "_off"))
        ch = (j.exit_ms != j.exit_ms_off) | ((j.r - j.r_off).abs() > 1e-9)
        res["trailing"][n] = dict(on=stat(x), off=stat(y), both=len(j), changed=int(ch.sum()), changed_share=float(ch.mean()),
                                  changed_r_on=float(j.r[ch].sum()), changed_r_off=float(j.r_off[ch].sum()),
                                  saved=int((ch & (j.r > j.r_off)).sum()), cut_short=int((ch & (j.r < j.r_off)).sum()),
                                  saved_r=float((j.r - j.r_off)[ch & (j.r > j.r_off)].sum()), cut_short_r=float((j.r - j.r_off)[ch & (j.r < j.r_off)].sum()),
                                  by_preset_better=int(sum(x[x.key == k].r.sum() > y[y.key == k].r.sum() for k in b.key.unique())))
        # overlap (all 32 presets)
        ent = t.groupby(["symbol", "entry_ms", "side"]).agg(n=("r", "size"), r=("r", "sum"))
        ev = sorted([(a, 1, s) for a, s in zip(t.entry_ms, t.side)] + [(a, 0, s) for a, s in zip(t.exit_ms, t.side)])   # exits first
        o = {1: 0, -1: 0}; top = same = 0; when = None
        for ms, k, s in ev:
            o[int(s)] += 1 if k else -1
            if sum(o.values()) > top: top, when = sum(o.values()), ms
            same = max(same, *o.values())
        day = t.assign(d=t.exit_ms // 86400000).pivot_table(index="d", columns=t.symbol + " " + t.key, values="r", aggfunc="sum").fillna(0.0)
        c = day.corr().values; iu = np.triu_indices(len(c), 1); rho = float(np.nanmean(c[iu])); m = day.shape[1]
        res["overlap"][n] = dict(trades=len(t), distinct_entries=len(ent), shared_entries=int((ent.n > 1).sum()), trades_on_shared=int(ent.n[ent.n > 1].sum()),
                                 r_on_shared=float(ent.r[ent.n > 1].sum()), r_on_single=float(ent.r[ent.n == 1].sum()), most_presets_on_one_entry=int(ent.n.max()),
                                 most_open=int(top), most_open_at=str(pd.Timestamp(when, unit="ms")), most_open_same_direction=int(same), opened_against=against(t),
                                 presets=m, average_daily_correlation=rho, independent_presets=float(m / (1 + (m - 1) * max(rho, 0.0))))
    t = b[b.period.isin(["unseen", "forward"])]
    res["account"] = dict(contract_btc=1, min_lot=0.01, trades=len(t), median_risk_usd_per_btc=float(t.risk.median()),
                          below_min_lot={str(eq): {str(pct): float((eq * pct / 100 / t.risk < 0.01).mean()) for pct in (0.1, 0.5, 1.0)}
                                         for eq in (300, 500, 1000, 2000, 3000, 5000, 10000, 25000)},
                          below_min_lot_forward={str(eq): float((eq * 0.5 / 100 / t.risk[t.period == "forward"] < 0.01).mean()) for eq in (500, 1000, 2000, 3000)})
    res["sides_forward"] = {f"{q.symbol.iloc[0]} {'sells' if s < 0 else 'buys'}": dict(trades=len(q), pf=F.pf(q.r), net_r=float(q.r.sum()))
                            for x in (b, g) for s, q in x[x.period == "forward"].groupby("side")}
    t = g[g.period.isin(["unseen", "forward"])]
    res["account"].update(gold_below_min_lot_at_100_ounces={str(eq): float((eq * 0.5 / 100 / t.risk < 1).mean()) for eq in (1000, 5000, 10000)}, gold_trades=len(t), gold_median_risk_usd_per_ounce=float(t.risk.median()), gold_commission_share_of_risk=float((0.60 / t.risk).median()))
    t = pd.concat([x[x.period.isin(["unseen", "forward"])] for x in (b, g)])
    day = t.groupby(pd.to_datetime(t.exit_ms, unit="ms").dt.strftime("%Y-%m-%d")).r.sum()
    start = {(r["symbol"], r["key"]): r["session"][:5] for r in csv.DictReader(open(os.path.join(ROOT, "presets", "nine2026", "NINE_PRESETS.csv"), encoding="utf-8"))}
    t = pd.concat([b, g]); hm = pd.to_datetime(t.entry_ms, unit="ms").dt.strftime("%H:%M")
    hit = hm.values == np.array([start[k] for k in zip(t.symbol, t.key)])
    res["first_bar"] = {n: dict(trades=int((t.period == p).sum()), on_first_bar=int((hit & (t.period == p).values).sum())) for p, n in NAME.items()}
    res["days"] = dict(days=len(day), worst={k: float(v) for k, v in day.nsmallest(3).items()}, best={k: float(v) for k, v in day.nlargest(3).items()})
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:5])
