# fgft: the search of the direction filter's time settings (Stage A)

The code behind [FGF_TIME_SEARCH.md](../../FGF_TIME_SEARCH.md): the filter timeframe, the zone timeframes, "Permission lasts" and "Check price on" of the FlashGold Direction Filter, searched on all ten strategy replicas of this folder for BTCUSD and XAUUSD at 15m / 1h / 4h, with the same selection rule as the calibration (`../calib_analyze.py`, unchanged), a paired comparison with the filter off, the inverted direction as the null, two independent sceptics and an out-of-time year on Binance. Code and notes only: no market data, no result files.

Everything was written for one work directory, called `$W` below, that holds the verified replica modules of [backtest_replicas](../README.md) (`fgf.py`, `<host>.py`, `engine.py`, `sweep_core.py`, `calib_<host>.py`, `calib_analyze.py`, `build_bars.py`), the bar files under `$W/data/` and the outputs under `$W/out/`. The runner lives in `$W/fgft/`, the ten wrappers at `$W/calib_fgft_<host>.py` (beside `calib_analyze.py`, which imports them by that name). Several scripts carry that directory's path; point it at your own folder. Python 3 with numpy, pandas, numba, pyarrow; everything runs with `python3 -I`.

## What is here

| File | What it is |
|---|---|
| `calib_fgft.py` | The Stage A runner: the grid (294 filter settings x direction x blocked-close), the permissions cache shared by every strategy of a cell, the host drivers, the sweep with 2 workers, `--one` (one setting as JSON) and `--estimate` |
| `wrappers/calib_fgft_<host>.py` | Ten thin wrappers with the host fixed, so that `calib_analyze.py fgft_<host>` can import `DIMS` / `DEFAULT_P` and call `--one` for the stressed-cost and TradingView views (they sit in `$W`, not in `$W/fgft`) |
| `calib_fgft_tests.py` | The 14 tests of the runner (grid, filter params reach the filter, default rows equal the calibration rows to 1e-9, `--one` equals the sweep, 1 worker equals 2, mutation of the filter timeframe changes every host, durations permit fewer candles, timing estimate, the driver) |
| `run_stage_a.sh` | The resumable driver: every cell of every host with `--workers 2`, progress lines, skips finished cells, continues after a failed cell |
| `fgft_analyze.py` | The analysis: rule C through the unchanged `calib_analyze.py`, value added over filter off, the marginal tables and their nulls, the best setting per cell, the Binance out-of-time runs; writes `out/fgft_summary.json` and `out/fgft_tables.md` |
| `analysis/run_rulec.sh`, `analysis/probe_warmup.py`, `analysis/inspect.py` | Rule C one host at a time; the warm-up probe that found the AMVI and XPW S2 / S3 start dates on Binance; a parquet inspector |
| `analysis/report_tables.py` | Builds the plain-language tables of FGF_TIME_SEARCH.md from `fgft_summary.json` and the sceptics' JSON outputs |
| `scout/build_btcb.py` | Builds the out-of-time pair `BTCB` (Binance BTCUSDT 5-minute candles from `crypto_lab/data/BTCUSDT_5m.parquet`) in the column contract of `build_bars.py`: `BTCB_<tf>.parquet` for 5, 15, 30, 60, 120, 240, D, W, M, `BTCB_1.parquet` = the 5-minute rows (so the Bar Magnifier steps through 5-minute candles) and the volume files |
| `scout/run_btcb_fgds.py`, `scout/perm_timing.py`, `scout/host_timing.py` | The scout's feasibility run of one strategy on BTCB and its timing samples |
| `sceptics/statistics/s1_summaries.py`, `s2_sims.py`, `s3_more.py` | The statistics sceptic: permutation nulls, hold-out accounting, twin pairs, per-trade statistics, Binance twins and neighbours, direction-restricted hold-outs |
| `sceptics/mechanics/*.py` | The mechanics sceptic: the one-step neighbours of every pick (`pull.py`), the share of filter signals visible when the permission is shorter than the chart candle (`chk_candles.py`), the gold daily session and weekend expiry (`chk_xau_d.py`), the in-sample re-runs on both paths and stressed costs (`insample_paths.py`), the strategy's own inputs moved (`host_neighbours.py`), the Binance sub-bar tables (`chk_btcb_sub.py`), direction by filter timeframe (`dirflip.py`), the join (`assemble.py`) |
| `review/*.py` | The adversarial review of the runner before the compute run (Tick against Candle close and Candle open in the filter's frames, `--one` against the rows, two cells re-run) |
| `watch/verify_outputs.py` | Opens every output parquet and checks the row counts and the metadata after the run |
| `notes.md` | Every interpretation and decision of the runner, the analysis and the report; the thinning rule (nothing was thinned); the review's findings and fixes |

## Run commands

```
# 1. the out-of-time pair (once)
python3 -I $W/fgft/scout/build_btcb.py

# 2. the tests (XAU 240 cells, about 2.5 minutes)
python3 -I $W/fgft/calib_fgft_tests.py -v

# 3. one cell, or everything
python3 -I $W/fgft/calib_fgft.py hrd XAU 240 --workers 2
bash $W/fgft/run_stage_a.sh                      # all 10 hosts x BTC / XAU x 15 60 240; resumable
FGFT_ONLY="fgds XAU 240" bash $W/fgft/run_stage_a.sh   # one cell

# 4. one setting as JSON (what calib_analyze.py calls through the wrappers)
python3 -I $W/calib_fgft_amvi.py --one BTC 60 '{"fgfOn": true, "fgfTf": "15", "zoneMode": "off", "fgfLast": "Candles", "lastLen": 1, "fgfCheck": "Tick", "inv": false}' --path mag --cost ours

# 5. the analysis (rule C for every host, value added, marginals, bests, Binance), 1 process
python3 -I $W/fgft/fgft_analyze.py              # --reuse-rulec to keep existing out/calib_rule_fgft_<host>.json

# 6. verification of the outputs
python3 -I $W/fgft/watch/verify_outputs.py
```

Outputs: `$W/out/calib_fgft_<host>_<PAIR>_<TF>.parquet` (one row per setting; `p_<dim>` columns, the resolved filter inputs, the permitted shares, every summary field; metadata `calib` with the sha256 below), `$W/out/calib_fgft_<host>_dims.json`, `$W/out/calib_rule_fgft_<host>.json` (rule C), `$W/out/fgft_summary.json`, `$W/out/fgft_tables.md`; the permissions cache under `$W/fgft/perm_cache/`.

## The run (2026-12-17, 2 workers, shared 4-CPU machine)

60 cells, 45,984 rows, 0 failed, nothing thinned. 59 cells in 7 min 45 s of wall time (465 s) plus the 4 s smoke-test cell (fgds XAU 240) run earlier: 469 s of cell time; estimate before the run 525 s. Seconds per cell from `progress.txt`:

| host | BTC 15 | BTC 60 | BTC 240 | XAU 15 | XAU 60 | XAU 240 | rows per cell | columns |
|---|---|---|---|---|---|---|---|---|
| xpw | 13 | 13 | 12 | 18 | 12 | 8 | 1178 | 50 |
| xpw23 | 18 | 9 | 6 | 9 | 6 | 4 | 590 | 76 |
| apex | 12 | 6 | 4 | 8 | 5 | 3 | 1178 | 51 |
| hrd | 7 | 4 | 4 | 5 | 4 | 3 | 1178 | 52 |
| danny | 14 | 7 | 5 | 8 | 5 | 5 | 590 | 61 |
| gvl | 17 | 13 | 12 | 10 | 8 | 7 | 590 | 79 |
| fgds | 9 | 12 | 10 | 11 | 7 | 4 | 590 | 70 |
| amvi | 14 | 11 | 10 | 7 | 5 | 6 | 590 | 67 |
| fgv5 | 13 | 6 | 6 | 6 | 4 | 4 | 590 | 89 |
| trsi | 6 | 3 | 2 | 4 | 2 | 3 | 590 | 55 |

## sha256 of the modules that produced the rows

Recorded in the `calib` metadata of every output parquet and checked against the files in `$W` after the run (all equal). Every `<host>.py`, `engine.py`, `sweep_core.py`, `calib_<host>.py` and `calib_analyze.py` below is byte-identical to the copy in [backtest_replicas](../README.md). `fgf.py` is not: the work directory's copy carries one added input, `fgfPreClose` (default False; it was never switched on in this search, so with it off the two files run the same code). The repository copy's sha256 is `e3df586a0fa8e3cf19d2250b29dfc1280edc3b5e11121d8e423b6547d778e1ba`; the whole difference, work-directory copy against repository copy, is:

```
41a42
>     fgfPreClose=False,   # 1/C v3: judge a closed chart candle 1 ms before its close when filter TF <= chart TF (Pine: fgfPreClose)
562a564,565
>     if P['fgfPreClose'] and not at_open and tf_seconds(ftf) <= tf_seconds(chart_tf):
>         clock_c = t_close - 0.001            # 1/C v3: nz(time_close, time) - 1 ms
```

| File | sha256 |
|---|---|
| `fgf.py` (the filter, work-directory copy; see the note above) | `55797d1f5461e2adf2dfdf636cf9551c5c6b93ec6ba1feab8e285ef348ce8adf` |
| `xpw.py` | `3c35efece366b2157e5407e085cfd7df1d3925f6bf432090f5f440803f2cf220` |
| `engine.py` (xpw orders) | `e956ffbd7b0a6816ba88c9bcf269dcc3c4082c5f6c53ee75f5e915f0bd7bce5f` |
| `sweep_core.py` (xpw sweeps, money model) | `92b603b96750a907a15f5824389dc85805e6ec42d471254b1368da254bc896b3` |
| `xpw23.py` | `a55af554b455ff2dbd1880ecc57e97de278cb8b6f7d67985d3fe36d78b6a0e36` |
| `apex.py` | `030a9c92a92004538773db44d468b7c8707e626927e53019f83124751bda8792` |
| `hrd.py` | `6dd2db90a796adc9d1ea85e3cd5c72e9d9494743a77df8f0a5ce5d40de05f195` |
| `danny.py` | `957bd344b1313a8061feed7dd5740aa97cea1693d4a7f97894ddfc0c1332bfca` |
| `gvl.py` | `47791e15af4e610207fb2d41862f32f8d28081dd298e468c29644dc218866341` |
| `fgds.py` | `289df2c27abe0145affa5883b04d43ffa0c93a2a99a7c8ef4e924cf1268c466f` |
| `amvi.py` | `6ee6c2b2a12d2c0f492a2c1788bb05df771289372935fc35d7b513c67c741e6a` |
| `fgv5.py` | `7a82b6457dc3eed58813ad3aa82735ca4c90879148a01f99ca412e03f484f8be` |
| `trsi.py` | `250e5f3fd5578839b67449c5bfa503d3b823c220adec43d2c5e4b4d293b5acbd` |
| `calib_xpw.py` | `1bc103850bacbd458a2e1d6591ddc2830179500dcd0762bf3a13f7e1fa70fcf8` |
| `calib_xpw23.py` | `56a86b59c6429bfa5c225628040c9868ce5955bf290fbac8922325d24fb5f470` |
| `calib_apex.py` | `c74663c501b9ce6c468651f5f2947ce4297d3ba2ac1652e8f2d16d827678754a` |
| `calib_hrd.py` | `c09545b4712e9f18075d4d2b35216a3db9f6a82a0624b5f297c5e36fc8e0f6ab` |
| `calib_danny.py` | `ed25214b0a52607506ce3d0684864e2beb0e899d2dd50f425a0f7f5d636a0369` |
| `calib_gvl.py` | `6abcd748e06180153135a1102d582c683ee1286c98994c74d2484690c4350d41` |
| `calib_fgds.py` | `17030af8ea3276d802c47f35e6706768ed2d5ff8b630930d786ae5de8be747c2` |
| `calib_amvi.py` | `67081c71d3ebac5f879010f10ce4bf4d7766268898d81704e08f0245dc8ed673` |
| `calib_fgv5.py` | `cd261773374b79f51b17116b93d974311a16653baec963009c20061380df7fdc` |
| `calib_trsi.py` | `b0e5eb39f154aa14db5489843a54dc07dbd9492dab8fed60f2994592413917c8` |
| `calib_analyze.py` (rule C, unchanged) | `ceb14961c1106df6c817829b35034889c8578c2aa19067ea0854f2775f17525d` |
| `fgft/calib_fgft.py` (this runner) | `ff95a11347116416086ed371cb706df2c2d83c6c4a52e9c8de6cdbed64c7de75` |
| `fgft/calib_fgft_tests.py` | `348ac27ec33bfc89e65952b8b1239dad046125291c01768750ee9d3ddb4b819d` |
| `fgft/fgft_analyze.py` | `a51edc70c7c52380bd3a4eaace46c9b25cd3e3f5cddceb17fc00048040c38389` |
| `fgft/run_stage_a.sh` | `2f4aaeb883c28bbe3d056109f9e3b8d7428c9b438d6013bb0a3bf7d254e89e6f` |
| `fgft/scout/build_btcb.py` | `af98bdf212b493257cdb1e58d1ab0ee61475eb094f4bfe1be18c9d928401e55f` |

The ten wrappers import the runner and hold no logic of their own; their hashes are in `notes.md`.

## Things to know before re-running

- The canonical modules were never edited. The runner wraps `fgf.fgf_permissions` in its own process with a cache; the analysis registers the pair `BTCB` (window, cost model, floors, exchange time zone) on the imported modules at run time. For a Stage B these registrations belong in `calib_fgft.register_pair`, because the plain CLI `--one` on BTCB fails for six hosts and scores xpw with the wrong cost model (see `notes.md`).
- "Tick" and "Candle close" are one code path on closed history candles: half of the 294 filter settings repeat the other half. "Candle open" differs and was not searched.
- The driver skips a cell whose output exists; delete the parquet to re-run it.
- Nothing here was compiled or run in TradingView.
