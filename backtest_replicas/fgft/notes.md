# fgft notes — Stage A runner (calib_fgft.py), every interpretation and decision

Revised after the adversarial review of the runner (section "Review fixes" at the end lists every finding, what was
changed and what was not).

Work dir `$W` = /tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt.
Spec: /tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/forward_build/FGFT_SPEC.md sections 2-4.

## Files
- `$W/fgft/calib_fgft.py` — the runner (grid, permissions cache, host drivers, sweep, --one, --estimate).
  `python3 -I $W/fgft/calib_fgft.py HOST PAIR TF [TF ...] [--workers 2] [--out-dir DIR]`;
  `... --one HOST PAIR TF '<json>' [--path tv|mag] [--cost tv|ours|stress] [--off-grid] [--no-cache]`;
  `... --estimate HOST PAIR TF [--sample 12]` (one process, writes nothing but the permissions cache).
- `$W/calib_fgft_<host>.py` (10) — thin wrappers with HOST fixed; expose STRATEGY, DIMS, DEFAULT_P (= DEFAULT),
  normalize, grid, row_of, one, main, so that `calib_analyze.py fgft_<host>` imports them and calls
  `calib_fgft_<host>.py --one PAIR TF '<json>' --path --cost`.
- `$W/fgft/perm_cache/<PAIR>_<TF>/<hash>.parquet` — one reduced `fgf.fgf_permissions` frame per (pair, chart TF,
  start, end, full filter params); `index.jsonl` lists them (file, key, rows, buy / sell / open shares).
- `$W/fgft/calib_fgft_tests.py` — tests 1-7 of spec section 4 (+ 1b filter params, 2b resolved inputs, 6b
  perm-cache equality). Run with `python3 -I $W/fgft/calib_fgft_tests.py -v` (from any directory; a test class or
  test name may follow). The form `python3 -I -m unittest <absolute path>` named in the task cannot import the
  file under -I: unittest turns a path into a module name only relative to the current directory, and -I keeps
  that directory off sys.path (tried from /, from $W and from $W/fgft: "No module named ..." each time); the
  script form runs the same unittest classes. Logs: `$W/fgft/logs/tests_final.log` (the build), `tests_fix1.log`
  (after the review fixes; 14 tests, see "Test results").
- `$W/fgft/run_stage_a.sh` — the resumable Stage A driver (`bash run_stage_a.sh [HOST ...]`): every cell of
  every host sequentially with `--workers 2`, log per cell in `$W/fgft/logs/<host>_<PAIR>_<TF>.log`, lines
  `DONE host PAIR TF seconds` (and SKIP / RUN / FAIL / START / ALL DONE) appended to `$W/fgft/progress.txt`,
  skips a cell whose output parquet exists and is non-empty. A failed cell (exit code not 0, or no output) is
  logged `FAIL host PAIR TF rc=.. after ..s: see <log>` and the run CONTINUES with the next cell; the exit code is
  1 at the end when any cell failed ("ALL DONE ... with N FAILED cell(s): ..."); re-running the script skips the
  done cells and re-runs the failed ones. `FGFT_ONLY="host PAIR TF"` limits a run to one cell (the smoke test;
  a re-run of one cell), `FGFT_W=dir` points it at another work dir (the tests use a mirror with a fake runner).
- Outputs: `$W/out/calib_fgft_<host>_<PAIR>_<TF>.parquet`, `$W/out/calib_fgft_<host>_dims.json` (written to a
  temporary name then renamed). Smoke-test outputs of the build went to `$W/fgft/out/` (not read by anything);
  the driver smoke test after the review fixes wrote the REAL fgds XAU 240 cell to `$W/out/` (see "Review fixes").
- No `<host>_fgft.py` module copies were needed: the scout proved that every host forwards filter params given to
  `prepare` to `fgf.fgf_permissions` (xpw needs the runner-level perm injection, see below; gvl needs fgfOn True).
  Verified again here: test 5 (mutation) passes on every host, and test 2 shows every host's default / inverted /
  filter-off rows equal to its own calibration rows to 1e-9.

## Output columns
`p_<dim>` for the eight dimensions (null = unused); then the filter inputs the composite dimensions resolve to:
fgfParentTf, fgfZTf1, fgfZTf2, fgfZTf3, fgfUseZones, fgfMinutes, fgfBars (null on the control rows); then
perm_buy_share / perm_sell_share = share of the window's chart bars on which the HOST's own permission arrays allow
a long / a short (xpw: the injected fgf buyOk / sellOk, NaN on its control rows where it has none; hrd / danny /
gvl / fgv5 / xpw23 / fgds: their buy_ok / sell_ok (all True on the control rows of hosts whose filter-off state
permits everything); amvi: dirUp / dirDn (exclusive sides); trsi: buy_ok only, sell NaN); floor_ok (the host's
own floor rule where it has one: xpw23 trailing distance vs the 1-minute noise floor, gvl / fgds / fgv5 cell
floors, amvi per row; True elsewhere); then every scalar field of the host's summary, in the host's order
(xpw 32, xpw23 58, apex 33, hrd 34, danny 43, gvl 61, fgds 52, amvi 49, fgv5 71 (R-scored), trsi 37 fields,
counted in the review's XAU 240 and BTC 240 outputs (the same on both cells); text fields dropped: trsi pair / tf /
path / cost / rsiFlat (5), recorded in the file metadata `dropped_fields`).
The key-value metadata `calib` of the parquet holds strategy, host, pair, tf, path, cost, settings, window, the
host default setting and its sizing, the fixed filter inputs, the thinning, the sha256 of fgf.py, the host
module, its calib runner and calib_fgft.py as imported, and `data_files` = [name, size, mtime_ns] of the pair's bar
files under $W/data that fgf can read (the data signature of the permissions cache, below).

