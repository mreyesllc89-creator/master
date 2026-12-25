# FlashGold Direction Filter 1.23 for MetaTrader 5

Version 1.23 gives the same signals, zones and levels as 1.22, the same values for expert advisors, and has the same
inputs. Only the drawing is new: it is much faster, and no old status boxes stay behind when you change the timeframe.

## Install

1. In MetaTrader open **File → Open Data Folder**, then **MQL5 → Indicators**. Find your old
   `FlashGold_Direction_Filter_v1_2` files there. They may be in a subfolder.
2. Close MetaTrader.
3. Copy `FlashGold_Direction_Filter_v1_2.mq5` and `FlashGold_Direction_Filter_v1_2.ex5` over the old ones. The names stay
   `v1_2` on purpose, so that your charts find the new version. If the browser has saved a file as `... (1)`, take the
   ` (1)` out of its name first. Windows must ask whether to replace the files.
4. Start MetaTrader. Your charts come up with the new version and your own settings. Old boxes that were stuck are gone
   after about ten seconds.
5. To check, press **Ctrl+I** on the chart: the list must say `FlashGold Direction Filter v1.23`.

If something is different:

- **The list still says v1.2.** This chart uses another copy of the file. Search the Indicators folder for the same name
  and replace it there, too.
- **The indicator is missing from the list.** Open the `.mq5` file in MetaEditor (F4), press F7, and add the indicator to
  the chart again.
- **An old box stays on a chart that no longer has the indicator.** Add the indicator to that chart once: it cleans up.
  Then you can remove it again.

## What is better

| | 1.22 | 1.23 |
|---|---|---|
| New signal appears (busiest minute of 21 December, 3 charts) | after 10, 13 and 17 seconds | after 0.4 seconds at most |
| Status box in that minute | more than 5 seconds late for two thirds of the time | never more than 0.13 seconds late |
| Candles in that minute | up to 53 seconds late | up to 0.08 seconds late |
| Quick clicks on other timeframes | old boxes, texts and colors stay on the chart | clean after 1.3 seconds at most |
| Restart of MetaTrader | brings the old boxes back, and can add one | one box, the right one |

![The chart after 14 quick clicks with 1.23](tests/after_14_quick_clicks.png)

The times are from the test computer. On your computer 1.22 may be faster than here, so the gain can be smaller.

## How it was checked

Real MetaTrader 5 (build 6416) under Linux, offline, with real gold prices. Not on a broker account and not on Windows.

- **Same answers as 1.22.** Six different sets of inputs, after loading and after new prices: 2,604,402 values, no
  difference. All 14,304 drawings were the same, too. The Strategy Tester run of 2026 with "Allow trading against the
  signal" off came out the same, line by line. At the end the delivered file itself was compared again: 2,671,956 values
  of 2026 and 20,000 prices one by one, no difference.
- **Own settings survive the update.** Charts with changed inputs and up to 4 stacked boxes: after the file was replaced
  each had the same inputs and one box.
- **181 quick clicks by script** (0.01 to 1.5 seconds apart) and 14 with the real mouse: always clean.
- **49 checks** in MetaTrader, those after the quick clicks included: deleted drawings, new window size, new
  background, chart templates, two copies on one chart, 1.22 and 1.23 on one chart, removing the indicator.
- **A simulation** with random inputs, clicks, restarts and charts that stop answering: no wrong picture that stays,
  except in 2 of 1,034 deliberately wild sequences (see "Rare leftovers").

## Good to know

- **A chart can freeze altogether.** This can happen when two programs read from the same chart at the same moment, for
  example the indicator and an expert advisor or a trade panel. It was seen in MetaTrader under Linux and is not checked
  on Windows. In a stress test, with a script that read from the chart without a pause, 1.22 froze the chart in 3 of 3
  tries within 8 seconds, 1.23 in none of 6 tries of 45 seconds. 1.23 reads from the chart about 14 times a minute (up
  to 30 times in a busy market or while you scroll, 40 times in the first 20 seconds after loading), 1.22 27 times for
  every single price. (Only if the indicator's timer stops and no prices come in does 1.23 read three times for every
  movement of the chart; this was seen in the simulation only.) A freeze is not impossible with 1.23, though. If a chart
  stands still, close it, open a new one and add the indicator again with your settings. A chart template (right-click,
  Templates, Save Template) brings them back with one click. While a chart does not answer, MetaTrader may write
  "indicator is too slow" in the Experts tab.
- **Expert advisors** (robots) that load the indicator by its plain file name need no change. But MetaTrader looks for the
  file beside the robot first, then directly in `MQL5\Indicators`, and not in subfolders. Replace the copy there, too.
  Otherwise the robot goes on with the old version. One example is the robot `XAUUSD_M1_LiquidityZeroCross_Bearish_FGF` of
  pull request 21, which comes with version 1.20 under the same name. With the default inputs 1.20 and 1.23 gave the same
  values (all of 2026 on M5 to H4, the last 100,000 candles on M1 and M3, and 2,465 prices one by one). In the Strategy
  Tester the robot made the same decisions and trades with both (2 February to 11 May and 5 to 26 October 2026: 2,363
  lines in its log, 8 trades, no difference). They can differ in two cases:
  - You switch on `FGF_PassInputs` in the robot and set the parent timeframe above the filter timeframe. 1.20 then goes by
    the parent candle that is still forming, 1.22 and 1.23 only by closed ones. With H4 the level was different in 29 of
    184 hours, with D1 in 102. The original script advises to keep both timeframes equal, as they are by default.
  - 1.20 misses the last price before a full hour. It then keeps the zone directions from before, and its signal for that
    hour can be wrong. 1.23 always takes the finished candle. This follows from the code; it did not occur in these tests.
- **After a lost connection** the indicator is right again with the first new price, once MetaTrader has filled in the
  missing minutes: the same signal, zones and level as without the interruption. It was so in all 619 tries, with 2 minutes
  to 3 hours missing around a full hour. Until then it can only use the prices it has, and in about 3 of 10 tries the
  answer was a different one. 1.22 does the same.
- **If something else deletes the drawings** they come back by themselves: all of them within 10 seconds, a single one
  within about two and a half minutes.
- **A new window size** is followed within about a second, or within 5 seconds while prices move fast (10 seconds if the
  box stands in the middle or at the bottom). A new background color can take up to 25 seconds.
- **Rare leftovers.** If something else deletes the drawings in the very second they are being made, and MetaTrader is
  closed or the chart stands still right then, a few old drawings can stay or a few new ones can be missing. This was
  seen in the simulation only. A new chart is clean.
- **Not changed, the same as in 1.22.** Three points in rarely used settings may not be what you expect. None of them
  concerns the default settings.
  - A parent or zone timeframe set to "current" means the timeframe of the chart, not the filter timeframe. The signals
    then depend on the chart you look at.
  - With a no-trade band of 0 and another "Spread pts" than 25, a price exactly on the level can count as above or below
    it (rounding).
  - With "Permission lasts" set to Minutes, the box can keep showing a permission after its time while the market is
    closed.
- Everything else in [the report about 1.22](../live_check/README.md) still holds: what the signals and zones mean, how
  often they change, and that there are no alerts.

## Files

- `tests/results/`: the raw output of the tests.
- `tests/tools/`: the test scripts for MetaTrader. None of them trades.
- `tests/simulation/`: 1.22 and 1.23 side by side in a simulated terminal. `more/` holds the programs of the independent
  reviewers.
