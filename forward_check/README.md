# forward_check

Does a forward test (paper or live) behave like the backtest it came from?
`forward_check.py` answers that in two halves:

- **`expect`** - *before* the forward test: what range of results is consistent
  with the backtest over the next N trades, below which live P&L the backtest
  is proven wrong (the "tripwire"), and how many trades are needed before a
  positive result means more than luck.
- **`reconcile`** - *during and after* the forward test: line up, order by
  order, three views of the same live window - what the backtest claims when
  it is recalculated afterwards (B), what the strategy decided while it was
  live (L), and what the exchange really filled (F) - and split the P&L gap
  between backtest and account into its causes.

`webhook_log.py` is the tiny server that captures the live decisions: a
TradingView alert posts to it and it appends one line per alert to a file.
Without a server, the Guard rows of a chart export (Update 2 strategies) are
the fallback source of live decisions.

The procedure that ties this together is [REALISM_GATE.md](../REALISM_GATE.md)
at the repository root. This kit is the second half of a pair:
[lookahead_check](../lookahead_check/README.md) checks whether the backtest is
honest; `forward_check` checks whether live trading repeats it. A backtest
that fails `lookahead_check` reconciles badly for reasons no exchange can fix,
so run that first.

**Be ready for the likely answer.** The repository's own calibration of every
strategy ([CALIBRATION_SUMMARY.md](../CALIBRATION_SUMMARY.md), 2,756,881
backtests) found no setting that survived. This kit will most likely show
that a system loses; its job is to show it in a week on a testnet instead of
months with money.

Python 3.9 or newer, standard library only (the same requirement as
`lookahead_check`, whose loaders it reuses; `openpyxl` only to read an `.xlsx`
list of trades). Nothing here runs TradingView or talks to an exchange: the
tools read exports and logs. Nothing in this kit could be compiled or run in
TradingView while it was written, so the alert template and the alert
settings below are checked against TradingView's documentation, not against a
live chart; if TradingView rejects something, send the message over.

## The three views and where each comes from

TradingView menu names change between versions; look for the closest wording.

| View | Flag | What it is | How to get it |
| --- | --- | --- | --- |
| **B** backtest | `--backtest FILE` (required) | The Strategy Tester's list of trades, **exported after the forward window**, from the Update 2 strategy with the honest Properties ([REALISM_GATE.md](../REALISM_GATE.md), Step 1). Every closed trade with entry and exit time, price, quantity and net P&L. | Strategy Tester > *List of trades* > export (CSV or XLSX). Both the older layout (`Trade #, Type, Signal, Date/Time, Price USD, Contracts, Profit USD, ...`) and the newer one (`Trade #, Type, Date/Time, Signal, Price USDT, Position size (qty), ..., Net P&L USDT, ...`) are read; comma or semicolon separated, decimal comma allowed. Times are in the **chart's time zone at minute precision**. |
| **L** live decisions (a) | `--live-log FILE` | The JSON-lines file `webhook_log.py` wrote: one line per alert the live strategy sent, with the bar time, the firing time, the order's side, quantity and price and the position before and after. Second precision, UTC. | Set up the alert and the logger as described under *Capturing the live decisions* below. |
| **L** live decisions (b) | `--chart FILE` | A chart export with the `Guard: ...` rows (every Update 2 strategy writes them). Candles with `Guard: calculated live (1 = yes)` = 1 are the live part; a live candle with an entry price is an entry order, one with an exit price an exit order; the side comes from the sign of `Guard: position size`. Candle precision only, so latency cannot be measured from it. | With the strategy on the chart, layout menu (the arrow next to the layout name, top right) > *Export chart data*, time format ISO. **Export before any reload**: a reload turns every live candle back into history. |
| **F** fills | `--fills FILE` | The exchange's trade / fill history: one row per fill with time, symbol, side, price, quantity and, when the exchange gives them, fee and realized P&L. | Binance Futures: Orders > *Trade History* > export (`Date(UTC), Symbol, Side, Price, Quantity, Amount, Fee, Realized Profit`). Bitget: the order / fill history export with the directions `Open long`, `Close long`, `Open short`, `Close short`. Any other "time, side, price, quantity" CSV works through `--fills-map`. |

`reconcile` needs B and at least one of L or F. With B and L only, it checks
that the live script decided what the backtest shows (no execution, slippage,
fees or P&L). With B and F only, it reconciles the backtest against the fills
and says that decision fidelity was not measured. Both L sources may be given
at once: an order the webhook log already holds counts once (the alert is
kept, it has the firing time; `FWD_INPUTS` says how many chart orders were
also in the log).

The `expect` subcommand needs only the list of trades of the **full** backtest
(the whole date range, not the forward window).

## Usage

From the repository root:

```
python3 forward_check/forward_check.py reconcile --backtest TRADES.csv \
    [--live-log tv_webhooks.jsonl] [--chart chart.csv] [--fills fills.csv] \
    [--backtest-fee-pct 0.05] [--out report.md] [--json report.json] [--quiet]

python3 forward_check/forward_check.py expect --backtest FULL_TRADES.csv \
    [--slippage-ticks 2 --tick 0.1] [--fee-pct 0.06 --backtest-fee-pct 0.05] \
    [--forward-days 30 | --forward-trades N] [--out report.md] [--json report.json]

python3 forward_check/webhook_log.py --port 80 --token SECRET --out /var/log/tv_webhooks.jsonl
```

Examples:

