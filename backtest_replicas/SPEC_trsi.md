# SPEC_trsi: Triple RSI Pullback FGF [Update 1] (key `trsi`), stage 1 brief

Work dir `$W` = `/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/`.
Read first: `$W/REPLICA_SPEC.md` (stages, interface, data, windows, cost modes), `$W/SPEC_AH.md` (Pine
built-ins, the broker rules), `$W/SWEEP_AH_SPEC.md` section 2 (prepare / simulate, 'mag', 'stress', fair
halves), `$W/fgf.py` (docstring and `fgf_permissions`) with `$W/reconcile_fgf.md`, and `$W/hrd.py`
(`summary_fast`, `summarize`) as the worked example of the summary fields.

Ground truth: `/home/user/master/Triple_RSI_Pullback_Strategy_FGF.pine` at HEAD (744 lines, Pine v6, Update 1
built in; `Lnnn` below are its line numbers). The unfused original is
`/home/user/master/Triple_RSI_Pullback_Strategy.pine` (26 lines, Pine v5). Where this brief and the Pine
disagree, the Pine wins; say so in your notes. Builders write `$W/trsi_a.py` / `$W/trsi_b.py` and
`$W/trsi_<a|b>_notes.md`, without reading the other build. Never edit an existing module. Never write
inside `/home/user/master`. `python3 -I`, at most 2 processes, under 3 GB each.

The stage-1 probes are in `$W/trsi_spec_tmp/` (`probe.py`, `probe2.py` .. `probe5.py`, `probe_*.json`).
**Builders must NOT read anything in that directory** (the two builds must not share one implementation's
mistakes). Probe numbers are quoted below as "probe, unverified": one plain implementation, no
cross-check. If your two builds agree with each other and not with a probe number, trust the builds.

Nine facts shape everything below:

1. **The strategy is tiny and lives at the bar close.** One RSI, one moving average, one entry rule, one
   exit rule (L697-716). `process_orders_on_close=true`: the entry and the exit are market orders placed
   in the run at the bar's close and filled at THAT close. There is no stop, no target, no trailing, no
   `strategy.exit`, no price order, no session, no day boundary, no time zone, no cooldown, no daily
   limit, no `request.security` outside the filter block.
2. **Long only in the normal frame; flat only.** An entry is placed only while flat, an exit only while
   in the trade: the two can never be placed in the same run (section 7), so no trade opens and closes
   on one bar (except the 'end' close of a trade entered on the last window bar).
3. **The filter gates the entry only, with `fgfBuyOk`** (L709). `fgfSellOk` is never read; "Allow sells"
   changes nothing. The exit is never gated.
4. **Update 1 (`trsiInv`, L683) trades the same candles at the same prices on the other side.** Every
   decision is taken on the mirrored position (L707); the inverted trade list has exactly the bars and
   prices of the normal one, with `dir = -1` (only quantities, P/L and equity differ). There is no older
   reverse option in this script.
5. **'mag' == 'tv' by construction.** The Bar Magnifier only changes how TradingView fills price orders
   (stop, limit, trailing) inside a bar; this script has none, and every fill is at a bar close. The
   filter's "Check price on" does not make any decision depend on intrabar data either (section 5.3).
   So the TradingView view (path 'tv', cost 'tv') and the calibration view (path 'mag', cost 'ours')
   differ by costs only.
6. **Sizing: 100 % of equity per trade, compounding**, 10,000 initial capital, no margin check
   (`margin_long = margin_short = 0`). Quantity = equity / close, rounded DOWN to the symbol's lot step
   (assumption Q3: BTC 0.000001, XAU 1 unit).
7. **Costs per side: 0.01 % of the fill value ('tv')**, no slippage. 'ours' is about 2x that on BTC and
   1.2x on gold; with an average hold of about 7 bars the gross edge per trade is small on the low
   timeframes (probe: BTC 1 loses 83 % with 'tv', 98 % with 'ours', filter off).
8. **The filter block (L100-680) is byte-identical** to `FlashGold_Direction_Filter_v1_2.pine` and to the
   ApexForge FGF copy (checked with `cmp`), and to the block `fgf.py` replicates (the trailing-TP XPW file)
   except `FGF_FORCE_OVERLAY = false` (drawing only). Every filter input default equals `fgf.DEFAULTS`,
   `fgfOn = true` included (L106). Use `fgf.fgf_permissions`; never reimplement the filter.
9. **Low trade counts on high timeframes.** Default inputs, filter off: 32 trades on BTC 240 in two years,
   23 on XAU 240 in 1.5 years (probe). The calibration rule needs 30 trades in each half: on XAU 240 no
   setting of any reasonable grid gets there (section 14).

---------------------------------------------------------------------------------------------------

## 1. What the file is made of

| part | lines | replica |
|---|---|---|
| header (Update 1 text, description) | 1-89 | read it; it states the properties tested in section 8 |
| `strategy()` | 90 | section 2 |
| strategy inputs | 92-97 | section 3 |
| FlashGold Direction Filter block | 100-680 | `$W/fgf.py` (fact 8) |
| `trsiInv` input (Update 1) | 682-683 | section 8. Declared AFTER the filter block (the Pine comment: "after every other input on purpose"), not just before the BEGIN marker as `INVERT_SPEC.md` M8 suggests: the Pine wins; it changes no order |
| filter outputs (Data Window plots) | 685-694 | ignored |
| RSI, MA, conditions | 696-702 | `prepare` (+ `r` for the exit in `simulate`), section 4 |
| gate, mirror, orders | 704-716 | `simulate`, sections 7 and 8 |
| FGD counters | 718-726 | `simulate` (they read the position), section 7 |
| marks, alertconditions, alerts | 728-744 | ignored (display / alerts only) |

---------------------------------------------------------------------------------------------------

## 2. The `strategy()` call (L90)

```
strategy("Triple RSI Pullback FGF [Update 1]", "Triple RSI FGF U1", overlay=true, initial_capital=10000,
  default_qty_type=strategy.percent_of_equity, default_qty_value=100, commission_type=strategy.commission.percent,
  commission_value=0.01, process_orders_on_close=true, margin_long=0, margin_short=0, max_bars_back=500,
  max_lines_count=500, max_labels_count=500)
```