## The grid (per host, spec section 3)
Dimensions (DIMS order): fgfOn {True, False} | fgfTf {5, 15, 30, 60, 120, 240, D} (ordinal; strings) |
zoneMode {follow, default, off} | fgfLast {Until next signal, Minutes, Candles} | lastLen {1, 3, 10, 60, 240, 1440}
(ordinal; Minutes rows use 60 / 240 / 1440, Candles rows 1 / 3 / 10, None with Until next signal) |
fgfCheck {Tick, Candle close} | inv {False, True} | blkClose {True, False} (hosts xpw, apex, hrd; the dimension is
present but empty (values []) and always None for the seven hosts without a blocked-signal close).
Filter settings = 7 x 3 x 7 x 2 = 294. Rows = 294 x 2 x 2 + 2 = 1178 (blk hosts) or 294 x 2 + 2 = 590.
Row order: the two filter-off control rows first (inv False, True), then for each filter setting (product in DIMS
order) its (inv x blkClose) rows. The same in every cell and the same whatever the worker count.
Control rows: fgfOn False, every filter dimension None and blkClose None (as the existing runners list them), so
rule C's neighbour logic sees them as a neighbour of every filter-on row with the same inv.

### Interpretations
1. **zoneMode "off" is listed once per fgfTf, with the parent at the file default (60); no effect of the parent
   was found on the data.** fgf.py `_signal_arm` reads `parent_side` in the raw signal condition
   (`raw_buy = tz_buy and (not use_burst or burst_buy or parent_side == 1)`) whatever fgfUseZones is, so in the
   code the parent COULD matter with the zones off. Checked (review, reproduced here with
   `$W/fgft/review/chk_fgf.py XAU 240` and `BTC 60`): with fgfUseZones False, changing the parent (60 -> 240 for
   fgfTf 15 / 60, D -> 15 for D) and all three zone timeframes gives byte-identical permission frames for every
   fgfTf tried, on both cells ("off with other parent identical: True" x 6). The earlier wording "off is NOT
   independent of the parent" was a reading of the code, not an observation; corrected in DIMS (doc of zoneMode)
   too. Decision unchanged: "off" = fgfUseZones False with parent and zones at the FILE defaults (fgfParentTf "60",
   zones 60 / 120 / 240) — what a user gets by unticking "Use zones" in the Pine and touching nothing else.
2. zoneMode "follow" = parent T, zones T / 2T / 4T; for "D": D / W / M (the fgds coupling). "default" = parent 60,
   zones 60 / 120 / 240 whatever T. For fgfTf "60", "follow" and "default" coincide (identical permissions,
   identical rows): rule C counts identical results once; the duplicate is kept so the grid stays a product.
3. **Stage A CANNOT tell fgfCheck "Tick" from "Candle close": the dimension carries no information.** fgf.py runs
   the same code path for both on closed history bars (`at_open = check == 'Candle open'` at fgf.py:562; clock =
   t_close, value = close at :603; the Pine differs only on a live bar). Every "Candle close" row is a
   byte-identical copy of its "Tick" row: 0 of 588 (xpw / apex / hrd) and 0 of 294 (the other seven) pairs differ
   on XAU 240 and BTC 240 (review); test 1c now asserts it for every host on XAU 240 and in the filter's frames.
   Consequences: half of the 294 filter settings are duplicates, rule C counts identical results once (its
   duplicate-signature drop) and a "fgfCheck" neighbour never counts. The dimension is kept because the spec's
   Stage A grid names it; the duplicate rows are COMPUTED, not copied (every row goes through the same code path
   as `--one`; the cost is about half of a run of 0.1-0.2 h, see Timing). "Candle open" (clock = t_open, value =
   open) IS modelled on closed bars by fgf.py and gives other permissions (XAU 240 buy share at fgfTf 15: Tick
   0.4537 vs Candle open 0.4595; BTC 60 fgfTf 60: 0.4279 vs 0.3820; test 1c asserts the difference); the spec's
   reason for leaving it out ("differs from Tick only inside the candle") does not hold on history, and the
   earlier note "not representable on closed bars either" was wrong. Replacing "Candle close" by "Candle open"
   (grid still 294, 147 settings with real information) is a SPEC decision for the orchestrator, not taken here;
   it is a one-line change (`CHECKS` in calib_fgft.py) and `fgf._params` accepts the value. The report must say
   that Stage A searched one check mode, not two.
