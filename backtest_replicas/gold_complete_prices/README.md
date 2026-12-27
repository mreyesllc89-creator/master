# Gold prices without the gap

The scripts behind the gold (XAUUSD) results on the strategy pages since December 2026. What changed against the first version is in [GOLD_COMPLETE_PRICES.md](../../GOLD_COMPLETE_PRICES.md). Scripts and small result tables only: the prices belong to their sources and are not part of this repository.

## Where the prices come from

| Source | Used for | What to know |
|---|---|---|
| [FX-Data/fx-data-xauusd-ds](https://github.com/FX-Data/fx-data-xauusd-ds), a branch per year | Dukascopy ticks, May 2011 to June 2018 | Times in UTC. No file for the hour from 00:00 to 01:00 UTC on any day. Second column = bid, third = ask; the files of 2017 and 2018 hold price / 100 |
| [parshant65-lang/gold-xauusd-1m-2010-2014-historical-data](https://github.com/parshant65-lang/gold-xauusd-1m-2010-2014-historical-data) and [2015-2019](https://github.com/parshant65-lang/gold-xauusd-1m-2015-2019-historical-data) | 1-minute candles for every hour that has no tick | Times are Athens time (Berlin time before 8 May 2011). It has a volume column |

Over the tested window (2 January 2017 to 19 June 2018) that fills 374 hours, 22,440 minutes, all of them from 00:00 to 01:00 UTC. The complete prices are the same, minute for minute, as those of the yearly gold test (`gold_4h_yearly_test/`), whose loader fills the hour from the same second source.

**Volume of the filled hour.** ApexForge, Danny Phantom and GVLiveV2 read volume; here that is the number of ticks per minute. The second source counts differently, so its volume is multiplied by the ratio between the two (ticks / volume of the second source) in the two hours before and the two hours after. Tried on 3,620 hours where both are known, the total of an hour is off by +0.7% in the middle case, and by -24% to +33% for the middle 80% of the hours. The other strategies, HRD included, do not read volume.

## Steps

Python 3 with numpy, pandas, numba and pyarrow, plus git. About 1.6 GB of downloads.

```bash
./fetch.sh repos
```

```bash
mkdir -p minutes sets; for y in 2011 2012 2013 2014 2015 2016 2017 2018; do python3 -I ticks_to_minutes.py repos/ticks_$y minutes/$y.parquet 4; done
```

```bash
python3 -I archive_to_minutes.py minutes/archive.parquet repos/arc_2010_2014 repos/arc_2015_2019
```

```bash
python3 -I price_sets.py minutes sets
```

```bash
./work_folder.sh sets/complete .. python3
```

After that `sets/complete` is a folder like the one the older scripts were written for: every `run_*.py`, `sweep*.py` and `calib_*.py` in it runs on the complete prices, for example `python3 -I run_inv_xpw.py XAU 240` or `python3 -I calib_xpw.py XAU 240 --workers 1`. `jobs.sh` runs a list of such commands several at a time.

| File | What it does |
|---|---|
| `fetch.sh` | Fetches the price repositories (public, no login) |
| `ticks_to_minutes.py` | One year of tick files to 1-minute candles of both price columns, with the number of ticks |
| `archive_to_minutes.py` | The second source to one file with UTC times |
| `price_sets.py` | Three price sets: `first` (as the first version had them), `bid` (the same minutes, bid instead of ask) and `complete` |
| `work_folder.sh` | A work folder with the replicas and all candles for one price set |
| `moved_prices.py` | Candles from prices in which every minute is moved by about 10 cents at random |
| `single_settings.py` | Scores a list of settings as the calibrations do: for the runs on moved prices, and with two dates for other years than the tested ones |
| `trailing_singles.py` | The same for single settings of the trailing sweeps |
| `amvi_published_file.py` | The published AMVI gold 15m file with its own inputs, and the same trades at the size of its risk-sized copies |
| `jobs.sh` | Runs a list of commands, several at a time |

| Result table in `results/` | What is in it |
|---|---|
| `defaults_by_price_set.csv` | Every strategy at its default settings: timeframe, direction, filter off and on, on the three price sets |
| `defaults_moved_prices.csv` | The same on the 24 price sets with moved prices: lowest, median and highest result |
| `calibration_bests_moved_prices.csv` | The best gold settings of the calibrations, and the ones the rule would pick, on the 24 moved price sets |
| `trailing_bests_moved_prices.csv` | The best gold settings of the trailing sweeps on the 24 moved price sets |
| `time_search_moved_prices.csv` | The best gold settings of the time search on the 24 moved price sets |

Every setting of the calibrations and sweeps is in the `.csv.gz` files next to the strategy pages, on the complete prices.

**One process per price set.** `fgf.py` and `fgds.py` remember candles between runs of one process. A second price set in the same process silently gets the candles of the first. That is why every price set has its own folder and its own processes here.

**Never copy a finished work folder.** Several of the older scripts (`xpw.py`, `run_tf.py`, `build_bars.py` and `build_vol.py` among them) have their folder's path written inside, and `work_folder.sh` sets it. In a copied folder they would go on reading the candles of the original, without a warning. Make a new folder with `work_folder.sh` instead.