| argument | meaning for the replica |
|---|---|
| `initial_capital=10000` | `INITIAL_CAPITAL = 10000.0` (not the 1,000,000 of SPEC_AH rule 7). Net % depends on it only through the XAU lot step (Q3) |
| `default_qty_type=percent_of_equity`, `default_qty_value=100` | neither `strategy.entry` call passes `qty`: every entry's quantity = 100 % x `strategy.equity` / price, rounded down to the lot step (section 9, Q3) |
| `commission_type=percent`, `commission_value=0.01` | cost mode 'tv': 0.01 % of the fill value (`qty * price * 0.0001`) per fill, entry and exit |
| not set: `slippage` | 0: fills at the raw close |
| `process_orders_on_close=true` | a market order placed in the run of bar j (`strategy.entry`, `strategy.close`) fills at the CLOSE of bar j (SPEC_AH rule 1 does NOT apply) |
| not set: `calc_on_every_tick` | false: one run per bar at its close, on history AND live (a realtime bar runs once, at its close, where `barstate.isconfirmed` is true) |
| not set: `calc_on_order_fills` | false: no extra run after a fill |
| not set: `pyramiding` | 0 (the Pine default): irrelevant, the script only enters while flat |
| `margin_long=0`, `margin_short=0` | no margin requirement, no margin call, no order rejected for lack of funds. The header (L76-81) says why: v6 would check 100 % margin by default, v5 did not; 0 keeps the v5 behaviour. Not modelled because there is nothing to model |
| not set: `close_entries_rule` | FIFO; irrelevant (one trade open at a time) |
| not set: `use_bar_magnifier` | false = path 'tv'; 'mag' = on, identical here (fact 5) |
| `max_bars_back=500` | history buffer. Irrelevant at the defaults (SMA 200). TradingView may refuse `maLen` above 500 with this buffer (a built-in SMA reads `maLen - 1` bars back; not verifiable here): the replica computes any length, the grid stays at 400 or below |
| `overlay`, `max_lines_count`, `max_labels_count`, the short title | drawing: ignored |

Symbol constants: `syminfo.mintick = 0.01`, `syminfo.pointvalue = 1`, both pairs (only the 'stress' tick
uses the mintick). `bar_index` = the row number in the data file; only differences of it are used.

---------------------------------------------------------------------------------------------------

## 3. Inputs

### 3.1 SIGNAL inputs -> `prepare(pair, chart_tf, params)`

| Pine variable | line | default | type, Pine bounds | role |
|---|---|---|---|---|
| `rsiLen` | 92 | 5 | int, minval 1 | `r = ta.rsi(close, rsiLen)` (also feeds the exit: `P` keeps `r`) |
| `maLen` | 93 | 200 | int, minval 1 | trend MA length |
| `useEma` | 94 | false | bool | EMA instead of SMA |
| `entryLvl` | 95 | 30.0 | float, no bounds | "Buy when RSI below" |
| `priorLvl` | 96 | 60.0 | float, no bounds | "RSI 3 days ago below" (3 CANDLES ago, L84-85) |
| `fgfOn` and every other trading input of the filter block (L106-116, L130-167) | | `fgf.DEFAULTS` | as `fgf._params` validates them | passed unchanged to `fgf.fgf_permissions`; the strategy reads `buyOk` only |

Replica controls of `prepare` (not Pine inputs): `start`, `end` (window by `t_close`, default the pair's
window of REPLICA_SPEC; the tests use 2-month windows), `rsiFlat` ('float' default, 'exact'; Q8).

### 3.2 ORDER / EXIT inputs -> `simulate(P, x)` (also accepted by `run` in one dict)

| name | default | role |
|---|---|---|
| `exitLvl` (L97) | 50.0 | float, no bounds: `exitCond = r > exitLvl` |
| `trsiInv` (L683), alias `inv` | false | Update 1 (section 8). If both keys are given they must agree (raise otherwise) |
| `path` | 'tv' | 'tv' or 'mag' (identical results, fact 5); anything else raises |
| `cost` | 'tv' | 'tv', 'ours', 'stress' (section 9) |
| `qtyStep` | None | None = the pair's lot step of Q3 (BTC 0.000001, XAU 1.0); a float > 0 = that step; 0 = no rounding. A replica control for the sensitivity of Q3; every saved / compared run uses None |

### 3.3 Accepted, no effect on any order (say so in the notes)

- `fgfAllowSell` (L116): it changes `fgfSellOk` only, which this script never reads (the header says so,
  L17-18). A test checks it (section 13).
- The FGD counters and the filter's Data Window outputs: reported in the summary (section 12), never
  traded on.

### 3.4 Drawing / alerts only: listed once, ignored (accepted and ignored by `prepare`)

`fgfShowBg`, `fgfShowLv`, `fgfSigMark`, `fgfShowTbl`, `fgfTblPos` (L117-121), `fgsShow`, `fgsWin`, `fgsH`
(L124-126: the direction score, status box and one Data Window plot only), `FGF_FORCE_OVERLAY` (constant),
the plots L686-694, L725-731, the alertconditions L734-735 (a strategy cannot fire them) and the `alert()`
calls L738-744.

---------------------------------------------------------------------------------------------------

## 4. `prepare`: the series and the signal

All series on the chart timeframe's own bars (`$W/data/<PAIR>_<TF>.parquet`, column `close`), computed from
the FIRST row of the data file (warm-up), then sliced to the window rows `w0 .. w1-1` with
`w0 = searchsorted(t_close, start, 'left')`, `w1 = searchsorted(t_close, end, 'right')` (the same rows as
`fgf.fgf_permissions` returns). The window starts years after the data (BTC 2012, XAU 2011), so no seed
choice below changes a window value except through float rounding.

### 4.1 RSI (L697), literally, in float64 (Q8)

