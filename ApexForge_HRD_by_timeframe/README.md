# ApexForge Flow Resonance and HRD Full Divergence v1.03: results by timeframe, filter off vs on, and every trailing setting

Files tested:
- [`ApexForge_Flow_Resonance_Strategy_FGF.pine`](../ApexForge_Flow_Resonance_Strategy_FGF.pine)
- [`HRD_Full_Divergence_Strategy_v1_03_FGF.pine`](../HRD_Full_Divergence_Strategy_v1_03_FGF.pine)

With "Enable filter" off, each one trades exactly like your original file. Every other input is at the file's defaults.

## How it was tested

- **Replicas.** A Python replica of each fused file, built independently twice. The two builds agree on 100% of trades. A third auditor checked each one line by line against the Pine and found no defects. For ApexForge, the auditor also wrote its own independent replica, which matches on every trade on all 14 pair / timeframe cells.
- **Filter.** The direction filter's permissions come from the same verified replica used for the XPW tests.
- **Fills.** As in TradingView's Strategy Tester without Bar Magnifier: orders fill at the next candle's open, and the stop / target are checked along the candle's high / low.
- **Data.**
  - BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17, real volume.
  - XAUUSD: 2017-01-02 to 2018-06-19, complete prices (see the note on gold prices below), tick volume, as TradingView shows for CFD gold.
- **Money.** $1,000,000 start, the Pine default; results are in % so the capital doesn't matter.
  - ApexForge puts 1% of equity in each trade, so its percentages are small: -0.27% means it lost 27% of one position's size over the whole window.
  - HRD risks 1% over a 2% stop, which is about 50% of equity per trade.
- **"As TradingView shows"** uses each script's own Properties: ApexForge pays 0.04% commission per side, HRD pays nothing. **"With our costs"** replaces that with the costs used in every other test here:
  - gold $0.30 per ounce per round trip;
  - BTC 0.02% per side + $0.20 per round trip.

  For ApexForge our costs are lower than its own 0.04%, so it loses less with them.
- **Halves** is the change in equity in each half of the window. **Labels reversed** swaps every buy and sell, with the filter off: HRD's own "Reverse Trading" input, and a swap done in the replica for ApexForge. A strategy whose signals have a real direction should do clearly worse reversed.

**Gold prices (recalculated in December 2026).** The gold results on this page use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The first version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged. ApexForge reads volume (HRD does not): the second source has its own volume count, and for the filled hour it was scaled to the ticks of the hours around it, so the volume of that hour is an estimate.

## ApexForge Flow Resonance

### BTCUSD

| TF | Trades off / on | **Net % as TradingView shows, off / on** | Net % with our costs, off / on | PF off / on | Max DD % off / on | Halves on (1st / 2nd) | Labels reversed, filter off |
|---|---|---|---|---|---|---|---|
| 1m | 34,602 / 17,221 | **-23.999% / -12.971%** | -12.787% / -6.802% | 0.44 / 0.45 | 24.011 / 12.977 | -6.279% / -6.692% | -24.304% |
| 5m | 4,955 / 3,076 | **-3.709% / -2.960%** | -1.793% / -1.766% | 0.72 / 0.66 | 3.808 / 3.054 | -1.462% / -1.498% | -3.679% |
| 15m | 1,180 / 861 | **-0.470% / -0.565%** | -0.002% / -0.223% | 0.92 / 0.87 | 0.820 / 0.912 | -0.365% / -0.199% | -0.986% |
| 30m | 359 / 274 | **+0.585% / +0.050%** | +0.729% / +0.160% | 1.23 / 1.02 | 0.309 / 0.331 | -0.057% / +0.108% | -1.006% |
| 1h | 131 / 76 | **-0.217% / -0.272%** | -0.165% / -0.241% | 0.86 / 0.72 | 0.530 / 0.329 | -0.207% / -0.065% | -0.415% |
| 2h | 52 / 26 | **-0.330% / -0.300%** | -0.309% / -0.290% | 0.59 / 0.35 | 0.416 / 0.324 | -0.204% / -0.096% | +0.651% |
| 4h | 31 / 10 | **+0.004% / -0.118%** | +0.016% / -0.114% | 1.01 / 0.48 | 0.354 / 0.223 | -0.034% / -0.084% | -0.305% |

### XAUUSD

| TF | Trades off / on | **Net % as TradingView shows, off / on** | Net % with our costs, off / on | PF off / on | Max DD % off / on | Halves on (1st / 2nd) | Labels reversed, filter off |
|---|---|---|---|---|---|---|---|
| 1m | 3,991 / 2,328 | **-3.437% / -2.098%** | -1.234% / -0.800% | 0.27 / 0.29 | 3.447 / 2.111 | -0.980% / -1.118% | -2.858% |
| 5m | 869 / 620 | **-0.642% / -0.481%** | -0.154% / -0.132% | 0.59 / 0.58 | 0.657 / 0.498 | -0.270% / -0.211% | -0.772% |
| 15m | 334 / 256 | **-0.284% / -0.310%** | -0.095% / -0.165% | 0.71 / 0.62 | 0.291 / 0.327 | -0.190% / -0.120% | -0.295% |
| 30m | 183 / 136 | **-0.217% / -0.181%** | -0.113% / -0.104% | 0.68 / 0.64 | 0.255 / 0.204 | -0.134% / -0.047% | -0.092% |
| 1h | 81 / 42 | **-0.053% / -0.131%** | -0.007% / -0.108% | 0.87 / 0.49 | 0.149 / 0.189 | -0.064% / -0.068% | -0.138% |
| 2h | 32 / 17 | **-0.185% / -0.065%** | -0.167% / -0.055% | 0.37 / 0.49 | 0.210 / 0.113 | -0.011% / -0.054% | -0.043% |
| 4h | 6 / 1 | **-0.058% / -0.020%** | -0.054% / -0.019% | 0.06 / 0.00 | 0.064 / 0.022 | -0.020% / +0.000% | -0.009% |

**What it shows**

- **Commission decides the result.** Before commission the P/L is close to zero everywhere: -0.5% to +0.9% of capital. The 0.04% per side then turns almost every cell into a loss that grows with the trade count. On BTC 1m with the filter off it makes +0.2% before commission and pays 24.2% in commission: -24.0% net.
- **3 of the 28 TradingView figures are positive:** BTC 30m off +0.585%, BTC 30m on +0.050%, BTC 4h off +0.004%. Only BTC 30m with the filter off is positive in both halves. Gold loses on every timeframe, filter off and on.
- **The filter mostly loses less by trading less.** It halves the trades on 1m (BTC -24.0% to -13.0%). Its P/L before commission beats filter off on only 4 of 14 cells, and on the best cell, BTC 30m, it lowers the result from +0.585% to +0.050%.
- **With the filter on, most low-timeframe trades end with the "blocked opposite signal still closes the trade" close.** On BTC 1m that is 15,488 of 17,221 trades. Turning that option off loses less on 5 of 14 cells (BTC 1m: -3.9% instead of -13.0%).
- **No consistent direction edge.** Reversed labels do better than the real ones on 4 of 7 gold timeframes. On BTC the real labels do better on 5 of 7, most clearly on 30m (+0.585% against -1.006%).

## HRD Full Divergence v1.03

### BTCUSD

| TF | Trades off / on | **Net % as TradingView shows, off / on** | Net % with our costs, off / on | PF off / on | Max DD % off / on | Halves on (1st / 2nd) | Labels reversed, filter off |
|---|---|---|---|---|---|---|---|
| 1m | 25,630 / 10,186 | **-11.59% / -11.56%** | -99.49% / -88.61% | 0.98 / 0.95 | 21.18 / 15.41 | -7.59% / -3.97% | +5.16% |
| 5m | 5,648 / 2,282 | **-5.86% / -5.03%** | -69.78% / -39.99% | 0.98 / 0.96 | 17.84 / 12.77 | -6.91% / +1.89% | +0.58% |
| 15m | 2,105 / 909 | **+13.58% / -2.61%** | -25.63% / -18.89% | 1.07 / 0.97 | 9.89 / 6.98 | -0.87% / -1.74% | -9.38% |
| 30m | 1,185 / 576 | **-5.85% / -6.78%** | -25.82% / -16.98% | 0.96 / 0.91 | 11.69 / 12.58 | -6.56% / -0.23% | +0.65% |
| 1h | 621 / 248 | **+2.72% / +4.66%** | -9.34% / -0.44% | 1.02 / 1.11 | 10.73 / 6.37 | +7.36% / -2.70% | -4.97% |
| 2h | 333 / 97 | **+13.34% / -6.70%** | +6.00% / -8.50% | 1.15 / 0.75 | 8.68 / 13.56 | -2.22% / -4.47% | -20.09% |
| 4h | 190 / 48 | **-8.66% / -6.07%** | -12.08% / -6.97% | 0.87 / 0.63 | 20.65 / 9.16 | -5.70% / -0.37% | +9.67% |

### XAUUSD

