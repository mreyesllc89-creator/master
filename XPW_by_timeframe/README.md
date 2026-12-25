# XPW Orientation TDI v2.8 (trailing TP): results by timeframe

File tested: [`xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine`](../xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine). With "Enable filter" off it trades exactly like your pasted v2.8 (`xpw_orientation_tdi_v2.8_strategy_trailtp.pine`). With it on, it uses the FlashGold Direction Filter defaults. Every other input is at the file's defaults: trailing TP on, $2.0 activation, $1.0 offset (price units), no stop loss, 10% of equity per entry, up to 20 open entries.

## How it was tested

- **Replica.** A Python replica of the script, built independently twice for each part (the filter, the XPW ladder and labels, the orders and TradingView's broker), then compared trade by trade and audited line by line against the Pine. The two builds agree on every trade. The audit found no code defects.
- **Fills.** Same rules as TradingView's Strategy Tester without Bar Magnifier. Signals fill at the close of the label's candle. Inside a candle, TradingView assumes price goes open → high → low → close when the high is nearer the open, otherwise open → low → high → close.
- **BTCUSD.** Bitstamp 1-minute data, 2024-11-17 to 2026-11-17 (2 years, average price about $89,000).
- **XAUUSD.** 1-minute data, 2017-01-02 to 2018-06-19 (gold near $1,280), complete prices (see the note on gold prices below).
- **Money.** $10,000 start. Each entry is 10% of equity, compounding.
- **Costs** (the bold columns): gold $0.30 per ounce per round trip; BTC 0.02% per side plus $0.20 per round trip. TradingView shows the "no costs" figure, because the script's properties have commission 0 and slippage 0.
- **Control column.** "Labels reversed" is the script with "Reverse every label" on (every buy becomes a sell and vice versa). If the reversed script makes about the same money, the profit does not come from the signals.

**Gold prices (recalculated in December 2026).** The gold results on this page use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The first version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged.

## Results

### BTCUSD (2024-11 to 2026-11)

| TF | Filter off: trades | no costs | with costs | win % | PF (costs) | Filter on: trades | no costs | with costs | win % | PF (costs) | Labels reversed, filter off, with costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m | 63,358 | +249.0% | **-72.7%** | 88 | 0.45 | 22,169 | +49.9% | **-38.6%** | 88 | 0.42 | -73.7% |
| 5m | 23,789 | +288.0% | **+49.0%** | 94 | 1.55 | 8,831 | +59.5% | **+11.8%** | 93 | 1.37 | +39.9% |
| 15m | 11,644 | +261.7% | **+126.4%** | 97 | 3.62 | 4,728 | +66.0% | **+37.2%** | 97 | 3.32 | +124.3% |
| 30m | 6,945 | +196.9% | **+124.5%** | 98 | 5.02 | 2,943 | +58.7% | **+41.0%** | 98 | 4.62 | +130.5% |
| 1h | 3,886 | +143.7% | **+108.4%** | 98 | 6.96 | 1,807 | +50.6% | **+40.0%** | 98 | 5.17 | +126.1% |
| 2h | 1,826 | +87.0% | **+73.8%** | 99 | 9.17 | 849 | +33.5% | **+29.0%** | 99 | 7.00 | +78.1% |
| 4h | 1,094 | +69.1% | **+61.8%** | 99 | 14.01 | 486 | +25.7% | **+23.3%** | 99 | 12.75 | +72.3% |

**These BTC profits are not real, and TradingView will show them too.**

- **Why.** On BTC the default trail ($2 activation, $1 offset) is about 0.002% of the price. A typical 1-minute BTC candle moves about $30 (0.034%), so the trail is about 15-30 times smaller than one candle.
- **What the backtest does with it.** With a trail that small, the backtest exit is decided by the assumed path inside the next candle. That candle almost always rises $2 above a long's entry at some point, so the trail arms. The assumed path then has price fall back, so the long exits $1 under the candle's high. Shorts mirror this and exit $1 above the low.
- **What that produces.**
  - Win rates of 94-99% and profit factors up to 14.
  - The reversed labels make the same money, or more.
  - The 1m chart only loses because its costs are larger.
- **What happens live.** Price moves $1 in a fraction of a second, so the trail is hit almost as soon as it arms. That leaves at most about $1 per trade, which is less than the spread.

### XAUUSD (2017-01 to 2018-06)

| TF | Filter off: trades | no costs | with costs | win % | PF (costs) | Filter on: trades | no costs | with costs | win % | PF (costs) | Labels reversed, filter off, with costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m | 31,289 | +6.8% | **-48.8%** | 52 | 0.49 | 11,300 | +0.9% | **-22.6%** | 52 | 0.46 | -52.2% |
| 5m | 11,605 | -1.7% | **-25.2%** | 55 | 0.61 | 4,402 | -0.4% | **-10.2%** | 55 | 0.59 | -18.0% |
| 15m | 5,592 | -0.6% | **-12.8%** | 60 | 0.73 | 2,265 | -0.2% | **-5.4%** | 60 | 0.72 | -7.8% |
| 30m | 3,268 | +5.5% | **-2.3%** | 68 | 0.93 | 1,394 | +1.5% | **-1.8%** | 68 | 0.88 | -4.7% |
| 1h | 1,873 | +0.1% | **-4.2%** | 72 | 0.84 | 866 | -2.1% | **-4.0%** | 71 | 0.71 | +1.4% |
| 2h | 876 | +5.8% | **+3.6%** | 83 | 1.32 | 422 | +1.8% | **+0.8%** | 81 | 1.13 | +2.7% |
| 4h | 548 | +4.4% | **+3.0%** | 84 | 1.37 | 248 | +1.4% | **+0.8%** | 82 | 1.19 | +3.1% |

On gold near $1,280, $2 / $1 is 0.16% / 0.08% of the price, a sensible size.

- **1m to 1h.** Near break-even before costs (-1.7% to +6.8%), and costs make every one of these timeframes lose.
- **2h and 4h.** Small gains of +3.6% and +3.0% over 18 months. The reversed labels make about the same (+2.7% and +3.1%), so this is not a signal edge either.

### Filter on vs off

The filter removes 52-65% of the entries on both pairs.

- **Where the strategy makes money,** it cuts the profit by at least as much as the trades: BTC 15m goes from +126% to +37%, and gold 2h from +3.6% to +0.8%.
- **Where the strategy loses to costs** (BTC 1m, gold 1m-30m), it loses less, only because it trades less.
- **Overall,** it does not turn any timeframe from losing to winning. This matches the October finding on the S2/S3 version.

## Limits of this test

- **Margin.** Margin calls are not modelled. On gold the default stacks up to 20 open entries, about 2x equity. TradingView, whose v6 default margin is 100%, would cut some of those positions.
- **Lower-timeframe history.** The script reads the 1m and 5m ladder rungs on higher charts. TradingView may only serve the most recent part of that lower-timeframe history. Here it is complete, so very old windows on TradingView can show fewer "<<" entries.
- **FIFO pairing.** TradingView's default FIFO rule can pair a trail exit with an older open entry in its List of Trades. Totals are unaffected; per-trade win rate and PF can differ.
- **Gold data age.** The gold data is from 2017-2018. Gold now trades at several times that price, so fixed dollar distances behave differently today. Distances in percent carry over.

## Every trailing setting on every timeframe

**What was swept.** For each pair, timeframe (1m to 4h) and filter setting (off / on):

- trail activation 0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3 and 5% of the entry price;
- trail offset 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3 and 5%;
- stop loss off, or 0.1, 0.25, 0.5, 1, 2 and 4%;
- plus trailing TP off, and your default ($2 / $1).

That is 1,380 settings per cell. Each one was run four ways:

- **Fills:** TradingView's standard backtest, and with exits checked on the 1-minute candles inside each chart candle. The second is what TradingView's Bar Magnifier does and is much closer to live trading.
- **Labels:** as the script gives them, and with every label reversed (the control).

In total 154,560 backtests. Everything below uses 1-minute fills and costs unless it says otherwise. The full grid is in [`trailing_sweep_all.csv.gz`](trailing_sweep_all.csv.gz).

### What it shows

1. **TradingView's standard backtest ranks the tiniest trail first on every timeframe** (offset 0.01%, activation mostly 0.02%). On BTC it shows it making +30% to +300%, on gold it shows +4% to +18%. On 1-minute data with costs, all of those settings lose on BTC, and 12 of the 14 on gold (the others: 2h with the filter off +5.3% and 2h with the filter on +2.1%). The reason is the same as for your $2 / $1 default above. Don't trust a TradingView result whose trail offset is smaller than a few 1-minute candles. Turn on Bar Magnifier, or use a wider trail.
2. **1m to 1h: no trailing setting makes money after costs** on either pair. The few exceptions (BTC 30m with the filter on) make at most +4.4%, and only with an offset under the 1-minute noise or with positions stacked above 1x equity. On gold there is no exception any more: the one on 30m with the filter on (at most +1.2%) is gone with complete prices.
3. **2h and 4h are the only timeframes with a profitable area.**
   - On BTC it is wide trails: activation 3-5% and offset 1-3%. Those hardly ever trigger, so the signals and the filter do the exiting.
   - On gold it is now the 2h chart only, and there too it is wide trails: an activation of 0.5% or more, or an offset of 1% or more. With the filter off 60% of those settings make money, with it on 62% (all others: 10% and 1%). On 4h the area is gone with complete prices: with the filter off 7% of all settings make money (before: 60%), at most +1.8%, and with the filter on only 3 settings do (before: 48%).
   - Most of these settings stack open entries above 1x equity, up to 2x. TradingView's default margin of 100% would liquidate part of those positions.
4. **No trailing setting is worth adopting on any timeframe.** Two settings passed the hold-out test (rule below), but a review then refuted both, so neither gets a file (see "Review of the two picks").
   - **BTCUSD 2h, filter on.** The best setting is effectively no trailing take profit at all. With the trail off it makes +18.6% instead of +15.7% for the pick (3% / 1%), and the whole edge is fragile.
   - **XAUUSD 4h.** Nothing usable. With complete prices the setting that had passed there loses (-1.0%), and no trailing setting on any gold chart passes the rule.
5. **The filter.** On BTC 2h, the filter's closes on blocked opposite signals carry the result: without them +10.2%, and with the filter off +8.6% with a 30% drawdown. Elsewhere it changes how much you lose, not whether you lose.

### By timeframe

"Settings that make money" is the share of the 1,380 settings with a positive result. "Needs over 1x margin" means open entries go above 1x equity at some point.

#### BTCUSD

| TF | Filter | Settings that make money | Best setting (activation / offset) | Needs over 1x margin | TradingView's top setting: TradingView shows / 1-minute data | Your default ($2/$1): TradingView / 1-minute data | Hold-out verdict |
|---|---|---|---|---|---|---|---|
| 1m | off | 0% | 0.02% / 0.01%, SL 0.1%: -71.5% | no | +264.8% / -71.5% | +249.0% / -72.7% | no file |
| 1m | on | 0% | 0.02% / 0.01%, SL 0.1%: -37.2% | no | +53.2% / -37.2% | +49.9% / -38.6% | no file |
| 5m | off | 0% | 0.15% / 0.01%: -29.0% | yes (1.7x) | +299.8% / -29.5% | +288.0% / -33.5% | no file |
| 5m | on | 0% | 0.02% / 0.01%, SL 0.5%: -15.2% | no | +60.7% / -15.6% | +59.5% / -17.3% | no file |
| 15m | off | 0% | 0.3% / 0.01%: -5.0% | yes (2.0x) | +293.5% / -11.8% | +261.7% / -14.6% | no file |
| 15m | on | 0% | 0.1% / 0.01%, SL 0.5%: -6.0% | no | +71.7% / -6.5% | +66.0% / -7.8% | no file |
| 30m | off | 0% | 0.1% / 0.01%, SL 1%: -5.5% | yes (1.1x) | +231.2% / -9.4% | +196.9% / -10.4% | no file |
| 30m | on | 18% | 0.5% / 0.01%: +4.4% | yes (1.6x) | +70.3% / -2.8% | +58.7% / -5.6% | no file |
| 1h | off | 0% | 0.02% / 0.01%, SL 2%: -4.2% | no | +181.9% / -4.2% | +143.7% / -6.6% | no file |
| 1h | on | 0% | 0.3% / 0.01%, SL 2%: -1.6% | no | +61.1% / -4.3% | +50.6% / -5.5% | no file |
| 2h | off | 7% | 5% / 3%: +23.3% | yes (2.0x) | +105.0% / -3.6% | +87.0% / -4.0% | no file (every profitable setting needs over 1x margin) |
| 2h | on | 18% | 5% / 3%: +24.4% | yes (1.2x) | +39.9% / -1.4% | +33.5% / -3.0% | passed (3% / 1%, no SL, +15.7%), **withdrawn after review**: the trail costs money here (trail off +18.6%), and the edge is fragile |
| 4h | off | 3% | 5% / 1.5%: +12.9% | yes (2.0x) | +85.2% / -2.1% | +69.1% / -2.5% | no file (every profitable setting needs over 1x margin) |
| 4h | on | 11% | 5% / 3%: +12.9% | yes (1.2x) | +31.8% / -0.9% | +25.7% / -1.2% | no file (pick 2% / 2%, +3.8%: reversed labels do as well; forward hold-out fails) |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The last column runs the best setting again on 24 price sets in which every minute is moved by about 10 cents at random. The Bitcoin table is unchanged. Another setting is now the best in 11 of the 14 rows. 4 of the 14 best settings make money (before: 5); none of them does so in all 24 moved runs.

| TF | Filter | Settings that make money | Best setting (activation / offset) | Needs over 1x margin | TradingView's top setting: TradingView shows / 1-minute data | Your default ($2/$1): TradingView / 1-minute data | Hold-out verdict | Best setting on 24 price sets moved by about 10 cents: net, lowest to highest |
|---|---|---|---|---|---|---|---|---|
| 1m | off | 0% | 0.02% / 0.01%: -44.2% | yes (1.1x) | +16.4% / -44.2% | +6.8% / -48.8% | no file | -46.2% to -44.6% |
| 1m | on | 0% | 0% / 0.01%: -20.0% | no | +4.3% / -20.0% | +0.9% / -22.6% | no file | -23.6% to -23.1% |
| 5m | off | 0% | 0.05% / 0.01%: -19.3% | yes (1.3x) | +16.6% / -19.4% | -1.7% / -26.0% | no file | -23.4% to -17.9% |
| 5m | on | 0% | 0.02% / 0.01%, SL 0.25%: -7.3% | no | +6.7% / -7.3% | -0.4% / -10.5% | no file | -9.1% to -6.9% |
| 15m | off | 0% | 0.02% / 0.01%: -8.8% | no | +18.4% / -8.8% | -0.6% / -15.6% | no file | -10.2% to -8.1% |
| 15m | on | 0% | 0.02% / 0.01%, SL 0.25%: -3.5% | no | +7.3% / -3.6% | -0.2% / -6.9% | no file | -4.3% to -3.1% |
| 30m | off | 0% | 0.2% / 0.01%, SL 1%: -2.1% | yes (1.5x) | +17.4% / -4.7% | +5.5% / -6.0% | no file | -6.7% to -0.8% |
| 30m | on | 0% | 0.02% / 0.01%, SL 0.25%: -2.0% | no | +7.0% / -2.2% | +1.5% / -3.4% | no file | -2.6% to -1.9% |
| 1h | off | 0% | 0.3% / 0.01%, SL 0.1%: -2.2% | no | +14.0% / -3.4% | +0.1% / -8.5% | no file | -4.4% to -1.9% |
| 1h | on | 0% | 0.5% / 0.01%, SL 0.1%: -1.3% | no | +6.6% / -1.4% | -2.1% / -6.0% | no file | -2.9% to -1.3% |
| 2h | off | 44% | 0.5% / 1.5%: +6.8% | yes (2.0x) | +13.1% / +5.3% | +5.8% / -0.8% | no file (within 1x margin, no setting with an offset of 0.05% or more is positive in both halves) | -4.8% to +7.2% |
| 2h | on | 43% | 0.5% / 1.5%: +2.6% | yes (1.1x) | +5.5% / +2.1% | +1.8% / -1.1% | no file (within 1x margin, only isolated settings are positive in both halves: no plateau) | -3.7% to +3.1% |
| 4h | off | 7% | 0% / 1.5%: +1.8% | yes (1.3x) | +10.0% / -0.2% | +4.4% / -1.5% | no file (no setting is positive in both halves) | -2.5% to +6.1% |
| 4h | on | 0% | 0.5% / 0.01%, SL 0.5%: +0.2% | no | +4.0% / -0.3% | +1.4% / -1.2% | no file (no setting is positive in both halves) | -0.2% to +1.3% |

The gold percentages carry over to today's prices; dollar distances do not. At gold near $4,000, for example, 0.75% is $30.

### Heatmaps

Each panel shows activation (up) against offset (across), coloured by net % with costs on 1-minute data. Hatched cells have an offset under the 1-minute noise; a dot means open entries went above 1x equity; the box is the pick.

![BTCUSD heatmaps](img/trail_heatmaps_BTC.png)

![XAUUSD heatmaps](img/trail_heatmaps_XAU.png)

What TradingView shows against 1-minute data, and the signal edge (normal minus reversed labels), on the 1h chart with the filter off:

![BTCUSD 1h: TradingView vs 1-minute data](img/tv_vs_1m_BTC_60.png)

![XAUUSD 1h: TradingView vs 1-minute data](img/tv_vs_1m_XAU_60.png)

On 1h, reversing every label does better than the labels themselves, for almost every trailing setting on both pairs.

### The rule (rule T)

The same rule was applied to every pair, timeframe and filter setting.

- **Pool.**
  - Offsets of at least twice the median 1-minute candle range (BTC 0.1%, gold 0.05%). Below that, even 1-minute data decides the exit.
  - Open entries never above 1x equity.
  - Settings with identical results count once.
- **Pick.**
  - Candidates: settings positive in both halves of the window, with 30+ trades in each half. Each half is scored from a fresh $10,000.
  - Take the 40 best by their worse half. Score each as 0.5 x its worse half + 0.5 x the mean worse half of its grid neighbours (at least 5 neighbours, positive mean).
  - The best score is the pick.
- **A file is published only if all of these pass:**
  1. **Forward.** The 40 best settings chosen on the first half beat 95% of random 40-setting draws on the second half, and are 60%+ positive there with a positive mean.
  2. **Reverse.** The 40 best chosen on the second half beat 95% of random draws on the first half.
  3. **Signal control.** The pick beats the same setting with every label reversed, in both halves.
  4. **Stressed costs.** It stays positive (BTC 0.035% per side + $0.20 + 1 tick per side; gold $0.50 + 1 tick per side).

### Review of the two picks

Two independent sceptics re-ran each pick with a separate 1-minute reference and reproduced every trade exactly. An auditor re-implemented the rule and got the same verdicts in all 28 cells (the 14 gold cells on the first gold prices). Both picks were refuted.

**BTCUSD 2h, filter on, activation 3%, offset 1%, no stop loss (+15.7%, PF 1.20)**

- **The trail does not help.** Trail off makes +18.6%, and is better in both halves. Capped at 10 open entries (the same exposure as the pick), trail off makes +20.6%.
  - The 144 trades the trail closed would each have made 0.24% more if held.
  - The grid is a ramp toward "never trail": activation 2% about +7%, 3% about +15%, 5% about +22%. The pick won only because it is the least-trailing setting that stays within 1x margin.
- **Where the profit does come from.** The signals and the filter's closes on blocked opposite signals. Without those closes: +10.2%. Filter off: +8.6% with a 30% drawdown.
- **That edge is fragile.**
  - Starting 1, 2 or 3 months later gives +13.8%, +6.9% and +2.8%.
  - Without the 10 best entry days: +0.7%.
  - Shorts make +13.6%; longs make +1.9%.
  - Trades entered from March 2025 to August 2026 lose money.
  - Statistically it is not distinguishable from zero (t = 1.24; 11% chance the true total is at or below 0).
- **What TradingView would show.** +24.2% without Bar Magnifier and costs. Its own top settings show +38-40% and all lose on 1-minute data.

**XAUUSD 4h, filter off, activation 0.75%, offset 0.05%, stop loss 0.5% (+1.65%, PF 1.12)**

- **Not significant.** t = 1.0-1.3; 16% chance the true total is at or below 0.
- **Concentrated.** 2018 carries +1.50 of the +1.65, and 2017 makes +0.14 in 12 months. Without the 10 best entry days it loses.
- **Thin against costs.** Break-even is 1.28x the cost; at 2x the cost it makes +0.36%.
- **It doesn't hold up.** Starting 2 or 3 months later, the first half turns negative. The trail adds only 0.48 points over trail off and acts like a fixed take profit near +0.75%.
- **It is borderline under the rule too.** It fails under several equally reasonable readings: a stricter random baseline, the reverse hold-out's own mean (-0.29%), or stressed costs required positive in each half.
- **With complete prices it loses (December 2026).** The review above was made on the earlier prices and stays as written. On complete prices the same setting makes -0.97% (-1.00% / +0.03%, 548 trades), and -2.90% to +0.24% in the 24 runs with moved prices.

**About the rule.** The hold-out tests measure whether a ranking of exits persists from one half to the other. They also pass on reversed labels in several cells, so only the label-reversal control tests the signals. The pick itself uses both halves, so its figures are in-sample: picking on the second half and scoring on the first loses money in both cells.

### Limits

- The windows are short: 2 years of BTC in a strong market, 18 months of gold in 2017-2018.
- On BTC 2h and 4h the best results come from wide or no trailing with fewer open entries: trail off capped at 10 open entries made +20.6% on BTC 2h. That variant was not put through the hold-out rule. It inherits the same fragility (dates, shorts, a few days).
- 1-minute fills still assume a path inside each 1-minute candle, so offsets near the noise floor remain slightly optimistic.

## Inverted direction (Update 1): results by timeframe

The file now has the option "Inverted direction: opposite side at the same entries" ([UPDATES.md](../UPDATES.md)). These are the results with it on, at the default inputs ($2.0 activation, $1.0 offset, no stop loss), next to the normal direction.

- **How it was tested.** The option was added to the backtest replica and checked trade by trade against a separately written reference, on every pair and timeframe, with the filter off and on and both fill models. With the option off, the replica reproduces every earlier result exactly.
- **"As TradingView shows"** is the standard backtest with the script's own costs (none). **"1-minute fills with our costs"** is the realistic figure: exits checked on the 1-minute candles, and gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **Filter off.** Inverted gives the same trades as "Reverse every label" (the "Labels reversed" control above). The new information is the filter-on rows.
- **Halves** are the trades entered in each half of the window, each half from a fresh start.

### BTCUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|---|
| 1m | off | 63,358 / 63,358 | +248.97% / +236.32% | -72.73% / **-73.72%** | -52.12% / -45.10% | 0.43 |
| 1m | on | 22,169 / 22,169 | +49.92% / +51.36% | -38.56% / **-37.96%** | -22.70% / -19.74% | 0.42 |
| 5m | off | 23,789 / 23,789 | +288.04% / +264.29% | -33.46% / **-35.39%** | -21.45% / -17.74% | 0.50 |
| 5m | on | 8,831 / 8,831 | +59.52% / +65.32% | -17.26% / **-13.95%** | -7.76% / -6.71% | 0.50 |
| 15m | off | 11,644 / 11,644 | +261.72% / +258.35% | -14.62% / **-15.63%** | -10.22% / -6.02% | 0.58 |
| 15m | on | 4,728 / 4,728 | +65.98% / +69.43% | -7.78% / **-6.29%** | -4.19% / -2.19% | 0.58 |
| 30m | off | 6,945 / 6,945 | +196.86% / +204.84% | -10.36% / **-9.99%** | -6.86% / -3.36% | 0.58 |
| 30m | on | 2,943 / 2,943 | +58.67% / +59.02% | -5.57% / **-3.94%** | -2.34% / -1.64% | 0.61 |
| 1h | off | 3,886 / 3,886 | +143.66% / +164.30% | -6.62% / **-4.47%** | -2.35% / -2.17% | 0.64 |
| 1h | on | 1,807 / 1,807 | +50.61% / +57.79% | -5.45% / **-2.10%** | -1.27% / -0.84% | 0.65 |
| 2h | off | 1,826 / 1,826 | +87.01% / +91.64% | -3.95% / **-2.70%** | -1.95% / -0.77% | 0.58 |
| 2h | on | 849 / 849 | +33.48% / +36.05% | -3.02% / **-0.58%** | -0.34% / -0.24% | 0.74 |
| 4h | off | 1,094 / 1,094 | +69.11% / +80.03% | -2.51% / **+0.14%** | -0.07% / +0.21% | 1.07 |
| 4h | on | 486 / 486 | +25.73% / +29.49% | -1.16% / **-0.22%** | -0.16% / -0.06% | 0.81 |

### XAUUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | off | 31,289 / 31,291 | +6.83% / -0.22% | -48.78% / **-52.16%** | -31.94% / -29.71% | 0.46 | -54.29 to -49.76 / -52.44 to -48.82 |
| 1m | on | 11,300 / 11,300 | +0.93% / +0.54% | -22.60% / **-22.90%** | -13.05% / -11.33% | 0.45 | -25.80 to -23.30 / -22.99 to -20.26 |
| 5m | off | 11,605 / 11,605 | -1.71% / +7.68% | -26.02% / **-19.36%** | -10.49% / -9.91% | 0.69 | -30.33 to -24.30 / -24.98 to -18.64 |
| 5m | on | 4,402 / 4,402 | -0.44% / +3.31% | -10.52% / **-7.43%** | -3.30% / -4.26% | 0.68 | -13.78 to -9.53 / -10.79 to -6.45 |
| 15m | off | 5,592 / 5,592 | -0.61% / +5.10% | -15.57% / **-10.58%** | -6.44% / -4.42% | 0.75 | -18.32 to -12.32 / -14.30 to -9.69 |
| 15m | on | 2,265 / 2,265 | -0.21% / +1.76% | -6.89% / **-4.65%** | -2.22% / -2.48% | 0.74 | -8.75 to -4.40 / -6.69 to -3.10 |
| 30m | off | 3,268 / 3,268 | +5.50% / +2.91% | -6.04% / **-8.72%** | -3.15% / -5.75% | 0.73 | -11.33 to -4.32 / -9.35 to -5.08 |
| 30m | on | 1,394 / 1,394 | +1.48% / +2.17% | -3.41% / **-2.66%** | +0.40% / -3.05% | 0.80 | -6.00 to -2.71 / -2.93 to -0.67 |
| 1h | off | 1,873 / 1,877 | +0.07% / +5.97% | -8.53% / **-3.74%** | -0.27% / -3.47% | 0.82 | -13.65 to -6.60 / -3.63 to -0.03 |
| 1h | on | 866 / 866 | -2.06% / +3.00% | -6.03% / **-1.51%** | +0.25% / -1.75% | 0.85 | -7.82 to -3.37 / -1.63 to +0.95 |
| 2h | off | 876 / 876 | +5.78% / +4.84% | -0.79% / **-2.35%** | +0.73% / -3.06% | 0.80 | -5.70 to -0.11 / -2.76 to +0.70 |
| 2h | on | 422 / 422 | +1.83% / +2.83% | -1.08% / **-0.56%** | +1.04% / -1.58% | 0.90 | -3.42 to +0.39 / -1.40 to +0.70 |
| 4h | off | 548 / 548 | +4.36% / +4.41% | -1.51% / **-1.76%** | -0.38% / -1.39% | 0.77 | -3.98 to -0.24 / -2.81 to +0.09 |
| 4h | on | 248 / 248 | +1.39% / +2.35% | -1.17% / **-0.20%** | +0.37% / -0.57% | 0.93 | -3.39 to +0.01 / -1.15 to +0.28 |

The last column repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next, so there the moved runs are a noisier market, and the result on the unmoved prices can lie outside their range.

### What it shows

- **Inverted does not make the default trailing TP profitable.** With 1-minute fills and costs, both directions lose on every timeframe of both pairs. The one exception is within noise: BTC 4h inverted with the filter off (+0.14% over 2 years, first half -0.07%). Gold 2h normal with the filter off, +0.16% on the earlier prices, now loses 0.79%.
- **BTC: the TradingView figures are the same artifact in both directions.** Normal and inverted both show +25% to +290% without Bar Magnifier, because the $2 / $1 trail is far smaller than one candle (see "Results" above). With 1-minute fills the win rate falls from 88-99% to 30-43% and both directions lose.
- **BTC 30m to 4h: inverted loses less** (1h with the filter on: -5.45% normal, -2.10% inverted), but apart from the 4h case above it still loses in both halves.
- **Gold: no pattern.** With the filter on, inverted loses less on every timeframe from 5m up; with the filter off, only on 5m, 15m and 1h. On the earlier prices the order was different again (filter on: better on 1h and 4h, worse on 15m, 30m and 2h). A few cents are enough to change it.
- **Trade counts** can differ by a few between normal and inverted. The entries are decided the same way, but the trailing exits fall on different candles, so the number of open entries is not always the same.

Nothing here was compiled or run in TradingView. These are the script defaults; the calibration with direction as an input is a separate run.

## Calibration by timeframe, with the direction as an input

Everything above used fixed inputs or swept the trailing only. Here the inputs were searched together, per pair and timeframe, with the Update 1 option "Inverted direction" as one of them: 381,024 backtests of the trailing-TP file.

### What was searched

27,216 settings on every timeframe from 1m to 4h of BTCUSD and XAUUSD, the full product of:

| | Values |
|---|---|
| Signals | "RSI length" 8, 13, 21; "Also trade / label the READ HERE rung" on, off; labels that trade: all, legs only (the two divergence rows off), divergences only (the four leg rows off) |
| Filter | off; on; on with "Blocked opposite signal still closes the trade" off |
| Direction | normal; inverted ("Reverse every label" stays off) |
| Exits, in percent of price | trailing off, or activation 0.2 / 0.5 / 1 / 2 / 4% with offset 0.1 / 0.3 / 1 / 3%; stop loss off, 0.5, 1.5, 4%; "Max open entries" 1, 5, 20 |

Every setting was scored on 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), 10% of equity per entry, on the two halves of the window separately. The file's own default trail ($2 / $1 in price units) is not on this grid; it is covered in the sections above.