```
u[i] = max(close[i] - close[i-1], 0.0) ;  d[i] = max(close[i-1] - close[i], 0.0)       (i >= 1; na at i = 0)
up[L] = (u[1] + ... + u[L]) / L ;  dn[L] = (d[1] + ... + d[L]) / L                       (L = rsiLen; summed in row order)
up[i] = alpha * u[i] + (1.0 - alpha) * up[i-1] ;  dn[i] likewise                          (i > L, alpha = 1.0 / L)
r[i]  = 100.0 if dn[i] == 0.0  else  0.0 if up[i] == 0.0  else  100.0 - 100.0 / (1.0 + up[i] / dn[i])
r[i]  = na for i < L
```
Exactly the expression and operation order of `gvl._rsi` / `fgf._tdi_dir` (verified against TradingView
exports through the filter's TDI). Write it out yourself; do not import it from another module.

### 4.2 Trend MA (L698)

- `useEma` false: `ta.sma(close, maLen)`: a fresh sum per row, oldest to newest, divided by `maLen`; na for
  the first `maLen - 1` rows.
- `useEma` true: `ta.ema(close, maLen)`: `alpha = 2.0 / (maLen + 1)`, `ema[0] = close[0]`,
  `ema[i] = alpha * close[i] + (1.0 - alpha) * ema[i-1]` (seeded with the first value, SPEC_AH).

### 4.3 Conditions (L700-702)

```
down3[i]    = r[i] < r[i-1]  and  r[i-1] < r[i-2]  and  r[i-2] < r[i-3]
longCond[i] = r[i] < entryLvl  and  down3[i]  and  r[i-3] < priorLvl  and  close[i] > ma[i]
exitCond[i] = r[i] > exitLvl                                   (in simulate: exitLvl is an exit input)
```
Every comparison with na is false (so `longCond` and `exitCond` are false where `r`, `r[1..3]` or `ma` is
na). Strict inequalities everywhere, no tolerance. `r[i-3]` is the RSI three ROWS earlier (on gold across a
weekend gap too: the series is consecutive bars, as on TradingView). No `[n]` reaches before row 0 inside a
window.

### 4.4 The filter

`buyOk[j]` = `fgf.fgf_permissions(pair, chart_tf, start, end, fgf_params)['buyOk']` for the window rows,
where `fgf_params` = every `fgf*` key of `params` (unknown keys are ignored by `fgf._params`; display keys
too). With `fgfOn` false `fgf` returns all-True; a build may skip the call and use all-True. Nothing else of
the filter is read.

### 4.5 What `P` holds

Window arrays (length `n = w1 - w0`): `t_close` (int), `close` (float), `r` (float, for `exitCond`),
`long_cond` (bool), `buy_ok` (bool), kept SEPARATE (the FGD counters need both); scalars: pair, tf, `w0`,
`w1`, `start`, `end`, `n`, the resolved params, `lot_step` (Q3), `rsiFlat`. Diagnostics (from `P`, counted
over the window): `sig_bars` = bars with `long_cond`, `sig_bars_ok` = bars with `long_cond and buy_ok`,
`ulp_sig` = `long_cond` bars where one of the three falls of `down3` is smaller than 1e-9 (Q8).

---------------------------------------------------------------------------------------------------

## 5. How TradingView runs this script on history

### 5.1 One run per bar

One script run per chart bar, at its close (`calc_on_every_tick` and `calc_on_order_fills` off). In that
run the filter block computes `fgfBuyOk`, then L697-726 run in order with `strategy.position_size` as left
by the previous bars' fills (nothing fills inside a bar: there is no price order). Then the orders placed
in the run fill at the bar's close (`process_orders_on_close`). The next bar's run sees the new position.

### 5.2 Position and equity the script sees in the run of bar j

`strategy.position_size` = the real position after bar j-1's close fills (+qty long, -qty short, 0 flat).
`strategy.equity` = cash + open P/L at close[j] (cash = 10,000 + closed P/L - every cost paid so far). The
entry is placed only while flat, so the equity that sizes it is the cash.

### 5.3 "Check price on" (`fgfCheck`) and intrabar data

On history every bar is confirmed (`fgfLiveBar = not barstate.isconfirmed` is false, L406), so:
- "Tick" and "Candle close": the clock is the bar's `time_close`, the price compared to the level is the
  bar's close (L412-413, L475);
- "Candle open": the clock is the bar's `time` (open), the price is the bar's open, the arm in force is the
  latest filter candle closed by the bar's open (L407, L424, L475).
None of them reads anything inside the bar: the chart bar's open or close and filter-timeframe candles that
have closed. `fgf.py` implements the three modes this way. Live, this strategy still runs once per bar at
its close (`calc_on_every_tick` off), where `barstate.isconfirmed` is true, so the live branches of the
filter (L406-413 with `fgfLiveBar` true, `timenow`) never decide an order either. The Bar Magnifier changes
the fills of price orders only (SWEEP_AH_SPEC section 2); this script has none. Hence 'mag' == 'tv' for
every input, every chart and every "Check price on" mode, and the decision never depends on intrabar data.

---------------------------------------------------------------------------------------------------

## 6. The broker

There is nothing intrabar. Per window bar j, in this order:

**Step A, the script run** (section 7) with `pos` (real side x quantity) left by bar j-1. It places at most
ONE order: an entry or a close.

**Step B, fill at `c = close[j]`.** Entry: `qty` per section 9; if `qty > 0` open a trade (real side
`dir`, `entry_px = c`, `entry_bar = j`, `eq_before = cash`), `cash -= cost(qty, c)`; if `qty <= 0` nothing
happens (`zero_qty += 1`). Close: `pnl_gross = dir * qty * (c - entry_px)`, `cash += pnl_gross -
cost(qty, c)`, the trade is recorded (`exit_kind = 'rsi'`), `pos = 0`.

**Step C, bar-close equity** `E[j] = cash + dir * qty * (c - entry_px)` while a trade is open, else `cash`;
`in_pos[j]` = a trade is open after step B.

**Window.** Flat with `cash = 10,000` before the first window bar (an entry on the first window bar is
allowed: its signal uses the real earlier rows). At the last window bar, after step B, an open trade is
closed at that close: kind `'end'`, exit cost of the cost mode charged, `exit_time = t_close[n-1]`. An entry
filled at the last close is therefore closed there as a zero-length 'end' trade (as `xpw23` / `danny` /
`engine.py` do for process-on-close fills; probe: none at the defaults).

---------------------------------------------------------------------------------------------------

## 7. The script run at the close of bar j (L704-726), in the Pine's order

```
posN    = -pos if inv else pos                    # L707 (pos = strategy.position_size, signed, before this run's fill)
flat    = posN == 0                               # L708 (side-independent)
go      = long_cond[j] and buy_ok[j]              # L709 (buy_ok = fgfBuyOk: the signal's side, normal frame)
blocked = long_cond[j] and not buy_ok[j]          # L710
if go and flat:                                   # L713-714
    place ENTRY: market, side = -1 if inv else +1, id "Short" if inv else "Long"
elif exitCond[j] and posN > 0:                    # L715-716 (r[j] > exitLvl)
    place CLOSE of the open trade (strategy.close(id), market)
if long_cond[j] and flat:                         # L719-724 (the FGD counters)
    raw_long += 1
    if not buy_ok[j]: blocked_long += 1
```
- The `elif` is exact, not a choice: `flat` and `posN > 0` exclude each other, so both `if`s of the Pine can
  never place in the same run. Consequence: a trade is held at least one bar; on its entry bar an
  `exitCond` that is already true (possible when `exitLvl < r < entryLvl`) is ignored; the trade then closes
  at the first LATER close with `r > exitLvl`.
- A `longCond` bar while in a trade is ignored (no pyramiding, no reversal, no re-entry); the counters do
  not count it (they need `flat`). The entry bar itself IS counted (`flat` is read before the fill).
- With `pos != 0`, `posN > 0` always holds (the script never holds a normal-frame short), so an open trade
  is closed by the first later bar with `exitCond`.
- `blocked` while flat places nothing and closes nothing (L47-50).
- `raw_short = blocked_short = 0` always (the signal is long only, normal frame).

---------------------------------------------------------------------------------------------------

## 8. `inv` = "Inverted direction" (`trsiInv`), line by line, and against INVERT_SPEC.md

| line | Pine | replica | INVERT_SPEC rule |
|---|---|---|---|
| 683 | `trsiInv = input.bool(false, ...)` | `inv` / `trsiInv` in `simulate` | input, off by default (declared after the filter block: section 1) |
| 707 | `trsiPosN = trsiInv ? -strategy.position_size : strategy.position_size` | `posN` | M1: decisions read the mirrored position |
| 708 | `trsiFlat = trsiPosN == 0` | `flat` | M1: side-independent read, unchanged |
| 709-710 | `trsiGo = longCond and fgfBuyOk`, `trsiBlocked` | `go`, `blocked` | M1 / M5: the gate in the normal frame (`fgfBuyOk`, never `fgfSellOk`); "Allow buys" keeps the signal's meaning |
| 711 | `trsiId = trsiInv ? "Short" : "Long"` | id | M2: the close names the trade really open |
| 713-714 | `strategy.entry(trsiId, trsiInv ? strategy.short : strategy.long, comment=...)` | entry side `-1` / `+1` | M2: market stays market, same candle, same price |
| 715-716 | `if exitCond and trsiPosN > 0: strategy.close(trsiId, ...)` | close | M1 + M3: nothing to mirror (no distance, no price) |
| 719-726 | counters on `longCond and trsiFlat` | `raw_long`, `blocked_long` | M6: FGD rows stay in the normal frame |
| 729-744 | marks, alertconditions held off, alert texts | ignored | M6 |
| - | sizing: `percent_of_equity` on the real equity | section 9 | M4: the real trade |

There is no older reverse option (M7 does not apply). The filter block is untouched (M8).

Properties both builders test (stage 2) and stage 3 keeps as tests:
- P1 **Same candles, same prices.** For any setting, `inv` True and False give the same list of
  (`entry_bar`, `exit_bar`, `entry_px`, `exit_px`, `exit_kind`), provided `zero_qty == 0` in both runs (a
  quantity of 0 leaves the account flat and can shift every later trade). `dir` is +1 / -1, `sig` +1 in
  both. `raw_long`, `blocked_long`, `sig_bars` are equal.
- P2 **Mirror on single decisions**: for a sample of bars, the decision (enter / close / nothing) taken with
  `inv` on from real position p equals the decision with `inv` off from -p, with the order's side mirrored.
- P3 `fgfOn` False, `inv` False reproduces the unfused original
  (`Triple_RSI_Pullback_Strategy.pine`: `longCond and strategy.position_size == 0` -> entry "Long";
  `exitCond and strategy.position_size > 0` -> close "Long"; same Properties; v5 had no margin check, the
  fused file sets 0). Write a separate plain-Python reference of those 26 lines for this check.
- P4 `fgfAllowBuy` False (filter on): zero trades in both directions, `raw_long = blocked_long = sig_bars`
  (all flat).
- P5 `fgfAllowSell` False: identical results to the default (section 3.3).
- P6 Gross mirror: per trade, `pnl_gross(inv) / qty(inv) = -pnl_gross(normal) / qty(normal)` (to 1e-9 of
  the price move).

---------------------------------------------------------------------------------------------------

## 9. Sizing, money, costs

**Quantity** (Q3), at the entry bar's close:
```
q    = cash * 100.0 / 100.0 / c                  # strategy.equity (flat = cash) x 100 % / (close x pointvalue 1)
step = qtyStep if qtyStep is not None else (0.000001 if pair == 'BTC' else 1.0)
qty  = floor(q / step + 1e-9) * step   if step > 0 else q
```
No adjustment for the commission (Q4). `qty <= 0` places nothing (`zero_qty`; with these defaults and
windows the probe never hit it).

**Costs per fill, per unit**: `cost(qty, px) = qty * (fixed + frac * px)`.

| mode | `fixed`, `frac` | meaning |
|---|---|---|
| 'tv' | `(0, 0.0001)` both pairs | the script's Properties: 0.01 % of the fill value per fill, no slippage |
| 'ours' | BTC `(0.10, 0.0002)`, XAU `(0.15, 0)` | replaces the commission (REPLICA_SPEC) |
| 'stress' | BTC `(0.11, 0.00035)`, XAU `(0.26, 0)` | the stress tick (0.01 per fill) is a cost; prices stay raw (as `hrd` / `gvl` / `amvi`) |

Per round trip at the window medians (gold about $1,250, BTC about $90,000): 'tv' 0.020 % of the value on
both; 'ours' BTC 0.040 % (+ $0.20 per unit, 0.0002 %), XAU $0.30 = 0.024 %; 'stress' BTC 0.070 % + $0.22 per
unit, XAU $0.52 = 0.042 %.

**Money.** `cash` starts at 10,000; a fill's cost is charged when it happens and changes the next quantity.
`pnl = pnl_gross - entry cost - exit cost`. `eq_before` = cash just before the entry fill (= the equity that
sized it, before its own cost). Equity can only go below zero if a short loses more than 100 % inside one
trade (no margin call exists to stop it): flag it (`eq_le_zero`, expected 0).

**R**: none. There is no stop, so no R multiple; the summary is in money and percent only.

---------------------------------------------------------------------------------------------------

## 10. Assumptions (one each; both builders implement exactly these)

| id | assumption | why |
|---|---|---|
| Q1 | One run per bar at its close; nothing else runs (no tick, no post-fill run). | `calc_on_every_tick`, `calc_on_order_fills` off; documented history behaviour; live is the same here (5.3). |
| Q2 | A market order placed in the run of bar j fills at close[j]; an entry and a close are never placed in the same run (section 7). | `process_orders_on_close=true` (the header L87-88 says the same). |
| Q3 | Quantity = `floor(equity / close / step + 1e-9) * step`, step BTC 0.000001, XAU 1 unit, equity = `strategy.equity` at that close (flat: the cash). | TradingView rounds a `percent_of_equity` quantity down to the symbol's lot step (the orchestrator's premise). BTC: the Pine reference gives 0.000001 BTC as Bitcoin's smallest amount (`syminfo.mincontract`); any finer step changes a 0.1 BTC order by under 1e-5. XAU: the repository's TradingView gold exports came from OANDA:XAUUSD, which trades whole units (ounces); 10,000 buys about 7.3-8.7 oz (gold $1,150-1,365), so the step costs up to about 14 % of the size (probe: XAU 1 'tv' -52.1 % unrounded vs -49.0 % rounded). The `qtyStep` control measures it; stage 3 reports the default XAU cells with `qtyStep = 0` too. |
| Q4 | No reduction of the quantity for the commission; the commission is charged on top. | With margin 0 nothing has to fit inside the equity. At 0.01 % the alternative changes the size by 1e-4. |
| Q5 | `strategy.close(id)` closes the whole open trade of that id at the close; `strategy.entry` while flat opens exactly `qty`. | One trade at a time; documented. |
| Q6 | `ta.rsi` = section 4.1 (Wilder RMA seeded with the mean of rows 1..L; `dn == 0` -> 100, then `up == 0` -> 0). | Built-in RSI definition; the project's verified convention (`fgf`, `gvl`). |
| Q7 | `ta.sma` = fresh sum oldest to newest / length; `ta.ema` seeded with the first value. | SPEC_AH; ties `close == ma` to the last bit are practically impossible on a falling-RSI bar; the EMA seed is decades of bars before the window. |
| Q8 | `rsiFlat = 'float'`: RSI compared as computed in float64 by 4.1, no tolerance. On a bar with `close == close[1]` the RSI is mathematically unchanged, but `up` and `dn` are both multiplied by `1 - alpha` and the ratio can move by one ulp, so `r < r[1]` can hold by 1e-14: such a bar counts as a fall. Control `rsiFlat = 'exact'`: on a row `i > L` with `close[i] == close[i-1]`, `r[i] = r[i-1]` (the exact value; `up` / `dn` still updated). | TradingView computes in IEEE double with the documented `pine_rma` / `pine_rsi` order; the replica cannot know its internal order, so it implements the documented one literally. It matters: probe, default inputs, `ulp_sig` = 180 of 19,972 signal bars on BTC 1, 10 of 4,074 on BTC 5, 1 of 248 on BTC 60, 63 of 8,171 on XAU 1; 0 with `rsiLen` 2 (`1 - alpha = 0.5` is exact). Report `ulp_sig` in every summary and the 'exact' result for the default cells in stage 3. |
| Q9 | Any comparison with na is false; `longCond` is false while `r[i-3]` or `ma` is na. | Pine semantics (v5 and v6). |
| Q10 | Window: flat at its first bar; orders of the last bar fill at its close; a trade still open is closed there ('end', exit cost charged). | REPLICA_SPEC; the convention of the process-on-close replicas (`xpw23`, `danny`). |
| Q11 | `qty <= 0` places no order and the account stays flat (`zero_qty`). | TradingView places no order of size 0. Degenerate (equity under one ounce of gold). |
| Q12 | The FGD counters count window bars only (from the window start, flat). | TradingView counts from the chart's first bar; the replica's account starts at the window. |

