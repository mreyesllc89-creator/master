# Loma in Python for MetaTrader 5 (27 December 2026)

One Python program with eleven Loma strategies. It joins the MT5 that is open on a Windows PC, reads the prices there, works out the signals with the rules of the EA (v1.35) and sends the orders to that MT5.

**Download: [`Loma_Python_MT5.zip`](Loma_Python_MT5.zip).** The steps are in `START_HERE.txt` inside (here: [`program/START_HERE.txt`](program/START_HERE.txt)).

**Not proven, and not recommended for live trading.** It has never traded on a broker account, not even on a demo account. The strategies were switched on because they made money in 2026, so their results of 2026 are no test of this choice.

## What is in it

| Strategy | Preset file in `presets/` | On | 2026 to 26 December, alone on $10,000 at 0.5% risk | Tests passed |
|---|---|---|---|---|
| Bitcoin 1 | `best10_h1/btc/Loma_BTC_H1_Best1_Both_AllDay_D1.set` | yes | +$738 | 7 of 7 |
| Bitcoin 2 | `best10_h1/btc/Loma_BTC_H1_Best2_Both_AllDay_D1.set` | yes | +$549 | 6 of 7 |
| Bitcoin 3 | `best10_h1/btc/Loma_BTC_H1_Best3_Both_AllDay_NoFilter.set` | yes | +$158 | 3 of 7 |
| Bitcoin 4 | `best10_h1/btc/Loma_BTC_H1_Best4_Both_AllDay_D1.set` | yes | +$273 | 7 of 7 |
| Bitcoin 5 | `best10_h1/btc/Loma_BTC_H1_Best5_Both_AllDay_H4.set` | yes | +$347 | 6 of 7 |
| Bitcoin 30min | `btc_wf/Loma_WF_BTC_M30_xlzc_stoch_01_Buy_AllDay_NoFilter.set` | yes | +$293 | 7 of 7 |
| Gold 1 | `best10_h1/gold/Loma_Gold_H1_Best1_Both_AllDay_D1.set` | yes | +$460 | 6 of 6 |
| Gold 2 | `best10_h1/gold/Loma_Gold_H1_Best2_Both_AllDay_H4.set` | **no** | **-$181** | 1 of 6 |
| Gold 3 | `best10_h1/gold/Loma_Gold_H1_Best3_Both_AllDay_H4.set` | yes | +$174 | 1 of 6 |
| Gold 4 | `best10_h1/gold/Loma_Gold_H1_Best4_Both_AllDay_NoFilter.set` | yes | +$106 | 3 of 6 |
| Gold 5 | `best10_h1/gold/Loma_Gold_H1_Best5_Both_AllDay_D1.set` | yes | +$426 | 6 of 6 |

These figures come from the backtest of [`../improve/WHICH_BEST.md`](../improve/WHICH_BEST.md), which also explains the tests. The presets themselves were not changed. With the same way of picking, the years before 2026 made about 1% a year on Bitcoin and
2% on gold, with largest drops of 7% to 9%. The older families on faster charts (the nine combinations among them) are left out: on the times they were not picked on, they lost money.

## Which accounts it trades on

- Every demo account.
- One real account: the one whose number the user types into `settings.txt` on their own PC, and only if it is a cent account (MT5 shows USC, EUC or GBC).
- No other real account, no contest account, no account that keeps only one position per market ("netting").

It never asks for a password, never starts MT5 and never logs in. It writes no account number into its log or its notes.

## What was tested, and how it came out

1. **The rules.** On the backtest's own 1-hour bars of 2026 the program finds the same signals: 504 of 504, with the same stop levels (`replay.py rules`). The 583 input values in the program equal those in the preset files (`build.py check`).
2. **All of 2026 through the whole program** (`replay.py run`, `replay.py compare`): the program ran with a stand-in for MT5 that played back Bitcoin second by second and gold tick by tick, with spread, commission, overnight cost and a
   delay of 0.2 seconds per order. All eleven strategies were on, both markets on one cent account. The program made 288 trades, the backtest 286, and **284 are the same**. Every trade is in
   [`../results/mt5_python/replay_2026.csv`](../results/mt5_python/replay_2026.csv).
   - The other six are gold trades. MT5 builds its bars from bid prices, the backtest from the middle of bid and ask, and a signal that hangs on a few cents can then come an hour earlier or later, or not at all.
   - Of the 284, 248 ended within 0.05R of the backtest and 270 within 0.1R (R is the amount a trade risks). Three differ by more than 0.5R, because a stop was hit in the one and missed by a few dollars in the other. The widest is a
     Bitcoin buy of 19 August that ended 10.3R better in the program: luck, not a merit of the program. Without that trade the program's trades ended a little below the backtest on average, by 0.018R on Bitcoin and 0.007R on gold.
   - It moved stops 9,699 times in the year, at most 1,058 times in a day.
3. **When something goes wrong** (`tests.py`, 26 tests on invented prices): no connection, unclear or refused orders, a closed market, a wide spread, a wrong account, Algo Trading switched off, too little money, a wrong contract value, a restart
   in the middle, a sleeping PC, a stop that somebody removed, the loss limit, slips in `settings.txt`, and more. In every test it must hold that no strategy has two open trades, no order goes out without a stop, and no account number is
   written. `breaks.py` breaks the program in 24 places, one at a time: the tests noticed all 24.
4. **With the real MetaTrader5 package (5.0.6231) and a real MT5 (build 6411)** under Wine on Linux: the installer, the four start files and the messages work. That MT5 had no account, so no price and no order ever went through it.

## What was not tested

- **A real connection to a broker.** How VT Markets' MT5 answers, how it names the markets on the cent account and what one lot of Bitcoin is there is not known here. `2_CHECK.bat` shows it, and the program refuses to trade when MT5's figures for one lot
  do not fit together.
- **Windows itself.** The files were run under Wine only.
- **The economic news.** The EA can pause around US news, and the preset of the 30-minute strategy switches that on. The program cannot. The backtest did not have it either.

## Where it differs from the EA

- A signal is traded within 120 seconds after the new bar began to trade, or not at all. The EA has no such limit in these presets.
- The stop follows the same rule, but it is moved again only after 30 seconds, or at once when the new place is at least 0.05R better. This keeps the number of messages to the broker down: in gold's 2026 at most 1,028 changes in a day instead of 2,299, for about 0.002R per trade.
- Its trades carry the preset's magic number plus 10,000,000. The EA and the program do not touch each other's trades, but with the same strategy on the same account every trade would be made twice.
- It has a loss limit: after a loss of 20% on its own trades it opens no new ones until the user deletes a file.
- The EA can be tested in MT5's Strategy Tester. A Python program cannot.

## Files

| File | What it is |
|---|---|
| `program/` | What is in the zip: the program `loma_mt5.py`, `settings.txt`, the installer, four start files and the guide. |
| `build.py` | Writes the strategies into the program from the preset files, checks them, packs the zip. |
| `fake_mt5.py` | The stand-in for MT5: the functions of the MetaTrader5 package, and a broker behind them. |
| `replay.py` | 2026 through the program, and the comparison with the backtest. It needs the price files of the backtest, which are not in the repository. |
| `tests.py`, `breaks.py` | The tests, and the check that they notice mistakes. They need only numpy and pandas. |

The installer takes Python 3.13.17 from nuget.org and two packages from pypi.org into its own folder. It checks the fingerprint of each file and installs nothing else on the PC.
