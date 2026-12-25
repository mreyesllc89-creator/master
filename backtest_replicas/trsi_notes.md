# trsi: Triple RSI Pullback FGF [Update 1], canonical replica (stage 3): interpretations and limits

Work dir `$W` = `/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/`.

- **Ground truth:** `/home/user/master/Triple_RSI_Pullback_Strategy_FGF.pine` (HEAD, Pine v6, 744 lines, Update 1
  built in). The unfused original is `/home/user/master/Triple_RSI_Pullback_Strategy.pine` (26 lines).
- **Brief:** `SPEC_trsi.md`. Where it and the Pine differ, the Pine wins. Section 7 below lists the few places.
- **Files:**
  - `trsi.py`: the canonical module.
  - `reconcile_trsi.md` and `reconcile_trsi_cmp.py`: A vs B vs canonical.
  - `tests_trsi.py`, log `tests_trsi.log`: the tests.
  - `run_inv_trsi.py`: the runner. Its output is `out/inv_trsi_<PAIR>_<TF>.json` for 14 cells, logs
    `run_inv_trsi_{BTC,XAU}.log`.
  - The two builds and their notes: `trsi_a.py`, `trsi_b.py`, `trsi_a_notes.md`, `trsi_b_notes.md`.

## 1. The module

    prepare(pair, chart_tf, params=None) -> P     RSI, trend MA, longCond, filter buyOk (fgf.fgf_permissions)
    simulate(P, x=None, sub=None) -> R            orders / fills at the bar close (one numba kernel)
    trades(P, R) -> DataFrame                     one row per entry fill; dir = the REAL side
    summary(P, R) -> dict
    run(pair, chart_tf, params=None) -> (trades, summary)
    decide(pos, inv, long_cond, buy_ok, exit_cond)   the run of one bar (L707-716), numba
    sub_bars / get_sub / fake_sub_bars            the 1-minute sub-bars of a window ('mag' checks)
    clear_cache()                                 empties the RSI / MA / permission caches of prepare

The canonical module is implementation B after reconciliation. A and B agree on every trade of 560 cases
(`reconcile_trsi.md`). Three pieces come from A:
- the literal two-`if` `decide`;
- the `entry_cost` / `exit_cost` columns;
- `pnl = pnl_gross - entry cost - exit cost`, in that order.

Added in this stage:
- ORDER / EXIT keys given to `prepare` become the defaults of `simulate(P)`; `x` overrides them (as in `gvl.py`).
- Small bounded caches for prepare reuse: RSI per (pair, tf, rsiLen, rsiFlat), MA per (maLen, useEma, window),
  `buyOk` per filter setting and window.
- The 'mag' sub-bar check (section 4).
- Unknown keys raise ValueError; only keys of `fgf.DEFAULTS` pass as filter keys, so a typo like `fgfTF` raises.

**Parameters.**
- `prepare`:
  - the signal inputs `rsiLen` (5), `maLen` (200), `useEma` (False), `entryLvl` (30), `priorLvl` (60);
  - every `fgf*` input of the filter block (`fgfOn` True by default), passed unchanged to `fgf.fgf_permissions`;
  - display inputs, accepted and ignored;
  - the controls `start` / `end` (window by `t_close`) and `rsiFlat` ('float' | 'exact').
- `simulate`:
  - `exitLvl` (50);
  - `trsiInv`, alias `inv` (False; if both are given and differ, it raises);
  - `path` ('tv' | 'mag');
  - `cost` ('tv' | 'ours' | 'stress');
  - `qtyStep` (None = Q3, 0 = no rounding, > 0 = that step).
- Trade columns:
  - `dir`, `sig` (+1 always: the signal is long only);
  - bars: `sig_bar` = `entry_bar`, `exit_bar` (file rows); times: `entry_time`, `exit_time` (`t_close`);
  - fills: `entry_px`, `qty`, `exit_px`, `exit_kind` ('rsi' | 'end');
  - money: `pnl`, `pnl_gross`, `costs`, `entry_cost`, `exit_cost`, `eq_before`;
  - diagnostics: `r_entry`, `r_exit`, and the Pine's order comments.