Facts, not assumptions: no gap, `na` price, stop / target ordering, same-bar entry-and-exit or exit re-send
question exists in this script; there is no `barstate.isrealtime` code that trades; `alert()` and
`alertcondition` never change an order.

---------------------------------------------------------------------------------------------------

## 11. What cannot be reproduced, and what the replica does instead

- **TradingView itself**: nothing can be compiled or backtested here. Q2-Q4, Q8 and Q11 are readings of its
  engine.
- **The symbol's lot step** (Q3): unknown for the symbol the user will run; `qtyStep` measures it.
- **TradingView's float rounding of the RSI** (Q8): `rsiFlat` measures it.
- **TradingView's report limits**: its report keeps about 9,000 trades (v6 drops the oldest), and a 1-minute
  chart loads far less than two years of bars without Deep Backtesting. BTC 1 filter off: about 9,700
  default trades (probe), so TradingView cannot show the full window on BTC 1 (or loose settings on 5).
  The replica has no limit and every bar of the window.
- **Bars of another feed**: Bitstamp BTC on a UTC grid; Dukascopy gold on TradingView-style 18:00-17:00 New
  York sessions. Another feed changes the closes and so every signal.
- **Seconds timeframes**: not used by the strategy; the filter's zones 5 / 6 ("1", "2") are off by default.
  Nothing else needs data below 1 minute.
