# FlashGold Direction Filter: zone-start test in the MetaTrader 5 Strategy Tester

Run on 2026-12-25. This folder holds the test tool, the files it wrote and the helper scripts.

## What was tested

Gold, 4-hour chart, the compiled indicator `FlashGold_Direction_Filter_v1_2.ex5` unchanged.

- **Indicator inputs:** all at their defaults, except **"Allow trading against the signal" = off**.
- **Entry:** when a BUY ZONE or SELL ZONE starts (allowed on the candle that just closed, not allowed on
  the candle before), enter at the first price of the next candle.
- **Stop:** 3 × ATR(14) of the signal candle. **Target:** twice the stop distance (6 ATR).
- **Time exit:** after 100 candles. **One trade at a time:** a zone start is skipped if a trade was open
  when its candle closed. A zone in the opposite direction does not close the trade. The TradingView strategy
  `FlashGold_Direction_Strategy.pine` always closes it, so its results are not comparable with these.
- **Size:** 0.5 % of the account risked per trade.

The test ran in the real MetaTrader 5 Strategy Tester (build 6416, "1 minute OHLC" price model,
1,000,000 USD deposit, leverage 1:100) on two windows: 5 Feb – 31 Dec 2024 and 5 Feb – 24 Dec 2026.

## Results

"R" is the result of a trade divided by the amount risked on it: a stop is −1R, a target +2R.

| Run | Zone starts | Trades | Account, after commission | Average per trade, after all costs |
|---|---|---|---|---|
| Switch off, 2024 (`h24`) | 69 | 23 | +3.04 % | +0.27R |
| Switch off, 2026 (`h26`) | 78 | 20 | +2.56 % | +0.26R |
| **Switch off, both** | 147 | 43 | | **+0.26R** |
| Default inputs, 2024 (`e24`) | 473 | 45 | −2.75 % | −0.12R |
| Default inputs, 2026 (`e26`) | 493 | 35 | −1.63 % | −0.09R |
| MetaTrader's own ATR, 2024 (`n24`) | 69 | 24 | +3.73 % | +0.31R |
| MetaTrader's own ATR, 2026 (`n26`) | 78 | 21 | +5.20 % | +0.49R |

Costs: the spread in the price data, a commission of 0.07 USD per ounce per round trip (subtracted
afterwards, the tester charged none) and swap of −6.5 % a year on buys and +1.5 % on sells.
Both cost figures are assumptions, not a broker's rates.

![Balance in both windows](results/balance_switch_off_vs_default.png)

**The last 2024 trade was cut off.** It was still open at +0.83R when the 2024 data ended. In the simulation from
another session (see "What was checked"), whose data runs on into 2025, the same trade closed at +0.07R, both
before swap. With that ending 2024 would be about +2.65 % and the average over both years about +0.24R. Both
default-input runs also ended with an open trade: −0.58R in 2024 and +1.03R in 2026 (after commission, before swap).

All figures are from version 4 of the test tool, the one in this folder. Version 1 entered one zone start it
should have skipped: on 15 June 2026 a stop and a new entry fell on the same first price of the week. With that
mistake the 2026 result was +1.73 % instead of +2.57 %, and the MetaTrader-ATR run of 2026 was +1.14 % instead of
+5.20 % (all before commission). 2024 and the default-input runs were not affected. Version 2 fixed it. Version 3
starts only in the Strategy Tester. Version 4 waits when a broker's trading opens after the first price of the day
and warns when a result is not complete. All six runs came out identical in versions 2, 3 and 4.

The wait matters. On a copy of the gold symbol whose trading opens one minute after the first price, version 3 had
14 orders refused (12 entries and 2 time exits), kept only 28 of the 43 trades and showed +17.1R instead of +11.3R.
Version 4 keeps all 43 (+11.4R).

The tool cannot see a zone that starts on the last candle before the test window. That happened once in each
default-input run. In a checker's simulation that takes those two trades, the default inputs end at −1.18 % (2024)
and −2.24 % (2026) after commission. The switch-off runs have no such case.

## What the numbers do not show

- **No proof of an edge.** 43 trades are too few. The average of +0.26R has a 95 % range of about
  −0.14R to +0.67R, so it cannot be told apart from zero. Fewer than half the trades won (21 of 43) and
  the middle trade was a loss (−0.31R): 14 targets of about +2R against 21 stops.