### The rule

The same rule as for ApexForge and HRD ([how it works and what its audit found](../ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c)), with one step added after that audit and before these results were looked at:

- **Chosen on one half, scored on the other.** The selection is repeated using the first half only, and the setting it picks must be profitable on the second half and beat its direction-flipped twin there. The same from the second half to the first.

A setting that passes everything would then go to independent reviewers. A pass is a reason to review a setting, never a reason to trade it.

### Results

How to read the table:

- **Different results**: settings with the same trades count once.
- **Positive in both halves**: how many of those are profitable in both halves with 30+ trades in each, per direction.
- **Typical result**: the median over settings with 30+ trades per half.
- **Best normal / inverted**: the setting with the best worst half, as net result (first half / second half, trades). In-sample: the best of thousands always looks good.
- **Hold-outs**: what the 40 best of one half made on the other half, against the 95th percentile of random draws.
- **Chosen on one half**: what the single setting picked on one half made on the other.

#### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 12,489 | 0 / 44 | -54.93% / -40.27% | -9.03% (-4.71% / -4.53%, 4260 trades) | +31.00% (+14.74% / +14.18%, 14678 trades) | -2.91% vs -25.80%, 28% positive: FAIL | -11.76% vs -26.55%, 12% positive: FAIL | -5.05% / -7.05% | no setting: none of the 40 best candidates sits on a plateau |
| 5m | 21,057 | 5 / 125 | -24.09% / -13.40% | +4.74% (+2.52% / +2.17%, 3171 trades) | +25.84% (+12.95% / +11.41%, 4362 trades) | -10.99% vs -9.45%, 10% positive: FAIL | -13.93% vs -9.87%, 0% positive: FAIL | -7.83% / -18.12% | no setting: none of the 40 best candidates sits on a plateau |
| 15m | 20,880 | 20 / 726 | -11.96% / -5.85% | +8.03% (+3.44% / +4.44%, 1487 trades) | +44.39% (+18.06% / +22.29%, 1911 trades) | +5.69% vs -3.62%, 57% positive: FAIL | +1.34% vs -4.14%, 52% positive: FAIL | -5.83% / -1.07% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 30m | 19,994 | 1,586 / 161 | -3.18% / -6.02% | +75.64% (+16.49% / +50.79%, 662 trades) | +34.43% (+12.76% / +19.22%, 903 trades) | -5.22% vs -1.01%, 55% positive: FAIL | -13.77% vs -1.18%, 2% positive: FAIL | +6.88% / -6.36% | no setting: forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 1h | 18,253 | 307 / 1,567 | -4.44% / -0.68% | +46.83% (+12.32% / +30.72%, 2008 trades) | +15.66% (+7.71% / +7.38%, 782 trades) | -13.85% vs -0.49%, 5% positive: FAIL | -1.06% vs -0.48%, 45% positive: FAIL | -17.17% / -10.68% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 2h | 16,192 | 599 / 1,290 | -1.57% / -0.22% | +60.00% (+10.86% / +44.33%, 973 trades) | +11.67% (+5.77% / +5.58%, 1826 trades) | -17.50% vs +0.73%, 0% positive: FAIL | -7.05% vs +0.70%, 32% positive: FAIL | -55.83% / -18.39% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 15,350 | 796 / 1,465 | -1.15% / -0.07% | +40.76% (+16.32% / +21.01%, 452 trades) | +10.51% (+5.55% / +4.70%, 226 trades) | -20.03% vs +0.72%, 0% positive: FAIL | -7.37% vs +0.95%, 32% positive: FAIL | -55.83% / -18.39% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 3,718 | 0 / 0 | -17.15% / -16.57% | -2.40% (-1.23% / -1.18%, 1142 trades) | -0.95% (-0.80% / -0.15%, 1196 trades) | -4.37% vs -8.72%, 0% positive: FAIL | -2.09% vs -9.02%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 7,559 | 0 / 190 | -9.23% / -3.99% | -2.40% (-1.21% / -1.20%, 1076 trades) | +9.65% (+4.84% / +4.59%, 2175 trades) | -5.77% vs -3.10%, 0% positive: FAIL | -1.41% vs -2.78%, 50% positive: FAIL | -5.19% / +1.54% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 15m | 9,030 | 184 / 53 | -2.50% / -3.11% | +6.84% (+3.40% / +3.33%, 892 trades) | +2.74% (+1.29% / +1.44%, 817 trades) | -4.07% vs -1.19%, 0% positive: FAIL | -5.56% vs -1.14%, 5% positive: FAIL | -1.87% / -7.16% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 30m | 10,156 | 196 / 510 | -1.28% / -1.64% | +4.99% (+3.56% / +1.37%, 835 trades) | +10.42% (+4.80% / +5.37%, 1439 trades) | -1.87% vs -0.35%, 0% positive: FAIL | +2.16% vs -0.50%, 80% positive: pass | -1.16% / +3.76% | no setting: forward hold-out failed; nested forward pick failed |
| 1h | 13,263 | 132 / 1,833 | -2.02% / +0.34% | +3.00% (+2.07% / +0.91%, 170 trades) | +6.29% (+3.06% / +3.13%, 525 trades) | -1.30% vs +0.01%, 60% positive: FAIL | +0.41% vs -0.00%, 55% positive: FAIL | +0.72% / -0.40% | no setting: forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 2h | 12,987 | 146 / 422 | -0.74% / -0.39% | +8.85% (+2.09% / +6.62%, 850 trades) | +5.09% (+2.00% / +3.02%, 90 trades) | -1.90% vs +0.19%, 0% positive: FAIL | -1.24% vs +0.17%, 30% positive: FAIL | -1.68% / +0.09% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 4h | 13,266 | 87 / 697 | -0.88% / -0.01% | +1.75% (+0.65% / +1.09%, 229 trades) | +6.60% (+4.13% / +2.38%, 262 trades) | -3.66% vs +0.27%, 0% positive: FAIL | -3.81% vs +0.35%, 22% positive: FAIL | -5.50% / +0.09% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -2.40% (-1.23% / -1.18%) | -4.18% to -1.16% | 0 of 24 | +0.25% / +0.58% | -7.97% / -3.87% |
| 1m | inverted | -0.95% (-0.80% / -0.15%) | -2.93% to +0.84% | 1 of 24 | -0.49% / -0.58% | -1.66% / +0.11% |
| 5m | normal | -2.40% (-1.21% / -1.20%) | -3.42% to -1.81% | 0 of 24 | +1.75% / +3.85% | -5.75% / -0.79% |
| 5m | inverted | +9.65% (+4.84% / +4.59%) | -7.72% to +11.14% | 8 of 24 | -0.18% / -0.27% | +0.27% / -0.26% |
| 15m | normal | +6.84% (+3.40% / +3.33%) | -5.04% to +7.27% | 8 of 24 | +6.96% / +1.87% | +2.34% / +2.10% |
| 15m | inverted | +2.74% (+1.29% / +1.44%) | -1.60% to +5.78% | 12 of 24 | -0.45% / -0.39% | -0.02% / -0.37% |
| 30m | normal | +4.99% (+3.56% / +1.37%) | -0.54% to +4.81% | 16 of 24 | +1.95% / +2.05% | +1.60% / -1.36% |
| 30m | inverted | +10.42% (+4.80% / +5.37%) | -1.29% to +13.66% | 14 of 24 | +1.68% / +0.69% | +3.29% / +1.91% |
| 1h | normal | +3.00% (+2.07% / +0.91%) | +0.21% to +5.86% | 15 of 24 | +2.29% / +1.54% | +3.66% / -0.63% |
| 1h | inverted | +6.29% (+3.06% / +3.13%) | +4.00% to +7.00% | 24 of 24 | +4.60% / +5.25% | +3.04% / +4.68% |
| 2h | normal | +8.85% (+2.09% / +6.62%) | -0.95% to +9.96% | 9 of 24 | +3.27% / +3.82% | +1.44% / +4.25% |
| 2h | inverted | +5.09% (+2.00% / +3.02%) | +4.86% to +5.57% | 24 of 24 | +2.26% / +2.91% | +1.95% / +2.85% |
| 4h | normal | +1.75% (+0.65% / +1.09%) | -1.60% to +3.93% | 13 of 24 | +1.60% / +1.56% | -0.13% / -0.29% |
| 4h | inverted | +6.60% (+4.13% / +2.38%) | -1.53% to +5.26% | 2 of 24 | +2.26% / +2.88% | +1.95% / +2.80% |

