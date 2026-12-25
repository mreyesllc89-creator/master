# FlashGold Direction Filter: how it behaves on live MetaTrader 5 charts

Run on 2026-12-25 with the unchanged indicator (v1.2, MetaTrader port 1.22, commit `263a3fa` on branch
`claude/peaceful-ramanujan-3aqz4w`).

**Where it ran:** the real MetaTrader 5 (build 6416) on a Linux computer under Wine, offline, with real gold prices
from Dukascopy fed in. It did not run on a broker account or on a Windows PC. The rules are the same there, but two
things can differ: the signals a little (every broker has its own prices and server clock) and how *fast* it draws.

**Update: [version 1.23](../v1_23/README.md) solves problems 1 and 2 below.** It gives the same signals and zones, so what
this report says about them holds for 1.23 as well. "Current version" always means 1.22 here.

![What you see](01_what_you_see.png)

## What works

- **It loads and follows the price.** A signal, its level, the zones and the status box agree with each other.
- **The answer is right.** Signals and zones were calculated again from the raw prices, with separate code. All 2,284
  signals of both years (same hour, same side, same level to the cent) and all 42,524 closed 15-minute candles agree
  with MetaTrader.
- **Every timeframe gives the same live answer.** The 15-minute and the 4-hour chart agreed in all 456,421
  recorded minutes.
- **Closed candles do not change afterwards.** After loading the chart again all 23,188 closed 15-minute candles and
  1,516 closed 4-hour candles had the same zone. (The candle just before a signal is a special case, see below.)
- **It survives a restart.** MetaTrader was stopped hard, as in a crash, and started again. The indicator was back
  with its own settings and all its drawings.

## How to read it

| | 2024 (5 Feb – 31 Dec) | 2026 (5 Feb – 24 Dec) |
|---|---|---|
| New signals | 1,154, 4.9 a day | 1,130, 4.9 a day |
| Time in BUY ZONE / SELL ZONE / NO TRADE | 39 / 39 / 22 % | 37 / 41 / 23 % |
| Signals confirmed before the next one comes | 70 % | 70 % |
| Zone changes a day (15-minute chart, 4 prices a minute) | 199 | 216 |
| Zones that appear inside a 15-minute candle and are gone at its close | 50 % | 51 % |
| 4 hours after a signal the price was further in its direction | 49.5 % | 47.7 % |

- **A new signal is not yet a permission.** Signals come only at a full hour. The level is set beyond the close of
  the signal candle, so right after a BUY signal the box says "NOT CONFIRMED - do not buy". The price first has to rise
  above the band. 70 % of the signals get there before the next one comes, half of those within about 43 minutes.
- **With the default inputs the chart mostly allows trades against its own last signal.** After a BUY signal it usually
  shows SELL ZONE. In 2026 the zone was against the last signal 63 % of the time, on its side 14 % and NO TRADE 23 %
  (2024: 66, 12 and 22 %). With "Allow trading against the signal" off only the signal's side is allowed, and the box
  says NO TRADE 86 % of the time.
- **The candle just before a signal looks different in the history than it did live.** When it closes it is judged again
  with the new level. In 2026 its colour changed that way in 1,034 of 1,130 cases, for example from BUY ZONE to SELL
  ZONE. All other closed candles kept exactly what was shown live (0 differences in 19,860). So do not judge the
  indicator by scrolling back.
- **The signal alone does not predict the direction.** One, four and 23 hours later the price was further in the
  signal's direction in 47 to 51 % of the cases, like a coin flip.
- **The zones do not predict it either.** 15 minutes to 23 hours after a closed candle in a BUY or SELL ZONE the price was
  further in the direction of the zone in 49 to 53 % of the cases.
- **The zone of the open candle is provisional.** With the default setting it is judged at every price. With every
  real price of 14 to 23 December the zone changed about 1,300 times a day, and half of the BUY and SELL ZONE spells
  lasted a second or less.
- **It is worst right after a signal.** With the default numbers the edge of the band lies only half a spread
  (0.125 USD) from the close of the signal candle, so the price starts exactly on the edge. In the first five minutes
  the zone changes about five times a minute, later less than once a minute.

![Two minutes after a signal](02_two_minutes_after_a_signal.png)

**The input "Check price on" = Candle close ends the flicker.** On the 15-minute chart the zone then changes 21
instead of 216 times a day, only when a new candle starts. All closed candles keep exactly the same zones. The price
for that: the answer can be up to one candle old, and the first candle after a BUY signal says SELL ZONE.

## Problems

### 1. After changing the timeframe an old status box can stay on the chart

![Two boxes](03_two_boxes.png)

Every click on another timeframe starts the indicator anew, and the old one has to take its drawings away. The drawing
takes 5 to 7 seconds here. If the next click comes earlier, old drawings stay for good.

| Time between two clicks | Current version | Lighter copy |
|---|---|---|
| 1.5 seconds | old drawings stay, in all 4 runs (74 clicks) | clean (70 clicks) |
| 6 seconds, real mouse, prices coming in | old drawings stay, in both runs (20 clicks) | clean (10 clicks) |
| 8 to 10 seconds | clean (26 clicks) | clean (11 clicks) |

- **The old box is stuck.** The picture was taken 40 seconds after the last of ten quick clicks. The old box still says
  "buys allowed", the real one says "do not buy".
- **It adds up.** After those ten clicks 8,869 drawn objects were on the chart instead of 1,322, among them seven status
  boxes, six of them stuck. After 27 quick clicks it was 29,650, and every click took longer.