- **Not a test on unseen data.** The combination was chosen in another session's simulations on years that include
  both windows. These runs show that MetaTrader reproduces the logic on that history. They do not test it on new
  prices.
- **Weaker over a longer history.** That session reports for the same setup over 2004–2026 +0.15R per trade after
  commission and swap (528 trades): +0.18R in 2004–2011, +0.16R in 2011–2018, +0.03R in 2018–2022 and +0.25R in
  2023–2026. Buys made +0.27R, sells +0.01R. On the years not used for choosing, the gain is not clearly different
  from zero. These figures were not checked here.
- **Two of four years.** 2023 and 2025 were not run in MetaTrader. In the other session's simulation 2023 (from
  March) made about +7R, as much as 2024, and 2025 only +1.3R (before swap). So the one weak year is missing here.
- **Two one-way markets.** Gold rose 28.6 % in the 2024 window and fell about 27 % in the 2026 window.
  The 29 trades in the direction of the year's move made +13.9R, the 14 against it lost 2.6R.
  Entries at random candles with the same number of buys and sells averaged +0.16R in a checker's
  simulation and did at least as well as the tested result in about 3 of 10 draws.
- **Switch off against default inputs is not settled either.** The gap is +0.37R per trade, and with
  this few trades chance alone gives such a gap about one time in seven.
- **Year figures move easily.** With one trade at a time, which zone starts happen to be free decides a
  lot. In a checker's simulation, missing any single entry moves the two-year total from +11.3R to
  anywhere between +4.5R and +18.8R. The MetaTrader-ATR rows differ from the main rows almost only
  through that, so neither ATR is "better".
- **Drawdown.** 2024: counting open trades the account fell 4.66 % from a peak (closed trades only: 3.72 %), more
  than the year's gain, with 6 losses in a row. 2026: 1.82 % (closed trades only: 1.54 %), 3 losses in a row.
- **Late exits carry half the total.** The 8 trades that ended by the 100-candle limit or by the end of
  the data hold +5.6R of the +11.3R.
- **Fills are idealised.** The price model fills every stop exactly at its level and has no delay. On
  real ticks the 21 stops slip by about 0.006R each (0.003R averaged over all 43 trades). More than half of
  that is one weekend-gap stop, which slips by 0.07R.
- **Costs are assumptions.** Commission 0.07 USD per ounce and swap −6.5 % / +1.5 % a year are not a
  broker's rates. Swap is the largest cost, about 0.04R per trade.
- **Account size.** Stops were 24–57 USD per ounce in 2024 and 88–378 in 2026. The smallest lot (0.01)
  risks 0.5 % only on an account of about 8,100 USD (2024 median) to 24,200 USD (2026 median), and
  75,700 USD for the widest stop.
- **Data.** Dukascopy ticks from a public archive, turned into 1-minute candles on a New York + 7 h
  clock. A broker's own prices and candle times can differ, and then so can the signals.

## What was checked

- What the test tool read from the indicator at each candle close equals what the indicator held at the
  end of the test and what a second, fresh copy calculated: all 8 outputs, every candle, all six runs.
- The indicator's outputs in MetaTrader equal the Python replica of the TradingView original
  (`backtest_replicas/fgf.py`) on every candle of both years, switch off and on.
- On an ordinary chart (not the tester) the indicator holds the same values as in the tester on every
  closed candle of both years (`results/plain_chart/`).
- All 43 switch-off trades were derived again from the raw ticks by a checker's program written without sight of
  MetaTrader's trade list: same entries, same kind of exit. A second program that copies MetaTrader's price model
  reproduced every trade of all six runs and the final balances to the cent.
- The trades were compared with the simulation from another session: the same setup on 2023–2026 data, 97 trades,
  its own program instead of MetaTrader. 42 of the 43 trades are in both lists: same entry candle, same direction.
  In 40 of them the exit and the result agree as well. The other two are the trade cut off at the end of 2024 and
  the weekend-gap stop (−1.00R here, −1.07R there). One trade is only here, because the simulation still held a
  trade from before this window. One is only there: on 22 December 2026 it opened on the candle on which the
  previous trade reached its time limit, which this test does not allow. It stood at about 0R when the data ended.
  Both programs use the same price source, candle clock and indicator code. So this checks how the trades are
  handled, not the prices or the indicator. `results/metatrader_vs_simulation.csv` lists every trade side by side
  (results after commission, before swap).
