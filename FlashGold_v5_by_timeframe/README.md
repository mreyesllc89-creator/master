# FlashGold v5 Strategy (BTCUSD) FGF: results by timeframe

File tested: [`FlashGold_v5_Strategy_BTCUSD_FGF.pine`](../FlashGold_v5_Strategy_BTCUSD_FGF.pine) at its defaults: stop entry 0.25 ATR beyond the signal candle, valid 3 candles; exits in pips (1 pip = $1): stop $30, take 30% at 5R ($150), the rest runs with breakeven and a $600 trail; a fixed 10 units per trade on a 100,000 account; direction filter on.

## Normal vs inverted at the defaults

"Inverted" is the Update 1 option "Inverted direction: opposite side at the same entries". The stop entry becomes a limit entry at the same price, with the same distances to the stop and targets.

- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17. XAUUSD: 2017-01-02 to 2018-06-19, complete prices (see the note on gold prices below).
- **Results in R** (1R = the $30 stop x 10 units = $300, 0.3% of the account). Percentages are not used: 10 BTC is about nine times the account, the file sets no margin, and equity goes far below zero on BTC, so a percentage says nothing.
- **"As TradingView shows"** uses the file's own Properties: 0.02% commission per side and 5 ticks of slippage. **"1-minute fills with our costs"**: stop, targets and trail checked on 1-minute candles, gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20.
- **Halves** are the sums of R of the trades entered in each half of the window.
- **How it was tested.** A new Python replica: two builds written independently agree on all 6.2 million trades of 1,120 test cases, and an auditor's own references written from the Pine agree with it. No defect was found.

**Gold prices (recalculated in December 2026).** The gold results in this section use complete prices: the bid of the Dukascopy ticks, and for the hour 00:00 to 01:00 UTC, which that source lacks on every day, 1-minute candles of a second source. The earlier version of this page used the same ticks without that hour, and the ask instead of the bid. Old and new numbers side by side, how much a few cents matter, and the code: [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). Bitcoin results are unchanged.

### BTCUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Normal, both halves (same) | Inverted, both halves (same) |
|---|---|---|---|---|---|---|
| 1m | off | 85,658 / 160,503 | -36,888R / -208,763R | -37,165R / **-209,620R** | -23,439R / -13,727R | -122,395R / -87,225R |
| 1m | on | 27,775 / 52,369 | -10,838R / -61,058R | -10,939R / **-61,327R** | -6,859R / -4,080R | -37,557R / -23,771R |
| 5m | off | 23,767 / 37,885 | +215R / -47,341R | -7,989R / **-47,114R** | -4,566R / -3,422R | -28,327R / -18,787R |
| 5m | on | 13,399 / 19,707 | +1,250R / -23,433R | -4,244R / **-23,370R** | -2,271R / -1,972R | -14,276R / -9,095R |
| 15m | off | 9,178 / 12,481 | +6,702R / -15,138R | -1,714R / **-14,929R** | -722R / -992R | -8,991R / -5,938R |
| 15m | on | 5,868 / 7,304 | +4,555R / -8,595R | -1,055R / **-8,488R** | -466R / -589R | -5,344R / -3,144R |
| 30m | off | 4,951 / 6,072 | +8,249R / -7,925R | -511R / **-7,635R** | -517R / +6.4R | -4,400R / -3,234R |
| 30m | on | 2,806 / 3,080 | +4,918R / -4,017R | -250R / **-3,834R** | -219R / -30.8R | -2,229R / -1,605R |
| 1h | off | 2,670 / 2,976 | +7,193R / -3,963R | -662R / **-3,602R** | -571R / -90.3R | -2,367R / -1,235R |
| 1h | on | 0 / 0 | no trades | no trades | | |
| 2h | off | 1,319 / 1,424 | +6,657R / -2,204R | +102R / **-1,994R** | -126R / +228R | -1,071R / -923R |
| 2h | on | 241 / 243 | +1,401R / -319R | -24.2R / **-331R** | -63.1R / +38.9R | -163R / -168R |
| 4h | off | 719 / 734 | +5,198R / -1,009R | -124R / **-924R** | -160R / +35.6R | -544R / -380R |
| 4h | on | 163 / 164 | +1,277R / -347R | +155R / **-317R** | -90.2R / +245R | -197R / -121R |

