# FlashGold Direction Filter 1.23 for MetaTrader 5

Version 1.23 gives the same signals, zones, levels and buffers as 1.22 and has the same inputs. Only the drawing is new:
it is much faster, and no old status boxes stay behind when you change the timeframe.

## Install

1. In MetaTrader open **File → Open Data Folder**, then **MQL5 → Indicators**. Find your old
   `FlashGold_Direction_Filter_v1_2` files there. They may be in a subfolder.
2. Close MetaTrader.
3. Copy `FlashGold_Direction_Filter_v1_2.mq5` and `FlashGold_Direction_Filter_v1_2.ex5` over the old ones: same folder,
   same names.
4. Start MetaTrader. Your charts come up with the new version and your own settings. Old boxes that were stuck are gone
   after about ten seconds.
5. To check, press **Ctrl+I** on the chart: the list must say `FlashGold Direction Filter v1.23`.

If MetaTrader does not accept the `.ex5` file, open the `.mq5` file in MetaEditor (F4) and press F7.

## What is better

| | 1.22 | 1.23 |
|---|---|---|
| New signal appears (busiest minute of 21 December, 3 charts) | after 10, 13 and 17 seconds | after 0.3 seconds |
| Status box in that minute | more than 5 seconds late for two thirds of the time | never more than 0.12 seconds late |
| Candles in that minute | up to 53 seconds late | up to 0.08 seconds late |
| Quick clicks on other timeframes | old boxes, texts and colors stay on the chart | clean after 1.2 seconds at most |
| Restart of MetaTrader | brings the old boxes back, and can add one | one box, the right one |

![The chart after 14 quick clicks with 1.23](tests/after_14_quick_clicks.png)

The times are from the test computer. On your computer 1.22 may be faster than here, so the gain can be smaller.

## How it was checked

Real MetaTrader 5 (build 6416) under Linux, offline, with real gold prices. Not on a broker account and not on Windows.

- **Same answers as 1.22.** Six different sets of inputs, after loading and after new prices: 2,604,402 values, no
  difference. All 14,304 drawings were the same, too. The Strategy Tester gave the same 2026 result, line by line.
- **Own settings survive the update.** Two charts with changed inputs and 3 and 4 stacked boxes: after the file was
  replaced both had the same inputs and one box.
- **181 quick clicks by script** (0.01 to 1.5 seconds apart) and 14 with the real mouse: always clean.
- **49 checks** in MetaTrader: deleted drawings, new window size, new background, chart templates, two copies on one
  chart, 1.22 and 1.23 on one chart, removing the indicator.
- **A simulation** with random inputs, clicks, restarts and charts that stop answering: no wrong picture that stays,
  except in 2 of 1,055 deliberately wild sequences (see "Rare leftovers").

## Good to know

- **A chart can stop answering altogether.** This is a weakness of MetaTrader: it can happen when two programs question
  the same chart at the same moment, for example the indicator and an expert advisor or a trade panel. With 1.22 a test
  script froze the chart in 3 of 3 tries, within 3 to 8 seconds. With 1.23 it did not happen in 6 tries of 45 seconds,
  because 1.23 asks about 14 questions a minute (up to 26 in a busy market) instead of 27 for every single price. It is
  not impossible, though. If a chart stands still, close it and open a new one.
- **If something else deletes the drawings** they come back by themselves: all of them within 10 seconds, a single one
  within about two and a half minutes.
- **A new window size** is followed at once, or within about 5 seconds while prices move fast. A new background color can
  take up to 25 seconds.
- **Rare leftovers.** If something else deletes the drawings in the very second they are being made, and MetaTrader is
  closed or the chart stands still right then, a few old drawings can stay or a few new ones can be missing. This was
  seen in the simulation only. A new chart is clean.
- Everything else in [the report about 1.22](../live_check/README.md) still holds: what the signals and zones mean, how
  often they change, and that there are no alerts.

## Files

- `tests/results/`: the raw output of all tests.
- `tests/tools/`: the test scripts for MetaTrader. None of them trades.
- `tests/simulation/`: 1.22 and 1.23 side by side in a simulated terminal.