4. fgfLast "Minutes N": fgfMinutes = N; "Candles N": fgfBars = N; the other duration input stays at the file
   default (fgfMinutes 60 / fgfBars 1) so the filter params of a setting are always the same 11 keys:
   fgfOn, fgfTf, fgfParentTf, fgfZTf1, fgfZTf2, fgfZTf3, fgfUseZones, fgfLast, fgfMinutes, fgfBars, fgfCheck.
   Everything else of the filter stays at fgf.DEFAULTS (band 0.25 ATR, against on, burst 0.5, level Entry price,
   both sides allowed, fgfPreClose False, fgfHtfClosed True).
5. Host side: every non-filter input at the host's calibration DEFAULT_P (the same sizing decisions as its
   calib_<host>.py): xpw = SCRIPT_DEFAULT through normalize(off_grid) with trailUnit 'price' (DEFAULT_P is None
   there), xpw23 FIXED_X (Fixed 0.1, additive halves), apex / hrd / amvi / trsi the file's own sizing, danny
   SCALE_FREE + varRollback True, gvl SCALE_FREE + tvMargin 0, fgds SCALE_FREE, fgv5 GRID_SIZING 'script' with the
   R-based scoring of calib_fgv5 (net_pct / h1r_pct / h2r_pct := net_r / h1_r / h2_r; money in *_money).
6. gvl: the file default is fgfOn False (every permission True; the scout measured 741 == 741 trades). The
   filter rows run with fgfOn True (= calib_gvl's filter-on default rows); the control rows are the file default.
7. fgds and amvi with fgfOn False take no trade (fgds: no trigger; amvi: amviDirUp / amviDirDn start with
   "fgfOn and"): their control rows have 0 trades, by construction of those scripts.
8. danny: signalDirection stays at its file default (the inverted older option, calib_danny DEFAULT_P) on the
   filter rows and is None on the control rows, exactly as calib_danny's grid lists it.
9. trsi is long-only: perm_sell_share is NaN; its own direction input inv opens shorts on the buy signals.
10. The direction dimension is named `inv` (calib_analyze DIR_NAMES) for every host.
11. The `--one` output is strict JSON: NaN AND +-inf -> null (the parquet keeps NaN and inf; pf is inf on a row
    without a losing trade, e.g. 36 of 1178 hrd XAU 240 rows); before the review fix `--one` printed Python's
    non-standard `Infinity` (test 3b). calib_analyze reads --one with Python's json (accepts both) and maps a
    non-finite pf to None itself. `--one` of a control row takes just
    {"fgfOn": false, "inv": ...}; unused dimensions given are set to None, an unknown key or an off-grid value is
    refused (exit 2) unless --off-grid.
12. Every output row is computed with the same code path as `--one` (prepare the filter setting, run the row);
    the sweep only shares the host's signal arrays, sub-bar table and the permissions cache between settings.

## Permissions cache
`fgf.fgf_permissions` is wrapped IN THE RUNNER PROCESS (the canonical fgf.py is not edited): the wrapper keys on
(pair, chart TF name, start, end, the full fgf._params dict) and stores the columns the hosts read — t_close,
buyOk, sellOk, open_, sigOk, sigDir, newSig, level — with the frame's RangeIndex. The returned frame holds those
columns only, from the cache AND from a fresh computation, so a host reading another column fails loudly in both
paths (none does: xpw/xpw23/apex/hrd/danny/gvl/fgv5/trsi read buyOk / sellOk (apex also t_close), fgds reads the
seven). fgds calls the filter from ONE chart bar before the window (its own start), so it has its own cache entry
per setting. The parquet metadata holds the key, the sha256 of fgf.py and `data_sig` = [name, size, mtime_ns] of
every existing `$W/data/<PAIR>_<tf>.parquet` for tf in 1, 5, 15, 30, 60, 120, 240, D, W, M (the files fgf._bars can
read for the pair); a mismatch of any of the three recomputes and rewrites the frame, so a rebuilt pair (BTCB is
scout-built and may be rebuilt) is never served stale (review finding 5; test 6c). The cache path is unchanged
(the signature is checked, not hashed into the name), so the frames written before the fix are simply recomputed
on first use (about 3 s per XAU 240 cell, 17.6 s measured for BTC 15). Tests 6b / 6c compare cached frames with
the real function and check the rejection. `--one --no-cache` bypasses the cache.

## Parallelism / memory
Per cell: the parent (1) builds the 294 permission frames into the cache (sequential, in fgf's filter-series
order, dropping fgf._FILTER between series), (2) warms the host (signal arrays, sub-bar table, kernels, the
two control rows), (3) forks at most 2 workers; each worker prepares ONE filter setting at a time (cache hits),
runs its inv x blk rows, drops the prepared input and the host's per-setting permission caches (hrd._PERM,
danny._PERM, fgv5._PERM, gvl._PERM, apex._CACHE 'perm' entries). Rows are assembled in grid order.
gc.collect() runs every GC_EVERY = 25 settings in a worker, not after every setting as in the build: a collection
costs 0.05-0.09 s in these processes (measured 0.047-0.092 s) and per setting it was 3-4x the host's own work on
the small cells (review finding 2). Measured on this machine with 2 workers, run phase only: hrd XAU 240
5.9 / 5.5 s -> 1.7 / 1.6 s, xpw BTC 15 12.1 s -> 3.4 / 3.6 s ($W/fgft/fix1/time_cell.jsonl). Worker memory is
unchanged (xpw BTC 15 children max RSS 840 MB before, 793 MB after; parent 1.76 / 1.74 GB): a worker holds one
prepared setting at a time and numpy arrays are freed by reference counting.