- **Volume**: not used anywhere (gold's tick count is irrelevant).
- **Positions before the window**: on TradingView the script would have traded since the chart's first bar
  and could be in a trade at the window start; the replica starts flat (REPLICA_SPEC).
- **`fgf.py`'s own residuals** (`reconcile_fgf.md`): TDI float ties on 1- and 5-minute filter timeframes;
  the `""` timeframe inside the nested request.

---------------------------------------------------------------------------------------------------

## 12. Interface, trade record, summary

    prepare(pair, chart_tf, params=None) -> P
    simulate(P, x=None) -> R
    trades(P, R) -> DataFrame
    summary(P, R) -> dict
    run(pair, chart_tf, params=None) -> (trades, summary)        # splits one dict into 3.1 / 3.2 keys

`DEFAULTS` = every Pine default of 3.1 and 3.2 (so `fgfOn = True`, `trsiInv = False`) plus the replica
controls (`path` 'tv', `cost` 'tv', `qtyStep` None, `rsiFlat` 'float', `start` / `end` None = the pair's
window). `INITIAL_CAPITAL = 10000.0`. Unknown keys raise, except display keys (3.4) and `fgf*` keys
(validated by `fgf._params`). One numba kernel for steps A-C over the window bars. Speed: one `simulate` on
BTC "1" (1,039,430 bars) well under 1 s after compilation; first `prepare` under 2 minutes; under 3 GB.

`KINDS = ['', 'rsi', 'end']`.

**Trades**, one row per entry fill, in fill order:

| column | content |
|---|---|
| `dir` | REAL side, +1 / -1 |
| `sig` | normal-frame side of the signal: always +1 (`= dir` with `inv` off, `-dir` with it on) |
| `sig_bar`, `entry_bar`, `exit_bar` | file rows: where the order was placed (= `entry_bar`, it fills at that close), where it filled, where the trade closed |
| `entry_time`, `exit_time` | `t_close` of the entry bar / of the exit bar (both fills are at a close) |
| `entry_px`, `qty`, `exit_px` | the closes, units |
| `exit_kind` | 'rsi' (`strategy.close` on `exitCond`), 'end' |
| `pnl`, `pnl_gross`, `costs`, `eq_before` | section 9 |
| `r_entry`, `r_exit` | `r` at the entry bar and at the exit bar (diagnostics; `r_exit > exitLvl` for 'rsi') |
| `entry_comment`, `exit_comment` | optional: "Triple RSI BUY" / "Triple RSI SELL (inverted)"; "Triple RSI exit long" / "Triple RSI exit short"; 'end' -> "end" |

**Summary.** The common fields exactly as `hrd.summary_fast` + `hrd.summarize` define them, with
`INITIAL_CAPITAL = 10000`: `start, end, bars, trades, net_pct, pf, win_pct, max_dd_pct, max_dd_init_pct,
long, short, raw_long, raw_short, blocked_long, blocked_short, half1_pct, half2_pct, exposure,
final_equity, exit_rsi, exit_end, zero_length, h1r_pct, h2r_pct, h1_trades, h2_trades, avg_bars_held,
costs`.
- `long` / `short`: real sides. `raw_long` / `blocked_long`: the FGD counters of section 7 (normal frame,
  window bars, while flat). `raw_short = blocked_short = 0`.
- `win_pct` on `pnl > 0`; `pf = gross profit / gross loss` of `pnl` (inf / NaN as `hrd`).
- Equity curve: `[10,000] + E[0 .. n-1]` where `E[n-1]` is the equity after the 'end' close and its cost
  (= `final_equity`); running peak from 10,000; `max_dd_pct = max((peak - curve) / peak) * 100`,
  `max_dd_init_pct = max(peak - curve) / 10,000 * 100`. `mid = start + (end - start) // 2`; `mid_j` = last
  window bar with `t_close <= mid`; `half1_pct = (E[mid_j] - 10,000) / 100`, `half2_pct = (final_equity -
  E[mid_j]) / 100` (10,000 if `mid_j < 0`).
- `exposure` = share of window bars with `in_pos` true (a trade entered at bar k and closed at bar x
  counts bars k .. x-1). `avg_bars_held = mean(exit_bar - entry_bar)`; `zero_length` = trades with
  `entry_bar == exit_bar`.
- Fair halves (compounding sizing): trades ENTERED in each half by `entry_time <= mid` / `> mid`,
  `h1r_pct = 100 * (prod(1 + pnl / eq_before) - 1)`, 0 for an empty half, NaN if an `eq_before <= 0`;
  `h1_trades`, `h2_trades`.

Fields of this strategy: `sig_bars`, `sig_bars_ok`, `ulp_sig` (from `P`), `zero_qty`, `eq_le_zero`,
`qty_step` (the step used), `path`, `cost`, `inv`.

Comparing A and B: bars, kinds and counts exactly; prices, quantities, P/L and equity fields to a relative
1e-9. (Both builds must update `cash` in the order of section 6, or a lot-step floor can flip at a
boundary.)

---------------------------------------------------------------------------------------------------

## 13. Builders: outputs, self-checks, sanity numbers

- Saved trade lists (cost 'tv', path 'tv', default inputs): `$W/out/trsi_<a|b>_<PAIR>_<TF>.parquet` for BTC
  60, BTC 5, XAU 60, XAU 15, one file per cell with a column `variant` in `on_normal`, `off_normal`,
  `on_inv`, `off_inv` (filter on / off, `inv` off / on); summaries of the same 16 runs in
  `$W/out/trsi_<a|b>_summaries.json`.
- Hand traces from real data with the bars printed (close, r, r[1..3], ma, buyOk, position before, order,
  fill, cash before / after), at least 3 each: an 'rsi' exit; an 'end' exit (use 2-month windows that end
  inside a trade); a blocked signal while flat (nothing happens); a `longCond` bar while in a trade
  (ignored, not counted); an entry bar with `exitLvl < r < entryLvl` (e.g. `exitLvl` 25: no exit on the
  entry bar); an inverted trade next to its normal twin; a quantity against a direct evaluation of Q3 (a
  gold trade where the floor removes most of an ounce).
- P1-P6 of section 8. `path='mag'` returns the same as 'tv' (all four cells). `rsiFlat` 'exact' changes
  only signals counted in `ulp_sig` (every `long_cond` that differs between the two readings is on such a
  bar or a later bar whose `down3` used it).
- Cost modes against a direct recomputation from the trade list (qty x fixed + frac x px per fill, and the
  qty chain).
- Sanity numbers (probe, unverified, order of magnitude only; default inputs, path 'tv', cost 'tv', Q3 lot
  steps; "raw / blocked" are the FGD counters with the filter on):

  | cell | bars | `longCond` bars | filter off: trades, net % normal / inverted | win % normal / inverted | filter on: trades, net % normal / inverted | raw / blocked (on) | cost 'ours', normal: off / on |
  |---|---|---|---|---|---|---|---|
  | BTC 1 | 1,039,430 | 19,972 | 9,688: -83.35 / -87.82 | 55.8 / 27.3 | 4,025: -46.62 / -62.89 | 15,783 / 11,758 | -97.66 / -76.36 |
  | BTC 5 | 210,155 | 4,074 | 2,072: +1.09 / -57.55 | 65.9 / 26.7 | 326: -6.34 / -6.51 | 3,798 / 3,472 | -33.53 / -12.32 |
  | BTC 15 | 70,058 | 1,280 | 685: -2.75 / -23.36 | 66.0 / 28.6 | 187: +2.22 / -9.76 | 1,121 / 934 | -15.33 / -1.57 |
  | BTC 30 | 35,032 | 568 | 301: -16.88 / +4.44 | 64.8 / 32.6 | 140: -11.78 / +6.18 | 444 / 304 | -21.80 / -14.24 |
  | BTC 60 | 17,518 | 248 | 131: +5.35 / -11.52 | 66.4 / 32.1 | 85: +6.64 / -10.61 | 178 / 93 | +2.59 / +4.83 |
  | BTC 120 | 8,760 | 126 | 66: +10.21 / -12.37 | 63.6 / 34.8 | 51: +6.51 / -8.73 | 82 / 31 | +8.75 / +5.42 |
  | BTC 240 | 4,381 | 58 | 32: +5.80 / -7.34 | 68.8 / 31.2 | 27: +5.91 / -7.24 | 37 / 10 | +5.11 / +5.33 |
  | XAU 1 | 493,819 | 8,171 | 4,286: -48.97 / -58.29 | 29.5 / 15.9 | 1,751: -23.45 / -31.86 | 6,599 / 4,848 | -54.78 / -27.74 |
  | XAU 5 | 98,787 | 1,656 | 879: -12.19 / -17.80 | 54.3 / 20.8 | 117: -1.69 / -2.61 | 1,572 / 1,455 | -14.79 / -2.07 |
  | XAU 15 | 32,935 | 546 | 303: -1.10 / -9.63 | 66.0 / 22.1 | 81: -0.00 / -3.01 | 483 / 402 | -2.13 / -0.25 |
  | XAU 30 | 16,471 | 281 | 152: -1.64 / -4.09 | 69.1 / 26.3 | 74: -0.64 / -2.14 | 221 / 147 | -2.06 / -0.87 |
  | XAU 60 | 8,238 | 140 | 69: -2.39 / -0.07 | 63.8 / 31.9 | 43: -1.90 / +0.44 | 95 / 52 | -2.56 / -2.05 |
  | XAU 120 | 4,493 | 86 | 38: -2.65 / +1.24 | 60.5 / 39.5 | 28: -1.62 / +0.56 | 47 / 19 | -2.78 / -1.70 |
  | XAU 240 | 2,246 | 51 | 23: -0.60 / -0.36 | 69.6 / 30.4 | 18: -0.89 / +0.10 | 27 / 9 | -0.67 / -0.95 |

  Average hold 6.5 to 9.7 bars everywhere; no 'end' trade, no `zero_qty` at the defaults. On gold 1 minute
  more than half of the trades lose in BOTH directions (the move is smaller than the round-trip cost).
  `raw_long` is below `sig_bars`: signal bars inside a trade are not counted. Unrounded XAU quantities
  (`qtyStep = 0`) change XAU 1 'tv' normal from -48.97 % to -52.09 % and XAU 60 from -2.39 % to -2.57 %.

Additions for stage 3 (beyond REPLICA_SPEC):
- `out/inv_trsi_<PAIR>_<TF>.json`: the 16 keys of INV_BT_SPEC item 3; 'mag' rows equal 'tv' rows (say so in
  the table, keep them). Also store the default normal / inverted runs with `qtyStep = 0` (XAU) and with
  `rsiFlat = 'exact'` (both pairs) under `runs_controls`.
- Tests: P1-P6; 'mag' == 'tv' on every chart and for `fgfCheck` "Candle open" / "Candle close"; the mag
  sub-bar tests of REPLICA_SPEC reduce to that identity (there is no exit order to walk); fair halves, cost
  modes and the qty chain against a direct recomputation from the trade list; timing.
- Random reconcile settings must draw `rsiLen` 1 and 2, `maLen` 1, `useEma`, `exitLvl` below `entryLvl`,
  `priorLvl` above 100 (the condition then always holds) and below `entryLvl`, both directions, every cost
  mode, `qtyStep` 0, `rsiFlat` 'exact', and filter settings outside the grid: `fgfLast` "Candles" /
  "Minutes", `fgfCheck` "Candle open", `fgfAgainst` off, `fgfAllowBuy` off, `fgfTf` "" and "240".

---------------------------------------------------------------------------------------------------

## 14. Calibration grid proposal (for `$W/CALIB_SPEC.md`)

**23,040 settings per cell** (every pair and chart 1 .. 240) = 3,840 signal settings x 6 exit settings.

| dimension (Pine name) | values | kind | side | default | unused when |
|---|---|---|---|---|---|
| `rsiLen` | 2, 3, 5, 8 | ordinal | signal | 5 | |
| `maLen` | 50, 100, 200, 400 | ordinal | signal | 200 | |
| `useEma` | False, True | categorical | signal | False | |
| `entryLvl` | 20.0, 30.0, 40.0, 50.0 | ordinal | signal | 30.0 | |
| `priorLvl` | 60.0, 75.0, 90.0 | ordinal | signal | 60.0 | |
| `fgfOn` | False, True | categorical | signal | True | |
| `fgfTf` | "15", "60", "240" | ordinal | signal | "60" | `fgfOn` False (None) |
| `fgfBandAtr` | 0.0, 0.25, 0.75 | ordinal | signal | 0.25 | `fgfOn` False (None) |
| `inv` (= Pine `trsiInv`) | False, True | categorical | exit | False | |
| `exitLvl` | 40.0, 50.0, 60.0 | ordinal | exit | 50.0 | |

- Count: strategy signals 4 x 4 x 2 x 4 x 3 = 384; filter 1 (off) + 3 x 3 (on) = 10; exits 2 x 3 = 6:
  384 x 10 x 6 = 23,040. Rows with `fgfOn` False carry `fgfTf` / `fgfBandAtr` None (listed once).
- The filter dimensions are those of the other runners: `fgfOn` {False, True} as `calib_apex.py` /
  `calib_hrd.py` / `calib_gvl.py`; `fgfTf` and `fgfBandAtr` with the values of `calib_fgds.py` /
  `calib_amvi.py`, and `fgfTf` T moves the parent and the zones with it exactly as there: `fgfParentTf`
  = T, `fgfZTf1 / 2 / 3` = T / 2T / 4T (15 / 30 / 60, 60 / 120 / 240, 240 / 480 / 960). `fgfLvMode`,
  `fgfBurstAtr`, `fgfUseZones` stay at the defaults (they are the signal itself in `fgds`, not here).
  This script has no blocked-signal close, so there is no "on without the blocked close" state.
- The script's default is one grid point: (5, 200, False, 30, 60, filter on, "60", 0.25, normal, 50) =
  the fused file; with `fgfOn` False it is the unfused original's default, also a grid point.
- **Name of the direction dimension: `inv`, not `trsiInv`.** `calib_analyze.py` finds the direction
  dimension by name (`DIR_NAMES = ('inv', 'apxinv', 'hrdinv', 'xpwinv', 'direction', 'inverted')`, line
  40, and `next(...)` at line 202) and would fail on `trsiInv`; every other runner names it `inv`. The
  module accepts both keys. (The alternative is to add 'trsiinv' to `DIR_NAMES`: the orchestrator's call.)
- Everything else at the script defaults: the filter's other inputs (`fgfLast` "Until next signal",
  `fgfCheck` "Tick", `fgfAgainst` on, both sides allowed, the FlashGold signal inputs), `qtyStep` None
  (Q3), `rsiFlat` 'float' (Q8). Scoring `path='mag'` (== 'tv'), `cost='ours'`. No trailing, so no noise-floor
  constraint and no `floor_ok` column (or True on every row).
- Value choices: `maLen` stays at or below 400 (`max_bars_back=500`, section 2). `entryLvl` 50 and
  `priorLvl` 75 / 90 loosen the signal because the strategy trades rarely on the high timeframes; `rsiLen`
  8 is mostly too rare to reach 30 trades per half above 15 minutes. `entryLvl` 50 with `exitLvl` 40 gives
  entry bars with `exitLvl < r < entryLvl` (the exit then waits for a later bar, section 7).
- Trade counts (probe, unverified; the 1,152 strategy settings, filter off, normal, 'ours'): share of
  settings with 30+ trades entered in EACH half: BTC 1 98 %, BTC 15 93 %, BTC 60 82 %, BTC 120 71 %, BTC 240
  5 % (max 38 per half), XAU 1 98 %, XAU 15 91 %, XAU 60 66 %, XAU 120 12 % (max 40), **XAU 240 0 % (max
  26)**. The filter cuts the counts further (BTC 240 default: 32 trades off, 27 on). XAU 240 cannot pass
  rule C step 2 with any setting of this grid (nor of a looser one: probe of 216 settings with `rsiLen`
  2-5, `maLen` 20-200, `entryLvl` up to 50, `priorLvl` up to 101: at most 22 per half); BTC 240 and XAU 120
  have a small eligible pool. Say so in the
  results rather than widening the grid until something passes.
- **The direction control (rule C step 5) is nearly mechanical here** (P1, P6): the flipped twin trades the
  same bars with the gross move negated, so a pick positive in both halves beats its twin unless its edge
  is below about two round-trip costs per trade. It does not test anything the halves did not.
- Timing (estimate): one `simulate` on BTC 1 is a single pass over 1.04 M bars (a few ms); 23,040 of them
  about 1.5 to 2 CPU minutes, under a minute with 3 workers. `prepare` reuse: RSI per `rsiLen` (4), MA per
  (`maLen`, `useEma`) (8), `buyOk` per filter state (10 `fgf` calls, about 1 s each on BTC 1); compute
  `long_cond` per signal setting inside the worker (3,840 boolean arrays of 1 M rows would not fit the
  memory budget held at once).
- Fallback if the orchestrator wants the minimal filter dimension of `calib_apex.py` only (`fgfOn` {False,
  True}, no `fgfTf` / `fgfBandAtr`): `entryLvl` {20, 30, 40, 50} x `priorLvl` {50, 60, 75, 90} x `exitLvl`
  {40, 50, 60, 70} with the same `rsiLen`, `maLen`, `useEma`: 4 x 4 x 2 x 4 x 4 x 4 x 2 x 2 = 8,192 per cell.