- Summary:
  - every field of SPEC_trsi section 12 (the `hrd` common fields with capital 10,000);
  - `sig_bars`, `sig_bars_ok`, `ulp_sig`, `zero_qty`, `eq_le_zero`, `qty_step`, `path`, `cost`, `inv`;
  - `exitLvl`, `rsiFlat`, `fgfOn`, `pair`, `tf`.

## 2. The `strategy()` call (L90), argument by argument

| argument | replica |
|---|---|
| `initial_capital=10000` | `INITIAL_CAPITAL = 10000.0` |
| `default_qty_type=percent_of_equity`, `default_qty_value=100` | every entry: qty = 100 % of `strategy.equity` / close, rounded down to the lot step (Q3). Entries happen only while flat, so equity = cash |
| `commission_type=percent`, `commission_value=0.01` | cost 'tv' = 0.01 % of the fill value at every fill, entry and exit |
| `slippage` (not set) | 0 |
| `process_orders_on_close=true` | the market orders of the run at bar j's close (`strategy.entry`, `strategy.close`) fill at close[j] |
| `calc_on_every_tick`, `calc_on_order_fills` (not set) | false: one run per bar, at its close, on history and live |
| `pyramiding` (not set), `close_entries_rule` (not set) | 0, FIFO: irrelevant (entries only while flat, one trade at a time) |
| `margin_long=0`, `margin_short=0` | no margin check and no margin call. A 100 % short could take equity to or below 0 in one trade; this is flagged as `eq_le_zero` and never happens (0 in every run) |
| `use_bar_magnifier` (not set) | false = path 'tv'; 'mag' = on (section 4) |
| `max_bars_back=500` | history buffer. The replica computes any `maLen`; TradingView might refuse `maLen` above about 500 |
| `overlay`, `max_lines_count`, `max_labels_count`, the short title | drawing only |

Symbol constants: mintick 0.01 and pointvalue 1 for both pairs.

## 3. Interpretations (the assumptions Q1-Q12 of SPEC_trsi section 10, as implemented)

1. **Q1 One run per bar at its close.** No tick runs and no post-fill run. The run of bar j sees
   `strategy.position_size` as left by bar j-1's fills.
2. **Q2 Orders of bar j fill at close[j].** `trsiPosN` (L707) is read once, before any fill. So `flat`
   (`posN == 0`) and `posN > 0` exclude each other, and the two independent ifs of L713 / L715 never place two
   orders in one run (SPEC section 7 writes `elif`, which is equivalent).
   - A trade is held at least one bar, except an entry on the last window bar.
   - On its entry bar a true `exitCond` (`exitLvl < r < entryLvl`) is ignored; the trade closes at the first
     LATER close with `r > exitLvl`.
3. **Q3 Quantity.** `qty = floor(cash * 100 / 100 / close / step + 1e-9) * step`.
   - The step is the symbol's lot step: BTC 0.000001, XAU 1 ounce. This is the one assumption both builders used:
     TradingView rounds a `percent_of_equity` quantity DOWN to the symbol's lot step.
   - `qty <= 0` places nothing (Q11, `zero_qty`; 0 in every run).
   - The effect of the step is measured in section 5.
4. **Q4 No commission reserve.** The quantity is not reduced for the commission; the commission is charged on top.
5. **Cash order.**
   - Entry: `eq_before = cash`, then `cash -= qty * (fixed + frac * c)`.
   - Close: `cash += dir * qty * (c - entry_px) - qty * (fixed + frac * c)`.
   - Bar-close equity: `E[j] = cash + dir * qty * (c - entry_px)` while a trade is open.
6. **Q5 `strategy.close("Long" | "Short")` closes the whole open trade.** It is the only trade.
7. **Q6 RSI (L697).** Wilder's RMA, seeded with the mean of u[1..L], then `alpha * x + (1 - alpha) * prev` with
   `alpha = 1 / L`. `r` is 100 when the down average is 0, otherwise 0 when the up average is 0, otherwise
   `100 - 100 / (1 + up / dn)`. Computed from the first row of the data file.
   - The seed's float order never reaches a window. TradingView's documented `pine_sma` (newest first, each term
     / L) differs from the builds' "sum, then / L" in at most the first 63 rows of the data. After that the two
     sequences are bit-identical, years before the windows (checked for lengths 2-14 on BTC / XAU 5, 15, 60).