## Thinning
Rule (spec test 7): if the whole Stage A (10 hosts x 6 cells, permissions included) exceeds 4 hours with 2
workers, drop fgfTf "5", then "Minutes 60", then zoneMode "default". THIN is a module constant of calib_fgft.py;
whatever is dropped is recorded in DIMS ('thinned' key), in the parquet metadata ('thinned') and here.
**Result: nothing thinned** (THIN = ()); the estimate is 0.15 h (0.13 h in the build), far below 4 h (next section). Grid: 294 filter
settings; 1178 rows per cell for xpw / apex / hrd, 590 for the other seven; Stage A = 3 x 6 x 1178 + 7 x 6 x 590
= 45,984 rows (stage_a_estimate.json `stage_a_rows`).

## Timing (estimate; $W/fgft/out/stage_a_estimate.json, written by test 7 of the test run after the review fixes)
Method: per host, 6 random filter settings timed in ONE process on BTC 15 (70,058 chart bars) and XAU 240
(2,246 bars) after the real preparation, through the WHOLE per-setting path of the sweep (prepare, echo check,
permission shares, its inv x blk rows, the host's per-setting caches dropped, the values gathered) plus the gc
share (one gc.collect per 25 settings; a collection measured 0.065-0.109 s on BTC 15); the per-setting time and
the warm-up are interpolated linearly in chart bars for the other four cells; run time of a host-cell = 294 x
per-setting time / 2 workers + warm-up + 1.9 s process start; the permissions cache of a cell = 294 x the time of
a cold fgf call (3 timed per sample cell: 0.058 s BTC 15, 0.029 s XAU 240), twice (fgds asks for its own window).
Calibration (new): every host's FULL XAU 240 cell is measured in the test process with 2 workers (the `cell()`
runs of the tests) and divided by its estimate; the ratio (floor 1) scales the host's warm-up + run time in every
cell — it covers what a one-process sample cannot see (fork / pool / assembly overhead, the scaling of 2
workers) and is measured on the smallest cell, where those overheads weigh most, so it leans high. Factors: fgds
1.81 (its measured cell included the one-time rewrite of its own-window cache frames, see Permissions cache),
amvi 1.19, xpw 1.09, fgv5 1.02, the other six 1.00. The upper bound takes, for every cell of a pair, the
15-minute cell's per-setting time (BTC) or the BTC 15 time scaled by bars (XAU), whichever is larger, calibrated.
- Estimate: 525 s = **0.15 h** with 2 workers, calibrated (uncalibrated 501 s = 0.14 h; upper bound 630 s =
  0.17 h). Per cell (all 10 hosts + the permissions): BTC 15 139 s, BTC 60 82 s, BTC 240 68 s, XAU 15 99 s,
  XAU 60 72 s, XAU 240 66 s (permissions 8.4-16.9 s of each).
- Per-setting times on BTC 15 (seconds per filter setting incl. its 2 or 4 rows, checks and gc share): xpw 0.032,
  xpw23 0.065, apex 0.057, hrd 0.019, danny 0.059, gvl 0.082, fgds 0.032, amvi 0.047, fgv5 0.052, trsi 0.013;
  on XAU 240 0.006-0.038.
- Measured, not estimated (this machine, load 0.2-0.8, the other job running): the tests' full XAU 240 cells
  with 2 workers after the fixes: xpw 6.9, xpw23 2.3, apex 2.1, hrd 2.4, danny 3.2, gvl 6.0, fgds 5.5, amvi 3.5,
  fgv5 2.5, trsi 1.6 s (tests_fix1.log "[cell ...]"; the build's run: 13.7 / 8.2 / 7.8 / 8.1 / 7.7 / 12.7 / 8.6 /
  9.1 / 7.5 / 6.4 s) against the estimate's 6.3 / 2.5 / 2.2 / 2.7 / 4.3 / 6.1 / 3.1 / 2.9 / 2.5 / 1.6 s: the
  one-process sample now matches the full cells within 1.0-1.2x (fgds 1.8x, one-time cache rewrite included).
  Before / after the fix, run phase with 2 workers ($W/fgft/fix1/time_cell.jsonl): hrd XAU 240 5.9 / 5.5 s ->
  1.7 / 1.6 s (wall 7.1 / 6.5 -> 2.7 s warm), xpw BTC 15 12.1 s -> 3.4 / 3.6 s (wall 23.6 -> 11.7 s warm). The
  driver smoke test (fgds XAU 240 through run_stage_a.sh): "DONE fgds XAU 240 4" (runner 3.9 s: prep 1.1 s, runs
  2.7 s, 590 rows).
