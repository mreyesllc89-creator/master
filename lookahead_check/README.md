# lookahead_check

Does a TradingView strategy backtest use prices or information that cannot
exist live? `lookahead_check.py` reads what TradingView lets you export and
looks for the usual signs:

- **look-ahead**: higher-timeframe values read before that candle has finished;
- **calculation inside historical candles**: with "On order fill" (older:
  "After order is filled") the script runs again inside a candle after each
  fill, and on history TradingView only has 4 assumed prices per candle (open,
  high, low, close), so it can fill at the exact high or low, and values set
  during those runs can be thrown away. The newer "On history bar tick" option
  most likely does the same on every historical candle. "On realtime bar tick"
  (older: "On every tick") does not change history; it makes live runs differ
  from history (history ran once per candle, live runs on every tick);
- **repainting**: values shown live that change after a reload;
- **history-vs-live behaviour changes**: a signal that never fires on history
  but fires live (or the other way round).

One Python file, standard library only (Python 3.9 or newer). `openpyxl` is
needed only to read a trades export in `.xlsx`; CSV works without it.

## What to export from TradingView

Menu names change between TradingView versions; look for the closest wording.

1. **Chart export** (`--chart`): with the strategy on the chart, open the
   layout menu (the arrow next to the layout name, top right) and choose
   *Export chart data*. Pick the chart, keep the time format ISO (UNIX time
   also works), and save the CSV. Every plot of the strategy becomes a column.
   Note the time when you last loaded the chart: that is when it went live.
2. **Two-export repaint test** (`--chart` + `--chart-after`): keep the chart
   running live for some hours, export the chart data, then reload the page
   and export again. Same symbol, timeframe and settings both times. Values
   that differ between the two files on the same candles were recalculated
   after the reload. Pass `--live-from` (when the first export's chart was
   loaded): the second export usually starts later, and the tool then needs
   it to tell repainting from a different start of history.
3. **List of trades** (`--trades`): Strategy Tester > List of trades >
   export (CSV or XLSX).
4. **Pine source** (`--pine`): copy the script from the Pine editor into a
   `.pine` file.
5. **Properties**: the tool cannot see the strategy's Properties dialog.
   Check it by hand (the report lists what to look for).

**Guard rows (Update 2 strategies).** Every strategy of this repo with the
live-safe guard (Update 2, 2026-12-16) writes rows titled `Guard: ...` to the
Data Window, and they come out in the chart export like any other plot. The
tool reads them by their exact titles:

| row | what it holds |
| --- | --- |
| `Guard: calculated live (1 = yes)` | 1 on candles TradingView calculated while the chart was live, 0 on history |
| `Guard: calculations of this candle` (or `... (recalculates after fills by design)`) | how many times the script ran on the candle |
| `Guard: entry price of the last trade opened this candle` (or `... (fills at the signal close by design)`) | entry price when a trade opened on the candle |
| `Guard: exit price of the last trade closed this candle` | exit price when a trade closed on the candle |
| `Guard: position size` | `strategy.position_size` at the candle |
| `Guard: equity` | `strategy.equity` at the candle |

With them `--live-from` is not needed (the first candle marked live is the
history/live split) and the fill checks run from the chart export alone, so
the list of trades is only needed for `PROFIT_FROM_SUSPECT_FILLS`. The two
"by design" title variants tell the tool that an entry at the close is
expected (`process_orders_on_close`) and that a past candle with a fill may be
calculated twice (`calc_on_order_fills`). A script near TradingView's plot
limit writes fewer rows (from the top of the table down); GVLiveV2 writes none,
it is at the limit. Exports of older strategy versions have no Guard rows and
are checked as before.

## Usage

```
python3 lookahead_check/lookahead_check.py --chart A.csv [--chart-after B.csv]
    [--trades T.csv|T.xlsx] [--pine S.pine] [--live-from "YYYY-MM-DD HH:MM"]
    [--tick 0.1] [--slip-ticks 1] [--qty-step 0.001] [--atr-len 14]
    [--sl-mult 1] [--tp-mult 3] [--json out.json] [--out report.md] [--quiet]
```

At least one of `--chart`, `--trades`, `--pine` is needed.

Examples:

