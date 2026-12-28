# Mirador for MetaTrader 5 (28 December 2026)

One Python program with the 48 rows of gold and Bitcoin strategies of the list below (122 setups of the Loma EA, v1.35, on charts from 2 to 30 minutes). It joins the MT5 that is open on a Windows PC, reads the prices there and works out the signals with the rules of the EA. It has two modes:

- **Shadow mode** (`3_SHADOW`): it trades on paper only, at the live prices, and keeps the score. It sends no orders. All 48 rows are switched on for it.
- **Trading** (`4_TRADE`): it sends orders to MT5. This is locked twice: `settings.txt` says `trading = no`, and no row says `trade`.

**Download: [`Mirador_MT5.zip`](Mirador_MT5.zip).** The steps are in `START_HERE.txt` inside (here: [`program/START_HERE.txt`](program/START_HERE.txt)). To ask somebody else to run shadow mode, send them the text in [`SHADOW_PROMPT.md`](SHADOW_PROMPT.md). What comes after shadow mode is in [`PLAN.md`](PLAN.md).

The first version, of 27 December, was called "Loma in Python". It held eleven slower strategies and had no trades on paper. Those eleven are still in the program, but switched off. The new name keeps it apart from the Loma EA.

**Not proven, and not recommended for live trading.** It has never traded on a broker account, not even on a demo account.

## The list