- Why the build's estimate (455 s) undercounted the review's measurements by 1.6-4.6x: `_work` ran gc.collect()
  after EVERY filter setting (0.04-0.09 s each, more than the host's own work on small cells) and `estimate_cell`
  timed prepare + simulate only (no echo check / permission shares / cache drops / gc). Both fixed (review
  finding 2); the estimate rose to 525 s because it now counts the whole path, while the real run got 3.5x faster.
- One-time extra cost of the first real run: cache frames written before the data-signature fix are recomputed
  on first use (BTC 15 measured 17.6 s for the common window and 16.4 s for the fgds window; XAU 240 3.4 s; the
  other cells not measured, estimate: about 10 s each) — about one extra minute over the whole Stage A (estimate).
- The permissions cache is cheap because fgf reuses its filter series between settings of the same
  (fgfTf, parent, zones, useZones) key: 280 settings of BTC 15 were computed in 12.7-17.6 s (the scout's 0.67 s
  cold-call figure is the series build, paid once per key). The two fgfTf-60 zoneModes (follow == default) are
  cache hits (14 per cell); the cache holds 252 MB after the tests (BTC 15, XAU 240 and two XAU 60 settings);
  the whole Stage A will hold about 6 x 2 x 294 frames (estimate: under 1 GB; 15.6 GB free at the time of writing).
- Scout's earlier estimate for comparison: 0.63 - 1.05 h (stage_a_estimate.json of the scout); ours is lower
  because the scout timed cold fgf calls per setting.
- **Final estimate for the whole Stage A with 2 workers: 0.15 h (9 min; upper bound 0.17 h) plus about a minute
  of one-time cache rewrites — labelled estimate; the real durations will be in $W/fgft/progress.txt ("DONE host
  PAIR TF seconds").**

## Test results
`python3 -I $W/fgft/calib_fgft_tests.py -v` -> "Ran 14 tests in 137.106s / OK" ($W/fgft/logs/tests_fix1.log; the
build's run of the 10 original tests: "Ran 10 tests in 170.884s / OK", tests_final.log).
Tests: 1 grid product / DIMS / normalize, 1b filter params, **1c (new) Tick == Candle close in the filter's frames
(4 random settings, every column) and in every host's rows (every Candle close row equals its Tick row in every
value column), Candle open differs**, 2 default rows == the hosts' calibration rows (xpw vs
out/inv_xpw_XAU_240.json normal / inverted x on / off, mag / ours, 28 fields; the nine others vs
out/calib_<host>_XAU_240.parquet rows at fgfOn True / False x inv False / True (fgds, amvi: filter-on only), all
common fields to 1e-9), 2b resolved inputs of the default row, 3 twenty random rows (2 per host) through the
wrappers' `--one` equal the sweep rows (a parquet inf compares with a JSON null), **3b (new) the --one JSON of a
row with pf inf parses strictly (no NaN / Infinity constant), pf is null, nothing precedes the JSON on stdout**,
4 one worker == two workers (hrd, fgds, xpw, amvi, trsi; 10 settings) and 2 workers reproducible, 5 mutation
(fgfTf 15 / D change the permission shares on every host and a summary field; apex on XAU 240 has only 5 + 6 raw
signals in the window and fgfTf 15 lets through the same 2 trades as 60 while D gives 5 and 5 gives 4; the test
then proves the 15-vs-60 mutation on XAU 60 for apex), 6 Minutes 60 and Candles 1 permit fewer bars than Until
next signal on every host and in the filter's frames, 6b cached frames == fgf.fgf_permissions (3 random
settings, every column), **6c (new) a cached frame whose metadata carries another bar-file signature is
recomputed and rewritten, not served; the output metadata names the data files**, 7 the timing estimate above
(< 4 h; now calibrated with the measured cells), **8 (new) the driver run_stage_a.sh on a mirror work dir with a
fake runner: 12 cells of 2 hosts with 2 failing (rc 1; rc 0 without output) -> 10 DONE, 2 FAIL, the cells after
the failure ran, exit 1, "ALL DONE ... 2 FAILED cell(s)"; a re-run skips the 10 done cells and re-runs the 2 (exit
0); FGFT_ONLY runs one cell, re-runs it when its output is missing or zero bytes, skips it when done; a malformed
FGFT_ONLY exits 2**. The test helper `same()` treats inf == inf (abs(inf - inf) is NaN; before, a random row with
pf inf would have failed test 3 by accident).
The build's first run failed test 1 (a test bug: lastLen is None with Until next signal) and test 5 (apex, see
above); both were test fixes, not runner changes (tests_run1.log).

## Compatibility with calib_analyze.py (checked)
calib_analyze.main(['fgft_hrd', 'XAU', '240']) on the hrd XAU 240 output (copied to a temporary layout) ran end
to end: settings 1178, pool 414 after its duplicate-signature drop, eligible 22, candidates 9, the default rows
(normal / inverted) found, marginals for all eight dimensions, pick with neighbours; its `one()` subprocess
through `calib_fgft_hrd.py --one XAU 240 '<json>' --path mag --cost ours|stress` returned the row (row 117).
After the review fixes, the unchanged calib_analyze.py (copy in $W/fgft/fix1/ana, sha256 equal) on the driver
smoke test's REAL fgds XAU 240 output: settings 590, pool 243, eligible 240, candidates 15 (normal 3, inverted
12), default rows found (703 trades, net -28.32 % normal / -2.71 % inverted), marginals for all eight dimensions,
no pick ("none of the 15 best candidates sits on a plateau"), forward hold-out fails (35 % positive, mean
-1.74 %), reverse passes, nested picks ok / ok, rule C no, C2 no. The `--one` subprocess path through the wrappers
is exercised by tests 3 and 3b (22 rows).