- Not tested: the indicator updating tick by tick on a chart connected to a broker. All checks are on
  closed candles; what it shows on the candle still forming can change until that candle closes.
- Not tested either: opening the chart while the market is closed. In the offline MetaTrader used here the indicator
  stayed empty on a fresh chart until prices arrived, unless its 1-hour and 2-hour data had been loaded before.

## Files

- `FGF_ZoneTester_v4.mq5`: the test tool. It is not a trading robot.
- `results/<run>/`: `fgf_<run>_signals.csv` (every zone start and what was done),
  `fgf_<run>_deals.csv` (every deal), `fgf_<run>_bars.csv` (each closed candle as the tool read it),
  `fgf_<run>_final.csv` (all candles at the end of the test), MetaTrader's `report.htm` with its pictures
  (`fgf_report_<run>*.png`), and the settings of the run (`inputs.set`, `tester.ini`).
- `results/trades_switch_off.csv`, `trades_default_inputs.csv`, `trades_metatrader_atr.csv`: one row per trade.
- `results/balance_switch_off_vs_default.png`: the chart above. `results/plain_chart/`: the indicator's
  values on an ordinary chart, and a screenshot.
- `tools/`: tick files → 1-minute candles (`ticks_to_m1.py`, `m1_to_mqlrates.py`), custom gold symbol
  (`MakeGold.mq5`; set `WithSwap=true` for the swap used here), trade tables (`analyze.py`), the chart
  (`balance_chart.py`), plain-chart dump (`ChartDump.mq5`).

## Running it in your own MetaTrader 5

1. In MetaTrader: File → Open Data Folder. Put the indicator's `FlashGold_Direction_Filter_v1_2.ex5` in
   `MQL5\Indicators\FGF\` and `FGF_ZoneTester_v4.mq5` in `MQL5\Experts\FGF\`. Create the `FGF` folders if they are
   missing. The indicator file is in the folder `MT5` of the branch `claude/peaceful-ramanujan-3aqz4w`.
2. Open `FGF_ZoneTester_v4.mq5` in MetaEditor and press Compile (F7).
3. In the Strategy Tester choose the expert `FGF\FGF_ZoneTester_v4`, your gold symbol, H4 and your dates. Set the
   deposit to **1,000,000** and the modelling to **1 minute OHLC**, as here. The two "Every tick" models were not tried.
   With "Open prices only" MetaTrader stops the test at once, because the indicator needs 1-hour and 2-hour candles.
   The default inputs are the combination above.
4. After the test, read the Journal tab of the Strategy Tester. A line with **WARNING** means that the result is not
   complete or not right, for example because the deposit is too small, an order was larger than your broker allows,
   or the broker refused an order.
5. The result files are in `%APPDATA%\MetaQuotes\Terminal\Common\Files` (paste that into the address bar of a Windows
   folder). Give the input "Tag in the output file names" (`InpTag`) a new name for each test, or the next test
   replaces the files.

The percentages in the table belong to a deposit of 1,000,000 and to the price data used here. Your broker's prices
will give other ones. With MetaTrader's usual 10,000 the 2026 test took no trade at all, because even the smallest
order (0.01 lot) would have risked more than 0.5 %. The 2024 test skipped 4 zone starts and ended at +7.21 % instead
of +3.04 %: a better-looking result, but not the result of the setup.

The figures above hold for a gold symbol with a price step of 0.01. With another step the indicator's input
"Spread pts" means another amount, so its zones can differ. On a 3-digit copy of the 2026 data there was one more
zone start and the same 20 trades (+2.58 % instead of +2.56 %). A step of 0.1 was not tried. The tool prints a NOTE
when the step is not 0.01.

The tool only starts in the Strategy Tester. On a normal chart it shows a message, refuses to start and is removed
from the chart (tested), so it cannot place an order on a real account.

Note for anyone calling the indicator from code: each `input group` line of the indicator takes a
parameter slot of its own in `iCustom`. The call must pass an empty string first:
`iCustom(symbol, period, "FGF\\FlashGold_Direction_Filter_v1_2", "", true, PERIOD_H1, 0, 0, 60, 1, 0, 0.25, false)`.
Without it every value lands one place off. With these values the indicator then refuses to start; with
others it could run on wrong settings without a message.