| Market | TF | Trailing system | Word in `settings.txt` | Setups | PF on the list | Trades | PF of the program* | Same trades |
|---|---|---|---|---|---|---|---|---|
| Gold | M2 | Stepped (4) | `gold_m2_stepped` | 2 | 1.06 | 105 | 1.17 | 105 |
| Gold | M5 | Hump structure (13) | `gold_m5_hump` | 4 | 1.27 | 141 | 1.40 | 141 |
| Gold | M5 | Chandelier (5) | `gold_m5_chandelier` | 4 | 1.19 | 157 | 1.31 | 156 |
| Gold | M5 | Bollinger band (10) | `gold_m5_bollinger` | 2 | 1.13 | 73 | 1.34 | 72 |
| Gold | M5 | Higher-timeframe candle (11) | `gold_m5_htf_candle` | 1 | 1.08 | 58 | 1.19 | 56 |
| Gold | M5 | Profit lock (3) | `gold_m5_profit_lock` | 2 | 1.07 | 102 | 1.21 | 100 |
| Gold | M10 | ATR at entry (1) | `gold_m10_atr` | 4 | 1.57 | 203 | 1.58 | 198 |
| Gold | M10 | Percent of price (2) | `gold_m10_percent` | 4 | 1.25 | 182 | 1.39 | 180 |
| Gold | M10 | Bollinger band (10) | `gold_m10_bollinger` | 5 | 1.15 | 180 | 1.21 | 175 |
| Gold | M10 | Swing pivots (12) | `gold_m10_pivots` | 3 | 1.08 | 150 | 1.26 | 146 |
| Gold | M15 | Percent of price (2) | `gold_m15_percent` | 1 | 1.41 | 25 | 1.53 | 25 |
| Gold | M30 | Swing pivots (12) | `gold_m30_pivots` | 2 | 1.06 | 68 | 1.11 | 67 |
| BTC | M2 | ATR at entry (1) | `btc_m2_atr` | 3 | 1.97 | 121 | 1.96 | 121 |
| BTC | M2 | Percent of price (2) | `btc_m2_percent` | 1 | 1.72 | 32 | 1.71 | 32 |
| BTC | M2 | Stepped (4) | `btc_m2_stepped` | 1 | 1.61 | 22 | 1.60 | 22 |
| BTC | M2 | Parabolic SAR (9) | `btc_m2_sar` | 3 | 1.37 | 109 | 1.37 | 109 |
| BTC | M2 | Chandelier (5) | `btc_m2_chandelier` | 1 | 1.22 | 36 | 1.32 | 36 |
| BTC | M3 | Percent of price (2) | `btc_m3_percent` | 1 | 2.59 | 23 | 2.59 | 23 |
| BTC | M3 | Swing pivots (12) | `btc_m3_pivots` | 3 | 2.25 | 90 | 2.23 | 90 |
| BTC | M3 | SMA (8) | `btc_m3_sma` | 3 | 2.11 | 83 | 2.10 | 83 |
| BTC | M3 | Parabolic SAR (9) | `btc_m3_sar` | 2 | 1.63 | 67 | 1.56 | 67 |
| BTC | M3 | Candle lows / highs (6) | `btc_m3_candles` | 3 | 1.41 | 140 | 1.41 | 140 |
| BTC | M3 | Chandelier (5) | `btc_m3_chandelier` | 2 | 1.36 | 43 | 1.48 | 43 |
| BTC | M3 | Risk multiples (0) | `btc_m3_risk` | 1 | 1.31 | 37 | 1.32 | 37 |
| BTC | M3 | ATR at entry (1) | `btc_m3_atr` | 1 | 1.30 | 64 | 1.29 | 64 |
| BTC | M3 | Bollinger band (10) | `btc_m3_bollinger` | 2 | 1.16 | 56 | 1.16 | 56 |
| BTC | M5 | Chandelier (5) | `btc_m5_chandelier` | 1 | 1.93 | 25 | 1.94 | 25 |
| BTC | M5 | EMA (7) | `btc_m5_ema` | 1 | 1.92 | 31 | 1.91 | 31 |
| BTC | M5 | Risk multiples (0) | `btc_m5_risk` | 2 | 1.86 | 52 | 1.74 | 52 |
| BTC | M5 | Candle lows / highs (6) | `btc_m5_candles` | 3 | 1.81 | 156 | 1.84 | 156 |
| BTC | M5 | Higher-timeframe candle (11) | `btc_m5_htf_candle` | 4 | 1.69 | 166 | 1.67 | 166 |
| BTC | M5 | Percent of price (2) | `btc_m5_percent` | 2 | 1.54 | 70 | 1.68 | 70 |
| BTC | M5 | SMA (8) | `btc_m5_sma` | 6 | 1.44 | 205 | 1.45 | 205 |
| BTC | M5 | ATR at entry (1) | `btc_m5_atr` | 1 | 1.41 | 30 | 1.39 | 30 |
| BTC | M5 | Bollinger band (10) | `btc_m5_bollinger` | 3 | 1.33 | 112 | 1.32 | 112 |
| BTC | M5 | Hump structure (13) | `btc_m5_hump` | 4 | 1.30 | 124 | 1.30 | 124 |
| BTC | M5 | Profit lock (3) | `btc_m5_profit_lock` | 4 | 1.28 | 214 | 1.33 | 214 |
| BTC | M5 | Parabolic SAR (9) | `btc_m5_sar` | 3 | 1.14 | 97 | 1.14 | 97 |
| BTC | M5 | Stepped (4) | `btc_m5_stepped` | 3 | 1.10 | 101 | 1.10 | 101 |
| BTC | M10 | EMA (7) | `btc_m10_ema` | 2 | 1.90 | 102 | 1.88 | 102 |
| BTC | M10 | Swing pivots (12) | `btc_m10_pivots` | 4 | 1.49 | 129 | 1.47 | 129 |
| BTC | M10 | SMA (8) | `btc_m10_sma` | 1 | 1.49 | 48 | 1.46 | 48 |
| BTC | M10 | Hump structure (13) | `btc_m10_hump` | 2 | 1.42 | 66 | 1.30 | 66 |
| BTC | M10 | Stepped (4) | `btc_m10_stepped` | 3 | 1.32 | 161 | 1.31 | 161 |
| BTC | M10 | Higher-timeframe candle (11) | `btc_m10_htf_candle` | 4 | 1.25 | 162 | 1.25 | 162 |
| BTC | M10 | Risk multiples (0) | `btc_m10_risk` | 4 | 1.08 | 192 | 1.09 | 192 |
| BTC | M15 | EMA (7) | `btc_m15_ema` | 1 | 1.34 | 34 | 1.35 | 34 |
| BTC | M30 | ATR at entry (1) | `btc_m30_atr` | 3 | 1.06 | 100 | 1.09 | 100 |