8. **Q7 MA (L698).** The SMA is a fresh sum from oldest to newest, / maLen, na for the first maLen - 1 rows. The
   EMA is seeded with the first close of the file.
9. **Q8 RSI comparisons as computed in float64 (`rsiFlat` 'float').** On a flat close the RSI moves by an ulp, so
   `r < r[1]` can hold by about 1e-14. The control `rsiFlat` 'exact' sets `r[i] = r[i-1]` on such a row.
   - It only removes signals, and only those counted in `ulp_sig` (test T8): 180 of 19,972 signal bars on
     BTC 1, 10 of 4,074 on BTC 5, 1 of 248 on BTC 60, 63 of 8,171 on XAU 1, none on XAU 15.
   - Results with 'exact' are stored under `runs_controls` 'rsiFlatExact'.
10. **Q9 Any comparison with na is false.** All comparisons are strict, with no tolerance.
11. **Q10 Window.**
    - The account is flat with 10,000 at the first window bar. An entry there is allowed: its signal uses the
      real earlier rows.
    - A trade still open after the last bar's fills is closed at the last close as 'end', with the exit cost of
      the cost mode.
    - At the defaults this happens once on BTC 5 (entry 2026-11-16 23:05 UTC, r 27.72, no later r > 50) and once
      on BTC 15, filter off and on. SPEC section 13's "no 'end' trade" is a probe error.
12. **Q12 FGD counters (L719-724).**
    - `raw_long` counts window bars with `longCond and trsiFlat`, read before the fill. `blocked_long` counts
      those with `not fgfBuyOk`. Both stay in the normal frame in both directions.
    - `raw_short = blocked_short = 0`.
    - `raw_long` is below `sig_bars`, because signal bars inside a trade are not counted.
13. **Filter gate (L709).** The entry is gated by `fgfBuyOk` only. `fgfSellOk` is never read, so "Allow sells"
    changes nothing (P5). The exit is never gated. With the filter on, "Allow buys" off removes every entry,
    normal or inverted, and raw = blocked = signal bars (P4).
14. **Update 1 (`trsiInv`, L683, L707-716).**
    - Every decision is taken on the mirrored position: `posN = -position_size`.
    - The entry is `strategy.short` with id "Short", on the same candle at the same close; the exit is the same
      rule closing the "Short".
    - Sizing uses the same rule on the real equity.
    - Consequences, tested:
      - P1: the same entry / exit bars, prices and kinds in both directions, as long as no `zero_qty` occurs;
      - P2: `decide(p, inv)` equals the mirror of `decide(-p, normal)` on every bar of real runs;
      - P6: the gross P/L per unit is mirrored.
    - The header states no other property, and the Pine has no older reverse, Long-only or direction input (test
      T6 reads the inputs). So INV_BT_SPEC's R2 comparison and "reversed-label runs" have nothing to compare
      against.
15. **Costs per fill per unit**, `fixed + frac * price`:

    | mode | BTC | XAU |
    |---|---|---|
    | 'tv' | (0, 0.0001) | (0, 0.0001) |
    | 'ours' | (0.10, 0.0002) | (0.15, 0) |
    | 'stress' | (0.11, 0.00035) | (0.26, 0) |

    The stress tick is charged as a cost; prices stay raw.
16. **Fair halves.** `mid = start + (end - start) // 2`. A trade belongs to a half by `entry_time` (the `t_close`
    of its entry bar): `<= mid` or `> mid`. `h1r_pct = 100 * (prod(1 + pnl / eq_before) - 1)`; it is 0 for an
    empty half and NaN if an `eq_before <= 0`.

## 4. Path 'mag', "Check price on", and why the TradingView view differs from ours by costs only