| TF | Trades off / on | **Net % as TradingView shows, off / on** | Net % with our costs, off / on | PF off / on | Max DD % off / on | Halves on (1st / 2nd) | Labels reversed, filter off |
|---|---|---|---|---|---|---|---|
| 1m | 18,972 / 7,673 | **-2.54% / -2.77%** | -89.50% / -60.52% | 0.98 / 0.95 | 5.40 / 4.06 | -1.95% / -0.82% | +3.00% |
| 5m | 4,323 / 1,811 | **-2.27% / -1.87%** | -41.17% / -20.68% | 0.96 / 0.93 | 5.44 / 4.05 | +1.66% / -3.54% | +2.69% |
| 15m | 1,481 / 644 | **-1.59% / -2.04%** | -17.30% / -9.18% | 0.96 / 0.89 | 2.89 / 2.83 | -1.02% / -1.02% | +1.51% |
| 30m | 794 / 380 | **+0.59% / -0.83%** | -8.36% / -5.16% | 1.02 / 0.95 | 2.68 / 3.78 | +1.69% / -2.52% | +1.14% |
| 1h | 387 / 162 | **+2.57% / +1.18%** | -1.99% / -0.73% | 1.12 / 1.15 | 2.24 / 1.05 | -0.18% / +1.36% | -2.25% |
| 2h | 246 / 62 | **-0.46% / +0.21%** | -3.30% / -0.52% | 0.98 / 1.04 | 2.19 / 1.64 | +0.30% / -0.09% | +0.85% |
| 4h | 136 / 44 | **-1.41% / +1.83%** | -2.97% / +1.31% | 0.92 / 1.37 | 6.02 / 2.02 | +1.57% / +0.26% | +3.57% |

**What it shows**

- **Our costs sink it.** Each trade carries about 50% of equity and lasts about 6 candles, so everything under 30m loses heavily once costs are counted: BTC 1m -99% off / -89% on, gold 1m -89% / -61%. TradingView shows no costs for this script. Only two cells are positive with our costs: BTC 2h with the filter off (+6.0%) and gold 4h with the filter on (+1.3%, 44 trades).
- **The filter adds no consistent edge.** Under TradingView's costs it beats filter off on 6 of 14 cells, ties on 1 and loses on 7.
  - It wipes out the two best BTC cells: 15m +13.6% to -2.6%, and 2h +13.3% to -6.7%.
  - It takes away or shrinks the two positive gold cells: 30m +0.6% to -0.8%, and 1h +2.6% to +1.2%.
  - What it reliably does is cut trades to 25-49%, time in the market to 4-13% of candles, and the drawdown on 11 of 14 cells.
- **The signals' direction is not stable.** With the filter off, reversed labels do better than the real ones on 10 of 14 cells. The best filter-off cells (BTC 15m and 2h) earn almost all of it in the second half.
- **Best with the filter on:** BTC 1h, +4.7% as TradingView shows it, PF 1.11, drawdown 6.4%. But it earns +7.4% in the first half, gives back 2.7% in the second, and is -0.4% with our costs.
- **Exits.** 54-92% of trades end with the 5-candle time exit. With the filter on, gold never reaches the 2% stop or the 4% target.

## Limits of this test

- **Pivot ties.** Both scripts find pivots with `ta.pivothigh` / `ta.pivotlow`. How TradingView treats two equal highs or lows can't be checked here, so the replica requires a strictly higher or lower pivot. On BTC 1m the other reading gives HRD about 17% more trades and moves it by 5-7 points. From 1h up it changes HRD by at most about 2 points and ApexForge by a fraction of a point.
- **HRD reversal sizing.** HRD reverses with an entry while the time exit closes on the same candle. Whether TradingView sizes that entry when it is placed or when it fills can't be checked here.
  - With the filter on, the other reading moves results by at most 0.9 points.
  - With the filter off it moves them by up to about 4 points (for example BTC 15m +13.6% to +15.1%, BTC 1h +2.7% to -0.2%). So the filter-off column and the off-vs-on comparison are the less certain ones.
- **Live vs backtest.**
  - Your original HRD runs on every tick live, so its live entries can differ from this backtest. The fused HRD file now runs once per candle close (calc_on_every_tick = false), so live matches the backtest.
  - ApexForge's 15m levels differ live on charts below 15m.
- **A trade open at the end.** It is closed at the last candle here; TradingView leaves it as open P/L. That moves each figure by at most about 0.14 points.
- **Data.** The gold data is from 2017-2018; percentages carry over to today's prices, dollar distances do not. Two years of BTC is a short window.

## Every trailing setting on every timeframe

Neither strategy had a trailing stop. Both fused files now have an optional **trailing take profit**, group "Trailing take profit", off by default so nothing changes unless you turn it on.

- **Settings:** activation and offset in % of the signal candle's close.
- **ApexForge** can also drop its Reward:Risk target, but only while the trail is on.
- **HRD:** set Take Profit (%) to 0 to remove its target.

**What was swept.** For each pair, timeframe (1m to 4h) and filter setting:

- **Trail:** activation 0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3 and 5%; offset 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3 and 5%; plus no trail.
- **ApexForge:** also target kept or dropped (394 settings).
- **HRD:** also TP 4% (its default) or none, and a time exit after 5 (its default), 20 or 100 candles (1,182 settings). Its 5-candle time exit ends most trades before a trail could act, so longer time exits were included.

Each setting was run with TradingView's standard fills and with 1-minute fills inside each candle (Bar Magnifier), with each script's own costs and with our costs, and with real and reversed labels. That is 640,000 backtests in total.

Unless stated otherwise, everything below uses **1-minute fills with our costs**. The extended replicas were checked against two independent references, trade by trade, on about 360,000 trades. The grid, for both fill models, is in [`trailing_sweep_all.csv.gz`](trailing_sweep_all.csv.gz).

### What it shows

1. **No trailing setting is worth adopting on either strategy, on any timeframe.** The selection rule (the same as for XPW; see below) passes one setting out of 56 pair / timeframe / filter cells. A review refuted it.
2. **The best trailing setting often beats the strategy's own exits, but it is the best of hundreds of tries.** It is positive on:
   - ApexForge BTC 15m to 4h: +0.04% to +0.85% at its 1% size;
   - HRD BTC 30m to 4h: up to +36% on 2h with the filter off;
   - HRD gold 2h and 4h, and 1h with the filter on, by small amounts (at most +2.7%);
   - ApexForge gold in 9 of 14 rows, at most +0.09%.

   From 1m to 5m on ApexForge, and 1m to 15m on HRD, almost every setting loses. None of these best settings passes the rule: the best of a grid this size finds something positive by chance.
3. **TradingView's standard backtest is misleading here too.**
   - **HRD BTC 1m:** TradingView's own top trailing setting shows **+1,347%** (filter off), and on 1-minute fills with costs it loses 90%. Every HRD BTC timeframe shows the same gap.
   - **ApexForge:** it is small because each trade is only 1% of equity.

   Use Bar Magnifier, and trails well above the 1-minute candle size.
4. **The one pick, HRD BTC 2h with the filter off, was refuted.** Activation 2%, offset 0.15%, TP 4%, time exit 100: +30.0% over 2 years with our costs, PF 1.27, drawdown 6.5%, reversed labels -28.6%, stressed costs +23.7%. It reproduces exactly, but:
   - **It is really a take profit near 2%.** A plain 1.85-1.9% target makes +26% to +28%. Activation 2.25% halves the result.
   - **It looks selected, not real.** If every signal's direction is randomised, the rule still finds a pass in at least one of 16 cells about 70% of the time. The 20 best trades are 93% of the gain. It is led by shorts in a window where BTC fell 28%, and it makes +2% in ranging markets.
   - **Live it would have traded differently.** HRD as you wrote it recalculates on every tick, and an emulation of that on 1-minute data gives +9.6% with a losing first half, or -2.3% with stressed costs. The fused file now runs once per candle close, which fixes this. A ~$20 difference in prices (another exchange) already drops it to about +25%.

### By timeframe

"Trailing settings that make money" is the share of trailing settings with a positive result. For HRD, "No trailing" is the best of its own exits over the TP / time-exit choices; "Your default" is TP 4% and a 5-candle time exit. ApexForge figures are small because each trade is 1% of equity.

#### ApexForge, BTCUSD