\* Shadow mode of this program, played on the stored prices of the same months. Its PF is before commission, the one on the list after it (gold). "Same trades" are those that the backtest behind the list made too.

**What the PF on the list is worth.**

- It is from 16 May to 13 November 2026, and the rows were chosen because of those months. That is no test. New days in shadow mode are.
- None of the 48 rows made money in all of the earlier periods that were checked. Of the 12 gold rows none was above 1.0 in July to December 2024. Of the 36 Bitcoin rows 16 were above 1.0 in 2024 and one in 2023, and that one lost in 2024.
- It assumed for gold VT Markets' spread of 0.15 USD plus 0.60 USD commission per ounce, and for Bitcoin a spread of 10 USD and no overnight cost.
- The nine combinations that were tested forward (32 presets, `presets/nine2026/`) are among the 48 rows. No preset was changed, so new days in shadow mode also go on testing them.

Which setup belongs to which row, and to which preset file: [`list48.csv`](list48.csv). 61 of the 122 had no preset file yet; those are now in [`../../presets/shadow48/`](../../presets/shadow48/).

Many setups have the EA's trend filter: they buy only above the moving average of a bigger chart and sell only below it. It is not the FlashGold Direction Filter.

## How shadow mode works

- The signals, the lot sizes and the way the stop follows the price come from the same code that sends the orders in the other mode. Only the broker is replaced by one on paper, which fills an order at the live price after 0.2 seconds.
- A stop or a target is compared with every single price that MT5 has stored, not only with the price of the moment. The trade is closed at the price that reached it, which can be a little worse than the stop itself.
- After a restart, a lost connection or a sleep of the PC it works out from the stored prices whether a stop was reached meanwhile. Signals of that time are missing, and the summary lists those times.
- It counts the real spread and the overnight cost that MT5 states. The commission is missing, because MT5 does not tell it before a real trade.
- It has play money (100,000 USD, or 10,000,000 USC), so any account will do: demo, real, without money, with the investor password. "Algo Trading" stays off.
- No order can leave. Before it begins, the two functions of the MetaTrader5 package that handle orders are replaced by one that refuses, and whatever shadow mode does not know is refused too.
- It is kinder than a real broker in one point: every order is filled at once, in full, at the price on the screen.

What it writes: `shadow_trades.csv` (every trade), `shadow_summary.txt` (the score of each row in plain words). Neither holds an account number. The summary names the broker.

## Which accounts 4_TRADE trades on

- Every demo account.
- One real account: the one whose number the user types into `settings.txt` on their own PC, and only if it is a cent account (MT5 shows USC, EUC or GBC).
- No other real account, no contest account, no account that keeps only one position per market ("netting").

It never asks for a password, never starts MT5 and never logs in. It writes no account number into its log or its notes.

## What was tested, and how it came out

1. **The 48 rows.** All of them were rebuilt from the presets and gave the PF and the number of trades of the list, 4,744 trades in all. The 7,581 input values in the program equal those in the preset files (`build.py check`).
2. **The months of the list through the whole program** (`replay.py run ... shadow`, `replay.py list`): shadow mode ran with a stand-in for MT5 that played back Bitcoin second by second and gold tick by tick. It made 4,740 trades, the backtest 4,744, and **4,721 are the same**. 4,653 of them ended within 0.1R of the
   backtest and 24 differ by more than 0.5R, where a stop was just missed or just reached. In total: 637.5R in the program, 647.0R in the backtest, before commission (R is the amount a trade risks). Per row: [`../results/mt5_python/list48_2026.csv`](../results/mt5_python/list48_2026.csv).
3. **The eleven slower strategies, all of 2026.** Trading mode made 288 trades, 284 of them the same as the backtest's 286. Shadow mode made the same 288, each at the same second and the same price. No order left the program.
   To save time a replay lets the program look only at moments when it could do something. In 23 short periods the same days were also played with a look every half second (`replay.py same`): every request was the same, at the same moment.