**'mag' == 'tv' by construction.** The Bar Magnifier changes how TradingView fills price orders (stop, limit,
trailing) inside a bar (SWEEP_AH_SPEC section 2). This script places none.
- Its only orders are market orders: `strategy.entry` while flat and `strategy.close` on the RSI exit.
- Both are placed in the run at the chart bar's close and filled at that close (`process_orders_on_close`).
- With margin 0 there is also no intrabar margin call.

`simulate(path='mag')` therefore runs the same kernel. With `sub=` (from `get_sub(P)` or `fake_sub_bars(P)`) it
first checks the sub-bar table:
- it covers the window bars, with every sub-bar inside its chart bar;
- each chart bar's close (the fill price of its on-close orders) is its last 1-minute sub-bar's close.

`get_sub` also checks that every chart bar's OHLC equals its sub-bars' first open / highest high / lowest low /
last close. A chart bar's first minute can be missing (no trade in that minute; for example 111 of 17,518 BTC 60
window bars); the bar keeps its grid open time.

Tested:
- T3: mag == tv on every chart 1-240 of both pairs, filter off / on x direction x 3 cost modes, trade frames,
  equity curves and summaries identical. Also with "Check price on" "Candle open" and "Candle close".
- T3a: on chart 1 every sub-bar IS its chart bar.
- T3b: one fake sub-bar per chart bar gives tv.
- T3c: a corrupted sub-bar table is refused.
- T4: a pure-Python reference that walks the 1-minute sub-bars agrees on 30 random 2-month settings.
- Every key of the runner: mag == tv.

**"Check price on" (`fgfCheck`) never makes the decision depend on intrabar data** (Pine L395-507).
- On history every bar is confirmed, so `fgfLiveBar = false`.
  - "Tick" and "Candle close" judge the bar at its `time_close` with its CLOSE (L412-413, L475).
  - "Candle open" judges it at its `time` with its OPEN, against the arm of the latest filter candle closed by
    that open (L407, L424, L475).
- The gate `fgfBuyOk = not fgfOn or (fgfOpen and fgfAllowBuy and fgfUpNow)` (L506) reads only those values. The
  one `timenow` outside the live branch (`fgfDOpen`, L557) feeds only the level line and the status box.
- Live, the strategy still runs once per bar at its close (`calc_on_every_tick` off), where
  `barstate.isconfirmed` is true. So the live branches (L406-413 with `fgfLiveBar` true) never decide an order
  either.
- What each mode reads:
  - "Tick" and "Candle close" give identical `buyOk` on all 14 cells (T3d).
  - "Candle open" gives other results. It reads the bar's open and an earlier arm, a value known at the bar's
    open, not the path inside the bar. For example: BTC 60, 48 trades at -0.46 % instead of 85 at +6.64 %;
    XAU 15, 96 at -1.71 % instead of 81 at -0.00 %.
- With `fgfTf` below the chart timeframe the filter reads lower-timeframe candles of the chart bar, but only ones
  closed by the chart bar's close (or by its open, for "Candle open"). That is fixed history, the same in both
  paths, not the Bar Magnifier's intrabar path.
- T9 checks all of this directly:
  - garbage chart highs and lows leave `longCond` and `buyOk` unchanged in all three modes;
  - garbage 1-minute bars (the inside of every 60-minute bar) change nothing;
  - controls: garbage OPENS change `buyOk` in "Candle open" only, and garbage CLOSES change `longCond`.

**So the TradingView view (path 'tv', cost 'tv') and the 1-minute view with our costs (path 'mag', cost 'ours')
differ by costs only.** They have the same trades, on the same bars, at the same prices. Only the quantities
(compounding from a different equity), the P/L and everything derived from them differ. On a timeframe where the
two views differ a lot, the cost per trade is large against the average move: the BTC 1 / 5 and XAU 1 cells
(section 6).

## 5. Quantity rounding (Q3)