| TF | Filter | Trailing settings that make money | Best trailing setting | No trailing (best of the strategy's own exits) | Your default | TradingView's top trailing setting: TradingView shows / 1-minute fills with costs | Rule verdict |
|---|---|---|---|---|---|---|---|
| 1m | off | 0% | 0% / 0.2%: -12.27% | own exits: -12.79% | -12.79% | -23.29% / -11.33% | no pick |
| 1m | on | 0% | 0% / 0.3%: -6.28% | own exits: -6.80% | -6.80% | -12.26% / -5.76% | no pick |
| 5m | off | 0% | 0% / 0.5%: -1.47% | own exits: -1.79% | -1.79% | -1.71% / -1.37% | no pick |
| 5m | on | 0% | 0% / 0.5%: -1.06% | own exits: -1.77% | -1.77% | -0.86% / -0.83% | no pick |
| 15m | off | 6% | 0.3% / 0.1%: +0.14% | own exits: -0.00% | -0.00% | +1.00% / +0.47% | no pick |
| 15m | on | 12% | 0.1% / 1%: +0.16% | own exits: -0.22% | -0.22% | +0.78% / +0.23% | no pick |
| 30m | off | 93% | 3% / 2%: +0.85% | own exits: +0.73% | +0.73% | +0.88% / +0.70% | pick fails: reverse hold-out failed |
| 30m | on | 83% | 3% / 2%, no target: +0.33% | own exits: +0.16% | +0.16% | +0.62% / +0.06% | pick fails: stressed costs -0.04%; forward hold-out failed; reverse hold-out failed |
| 1h | off | 24% | 5% / 5%, no target: +0.24% | own exits: -0.16% | -0.16% | +0.57% / +0.06% | no pick |
| 1h | on | 21% | 0% / 1.5%, no target: +0.12% | own exits: -0.24% | -0.24% | +0.27% / +0.03% | no pick |
| 2h | off | 36% | 2% / 0.1%: +0.27% | own exits: -0.31% | -0.31% | +0.39% / +0.28% | no pick |
| 2h | on | 10% | 0.75% / 0.5%: +0.04% | own exits: -0.29% | -0.29% | +0.09% / -0.01% | no pick |
| 4h | off | 81% | 0% / 5%, no target: +0.26% | own exits: +0.02% | +0.02% | +0.33% / +0.07% | no pick |
| 4h | on | 48% | 0.75% / 0.3%: +0.06% | own exits: -0.11% | -0.11% | +0.11% / +0.05% | no pick |

#### ApexForge, XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The last column runs the best setting again on 24 price sets in which every minute is moved by about 10 cents at random. The Bitcoin table is unchanged. Another setting is now the best in 12 of the 14 rows. 9 of the 14 best settings make money (before: 9), 2 more end at +0.00%; 3 of them do so in all 24 moved runs.

| TF | Filter | Trailing settings that make money | Best trailing setting | No trailing (best of the strategy's own exits) | Your default | TradingView's top trailing setting: TradingView shows / 1-minute fills with costs | Rule verdict | Best setting on 24 price sets moved by about 10 cents: net, lowest to highest |
|---|---|---|---|---|---|---|---|---|
| 1m | off | 0% | 0.5% / 0.05%: -1.14% | own exits: -1.23% | -1.23% | -3.39% / -1.11% | no pick | -1.22% to -1.13% |
| 1m | on | 0% | 0.2% / 0.05%: -0.69% | own exits: -0.80% | -0.80% | -2.04% / -0.59% | no pick | -0.74% to -0.61% |
| 5m | off | 2% | 0.3% / 0.05%: +0.02% | own exits: -0.15% | -0.15% | -0.48% / +0.07% | no pick | -0.06% to +0.15% |
| 5m | on | 2% | 0.3% / 0.05%: +0.02% | own exits: -0.13% | -0.13% | -0.31% / +0.06% | no pick | +0.00% to +0.15% |
| 15m | off | 3% | 0.2% / 1%: +0.01% | own exits: -0.10% | -0.10% | -0.19% / +0.01% | no pick | -0.13% to +0.07% |
| 15m | on | 0% | 0% / 0.2%: -0.03% | own exits: -0.17% | -0.17% | -0.15% / -0.01% | no pick | -0.06% to -0.02% |
| 30m | off | 1% | 0% / 1%: +0.01% | own exits: -0.11% | -0.11% | -0.02% / -0.04% | no pick | -0.05% to +0.10% |
| 30m | on | 1% | 0% / 1%: +0.00% | own exits: -0.10% | -0.10% | -0.00% / -0.02% | no pick | -0.03% to +0.10% |
| 1h | off | 70% | 0.2% / 0.5%: +0.09% | own exits: -0.01% | -0.01% | +0.11% / +0.04% | pick fails: forward hold-out failed; reverse hold-out failed | +0.01% to +0.12% |
| 1h | on | 10% | 0.02% / 0.5%: +0.02% | own exits: -0.11% | -0.11% | +0.05% / +0.01% | no pick | -0.02% to +0.06% |
| 2h | off | 11% | 0.3% / 0.3%: +0.03% | own exits: -0.17% | -0.17% | +0.05% / -0.01% | no pick | -0.00% to +0.05% |
| 2h | on | 53% | 3% / 0.05%: +0.05% | own exits: -0.06% | -0.06% | +0.04% / +0.05% | no pick | +0.03% to +0.09% |
| 4h | off | 37% | 0.5% / 0.05%: +0.01% | own exits: -0.05% | -0.05% | +0.02% / +0.00% | no pick | -0.01% to +0.01% |
| 4h | on | 61% | 0.5% / 0.05%: +0.00% | own exits: -0.02% | -0.02% | +0.00% / +0.00% | no pick | -0.02% to +0.01% |

#### HRD, BTCUSD

| TF | Filter | Trailing settings that make money | Best trailing setting | No trailing (best of the strategy's own exits) | Your default | TradingView's top trailing setting: TradingView shows / 1-minute fills with costs | Rule verdict |
|---|---|---|---|---|---|---|---|
| 1m | off | 0% | 0.02% / 0.1%, TP 4%, time exit 100: -97.3% | TP 4%, time exit 100: -99.1% | -99.5% | +1346.9% / -89.6% | no pick |
| 1m | on | 0% | 0.02% / 0.1%, TP 4%, time exit 100: -78.6% | TP 4%, time exit 100: -86.9% | -88.6% | +188.4% / -60.7% | no pick |
| 5m | off | 0% | 0.15% / 0.1%, TP 4%, time exit 100: -51.2% | TP 4%, time exit 100: -60.6% | -69.8% | +450.9% / -42.1% | no pick |
| 5m | on | 0% | 0.02% / 0.2%, TP 4%, time exit 20: -21.3% | TP 4%, time exit 100: -31.1% | -40.0% | +140.4% / -11.3% | no pick |
| 15m | off | 0% | 0.15% / 0.3%, TP 4%, time exit 100: -4.2% | TP 4%, time exit 20: -22.2% | -25.6% | +367.9% / -5.9% | no pick |
| 15m | on | 0% | 0.1% / 0.1%, TP 4%, time exit 100: -6.6% | TP 4%, time exit 100: -14.6% | -18.9% | +96.7% / -5.0% | no pick |
| 30m | off | 21% | 0.1% / 1%, no TP, time exit 100: +16.8% | TP 4%, time exit 100: -4.7% | -25.8% | +277.0% / -5.6% | pick fails: stressed costs -8.55%; forward hold-out failed |
| 30m | on | 11% | 0.1% / 1%, no TP, time exit 100: +9.8% | TP 4%, time exit 100: -10.8% | -17.0% | +86.8% / -5.3% | pick fails: stressed costs -2.23% |
| 1h | off | 30% | 3% / 1%, no TP, time exit 20: +15.3% | no TP, time exit 20: +4.7% | -9.3% | +208.9% / +0.3% | pick fails: forward hold-out failed; reverse hold-out failed |
| 1h | on | 48% | 1% / 0.75%, no TP, time exit 20: +8.9% | no TP, time exit 5: +0.8% | -0.4% | +48.6% / -1.2% | pick fails: forward hold-out failed; reverse hold-out failed |
| 2h | off | 70% | 0.75% / 2%, TP 4%, time exit 20: +36.0% | TP 4%, time exit 20: +21.6% | +6.0% | +150.4% / +1.2% | **passes** (review below) |
| 2h | on | 0% | 0.05% / 0.1%, TP 4%, time exit 5: -0.4% | TP 4%, time exit 20: -7.8% | -8.5% | +23.9% / -0.2% | no pick |
| 4h | off | 13% | 5% / 5%, no TP, time exit 100: +11.0% | no TP, time exit 100: +4.7% | -12.1% | +105.7% / -1.7% | no pick |
| 4h | on | 13% | 3% / 1%, no TP, time exit 100: +2.6% | no TP, time exit 100: +3.1% | -7.0% | +16.0% / +1.4% | no pick |

#### HRD, XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The last column runs the best setting again on 24 price sets in which every minute is moved by about 10 cents at random. The Bitcoin table is unchanged. Another setting is now the best in 9 of the 14 rows. 5 of the 14 best settings make money (before: 4); one of them does so in all 24 moved runs.

| TF | Filter | Trailing settings that make money | Best trailing setting | No trailing (best of the strategy's own exits) | Your default | TradingView's top trailing setting: TradingView shows / 1-minute fills with costs | Rule verdict | Best setting on 24 price sets moved by about 10 cents: net, lowest to highest |
|---|---|---|---|---|---|---|---|---|
| 1m | off | 0% | 0.05% / 0.05%, TP 4%, time exit 100: -83.3% | TP 4%, time exit 100: -85.2% | -89.5% | +44.7% / -85.7% | no pick | -90.9% to -89.2% |
| 1m | on | 0% | 0.05% / 0.05%, TP 4%, time exit 100: -51.5% | TP 4%, time exit 100: -54.2% | -60.5% | +19.4% / -46.8% | no pick | -64.2% to -60.0% |
| 5m | off | 0% | 0.1% / 0.05%, TP 4%, time exit 100: -30.6% | TP 4%, time exit 100: -36.7% | -41.2% | +41.0% / -28.0% | no pick | -39.2% to -31.0% |
| 5m | on | 0% | 0.15% / 0.05%, TP 4%, time exit 100: -15.5% | TP 4%, time exit 20: -17.8% | -20.7% | +16.2% / -13.4% | no pick | -19.5% to -13.3% |
| 15m | off | 0% | 0.3% / 0.05%, TP 4%, time exit 20: -12.8% | TP 4%, time exit 100: -14.6% | -17.3% | +25.9% / -12.7% | no pick | -18.8% to -9.3% |
| 15m | on | 0% | 0.02% / 0.05%, TP 4%, time exit 100: -6.7% | TP 4%, time exit 100: -7.8% | -9.2% | +12.2% / -5.2% | no pick | -10.8% to -7.4% |
| 30m | off | 0% | 0.2% / 0.05%, TP 4%, time exit 5: -4.4% | TP 4%, time exit 100: -8.1% | -8.4% | +20.9% / -7.4% | no pick | -8.8% to -4.4% |
| 30m | on | 0% | 0% / 0.2%, TP 4%, time exit 100: -0.8% | TP 4%, time exit 5: -5.2% | -5.2% | +10.5% / -3.7% | no pick | -4.2% to -0.9% |
| 1h | off | 0% | 0.1% / 0.3%, TP 4%, time exit 5: -1.2% | TP 4%, time exit 5: -2.0% | -2.0% | +18.7% / -2.6% | no pick | -3.7% to +0.5% |
| 1h | on | 2% | 0.1% / 0.2%, TP 4%, time exit 5: +0.3% | TP 4%, time exit 5: -0.7% | -0.7% | +7.5% / -0.1% | no pick | -0.7% to +1.0% |
| 2h | off | 1% | 0.5% / 0.3%, TP 4%, time exit 100: +0.7% | no TP, time exit 100: -0.9% | -3.3% | +13.9% / -2.8% | no pick | -1.9% to +3.4% |
| 2h | on | 28% | 0% / 0.5%, no TP, time exit 100: +1.7% | no TP, time exit 100: -0.0% | -0.5% | +3.3% / +0.7% | no pick | -2.4% to +2.1% |
| 4h | off | 9% | 0.3% / 1%, TP 4%, time exit 20: +2.7% | TP 4%, time exit 20: -2.4% | -3.0% | +16.5% / -1.6% | no pick | -0.3% to +4.7% |
| 4h | on | 52% | 0.02% / 0.75%, TP 4%, time exit 20: +2.6% | TP 4%, time exit 5: +1.3% | +1.3% | +4.8% / +0.1% | no pick | +0.1% to +5.7% |

### Heatmaps

Each panel shows activation (up) against offset (across), coloured by net % with our costs on 1-minute fills, for the other inputs of that panel's best setting (named in its title). Hatched cells have an offset under the 1-minute noise; the box marks the rule's pick.

![ApexForge BTCUSD](img/trail_apex_BTC.png)

![ApexForge XAUUSD](img/trail_apex_XAU.png)

![HRD BTCUSD](img/trail_hrd_BTC.png)

![HRD XAUUSD](img/trail_hrd_XAU.png)

### The rule

The same rule as the XPW trailing sweep.

- **Pool.**
  - Trail offsets of at least twice the median 1-minute candle range (BTC 0.1%, gold 0.05%), plus the no-trail settings.
  - Settings with identical results count once.
- **Pick.**
  - Candidates: trailing settings positive in both halves, with 30+ trades in each half; each half is scored from a fresh start.
  - Take the 40 best by their worse half. Score each as 0.5 x its worse half + 0.5 x the mean worse half of its grid neighbours (at least 5).
- **A pick passes only if all of these hold:**
  1. **Forward.** Settings chosen on the first half beat 95% of random draws on the second half, with 60%+ positive.
  2. **Reverse.** The same, chosen on the second half and scored on the first.
  3. **Signal control.** It beats the same setting with reversed labels in both halves.
  4. **Stressed costs.** It stays positive.

An auditor re-implemented the rule and matched all 56 verdicts and every pick (the 28 gold ones on the first gold prices). The auditor also found the random baseline lenient when the best settings cluster in the grid; with a stricter baseline, no cell passes.

### A practical note on HRD

Your HRD file runs with calc_on_every_tick = true, so live it behaves differently from every backtest above:
- divergence entries fire a candle early, on pivots that can still vanish;
- after an intrabar exit, a still-true signal re-enters;
- the hybrid exit then closes that new trade at once.

**Changed:** the fused file [`HRD_Full_Divergence_Strategy_v1_03_FGF.pine`](../HRD_Full_Divergence_Strategy_v1_03_FGF.pine) now sets calc_on_every_tick = false. It runs once per candle close, live and in the backtest alike, and orders fill at the next candle's open. Every backtest figure on this page stays the same, because history always runs once per candle. Your original file is unchanged.

## Inverted direction (Update 1): results by timeframe

Both files now have the option "Inverted direction: opposite side at the same entries" ([UPDATES.md](../UPDATES.md)). These are the results with it on, at the default inputs, next to the normal direction.

- **How it was tested.** The option was added to both backtest replicas and checked trade by trade against separately written references (more than 2,000 runs each, both fill models, filter off and on). With the option off, the replicas reproduce every earlier result exactly.
- **"As TradingView shows"** is the standard backtest with the script's own costs (ApexForge 0.04% per side, HRD none). **"1-minute fills with our costs"** is the realistic figure: exits checked on the 1-minute candles, and gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **The last column of the gold tables.** It repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next, so there the moved runs are a noisier market, and the result on the unmoved prices can lie outside their range.
- **Filter off.** Inverted is the same as the "labels reversed" control in the tables above (for ApexForge with the stop and target mirrored). The new information is the filter-on rows.
- **Halves** are the trades entered in each half of the window, each half from a fresh start.

### ApexForge, normal vs inverted

ApexForge puts 1% of equity in each trade, so the figures are small.

#### BTCUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|---|
| 1m | off | 34,602 / 34,542 | -24.00% / -24.34% | -12.79% / **-13.20%** | -6.53% / -7.14% | 0.61 |
| 1m | on | 17,221 / 17,197 | -12.97% / -12.74% | -6.80% / **-6.56%** | -3.33% / -3.34% | 0.64 |
| 5m | off | 4,955 / 4,855 | -3.71% / -3.48% | -1.79% / **-1.59%** | -0.52% / -1.08% | 0.86 |
| 5m | on | 3,076 / 3,020 | -2.96% / -1.61% | -1.77% / **-0.43%** | -0.16% / -0.26% | 0.94 |
| 15m | off | 1,180 / 1,116 | -0.47% / -0.64% | -0.00% / **-0.20%** | -0.15% / -0.06% | 0.96 |
| 15m | on | 861 / 823 | -0.56% / -0.43% | -0.22% / **-0.10%** | +0.01% / -0.11% | 0.98 |
| 30m | off | 359 / 347 | +0.59% / -0.84% | +0.73% / **-0.71%** | +0.13% / -0.84% | 0.77 |
| 30m | on | 274 / 261 | +0.05% / -0.47% | +0.16% / **-0.37%** | +0.25% / -0.62% | 0.83 |
| 1h | off | 131 / 122 | -0.22% / -0.21% | -0.16% / **-0.16%** | +0.15% / -0.31% | 0.89 |
| 1h | on | 76 / 75 | -0.27% / -0.15% | -0.24% / **-0.12%** | +0.07% / -0.19% | 0.86 |
| 2h | off | 52 / 49 | -0.33% / -0.20% | -0.31% / **-0.18%** | -0.04% / -0.15% | 0.77 |
| 2h | on | 26 / 26 | -0.30% / -0.02% | -0.29% / **-0.01%** | +0.19% / -0.20% | 0.97 |
| 4h | off | 31 / 31 | +0.00% / -0.10% | +0.02% / **-0.08%** | -0.04% / -0.04% | 0.88 |
| 4h | on | 10 / 10 | -0.12% / +0.12% | -0.11% / **+0.12%** | +0.18% / -0.05% | 1.94 |

#### XAUUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | off | 3,991 / 3,992 | -3.44% / -2.85% | -1.23% / **-0.64%** | -0.36% / -0.28% | 0.74 | -1.31 to -1.21 / -0.68 to -0.60 |
| 1m | on | 2,328 / 2,328 | -2.10% / -1.59% | -0.80% / **-0.29%** | -0.17% / -0.12% | 0.82 | -0.84 to -0.74 / -0.35 to -0.24 |
| 5m | off | 869 / 867 | -0.64% / -0.73% | -0.15% / **-0.24%** | -0.08% / -0.16% | 0.81 | -0.21 to +0.02 / -0.39 to -0.15 |
| 5m | on | 620 / 618 | -0.48% / -0.51% | -0.13% / **-0.17%** | -0.05% / -0.12% | 0.81 | -0.10 to +0.07 / -0.34 to -0.16 |
| 15m | off | 334 / 326 | -0.28% / -0.25% | -0.10% / **-0.07%** | +0.00% / -0.07% | 0.92 | -0.23 to +0.00 / -0.16 to +0.08 |
| 15m | on | 256 / 250 | -0.31% / -0.11% | -0.17% / **+0.04%** | +0.04% / -0.00% | 1.06 | -0.23 to -0.01 / -0.10 to +0.13 |
| 30m | off | 183 / 181 | -0.22% / -0.11% | -0.11% / **-0.01%** | +0.10% / -0.11% | 0.98 | -0.22 to -0.01 / -0.10 to +0.11 |
| 30m | on | 136 / 136 | -0.18% / -0.05% | -0.10% / **+0.02%** | +0.10% / -0.08% | 1.05 | -0.18 to -0.00 / -0.08 to +0.10 |
| 1h | off | 81 / 76 | -0.05% / -0.17% | -0.01% / **-0.13%** | -0.01% / -0.11% | 0.70 | -0.15 to +0.09 / -0.22 to +0.03 |
| 1h | on | 42 / 43 | -0.13% / -0.07% | -0.11% / **-0.05%** | +0.00% / -0.05% | 0.77 | -0.16 to -0.02 / -0.10 to +0.05 |
| 2h | off | 32 / 27 | -0.19% / -0.03% | -0.17% / **-0.01%** | -0.02% / +0.01% | 0.93 | -0.18 to -0.10 / -0.05 to +0.04 |
| 2h | on | 17 / 14 | -0.06% / -0.02% | -0.06% / **-0.01%** | -0.03% / +0.02% | 0.90 | -0.08 to +0.04 / -0.06 to +0.06 |
| 4h | off | 6 / 5 | -0.06% / -0.01% | -0.05% / **-0.01%** | -0.02% / +0.01% | 0.68 | -0.08 to -0.05 / -0.03 to -0.01 |
| 4h | on | 1 / 1 | -0.02% / -0.02% | -0.02% / **-0.02%** | -0.02% / +0.00% | 0.00 | -0.05 to -0.02 / -0.05 to -0.02 |

**What it shows**

- **Inverting does not turn ApexForge into a winner.** On 1m and 5m both directions lose: costs take more than the signals make either way.
- **BTC.** The one timeframe that made money normally, 30m, loses when inverted (-0.71% against +0.73%). The only inverted gain is 4h with the filter on: +0.12% from 10 trades.
- **Gold.** Inverted is slightly positive on 15m and 30m with the filter on (+0.04% and +0.02% over 18 months), never in both halves. That is too small to mean anything: in the runs with moved prices they make -0.10% to +0.13% and -0.08% to +0.10%, and 2h, which was positive on the earlier prices, now loses.

### HRD, normal vs inverted

HRD puts about 50% of equity in each trade. With the default exits almost no trade ends on a price level inside a candle, so both fill models give the same trades; the two columns differ only by costs.

#### BTCUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) |
|---|---|---|---|---|---|---|
| 1m | off | 25,630 / 25,650 | -11.6% / +7.0% | -99.5% / **-99.4%** | -90.5% / -93.6% | 0.51 |
| 1m | on | 10,186 / 10,186 | -11.6% / +11.0% | -88.6% / **-85.7%** | -59.8% / -64.5% | 0.50 |
| 5m | off | 5,648 / 5,652 | -5.9% / +0.3% | -69.8% / **-67.8%** | -42.4% / -44.2% | 0.69 |
| 5m | on | 2,282 / 2,282 | -5.0% / +3.1% | -40.0% / **-34.9%** | -13.7% / -24.5% | 0.72 |
| 15m | off | 2,105 / 2,110 | +13.6% / -13.1% | -25.6% / **-43.1%** | -23.2% / -25.9% | 0.76 |
| 15m | on | 909 / 909 | -2.6% / +3.0% | -18.9% / **-14.2%** | -7.9% / -6.8% | 0.85 |
| 30m | off | 1,185 / 1,193 | -5.9% / +0.6% | -25.8% / **-20.9%** | -17.3% / -4.3% | 0.86 |
| 30m | on | 576 / 575 | -6.8% / +0.7% | -17.0% / **-10.3%** | -4.8% / -5.8% | 0.87 |
| 1h | off | 621 / 624 | +2.7% / -4.8% | -9.3% / **-16.1%** | -13.7% / -2.8% | 0.86 |
| 1h | on | 248 / 248 | +4.7% / -3.5% | -0.4% / **-8.2%** | -9.1% / +1.0% | 0.82 |
| 2h | off | 333 / 335 | +13.3% / -19.5% | +6.0% / **-24.8%** | -15.0% / -11.4% | 0.74 |
| 2h | on | 97 / 97 | -6.7% / +6.0% | -8.5% / **+3.9%** | +0.6% / +3.4% | 1.17 |
| 4h | off | 190 / 194 | -8.7% / +9.7% | -12.1% / **+5.5%** | +17.2% / -10.0% | 1.07 |
| 4h | on | 48 / 47 | -6.1% / +7.8% | -7.0% / **+6.8%** | +4.3% / +2.4% | 1.65 |

#### XAUUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Inverted, both halves (1-minute fills, our costs) | PF inverted (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | off | 18,972 / 19,085 | -2.5% / +2.6% | -89.5% / **-89.1%** | -66.6% / -67.3% | 0.21 | -94.5 to -93.8 / -94.1 to -93.4 |
| 1m | on | 7,673 / 7,673 | -2.8% / +2.9% | -60.5% / **-58.2%** | -35.9% / -34.9% | 0.22 | -70.2 to -67.4 / -69.2 to -66.2 |
| 5m | off | 4,323 / 4,351 | -2.3% / +2.5% | -41.2% / **-38.5%** | -23.1% / -20.0% | 0.46 | -44.0 to -40.0 / -43.1 to -38.7 |
| 5m | on | 1,811 / 1,811 | -1.9% / +1.9% | -20.7% / **-17.6%** | -11.9% / -6.5% | 0.49 | -22.6 to -19.1 / -21.6 to -17.6 |
| 15m | off | 1,481 / 1,486 | -1.6% / +1.6% | -17.3% / **-14.7%** | -8.5% / -6.7% | 0.67 | -20.7 to -16.5 / -16.9 to -12.0 |
| 15m | on | 644 / 644 | -2.0% / +2.1% | -9.2% / **-5.4%** | -3.1% / -2.4% | 0.74 | -11.1 to -7.3 / -7.5 to -4.1 |
| 30m | off | 794 / 794 | +0.6% / +0.7% | -8.4% / **-8.3%** | -5.6% / -2.9% | 0.74 | -11.7 to -7.1 / -11.3 to -5.8 |
| 30m | on | 380 / 380 | -0.8% / +1.4% | -5.2% / **-3.0%** | -3.4% / +0.5% | 0.82 | -7.8 to -3.1 / -5.1 to -0.9 |
| 1h | off | 387 / 395 | +2.6% / -2.3% | -2.0% / **-6.7%** | -3.4% / -3.5% | 0.73 | -5.3 to +0.1 / -8.5 to -5.0 |
| 1h | on | 162 / 162 | +1.2% / -1.3% | -0.7% / **-3.1%** | -0.9% / -2.2% | 0.69 | -2.5 to +1.3 / -5.2 to -1.6 |
| 2h | off | 246 / 249 | -0.5% / +0.8% | -3.3% / **-2.1%** | -1.1% / -1.0% | 0.90 | -7.2 to -1.6 / -2.2 to +2.1 |
| 2h | on | 62 / 62 | +0.2% / -0.2% | -0.5% / **-1.0%** | -0.8% / -0.2% | 0.84 | -2.4 to +1.9 / -2.4 to +0.9 |
| 4h | off | 136 / 136 | -1.4% / +2.1% | -3.0% / **+0.5%** | -1.0% / +1.5% | 1.03 | -5.0 to -1.5 / -0.6 to +2.7 |
| 4h | on | 44 / 45 | +1.8% / -2.2% | +1.3% / **-2.7%** | -1.5% / -1.3% | 0.64 | -0.5 to +2.8 / -4.1 to -0.2 |

**What it shows**

- **1m to 1h: both directions lose once costs are counted.** TradingView shows inverted gains on 1m and 5m (up to +11%), but HRD sets no costs; with costs the same runs lose 35% to 99% on BTC and 18% to 89% on gold.
- **Inverted is roughly the mirror of normal before costs.** Where normal made money in TradingView (BTC 15m and 2h with the filter off), inverted loses about as much. So inverting moves the result, it does not add an edge.
- **On BTC, 2h and 4h are where inverted comes out ahead.**
  - BTC 4h, filter on: +6.8% with costs, positive in both halves, but from only 47 trades.
  - BTC 2h, filter on: +3.9%, both halves positive, 97 trades.
  - BTC 4h, filter off: +5.5%, but +17.2% in one half and -10.0% in the other.
- **On gold it does not, with complete prices.** Inverted loses 2.1% (filter off) and 1.0% (on) on 2h, and on 4h it makes +0.5% (filter off, one losing half) and -2.7% (on). On the earlier prices these four were +1.2%, +1.2%, +2.7% and -1.1%.
- **The one gold cell positive in both halves is now 4h normal with the filter on:** +1.3%, 44 trades, halves +1.24% / +0.06%, and -0.5% to +2.8% in the runs with moved prices (both halves positive in 13 of 24). It lost 0.5% on the earlier prices.
- **These are default settings and small samples.** None of them has been through a hold-out test. The calibration (every setting, normal and inverted, chosen on one half and checked on the other) is the test of whether any of this holds.

## Calibration by timeframe, with the direction as an input

Every earlier section used the files' default inputs. Here the inputs themselves were searched, per pair and timeframe, with the Update 1 option "Inverted direction" as one of them. 498,960 backtests: 172,368 for ApexForge and 326,592 for HRD.

### What was searched

Each grid is the full product of the values below, on every timeframe from 1m to 4h of BTCUSD and XAUUSD.

| | ApexForge (12,312 settings per timeframe) | HRD (23,328 settings per timeframe) |
|---|---|---|
| Signals | "Swing Lookback for Order Blocks" 10, 20, 30; "Min Candle Body Strength" 0.5, 0.65, 0.8; "Volume Spike Multiplier" 1.2, 1.7, 2.2 | "Pivot Strength" 3, 5, 8; "Max Divergence Lookback" 30, 60, 120; divergences: all four, regular only, hidden only |
| Filter | off; on; on with "Blocked opposite signal still closes the trade" off | the same three |
| Direction | normal; inverted | normal; inverted ("Reverse Trading" stays off) |
| Exits | "Reward:Risk Ratio" 1.5, 2, 3, 5; trailing off, or activation 0.3 / 1 / 3% with offset 0.2 / 0.5 / 1.5%, target kept or dropped | stop loss 1, 2, 4%; take profit off or 4%; "Close after X Candles" 5, 20, 100; hybrid exit on or off; trailing off, or 0.5 / 0.15%, 1 / 0.5%, 2 / 1% |

Every setting was scored on 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), on the two halves of the window separately. A half counts the trades entered in it, from a fresh start.

### The rule (rule C)

A setting is only worth a file if it passes all of these.

1. **Candidates.** Positive in both halves, with at least 30 trades entered in each.
2. **Plateau.** Among the 40 best candidates by worst half, the pick is the best by 0.5 x its worst half + 0.5 x the average worst half of its neighbours in the grid (one input one step away). It needs at least 5 different neighbours with a positive average. Flipping the direction is not a neighbour.
3. **Hold-out, both ways.** Among the settings with 30+ trades in each half (at least 80 are needed), the 40 best by the first half must, on the second half, beat 95% of random draws of 40 of them, be at least 60% positive and average above zero. The same from the second half to the first.
4. **Direction control.** The pick must beat the same setting with the direction flipped, in both halves.
5. **Stressed costs.** The pick must stay positive in both halves (gold $0.50 + 1 tick per side; BTC 0.035% per side + $0.20 + 1 tick per side).
6. **Sceptics.** A pick that passes 1-5 is then attacked by independent reviewers before any file is made.

### Results

How to read the tables:

- **Different results**: settings with the same trades count once.
- **Positive in both halves**: how many of those pass step 1, for each direction.
- **Typical result**: the median over settings with 30+ trades per half.
- **Best normal / inverted**: the setting with the best worst half, as net result (first half / second half, trades). These are in-sample: the best of thousands always looks good.
- **Hold-outs**: what the 40 best of one half made on the other half, against the 95th percentile of random draws.

#### HRD Full Divergence v1.03

Risk 1% of equity per trade, so the figures are large.

##### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1m | 14,190 | 0 / 0 | -80.70% / -75.50% | -11.52% (-3.64% / -8.18%, 1808 trades) | -7.17% (-5.36% / -1.91%, 2201 trades) | -10.72% vs -49.44%, 10% positive: FAIL | -9.61% vs -46.52%, 0% positive: FAIL | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 15,188 | 12 / 31 | -26.07% / -31.34% | +8.62% (+5.04% / +3.41%, 1016 trades) | +18.68% (+9.63% / +8.26%, 807 trades) | -17.44% vs -16.79%, 0% positive: FAIL | -15.56% vs -15.12%, 2% positive: FAIL | no setting: none of the 40 best candidates sits on a plateau |
| 15m | 16,559 | 381 / 250 | -10.35% / -14.67% | +68.10% (+37.75% / +22.03%, 1584 trades) | +110.64% (+51.94% / +38.63%, 538 trades) | -14.24% vs -5.90%, 30% positive: FAIL | -8.27% vs -5.25%, 18% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 30m | 13,703 | 921 / 167 | -4.61% / -12.21% | +53.46% (+28.69% / +19.25%, 441 trades) | +59.42% (+34.43% / +18.60%, 250 trades) | -6.68% vs -1.93%, 30% positive: FAIL | -12.01% vs -3.10%, 15% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 1h | 11,604 | 812 / 1,017 | -3.14% / -4.39% | +140.25% (+42.65% / +68.43%, 753 trades) | +69.04% (+29.15% / +30.89%, 151 trades) | +9.63% vs +1.60%, 40% positive: FAIL | +19.19% vs -0.80%, 95% positive: pass | no setting: forward hold-out failed |
| 2h | 9,696 | 416 / 830 | -2.95% / -2.51% | +48.62% (+22.93% / +20.90%, 295 trades) | +76.39% (+26.17% / +39.80%, 140 trades) | -10.38% vs +1.23%, 35% positive: FAIL | -10.23% vs -0.22%, 25% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 4h | 5,479 | 141 / 110 | -3.07% / -2.60% | +92.93% (+21.42% / +58.90%, 78 trades) | +13.26% (+6.48% / +6.36%, 96 trades) | -15.20% vs -0.04%, 0% positive: FAIL | -15.34% vs +0.71%, 8% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |

##### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1m | 6,715 | 0 / 0 | -46.84% / -41.09% | -2.54% (-1.69% / -0.87%, 977 trades) | -1.65% (-0.93% / -0.73%, 1132 trades) | -1.14% vs -24.24%, 12% positive: FAIL | -7.17% vs -25.55%, 0% positive: FAIL | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 5,994 | 0 / 0 | -14.62% / -12.07% | -1.22% (-0.98% / -0.24%, 400 trades) | +1.40% (-0.16% / +1.56%, 371 trades) | -4.24% vs -6.81%, 10% positive: FAIL | -5.60% vs -7.54%, 0% positive: FAIL | no setting: no setting is positive in both halves with 30+ trades in each |
| 15m | 6,363 | 21 / 55 | -4.90% / -5.85% | +3.54% (+3.00% / +0.52%, 372 trades) | +6.29% (+3.26% / +2.93%, 276 trades) | -5.14% vs -2.66%, 12% positive: FAIL | -8.91% vs -2.73%, 2% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 30m | 6,280 | 57 / 85 | -3.51% / -2.50% | +2.58% (+1.29% / +1.28%, 148 trades) | +14.75% (+7.42% / +6.83%, 279 trades) | -6.07% vs -1.19%, 8% positive: FAIL | -3.46% vs -1.37%, 25% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 1h | 6,189 | 34 / 336 | -3.08% / -0.48% | +7.95% (+0.81% / +7.08%, 135 trades) | +12.97% (+5.47% / +7.11%, 169 trades) | -5.65% vs -0.25%, 15% positive: FAIL | -6.01% vs -0.50%, 5% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 2h | 5,489 | 350 / 27 | +0.97% / -3.57% | +14.18% (+7.21% / +6.50%, 241 trades) | +9.33% (+4.33% / +4.79%, 98 trades) | -1.26% vs -0.26%, 42% positive: FAIL | -2.73% vs +0.74%, 52% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 4h | 4,538 | 0 / 120 | -1.98% / -0.11% | -0.24% (-0.17% / -0.07%, 122 trades) | +20.56% (+7.54% / +12.11%, 80 trades) | -7.85% vs +0.32%, 8% positive: FAIL | -5.45% vs +0.47%, 22% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -2.54% (-1.69% / -0.87%) | -12.98% to -2.55% | 0 of 24 | -1.70% / -2.05% | -5.24% / -2.89% |
| 1m | inverted | -1.65% (-0.93% / -0.73%) | -23.18% to +0.17% | 0 of 24 | +0.08% / +0.34% | -4.00% / +2.02% |
| 5m | normal | -1.22% (-0.98% / -0.24%) | -6.92% to -0.46% | 0 of 24 | -0.26% / -0.33% | -1.48% / -2.39% |
| 5m | inverted | +1.40% (-0.16% / +1.56%) | -7.60% to +3.19% | 2 of 24 | -0.26% / +0.40% | -1.38% / +0.11% |
| 15m | normal | +3.54% (+3.00% / +0.52%) | -8.06% to -0.29% | 0 of 24 | +3.15% / +1.35% | +1.14% / -1.95% |
| 15m | inverted | +6.29% (+3.26% / +2.93%) | -9.58% to +9.37% | 8 of 24 | +1.52% / +2.36% | -3.19% / +3.16% |
| 30m | normal | +2.58% (+1.29% / +1.28%) | -2.65% to +4.96% | 7 of 24 | +8.02% / +4.50% | +2.73% / -0.77% |
| 30m | inverted | +14.75% (+7.42% / +6.83%) | -1.18% to +14.03% | 17 of 24 | +1.91% / +4.32% | -2.50% / +9.40% |
| 1h | normal | +7.95% (+0.81% / +7.08%) | -5.98% to +13.16% | 8 of 24 | +1.72% / +1.57% | -1.17% / +0.46% |
| 1h | inverted | +12.97% (+5.47% / +7.11%) | +4.66% to +17.53% | 21 of 24 | +11.07% / +6.78% | +5.83% / -3.21% |
| 2h | normal | +14.18% (+7.21% / +6.50%) | +2.31% to +18.24% | 20 of 24 | +9.04% / +5.82% | +5.03% / +8.16% |
| 2h | inverted | +9.33% (+4.33% / +4.79%) | +0.79% to +15.27% | 19 of 24 | +2.57% / +5.11% | +2.31% / -6.55% |
| 4h | normal | -0.24% (-0.17% / -0.07%) | -1.20% to +0.66% | 3 of 24 | +1.35% / +0.52% | +1.75% / -0.68% |
| 4h | inverted | +20.56% (+7.54% / +12.11%) | +12.84% to +24.50% | 24 of 24 | +9.69% / +11.97% | the same setting is best |

With complete prices another setting is best in 13 of the 14 cases. 11 of the earlier bests were profitable in both halves; with complete prices 2 of them still are. 9 new bests are profitable in both halves. In the moved runs one of them stays so every time, and 4 of them do so in fewer than half of the runs.

#### ApexForge Flow Resonance

ApexForge puts 1% of equity in each trade, so the figures are small.

##### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1m | 6,353 | 0 / 0 | -6.477% / -6.679% | -1.006% (-0.406% / -0.603%, 3363 trades) | -0.808% (-0.465% / -0.344%, 4042 trades) | -1.130% vs -3.213%, 0% positive: FAIL | -0.982% vs -2.924%, 0% positive: FAIL | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 7,001 | 0 / 264 | -1.291% / -0.947% | -0.416% (-0.210% / -0.206%, 1671 trades) | +0.729% (+0.363% / +0.365%, 1596 trades) | +0.211% vs -0.523%, 98% positive: pass | +0.225% vs -0.511%, 92% positive: pass | **rule passed**: zoneLookback=30, minBodyStr=0.8, volMultiplier=1.7, fgfOn=True, blkClose=False, inv=True, rrRatio=5, trailOn=False |
| 15m | 6,684 | 147 / 138 | -0.177% / -0.427% | +0.720% (+0.280% / +0.439%, 382 trades) | +0.357% (+0.163% / +0.194%, 339 trades) | -0.242% vs -0.081%, 8% positive: FAIL | +0.016% vs -0.132%, 55% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 30m | 6,583 | 1,460 / 68 | +0.117% / -0.171% | +1.002% (+0.479% / +0.520%, 556 trades) | +0.533% (+0.352% / +0.181%, 552 trades) | +0.007% vs +0.002%, 28% positive: FAIL | +0.210% vs +0.067%, 100% positive: pass | no setting: forward hold-out failed |
| 1h | 5,657 | 231 / 92 | +0.004% / -0.075% | +0.822% (+0.386% / +0.434%, 338 trades) | +0.272% (+0.141% / +0.130%, 89 trades) | +0.049% vs +0.036%, 52% positive: FAIL | -0.158% vs +0.011%, 8% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 2h | 4,464 | 63 / 49 | -0.040% / -0.042% | +0.433% (+0.236% / +0.197%, 103 trades) | +0.198% (+0.108% / +0.090%, 74 trades) | -0.221% vs +0.011%, 10% positive: FAIL | -0.102% vs +0.022%, 18% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 4h | 2,391 | 44 / 1 | +0.110% / -0.152% | +0.244% (+0.099% / +0.145%, 82 trades) | +0.010% (+0.009% / +0.001%, 67 trades) | +0.048% vs +0.027%, 82% positive: pass | +0.027% vs -0.012%, 65% positive: pass | **rule passed**: zoneLookback=10, minBodyStr=0.5, volMultiplier=1.2, fgfOn=False, inv=False, rrRatio=2, trailOn=True, trailAct=1, trailOff=1.5, useTarget=True |

##### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1m | 1,109 | 0 / 0 | -0.442% / -0.238% | -0.013% (-0.006% / -0.007%, 308 trades) | -0.004% (-0.011% / +0.006%, 1189 trades) | -0.073% vs -0.269%, 0% positive: FAIL | -0.089% vs -0.278%, 0% positive: FAIL | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 1,917 | 15 / 177 | -0.126% / -0.076% | +0.057% (+0.029% / +0.027%, 499 trades) | +0.184% (+0.101% / +0.083%, 106 trades) | -0.017% vs -0.039%, 62% positive: FAIL | -0.110% vs -0.054%, 0% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 15m | 2,855 | 22 / 364 | -0.096% / -0.005% | +0.055% (+0.033% / +0.022%, 81 trades) | +0.216% (+0.102% / +0.114%, 187 trades) | -0.013% vs -0.019%, 20% positive: FAIL | +0.061% vs -0.015%, 100% positive: pass | no setting: forward hold-out failed |
| 30m | 3,714 | 57 / 144 | -0.073% / -0.050% | +0.172% (+0.086% / +0.087%, 145 trades) | +0.162% (+0.095% / +0.067%, 62 trades) | -0.017% vs -0.023%, 25% positive: FAIL | -0.046% vs +0.003%, 10% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 1h | 3,971 | 168 / 30 | +0.001% / -0.064% | +0.146% (+0.068% / +0.078%, 168 trades) | +0.152% (+0.083% / +0.070%, 74 trades) | -0.044% vs -0.003%, 12% positive: FAIL | -0.095% vs +0.010%, 0% positive: FAIL | no setting: forward hold-out failed; reverse hold-out failed |
| 2h | 2,971 | 3 / 69 | -0.102% / +0.079% | +0.026% (+0.011% / +0.016%, 130 trades) | +0.364% (+0.274% / +0.089%, 63 trades) | +0.000% vs -0.013%, 62% positive: pass | -0.018% vs +0.023%, 38% positive: FAIL | no setting: reverse hold-out failed |
| 4h | 1,282 | 0 / 9 | -0.189% / +0.129% | -0.062% (-0.082% / +0.019%, 84 trades) | +0.151% (+0.121% / +0.029%, 73 trades) | too few settings with 30+ trades per half: FAIL | too few settings with 30+ trades per half: FAIL | no setting: the direction-flipped twin does as well in a half; forward hold-out failed; reverse hold-out failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -0.013% (-0.006% / -0.007%) | -0.101% to +0.072% | 8 of 24 | -0.002% / +0.002% | -0.028% / +0.008% |
| 1m | inverted | -0.004% (-0.011% / +0.006%) | -0.120% to +0.052% | 0 of 24 | +0.027% / -0.025% | -0.026% / +0.041% |
| 5m | normal | +0.057% (+0.029% / +0.027%) | -0.198% to +0.122% | 5 of 24 | +0.010% / +0.016% | +0.027% / -0.016% |
| 5m | inverted | +0.184% (+0.101% / +0.083%) | +0.044% to +0.210% | 22 of 24 | +0.135% / +0.126% | +0.044% / +0.049% |
| 15m | normal | +0.055% (+0.033% / +0.022%) | -0.059% to +0.130% | 6 of 24 | +0.035% / +0.068% | -0.032% / -0.008% |
| 15m | inverted | +0.216% (+0.102% / +0.114%) | -0.053% to +0.251% | 16 of 24 | +0.063% / +0.064% | +0.060% / +0.111% |
| 30m | normal | +0.172% (+0.086% / +0.087%) | -0.076% to +0.211% | 15 of 24 | +0.044% / +0.089% | the same setting is best |
| 30m | inverted | +0.162% (+0.095% / +0.067%) | +0.018% to +0.292% | 21 of 24 | +0.156% / +0.077% | +0.215% / -0.025% |
| 1h | normal | +0.146% (+0.068% / +0.078%) | +0.113% to +0.261% | 24 of 24 | +0.062% / +0.056% | +0.020% / +0.081% |
| 1h | inverted | +0.152% (+0.083% / +0.070%) | +0.071% to +0.206% | 22 of 24 | +0.101% / +0.069% | the same setting is best |
| 2h | normal | +0.026% (+0.011% / +0.016%) | -0.040% to +0.051% | 12 of 24 | +0.021% / +0.012% | -0.034% / -0.008% |
| 2h | inverted | +0.364% (+0.274% / +0.089%) | +0.123% to +0.373% | 15 of 24 | +0.072% / +0.073% | +0.020% / +0.129% |
| 4h | normal | -0.062% (-0.082% / +0.019%) | -0.116% to -0.042% | 0 of 24 | -0.083% / +0.013% | -0.082% / +0.005% |
| 4h | inverted | +0.151% (+0.121% / +0.029%) | +0.106% to +0.232% | 24 of 24 | +0.176% / +0.014% | the same setting is best |

With complete prices another setting is best in 11 of the 14 cases. 11 of the earlier bests were profitable in both halves; with complete prices 7 of them still are. 11 new bests are profitable in both halves. In the moved runs 2 of them stay so every time, and 2 of them do so in fewer than half of the runs.

### Review of the settings that passed

**Both are refuted. Neither becomes a file.** Each was attacked by two independent reviewers, and all four reviews reach the same verdict. Every number reproduces exactly (the replica, the runner, and brokers the reviewers wrote themselves). What fails is the claim that these are real edges.

| | BTCUSD 5m | BTCUSD 4h |
|---|---|---|
| Direction | **inverted** | normal |
| Filter | on, "Blocked opposite signal still closes the trade" off | off |
| Signals | swing lookback 30, body strength 0.8, volume multiplier 1.7 | swing lookback 10, body strength 0.5, volume multiplier 1.2 |
| Exits | Reward:Risk 5, no trailing | Reward:Risk 2, trailing 1% / 1.5%, target kept |
| Result (1-minute fills, costs) | +0.82% of equity, 1,109 trades, PF 1.16 | +0.24% of equity, 82 trades, PF 1.55 |
| Halves | +0.49% / +0.33% | +0.10% / +0.15% |
| Same setting, direction flipped | -1.17% | -0.14% |
| Stressed costs | +0.49% (+0.32% / +0.17%) | +0.22% (+0.09% / +0.13%) |
| As TradingView would show it | +0.38% | +0.21% |
| Verdict | **refuted** (two reviews) | **refuted** (two reviews) |

Both figures are small because ApexForge puts 1% of equity in each trade.

**BTCUSD 5m, inverted, filter on**

- **A search with no edge produces the same thing.** The reviewer flipped each day's trade direction at random on the whole grid, kept the costs, and applied the rule. It still passed 2.3% of the time, and the setting it then picked made a median +0.98%, more than the real +0.82%. Across the ApexForge cells about 1.4 passes are expected with no edge anywhere; 2 were observed.
- **Not significant on its own.** t = 1.5 (second half 0.8). There is a 5-6% chance the true result is zero or less, and about 25% that one of the halves is.
- **A handful of trades.** Without the 10 best of 1,109 trades it loses (-0.09%). The 12 trades that reached their target are 79% of the profit. The equity made no new high for 304 days.
- **One timeframe only.** The same setting loses on BTC 1m (-1.05%), 15m (-0.10%) and 30m (-0.20%), and on gold 5m. On BTC 1m, 15m and 30m the normal direction is the better one, so the winning side flips between neighbouring timeframes.
- **The hold-out's 40 settings are one bet.** They are 6-7 signal sets of one family that share two thirds of their entries.
- **The signal candle is not the source.** Entering 20 candles (100 minutes) late makes about the same (+0.76%). With the filter off the setting loses (-0.49%).
- **Thin against real fees.** It makes +0.16% at a fee of 0.05% per side and is negative at 0.075%. Half the trades are shorts.
- **In its favour.** It is the strongest candidate of the whole search. It sits on a smooth plateau, survives stressed costs and start or end dates moved by up to three months, passes every stricter version of the hold-out the auditor tried, and settings chosen on one half alone made +0.14% and +0.32% on the other. That is still not enough to tell it apart from the best of a no-edge search, and the points above are why it is not a setting to trade.

**BTCUSD 4h, normal, filter off**

- **A search with no edge passes here one time in six.** Under five different no-edge versions of the grid the rule passes 16-18% of the time on this timeframe, and the settings it then picks make more (median +0.36% to +0.45%) than the real +0.24%.
- **Not significant.** t = 1.4 (first half 0.8). Five trades carry +0.227% of the +0.244%, and without the 6 best the result is zero. The equity made no new high for 419 of the 730 days.
- **The hold-out is the same bet 40 times.** Only 136 settings have 30+ trades per half, all from three signal sets on the same 120 entry days. Settings chosen on one half alone make -0.07% and -0.01% on the other.
- **The signals carry no information.** After a signal, price does not move in its direction at any horizon tested. With the script's own exits (no trailing) the same signals lose at every Reward:Risk. The profit comes from the wide trailing stop.
- **Random entries do as well.** With the same exits, 5.5-15% of random entries reach its result.
- **Earlier years fail.** On the same exchange, the two years just before the window (never used in the calibration) make +0.03%, with halves +0.21% / -0.18%.
- **One cell only.** The same setting loses on BTC 2h (-0.21%) and on gold 4h (-0.20%).
- **What does hold** is execution: costs (break-even at 6.5 times our costs in the weaker half), entry slippage and the fill model do not break it.

**Result of the calibration: no file.** On this data no setting of ApexForge or HRD, on any timeframe from 1m to 4h and in either direction, is defensible.

**About the rule.** The reviews show the rule alone is too easy to pass. On grids with no edge it still passes between 2% and 19% of the time, depending on the timeframe: settings that trade less pay less in costs in both halves, so they beat random settings in the hold-out without any edge. About 1.4 of the 14 ApexForge cells are expected to pass by chance; 2 did. So a pass is only a reason to review a setting, never a reason to trade it.

### Audit of the rule

An auditor wrote the rule again from its description, without the original code, and ran it on all 28 cells. This was done with the first gold prices, so the gold figures in this section belong to the first version of the gold tables. The rule and its code have not changed since.

- **Same answer everywhere.** Counts, hold-out numbers, the 19 picks and all 28 verdicts match with no difference.
- **HRD: no cell passes under any version tried** (other sizes of the top group from 10 to 160, versions that count near-identical settings once, settings chosen on one half only). The closest is BTC 1h, where the winning direction flips between the halves.
- **ApexForge BTC 4h does not survive the stricter versions.** Only 136 settings have enough trades, from 3 signal sets. Its pass restates "normal beat inverted here" and nothing more.
- **Closest cells that did not pass:** ApexForge gold 5m inverted (18 of 40 positive in the reverse hold-out, 24 needed), HRD BTC 1h, ApexForge BTC 30m. None was reviewed further.

Weaknesses of the rule the audit found, which apply to every result on this page:

- **"Beats 95% of random draws" is weaker than it sounds.** The 40 best settings are usually a few families of near-identical settings (median 4), so they move together. The conditions that really bind are "60% positive" and "average above zero".
- **Choosing a setting has no general skill out of sample.** Of 48 settings chosen on one half only, 18 were positive on the other half.
- **Thin timeframes depend on a detail.** The hold-out uses only settings with 30+ trades in each half. Using every setting instead, BTC 4h fails and ApexForge gold 2h passes, on settings with fewer than 30 trades per half.
- **When the details were fixed.** The rule's text was fixed before the runs. Three details of how it is applied were settled when the analysis was written, after the first two 4h grids existed and before the other 26 ran: flipping the direction is not a neighbour, settings with identical results do not count as neighbours, and the hold-out population above. They change which setting is picked in a few cells, and for the population the two thin verdicts just named.

### What it shows

- **HRD: no setting passes on any timeframe of either pair, in either direction.** The best settings look large in-sample (BTC 15m inverted +110.6%, BTC 1h normal +140.3%), but settings chosen on one half lose on the other. On BTC 15m the 40 best of the first half made -14.2% in the second.
- **HRD, closest to passing: BTC 1h.** The reverse hold-out passes (+19.2%, 95% positive), the forward one fails (only 40% positive).
- **HRD, firm against a few cents and still no edge: gold 4h, inverted.** The same setting is best as before (4% target, 1% stop, filter off): +20.6%, and +12.8% to +24.5% in the 24 runs with moved prices, each time profitable in both halves. But the 40 best settings of one half do not hold up on the other (only 8% and 22% of them are profitable). And in four earlier periods of the same length, starting in January 2012, 2013, 2014 and 2015, this setting makes -8.4%, +1.9%, -10.2% and -15.4%.
- **The direction is not an edge by itself.** For HRD, inverted has more candidates on BTC 5m, 1h and 2h and gold 15m, 30m, 1h and 4h; normal has more on BTC 15m, 30m and 4h and gold 2h. There is no consistent side. On gold 15m and 30m the side changed with the complete prices.
- **ApexForge on BTC 5m is the one place where the direction separates cleanly in-sample.** None of the 3,384 different normal results is positive in both halves; 264 inverted ones are. The review above shows why that is still not an edge: it does not hold on the neighbouring timeframes, and in the second half the inverted side is ahead in only 49% of the pairs.
- **ApexForge on gold: inverted has more candidates on 5m, 15m, 30m, 2h and 4h, normal on 1h, but none passes both hold-outs.** 2h passes forward and fails in reverse. 15m passes in reverse and fails forward.
- **1m: nothing.** On both strategies and both pairs, no setting is positive in both halves on the 1-minute chart, in either direction.

### Data

Every setting of every timeframe, with its inputs, trades, net result, profit factor, drawdown and both halves: [`calibration_apex.csv.gz`](calibration_apex.csv.gz) (172,368 rows) and [`calibration_hrd.csv.gz`](calibration_hrd.csv.gz) (326,592 rows).

### Limits

- The windows are short: 2 years of BTC (2024-11 to 2026-11), 18 months of gold (2017-01 to 2018-06). The gold data is old.
- "Best" figures are in-sample: the best of thousands of settings always looks good. Only the hold-out columns say whether a choice would have carried over.
- Nothing here was compiled or run in TradingView. The 1-minute figures roughly correspond to the Strategy Tester with Bar Magnifier on and our costs entered in Properties.
