# FlashGold Direction Filter for MetaTrader 5

The MetaTrader version of [`FlashGold_Direction_Filter_v1_2.pine`](../FlashGold_Direction_Filter_v1_2.pine). It shows on
the chart whether a buy or a sell is allowed right now. It never trades and gives no alerts. It needs MetaTrader 5 on a
computer. The phone app cannot load indicators like this one.

| File | What it is |
|---|---|
| `FlashGold_Direction_Filter_v1_2.ex5` | the indicator, ready to use |
| `FlashGold_Direction_Filter_v1_2.mq5` | its source code, for changes or if MetaTrader does not accept the `.ex5` |

"v1_2" in the name is the version of the rules. The MetaTrader files have their own number, now **1.23**: the same signals,
zones, settings and outputs as 1.22, but it draws much faster and cleans up old status boxes.

## Install

1. Download both files: click the file name on this page, then the download button (an arrow pointing down, "Download raw
   file") at the top right of the file. Do not save the link with a right click, that gives you a web page.
2. In MetaTrader open **File → Open Data Folder**, then **MQL5 → Indicators**. If you already use the filter, find the
   folder with your old `FlashGold_Direction_Filter_v1_2` files. It may be a subfolder.
3. Close MetaTrader. Robots stop while it is closed, so wait until no open trade needs one. If you use the robot from pull
   request 21, read "For robots" below first.
4. Copy both files into that folder, over the old ones if there are any. If the browser saved a file as `... (1)`, take the
   ` (1)` out of its name first.
5. Start MetaTrader. Charts that had the filter keep your settings, and old boxes that were stuck are gone after about ten
   seconds. For a new chart, drag `FlashGold_Direction_Filter_v1_2` from the Navigator (Ctrl+N, under Indicators) onto it.
6. To check, press **Ctrl+I** on the chart: the list must say `FlashGold Direction Filter v1.23`.

If something is different:

- **The list shows an older version:** the chart uses another copy of the file. Look for the same file name in the other
  folders under Indicators and replace it there, too.
- **The filter is missing in the Navigator, or nothing appears on the chart:** press F4, open the `.mq5` in MetaEditor and
  press F7. The last line at the bottom must say 0 errors. Then drag the filter onto the chart again.
- **An old box stays on a chart that no longer has the filter:** put the filter on that chart once, it cleans up. Then you
  can remove it again.

To change a setting, press Ctrl+I, select the filter, click Properties and open the Inputs tab.

## What you see

![The filter on a 15-minute gold chart](what_you_see.png)

1. **Arrow and thick line:** a new signal. It can only come when a 1-hour candle closes. The line is its price level.
2. **Dashed lines:** the edges around that level. Between them there is no trade.
3. **Background:** the zone at the close of each candle. Green = BUY ZONE, red = SELL ZONE, grey = NO TRADE.
4. **Status box:** the answer right now, the last signal, and the exact prices where the answer changes.
5. **Zone names:** where each zone starts, next to the price scale.

## How to read it

- **The top line of the box counts.** BUY ZONE = only buys are allowed, SELL ZONE = only sells, NO TRADE = neither.
- **A new signal is not yet a permission.** After a BUY signal buys are allowed only while the price is above the upper
  dashed line. Until then, and whenever the price falls back, the box says "NOT CONFIRMED - do not buy". After a SELL
  signal the price has to be below the lower dashed line.
- **With the default settings the filter mostly allows trades against its own last signal.** After a BUY signal it usually
  shows SELL ZONE. In 2026 the zone was against the last signal 63 % of the time and on its side 14 %. To allow only the
  side of the signal, turn "Allow trading against the signal" off. The box then says NO TRADE most of the time (86 %).
- **The answer changes quickly**, on gold about 1,300 times a day, most often in the first minutes after a signal. Half of
  the BUY and SELL ZONEs last a second or less. With "Check price on" = Candle close it changes only when a new candle
  starts on your chart. Then the answer can be up to one candle old, and the first candle after a BUY signal still says
  SELL ZONE.
- **Do not judge the filter by scrolling back.** The background shows only the end of each candle, and the last candle
  before a new signal is coloured again afterwards. In nine of ten cases it was different while it was live.
- **It is a filter, not a forecast.** One, four and 23 hours after a signal the gold price was further in the signal's
  direction in 47 to 51 % of the cases (2024 and 2026), like a coin flip.

## Different from TradingView

- The signals come from your broker's prices and candles, so they can differ a little from TradingView and from another
  broker. A server clock that is one hour different changes 15 to 18 % of the gold signals.
- Do not choose "current" for the parent timeframe or a zone timeframe. Here it means the timeframe of the chart, in
  TradingView it means the filter timeframe. The default settings are not affected.
- Keep the parent timeframe equal to the filter timeframe, as the TradingView script advises, too. With a larger parent,
  TradingView reads the parent candle that is still open, and this version reads only closed ones.

## For robots

A robot reads the filter with `iCustom` and `CopyBuffer`:

| Buffer | Value |
|---|---|
| 0 | 1 = a signal is in force. This is not yet a permission, see buffers 1 and 2 |
| 1, 2 | 1 = buy allowed now, 1 = sell allowed now, otherwise 0 |
| 3 | level of the last signal, `EMPTY_VALUE` before the first one |
| 4 | new signal: 1 buy, -1 sell |
| 5 | 1 = the permission ended here (only with "Permission lasts" = Minutes or Candles) |
| 6 | zone: 1 buy, -1 sell, 0 no trade, 2 filter switched off |
| 7 | 1 = confirmed: the price is now beyond the dashed line on the signal's side |
| 8 | direction score, 0 to 1 (0.5 = coin flip). `EMPTY_VALUE` unless "Show the direction score" is on |

- **Test for exactly 1, not for "not 0".** While other timeframes are still loading, all buffers hold `EMPTY_VALUE`, and
  that is a very large number.
- **Read buffers 4 and 5 from the last closed candle (shift 1).** With the default settings a new signal never stands on
  the open candle of a chart up to 1 hour.

### The robot from pull request 21

`XAUUSD_M1_LiquidityZeroCross_Bearish_FGF` loads the filter by its file name and brings its own version, 1.20. Use 1.23
instead: put both files **directly into the `Indicators` folder**, over the robot's files. The robot does not find them in
a subfolder. If 1.20 stays there, or lies in the robot's own folder, the robot keeps using it without telling you.

- In MetaTrader's Strategy Tester the robot made the same decisions and trades with both versions (parts of 2026, 8
  trades). It uses the filter's default settings.
