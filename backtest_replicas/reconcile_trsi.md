# reconcile_trsi: Triple RSI Pullback FGF [Update 1], A vs B (stage 3 of REPLICA_SPEC.md)

Work dir `$W` = `/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/`.
Ground truth: `/home/user/master/Triple_RSI_Pullback_Strategy_FGF.pine` (HEAD, Update 1). Brief: `SPEC_trsi.md`.
Implementations: `trsi_a.py` (notes `trsi_a_notes.md`), `trsi_b.py` (notes `trsi_b_notes.md`). Canonical:
`trsi.py`. Comparison driver: `reconcile_trsi_cmp.py`. Logs: `reconcile_trsi_r0_{BTC,XAU}.log` (A vs B),
`reconcile_trsi_r1_{BTC,XAU}.log` (A vs B vs canonical), `reconcile_trsi_r2_{BTC,XAU}.log` (the supplementary
cases, A vs B vs canonical).

## Result

**A and B agree on 100 % of trades.** Neither the main run nor the supplementary run found any disagreement,
so there was nothing to hand-trace or fix. The canonical module, built from B with A's interface pieces, gives
the same results as both.

| run | cells | cases | trades compared | cases with a difference |
|---|---|---|---|---|
| r0, A vs B | BTC and XAU x charts 1, 5, 15, 60, 240 (full windows) | 360 | 405,880 | 0 |
| r1, A vs B vs canonical | the same | 360 | 405,880 | 0 |
| r2, supplementary, A vs B vs canonical | the same | 200 | 300,118 | 0 |
| **total distinct cases** | | **560** | **705,998** | **0** |

What each case compares:
- **P** (the prepared signals): `w0`, `w1`, `n`, `start`, `end`, `sig_bars`, `sig_bars_ok`, `ulp_sig` exactly; the
  arrays `long_cond` and `buy_ok` exactly; `r`, `ma`, `close` and `t_close` bit for bit.
- **R** (the simulation): the bar-close equity `eq` and `in_pos`.
- **Trades**, every common column: `dir`, `sig`, `sig_bar`, `entry_bar`, `exit_bar`, `entry_time`, `exit_time`,
  `entry_px`, `qty`, `exit_px`, `exit_kind`, `pnl`, `pnl_gross`, `costs`, `eq_before`, `r_entry`, `r_exit`,
  `entry_comment`, `exit_comment`. Bars, kinds and comments must match exactly; floats to a relative 1e-9.
- **Summaries**: every field of SPEC_trsi section 12. Integers exactly, floats to a relative 1e-9, NaN == NaN.

**The only float difference is in `pnl`.** A computes `gross - entry cost - exit cost`; B computes
`gross - (entry cost + exit cost)`. The two differ by at most 2.8e-14 $ (the largest relative difference,
1.97e-12, is on a near-zero `pnl` on BTC 1). Every other float is bit-identical, including the equity curves:
both builds update the cash in the same order. The canonical module uses A's order, the literal SPEC formula.

## The cases (per cell: 24 fixed + 8 grid + 4 outside the grid = 36)

- **Fixed (240 in all).** Filter {off, on} x `trsiInv` {False, True} x cost {tv, ours, stress} x path {tv, mag},
  at the default inputs. These cover the defaults, filter off, inverted with the filter on and off, and every
  cost mode, on BTC and XAU charts 1, 5, 15, 60 and 240, over the full windows.
- **Calibration grid (80 random settings).** Drawn from SPEC_trsi section 14:
  - signal inputs: `rsiLen` 2/3/5/8, `maLen` 50/100/200/400, `useEma`, `entryLvl` 20/30/40/50, `priorLvl` 60/75/90;
  - filter: `fgfOn` False, or True with `fgfTf` 15/60/240 (the parent and zones T / 2T / 4T moved with it, as in
    `calib_fgds.py`) and `fgfBandAtr` 0/0.25/0.75;
  - exit inputs: `trsiInv` (categorical) and `exitLvl` 40/50/60;
  - plus a random cost mode and a random path.
- **Outside the grid (40 settings).** Twelve templates, each drawn at least once, rotated over the cells:
  - `rsiLen` 1 (RSI is only 0 / 100, so no trade), 2, 3, 4, 6 and 14;
  - `maLen` 1 with SMA and with EMA (close > close is false, so no trade);
  - EMA;
  - `exitLvl` below `entryLvl` (25 < 30: 66, 24 and 2,067 trades; 40 < 50: 348 trades);
  - `priorLvl` 101, and `priorLvl` 25 below `entryLvl`;
  - every cost mode, `qtyStep` 0, `rsiFlat` 'exact';
  - `fgfLast` "Candles" (2, 3) and "Minutes" (30, 120);
  - `fgfCheck` "Candle open" and "Candle close";
  - `fgfAgainst` off, `fgfAllowBuy` off, `fgfAllowSell` off, `fgfLvMode` "Signal close", `fgfBandAtr` 0 and 0.75;
  - `fgfTf` "" (the chart; drawn on BTC 15, 60, 240) and "240" with the zones moved (240 / 480 / 960, the last two
    built from 1-minute bars);
  - both directions.
- **Supplementary (r2, 20 per cell, 200 in all).** In the main run, the two `priorLvl` templates had only been
  drawn where they make no trade (`priorLvl` 101 together with `fgfAgainst` off and "Minutes" on XAU 60 / 240;
  `priorLvl` 25 together with Allow buys off). The r2 set compares these readings on runs with trades:
  - `priorLvl` 101 (the condition always holds), also with `entryLvl` 40 / `exitLvl` 35;
  - `priorLvl` 25 and 28, below `entryLvl` 30 / 35;
  - `priorLvl` 150 with `rsiLen` 2 and an EMA;
  - each with filter off and on, in both directions, with costs 'tv' and 'ours'.