```
# the full loop: backtest exported after the window, the webhook log, the exchange fills,
# the commission the backtest was run with, and the full backtest re-estimated with the
# measured slippage and fees at the end of the report
python3 forward_check/forward_check.py reconcile --backtest trades_after_window.csv \
    --live-log tv_webhooks.jsonl --fills binance_trade_history.csv \
    --backtest-fee-pct 0.05 --full-backtest trades_full.csv \
    --out reconcile.md --json reconcile.json

# no server: the chart export's Guard rows are the live decisions; Bitget fills whose
# times are in UTC+8; the chart's zone given instead of found automatically
python3 forward_check/forward_check.py reconcile --backtest trades.csv --chart chart.csv \
    --fills bitget_fills.csv --fills-tz +08:00 --backtest-tz America/New_York \
    --backtest-fee-pct 0.06 --out reconcile.md

# before the forward test: the band, tripwire and minimum trades, with the costs you will pay
python3 forward_check/forward_check.py expect --backtest trades_full.csv \
    --slippage-ticks 2 --tick 0.1 --fee-pct 0.06 --backtest-fee-pct 0.05 --out expect.md --json expect.json

# a fills file with unusual headers
python3 forward_check/forward_check.py reconcile --backtest trades.csv --fills fills.csv \
    --fills-map "time=Filled at,side=Direction,price=Avg price,qty=Filled,fee=Fee paid" --backtest-fee-pct 0.05
```

`expectation.py` can also be run on its own
(`python3 forward_check/expectation.py --backtest FULL_TRADES.csv ...`); the
flags are the same as `expect`.

### Exit codes (both subcommands)

| code | `reconcile` | `expect` |
| --- | --- | --- |
| 0 | `TRACKS` | `USABLE` |
| 1 | `EARLY: ...` or `TRACKS with warnings: ...` | `WEAK` |
| 2 | `DIVERGES: ...` | `NO EDGE` |
| 3 | input error: a message starting with `Input error:` on stderr (missing file, unreadable columns, no live view, a time zone that cannot be worked out, a window outside the data, ...) | the same |

`--json PATH` writes the JSON report, `--out PATH` the Markdown; without
`--out` the Markdown goes to stdout; `--quiet` prints only the verdict line.

## Every flag

Copied from `--help`; run `python3 forward_check/forward_check.py reconcile --help`
(or `expect --help`, or `python3 forward_check/webhook_log.py --help`) for the
current text.

### `reconcile`

Inputs:

| flag | meaning |
| --- | --- |
| `--backtest BACKTEST` | Strategy Tester list of trades (CSV or XLSX), exported AFTER the window (view B). Required. |
| `--live-log LIVE_LOG` | JSON lines written by webhook_log.py: the alerts the live strategy sent (view L). |
| `--chart CHART` | chart export with the Guard rows, taken after the window (view L, candle precision). |
| `--fills FILLS` | exchange trade / fill history CSV (view F). |
| `--fills-map FILLS_MAP` | override the fills columns: `key=Header,...` with keys `time, symbol, side, price, qty, fee, pnl, order_id`. An unknown key or a header that is not in the file is an input error that prints the header found. |
| `--symbol SYMBOL` | keep only fills whose symbol, and alerts whose ticker, contain this text. Needed when the fills file or the webhook log holds several instruments; `FWD_INPUTS` lists the tickers seen. |
| `--group-fills-seconds GROUP_FILLS_SECONDS` | partial fills of one order within this many seconds are one fill (default 2). |
| `--reversal-gap-seconds REVERSAL_GAP_SECONDS` | a closing fill and an opening fill of the same side within this many seconds at one price (within 3 ticks) are one reversal order (default 5). |
| `--full-backtest FULL_BACKTEST` | full list of trades: run `expect` on it with the measured slippage and fees at the end of the report. |

Time:

| flag | meaning |
| --- | --- |
| `--tf TF` | chart time frame in minutes (default: inferred from the alerts' interval, the chart spacing or the backtest's time gaps). |
| `--backtest-tz BACKTEST_TZ` | the chart's time zone: IANA name (`America/New_York`) or offset (`-05:00`, written `--backtest-tz=-05:00` in some shells); default: found automatically by lining the orders up. |
| `--fills-tz FILLS_TZ` | zone of the fills file's times when they carry no offset (default UTC); same forms. |
| `--fill-mode {auto,close,next-open}` | when an order fills: at the signal bar's close (`process_orders_on_close`) or at the next bar's open (default auto: Guard title, then webhook timing). |
| `--window START END` | UTC `"YYYY-MM-DD HH:MM"` bounds (default: first to last live event, one bar either side). A bare date as END means the whole of that day. |

Costs and thresholds:

| flag | meaning |
| --- | --- |
| `--tick TICK` | price tick (default: estimated from the prices). |
| `--slip-budget-ticks SLIP_BUDGET_TICKS` | slippage per fill the plan allows, in ticks (default 2). |
| `--fee-pct FEE_PCT` | the taker fee you pay per side in % (used when the fills file has no fee column). |
| `--backtest-fee-pct BACKTEST_FEE_PCT` | the Commission % the backtest was run with (default: not compared). |
| `--pnl-includes-fees {yes,no}` | whether the fills file's realized P&L already includes fees (default no). |

Output: `--json JSON_OUT`, `--out OUT`, `--quiet` as above.

### `expect`

