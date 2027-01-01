"""Execution study: the same settings with other order types and a volatility gate.

usage: python exec_study.py <chart_tf_minutes> [results_dir] [n_settings] [seed]

Chooses nothing. Takes a random sample of the search's settings that trade with the filter and
have at least 30 trades in each half of the search window, and backtests each over the search
window under these variants, everything else unchanged (second-by-second order walk, 1 tick on
market and stop fills, funding):

  market            market entry at the next open; 0.05% on every fill (the lab's rule; = the search)
  market+maker_tp   the same orders; a target, which is a limit order, pays the maker fee 0.02%
  limit1            entry by limit order at the signal close, valid 1 candle; maker entry and target
  limit3            the same, valid 3 candles
  limit3_off        limit 0.1 x ATR better than the close, valid 3 candles
  limit1_taker      limit1 charged 0.05% on every fill: what the order type alone does
  gate              market, but no new trade when the exit ATR is below the chart's median ATR%
                    of the search window (commission in R at most about half its usual size)
  limit1_gate       limit1 with the gate

Writes results/exec_<tf>m.json.
"""
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

import amvi_exec as X
import final_eval as F
import holdout
import sweep

VARIANTS = {
    "market": dict(entry_mode=0, taker=X.TAKER, maker=X.TAKER, maker_targets=False),
    "market+maker_tp": dict(entry_mode=0, taker=X.TAKER, maker=X.MAKER, maker_targets=True),
    "limit1": dict(entry_mode=1, lim_off=0.0, lim_bars=1, maker_targets=True),
    "limit3": dict(entry_mode=1, lim_off=0.0, lim_bars=3, maker_targets=True),
    "limit3_off": dict(entry_mode=1, lim_off=0.1, lim_bars=3, maker_targets=True),
    "limit1_taker": dict(entry_mode=1, lim_off=0.0, lim_bars=1, taker=X.TAKER, maker=X.TAKER, maker_targets=False),
    "gate": dict(entry_mode=0, taker=X.TAKER, maker=X.TAKER, maker_targets=False, gate=True),
    "limit1_gate": dict(entry_mode=1, lim_off=0.0, lim_bars=1, maker_targets=True, gate=True),
}


def _one(p, sig, v):
    G = sweep.G
    kw = {k: x for k, x in v.items() if k != "gate"}
    if v.get("gate"):
        kw["min_atr_pct"] = G["gate_pct"]
    tr = X.trades_x(G["ft"], G["fund"], G["chart_tf"], p, sweep.WINDOW_START, sweep.WINDOW_END, signals=sig, **kw)
    mid = G["mid_ms"]
    h1 = float(tr["r"][tr["entry_t"] < mid].sum())
    h2 = float(tr["r"][tr["entry_t"] >= mid].sum())
    return dict(h1=h1, h2=h2, n=int(tr["r"].size), gross=float(tr["gross"].sum()), fee=float(tr["fee_r"].sum()),
                n_limit=tr["n_limit"], n_unfilled=tr["n_unfilled"], n_gated=tr["n_gated"])


def _work(job):
    k, p = job
    sig = sweep.signals_for(p)
    return dict(k=k, var={name: _one(p, sig, v) for name, v in VARIANTS.items()})


def run(chart_tf, res_dir, n_settings=300, seed=7, procs=3):
    d, settings = holdout.load(os.path.join(res_dir, "sweeps"), chart_tf)
    nm = d["gross"].shape[1]
    M = holdout.split_masks(nm)
    cnt = d["cnt"]
    ok = (cnt[:, M["h1"]].sum(1) >= 30) & (cnt[:, M["h2"]].sum(1) >= 30)
    idx = np.array([i for i in np.nonzero(ok)[0] if not settings[i]["inverted"]])
    rng = np.random.default_rng(seed + chart_tf)
    pick = rng.choice(idx, size=min(n_settings, idx.size), replace=False)
    ft, fund = sweep.load_context()
    sweep.precompute(ft, chart_tf)
    ch = ft.mk.tf(chart_tf)
    a = ft.atr(chart_tf, 14)
    m = (ch.t >= sweep.ms(sweep.WINDOW_START)) & (ch.t < sweep.ms(sweep.WINDOW_END)) & ~np.isnan(a)
    gate_pct = float(np.median(a[m] / ch.c[m]) * 100)
    mid = F.half_split(sweep.WINDOW_START, sweep.WINDOW_END)       # 2025-05-01, as the search's halves
    sweep.G.update(ft=ft, fund=fund, chart_tf=chart_tf, start_ms=sweep.ms(sweep.WINDOW_START), end_ms=sweep.ms(sweep.WINDOW_END),
                   gate_pct=gate_pct, mid_ms=mid)
    jobs = [(int(i), settings[int(i)]) for i in pick]
    with get_context("fork").Pool(procs) as pool:
        res = pool.map(_work, jobs, chunksize=2)
    base = np.array([[r["var"]["market"]["h1"], r["var"]["market"]["h2"]] for r in res])
    base_tot = base.sum(1)
    summary = {}
    for name in VARIANTS:
        v = np.array([[r["var"][name]["h1"], r["var"][name]["h2"]] for r in res])
        tot = v.sum(1)
        both = (v[:, 0] > 0) & (v[:, 1] > 0)
        n = np.array([r["var"][name]["n"] for r in res])
        nl = np.array([r["var"][name]["n_limit"] for r in res])
        nu = np.array([r["var"][name]["n_unfilled"] for r in res])
        ng = np.array([r["var"][name]["n_gated"] for r in res])
        fee = np.array([r["var"][name]["fee"] for r in res])
        dlt = tot - base_tot
        summary[name] = dict(share_both=float(both.mean()), share_positive=float((tot > 0).mean()), median_total=float(np.median(tot)),
                             mean_total=float(tot.mean()), median_trades=float(np.median(n)), median_fee=float(np.median(fee)),
                             fill_rate=float(1 - nu.sum() / nl.sum()) if nl.sum() else None,
                             gated_share=float(ng.sum() / max(ng.sum() + n.sum(), 1)) if ng.sum() else 0.0,
                             share_better=float((dlt > 1e-9).mean()), median_change=float(np.median(dlt)), mean_change=float(dlt.mean()))
    out = dict(chart_tf=chart_tf, settings=len(res), gate_pct=gate_pct, variants=summary,
               rows=[dict(k=r["k"], **{name: [r["var"][name]["h1"], r["var"][name]["h2"], r["var"][name]["n"]] for name in VARIANTS}) for r in res])
    json.dump(out, open(os.path.join(res_dir, f"exec_{chart_tf}m.json"), "w"))
    print(f"chart {chart_tf}m: {len(res)} with-the-filter settings, gate at ATR(14) >= {gate_pct:.3f}% of price")
    for name, s in summary.items():
        fr = f", limit orders filled {s['fill_rate'] * 100:.0f}%" if s["fill_rate"] is not None else ""
        print(f"  {name:<16} positive in both halves {s['share_both'] * 100:5.1f}% | net > 0 {s['share_positive'] * 100:5.1f}% | median {s['median_total']:+7.1f}R "
              f"| median trades {s['median_trades']:6.0f} | median fees {s['median_fee']:6.1f}R | better than market {s['share_better'] * 100:4.0f}%, "
              f"median change {s['median_change']:+6.1f}R{fr}", flush=True)
    return out


if __name__ == "__main__":
    tf = int(sys.argv[1])
    rd = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 7
    run(tf, rd, n, seed)