## Notes for the analysis and the report (review finding 7; not runner defects)
- Eligibility (rows with >= 30 trades in each half) is thin on the 240-minute cells; counted in the review's
  outputs ($W/fgft/review/out_xau240, out_btc240): XAU 240 xpw 1042 of 1178, xpw23 522 of 590, apex 0, hrd 82,
  danny 502, gvl 10, fgds 576, amvi 0, fgv5 18, trsi 0; BTC 240 xpw 1098, xpw23 550, apex 0, hrd 198, danny 530,
  gvl 118, fgds 588, amvi 388, fgv5 306, trsi 0. calib_analyze's hold-outs need at least 80 eligible settings
  AFTER its duplicate-signature drop (`holdout()`: `len(el) < 2 * TOPN` fails), so e.g. fgft_hrd XAU 240 (22
  eligible after the drop) and every host with 0-18 eligible rows fail both hold-outs by construction, not by
  evidence; the report must say so per cell.
- xpw on BTC runs the file-default trailing TP 2.0 / 1.0 in PRICE units (a few thousandths of a percent of a
  60,000-100,000 BTC price; estimate) with floor_ok True on every row, because calib_xpw.py has no 1-minute noise
  floor rule (grep floor: no match; calib_danny.py:194 FLOOR_PCT BTC 0.1 % is the rule the other runners apply).
  out/inv_xpw_BTC_240.json: 483 of 486 exits of the default run are trail exits; in the review's xpw BTC 240
  output 99.43 % of the filter rows' trades exit by trail. The report and the sceptics must treat the xpw BTC
  rows as trail-noise results, not as filter-timing evidence.
- Stage A searched ONE check mode (interpretation 3): "Tick" and "Candle close" are the same thing on history;
  the fgfCheck marginals of fgft_analyze will be identical by construction and must not be presented as a finding.
- "Minutes 60" == "Candles 1" at fgfTf 60 and at fgfTf D (one chart bar per daily signal: open share 0.0111 on
  XAU 240, chk_fgf.py), and "Minutes 1440" at fgfTf 15 changes almost nothing (buy share 0.4537 -> 0.4524 on XAU
  240, review) — for the sceptics' "Candles with a filter TF above the chart TF" check.

## Review fixes (adversarial review of the runner before the compute run)
Every number below is from a run in $W/fgft/fix1 (time_cell.jsonl, step2.log, chk_fgf_*.log, one_inf_*.json) or
from $W/fgft/logs/tests_fix1.log. The review found no MUST; the SHOULDs:
1. fgfCheck carries no information in Stage A; the "Candle open" justification was wrong — FIXED as documentation
   (DIMS doc, module doc, interpretation 3, the analysis notes) and guarded by test 1c. Reproduced: `python3 -I
   $W/fgft/review/chk_fgf.py XAU 240` and `BTC 60`: "Tick==Candle close: True | Tick==Candle open: False" for
   fgfTf 15 / 60 / D on both. NOT done: dropping or copying the duplicate rows (every row stays computed through
   the --one code path; the saving would be about half of a 0.15 h run) and replacing "Candle close" by "Candle
   open" (a spec change: orchestrator's decision; one line, `CHECKS` in calib_fgft.py).
2. Timing estimate undercounted 1.6-4.6x; gc.collect per setting — FIXED: gc every 25 settings (`GC_EVERY`),
   `estimate_cell` times the whole per-setting path + gc share, test 7 calibrates with the measured full XAU 240
   cells. Before / after: hrd XAU 240 run phase 5.9 / 5.5 -> 1.7 / 1.6 s, xpw BTC 15 12.1 -> 3.4 / 3.6 s;
   estimate 455 s (build) -> 525 s calibrated (0.15 h), measured cells now within 1.0-1.2x of it.
3. `--one` printed `Infinity` — FIXED: `_nan_to_none` maps NaN and +-inf to null; test 3b. Reproduced before
   (`strict parse FAILS: non-strict constant Infinity`, 1 occurrence, hrd XAU 240 fgfTf D / follow / Minutes 60 /
   Tick / inv False / blk True, 1 trade) and after (`strict parse OK; pf = None`, row 1018).
4. zoneMode "off" doc claimed a parent effect not observed — FIXED as documentation (interpretation 1, DIMS doc),
   reproduced on XAU 240 and BTC 60 ("off with other parent identical: True" x 6).