The rule is applied identically in A, B and the canonical module:
`qty = floor(equity / close / step + 1e-9) * step`, with equity = cash at a flat entry.
- **BTC** step 0.000001 BTC (the smallest Bitcoin amount): it changes nothing visible.
- **XAU** step 1 ounce (OANDA XAUUSD-style whole units; 10,000 buys about 7.3-8.7 oz at $1,150-1,365). The floor
  removes up to about one ounce of about 8, so the position is up to 14 % smaller than unrounded.

`runs_controls` 'qtyStep0' (XAU only: no rounding), TradingView view (path tv, cost script), net %:

| XAU | filter off, normal | filter off, inverted | filter on, normal | filter on, inverted |
|---|---|---|---|---|
| 1 | -48.97 -> -52.09 | -58.29 -> -62.46 | -23.45 -> -25.19 | -31.86 -> -33.68 |
| 5 | -12.19 -> -13.25 | -17.80 -> -18.97 | -1.69 -> -1.83 | -2.61 -> -2.80 |
| 15 | -1.10 -> -1.24 | -9.63 -> -10.38 | -0.00 -> -0.02 | -3.01 -> -3.19 |
| 60 | -2.39 -> -2.57 | -0.07 -> -0.27 | -1.90 -> -2.12 | +0.44 -> +0.36 |
| 240 | -0.60 -> -0.47 | -0.36 -> -0.56 | -0.89 -> -0.77 | +0.10 -> -0.02 |

If the symbol the user runs trades fractional ounces, the unrounded column is the better estimate.

## 6. Results by timeframe (default inputs, full windows; `out/inv_trsi_<PAIR>_<TF>.json`)

Column groups:
- "TV view": path tv, cost script (0.01 % per side).
- "1-min + ours": path mag, cost ours (identical fills, our costs).
- "fair halves": `h1r` / `h2r` of the normal direction in the TV view.

The inverted direction has the same trade count, bars and prices in every row (P1).

