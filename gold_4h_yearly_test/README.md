# Gold 4h test, every year since 2004

The [FlashGold Direction Strategy](../FlashGold_Direction_Strategy.pine) with one fixed set of settings on a 4-hour gold chart, from June 2004 until now, and the scripts that bring the test up to date.

**This is not a reason to trade real money.** It is a simulation, the gain per year is small, and most of the profit comes from the years on which the settings were chosen. In the other years the overnight fee, which is not included, would take about all of it. Prices that differ by a few cents, as between two brokers, are enough to change the result a lot. Nothing here was run in TradingView.

## Result

<!-- begin results: written by yearly_test.py -->
**699 closed trades, 16 June 2004 to 23 December 2026: $100,000 became $133,434 (+33.4%, about 1.3% a year).**

![Balance after each closed trade and result of each year](results/every_year.svg)

| | |
|---|---|
| Winning trades | 42% |
| Profit factor (money won / money lost) | 1.20 |
| Years up / down | 13 / 10 |
| Worst fall of the balance | 9.1%, April 2007 to January 2011 |
| Longest time without a new high | May 2017 to August 2024 |
| Buys / sells | $44,450 / −$11,016 |
| Trades in the periods the settings were chosen on (May 2011 to June 2018 and January 2023 to December 2026) | 352 trades, 85% of the profit |
| Trades in the other periods before 24 December 2026 | 347 trades, $5,021 |
| The same test when every minute's price is moved by about 10 cents at random, 24 runs | +9.0% to +40.5%, middle +25.6% |
| Overnight fee, not included: at 3% a year of the trade's value it would cost about | $10,976 in total, $5,250 of it in the other periods |
| Trades since then, on prices nobody had seen | none yet |
| Open at the end, not counted | sell from 21 December 2026, 22:00 UTC at 3,617.06 |

| Year | Trades | Winners | Result | Worst fall in the year | Balance at the end |
|---|---|---|---|---|---|
| 2004 | 15 | 4 | −0.9% | 1.8% | $99,113 |
| 2005 | 25 | 13 | +3.1% | 1.3% | $102,226 |
| 2006 | 26 | 13 | +3.9% | 1.5% | $106,262 |
| 2007 | 32 | 12 | −0.6% | 4.0% | $105,622 |
| 2008 | 33 | 11 | −2.1% | 4.2% | $103,435 |
| 2009 | 31 | 12 | +1.9% | 2.4% | $105,447 |
| 2010 | 27 | 7 | −4.2% | 5.7% | $101,019 |
| 2011 | 29 | 13 | +3.0% | 2.4% | $104,070 |
| 2012 | 30 | 8 | −2.1% | 5.6% | $101,884 |
| 2013 | 28 | 12 | +3.1% | 2.9% | $105,012 |
| 2014 | 23 | 12 | +5.4% | 2.1% | $110,695 |
| 2015 | 31 | 11 | −2.0% | 3.8% | $108,437 |
| 2016 | 32 | 14 | +2.1% | 2.6% | $110,712 |
| 2017 | 36 | 13 | −0.7% | 3.5% | $109,934 |
| 2018 | 30 | 12 | −1.0% | 3.7% | $108,846 |
| 2019 | 30 | 13 | +2.1% | 2.0% | $111,094 |
| 2020 | 29 | 10 | −3.2% | 4.6% | $107,582 |
| 2021 | 36 | 19 | +3.5% | 2.0% | $111,323 |
| 2022 | 33 | 16 | −0.1% | 2.0% | $111,255 |
| 2023 | 31 | 13 | +1.4% | 4.4% | $112,778 |
| 2024 | 36 | 21 | +6.5% | 2.1% | $120,110 |
| 2025 | 35 | 19 | +6.8% | 1.7% | $128,326 |
| 2026 | 41 | 19 | +4.0% | 1.6% | $133,434 |
<!-- end results -->

The full list is in [results/trades.csv](results/trades.csv), the table above in [results/years.csv](results/years.csv). A trade counts in the year in which it was closed.

## Settings

Everything else stays at the script's defaults (filter on 1 hour, risk 0.5% per trade, at most 50 ounces).

| Input in TradingView | Here | Script default |
|---|---|---|
| Allow trading against the signal | off | on |
| Close when the entry zone ends | off | on |
| Reverse on an opposite entry | off | on |
| Stop loss, ATR mult | 3 | 1 |
| Take profit, R multiple of SL | 2 | 3 |
| Time stop, bars | 100 | 0 (off) |
| Properties: initial capital | 100,000 USD | 10,000 USD |
| Properties: commission | 0.45 USD per contract (ounce) | 0 |

The commission is paid on entry and on exit and stands for the spread.

## What TradingView should show