```
# chart export, with the time the chart was last loaded
python3 lookahead_check/lookahead_check.py --chart BTCUSDT_10.csv --live-from "2026-12-12 23:40"

# chart + trades + source, report to a file, JSON for other tools
# (--slip-ticks = the slippage set in the strategy's Properties, here 2 ticks)
python3 lookahead_check/lookahead_check.py --chart BTCUSDT_10.csv --trades trades.xlsx \
    --pine AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m_risk_sized.pine --slip-ticks 2 \
    --out report.md --json report.json

# repaint test: live export first, export after reload second, and when the
# first export's chart was loaded
python3 lookahead_check/lookahead_check.py --chart live.csv --chart-after reloaded.csv \
    --live-from "2026-12-12 23:40"
```

Options:

| option | meaning |
| --- | --- |
| `--live-from` | wall-clock time the chart went live, in the same time zone as the times printed in the export. Candles that closed after it count as live. Not needed when the export has the `Guard: calculated live` row; if both are given and disagree by more than 2 candles, `GUARD_LIVE_SPLIT` says so and `--live-from` is used. |
| `--tick` | price step; estimated from the price decimals when left out |
| `--slip-ticks` | ticks of slippage allowed when matching a fill to a price (default 1). Set it to the slippage in the strategy's Properties. |
| `--qty-step` | quantity step of the symbol (default 0.001), used to recognise position sizes |
| `--atr-len`, `--sl-mult`, `--tp-mult` | ATR length and stop/target multiples of the S3 risk-sized scripts (defaults 14, 1, 3) |
| `--json`, `--out` | write the findings as JSON / the report as Markdown |
| `--quiet` | do not print the report |

## What it checks

Every finding has a fixed id, a severity (FAIL / WARN / INFO), a plain-English
title, what it means / what to do, and evidence (numbers, 0-based data rows,
times).

**Chart export**
- `DATA_SUMMARY`, `DATA_GAPS`, `DATA_DUPLICATE_TIMES`, `DATA_LAST_ROW_EXCLUDED`
  (the last, possibly unfinished candle is left out of comparisons), `COLUMNS`
  (each plot read as on/off, counter, price level, empty or other; plots that
  have no value on the first rows are listed under `start_late`: an indicator
  warming up, or data TradingView keeps only for a short history, such as
  seconds timeframes).