| pair | TF | filter | trades (per yr) | TV view net % normal / inverted | 1-min + ours net % normal / inverted | win % normal / inv | max DD % normal / inv | fair halves % normal | raw / blocked |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 1 | off | 9688 (4847) | -83.35 / -87.82 | -97.66 / -98.29 | 55.8 / 27.3 | 83.6 / 87.9 | -53.69 / -64.04 | 9688 / 0 |
| BTC | 1 | on | 4025 (2014) | -46.62 / -62.89 | -76.36 / -83.57 | 56.2 / 26.2 | 47.2 / 63.7 | -23.26 / -30.44 | 15783 / 11758 |
| BTC | 5 | off | 2072 (1037) | +1.09 / -57.55 | -33.53 / -72.09 | 65.9 / 26.7 | 12.0 / 58.4 | +4.90 / -3.63 | 2072 / 0 |
| BTC | 5 | on | 326 (163) | -6.34 / -6.51 | -12.32 / -12.47 | 64.7 / 31.3 | 9.1 / 7.9 | -5.48 / -0.91 | 3798 / 3472 |
| BTC | 15 | off | 685 (343) | -2.75 / -23.36 | -15.33 / -33.28 | 66.0 / 28.6 | 21.9 / 33.6 | +6.85 / -8.98 | 685 / 0 |
| BTC | 15 | on | 187 (94) | +2.22 / -9.76 | -1.57 / -13.11 | 66.8 / 29.4 | 8.5 / 16.1 | +6.25 / -3.79 | 1121 / 934 |
| BTC | 30 | off | 301 (151) | -16.88 / +4.44 | -21.80 / -1.73 | 64.8 / 32.6 | 22.4 / 14.1 | -13.27 / -4.17 | 301 / 0 |
| BTC | 30 | on | 140 (70) | -11.78 / +6.18 | -14.24 / +3.22 | 62.1 / 35.0 | 13.4 / 8.6 | -7.83 / -4.28 | 444 / 304 |
| BTC | 60 | off | 131 (66) | +5.35 / -11.52 | +2.59 / -13.84 | 66.4 / 32.1 | 12.3 / 20.0 | +12.35 / -6.23 | 131 / 0 |
| BTC | 60 | on | 85 (43) | +6.64 / -10.61 | +4.83 / -12.14 | 62.4 / 35.3 | 8.7 / 20.3 | +10.53 / -3.52 | 178 / 93 |
| BTC | 120 | off | 66 (33) | +10.21 / -12.37 | +8.75 / -13.53 | 63.6 / 34.8 | 8.0 / 17.4 | +6.32 / +3.66 | 66 / 0 |
| BTC | 120 | on | 51 (26) | +6.51 / -8.73 | +5.42 / -9.66 | 60.8 / 39.2 | 7.8 / 12.5 | +3.45 / +2.96 | 82 / 31 |
| BTC | 240 | off | 32 (16) | +5.80 / -7.34 | +5.11 / -7.94 | 68.8 / 31.2 | 9.6 / 15.0 | +0.61 / +5.15 | 32 / 0 |
| BTC | 240 | on | 27 (14) | +5.91 / -7.24 | +5.33 / -7.74 | 66.7 / 33.3 | 9.6 / 14.9 | +0.76 / +5.10 | 37 / 10 |
| XAU | 1 | off | 4286 (2937) | -48.97 / -58.29 | -54.78 / -63.22 | 29.5 / 15.9 | 49.0 / 58.3 | -26.67 / -30.41 | 4286 / 0 |
| XAU | 1 | on | 1751 (1200) | -23.45 / -31.86 | -27.74 / -35.43 | 30.4 / 16.0 | 23.5 / 32.1 | -12.60 / -12.42 | 6599 / 4848 |
| XAU | 5 | off | 879 (602) | -12.19 / -17.80 | -14.79 / -20.06 | 54.3 / 20.8 | 12.7 / 18.1 | -4.92 / -7.64 | 879 / 0 |
| XAU | 5 | on | 117 (80) | -1.69 / -2.61 | -2.07 / -3.00 | 54.7 / 19.7 | 2.0 / 2.9 | -0.70 / -0.99 | 1572 / 1455 |
| XAU | 15 | off | 303 (208) | -1.10 / -9.63 | -2.13 / -10.46 | 66.0 / 22.1 | 3.5 / 9.9 | +0.74 / -1.82 | 303 / 0 |
| XAU | 15 | on | 81 (56) | -0.00 / -3.01 | -0.25 / -3.26 | 67.9 / 21.0 | 1.6 / 4.0 | -0.92 / +0.93 | 483 / 402 |
| XAU | 30 | off | 152 (104) | -1.64 / -4.09 | -2.06 / -4.52 | 69.1 / 26.3 | 2.9 / 5.9 | -0.97 / -0.68 | 152 / 0 |
| XAU | 30 | on | 74 (51) | -0.64 / -2.14 | -0.87 / -2.38 | 63.5 / 31.1 | 2.5 / 3.9 | -0.70 / +0.06 | 221 / 147 |
| XAU | 60 | off | 69 (47) | -2.39 / -0.07 | -2.56 / -0.29 | 63.8 / 31.9 | 5.5 / 4.6 | +1.65 / -3.97 | 69 / 0 |
| XAU | 60 | on | 43 (29) | -1.90 / +0.44 | -2.05 / +0.30 | 58.1 / 37.2 | 4.3 / 3.2 | +0.86 / -2.74 | 95 / 52 |
| XAU | 120 | off | 38 (26) | -2.65 / +1.24 | -2.78 / +1.12 | 60.5 / 39.5 | 5.1 / 5.2 | +1.54 / -4.13 | 38 / 0 |
| XAU | 120 | on | 28 (19) | -1.62 / +0.56 | -1.70 / +0.47 | 60.7 / 39.3 | 3.5 / 4.4 | +0.40 / -2.01 | 47 / 19 |
| XAU | 240 | off | 23 (16) | -0.60 / -0.36 | -0.67 / -0.43 | 69.6 / 30.4 | 2.8 / 3.9 | +0.02 / -0.61 | 23 / 0 |
| XAU | 240 | on | 18 (12) | -0.89 / +0.10 | -0.95 / +0.04 | 66.7 / 33.3 | 3.0 / 3.3 | -0.69 / -0.20 | 27 / 9 |