With these settings on a 4-hour chart of OANDA:XAUUSD, the result depends on how many candles your plan loads ([limits by plan](https://www.tradingview.com/support/solutions/43000480679-historical-intraday-data-bars-and-limits-explained/)):

<!-- begin tradingview: written by yearly_test.py -->
| 4h candles on the chart | TradingView plan | First trade | Closed trades | Result | Range with random price differences | Worst fall |
|---|---|---|---|---|---|---|
| 5,000 | Basic | 12 October 2023 | 118 | +19.9% | +14.7% to +25.8% | 2.1% |
| 10,000 | Essential, Plus | 8 July 2020 | 227 | +20.7% | +9.1% to +26.0% | 4.4% |
| 20,000 | Premium | 21 January 2014 | 422 | +24.6% | +7.2% to +28.2% | 6.7% |
| 25,000 | Expert | 27 October 2010 | 514 | +29.7% | +13.3% to +34.4% | 6.7% |
| all 34,620 | Ultimate | 18 December 2009 | 538 | +25.8% | +9.4% to +32.4% | 7.0% |
<!-- end tradingview -->

The last row starts later than the test above because the strategy also reads 1-hour candles, and a script gets [at most 100,000 of them by default](https://www.tradingview.com/pine-script-docs/writing/limitations/).

**Check first that the 4-hour candles start at 17:00, 21:00, 1:00, 5:00, 9:00 and 13:00 New York time.** The table fits only such a chart. In December 2026, 10,000 candles that start one hour later gave +32.3% instead of +20.7%.

Even then the result will differ: the prices here do not come from OANDA, and a few cents of difference are enough to make many trades start at another time. For the range in the table, every minute's price was moved by about 10 cents at random, in 24 runs. A result inside the range fits this test, and one somewhat outside it is still possible.

Why 10 cents: about 7 of 10 trades then keep their start time, as with a second real price source:

| Trades started | Same start time | Profit here | Profit with the second source |
|---|---|---|---|
| May 2011 to June 2018 | 143 of 210 | $7,327 | $6,377 |
| January 2023 to March 2025 | 51 of 73 | $10,750 | $11,136 |

To compare trade by trade, [download the list of trades](https://www.tradingview.com/pine-script-docs/faq/strategies/) in TradingView, if your plan offers it, and write the matching list from here, for example for 10,000 candles:

```bash
python3 gold_4h_yearly_test/yearly_test.py --chart 10000 --out list.csv
```

## Bring it up to date

```bash
python3 gold_4h_yearly_test/prices.py
```

```bash
python3 gold_4h_yearly_test/yearly_test.py
```

The first script loads the prices, the second one runs the test and rewrites the results and the two tables on this page. It also says whether a trade that was saved earlier has changed. Or ask Claude, in a session on this repository, to update the yearly gold test.

Needed: git, and Python 3 with four packages:

```bash
python3 -m pip install numpy pandas numba pyarrow
```

The first run loads about 3.5 GB, which took 4 minutes on a machine with 4 processor cores. Later runs load only the newest weeks.

## Where the prices come from

| Period | Source | Form |
|---|---|---|
| June 2004 to May 2011, June 2018 to December 2022 | parshant65-lang/gold-xauusd-1m-2004-2009-historical-data and its three later parts | 1-minute candles |
| May 2011 to June 2018 | FX-Data/fx-data-xauusd-ds | Dukascopy ticks |
| January 2023 to now | touhid-hz/xauusd-tick-data-2023 and the following years, refreshed every week | Dukascopy ticks |

All are public GitHub repositories. The prices belong to their sources, so they are not copied into this repository. The candles use the bid price and a day that starts at 17:00 in New York. By all signs OANDA's gold chart in TradingView does the same, but that is not confirmed yet.

The prices have holes:

- **May 2011 to June 2018, filled.** The ticks have no prices from 00:00 to 01:00 UTC on any day. This hour, and any other hour without ticks, comes from the 1-minute candles where they have it. The first version of this test did not do that: it ended at $139,085 instead of $133,434, and only 137 of the 210 trades of those years started at the same time.
- **Before May 2011, not filled.** There are no prices from 18:00 to 19:00 in New York, in some weeks from 19:00 to 20:00 instead or as well. Some evenings have more gaps, and 13 whole working days are missing. No other source was found, so the results of those years are less certain.
- **63 days since May 2011, not filled.** There are no prices from 18:00 to 19:00 in New York, mostly in weeks when only the US or only Europe had changed its clocks (March 2014, autumn 2018, spring and autumn 2019, spring 2020). This matters little: with an unchanged price in that hour, 696 of the 699 trades start at the same time and the end is $132,446.

## How it was checked

As of 25 December 2026:

- The strategy is not rewritten here: the test uses the repository's Python copies, [fgds.py](../backtest_replicas/fgds.py) and [fgf.py](../backtest_replicas/fgf.py).
- The real Pine script was run on the same candles with PineTS, an open-source program that runs Pine scripts outside TradingView. It ran in five stretches that together cover the whole time, each starting again with $100,000. All 696 trades were the same as in the Python copy run on the same stretch: time, side, size, prices and profit, apart from rounding. By their times they contain 695 of the 699 trades above; the other four were open where two stretches meet.
- The clock of the 1-minute candles was checked: week by week against the ticks (2011 to 2018) and by the daily trading break (2018 to 2022), and by the price jump at the 8:30 New York news (2004 to 2011).
- Separate code rebuilt 50 days from the raw files and all candles from the minutes, and recalculated all 699 trades: entry, size, stop, target, exit, fees and balance. No difference, apart from rounding.
- Still open: a comparison with a list of trades from TradingView itself.

## What the numbers leave out

- **The overnight fee.** Trades stay open for 6 days on average. At 3% a year, an assumption because brokers differ, the fee would take about a third of the whole profit and about all of the profit outside the periods the settings were chosen on (see the table at the top).
- **Slippage and gaps between brokers.** Stops and targets fill at their price, or at the open when a candle opens beyond them.
- **Smaller trades when gold was cheap.** The 50-ounce limit held every trade of 2004 and 2005 below 0.5% risk, and some in 2006, 2007 and 2017 to 2019.