- `BEHAVIOUR_CHANGE` (per column): an on/off column turns on (0 to 1), or a
  counter steps up, at a very different rate after some candle than before
  (hypergeometric test over all splits, Bonferroni-adjusted, p < 0.01). Only
  the switches on are counted, so a state such as a trend filter that stays on
  for many candles is not mistaken for many events. An on/off column that
  switches once and never back is also reported (it can be a slow filter, or a
  value that got stuck). With `--live-from` the live split is also tested
  directly. On/off columns whose
  names differ only by buy/sell, long/short or bull/bear (e.g. "FGF buy
  allowed" / "FGF sell allowed") are also tested together, because a filter
  that only opens live can fire too rarely per side to be significant alone;
  the combined finding is named like "FGF buy/sell allowed (either side)".
- `LEVEL_EQUALS_CLOSE` (per column): a level equal to the same candle's close
  on most rows - a decision at the close compares the close with itself. A
  plot of the close itself (a value on 90% of rows or more, equal to the close
  on 99% or more) is skipped.
- `FROZEN_SPREAD`: two levels (e.g. stop and target) always the same distance
  apart while candle size changes. Fine if the script uses fixed-distance stops
  by design. A pair already reported by `S3_FROZEN_ATR` is not repeated here.
- S3 risk-sized scripts only (columns "S3 quantity (entry on this bar)" and
  "S3 risk at the stop, % of equity"): `S3_EQUITY` (equity rebuilt from the
  columns), `S3_HIDDEN_POSITION` (equity moves like an open position while no
  stop/target is plotted), `S3_FROZEN_ATR` (every bracket uses one old ATR).

**Guard rows** (exports of the Update 2 strategies; see above)
- `GUARD_SUMMARY` (INFO): which Guard rows are present and whether the two
  by-design flags were read from the titles.
- `GUARD_LIVE_SPLIT` (INFO): the history/live split read from
  `Guard: calculated live` (row, time, number of live candles), used by
  `BEHAVIOUR_CHANGE`, `REPAINT_COMPARE`, the S3 checks and `GUARD_EQUITY`
  when `--live-from` is not given; with `--live-from` it reports whether the
  two agree (more than 2 candles apart is noted; `--live-from` wins). An
  export taken right after a reload has no live candle: it says so and nothing
  is split.
- `GUARD_MULTI_CALC` (FAIL): past candles (calculated live = 0, last row
  excluded) with more than one calculation - Properties "On history bar tick"
  or "On order fill" ran the script inside past candles on simulated prices.
  With the `recalculates after fills by design` title, a candle with a fill
  (entry or exit price shown) may be calculated twice; only candles calculated
  more than twice, or twice without a fill, count. Evidence: count, share,
  first/last time, histogram of the values. `GUARD_LIVE_TICKS` (INFO): how
  often live candles were calculated (several times per candle is expected
  with "On realtime bar tick"; with the guard, orders still go at the close).
- `GUARD_FILLS` (INFO) plus `FILLS_AT_EXTREMES`, `FILLS_MID_CANDLE`,
  `FILLS_OUTSIDE_RANGE` and `SAME_CANDLE_ROUND_TRIPS` with `"source": "guard
  rows"` in the evidence: the Guard entry/exit prices are classified against
  their own candle exactly like the trades export (same `--slip-ticks`
  tolerance). The side of an entry comes from the position size after it. With
  the `fills at the signal close by design` title, an entry at the close is
  expected and is not counted as mid-candle (the evidence says so). A
  same-candle round trip is a row with both prices and position size 0. The
  last row is left out. `PROFIT_FROM_SUSPECT_FILLS` needs per-trade profit, so
  it still needs `--trades` (listed under "Not checked" otherwise). With both a
  trades export and Guard rows, both sets of checks run and `GUARD_VS_TRADES`
  (INFO) compares their counts.
- `GUARD_HIDDEN_POSITION` (WARN): on 10 or more past candles the position size
  is not 0 while every stop-level plot (a price-level column whose title
  contains "SL" or "Stop") is empty - the generic version of
  `S3_HIDDEN_POSITION`, which stays as it is. Skipped (noted under "Not
  checked") when the export has no such plot.
- `GUARD_EQUITY` (INFO): equity at the first and last row, the largest fall
  from a peak, and the change before and after the live split.
- The Guard rows are left out of the generic on/off, counter and price-level
  tests (so the live flag is not a `BEHAVIOUR_CHANGE` and an entry price at
  the close is not `LEVEL_EQUALS_CLOSE`); the entry-price row is tested for a
  behaviour change of its own (trades opened at a different rate live than on
  history). In the two-export comparison the `calculated live` and
  `calculations` rows are skipped (they differ by design after a reload); the
  other Guard rows count as serious differences.

**Two exports**: `REPAINT_COMPARE` - FAIL when an on/off, counter or level
column changed after the reload and the exports start at the same candle; if
they start at different candles, FAIL only with `--live-from` when the
candles that were history in both exports just before the live time match
while candles that were live differ (otherwise WARN: the different start can
explain it). Counters are compared step by step, not by their running total.
Exports of different timeframes are not compared (INFO); exports whose candle
prices differ on more than 5% of shared candles are reported as "not the same
chart" (WARN).

**List of trades** (with the chart export for candle prices):
`TRADES_SUMMARY`, `FILLS_OUTSIDE_RANGE`, `FILLS_AT_EXTREMES`,
`FILLS_MID_CANDLE`, `SAME_CANDLE_ROUND_TRIPS`, `PROFIT_FROM_SUSPECT_FILLS`.
A fill equal to the candle's open counts as "at the open", then one equal to
its close as "at the close", before the high/low test.
`FILLS_AT_EXTREMES` is FAIL when at least 10 entries and 20% of entries are at
the candle's best price (long at the exact low, short at the exact high); WARN
when they are mostly at the worst price (long at the high, short at the low:
stop orders or in-candle runs, not a profit cheat), or when many entries sit
the same few ticks from the best price (fills at the extreme plus Properties
slippage: re-run with that `--slip-ticks`). `PROFIT_FROM_SUSPECT_FILLS` is
FAIL when best-price entries carry the profit (>= 50% of gross profit, or net
profit > 0 only with them), counted only when `FILLS_AT_EXTREMES` is FAIL (one
limit order that filled at the low is normal). It is WARN when same-candle
trades carry it: an order filled at the open whose stop or target is hit in
that same candle is normal for a bar-close strategy and reachable live, but
its result depends on the assumed price path. Same-candle trades are only
counted when `SAME_CANDLE_ROUND_TRIPS` is reported. Without a chart export
only the summary and same-candle trades (equal entry and exit times) are
checked. Prices with a currency code ("89914.5 USD"), thousands separators or
decimal commas (semicolon-separated files) are read; if most prices cannot be
read the tool stops with exit code 3 and shows an example cell.

**Pine source**: `PINE_LOOKAHEAD_NO_OFFSET` (lookahead_on without `[1]`),
`PINE_HTF_REPAINT`, `PINE_LOWER_TF`, `PINE_CALC_FLAGS`, `PINE_TIMENOW`,
`PINE_REALTIME_BRANCH`. Timeframes are traced through inputs, variables
(every assignment, including `:=` inside if blocks) and function arguments;
they are the code's defaults, not your Inputs. A timeframe input whose default
is `""` (the chart's own timeframe) is reported as WARN: nothing leaks with
the default, but it does once the input is set higher. A source input
(`input.source(close)`, v4 `input(close, type=input.source)`) is checked with
its default. Text inside string literals is ignored. For
lookahead, every part of the expression must be shifted: `close - close[1]`
and `close > open[1]` still read the unfinished candle's close (FAIL), while
`(high[1] + low[1]) / 2` and `ta.sma(close[1], 20)` are fine. A function
parameter is followed to the call sites. Requests on the chart's own
timeframe (`timeframe.period`, `""`) are not reported: lookahead has no
effect there.

**Always**: `PROPERTIES_CHECKLIST` - what to check by hand in Properties.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | PASS: no FAIL or WARN finding |
| 1 | WARN: at least one WARN, no FAIL |
| 2 | FAIL: at least one FAIL |
| 3 | input error (missing file, unreadable CSV, missing time/OHLC columns, unknown trades format or unreadable trade prices - the header found is printed) |

## Limits

- It reads exports and code; it does not run TradingView and cannot see the
  Properties dialog. A PASS means these checks found nothing, not that the
  strategy is safe, and never that it is profitable.
- Statistical findings are inferences. A behaviour change can have a market
  reason; it is a warning to look, not proof.
- The Pine scan is a text scan, not a Pine compiler. When it cannot see a
  `[1]` offset clearly (inside functions or conditions) it says WARN instead of
  FAIL. `open`, `time`, `time_close`, `time_tradingday`, `bar_index` and the
  calendar values (`dayofweek`, `dayofmonth`, `month`, `year`, `weekofyear`,
  `hour`, `minute`, `second`) with lookahead_on are treated as safe (they are
  known when the higher-timeframe candle opens). Built-ins that read
  the candle's own prices whatever their arguments (`ta.atr`, `ta.vwap`,
  `ta.vwma`, ...) are not trusted even with shifted arguments.
- Trade times must be in the same time zone as the chart export. With a UNIX
  time chart export, times are taken as UTC. Fills older than the first
  exported candle are skipped (listed under "Not checked"); fills after the
  last exported candle count as a mismatch (`FILLS_OUTSIDE_RANGE`). In the
  hour that repeats when the clocks go back, a fill is matched to the candle
  whose range holds its price; if both or neither do, it is listed under "Not
  checked".
- Weekends and breaks that start and end at the same times of day at least 3
  times (overnight closes of session markets) are INFO; other gaps are WARN.
  A holiday on a session market can show up as a WARN gap.

## Tests

```
python3 -m unittest discover -s lookahead_check/tests -v
```

**Pairs with forward_check.** This tool judges the backtest;
[forward_check](../forward_check/README.md) judges whether live trading
repeats it: `expect` turns an honest list of trades into the band, the
tripwire and the minimum number of trades a forward test must be measured
against, and `reconcile` lines up the backtest recalculated after the window,
the live decisions (a webhook log of the TradingView alerts, or the Guard rows
of a chart export) and the exchange's fills, order by order, and splits the
P&L gap into slippage, fees, orders not executed and fills nobody decided. Run
this detector first: a backtest that looks ahead reconciles badly for reasons
no exchange can fix. The procedure that uses both is
[REALISM_GATE.md](../REALISM_GATE.md) at the repository root.