### XAUUSD

| TF | Filter | Trades normal / inverted | As TradingView shows: normal / inverted | 1-minute fills with our costs: normal / inverted | Normal, both halves (same) | Inverted, both halves (same) | Same fills and costs, prices moved by about 10 cents at random, 24 runs: normal / inverted, lowest to highest |
|---|---|---|---|---|---|---|---|
| 1m | off | 17,460 / 17,460 | -354R / -300R | -172R / **-177R** | -89.5R / -82.9R | -87.0R / -89.7R | -280.8 to -265.6 / -110.7 to -101.0 |
| 1m | on | 2,215 / 2,215 | -50.1R / -32.9R | -27.0R / **-17.3R** | -14.2R / -12.9R | -8.0R / -9.3R | -38.8 to -26.4 / -15.9 to -4.1 |
| 5m | off | 4,676 / 4,676 | -99.4R / -75.5R | -51.2R / **-42.4R** | -30.5R / -20.6R | -18.0R / -24.4R | -80.7 to -63.1 / -26.4 to -10.8 |
| 5m | on | 1,543 / 1,543 | -38.9R / -18.9R | -22.9R / **-8.0R** | -11.4R / -11.5R | -4.1R / -3.9R | -34.3 to -22.4 / -7.5 to +4.8 |
| 15m | off | 1,603 / 1,603 | -33.9R / -26.1R | -17.3R / **-14.7R** | -10.0R / -7.3R | -5.9R / -8.9R | -29.4 to -17.2 / -12.7 to -2.2 |
| 15m | on | 927 / 927 | -27.0R / -7.6R | -17.5R / **-1.1R** | -11.0R / -6.5R | +1.5R / -2.5R | -24.3 to -12.1 / -4.7 to +6.8 |
| 30m | off | 775 / 776 | -4.2R / -24.7R | +3.8R / **-19.3R** | +3.1R / +0.7R | -10.7R / -8.5R | -5.1 to +4.5 / -18.9 to -9.7 |
| 30m | on | 525 / 527 | -5.7R / -14.0R | -0.3R / **-10.3R** | -0.2R / -0.1R | -5.2R / -5.1R | -7.2 to +4.4 / -13.4 to -3.6 |
| 1h | off | 436 / 440 | -9.1R / -7.9R | -4.6R / **-4.7R** | -0.7R / -3.9R | -3.7R / -1.0R | -10.7 to +0.6 / -9.6 to +1.5 |
| 1h | on | 0 / 0 | no trades | no trades | | | no trades |
| 2h | off | 239 / 246 | +0.7R / -11.3R | +3.2R / **-9.5R** | +4.8R / -1.6R | -8.0R / -1.6R | -2.6 to +6.1 / -11.8 to -2.9 |
| 2h | on | 71 / 76 | -2.7R / -0.2R | -2.0R / **+0.3R** | +0.0R / -2.0R | -0.1R / +0.4R | -6.4 to +3.0 / -3.9 to +6.7 |
| 4h | off | 114 / 121 | -3.2R / -1.9R | -2.0R / **-1.0R** | -0.3R / -1.6R | -0.4R / -0.5R | -6.6 to -0.8 / -2.1 to +2.9 |
| 4h | on | 25 / 31 | -0.8R / -4.3R | -0.5R / **-4.0R** | -0.4R / -0.2R | -3.1R / -1.0R | -3.0 to +9.3 / -11.9 to -1.3 |