Every number equals the stage-1 probe table of SPEC_trsi section 13 to the printed digits.

Reading the table:
- **Trade frequency.** About 16 trades a year on 4-hour charts and about 4,800 on BTC 1. Average holds are 6.5-9.7
  bars.
- **Low timeframes lose to costs.** On BTC 1 / 5 and XAU 1 the average move per trade is a few times the round
  trip, so costs dominate.
  - BTC 5, filter off: +1.09 % in the TradingView view, -33.53 % with our costs (2,072 trades x about 0.02 %
    extra per round trip).
  - XAU 1 wins only 29.5 % (normal) and 15.9 % (inverted): most moves are smaller than the round-trip cost, so
    BOTH directions lose.
- **The inverted direction is nearly the gross mirror minus twice the costs.** It is positive only where the
  normal direction loses gross: BTC 30, XAU 60 / 120.
- **Stress costs** (`runs_stress`, normal, mag):

  | cell | filter off | filter on |
  |---|---|---|
  | BTC 60 | -1.36 % | +2.18 % |
  | BTC 120 | +6.61 % | +3.82 % |
  | BTC 240 | +4.11 % | +4.48 % |
  | XAU 60 | -3.70 % | -2.77 % |
- **Data checks.** `zero_qty` and `eq_le_zero` are 0 in every run. 'end' trades: BTC 5 and BTC 15, one each.

## 7. Where the SPEC and the Pine (or the data) differ

- **SPEC section 7, if / elif.** SPEC writes the two orders as `if / elif`; the Pine has two independent `if`s
  (L713, L715). They are equivalent, as they cannot both hold. The module implements the Pine's form.
- **SPEC section 13, 'end' trades.** "No 'end' trade at the defaults" is wrong: BTC 5 and BTC 15 have one each
  (Q10). The trade counts and net % of the probe are right.
- **SPEC section 1, where `trsiInv` is declared.** It is declared after the filter block (L682-683), not before
  the BEGIN marker as INVERT_SPEC M8 suggests. This changes no order.
- **SPEC section 14, the direction dimension's name.** The calibration grid should name it `inv`, because
  `calib_analyze.py` finds the direction dimension by name, and `trsiInv` is not among `DIR_NAMES`. The module
  accepts both names. The orchestrator's task text asks for "trsiInv as a categorical dimension": either keep the
  dimension's `name` as `inv` with a note that it is the Pine's `trsiInv`, or add 'trsiinv' to `DIR_NAMES`. This
  is the orchestrator's choice.

## 8. Calibration grid (for `$W/CALIB_SPEC.md`; SPEC_trsi section 14 and the task)

| dimension | values | kind |
|---|---|---|
| `rsiLen` | 2, 3, 5, 8 | ordinal, signal |
| `maLen` | 50, 100, 200, 400 | ordinal, signal |
| `useEma` | False, True | categorical, signal |
| `entryLvl` | 20, 30, 40, 50 | ordinal, signal |
| `priorLvl` | 60, 75, 90 | ordinal, signal |
| `fgfOn` | False, True | categorical, signal (as `calib_apex.py`) |
| `fgfTf` | "15", "60", "240" | ordinal, signal; `fgfParentTf` = T and `fgfZTf1/2/3` = T / 2T / 4T, as `calib_fgds.py`; None with the filter off |
| `fgfBandAtr` | 0.0, 0.25, 0.75 | ordinal, signal (as `calib_fgds.py`); None with the filter off |
| `trsiInv` (alias `inv`) | False, True | categorical, exit |
| `exitLvl` | 40, 50, 60 | ordinal, exit |

- **Size.** 384 strategy signal settings x 10 filter states x 6 exit settings = 23,040 per cell.
- **Defaults.** The script's default setting is one grid point. With `fgfOn` False, the grid point is the
  unfused original's default.
