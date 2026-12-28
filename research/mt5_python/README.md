# Mirador for MetaTrader 5 (28 December 2026)

One Python program with the 48 rows of gold and Bitcoin strategies of the list below (122 setups of the Loma EA, v1.35, on charts from 2 to 30 minutes). It joins the MT5 that is open on a Windows PC, reads the prices there and works out the signals with the rules of the EA. It has two modes:

- **Shadow mode** (`3_SHADOW`): it trades on paper only, at the live prices, and keeps the score. It sends no orders. All 48 rows are switched on for it.
- **Trading** (`4_TRADE`): it sends orders to MT5. This is locked twice: `settings.txt` says `trading = no`, and no row says `trade`.

**Download: [`Mirador_MT5.zip`](Mirador_MT5.zip).** The steps are in `START_HERE.txt` inside (here: [`program/START_HERE.txt`](program/START_HERE.txt)). To ask somebody else to run shadow mode, send them the text in [`SHADOW_PROMPT.md`](SHADOW_PROMPT.md). What comes after shadow mode is in [`PLAN.md`](PLAN.md).

The first version, of 27 December, was called "Loma in Python". It held eleven slower strategies and had no trades on paper. Those eleven are still in the program, but switched off. The new name keeps it apart from the Loma EA.

**Not proven, and not recommended for live trading.** It has never traded on a broker account, not even on a demo account.

## The list