The last column repeats the 1-minute result on 24 price sets in which every minute is moved by a random amount (normal distribution, standard deviation $0.10; the two real sources used here differ by 5 cents on average). It shows how much of a gold result hangs on a few cents. On 1m a move of that size is as large as the usual step from one close to the next, so there the moved runs are a noisier market, and the result on the unmoved prices can lie outside their range.

### What it shows

- **BTC: TradingView's own figures for the normal direction are not real.** It shows +1,250R to +8,249R from 5m to 4h. On BTC a $30 stop is a small fraction of one candle, so TradingView's single assumed path through each candle decides most trades. With fills checked on 1-minute candles and costs, normal loses on every BTC timeframe except 2h with the filter off (+102R) and 4h with the filter on (+155R), and both of those have a losing half.
- **BTC inverted loses heavily everywhere.** It also trades more than normal (the limit entries fill on a touch).
- **Gold: the file's dollar distances only make sense at BTC prices.** On gold a $30 stop is 13 ATR on the 1h chart and no default trade reaches the $150 target, so the defaults become a stop-and-reverse system. Only one gold cell is positive in both halves: 30m normal with the filter off (+3.8R over 775 trades). A few cents undo it: in the runs with moved prices it makes -5.1R to +4.5R and is positive in both halves in 5 of 24. At the defaults (filter on), 30m and 4h normal made +1.3R and +1.7R on the earlier prices; with complete prices they lose 0.3R and 0.5R.
- **1h with the filter on takes no trade at all,** on both pairs and in both directions. On that chart the strategy's own signal is the filter's 1h signal, and the filter's level puts the signal candle's close on the other side.
- **1m to 15m lose on both pairs in both directions.**

### Limits

- **No margin.** This Pine v5 file sets none (the v5 default is no margin check), so TradingView keeps trading with negative equity, as the replica does.
- **TradingView's report** stops at about 9,000 trades in Pine v5; BTC 1m, 5m and 15m exceed it at the defaults.
- **Not reproduced:** rounding of the entry prices and the 30% partial to the symbol's tick and lot, TradingView's own Bar Magnifier feed, seconds timeframes, anything live. The file's header quotes MEXC / Bitfinex BTC and OANDA gold; these are other feeds.
- Short windows and old gold data. Nothing here was compiled or run in TradingView.

## Calibration by timeframe, with the direction as an input

The file's inputs were searched per pair and timeframe, with the Update 1 option "Inverted direction" as one of them: 223,776 backtests.

### What was searched

15,984 settings on every timeframe from 1m to 4h of BTCUSD and XAUUSD:

| | Values |
|---|---|
| Signals | burst threshold 0.3, 0.5, 1.0 x ATR; zones that must align 1, 2 or 3 |
| Filter and direction | filter off or on; normal or inverted |
| Entry | entry distance 0, 0.25, 0.5 x ATR; reverse on an opposite signal on or off |
| Exits | the file's default ($30 stop, 30% at 5R, runner with a $600 trail); or in ATR: a fixed stop and target, the file's "Partial + runner" (30% at the target, the rest trailing), or all runner; stop 0.25, 0.5, 1, 2 x ATR; target 1.5, 3, 5R; time stop off or 12 candles |

- **Scoring in R.** The file trades a fixed 10 units with no margin, so on BTC the equity goes far below zero and a percentage says nothing. Each setting is scored in R (multiples of its own stop), on 1-minute fills with costs (gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20), on the two halves of the window separately.

### The rule

