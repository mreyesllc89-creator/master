# XPW_SM91 EA: TradingView bar model vs real ticks

`XPW_SM91_Strategy.mq5` (v1.10, as pasted by its owner) compiled unchanged on Linux through a small MQL5-to-C++
layer, then run twice on the same candles and signals:

- **tv**: the EA's own `VWalkBar`, which guesses four prices per candle (open, nearer extreme, farther extreme, close).
- **real**: the same `VStep` broker code, fed every trade price in the order it really happened.

Data: Binance trade-by-trade files. BTCUSDT spot and XAUUSDT perpetual (gold, limited to CFD market hours),
April to November 2026. This is not Vantage's feed. MT5 itself was not run.

## 5-minute results, April to September 2026 ($10,000 start, EA defaults, 0.01% commission per side, no spread)

Gold uses ATR exits 0.03 / 0.02.

| Run | Trades, owner's EA report | Trades, tv here | Net, tv | Net, real ticks |
|---|---|---|---|---|
| BTC square | 3,754 | 3,930 | +2,532,307 | -9,877 |
| BTC Turn | 6,516 | 6,578 | +6,740,301 | -9,976 |
| BTC tick | 1,872 | 2,078 | +1,257,019 | -8,891 |
| BTC CONT | 3,065 | 3,277 | +2,216,497 | -9,007 |
| Gold square | 3,259 | 3,282 | +46,604 | -9,728 |
| Gold Turn | 5,567 | 5,562 | +54,125 | -9,983 |
| Gold tick | 1,486 | 1,602 | +43,032 | -7,669 |
| Gold CONT | 2,605 | 2,896 | +45,058 | -9,371 |

Controls: BTC square with a coin flip choosing the direction makes +2.4M to +2.9M under `tv` (three seeds), as much as the
real signal. Gold Turn on price data whose moves were randomised still makes +11k to +25k under `tv`.

`results/sweep_real_apr_sep.txt` holds 240 settings on real ticks with 100 ms delay (5 timeframes, 4 signals, 6 exit
rules, 2 markets): 40 made money. `results/survivors_oct_nov.txt` reruns those 40 on October and November: 12 did.

## Limits

- Binance prices, not Vantage's. No spread is charged unless `spread=` is given.
- The bars start fresh on 1 April, as in the EA with `InpWarmupBars=0`.
- `conv.py` adds test hooks (delay, spread, tick fills, coin flip). All are off by default.

## Run it

    python3 conv.py && g++ -O2 -std=c++17 -o sim main.cpp && g++ -O2 -o tick tick.cpp
    unzip -p BTCUSDT-aggTrades-2026-04.zip | ./tick 1 5 0 > btc.bin      # last argument 1 = gold hours
    ./sim btc.bin 300 tv InpSigMode=1
    ./sim btc.bin 300 real realfill=1 delay=100 spread=10 InpSigMode=1

Any EA input can be given as `Name=value` (enums as numbers). Files:
`https://data.binance.vision/data/spot/monthly/aggTrades/BTCUSDT/` and
`https://data.binance.vision/data/futures/um/monthly/aggTrades/XAUUSDT/`.
`mirrorGross` / `mirrorNet` in the output are what one unit per trade earns when the position is only copied at each bar
close, as `MirrorToMT5()` does.