| Market | TF | Trailing system | Word in `settings.txt` | Setups | PF on the list | Trades |
|---|---|---|---|---|---|---|
| Gold | M2 | Stepped | `gold_m2_stepped` | 2 | 1.06 | 105 |
| Gold | M5 | Hump structure | `gold_m5_hump` | 4 | 1.27 | 141 |
| Gold | M5 | Chandelier | `gold_m5_chandelier` | 4 | 1.19 | 157 |
| Gold | M5 | Bollinger band | `gold_m5_bollinger` | 2 | 1.13 | 73 |
| Gold | M5 | Higher-timeframe candle | `gold_m5_htf_candle` | 1 | 1.08 | 58 |
| Gold | M5 | Profit lock | `gold_m5_profit_lock` | 2 | 1.07 | 102 |
| Gold | M10 | ATR at entry | `gold_m10_atr` | 4 | 1.57 | 203 |
| Gold | M10 | Percent of price | `gold_m10_percent` | 4 | 1.25 | 182 |
| Gold | M10 | Bollinger band | `gold_m10_bollinger` | 5 | 1.15 | 180 |
| Gold | M10 | Swing pivots | `gold_m10_pivots` | 3 | 1.08 | 150 |
| Gold | M15 | Percent of price | `gold_m15_percent` | 1 | 1.41 | 25 |
| Gold | M30 | Swing pivots | `gold_m30_pivots` | 2 | 1.06 | 68 |
| BTC | M2 | ATR at entry | `btc_m2_atr` | 3 | 1.97 | 121 |
| BTC | M2 | Percent of price | `btc_m2_percent` | 1 | 1.72 | 32 |
| BTC | M2 | Stepped | `btc_m2_stepped` | 1 | 1.61 | 22 |
| BTC | M2 | Parabolic SAR | `btc_m2_sar` | 3 | 1.37 | 109 |
| BTC | M2 | Chandelier | `btc_m2_chandelier` | 1 | 1.22 | 36 |
| BTC | M3 | Percent of price | `btc_m3_percent` | 1 | 2.59 | 23 |
| BTC | M3 | Swing pivots | `btc_m3_pivots` | 3 | 2.25 | 90 |
| BTC | M3 | SMA | `btc_m3_sma` | 3 | 2.11 | 83 |
| BTC | M3 | Parabolic SAR | `btc_m3_sar` | 2 | 1.63 | 67 |
| BTC | M3 | Candle lows / highs | `btc_m3_candles` | 3 | 1.41 | 140 |
| BTC | M3 | Chandelier | `btc_m3_chandelier` | 2 | 1.36 | 43 |
| BTC | M3 | Risk multiples | `btc_m3_risk` | 1 | 1.31 | 37 |
| BTC | M3 | ATR at entry | `btc_m3_atr` | 1 | 1.30 | 64 |
| BTC | M3 | Bollinger band | `btc_m3_bollinger` | 2 | 1.16 | 56 |
| BTC | M5 | Chandelier | `btc_m5_chandelier` | 1 | 1.93 | 25 |
| BTC | M5 | EMA | `btc_m5_ema` | 1 | 1.92 | 31 |
| BTC | M5 | Risk multiples | `btc_m5_risk` | 2 | 1.86 | 52 |
| BTC | M5 | Candle lows / highs | `btc_m5_candles` | 3 | 1.81 | 156 |
| BTC | M5 | Higher-timeframe candle | `btc_m5_htf_candle` | 4 | 1.69 | 166 |
| BTC | M5 | Percent of price | `btc_m5_percent` | 2 | 1.54 | 70 |
| BTC | M5 | SMA | `btc_m5_sma` | 6 | 1.44 | 205 |
| BTC | M5 | ATR at entry | `btc_m5_atr` | 1 | 1.41 | 30 |
| BTC | M5 | Bollinger band | `btc_m5_bollinger` | 3 | 1.33 | 112 |
| BTC | M5 | Hump structure | `btc_m5_hump` | 4 | 1.30 | 124 |
| BTC | M5 | Profit lock | `btc_m5_profit_lock` | 4 | 1.28 | 214 |
| BTC | M5 | Parabolic SAR | `btc_m5_sar` | 3 | 1.14 | 97 |
| BTC | M5 | Stepped | `btc_m5_stepped` | 3 | 1.10 | 101 |
| BTC | M10 | EMA | `btc_m10_ema` | 2 | 1.90 | 102 |
| BTC | M10 | Swing pivots | `btc_m10_pivots` | 4 | 1.49 | 129 |
| BTC | M10 | SMA | `btc_m10_sma` | 1 | 1.49 | 48 |
| BTC | M10 | Hump structure | `btc_m10_hump` | 2 | 1.42 | 66 |
| BTC | M10 | Stepped | `btc_m10_stepped` | 3 | 1.32 | 161 |
| BTC | M10 | Higher-timeframe candle | `btc_m10_htf_candle` | 4 | 1.25 | 162 |
| BTC | M10 | Risk multiples | `btc_m10_risk` | 4 | 1.08 | 192 |
| BTC | M15 | EMA | `btc_m15_ema` | 1 | 1.34 | 34 |
| BTC | M30 | ATR at entry | `btc_m30_atr` | 3 | 1.06 | 100 |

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
2. **The months of the list through the whole program:** shadow mode ran with a stand-in for MT5 that played back Bitcoin second by second and gold tick by tick. The version just before this one made 4,740 trades, the backtest 4,744, and 4,721 are the same. In total 637R in the program and
   647R in the backtest, before commission (R is the amount a trade risks). **Small repairs followed, and this replay is being repeated on the version in the zip.**
3. **When something goes wrong** (`tests.py`): all 75 tests pass on the version in the zip.
4. **With the real MetaTrader5 package (5.0.6231) and a real MT5 (build 6411)** under Wine on Linux: the installer and the start files work, and the program never opened MT5 by itself. That MT5 had no account, so no real price ever went through it. Wine lacks `certutil`, the tool of Windows that checks the fingerprints; a stand-in took its place.
5. **Reviews by other Claude agents.** Three looked at the part with the 48 rows and three others checked their findings. What was confirmed is repaired or stated in the guide.

Still running on 28 December: the repeated replay, the check with deliberate mistakes (`breaks.py`) and the longer runs with random faults. Their results will be added here.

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
| `tests.py`, `breaks.py`, `random_faults.py` | The tests, the check that they notice mistakes, and the test with random faults. They need numpy, pandas and numba. |

The installer takes Python 3.13.17 from nuget.org and two packages from pypi.org into its own folder. It checks the fingerprint of each file and installs nothing else on the PC.