The same rule as for ApexForge and HRD ([how it works and what its audit found](../ApexForge_HRD_by_timeframe/README.md#the-rule-rule-c)), applied to R, plus the step added after that audit: the selection is repeated on one half only, and the setting it picks must be profitable on the other half and beat its direction-flipped twin there, both ways. A pass is a reason to review a setting, never a reason to trade it.

### Results

How to read the table:

- **Different results**: settings with the same trades count once.
- **Positive in both halves**: how many of those are profitable in both halves with 30+ trades in each, per direction.
- **Typical result**: the median over settings with 30+ trades per half.
- **Best normal / inverted**: the setting with the best worst half, as net R (first half / second half, trades). In-sample: the best of thousands always looks good.
- **Hold-outs**: what the 40 best of one half made on the other half, against the 95th percentile of random draws.
- **Chosen on one half**: what the single setting picked on one half made on the other.

#### BTCUSD

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 15,647 | 0 / 0 | -42,125.1R / -138,087.3R | -2,120.1R (-1,009.2R / -1,111.0R, 9675 trades) | -6,786.2R (-3,273.1R / -3,513.1R, 12374 trades) | -1,448.5R vs -60,009.4R, 0% positive: FAIL | -2,079.8R vs -55,047.8R, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 15,348 | 11 / 0 | -3,154.5R / -8,715.3R | +206.1R (+90.3R / +115.9R, 3108 trades) | -13.4R (-11.6R / -1.8R, 2640 trades) | -20.2R vs -3,803.2R, 35% positive: FAIL | -70.8R vs -3,784.2R, 22% positive: FAIL | none / none | no setting: none of the 11 best candidates sits on a plateau |
| 15m | 15,147 | 86 / 23 | -490.0R / -1,307.8R | +217.4R (+82.9R / +134.5R, 3437 trades) | +128.8R (+42.8R / +86.0R, 886 trades) | -143.0R vs -620.3R, 25% positive: FAIL | -47.2R vs -613.5R, 28% positive: FAIL | +49.8R / +35.6R | no setting: forward hold-out failed; reverse hold-out failed |
| 30m | 14,897 | 718 / 53 | -81.0R / -437.8R | +356.9R (+230.5R / +126.4R, 2335 trades) | +114.1R (+52.8R / +61.3R, 827 trades) | -46.3R vs -178.2R, 25% positive: FAIL | -40.2R vs -183.5R, 40% positive: FAIL | -68.1R / +28.8R | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 1h | 11,478 | 1,141 / 265 | -21.2R / -94.7R | +294.7R (+153.1R / +141.5R, 1097 trades) | +202.4R (+98.7R / +103.7R, 1564 trades) | -140.7R vs -41.7R, 20% positive: FAIL | -67.9R vs -45.9R, 35% positive: FAIL | +69.3R / -70.7R | no setting: forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 2h | 13,105 | 871 / 324 | -12.1R / -39.2R | +454.6R (+183.1R / +271.5R, 1049 trades) | +141.6R (+64.4R / +77.2R, 1137 trades) | +4.7R vs -8.6R, 52% positive: FAIL | -100.1R vs -20.4R, 22% positive: FAIL | +3.0R / -267.8R | no setting: stressed costs; forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 4h | 13,099 | 1,073 / 793 | -4.3R / -16.3R | +536.1R (+131.3R / +404.8R, 783 trades) | +125.8R (+46.6R / +79.1R, 347 trades) | -8.3R vs -0.6R, 30% positive: FAIL | -59.7R vs -6.6R, 12% positive: FAIL | -36.5R / +131.3R | no setting: stressed costs; forward hold-out failed; reverse hold-out failed; nested forward pick failed |

#### XAUUSD

Complete prices (recalculated in December 2026). The first version of this table lacked the hour from 00:00 to 01:00 UTC on every day and used the ask instead of the bid; what changed is summed up in [GOLD_COMPLETE_PRICES.md](../GOLD_COMPLETE_PRICES.md). The Bitcoin table is unchanged.

| TF | Different results | Positive in both halves: normal / inverted | Typical result: normal / inverted | Best normal (halves, trades) | Best inverted (halves, trades) | Forward hold-out | Reverse hold-out | Chosen on one half, result on the other: first to second / second to first | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1m | 15,103 | 0 / 0 | -22,019.2R / -29,104.4R | -12.7R (-8.6R / -4.1R, 1177 trades) | -11.7R (-5.0R / -6.7R, 1493 trades) | -9.6R vs -17,179.0R, 0% positive: FAIL | -9.5R vs -17,040.0R, 0% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 5m | 15,097 | 0 / 0 | -2,895.6R / -3,361.6R | -10.6R (-5.5R / -5.1R, 1051 trades) | -2.0R (-0.7R / -1.2R, 1047 trades) | -33.7R vs -2,188.0R, 10% positive: FAIL | -5.5R vs -2,145.1R, 2% positive: FAIL | none / none | no setting: no setting is positive in both halves with 30+ trades in each |
| 15m | 14,769 | 42 / 18 | -595.2R / -712.0R | +60.2R (+30.6R / +29.6R, 449 trades) | +78.4R (+52.5R / +25.9R, 377 trades) | -11.9R vs -469.6R, 32% positive: FAIL | -18.3R vs -438.2R, 28% positive: FAIL | -22.4R / none | no setting: none of the 40 best candidates sits on a plateau |
| 30m | 14,650 | 211 / 4 | -158.4R / -260.5R | +84.3R (+30.7R / +53.7R, 451 trades) | +22.8R (+9.0R / +13.9R, 233 trades) | -12.7R vs -148.2R, 57% positive: FAIL | -28.0R vs -155.4R, 28% positive: FAIL | +13.7R / -4.9R | no setting: forward hold-out failed; reverse hold-out failed; nested reverse pick failed |
| 1h | 10,983 | 377 / 43 | -37.9R / -95.4R | +91.2R (+52.8R / +38.4R, 438 trades) | +61.7R (+34.8R / +26.9R, 438 trades) | -67.7R vs -56.1R, 22% positive: FAIL | -27.3R vs -46.8R, 40% positive: FAIL | -19.4R / +24.9R | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed |
| 2h | 12,026 | 755 / 122 | -10.9R / -48.6R | +75.2R (+43.1R / +32.1R, 262 trades) | +42.0R (+24.1R / +17.9R, 83 trades) | -24.4R vs -17.9R, 10% positive: FAIL | -28.5R vs -19.0R, 12% positive: FAIL | -51.7R / -11.2R | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |
| 4h | 11,899 | 757 / 445 | -1.3R / -14.1R | +93.8R (+66.4R / +27.5R, 427 trades) | +174.6R (+129.3R / +45.3R, 178 trades) | -5.0R vs -4.7R, 48% positive: FAIL | -7.5R vs +1.1R, 22% positive: FAIL | +45.3R / -32.6R | no setting: forward hold-out failed; reverse hold-out failed; nested forward pick failed; nested reverse pick failed |

**How firm are the best gold settings?** Each was run again on 24 price sets in which every minute is moved by about 10 cents at random. The last two columns show the best setting of the first version of this page (prices without the hour from 00:00 to 01:00 UTC, ask instead of bid) and what the same setting makes with complete prices.

| TF | Direction | Best setting with complete prices: net (halves) | Same setting, 24 moved runs: net, lowest to highest | Positive in both halves in | Best setting of the first version: halves then | The same setting with complete prices |
|---|---|---|---|---|---|---|
| 1m | normal | -12.7R (-8.6R / -4.1R) | -22.1R to -10.8R | 0 of 24 | -11.0R / -5.1R | the same setting is best |
| 1m | inverted | -11.7R (-5.0R / -6.7R) | -8.6R to +3.7R | 1 of 24 | -0.2R / -6.2R | -3.3R / -7.5R |
| 5m | normal | -10.6R (-5.5R / -5.1R) | -13.4R to -8.8R | 0 of 24 | -4.2R / -2.4R | -5.6R / -4.0R |
| 5m | inverted | -2.0R (-0.7R / -1.2R) | -7.8R to +5.3R | 4 of 24 | +1.2R / -0.0R | -2.2R / +1.9R |
| 15m | normal | +60.2R (+30.6R / +29.6R) | -101.4R to +56.7R | 3 of 24 | +41.4R / +29.5R | -15.2R / +13.2R |
| 15m | inverted | +78.4R (+52.5R / +25.9R) | -53.6R to +62.3R | 3 of 24 | +8.3R / +14.4R | +37.0R / -42.7R |
| 30m | normal | +84.3R (+30.7R / +53.7R) | +11.0R to +75.3R | 23 of 24 | +48.5R / +48.4R | +3.1R / +40.2R |
| 30m | inverted | +22.8R (+9.0R / +13.9R) | -34.9R to +28.8R | 6 of 24 | +22.8R / +3.8R | +14.0R / -28.4R |
| 1h | normal | +91.2R (+52.8R / +38.4R) | +1.3R to +80.1R | 19 of 24 | +43.5R / +36.3R | +18.4R / +20.0R |
| 1h | inverted | +61.7R (+34.8R / +26.9R) | -56.0R to +44.0R | 9 of 24 | +48.0R / +37.8R | +34.0R / +12.2R |
| 2h | normal | +75.2R (+43.1R / +32.1R) | +13.1R to +82.1R | 22 of 24 | +31.9R / +29.0R | +28.1R / +20.8R |
| 2h | inverted | +42.0R (+24.1R / +17.9R) | -10.8R to +71.7R | 14 of 24 | +19.5R / +24.2R | -10.7R / +11.6R |
| 4h | normal | +93.8R (+66.4R / +27.5R) | +6.6R to +84.2R | 23 of 24 | +70.6R / +82.8R | +0.9R / +84.1R |
| 4h | inverted | +174.6R (+129.3R / +45.3R) | +23.4R to +179.1R | 13 of 24 | +42.4R / +36.6R | +44.6R / +9.8R |

With complete prices another setting is best in 13 of the 14 cases. 10 of the earlier bests were profitable in both halves; with complete prices 6 of them still are. 10 new bests are profitable in both halves. In the moved runs none of them stays so every time, and 4 of them do so in fewer than half of the runs.

### What it shows

- **No setting passes on any timeframe of either pair, in either direction.**
- **1m and 5m: almost nothing.** Not one setting with 30+ trades per half is profitable in both halves on 1m of either pair or on gold 5m; BTC 5m has 11.
- **Normal is far ahead of inverted** on every timeframe of both pairs (BTC 1h: 1,141 against 265 profitable settings; gold 30m: 211 against 4). It is least clear on 4h (BTC 1,073 against 793, gold 757 against 445).
- **Closest: still gold 30m, normal, but no longer as close.** From the first half to the second 57% of the 40 best settings are profitable (60% needed), but their average is a loss of 12.7R. From the second half to the first only 28% are profitable. The settings chosen on one half alone made +13.7R and -4.9R on the other. On the first gold prices the first of these tests passed (70%), and both chosen settings were profitable.
- **Also near: BTC 15m,** where the settings chosen on one half were profitable on the other in both directions, but both hold-outs fail. Gold 4h no longer belongs here. Of its two chosen settings one now loses (+45.3R and -32.6R), and its typical normal setting loses too (-1.3R; it was +5.1R on the first gold prices). No cell has a profitable typical setting any more.
- **Chosen on one half, scored on the other:** 9 of 19 such picks were profitable on the other half, a larger share than for any other strategy here, but none of the cells passes the hold-outs as well.

These near misses are worth knowing, but under the rule fixed in advance they are fails, and no file was made from them.

### Data

Every setting of every timeframe, with its inputs, trades, net R, profit factor, drawdown and both halves in R: [`calibration_fgv5.csv.gz`](calibration_fgv5.csv.gz) (223,776 rows; `net_r`, `h1_r`, `h2_r` are in R, `max_dd_pct_money` is the drawdown in % of the account).

### Limits

- The same limits as the by-timeframe section above: no margin, TradingView's 9,000-trade report limit, the BTC-sized dollar inputs on gold, the short windows and the old gold data.
- Nothing here was compiled or run in TradingView.