- **No blocked-signal close.** The script has none, so there is no "filter on without the blocked close" state.
- **Scoring:** `path='mag'` (== 'tv'), `cost='ours'`.
- **Speed.**
  - One `simulate` on BTC 1 takes 13-16 ms, and `summary` 1 ms.
  - `prepare` reuses its caches: RSI per `rsiLen`, MA per (`maLen`, `useEma`), `buyOk` per filter state.
  - BTC 1 with the filter on takes 1.8 s cold.
  - Build `long_cond` per signal setting inside the worker. The module does it in `prepare`; a calibration
    runner should hold at most a few P per worker (about 20 MB each on BTC 1).
- **Eligible pool (probe, SPEC section 14).** XAU 240 has no setting with 30 trades in each half, and BTC 240 /
  XAU 120 have a small eligible pool.
- **The direction control (rule C step 5) is nearly mechanical here (P1, P6).** The flipped twin has the same
  bars with the gross move negated.

## 9. Tests (`tests_trsi.py`, log `tests_trsi.log`: 203 PASS, 0 FAIL, 174 s, after the stage-4 audit)

- **T1** A == B == canonical: 360 reconcile cases plus 200 supplementary, on 10 cells, full windows.
- **T2** the builders' saved trade lists and summaries == canonical.
- **T3** mag == tv on 14 cells; chart 1; a fake sub-bar; "Candle open" / "Candle close"; Tick == Candle close; a
  corrupted table is refused.
- **T4** mag vs the pure-Python sub-bar reference, 30 random 2-month settings.
- **T5** money recomputed from the trade list: 6 cells x 24 runs.
- **T12** (added by the stage-4 audit) the same recomputation on windows centred inside a trade, so that a trade
  spans the mid-point and the account is in a trade at the mid bar. At the defaults no trade spans the mid-point
  of any cell, so T5 could not tell an entry-time split from an exit-time one, nor `mid_j` from the bar before it.
- **T6** P1, P2, P4, P5, P6 and the static input check.
- **T7** P3: the unfused original, 22 cases.
- **T8** rsiFlat.
- **T9** intrabar independence, with controls.
- **T10** interface.
- **T11** timing: BTC 1 `prepare` 1.8 s, `simulate` 13-16 ms.

Each section runs in its own process, one at a time; peak memory is 2.0 GB.

## 10. Not reproduced / limits

- **TradingView itself.** Nothing can be compiled or backtested here. Q2-Q4, Q8, Q10-Q12 are readings of its
  engine.
- **Unknown symbol parameters.** The lot step of the symbol the user runs (`qtyStep` measures it) and
  TradingView's float order inside `ta.rsi` (`rsiFlat` measures it) are unknown.
  - Stage-4 audit measure of the RSI float order: computing the RMA as `(prev * (len - 1) + x) / len` instead of
    the documented `alpha * x + (1 - alpha) * prev` flips these `longCond` bars at the defaults (RSI values differ
    by at most 4e-14): BTC 1 333 of 19,972, BTC 5 15 of 4,074, BTC 30 2 of 568, BTC 120 2 of 126, XAU 1 124 of
    8,171, XAU 5 8 of 1,656, XAU 30 1 of 281; none on BTC 15 / 60 / 240 and XAU 15 / 60 / 120 / 240. These are
    ties (a fall of the RSI below 1e-9); the low-timeframe cells can move by a few trades. An SMA kept as a
    running sum instead of a fresh sum flips 1 bar (BTC 1).
- **TradingView's report and history limits.** The report keeps about 9,000 trades, and 1-minute history without
  Deep Backtesting is short. BTC 1 filter off has 9,688 trades over the window, more than TradingView would show.
- **Window start.** The replica starts flat at the window start and counts the FGD counters from there.
  TradingView trades and counts from the chart's first bar.
- **Data feed.** Another feed (another exchange's BTC, another gold feed) changes the closes and so every
  signal.
- **Not needed here.** Seconds timeframes are not used (filter zones 5 / 6 are off by default). Volume is not
  used.
- **Filter residuals.** `fgf.py`'s own residuals (`reconcile_fgf.md`) are inherited with the filter on.
- **Display only.** Drawing, `alertcondition` (which a strategy cannot fire) and `alert()` are ignored.