With complete prices another setting is best in all 14 cases. 11 of the earlier bests were profitable in both halves; with complete prices 6 of them still are. 11 new bests are profitable in both halves. In the moved runs 2 of them stay so every time, and 4 of them do so in fewer than half of the runs.

### What it shows

- **No setting passes on any timeframe of either pair, in either direction.** On every one of the 14 cells, the 40 best settings of one half fail on the other half in at least one of the two tests, and usually in both.
- **The best settings look good only in-sample.** BTC 30m normal reaches +75.6% and BTC 15m inverted +44.4% over the two years, but the settings chosen on one half alone lose on the other half in 20 of the 26 cases where one could be chosen.
- **Closest to passing: gold 30m.** From the second half to the first it passes (the 40 best average +2.2%, 80% of them positive). From the first half to the second it fails completely (none of the 40 positive). On the first gold prices the closest was gold 1h, which now fails both.
- **The direction is not an edge by itself.** On BTC, almost only inverted settings are profitable in both halves from 1m to 15m, more normal ones on 30m, and more inverted ones from 1h to 4h. On gold, inverted has more on 5m, 30m, 1h, 2h and 4h and normal on 15m; 1m has none. No side wins consistently.
- **On gold 5m the prices decide the side.** On the first gold prices 49 normal settings and no inverted one were profitable in both halves there. With complete prices it is 190 inverted settings and no normal one. Taking the bid instead of the ask is enough to change about three in ten entries (ten settings compared trade by trade), because a signal often just appears or just fails to. All settings of a chart share a few sets of signals and win or lose together, so this is one coin that landed on its other side, not 190 findings.
- **1m and 5m: almost nothing.** With costs, at most 2.3% of the settings are profitable in both halves on the 1-minute and 5-minute charts of either pair.
- **2h and 4h are not independent.** The XPW ladder has no 2-hour rung, so the 2h chart reads the 4-hour rung. Settings without a trailing stop or stop loss make the same trades on both charts (checked on BTC).

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_xpw.csv.gz`](calibration_xpw.csv.gz) (381,024 rows).

### Limits

- The windows are short: 2 years of BTC (2024-11 to 2026-11), 18 months of gold (2017-01 to 2018-06). The gold data is old.
- Only the "Signal tick" entry mode was searched, with trailing and stop distances in percent of price.
- Margin calls are not modelled; with 20 open entries at 10% of equity each, the exposure can reach twice the equity.
- Nothing here was compiled or run in TradingView.

## The other XPW file (S2 / S3 exits): normal vs inverted by timeframe

Everything above is about the trailing-TP file. This section is about [`xpw_orientation_tdi_v2.8_strategy_FGF.pine`](../xpw_orientation_tdi_v2.8_strategy_FGF.pine), the version with the ATR stop, the target in R, the ATR trailing stop and its own sizing. Its signals are the same code as the trailing-TP file's (the two blocks are identical line for line), so only the orders and exits differ.

- **Inputs.** The file's defaults: stop 3 ATR, target 1R, trailing 1.0 / 0.75 ATR, no time stop, 0.1 unit per entry, up to 20 open entries, 10,000 account. Normal = the file as it is; inverted = the Update 1 option on.
- **Money.** A fixed 0.1 unit per entry on a 10,000 account. On gold that is about $130 per entry, so the percentages are small. On BTC it is about $9,000 per entry and entries stack, so the percentages are large and can go below -100% (the account would be gone; TradingView's margin is not modelled).
- **"As TradingView shows"**: the standard backtest with the file's own costs (none). **"1-minute fills with our costs"**: exits checked on 1-minute candles, gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **How it was tested.** A new Python replica of the orders and exits: two builds written independently agree on all 8.45 million trades of 1,536 settings, and an auditor's own separately written reference agrees on another 878,810 trades. No defect was found.

### BTCUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|---|
| 1m | off | 63,358 / 63,358 | +477.9% / +364.2% | -1800.7% / **-1914.3%** | -1148.1% / -766.2% | 0.45 |
| 1m | on | 22,169 / 22,169 | +178.3% / +227.1% | -618.4% / **-569.6%** | -334.3% / -235.3% | 0.54 |
| 5m | off | 23,789 / 23,789 | +384.0% / +199.7% | -559.6% / **-761.0%** | -443.9% / -317.1% | 0.70 |
| 5m | on | 8,831 / 8,831 | +110.0% / +160.9% | -245.8% / **-199.5%** | -105.7% / -93.8% | 0.80 |
| 15m | off | 11,644 / 11,644 | +316.5% / +158.7% | -187.8% / **-368.4%** | -272.5% / -95.9% | 0.81 |
| 15m | on | 4,728 / 4,728 | +56.6% / +173.0% | -160.2% / **-62.8%** | -45.6% / -17.2% | 0.93 |
| 30m | off | 6,945 / 6,945 | +254.7% / +216.7% | -87.5% / **-147.4%** | -142.1% / -5.4% | 0.91 |
| 30m | on | 2,943 / 2,943 | +134.2% / +137.4% | -14.7% / **-40.4%** | -50.6% / +10.2% | 0.95 |
| 1h | off | 3,886 / 3,886 | +63.3% / +242.3% | -158.4% / **-46.8%** | -37.0% / -9.9% | 0.96 |
| 1h | on | 1,807 / 1,807 | +47.9% / +189.1% | -68.8% / **+31.1%** | -31.3% / +62.4% | 1.05 |
| 2h | off | 1,826 / 1,826 | +48.9% / +226.1% | -99.5% / **+62.8%** | +25.4% / +37.4% | 1.07 |
| 2h | on | 849 / 849 | +19.9% / +134.9% | -47.1% / **+57.5%** | +47.9% / +9.6% | 1.13 |
| 4h | off | 1,094 / 1,094 | -41.7% / +161.0% | -137.3% / **+46.9%** | +1.0% / +45.9% | 1.07 |
| 4h | on | 486 / 486 | -62.0% / +75.2% | -98.3% / **+25.3%** | +33.7% / -8.4% | 1.07 |

### XAUUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | off | 31,291 / 31,291 | +0.7% / +0.5% | -8.7% / **-8.9%** | -4.5% / -4.4% | 0.18 | -9.5 to -9.2 / -9.6 to -9.3 |
| 1m | on | 11,300 / 11,300 | +0.2% / +0.3% | -3.2% / **-3.1%** | -1.6% / -1.5% | 0.22 | -3.7 to -3.5 / -3.4 to -3.2 |
| 5m | off | 11,605 / 11,605 | +0.2% / +0.8% | -3.5% / **-3.0%** | -1.4% / -1.5% | 0.49 | -4.1 to -3.7 / -3.7 to -3.4 |
| 5m | on | 4,402 / 4,402 | +0.0% / +0.6% | -1.4% / **-0.9%** | -0.4% / -0.5% | 0.62 | -1.9 to -1.6 / -1.3 to -1.1 |
| 15m | off | 5,592 / 5,592 | -0.0% / +0.5% | -2.0% / **-1.5%** | -0.8% / -0.7% | 0.66 | -2.6 to -1.9 / -2.1 to -1.4 |
| 15m | on | 2,265 / 2,265 | -0.0% / +0.5% | -0.9% / **-0.4%** | -0.1% / -0.3% | 0.79 | -1.1 to -0.8 / -0.8 to -0.3 |
| 30m | off | 3,268 / 3,268 | +0.4% / +0.1% | -0.9% / **-1.1%** | -0.3% / -0.8% | 0.71 | -1.4 to -0.9 / -1.2 to -0.7 |
| 30m | on | 1,394 / 1,394 | -0.1% / +0.3% | -0.6% / **-0.2%** | +0.1% / -0.3% | 0.86 | -0.9 to -0.6 / -0.4 to -0.1 |
| 1h | off | 1,877 / 1,877 | -0.1% / +0.5% | -0.9% / **-0.3%** | +0.0% / -0.3% | 0.88 | -1.2 to -0.8 / -0.4 to +0.1 |
| 1h | on | 866 / 866 | -0.1% / +0.4% | -0.5% / **+0.0%** | +0.1% / -0.1% | 1.00 | -0.7 to -0.4 / -0.2 to +0.2 |
| 2h | off | 876 / 876 | +0.1% / +0.4% | -0.3% / **-0.0%** | +0.2% / -0.3% | 0.98 | -0.5 to -0.1 / -0.2 to +0.2 |
| 2h | on | 422 / 422 | +0.0% / +0.2% | -0.2% / **+0.0%** | +0.1% / -0.1% | 1.01 | -0.3 to -0.1 / -0.2 to +0.1 |
| 4h | off | 548 / 548 | +0.2% / +0.1% | -0.1% / **-0.2%** | +0.0% / -0.3% | 0.86 | -0.2 to +0.3 / -0.4 to +0.1 |
| 4h | on | 248 / 248 | -0.0% / +0.1% | -0.2% / **-0.0%** | +0.1% / -0.1% | 0.99 | -0.2 to +0.1 / -0.3 to +0.1 |

### What it shows

- **BTC, normal direction: loses on every timeframe** with 1-minute fills and costs.
- **BTC, inverted: positive in both halves on 2h (filter off +62.8%, filter on +57.5%) and on 4h with the filter off (+46.9%).** It is also positive overall on 1h and 4h with the filter on, with one losing half each.
- **Those inverted results are thin.** Profit factor 1.07 to 1.13, about $3 to $7 per 0.1 BTC entry, and a drawdown of 31% to 85% of the account on the way. They are single default runs, not tested by any hold-out. The calibration below is what decides whether they are real.
- **1m to 30m lose in both directions on both pairs.**
- **Gold loses in both directions on every timeframe**, or ends within 0.01% of zero (1h and 2h inverted with the filter on). The gain of the first version, +0.1% on 4h normal, is gone with complete prices: -0.1% (filter off) and -0.2% (on).
- **TradingView's own figures flatter the trailing stop.** With the trail on, 15-17% of trades end differently once the exit is checked on 1-minute candles, and every BTC timeframe above 1m is worse. That is why "as TradingView shows" is positive almost everywhere on BTC and the realistic column is not.

### Limits

- **BTC figures ignore margin.** With TradingView's default 100% margin, 0.1 BTC per entry on a 10,000 account would be cut by refused orders and margin calls. Read the BTC rows as money per 0.1 BTC entry.
- **TradingView's order matching (FIFO)** can pair exits with other entries than the replica does. Net profit is the same; TradingView's win rate would read 1 to 7 points lower.
- **Not reproduced:** "Require rung agreement" on, the seconds rungs, and anything that only happens live.
- Short windows and old gold data, as above. Nothing here was compiled or run in TradingView.

## The other XPW file (S2 / S3 exits): calibration by timeframe, with the direction as an input

The inputs of [`xpw_orientation_tdi_v2.8_strategy_FGF.pine`](../xpw_orientation_tdi_v2.8_strategy_FGF.pine) were searched per pair and timeframe, with the Update 1 option "Inverted direction" as one of them: 226,800 backtests.

### What was searched

16,200 settings on every timeframe from 1m to 4h of BTCUSD and XAUUSD, the full product of:

| | Values |
|---|---|
| Labels that trade | the two divergence rows: enter, off, or exit only; the Info row: enter, off, or exit only |
| Filter and direction | filter off or on; normal or inverted |
| Exits, in ATR | stop 1.5, 3, 6 x ATR; target 1R, 2R, 4R or none; trailing off, or activation 1 or 3 ATR with distance 0.75, 1.5 or 3 ATR |
| Other | time stop off or 24 candles; "Max open entries" 1, 3, 20 |

- **Scoring.** 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), the file's own sizing (0.1 unit per entry on a 10,000 account), on the two halves of the window separately.
- **Noise floor.** On the 1m and 5m charts the narrower trailing distances are smaller than the 1-minute noise (0.1% of price on BTC, 0.05% on gold); those settings were run but are not counted.

### The rule

The same rule as for the trailing-TP file above, including the step "chosen on one half, scored on the other". A pass is a reason to review a setting, never a reason to trade it.

### Results

How to read the table:

- **Different results**: settings with the same trades count once.
- **Positive in both halves**: how many of those are profitable in both halves with 30+ trades in each, per direction.
- **Typical result**: the median over settings with 30+ trades per half.
- **Best normal / inverted**: the setting with the best worst half, as net result in % of the 10,000 account (first half / second half, trades). In-sample: the best of thousands always looks good.
- **Hold-outs**: what the 40 best of one half made on the other half, against the 95th percentile of random draws.
- **Chosen on one half**: what the single setting picked on one half made on the other.

#### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 6,912 | 0 / 0 | -564.03% / -560.41% | -11.49% (-12.26% / +0.76%, 2567 trades) | -0.86% (+17.43% / -18.29%, 6772 trades) | -45.51% vs -231.48%, 2% positive: FAIL | -62.88% vs -310.71%, 2% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 11,272 | 0 / 6 | -222.60% / -250.45% | -36.75% (-14.03% / -22.72%, 4075 trades) | +102.31% (+42.56% / +59.74%, 2966 trades) | -10.05% vs -102.94%, 32% positive: FAIL | -26.76% vs -141.66%, 15% positive: FAIL | none / none | no setting: none of the 6 best candidates sits on a plateau |
| 15m | 14,891 | 1 / 19 | -114.72% / -128.56% | +35.45% (+8.93% / +26.52%, 4286 trades) | +34.73% (+11.75% / +22.98%, 1900 trades) | -98.48% vs -52.84%, 0% positive: FAIL | -77.52% vs -70.30%, 0% positive: FAIL | -84.90% / -97.41% | no setting: none of the 20 best candidates sits on a plateau |
| 30m | 13,885 | 0 / 32 | -61.03% / -90.60% | +0.60% (+5.27% / -4.67%, 1792 trades) | +47.25% (+21.22% / +26.03%, 2548 trades) | -79.51% vs -21.85%, 0% positive: FAIL | -121.95% vs -32.98%, 0% positive: FAIL | -93.90% / -215.61% | no setting: none of the 32 best candidates sits on a plateau |
| 1h | 13,570 | 5 / 977 | -83.62% / -5.62% | +42.69% (+17.52% / +25.17%, 1557 trades) | +78.36% (+48.01% / +30.35%, 1265 trades) | -48.38% vs -6.40%, 0% positive: FAIL | -62.14% vs -27.67%, 0% positive: FAIL | -27.76% / -69.31% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 2h | 12,927 | 59 / 1,630 | -52.28% / +15.97% | +99.31% (+47.67% / +51.64%, 1733 trades) | +121.60% (+58.69% / +62.92%, 1765 trades) | -60.40% vs +8.05%, 2% positive: FAIL | -77.31% vs -5.44%, 2% positive: FAIL | -56.60% / -104.48% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 11,827 | 840 / 946 | -13.24% / -0.28% | +278.80% (+141.14% / +137.66%, 419 trades) | +74.49% (+36.98% / +37.52%, 1003 trades) | +14.52% vs +5.63%, 50% positive: FAIL | +76.48% vs +4.16%, 88% positive: pass | +54.14% / +58.90% | no setting: forward hold-out failed |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 6,831 | 0 / 0 | -2.93% / -2.71% | -0.60% (-0.31% / -0.30%, 1484 trades) | -0.20% (-0.09% / -0.11%, 1096 trades) | -0.28% vs -1.29%, 0% positive: FAIL | -0.32% vs -1.32%, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 10,866 | 0 / 6 | -1.45% / -1.00% | -0.38% (-0.21% / -0.17%, 946 trades) | +0.63% (+0.37% / +0.26%, 2435 trades) | -0.28% vs -0.62%, 15% positive: FAIL | +0.14% vs -0.61%, 50% positive: FAIL | -0.29% / none | no setting: none of the 6 best candidates sits on a plateau |
| 15m | 14,067 | 0 / 0 | -0.69% / -0.56% | -0.08% (-0.06% / -0.02%, 632 trades) | -0.05% (-0.02% / -0.03%, 435 trades) | -0.41% vs -0.32%, 0% positive: FAIL | -0.32% vs -0.32%, 0% positive: FAIL | -0.49% / -0.16% | no setting: no setting is positive in both halves with 30+ trades in each |
| 30m | 12,950 | 1 / 15 | -0.44% / -0.40% | +0.11% (+0.07% / +0.04%, 2516 trades) | +0.27% (+0.13% / +0.15%, 1100 trades) | -0.46% vs -0.17%, 0% positive: FAIL | -0.35% vs -0.17%, 8% positive: FAIL | -0.45% / -0.50% | no setting: none of the 16 best candidates sits on a plateau |
| 1h | 12,391 | 4 / 449 | -0.33% / -0.15% | +0.13% (+0.03% / +0.09%, 1506 trades) | +0.84% (+0.48% / +0.36%, 865 trades) | -0.01% vs -0.10%, 48% positive: FAIL | +0.18% vs -0.07%, 100% positive: pass | -0.15% / +0.11% | no setting: forward hold-out failed; nested forward pick failed |
| 2h | 10,914 | 105 / 0 | -0.16% / -0.15% | +0.87% (+0.12% / +0.76%, 850 trades) | -0.01% (+0.01% / -0.02%, 265 trades) | -0.74% vs -0.03%, 0% positive: FAIL | -0.42% vs -0.04%, 8% positive: FAIL | -1.29% / -0.82% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 10,225 | 87 / 158 | -0.03% / -0.07% | +0.30% (+0.08% / +0.22%, 424 trades) | +0.18% (+0.09% / +0.08%, 225 trades) | -0.78% vs +0.02%, 0% positive: FAIL | -0.77% vs +0.02%, 0% positive: FAIL | -0.88% / -1.00% | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -0.60% (-0.31% / -0.30%) | -0.79% to -0.44% | 0 of 24 | -0.24% / -0.13% | -0.33% / -0.24% |
| 1m | inverted | -0.20% (-0.09% / -0.11%) | -0.36% to -0.10% | 0 of 24 | -0.13% / -0.15% | -0.17% / -0.13% |
| 5m | normal | -0.38% (-0.21% / -0.17%) | -0.55% to -0.20% | 0 of 24 | -0.14% / -0.09% | -0.22% / -0.14% |
| 5m | inverted | +0.63% (+0.37% / +0.26%) | -0.56% to +0.63% | 8 of 24 | -0.04% / -0.05% | +0.08% / -0.10% |
| 15m | normal | -0.08% (-0.06% / -0.02%) | -0.40% to -0.09% | 0 of 24 | +0.11% / +0.25% | -0.19% / +0.12% |
| 15m | inverted | -0.05% (-0.02% / -0.03%) | -0.23% to +0.10% | 2 of 24 | +0.08% / -0.05% | -0.03% / -0.04% |
| 30m | normal | +0.11% (+0.07% / +0.04%) | -0.64% to +0.30% | 4 of 24 | +0.19% / +0.19% | +0.01% / -0.25% |
| 30m | inverted | +0.27% (+0.13% / +0.15%) | -0.29% to +0.42% | 9 of 24 | -0.04% / -0.05% | -0.04% / -0.08% |
| 1h | normal | +0.13% (+0.03% / +0.09%) | -0.74% to +0.45% | 2 of 24 | +0.05% / +0.10% | +0.00% / -0.01% |
| 1h | inverted | +0.84% (+0.48% / +0.36%) | +0.12% to +0.92% | 18 of 24 | +0.61% / +0.32% | +0.28% / +0.30% |
| 2h | normal | +0.87% (+0.12% / +0.76%) | -0.05% to +0.97% | 6 of 24 | +0.26% / +0.95% | the same setting is best |
| 2h | inverted | -0.01% (+0.01% / -0.02%) | -0.09% to +0.06% | 4 of 24 | -0.02% / -0.01% | +0.03% / -0.07% |
| 4h | normal | +0.30% (+0.08% / +0.22%) | -0.08% to +0.59% | 17 of 24 | +0.18% / +0.21% | -0.00% / +0.10% |
| 4h | inverted | +0.18% (+0.09% / +0.08%) | -0.14% to +0.22% | 10 of 24 | +0.01% / -0.01% | +0.08% / +0.02% |

With complete prices another setting is best in 13 of the 14 cases. 6 of the earlier bests were profitable in both halves; with complete prices 2 of them still are. 8 new bests are profitable in both halves. In the moved runs none of them stays so every time, and 6 of them do so in fewer than half of the runs.

### What it shows

- **No setting passes on any timeframe of either pair, in either direction.**
- **Closest: BTC 4h, normal direction.** It fails one condition only: from the first half to the second, the 40 best settings average +14.5% (well above random), but only 50% of them are profitable and the rule asks for 60%. From the second half to the first it passes (88% profitable), and the settings chosen on one half alone made +54% and +59% on the other, while the same settings inverted lost. The setting the rule would have picked made +279% over the two years (+141% / +138% in the halves, 419 trades, drawdown 38% of the account), but it is a fail under the rule, so it was not reviewed and no file was made.
- **BTC 4h figures are large because of the sizing,** not the edge: 0.1 BTC per entry on a 10,000 account with up to 20 entries open. TradingView's default margin would refuse most of those orders (see the limits of the section above).
- **On BTC from 5m to 2h, inverted settings are the profitable ones** (BTC 2h: 1,630 inverted against 59 normal; the typical inverted setting there makes +16%). It does not carry over: on BTC 2h the 40 best inverted settings of the first half lose on the second, and the setting chosen on one half loses on the other in both directions.
- **On gold the direction depends on the chart.** Inverted has more profitable settings on 5m, 30m, 1h and 4h, normal on 2h; 1m and 15m have none. On the first gold prices normal was ahead on every chart from 15m up. Gold results are small: 0.1 ounce per entry is about $130.
- **1m and 5m: almost nothing.** No setting is profitable in both halves on 1m of either pair; BTC 5m has 6 and gold 5m 6.
- **Chosen on one half, scored on the other:** of 21 such picks, 3 were profitable on the other half: two on BTC 4h and one on gold (1h +0.11%).

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_xpw_s2s3.csv.gz`](calibration_xpw_s2s3.csv.gz) (226,800 rows; `floor_ok` false marks the trailing settings under the noise floor).

### Limits

- The same limits as the by-timeframe section above: margin is not modelled, TradingView's FIFO matching can change the List of Trades, the windows are short and the gold data is old.
- Nothing here was compiled or run in TradingView.