- **Removing the indicator does not help.** 7,547 objects and the six old boxes were still there.
- **Restarting MetaTrader does not help either.** The old boxes came back together with the chart. A restart can even add
  one: two charts with 3 and 2 boxes had 4 and 3 after it.
- After the calmer mouse clicks signal texts and arrows were doubled, the zone colours were mixed (brown), and a second
  box was visible at times.

**What to do:** use [version 1.23](../v1_23/README.md). On every chart that has the indicator it also removes what is
stuck already. If you have removed the indicator from a chart and old boxes stayed there, add it once more.

If you stay with 1.22: wait about ten seconds before the next click, or leave the indicator's chart on one timeframe. The
answer is the same on all of them. If a second box, doubled texts or brown areas appear, close that chart, open a new one
and add the indicator again. (Every new chart in these tests started clean.)

### 2. The drawing is slow and can make the chart late

MetaTrader itself wrote `indicator is too slow, 4478 ms. rewrite the indicator, please` into its Experts tab. That
message came twelve times in these tests, six times while the prices came in at their real speed. Replaying the busiest
minute of 21 December (around 03:00) at real speed:

| | Current version, 1 chart | Current version, 3 charts | Lighter copy, 3 charts |
|---|---|---|---|
| New signal of 03:00 appears after | 2 to 9 seconds (from photos) | 10, 13 and 17 seconds | 0.04 seconds |
| Status box more than 5 seconds behind | not measured | 67 % of the time | never |
| Worst delay of the candles | 35 seconds | 53 seconds | 0.01 seconds |

Until the new signal appeared, the box still showed the old answer:

![The same moment in both versions](04_same_moment.png)

**Cause of both problems:** the indicator asks the chart about its own drawings one by one and waits for every answer,
about 1.5 thousandths of a second each. That is 27 questions for an ordinary price, about 2,150 when the zone changes and
about 3,470 for the first drawing. The calculation itself is fast (0.2 thousandths of a second per price). The lighter
copy only sends what has changed.

**On your computer** it may be faster than here. To check: open the Toolbox (Ctrl+T), tab "Experts", and look for
"indicator is too slow".

### 3. The chart can stand still completely (only seen with test scripts)

In four test runs the chart froze and the indicator did not appear again until the chart was closed. In all four a test
script was questioning the same chart many times a second. With plain mouse clicks this did not happen (27 clicks): the
chart went black for a few seconds, twice for about ten, but it always came back.

The cause is known now. When two programs question the same chart at the same moment, MetaTrader can stop answering for
that chart for good (seen under Linux, not checked on Windows). In normal use that could be the indicator together with an
expert advisor or a trade panel. This version asks 27 questions for every price, so it is easily hit: in a stress test,
with a script that asked without a pause, the chart froze in 3 of 3 tries within 8 seconds. Version 1.23 asks about 14
questions a minute, 26 in a busy market, and passed the same test in 6 tries of 45 seconds. If a chart stands still, close
it, open a new one and add the indicator again.

### 4. Smaller points

- No alerts: the indicator has no sound, message or push notification for a new signal or a zone change.
- A 4-hour chart marks only the last signal inside each 4-hour candle: 851 of the 1,130 signals of 2026. The live
  answer is still right, but the texts of the signals lie on top of each other. A 15-minute or 1-hour chart shows all.
- The signals depend on the broker's server clock, because the 2-hour and 4-hour candles start at other times. By a
  separate calculation a clock that is one hour different changes 15 to 18 % of the signals.
- The indicator assumes a spread of 0.25 USD. In this price data the median was 0.63 USD in 2026.
- Opened while no prices come in (weekend), it took 8 to 18 seconds until the drawing appeared.

## The lighter copy

**This was the experiment. The finished version is [1.23](../v1_23/README.md).**

`tools/make_fast.py` turns the indicator's source into a test version that sends the chart only what has changed. It was
made to prove the cause.

In MetaTrader it was compared with the current version in four set-ups (15-minute and 4-hour default display, "against
the signal" off, permission for 120 minutes, permission for 2 candles judged at the candle close), after loading and
after new prices: 1,883,007 values and all drawn objects were identical, not one difference. A separate reviewer also ran
both sources against each other in a simulation: 649 random set-ups, 1,161,865 comparisons, no difference.

The reviewer found these gaps in it. All of them are closed in version 1.23:

- Drawings that are deleted by hand do not come back. In the current version they do.
- When the chart does not answer, it must wait longer before it asks again, and it must not delete its drawings.
- A second click within half a second could leave an old drawing behind too (simulated, not seen in MetaTrader).
- After a new signal the newest arrow can lie over the text of the status box (seen in MetaTrader).
- Window size and background colour have to be checked again regularly, not only when MetaTrader reports a change.

## Files

- `results/`: the raw output of all measurements. `results/photos/` has every photo of the four runs with the real mouse.
- `tools/`: the scripts. None of them trades.
  - `FGF_Watch.mq5` records the live answers in the Strategy Tester.
  - `TrueSpeed.mq5` replays real prices at true speed, `SpeedTest.mq5` measures the time per price.
  - `mouse_clicks.sh` with `Feeder.mq5` clicks through the timeframes with the real mouse. `SwitchTest.mq5` (no prices) and
    `SwitchLive.mq5`/`SwitchLive2.mq5` (with prices) do it by script. `Leftovers.mq5` counts what stays behind.
  - `SettingsTest.mq5` tries the other inputs, `AfterRestart.mq5` checks the chart after a restart.
  - `make_fast.py` makes the lighter copy, `CompareFast.mq5` compares it with the original, `fix_copy.py` was the first
    repaired draft on the way to version 1.23.
  - The other Python scripts evaluate the recordings and make the pictures.