5. Permissions cache key did not cover the bar data — FIXED: `data_sig(pair)` ([name, size, mtime_ns] of the
   pair's bar files) in the cache metadata, checked on every read (a mismatch recomputes and rewrites), and
   `data_files` in the output metadata; test 6c. The cache path is unchanged, old frames are recomputed once.
6. run_stage_a.sh stopped at the first failing cell — FIXED: FAIL logged, the run continues, exit 1 at the end
   with the list of failed cells; `FGFT_ONLY="host PAIR TF"` and `FGFT_W` added; test 8 (mirror with a fake runner).
   Smoke test: `FGFT_ONLY="fgds XAU 240" bash $W/fgft/run_stage_a.sh` -> "DONE fgds XAU 240 4", rc 0, the output
   $W/out/calib_fgft_fgds_XAU_240.parquet (590 rows, 70 columns, 52 summary fields, metadata with data_files)
   is byte-identical in every column to the review's fgds XAU 240 output (the fixes change no number), and
   calib_analyze.py fgft_fgds XAU 240 runs on it (above). This file is a REAL Stage A cell; the full run will SKIP
   it (delete it for a from-scratch run).
7. Analysis / report wording (eligibility, xpw BTC trail) — recorded in "Notes for the analysis and the report".
8. Field counts in these notes — FIXED (xpw23 58, danny 43, gvl 61, amvi 49, fgv5 71, trsi 37; trsi drops 5 text
   fields, the others none).
Not changed: the canonical modules, the wrappers (no change needed), the grid, the spec's cells and windows.
The runner's sha256 after the fixes starts ff95a11347116416 (recorded in every output's metadata as
calib_fgft_sha256); fgf.py 55797d1f5461e2ad.

## BTCB (out-of-time pair, spec section 5)
PAIR 'BTCB' is accepted by the runner: it registers window 1698796800..1731801600 (2023-11-01 .. 2024-11-17) on
the imported module objects (WINDOWS, COSTS[c]['BTCB'] = the BTC cost model, danny.TICKER, trsi.LOT_STEP,
run_tf.WINDOWS) at run time, as the scout's run_btcb_fgds.py did. Nothing on disk is edited.

## Analysis, sceptics and report: interpretations and decisions (added for the repository copy)

Written after the run, from `out/fgft_tables.md` (section 7, caveats), `out/fgft_summary.json`, the sceptics' logs and the
report FGF_TIME_SEARCH.md. The runner notes above are unchanged from the session.

1. **Counting backtests.** Every one of the 45,984 rows was computed (the "Candle close" rows go through the same code
   path as `--one`, they are not copied), so the run made 45,984 backtests; but Tick and Candle close are identical on
   closed candles (0 of 60 cells differ), so the search covers 147 distinct filter settings and 23,052 distinct results
   (22,932 Tick rows + 120 control rows). The report gives both numbers. Out of time: 40 distinct settings x (mag / tv)
   x (ours / stress) plus the controls = 556 runs in `fgft/analysis/btcb_runs.jsonl` (404 distinct keys; the rest are
   the CLI cross-checks and the controls repeated per setting), 26 sceptic runs (`sceptic_stats/btcb_runs_sceptic.jsonl`),
   14 host-input neighbours (`sceptic_mech/host_neighbours.jsonl`), 141 in-sample re-runs (`sceptic_mech/insample_paths.jsonl`,
   47 settings x mag/ours, tv/ours, mag/stress; all 47 reproduced the parquet rows exactly).
2. **"Consistent" (value added).** Both halves above the filter-off control of the same direction and blocked-close,
   positive in both halves, 30+ trades in each. fgds and amvi take no trade with the filter off (0 trades, 0 %), so for
   them the measure collapses to "positive in both halves with 30+ trades"; gvl's control is its file default (filter off,
   every permission true). Counts are over the 147 Tick settings (x blkClose where it exists).
3. **Null.** The spec's first null (the inverted-direction rows) was used in full. The day-flip / week-flip null of the
   earlier apex audit was NOT run: it works on per-setting x per-entry-bar return matrices, Stage A stored summaries only,
   and the ten hosts have ten trade-frame APIs; building it means a trade-capture layer per host and a re-run of every
   row. A label-permutation reference (shuffling a dimension's values among the rows of each host x cell x blkClose
   block, 2000 reps) was added and is labelled as such everywhere; rows inside a block are correlated, so it understates
   the null spread (a non-small P is decisive against, a small P is not evidence for). The statistics sceptic's
   within-block permutation (h2 shuffled across the 147 settings with h1 fixed) has the same caveat.
4. **"Cells where top"** = the number of (host, cell) blocks with any consistent setting in which a value has the strictly
   highest consistent share: the breadth measure the report relies on. Under a uniform spread over 7 values the maximum
   reaches 10 of 36 cells with P 0.177 and 9 with P 0.405 (s1.log item 5).
5. **Best in sample** = the consistent setting with the best worst half, in either direction and either blocked-close
   value, with the rule-C step-3 neighbours computed by `calib_analyze.neighbours` (same code). 41 cells have one (the
   analysis report's headline said 36: that is the count of cells with a normal-direction consistent setting; the
   sceptic's count of 41, 19 inverted, 34 with a negative neighbours' mean, is the one the report uses).
6. **BTCB windows.** Spec window 1698796800..1731801600 (2023-11-01 .. 2024-11-17), halves at 1715299200. BTCB has no bars
   before the window (the Binance file starts at the window start), so every indicator warms up inside it. xpw23 raises
   on a non-finite ATR(14) in the first bars and was run from 2023-11-04 (halves at 1715428800); amvi asserts no NaN AMVI
   value of an enabled timeframe inside the window and its daily value needs 219 days (`analysis/probe_warmup.py`: last
   NaN daily value 2024-06-07), so it was run on 2024-06-08 .. 2024-11-17 (162 days, halves at 1724803200), too short for a
   verdict and labelled so. The "5-minute magnifier": `BTCB_1.parquet` holds the 5-minute rows, so the Bar Magnifier path
   steps through 5-minute sub-bars (every hrd BTCB 15 chart bar has 3, every amvi BTCB 60 bar has 12). For seven hosts
   (apex, hrd, danny, gvl, fgds, amvi, trsi) the magnifier equals the TradingView path to the cent because their exits
   are bar-close exits; it matters for xpw (trail) and fgv5 (stops inside the candle).
