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
| Bitcoin 30min | `btc_wf/Loma_WF_BTC_M30_xlzc_stoch_01_Buy_AllDay_NoFilter.set` | yes | +$293 (no blind test, see below) | 7 of 7 |
| Gold 1 | `best10_h1/gold/Loma_Gold_H1_Best1_Both_AllDay_D1.set` | yes | +$460 | 6 of 6 |
| Gold 2 | `best10_h1/gold/Loma_Gold_H1_Best2_Both_AllDay_H4.set` | **no** | **-$181** | 1 of 6 |
| Gold 3 | `best10_h1/gold/Loma_Gold_H1_Best3_Both_AllDay_H4.set` | yes | +$174 | 1 of 6 |
| Gold 4 | `best10_h1/gold/Loma_Gold_H1_Best4_Both_AllDay_NoFilter.set` | yes | +$106 | 3 of 6 |
| Gold 5 | `best10_h1/gold/Loma_Gold_H1_Best5_Both_AllDay_D1.set` | yes | +$426 | 6 of 6 |

These figures come from the backtest of [`../improve/WHICH_BEST.md`](../improve/WHICH_BEST.md), which also explains the tests; nearly all of the tests look at 2026 itself. The presets were not changed. The one for Bitcoin 30min was picked on 2024 to
13 November 2026, so its profit and its tests are no blind test.

**What to expect.** The program runs ten strategies on one account, not one:

- *In 2026* the ten 1-hour presets together (with Gold 2, which is off here, and without Bitcoin 30min) made +34.9% at 0.5% risk per trade, with a largest drop of 13.2% on the way.
- *In earlier years* ten strategies picked the same way before each year made between -7% and +69% a year (2020 to 2025), and about 6% a year without the best year, 2020. The largest drop was 27% (June 2021 to February 2022). It was made good
  only in April 2024.
- *2026 rests on little.* Most of the Bitcoin profit came from trades opened on weekends, and nearly all of the gold profit from one night, 19 January. The test assumed for Bitcoin a spread of 20 USD, no commission and 20% a year overnight;
  VT's own figures are not known here. Above a spread of 30 USD the Bitcoin strategies do not trade.

The older families on faster charts (the nine combinations among them) are left out: on the times they were not picked on, they lost money.

## Which accounts it trades on

- Every demo account.
- One real account: the one whose number the user types into `settings.txt` on their own PC, and only if it is a cent account (MT5 shows USC, EUC or GBC).
- No other real account, no contest account, no account that keeps only one position per market ("netting").

It never asks for a password, never starts MT5 and never logs in. It writes no account number into its log or its notes.

## What was tested, and how it came out

1. **The rules.** On the backtest's own 1-hour bars of 2026 the program finds the same signals: 504 of 504, with the same stop levels (`replay.py rules`). The 583 input values in the program equal those in the preset files (`build.py check`).
   A reviewer copied the EA's code line by line into a second program: 4,941 signals since 2019 came out the same, and so did 13,093 on random prices.
2. **All of 2026 through the whole program** (`replay.py run`, `replay.py compare`): the program ran with a stand-in for MT5 that played back Bitcoin second by second and gold tick by tick, with spread, commission, overnight cost and a
   delay of 0.2 seconds per order. All eleven strategies were on, both markets on one cent account. The program made 288 trades, the backtest 286, and **284 are the same**. Every trade is in
   [`../results/mt5_python/replay_2026.csv`](../results/mt5_python/replay_2026.csv).
   - The other six are gold trades. MT5 builds its bars from bid prices, the backtest from the middle of bid and ask, and a signal that hangs on a few cents can then come an hour earlier or later, or not at all. With them gold made 18.0R in
     the program and 20.4R in the backtest (R is the amount a trade risks), Gold 5 alone 6.6R instead of 8.6R.
   - Of the 284, 244 ended within 0.05R of the backtest and 265 within 0.1R. Five differ by more than 0.5R, and there luck decided. Three times the program's stop was a little further away than the backtest's (it is not moved at every
     tick, see below), a dip missed it, and the price ran on: Bitcoin 5 of 19 August made 9.2R instead of 0.7R (the dip ended 7 USD above the stop), Bitcoin 2 and Bitcoin 5 of 20 September 4.6R instead of 2.7R. Twice the price reached the
     line from which the stop follows it in the backtest and just missed it in the program: Bitcoin 3 of 25 September lost 1.2R instead of 0.1R, and Bitcoin 30min of 27 November made 2.0R instead of 0.5R.
   - Without these five the same trades ended on average a little below the backtest, by 0.02R on Bitcoin and 0.01R on gold. All trades together made 80.8R in the program and 73.8R in the backtest. Without the five it is 61.5R and 67.3R, so
     do not expect the program to do better than the backtest.
   - The Bitcoin profit came from weekends here as well: 53 trades opened on a Saturday or Sunday made 48.0R, the other 125 made 14.8R. One was still open.
   - It moved stops 9,673 times in the year.
   - To save time the replay lets the program look only at moments when it could do something. In twelve periods of the year the same days were also played with a look every half second (`replay.py same`): every request to the broker was the same, at the same moment.