4. **When something goes wrong** (`tests.py` and `tests_more.py`, 111 tests on invented prices): the 14 trailing systems against a second calculation with another method, trading hours, the longest time of a trade, the weekend, a lost connection, prices that are still loading, a restart, a sleeping PC, a stop reached while the program was off,
   a changed account, damaged notes, slips in `settings.txt`, and more. `breaks.py` breaks the program in 235 places, one at a time: the tests noticed every one. `random_faults.py` lets random faults happen at random moments: 80 runs with 5,788 faults, 7,432 trades and 46,743 changes of a stop. No rule was broken. On paper 3,134 ends could be judged, and all were the ones that a broker would have made.
5. **With the real MetaTrader5 package (5.0.6231) and a real MT5 (build 6411)** under Wine on Linux: the installer, the start files and the messages work, and the program never opened MT5 by itself. That MT5 had no account, so no real price ever went through it. Wine lacks `certutil`, the tool of Windows that checks the fingerprints; a stand-in took its place.
6. **Reviews by other Claude agents.** Seven reviews of the shadow mode and of the part with the 48 rows; for each a further agent checked the findings. The trailing systems were compared with the EA's code line by line, and 5,400 levels came out the same in a second program. What was confirmed is repaired, or stated here and in the guide. The last review was about the tests themselves: it found rules without a test, and 36 tests were added (`tests_more.py`). The program in the zip passes them unchanged.

## What was not tested

- **A real connection to a broker.** How your broker's MT5 answers and names its markets, and how big one lot of Bitcoin is there, is not known here. `2_CHECK.bat` shows it.
- **Windows itself.** The files were run under Wine only.
- **The economic news.** The presets let the EA pause around US news. The program cannot, and the backtest did not have it either.

## Where it differs from the EA

- A signal is traded within 120 seconds after the new bar began to trade and before that bar ends, or not at all.
- For 20 seconds after a new connection it decides nothing new, because MT5 may still be loading prices and trades.
- It waits until MT5 has enough history: 1,000 bars, and three times the length of the average of the trend filter.
- With the trailing systems that follow every price (risk multiples and stepped) the stop is moved less often than by the EA: with risk multiples at most every 30 seconds, or after 5 when the new place is at least 0.05R better. The other systems decide once a minute, as in the EA.
- A stop that somebody takes away comes back to the best place that it has had. If the price is already past it, the trade is closed.
- In 4_TRADE, after a loss of 20% on its own trades, counted from their best point, it opens no new ones until the user deletes a file. Shadow mode has no such limit.
- In the hour in autumn when MT5's clock goes back, open Bitcoin trades on paper are checked against the present price only.
- Every setup risks 0.5% per trade, whatever its preset file says. With all 48 rows on, up to 122 trades can be open (36 at most in the months of the list).
- Its trades carry the preset's magic number plus 10,000,000. The EA and the program do not touch each other's trades, but with the same strategy on the same account every trade would be made twice.

## Files

| File | What it is |
|---|---|
| `program/` | What is in the zip: the program `mirador.py`, `settings.txt`, the installer, four start files and the guide. |
| `list48.csv` | The 122 setups of the 48 rows, with their preset files. |
| `build.py` | Writes the strategies into the program from the preset files, checks them, packs the zip. |
| `fake_mt5.py` | The stand-in for MT5: the functions of the MetaTrader5 package, and a broker behind them. |
| `replay.py` | Stored prices through the program, and the comparison with the backtest. It needs the price files, which are not in the repository. |
| `tests.py`, `tests_more.py`, `breaks.py`, `random_faults.py` | The tests, the check that they notice mistakes, and the test with random faults. They need numpy, pandas and numba. |

The installer takes Python 3.13.17 from nuget.org and two packages from pypi.org into its own folder. It checks the fingerprint of each file and installs nothing else on the PC.