7. **BTCB through the CLI.** `calib_fgft_<host>.py --one` on BTCB fails for xpw23, gvl, fgds, amvi, fgv5 (`FLOOR_PCT` has no
   'BTCB' key; amvi's NaN assertion) and gives xpw the XAU cost model (`sweep_core.metrics_raw` keys the cost on
   pair == 'BTC'). The analysis registered `FLOOR_PCT['BTCB'] = 0.1`, `danny.EXCH_TZ['BTCB'] = 'UTC'` and the BTC cost
   model for BTCB in its own process and cross-checked the in-process result against the CLI where the CLI works (apex,
   hrd, danny, trsi: equal). For a Stage B these belong in `calib_fgft.register_pair`.
8. **Sceptics' verdicts.** Every rule-C pass (1), every failed pick (10) and every best in sample (41) was attacked by
   both sceptics with the nested picks, the TradingView path, stressed costs, every one-step neighbour, the flipped twin
   and the Binance year: all refuted. Their scripts are under `sceptics/`; their logs stayed in the session's work
   directory (`$W/fgft/sceptic_stats/s1.log .. s4.log`, `$W/fgft/sceptic_mech/*.log`, `assemble.txt`, `pull.txt`).
9. **Report conventions.** Strategies are named in full (xpw = XPW v2.8 trailing TP, xpw23 = XPW v2.8 S2 / S3 exits,
   apex = ApexForge Flow Resonance, hrd = HRD Full Divergence v1.03, danny = DannyPhantomFX V10.21.1, gvl = GVLiveV2,
   fgds = FlashGold Direction Strategy, amvi = AMVI Full MTF, fgv5 = FlashGold v5 (BTCUSD), trsi = Triple RSI Pullback);
   cells as "BTC 1h" / "gold 15m"; settings in words ("filter 15 min, zones off, 1 candle, normal"). Percent units
   everywhere except fgv5 (R). The tables of the report are generated by `analysis/report_tables.py` from
   `fgft_summary.json`, `sceptic_mech/assemble.json` and `sceptic_stats/s3_out.json`, and the marginal tables are
   copied from `out/fgft_tables.md` section 4 with the column names put into words; no number was typed by hand.
10. **Decisions not taken (for the orchestrator).** Replacing "Candle close" by "Candle open" in the grid (a one-line
    change, `CHECKS` in `calib_fgft.py`; it would give 147 settings with real information instead of duplicates); building
    the day-flip null; a Stage B. None of them is a reason to expect a different answer: the hypothesis failed on 60 cells.

### sha256 of the ten wrappers

| Wrapper | sha256 |
|---|---|
| `calib_fgft_xpw.py` | `3d1a98320d0f8db12f847707f65ddc25d180d01efd230e22a67419f95900bd46` |
| `calib_fgft_xpw23.py` | `3893cd0221bf17b586f67b31d81f37e0b52cc8bc402a8581045374897a00d9a1` |
| `calib_fgft_apex.py` | `84112b80c8583cd0871aad4f63665bc70e98c7c2bf5b2030183ae14c68337e2d` |
| `calib_fgft_hrd.py` | `afd6953bed0bd2f05c9b10b484c18e4ef82bc0619234f6dee25fab13b1fdf7b2` |
| `calib_fgft_danny.py` | `1f6bb23e1be68614e90e7edba484779ad815b2d5674ad1bc54b88a8a4a060ae1` |
| `calib_fgft_gvl.py` | `e893c1744101a956e69855173a1c162d999cb65044b53f6478c5dd753816d151` |
| `calib_fgft_fgds.py` | `c6c68ac5d01b48fffbebb23d01835f21a79dedf67b93e5163d636b0224c769fa` |
| `calib_fgft_amvi.py` | `6513cfd4419033b2d00ece7798ef43450b5000c3ca3759fe15b723145d03bf47` |
| `calib_fgft_fgv5.py` | `1bc136b6f9bc2265b25b438e1c88ec78cc046f8e7a424ba802da6cb60f4f1ce2` |
| `calib_fgft_trsi.py` | `a81fe65de157825b55e9ae34d74955dcde5525f8452336829d88d9d3f4635774` |

11. **The filter module that produced the rows.** `$W/fgf.py` (sha256 55797d1f...) differs from `backtest_replicas/fgf.py`
    by one added input, `fgfPreClose` (default False, never switched on here: Stage A kept every non-time filter input at
    `fgf.DEFAULTS`, `fgfPreClose False` included, see "Interpretations" item 4); with it off the code path is the same. The
    5-line difference is printed in README.md. Every other module (hosts, engine, sweep_core, calib runners,
    calib_analyze) is byte-identical to the repository copy.