- 1.23 is the safer choice. If MetaTrader skips the last price before a full hour, 1.20 can keep a wrong level until the
  next signal. This was seen only in a simulation that skips prices on purpose, not in MetaTrader itself.
- If you turn on `FGF_PassInputs` and choose a parent timeframe above the filter timeframe, the two often give different
  answers. 1.20 reads the parent candle that is still open, 1.23 only closed ones.

## How it was checked

- **In MetaTrader 5** (build 6416, on Linux, with real gold prices, offline): 2,604,402 values and 14,304 drawings were the
  same as with 1.22, and so was the Strategy Tester result for 2026, line by line. After 195 quick timeframe clicks there
  was always one status box, the right one. In a busy minute with three charts open a new signal appeared after 0.4
  seconds at most, with 1.22 after 10 to 17 seconds.
  [All results](https://github.com/mreyesllc89-creator/master/blob/3407262e7bc10a7abc09cf77f861e6982b70389a/MT5/v1_23/README.md)
- **In a separate simulator** with gold prices from 2004 to 2026: over a billion values and 185,000 pictures, 540 runs with
  many different inputs, no difference between 1.22 and 1.23.
- **Against the TradingView script**, on the same gold candles (2023 to 2026, charts from 5 minutes to 4 hours, 22
  different settings), the script in an offline Pine engine and this filter in the simulator: the same nine values on
  27,000 closed candles with more than 6,100 signals. The beginning of each chart was left out (300 candles, for two
  settings 620 and 1,900). There the values can differ, because the calculation needs a start.
- **Not checked:** a broker account, MetaTrader on Windows, a real lost connection (only simulated ones), and
  TradingView itself.

## Good to know

- **A chart can freeze altogether.** This can happen when two programs question the same chart at the same moment. It was
  seen in MetaTrader on Linux and not checked on Windows. In a stress test 1.22 froze the chart in 3 of 3 tries and 1.23 in
  none of 6, but it is not impossible. If a chart stands still, close it, open a new one and add the filter again. Do not
  keep a copy of 1.22 in use: in 2 of 5 test runs with 1.22 next to 1.23 a chart froze.
- **If something else deletes the drawings** they come back by themselves: all of them within 10 seconds, a single one
  within about two and a half minutes. It can take longer if you have drawn lines or texts of your own on the chart.
  Another timeframe draws everything anew at once.
- **After a lost connection** the filter is right again with the first new price, once MetaTrader has filled in the
  missing minutes. This was so in 888 of 894 simulated interruptions, and at most 21 prices later in the other 6. Until
  then do not rely on it: in about 3 of 10 cases the answer was a different one.
- **With "Permission lasts" = Minutes** the box can keep showing a permission after its time while the market is closed.
- **In very rare cases a few old drawings can stay** (2 of 1,034 deliberately wild sequences, only in a simulation). A new
  chart is clean.