| flag | meaning |
| --- | --- |
| `--backtest BACKTEST` | Strategy Tester list of trades export (CSV or XLSX). Required. |
| `--since SINCE` | use trades entered on/after this date, `"YYYY-MM-DD"` (export clock). |
| `--until UNTIL` | use trades entered before the end of this date, `"YYYY-MM-DD"`. |
| `--forward-trades FORWARD_TRADES` | horizon N in trades (default: `--forward-days` x the backtest's trades per day). Not together with `--forward-days`. |
| `--forward-days FORWARD_DAYS` | horizon in days at the backtest's trade rate (default 30; at least 10 trades). |
| `--slippage-ticks SLIPPAGE_TICKS` | haircut: slippage per fill in ticks, applied to entry and exit (default 0 = none; a negative value, a measured price improvement, is added back). |
| `--tick TICK` | price tick for `--slippage-ticks` (default: estimated from the prices; with fewer than 20 prices that estimate can be too fine, so give it). |
| `--fee-pct FEE_PCT` | haircut: the taker fee you pay per side, in percent (e.g. 0.06). |
| `--backtest-fee-pct BACKTEST_FEE_PCT` | the commission the backtest already charged per side, in percent (subtracted from `--fee-pct`; alone it does nothing). |
| `--block BLOCK` | moving-block bootstrap block length in trades; 1 = plain (default 1); cut to a fifth of the series when longer, and the report says so. |
| `--resamples RESAMPLES` | bootstrap resamples (default 10000; takes seconds). |
| `--seed SEED` | random seed (default 1); same seed = same report. |
| `--risk-unit RISK_UNIT` | `CURRENCY` (the export's P&L column, default) or `PCT` (profit as % of quantity x entry price). |
| `--json JSON_OUT`, `--out OUT`, `--quiet` | as above. |

### `webhook_log.py`

| flag | meaning |
| --- | --- |
| `--port PORT` | TCP port (default 80; TradingView posts to 80 and 443 only). |
| `--token TOKEN` | the secret in the URL path: `http://SERVER/tv/<token>`. Required; no `/ ? # %` or whitespace; a warning below 16 characters. |
| `--out OUT` | JSON lines file to append to. Required. |
| `--bind BIND` | address to listen on (default `0.0.0.0`). |
| `--max-body MAX_BODY` | largest request body in bytes; bigger gets 413 (default 65536). |
| `--allow-tradingview-only` | drop requests not coming from TradingView's published webhook addresses. Only for a port 80 exposed DIRECTLY: behind caddy/nginx every request comes from 127.0.0.1 and this would drop ALL alerts; filter by IP in the proxy instead (`X-Forwarded-For` is not trusted here). |

## How `reconcile` works

Everything is converted to UTC inside the tool, and every time in the report
is UTC.

**Clocks.** TradingView exports the list of trades (and a chart export without
ISO offsets) in the chart's time zone, at minute precision. The webhook log is
UTC (the alert's `bar_time` and `fired` end in `Z`), and the exchange is UTC
unless `--fills-tz` says otherwise (an offset or `UTC` word inside a time cell
wins). With `--backtest-tz` the chart's zone is taken as given. Without it the
tool tries every half-hour offset from UTC-12:00 to UTC+14:00, counts the
backtest orders that have a live decision (or, without L, a fill) of the same
side in the matching window, and keeps the offset with the most matches;
`FWD_TIME_OFFSET` reports it with the runner-up. Offsets that tie (on an
hourly or 4-hour chart every half hour inside the bar lines the orders up
equally) are told apart by the most backtest times exactly on the bar grid,
then a whole-hour offset over a half-hour one, then the smallest distance
between the live times and the expected fill times; the finding says which
rule decided. When no offset matches, fewer than 3 orders match, or the tie
survives, the tool stops with an input error that lists the top candidates and
asks for `--backtest-tz`. When the window spans a daylight-saving change in a
zone that uses the offset found, the IANA zones are tried too and taken when
they line up more orders.

**Bars and the fill mode.** The time frame (`--tf`, else the alerts'
`interval`, else the chart export's candle spacing, else the greatest common
divisor of the backtest's fill times) puts every event on a bar: the bar open
is the event time floored to the time-frame grid from midnight UTC (time
frames that do not divide a day use that rule too). The fill mode says when a
backtest or chart order is expected to fill: `close` = at the signal bar's
close (`process_orders_on_close` strategies: DannyPhantomFX, XPW v2.8, Triple
RSI; their Guard entry row's title says *fills at the signal close by design*),
`next-open` = at the next bar's open. `auto` takes the Guard title when a
chart is given, else the webhook timing (alerts firing about one bar after
`bar_time` mean `close`; at `bar_time` mean `next-open`), else, with fills
only, whichever mode lines up more fills; `FWD_INPUTS` names the source.

**The window.** `--window`, else from the first to the last live event (of L,
or of F when there is no L), snapped to the bar grid with one bar before and
two after. Backtest orders whose bar lies inside take part; a backtest trade
counts as closed in the window when its exit bar lies inside.

**Order events.** Every view is turned into order events of one kind each:
`entry`, `exit` or `reverse`, with a buy/sell side, the bar, the expected or
real execution time, price and quantity. Exits are classified from TradingView's
signal / order-id text: `stop` (contains "SL" or "stop"), `target` ("TP",
"target", "take"), `signal` ("close", "exit", "signal", "rev"), else `other`.

**Matching** is one to one, closest first, same side, compatible kind (a
`reverse` may match a `reverse`, or an exit plus an entry in the other view):

- B to L: the same bar (half a bar's tolerance), then the closest price. A
  second pass looks for pairs exactly one bar apart: when almost all of them
  sit one bar off at the same price, that is a convention shift (fill mode,
  or what the alert's `{{time}}` means) - they are counted as matched and
  `FWD_DECISIONS` tells you to run again with the other `--fill-mode`; a few
  scattered ones are listed but not counted.
- L to F: the fill's time within [fired - 5 s, fired + max(180 s, one bar)]
  (or, without a firing time, [expected - 60 s, expected + max(180 s, one
  bar)]), quantity within 50% when both are known, closest in time. Latency =
  fill time - fired. An exit read from the chart has its window start at the
  bar's open - 60 s instead: a stop fills anywhere inside its bar, and the
  chart cannot tell a stop from a signal exit.
- B to F (always computed; the headline when there is no L): the fill within
  [expected fill time - 60 s, + max(180 s, one bar)], closest in time; for a
  `stop` or `target` exit the window starts at the bar's open - 60 s, because
  those fill inside the bar, not at its close.

**Slippage** = fill price against the price the decision was made at (the live
decision's price when it was logged, else the backtest's; the report says
which): buy = fill - reference, sell = reference - fill, so **positive is
worse for you**. Reported in ticks, in basis points and in currency
(slippage x quantity).

**Unmatched** events fall into four classes: backtest orders without a live
decision (the recalculated backtest shows an order the live script never
sent), live decisions not in the backtest (repaint, intrabar calculation,
feed), live decisions without a fill (bridge, exchange, minimum size), and
fills that no decision explains (manual trades, another strategy on the
account, a duplicate alert).

## Every finding id

Every finding has a fixed id, a severity (FAIL / WARN / INFO), a one-line
summary, a "what it means / what to do" text and evidence with the numbers it
rests on. The Markdown lists them in a table and then one block each; the
JSON has them under `findings`.

### `reconcile`

| id | severity rule |
| --- | --- |
| `FWD_INPUTS` | INFO always: files, rows read, the header used for each fills column, rows skipped and why, tick and its source, time frame and its source, fill mode and its source, clocks; a note when the live prices are finer than the backtest's or when the log holds several tickers. |
| `FWD_WINDOW` | INFO always: window start and end (UTC), events per view inside it, backtest trades closed in the window / open or closing after it. |
| `FWD_TIME_OFFSET` | INFO always (an undecidable offset is an input error instead): the backtest clock, how it was found, matches and runner-up, the tie rule if one was needed, a daylight-saving note when the window spans a change. |
| `FWD_DECISIONS` (B against L) | INFO when at least 90% of the backtest's orders were also decided live AND live-only decisions are at most 10% of the backtest's orders; WARN when at least 70% AND at most 25%; FAIL otherwise. Not computed without L: listed under *Not checked*. |
| `FWD_EXECUTION` (L against F, else B against F) | INFO when at least 90% of the decisions were executed; WARN at 70% or more; FAIL below. |
| `FWD_UNEXPLAINED_FILLS` (F only) | INFO when there is none; WARN when they are at most 10% of the fills; FAIL above. |
| `FWD_SLIPPAGE` | INFO when the median is within the budget (`--slip-budget-ticks`, default 2) and the 90th percentile within 3 x budget; WARN when the median is within 2 x budget; FAIL otherwise. Split by order kind (entries / exits / reverses) and exits by kind (stops separately). |
| `FWD_LATENCY` (needs the webhook log's firing times and fills) | INFO; WARN when the 90th percentile is more than half a bar. TradingView's own alert delay is inside the number. |
| `FWD_FEES` | INFO; WARN when `--backtest-fee-pct` is given and is 0 (the backtest assumed no commission) or when the rate you paid is more than 1.5 x the backtest's assumption. Without a fee column in the fills, `--fee-pct` supplies the rate; without either, it is listed under *Not checked*. |
| `FWD_PNL` | INFO when the gap between the account's realized P&L and the backtest's net P&L is at most max(2 x the slippage row, 5% of the sum of the backtest's absolute trade profits); WARN when at most 25% of that sum; FAIL above. Capped at WARN when fees are unknown (no fee column, no `--fee-pct`, no `--backtest-fee-pct`): the account's P&L is then gross while the backtest's is net, so the two are not comparable. |
| `FWD_SAMPLE` | INFO always: matched orders (orders matched to a fill when F is given, else backtest orders matched to a live decision). Below 20 the verdict is prefixed `EARLY` and the finding says how many more are needed. |
| `FWD_VERDICT` | The verdict as a finding: FAIL for `DIVERGES`, WARN for `EARLY` or `TRACKS with warnings`, INFO for `TRACKS`. |

The verdict: **`TRACKS`** when no finding is FAIL and none of decisions,
execution or P&L is WARN (a slippage WARN - a median within twice the budget -
or a few unexplained fills do not stop `TRACKS`; they stay visible in the
table); **`TRACKS with warnings: <decisions|execution|P&L>`** (exit 1) when
one of those is WARN; **`DIVERGES: <causes>`** (exit 2) with the causes
`decisions` (`FWD_DECISIONS` FAIL), `execution` (`FWD_EXECUTION` or
`FWD_SLIPPAGE` FAIL), `fills no decision explains` (`FWD_UNEXPLAINED_FILLS`
FAIL) and `P&L (biggest cause: <row>)` (`FWD_PNL` FAIL), several joined with
"; ". **`EARLY: <verdict> (n matched orders, k more needed)`** is put in
front whenever fewer than 20 orders were matched (exit 1, or 2 when a FAIL is
inside).

### `expect`

| id | severity rule |
| --- | --- |
| `EXP_INPUTS` | INFO always: trades in the export and used, skipped and why, the cost haircut asked for, tick and its source, bootstrap settings (resamples, the block length really used, seed). |
| `EXP_TRADES` | INFO always: the raw series - n, win rate, average win and loss, payoff ratio, expectancy per trade, profit factor, total, max drawdown, longest losing streak, trades per day, share of the profit in the best 5% of trades, bootstrap p-value of "mean > 0". |
| `EXP_HAIRCUT` | Only with `--slippage-ticks` and/or `--fee-pct`. INFO; WARN when the haircut turns the expectancy negative or some trades could not be hair-cut (no quantity). Says exactly what was subtracted and gives the after-haircut statistics next to the raw ones. |
| `EXP_HORIZON` | INFO always: N and how it was chosen. |
| `EXP_BAND` | INFO always: percentiles 5/25/50/75/95 of total P&L, max drawdown, lowest point, win rate and longest losing streak over N trades; P(total <= 0); P(drawdown >= the backtest's own). |
| `EXP_TRIPWIRE` | INFO always: the 5th percentile of cumulative P&L after N/4, N/2, 3N/4 and N trades (the whole curve is in the JSON) and the ruin line. |
| `EXP_MIN_TRADES` | INFO; WARN when the minimum is above 500 trades or is not reached within 5000. |
| `EXP_CONCENTRATION` | WARN when the best 5% of trades hold more than 50% of the profit or the best single trade more than 25% (only when the total is positive). |
| `EXP_SMALL_SAMPLE` | WARN when fewer than 100 closed trades. |
| `EXP_NEGATIVE` | FAIL when the expectancy is not positive, raw or after the haircut (the finding names which). |

The verdict: **`NO EDGE`** (exit 2) when `EXP_NEGATIVE` fires; **`WEAK`**
(exit 1) when any WARN; **`USABLE`** (exit 0) otherwise. The verdict line
spells it out ("WEAK: the backtest shows an edge (x per trade) but
EXP_SMALL_SAMPLE; testnet only.").

## What `expect` computes

- **Per-trade series.** Every closed trade's net P&L from the export
  (`--risk-unit CURRENCY`), or its profit as a percentage of quantity x entry
  price (`PCT`). Trades entered outside `--since`/`--until` and open trades
  are skipped and counted.
- **Reality haircut** (optional). Per trade: `2 x slippage ticks x tick x
  quantity` (entry and exit each slip; a reversal is one order of double size,
  which costs the same) plus `(fee % - backtest commission %) / 100 x quantity
  x (entry price + exit price)`. Without `--backtest-fee-pct` the whole fee is
  subtracted and the report says that fees are then counted twice if the
  backtest already charged a commission. Both the raw and the haircut series
  are reported when a haircut is asked for.
- **Horizon.** N = `--forward-trades`, else `--forward-days` (default 30) x
  the backtest's trades per day, at least 10. The report says which.
- **Bootstrap band.** `--resamples` (default 10000, seeded) resamples of N
  trades drawn with replacement from the series (`--block K` draws blocks of K
  consecutive trades to keep streaks; K is cut to a fifth of the series, and
  the report says so, because a block near the series length would copy the
  backtest and make every probability read 0 while looking exact).
- **Tripwire.** For every k from 1 to N, the 5th percentile of the cumulative
  P&L after k trades. Plain words: if after k trades your live cumulative P&L
  is below it, the backtest is not describing live, with 1 false alarm in 20
  when you check once (checking at several k raises that). The **ruin line**
  is the 5th percentile of the lowest point of the path.
- **Minimum trades.** On the grid 10, 20, 30, 50, 75, 100, 150, 200, 300, 500,
  750, 1000, 1500, 2000, 3000, 5000: the first number of trades from which
  P(total <= 0) stays at or below 5% for every longer test ("never within
  5000" when it is not reached), and how many days that is at the backtest's
  trade rate.
- **Honesty lines** that the report always carries: the band assumes that the
  next trades are drawn from the same distribution as the backtest's, that
  the backtest is honest (run `lookahead_check` first) and that costs are as
  given; it is the floor of the uncertainty, not the ceiling.

## Report layout

### `reconcile` Markdown

```
# Forward-test reconciliation - <verdict line>

Inputs:                       one line per view with counts (B trades, closed and orders in the
                              window; L alerts read / live candles, orders; F rows, fills, order fills)
Window: ...                   start and end UTC, source; time frame and source; fill mode and
                              source; backtest clock and fills clock; tick and source

## Findings                   "x FAIL, y WARN, z INFO", a table id | severity | summary, then one
                              block per finding: what it means / what to do, and the evidence

## Orders                     one row per backtest order in the window: bar open (UTC), kind (exits
                              with their kind), side, B price, L price, F price, slippage in ticks,
                              latency in seconds, status. Capped at 200 rows (the JSON has all of
                              them). Then the live decisions with no backtest order and the fills
                              no decision explains, up to 20 each.

## P&L over the window        backtest net, fills realized gross, fees subtracted, fills realized
                              net, the gap; then the decomposition: slippage, fees beyond the
                              backtest's assumption, decisions not executed, still open live at the
                              window's end, open at the window's end in both views, fills no
                              decision explains, residual - each in currency
                              and as a share of the gap. Notes when fees were assumed or unknown,
                              and the live size over the backtest size.

## Not checked                what could not be measured and which input would allow it
## What to do next            3 to 6 lines generated from the findings
## Re-estimate with the measured costs   only with --full-backtest: the expect report, nested
```

Status words in the Orders table: `executed`, `decided live, not executed`,
`executed, no live decision logged`, `no live decision, not executed` (with
both L and F); `decided live` / `no live decision` (L only); `executed` /
`not executed` (F only).

The decomposition's "still open live" row: a trade the backtest closed in the
window whose exit was not executed is still open on the exchange; its row
takes back the backtest's profit and the entry commission the backtest
charged, so that the residual stays what nobody measured. The "open in both
views" row: a trade still open at the window's end in the backtest AND on the
exchange has paid its entry fee and slippage live while its result is in
neither P&L yet; the row takes back the backtest's entry commission (charged
only when the trade closes) and the entry slippage already counted in the
slippage row. The residual is the place for different position sizes (the
report prints the live size over the backtest size), partial exits, funding,
and a position the backtest closed differently.

### `reconcile` JSON

`tool` ("forward_check reconcile"), `version`, `verdict`, `exit_code`,
`inputs`, `window`, `counts`, `findings` (list of `id, severity, summary,
detail, evidence`), `orders` (every backtest order in the window: `bar_open_utc,
expected_exec_utc, kind, side, exit_kind, trades, backtest_price, backtest_qty,
live_price, live_bar_open_utc, fill_price, fill_qty, fill_time_utc,
slippage_ticks, slippage_reference, latency_s, status`), `orders_unmatched`
(`live_only`, `fills_only`), `pnl` (the decomposition with every number), `not_checked`,
`next`, and `reestimate` with `--full-backtest`. Numbers are numbers, times are
UTC ISO strings, nothing is NaN.

### `expect` Markdown

```
# Forward-test expectation — <verdict line>
Findings: x FAIL, y WARN, z INFO. <the honesty lines>
## What to expect in the next N trades     how N was chosen; the band table (p5 .. p95 of total P&L,
                                           max drawdown, lowest point, win rate, longest losing
                                           streak); the raw table too when a haircut was asked for
## Tripwire                                the table at N/4, N/2, 3N/4, N and the ruin line
## Minimum trades                          one sentence
## Findings                                FAIL, WARN, INFO groups, each finding with its evidence
## Not checked
## What to do next
## Inputs
```

JSON: `tool` ("forward_check expect"), `version`, `verdict`, `verdict_line`,
`exit_code`, `inputs`, `trades` (raw and haircut statistics), `haircut`,
`horizon`, `band`, `tripwire` (with the whole `curve`), `min_trades` (with the
`grid`), `counts`, `findings`, `not_checked`, `next`. Read the JSON rather than
scraping the Markdown.

## Pitfalls

### Time zones

- **The list of trades is in the chart's time zone, at minute precision.**
  The tool finds the offset by lining the orders up; `FWD_TIME_OFFSET` shows
  the result and the runner-up. If the runner-up is close, or the offset looks
  wrong, give `--backtest-tz` (the zone shown at the bottom of the TradingView
  chart) and run again. Fewer than 3 matching orders cannot decide a zone: give
  the flag.
- **Hourly and 4-hour charts** with fills only and no `--fill-mode` cannot
  be decided: "UTC-05:00 with fills at the close" and "UTC-06:00 with fills
  at the next open" produce the same fill times. The error names both; give
  `--backtest-tz` or `--fill-mode`.
- **Daylight saving.** A fixed offset cannot follow a clock change. When the
  window spans one, the tool tries the IANA zones that use the offset found
  and takes the one that lines up more orders; otherwise `FWD_TIME_OFFSET`
  (and `FWD_DECISIONS`, when it is not INFO) say to give `--backtest-tz` with
  the IANA name (`America/New_York`, `Europe/Berlin`, ...) before reading
  anything into a decision mismatch.
- **A negative offset on the command line**: `--backtest-tz -05:00` is read
  as a value by the tool; if your shell complains, write
  `--backtest-tz=-05:00`.
- **The fills file's clock.** Times without an offset are taken as UTC; an
  export in the account's display zone (Bitget often shows UTC+8) needs
  `--fills-tz +08:00`. A cell that carries an offset, a `Z` or a trailing
  `UTC` word is read as it says, whatever the flag. Epoch numbers (seconds or
  milliseconds) are UTC.
- **The chart export** with ISO times that carry offsets is read as those
  offsets say; with naive times it is taken in the backtest's zone (it is the
  same chart). A chart export with naive times cannot anchor the automatic
  zone search by itself: then the fills do, or `--backtest-tz` is needed.
- **`--window` is UTC.** The default window follows the live events, one bar
  before and two after, snapped to the bar grid.
- **What the alert's `{{time}}` means.** The kit takes `bar_time` as the open
  time of the bar the order belongs to and one alert as one order fill in the
  broker emulator. If TradingView's convention differs (this could not be run
  here), every live decision lands one bar off at the same price:
  `FWD_DECISIONS` detects that, counts the pairs as matched and tells you
  which `--fill-mode` to run with. A few scattered one-bar-off pairs are not
  that; they are listed and left unmatched.
- **Odd time frames** (45 minutes, 2 hours on a market whose day does not
  start at midnight UTC) are floored to the grid from midnight UTC. If
  `FWD_DECISIONS` shows a bar-offset histogram that is not centred on 0,
  check `--tf` first.

### Partial fills, reversals, pyramiding, duplicates

- **Partial fills.** Exchange rows of the same side and position effect (and
  the same order id when the file has one) within `--group-fills-seconds`
  (default 2) are one order fill: quantity summed, price quantity-weighted,
  fees and realized P&L summed. A closing row (realized P&L not 0) and an
  opening row (0) are never grouped. `FWD_INPUTS` counts the groups. The tick
  is estimated from the rows' price texts before grouping, so a weighted
  average with many decimals does not shrink it.
- **Reversals.** TradingView closes one direction and opens the other with
  one order of double quantity at one price. In the backtest an exit and an
  opposite entry on the same bar become one `reverse` event when their prices
  are equal within one tick and, when both carry a signal text, the exit's
  text is the new entry's id; a stop exit and a new entry on the same bar at
  different prices stay two orders. In the webhook log `prev_position` long
  to `position` short (or the other way) is a reverse. In the chart export a
  live candle with both prices where the position sign flips, at one price, is
  a reverse. In the fills a closing fill and an opening fill of the same side
  within `--reversal-gap-seconds` (default 5, or twice the grouping window if
  that is longer) and within max(3 ticks, 0.25 basis points) of each other are
  one reverse (an exchange's history may write a reversal as two rows,
  Bitget style: `Close long` then `Open short`); two separate orders seconds
  apart at different prices stay two.
- **Pyramiding (XPW and other strategies with several entries open).**
  Backtest rows that belong to one order - the same bar, side, kind,
  direction and signal text, as when one `close_all` exits two pyramided
  entries or one entry is split into several trades for partial exits - are
  merged into one event with the quantity summed and every trade kept.
  Webhook alerts of the same ticker, bar, side, kind and order id are merged
  the same way. In the chart export an entry's quantity is the change of the
  position size (an add from 1 to 2 contracts is an order of 1). Matching to
  fills uses the quantity (within 50%), so two entries of 1 are not confused
  with one of 2.
- **Duplicate alerts.** TradingView can fire an alert twice. An alert that
  repeats the ticker, bar, side, kind, quantity, price and both position sizes
  of one seen within a bar (or 10 minutes, whichever is longer) is dropped as
  a duplicate and counted in `FWD_INPUTS`; two different orders on one bar
  move the position size on and are both kept. A duplicate that was really
  sent twice to the exchange shows up as a fill no decision explains.
- **Several instruments in one file or log.** Give `--symbol` with the
  backtest's ticker (a substring: `BTCUSDT`); without it every row is used and
  `FWD_INPUTS` lists the tickers with a note.
- **Position opened before the fills file starts.** When the first fill
  closes a position, the position accounting starts from that size and
  `FWD_INPUTS` says so; export the fills from before the window's first entry
  when you can.
- **Quantity.** The backtest's quantity may differ from the live quantity
  (percent-of-equity sizing, a smaller testnet size). The decomposition is in
  currency, so the gap is then dominated by the size difference; `FWD_PNL`
  prints the live size over the backtest size and says to compare in percent
  or to trade the backtest's size.

### Tick, fees and P&L

- **Tick.** Estimated from the price decimals of every view (`FWD_INPUTS`
  says so). A symbol whose tick is not a power of ten (0.5, 0.25) needs
  `--tick`. When the live prices are finer than the backtest's, the finding
  carries a note with the backtest-only estimate.
- **Fees.** `FWD_FEES` uses the fills file's fee column when there is one,
  else `--fee-pct`. The comparison with the backtest needs `--backtest-fee-pct`
  (the Commission % of the Properties dialog). With neither a fee column nor
  `--fee-pct`, but with `--backtest-fee-pct`, the live fee is assumed equal to
  the backtest's commission so the decomposition still means something, and
  the report says so; with none of the three, `FWD_PNL` is capped at WARN and
  marked "not comparable".
- **Realized P&L.** From the fills' realized P&L column when there is one
  (Binance's `Realized Profit` excludes fees, so fees are subtracted by
  default; if your export's P&L already includes them, give
  `--pnl-includes-fees yes`), else by position accounting over the fills, and
  the report says which.

## Capturing the live decisions: `webhook_log.py`

### The alert message

[alert_message.json](alert_message.json) holds the exact text, one line:

```
{"ticker":"{{ticker}}","exchange":"{{exchange}}","interval":"{{interval}}","action":"{{strategy.order.action}}","contracts":"{{strategy.order.contracts}}","price":"{{strategy.order.price}}","id":"{{strategy.order.id}}","comment":"{{strategy.order.comment}}","position":"{{strategy.market_position}}","position_size":"{{strategy.market_position_size}}","prev_position":"{{strategy.prev_market_position}}","prev_position_size":"{{strategy.prev_market_position_size}}","bar_time":"{{time}}","fired":"{{timenow}}","close":"{{close}}"}
```

| key | TradingView placeholder | what the kit does with it |
| --- | --- | --- |
| `ticker` | `{{ticker}}` | the symbol (e.g. `BTCUSDT.P`); `--symbol` filters on it; several tickers in one log are listed in `FWD_INPUTS` |
| `exchange` | `{{exchange}}` | kept in the log for you (which feed the chart used) |
| `interval` | `{{interval}}` | the chart's time frame (`10`, `240`, `D`); the default source of `--tf` |
| `action` | `{{strategy.order.action}}` | `buy` or `sell` |
| `contracts` | `{{strategy.order.contracts}}` | the order's quantity |
| `price` | `{{strategy.order.price}}` | the price the strategy decided at; the reference for slippage |
| `id` | `{{strategy.order.id}}` | the order id (`Long`, `Short SL`, ...): tells stops from targets from signal exits, and merges the legs of one order |
| `comment` | `{{strategy.order.comment}}` | the order comment; also searched for the exit kind |
| `position` | `{{strategy.market_position}}` | `long`, `short` or `flat` after the order |
| `position_size` | `{{strategy.market_position_size}}` | size after the order |
| `prev_position` | `{{strategy.prev_market_position}}` | position before the order: with `position` it gives the kind (flat to long = entry, long to flat = exit, long to short = reverse, same direction = add or partial exit) |
| `prev_position_size` | `{{strategy.prev_market_position_size}}` | size before the order; tells a partial exit from an add, and a duplicate alert from a second order |
| `bar_time` | `{{time}}` | the bar's time, UTC ISO (`2026-12-16T23:40:00Z`): puts the decision on its bar |
| `fired` | `{{timenow}}` | when the alert fired, UTC ISO: the start of the latency measurement |
| `close` | `{{close}}` | the bar's close, for you |

Every value arrives as text; the tool parses the numbers. If the message is
edited and is no longer valid JSON, the logger still stores the line (as
`raw`) and `reconcile` skips it with a count - so paste the template as it
is.

### Setting the alert in TradingView

1. Put the Update 2 strategy on the chart with the settings of the backtest
   (Step 1 of [REALISM_GATE.md](../REALISM_GATE.md)).
2. Create an alert on the chart. Condition: the strategy, and the option
   *Order fills and alert() function calls* (so every order fill sends one
   alert).
3. Notifications: tick *Webhook URL* and enter `http://SERVER/tv/SECRET` (or
   `https://your.domain/tv/SECRET` behind caddy / nginx). Webhook alerts need
   a TradingView plan that allows them.
4. Message: paste the one line of `alert_message.json`.
5. Expiration: open-ended where the plan allows; otherwise write down when it
   expires - an alert that silently expired looks exactly like a strategy
   that stopped deciding.
6. Keep the chart's symbol, time frame and settings as they are for the whole
   window. A changed setting is a different strategy; `reconcile` will show
   it as decisions the backtest does not have.

### The secret

Make the secret **on the server**, never in a chat and never in a message to
anyone:

```
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
```

The secret is the only thing that stops anyone on the internet from writing
lines into your log (the logger answers 404 to every other path, to a token
in a query string, and to every method but POST). Do not paste it into a
chat, a ticket or a screenshot; if it leaks, make a new one, restart the
logger and edit the alert's URL.

### Running the logger

TradingView posts only to ports **80 and 443**. The script has no TLS, so
there are two ways:

**A. Port 80, directly, as root, under systemd.** Save the secret in a file
only root can read, then the unit:

```
# /etc/tv-webhook-log.env   (chmod 600)
TV_TOKEN=paste-the-secret-here
```

```
# /etc/systemd/system/tv-webhook-log.service
[Unit]
Description=TradingView webhook logger (forward_check)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
EnvironmentFile=/etc/tv-webhook-log.env
ExecStart=/usr/bin/python3 /opt/master/forward_check/webhook_log.py --port 80 --token ${TV_TOKEN} --out /var/log/tv_webhooks.jsonl
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Replace `/opt/master` with where the repository is on the server. Then:

```
sudo systemctl daemon-reload
sudo systemctl enable --now tv-webhook-log
sudo journalctl -u tv-webhook-log -f        # "listening on 0.0.0.0:80, POST /tv/<token> only, appending to ..."
```

Open port 80 in the server's firewall (for example `ufw allow 80/tcp`) and in
the hosting provider's firewall. The token is on the process command line
(visible to root with `ps`), which is why the logger itself never prints it:
its request log shows `POST /tv/<token>`. Instead of root, the service may run
as a plain user with `AmbientCapabilities=CAP_NET_BIND_SERVICE` in the
`[Service]` section (port 80 needs root or that capability; the error message
says so).

With this setup `--allow-tradingview-only` may be added to `ExecStart`: it
drops every request that does not come from TradingView's published webhook
addresses (the constant `TRADINGVIEW_IPS` in the script: 52.89.214.238,
34.212.75.30, 54.218.53.128, 52.32.178.7). **That list is TradingView's and
may change**; it comes from TradingView's help-centre article about webhooks.
Check the article before relying on the flag, and if alerts stop arriving
after TradingView changes its addresses, update the constant or drop the
flag. Note that with the flag a test from the server itself (`127.0.0.1`) is
dropped too.

**B. Behind caddy or nginx, on 443.** Run the logger on a local port
(`--bind 127.0.0.1 --port 8080`, no root needed, **without**
`--allow-tradingview-only`: behind a proxy every request comes from
127.0.0.1 and the flag would drop all alerts) and let the proxy terminate TLS.
The shape of the configuration, to be checked against the program's own
manual (neither was run here):

```
# Caddyfile: Caddy fetches the certificate itself (DNS must point here, ports 80 and 443 open)
webhooks.example.com {
    handle /tv/* {
        reverse_proxy 127.0.0.1:8080
    }
    handle {
        respond 404
    }
}
```

```
# nginx server block (certificate from certbot)
server {
    listen 443 ssl;
    server_name webhooks.example.com;
    ssl_certificate     /etc/letsencrypt/live/webhooks.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/webhooks.example.com/privkey.pem;
    location /tv/ {
        # optional: only TradingView's published addresses (see the caveat above)
        allow 52.89.214.238; allow 34.212.75.30; allow 54.218.53.128; allow 52.32.178.7; deny all;
        proxy_pass http://127.0.0.1:8080;
    }
    location / { return 404; }
}
```

The alert's URL is then `https://webhooks.example.com/tv/SECRET`. The IP
filter belongs in the proxy (the `allow`/`deny` lines above, or Caddy's
`remote_ip` matcher), because the logger does not trust `X-Forwarded-For`.

### What the logger writes and does

One JSON line per accepted request, appended to `--out`:

```
{"received": "2026-12-16T23:40:03Z", "remote": "52.89.214.238", "body": {"ticker": "BTCUSDT.P", ...}}
{"received": "2026-12-16T23:50:04Z", "remote": "52.89.214.238", "raw": "the text, when the alert message was not a JSON object"}
```

`received` is the logger's own UTC clock; `reconcile` uses the alert's
`fired` and falls back to `received` when `fired` is unreadable. The file is
opened per write, so it may be rotated or copied at any time; lines are pure
ASCII. Only `POST /tv/<token>` is accepted (constant-time compare): any other
path, a token in the query string, GET and the other methods get 404 with an
empty body; a body over `--max-body` gets 413; a request without
`Content-Length` (or chunked) 411; a client that stalls for 30 seconds 408.
Bad input never crashes the server; errors go to stderr (the journal). The
logger answers `200 ok` right after the line is written. Test it from another
machine with `curl -X POST --data '{"test":"1"}' http://SERVER/tv/SECRET`: a
line with `"body": {"test": "1"}` appears in the file (delete it before
reconciling, or leave it: a body without `action` is skipped with a count).

`reconcile` also accepts a log whose lines are the alert bodies themselves
(objects with an `action` key), if you capture alerts some other way.

## What the kit cannot see

- **TradingView itself.** The Properties dialog (Script execution, Bar
  Magnifier, Commission, Slippage), the alert's settings and expiry, the
  Inputs: the tool reads exports and a log. A backtest exported with the
  wrong Properties reconciles against itself, not against what you traded.
- **Whether the backtest is honest.** Look-ahead, calculation inside
  historical candles, repainting: that is `lookahead_check`'s job, and
  `reconcile` says so under *Not checked* every time.
- **Anything not in the inputs**: funding payments, liquidation fees, the
  exchange's order book and liquidity at your size, exchange outages, and the
  difference between the chart's data feed and the traded exchange (a
  `BITGET:BTCUSDT.P` chart traded on Binance has a different price on every
  bar: decisions differ, and the "slippage" measured is mostly the feed
  difference).
- **TradingView's own alert delay** is inside the latency number and cannot
  be separated from the bridge's.
- **Why an order was rejected.** `FWD_EXECUTION` lists the decisions without
  a fill; the reason (minimum size, margin, reduce-only, bridge down) is in
  the exchange's or the bridge's own log.
- **Live candles after a reload** are gone from a chart export; only the
  webhook log survives a reload (option A in the gate).
- **A strategy whose Guard rows are missing or incomplete.** GVLiveV2 writes
  none (plot limit): `--chart` is an input error, use `--live-log`. The AMVI
  variants with four rows have no position-size row: sides and quantities
  are unknown from the chart, reversals cannot be told; with two rows there
  are no price rows and the chart cannot be used.
- **Beyond the window.** TRACKS means the live window behaved like the
  backtest in what was measured; it says nothing about profitability beyond
  the window or about the next regime. `expect`'s band is the floor of the
  uncertainty, not the ceiling: regime change, funding, latency and size are
  not in it.
- **Position sizing on a changing equity** (percent-of-equity): `expect` adds
  the trades at their recorded sizes.
- **Inverse or multiplier contracts**: the haircut and the fee row take
  quantity x price as the notional; scale by hand.

## Tests

```
cd /path/to/master && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s forward_check/tests -v
```

Everything is synthetic (a generated ground truth of about 40 trades with
reversals, stops, targets and signal exits, written as a TradingView-style
export, a webhook log, Binance- and Bitget-style fills and a Guard-rows chart
export); the `lookahead_check` tests must keep passing alongside.