## Where A and B differ without changing a trade (interface only)

| point | A | B | canonical (`trsi.py`) |
|---|---|---|---|
| exit keys given to `prepare` | ValueError | accepted and ignored (silently) | kept as the defaults of `simulate(P)` (as `gvl.py`); `x` overrides them |
| a mistyped filter key (`fgfTF`) | accepted, silently ignored (any `fgf*` key passes) | KeyError | ValueError (only keys of `fgf.DEFAULTS`) |
| `pnl` | gross - entry cost - exit cost | gross - (entry + exit cost) | A's order |
| trade columns | adds `entry_cost`, `exit_cost` | none extra | adds `entry_cost`, `exit_cost` |
| decision function | `decide` (two independent ifs, as L713 / L715) | `_decide` (returns at the first order) | A's `decide`, public (tests P2) |
| data | its own pyarrow reader (a second copy of the 1-minute BTC file) | `fgf._bars` (shares fgf's cache) | B's (`fgf._bars`) |
| prepare reuse | none | RSI cache | RSI, MA and filter-permission caches (small, bounded; `clear_cache()`) |
| summary | from the arrays | DD, halves and exposure inside the kernel | B's |
| 'mag' | same kernel | same kernel | same kernel, plus an optional sub-bar table check (`sub=`, `get_sub`, `fake_sub_bars`) |

**Why B is the base.** B validates filter keys strictly, shares fgf's bar cache (one copy of the 6.5 M-row BTC
1-minute file instead of two), already caches the RSI for the calibration's prepare reuse, and computes the
summary statistics in the kernel.

## Independent checks made here (no disagreement to trace, so the remaining risk is a shared reading)

1. **Pine L696-726 read line by line against both builds and the canonical module.**
   - `r < r[1] and r[1] < r[2] and r[2] < r[3]`, `r[3] < priorLvl`, `close > ma`: strict comparisons; na is false.
   - `trsiPosN` (L707), `trsiFlat` (L708), the gate `fgfBuyOk` (L709).
   - The two independent ifs (L713, L715). They exclude each other, because `posN == 0` and `posN > 0` cannot both
     hold, so SPEC section 7's `elif` is equivalent.
   - The FGD counters on `longCond and trsiFlat` before the fill (L719-724).
   - `strategy.close(trsiId)`. The `strategy()` arguments as SPEC section 2.

   No difference found.
2. **A third implementation, in plain Python (`tests_trsi.py`).**
   - It has its own RSI, with the seed of TradingView's DOCUMENTED `pine_sma`: newest first, each term / L. Both
     builds sum first and then divide.
   - It has its own SMA / EMA and its own broker, which walks the 1-minute sub-bars for the 'mag' path.
   - It reproduces the canonical module trade by trade on 30 random 2-month settings (T4).
   - A second reference of the unfused 26-line original reproduces `fgfOn` False on 22 cases (T7).
3. **The RSI seed order never reaches a window.** The seed sums in a different float order, which changes the
   first rows of the data: at most 63 rows on BTC / XAU 5, 15 and 60 with lengths 2-14. The two sequences then
   merge bit for bit, years before each window starts. So the documented `pine_sma` order and the builds' sum
   give identical window RSI values.
4. **'end' trades at the defaults.** SPEC section 13 (the probe) says there are none; both builders found one each
   on BTC 5 and BTC 15. Confirmed: BTC 5 enters at 2026-11-16 23:05 UTC (r 27.72). No later window close has
   r > 50 (r is 27.03 at the last bar, 2026-11-17 00:00). So the trade closes at the last window close as
   'end', by Q10. The probe's trade count and net % equal the builds', so only its remark was wrong (a spec
   error, not a Pine question). In `inv_trsi_BTC_5.json` and `inv_trsi_BTC_15.json`, `exit_end` is 1, filter
   off and on.

## Shared readings left for the stage-4 auditor

Both builds implement the SPEC's assumptions identically, so a mistake in an assumption would show in neither:

- **Q3: TradingView's rounding of a `percent_of_equity` quantity.** Assumed: down to the lot step, BTC 0.000001
  and XAU 1 ounce.
  - Measured with `runs_controls` 'qtyStep0' (no rounding), XAU only, normal / inverted, TradingView view:

    | XAU | filter | rounded (Q3) | unrounded |
    |---|---|---|---|
    | 1 | off | -48.97 % | -52.09 % |
    | 60 | off | -2.39 % | -2.57 % |
    | 60 | on | -1.90 % | -2.12 % |

  - BTC is unchanged to two decimals.
- **Q4: no commission reserve in the quantity.**
- **Q6 / Q8: the float order inside `ta.rsi`.**
  - Measured with 'rsiFlatExact', normal, filter off. Only signals counted in `ulp_sig` change: 180 of 19,972
    signal bars on BTC 1, 10 of 4,074 on BTC 5, 1 of 248 on BTC 60, 63 of 8,171 on XAU 1.

    | cell | trades, float -> exact | net %, float -> exact |
    |---|---|---|
    | BTC 60 | 131 -> 130 | +5.35 -> +4.98 |
    | BTC 5 | 2,072 -> 2,070 | +1.09 -> +1.23 |
    | BTC 1 | 9,688 -> 9,621 | -83.35 -> -82.98 |
- **Q7: the SMA as a fresh sum.**
- **Q10: the 'end' close with its exit cost.**
- **Q12: the FGD counters from the window start.**
- **Flat at the window start.**
