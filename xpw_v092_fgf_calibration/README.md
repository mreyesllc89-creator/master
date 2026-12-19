# XPW v0.9.2 + FlashGold EA input calibration

Calibration of `XPW_ShapeMap_v092_FGF_EA` inputs for XAUUSD and BTCUSD across
M1, M5, M15, M30, H1 and H4, produced 2026-11-06 from the
`XPW_v092_FGF_LATEST_20261105.zip` source handoff.

- `CALIBRATION_REPORT.md` - method, results, caveats.
- `presets/` - complete 157-input `.set` files for the combinations that were
  profitable in-sample, out-of-sample and under 2x trading costs. Live gates
  stay disabled (`EnableTrading=false`, `FenceAllowExecution=false`).
- `data/` - search summary, accepted presets table, and every evaluated
  candidate's metrics per symbol/timeframe.
- `tools/` - the Python/numba replica of the EA logic and the search scripts
  (see the report's "Reproduce" section).

These are backtest results from a Python port of the EA's decision logic on
Binance 1-minute history (PAXG as the gold proxy), not MT5 Strategy Tester or
broker results. Re-test in MT5 with real tick data before relying on any preset.

## Run 2 (2026-11-13)

`run2_20261113/` holds a second, wider calibration: every entry style and trade
direction searched separately (about 207,000 combinations), stricter acceptance,
and a check on 12 days of data published after run 1.

- `run2_20261113/CALIBRATION_REPORT.md` - results, what changed, caveats.
- `run2_20261113/TOP20.md` and `top20/` - ten gold and ten BTC presets across timeframes.
- `run2_20261113/presets/` - up to three presets per symbol and timeframe.
- `run2_20261113/data/` - tables, including how the run-1 presets did on the unseen days.

## Using your broker's own data (closest to real trading)

Runs 1 and 2 used Binance data as a stand-in (PAX Gold for XAUUSD). The tools now also read your
broker's MetaTrader 5 history, with the broker's real spread for every minute and its own costs.

1. In MT5 on your broker (demo is fine): View > Symbols (Ctrl+U), pick `XAUUSD-ECNc` / `BTCUSD.c`.
   - Ticks tab: set the dates, Request, Export Ticks (best).
   - Bars tab: M1, set the dates, Request, Export Bars (smaller; one spread value per minute).
2. Import: `python3 tools/xpw_mt5_import.py XAUUSD <exported files...> --point 0.01`
   This writes `data/broker/XAUUSD_1m.npz`, an import summary, and `XAUUSD_spec.json`.
3. Fill in `data/broker/XAUUSD_spec.json` from Market Watch > right-click > Specification:
   contract size, commission per lot (open plus close) and the account currency (USD or USC).
4. Run any tool with `XPW_SOURCE=broker` to use the broker data.

`tools/test_broker_import.py` tests the import and the broker source on synthetic MT5-format files.
Swaps are recorded in the spec file but not modeled yet. The search windows were set for the
Binance history and will be adapted to whatever span your broker's history covers.