3. **When something goes wrong** (`tests.py`, 40 tests on invented prices): no connection, unclear or refused orders, a closed market (also with a price that stands still), a wide spread, a wrong account, Algo Trading switched off, too little money, a wrong contract value, a restart
   in the middle, a sleeping PC, a stop that somebody removed, prices and history that are still loading, the loss limit with money paid in and out, damaged notes, slips in `settings.txt`, and more. In every test it must hold that no strategy
   has two open trades, no order goes out without a stop, one trade gets no two requests within four seconds, MT5 is never started, and no account number is written. `breaks.py` breaks the program in 110 places, one at a time: the tests
   noticed every one. `random_faults.py` lets random faults happen at random moments (48 runs with 3,482 faults, 2,429 trades and 36,729 changes of a stop): no rule was broken.
4. **With the real MetaTrader5 package (5.0.6231) and a real MT5 (build 6411)** under Wine on Linux: the installer, the four start files and the messages work. The program notices whether MT5 is open, closed or not ready, and it never opened MT5 by itself, also not when MT5
   was closed while it ran. That MT5 had no account and gave no answers, so no price and no order ever went through it. Wine lacks `certutil`, the tool of Windows that checks the fingerprints; a stand-in took its place.
5. **Reviews by other Claude agents**, who did not know each other's results. Five reviews of the first version made 69 remarks, none of them about a wrong trading rule. The most serious one: a short loss of the
   connection could end the program and leave open trades alone. Four reviews of the finished version followed, and a further agent checked each of their 29 remarks: 24 were real, 8 of medium weight and 16 small. Two
   last reviews looked only at what had changed since then: 14 remarks, all real, 5 medium and 9 small. None of these was about a wrong trading rule either. All are repaired, with a test for each one that can be tested.
   After the last repair the tests, the replay of 2026 and the random faults were all run again on the program that is in the zip; no new review followed.

## What was not tested

- **A real connection to a broker.** How VT Markets' MT5 answers, how it names the markets on the cent account and what one lot of Bitcoin is there is not known here. `2_CHECK.bat` shows it, and the program refuses to trade when MT5's figures for one lot
  do not fit together.
- **Windows itself.** The files were run under Wine only.
- **The economic news.** The EA can pause around US news, and the preset of the 30-minute strategy switches that on. The program cannot. The backtest did not have it either.

## Where it differs from the EA

**When it trades**

- A signal is traded within 120 seconds after the new bar began to trade, or not at all. The EA has no such limit in these presets.
- For 20 seconds after a new connection (start, lost connection, sleep of the PC) it decides nothing new, because MT5 may still be loading prices and trades. A single market that was away and comes back gets the same 20 seconds.
- When MT5 shows nothing of one market, it says so and goes on with the other one until the market is back.
- It waits until MT5 has enough history: 1,000 bars, and three times the length of the daily or 4-hour average. The EA starts with a few dozen bars.
- When the broker says that the market is still closed, it tries again for up to 120 seconds, each time after the price has moved; the EA gives up. When the market only allows closing, it drops the signal; the EA waits. After an unclear answer it never sends a second
  order; the EA tries up to three times.
- An error in one trade, one market or one signal is written into the window (the same one at most once an hour), and only that piece rests for 5 seconds, longer when it comes again. Everything else goes on.
- After a loss of 20% on its own trades, counted from their best point, it opens no new ones until the user deletes a file. Money paid in or out does not matter for this. Every account is counted apart. In a new folder the limit begins to count when MT5 shows the whole history of the account, after two hours at the latest.

**What it does with open trades**

- The stop follows the same rule, but it is moved again only after 30 seconds, or after 5 seconds when the new place is at least 0.05R better. This keeps the number of messages to the broker down: in 2026 all eleven
  strategies together moved stops at most 1,058 times in a day. Without this pause it was up to 2,299 for gold alone.
- It looks at the prices twice a second, and after each change it leaves that stop alone for 5 seconds. In a very fast market a stop can end up further away than the EA's: on 7 and 8 November 2026 this rest
  cost five Bitcoin trades 0.2R to 0.3R each.
- A stop that somebody takes away comes back to the best place that it has had. If the price is already past it, the trade is closed. The EA leaves such a trade without a stop until it is 1R in profit.
- If there are no prices from 21:00 to midnight, the 30-minute strategy closes at the first price after the break. The EA waits for the next 21:00.

**The rest**

- Bitcoin 30min risks 0.5% per trade like the others. Its preset file says 0.1%, because it belongs to a set of ten files that run together.
- Its trades carry the preset's magic number plus 10,000,000. The EA and the program do not touch each other's trades, but with the same strategy on the same account every trade would be made twice.
- The EA can be tested in MT5's Strategy Tester. A Python program cannot.

## Files

| File | What it is |
|---|---|
| `program/` | What is in the zip: the program `loma_mt5.py`, `settings.txt`, the installer, four start files and the guide. |
| `build.py` | Writes the strategies into the program from the preset files, checks them, packs the zip. |
| `fake_mt5.py` | The stand-in for MT5: the functions of the MetaTrader5 package, and a broker behind them. |
| `replay.py` | 2026 through the program, and the comparison with the backtest. It needs the price files of the backtest, which are not in the repository. |
| `tests.py`, `breaks.py`, `random_faults.py` | The tests, the check that they notice mistakes, and the test with random faults. They need numpy, pandas and numba. |

The installer takes Python 3.13.17 from nuget.org and two packages from pypi.org into its own folder. It checks the fingerprint of each file and installs nothing else on the PC.
