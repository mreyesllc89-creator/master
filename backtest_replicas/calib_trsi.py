"""calib_trsi.py: calibration grid of the Triple RSI Pullback FGF [Update 1] (key trsi) per pair and
timeframe, with the direction (Normal / Inverted) as a calibrated input (CALIB_SPEC.md, strategy "trsi"; the
grid is section 14 of SPEC_trsi.md, used exactly), on the canonical replica trsi.py (prepare / simulate /
summary; the direction filter is fgf.fgf_permissions, called by trsi.prepare).

Usage (python3 -I)
  calib_trsi.py PAIR TF [TF ...] [--workers 3] [--out-dir DIR]
      runs the full grid of every (PAIR, TF) cell and writes out/calib_trsi_<PAIR>_<TF>.parquet (one row
      per setting) and out/calib_trsi_dims.json (DIMS). PAIR in BTC, XAU; TF in 1, 5, 15, 30, 60, 120, 240.
      Safe to re-run: the files are overwritten (written to a temporary name first). Prints the timing of
      every cell.
  calib_trsi.py --one PAIR TF '<json of p_ values>' [--path tv|mag] [--cost tv|ours|stress] [--off-grid]
      prints the full summary of ONE setting as one JSON document on stdout (default path mag, cost ours =
      the sweep's scoring; --cost stress = the stressed costs of rule C step 6; --path tv --cost tv = the
      TradingView view with the script's own Properties). The JSON of p_ values is a row's p_ columns: keys
      with or without the "p_" prefix, null (or NaN) for an unused dimension. --off-grid also accepts numbers
      that are not in the grid (rsiLen / maLen >= 1, the three RSI levels, fgfBandAtr >= 0) and another
      filter timeframe T in minutes (the parent / zones then move with it: T / T / 2T / 4T).
  calib_trsi.py --estimate PAIR TF [TF ...] [--workers 3] [--sample 96]
      times the cell's preparation and a random sample of signal settings (each prepared and simulated with
      its 6 exit settings) in ONE process and prints the estimated time of the full cell; writes nothing.

The grid (SPEC_trsi.md section 14): 23,040 settings per cell = 3,840 signal settings x 6 exit settings.
  signal   rsiLen {2, 3, 5, 8} x maLen {50, 100, 200, 400} x useEma {False, True} x entryLvl {20, 30, 40, 50}
           x priorLvl {60, 75, 90} = 384 strategy settings, x 10 filter states: fgfOn False (fgfTf /
           fgfBandAtr None: the unfused original, Triple_RSI_Pullback_Strategy.pine) and fgfOn True with
           fgfTf {"15", "60", "240"} x fgfBandAtr {0.0, 0.25, 0.75}. fgfTf T moves the parent and the zones
           with it exactly as calib_fgds.py / calib_amvi.py: fgfParentTf = T, fgfZTf1 / 2 / 3 = T / 2T / 4T
           (15 / 30 / 60, 60 / 120 / 240, 240 / 480 / 960). The script has no blocked-signal close, so there
           is no "on without the blocked close" state.
  exit     inv {False, True} (Pine trsiInv "Inverted direction", Update 1; the module accepts inv as its
           alias; named inv because calib_analyze.py finds the direction dimension by that name) x exitLvl
           {40, 50, 60} = 6.
Everything else at the script defaults: qtyStep None (assumption Q3: BTC 0.000001, XAU 1 ounce), rsiFlat
'float' (Q8), the filter's other inputs (fgfLvMode, fgfLast, fgfCheck, fgfAgainst, both sides allowed, the
FlashGold signal and zone inputs), 100 % of equity per trade, capital 10,000. There is no trailing stop (and
no price order at all), so floor_ok is True on every row. DEFAULT_P = the script default (5, 200, False, 30,
60, filter on "60" 0.25, normal, 50) = the fused file; default_p('orig') = the same with the filter off =
the unfused original's default. Both are grid rows of every cell.

SIGNALS (3,840) are the parameters of trsi.prepare (in DIMS order: strategy outer, filter inner); EXITS (6)
those of trsi.simulate, the same for every signal setting. A dimension that cannot change the result is
listed once with the value None: fgfTf / fgfBandAtr with fgfOn False (DIMS key unused_when). DIMS = the 10
dimensions (name, values, kind 'ordinal' / 'categorical'; extra keys: side, default, unused_when); row i of
a file is grid(pair, tf)[i].

Every setting is scored with path 'mag' and cost 'ours'. This script places no price order (no stop, limit,
trailing, strategy.exit): its two orders are market orders filled at the bar close, so 'mag' runs the same
kernel as 'tv' (trsi.py docstring). Per cell the 1-minute sub-bars are built ONCE and checked against the
chart bars (trsi.get_sub: open / high / low / close rebuilt; trsi._check_sub: each chart close, the on-close
fill price, is its last sub-bar's close), and the default setting is simulated with the sub-bars ('mag'),
without them and with path 'tv': all three must be identical (file metadata "mag_check"). The rows are then
simulated with path 'mag' without re-checking the sub-bars on every row.

Preparation (memory budget: the machine is shared): trsi.prepare runs ONCE per signal setting and its
result serves the 6 exit settings of that signal setting. trsi.prepare keeps small caches (RSI per rsiLen,
MA per (maLen, useEma), the filter's buyOk per filter state); the parent fills them by preparing a covering
set of 10 signal settings (every rsiLen, every MA, every filter state: 9 fgf.fgf_permissions calls), keeps
those 10 prepared inputs, drops fgf's own caches except the chart's bars (trsi's caches hold what is needed),
loads the kernel, and only then forks at most 3 workers (copy-on-write). Each worker task is a block of
consecutive signal settings: trsi.prepare (long_cond computed there from the cached RSI / MA: the 3,840
boolean arrays are never held at once) and the 6 trsi.simulate + trsi.summary, checking that the module ran
exactly the setting it was asked to run and that its caches served every series (a cache miss in a worker
raises). The prepared arrays r, ma, buy_ok, close, open share memory with the module caches and fgf's bar
cache and are never modified. Rows are assembled in grid order, so the file does not depend on the worker
count.

Output columns, in this order:
  p_<name>   one per dimension of DIMS, in DIMS order (p_rsiLen, p_maLen int; p_useEma, p_fgfOn, p_inv bool;
             p_entryLvl, p_priorLvl, p_fgfBandAtr, p_exitLvl float; p_fgfTf text; null = None)
  fgfParentTf, fgfZTf1, fgfZTf2, fgfZTf3
             the Pine inputs that fgfTf sets (text; null with the filter off). Not dimensions (no p_).
  floor_ok   True on every row (no trailing stop: CALIB_SPEC rule step 1 removes nothing)
  then every field of trsi.summary in its own order: pair, tf, start, end, bars, trades, net_pct, pf,
  win_pct, max_dd_pct, max_dd_init_pct, long, short (REAL sides), raw_long, raw_short, blocked_long,
  blocked_short (the FGD counters, normal frame), half1_pct, half2_pct, exposure, final_equity, exit_rsi,
  exit_end, zero_length, h1r_pct, h2r_pct, h1_trades, h2_trades (the fair halves), avg_bars_held, costs,
  sig_bars, sig_bars_ok, ulp_sig (of the signal setting), zero_qty, eq_le_zero, qty_step, path, cost, inv,
  exitLvl, rsiFlat, fgfOn (echoes of what the module ran).
Nothing else: no index. The parquet's key-value metadata "calib" holds strategy, pair, tf, path, cost, the
number of settings, the window, the fixed controls, the filter timeframe sets, the mag check, and the sha256
of trsi.py and fgf.py as this process imported them. pf is +inf without a losing trade and NaN without
trades; win_pct and avg_bars_held are NaN without trades. --one prints the same non-p_ columns in the same
order (Python's json: Infinity / NaN, null) plus "setting" = {strategy, pair, tf, path, cost, p (the
canonical p_ values), in_grid, row (p is a row of the cell's grid and its number in the grid file; with
another path / cost the result is NOT that row's), signal (trsi's resolved signal inputs), filter (the filter
inputs as fgf resolved them), x (the order / exit inputs as trsi resolved them)}.

Cost (measured 2026-11-30 on the shared machine): one trsi.prepare from warm caches 0.1 ms (XAU 240) to
10 ms (BTC 1); one simulate + summary 0.1 ms (XAU 240) to 15 ms (BTC 1); a first filter-on prepare (fgf)
up to 1.6 s on BTC 1. See --estimate for every cell.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import multiprocessing as mp
import os
import resource
import sys
import time

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

W = os.path.dirname(os.path.abspath(__file__))
if W not in sys.path:
    sys.path.insert(0, W)
import trsi  # noqa: E402  (imports fgf)
import fgf   # noqa: E402

STRATEGY = 'trsi'
MAX_WORKERS = 3
PAIRS = ('BTC', 'XAU')
TFS = ('1', '5', '15', '30', '60', '120', '240')
PATH = 'mag'             # the sweep's scoring: 1-minute fills (== 'tv' for this script) ...
COST = 'ours'            # ... with our costs
CHUNK = 8                # signal settings per worker task (each: one trsi.prepare + its 6 exit settings)

# ---------------------------------------------------------------------------------------------
# the grid (SPEC_trsi.md section 14)
# ---------------------------------------------------------------------------------------------
RSI_LENS = (2, 3, 5, 8)
MA_LENS = (50, 100, 200, 400)
USE_EMAS = (False, True)
ENTRY_LVLS = (20.0, 30.0, 40.0, 50.0)
PRIOR_LVLS = (60.0, 75.0, 90.0)
FGF_ONS = (False, True)
FILTER_TFS = ('15', '60', '240')
BANDS = (0.0, 0.25, 0.75)
INVS = (False, True)
EXIT_LVLS = (40.0, 50.0, 60.0)
FLOOR_OK = True          # no trailing stop: every row is in the pool

# name, values, kind as CALIB_SPEC.md asks; extra keys (as calib_amvi.py): side = 'signal' (a parameter of
# trsi.prepare) or 'exit' (of trsi.simulate), default = the script's default input, unused_when = the value
# of another dimension with which this one is listed once (its value is None)
DIMS = [
    {'name': 'rsiLen', 'values': list(RSI_LENS), 'kind': 'ordinal', 'side': 'signal', 'default': 5},
    {'name': 'maLen', 'values': list(MA_LENS), 'kind': 'ordinal', 'side': 'signal', 'default': 200},
    {'name': 'useEma', 'values': list(USE_EMAS), 'kind': 'categorical', 'side': 'signal', 'default': False},
    {'name': 'entryLvl', 'values': list(ENTRY_LVLS), 'kind': 'ordinal', 'side': 'signal', 'default': 30.0},
    {'name': 'priorLvl', 'values': list(PRIOR_LVLS), 'kind': 'ordinal', 'side': 'signal', 'default': 60.0},
    {'name': 'fgfOn', 'values': list(FGF_ONS), 'kind': 'categorical', 'side': 'signal', 'default': True},
    {'name': 'fgfTf', 'values': list(FILTER_TFS), 'kind': 'ordinal', 'side': 'signal', 'default': '60',
     'unused_when': {'fgfOn': False}},
    {'name': 'fgfBandAtr', 'values': list(BANDS), 'kind': 'ordinal', 'side': 'signal', 'default': 0.25,
     'unused_when': {'fgfOn': False}},
    {'name': 'inv', 'values': list(INVS), 'kind': 'categorical', 'side': 'exit', 'default': False},
    {'name': 'exitLvl', 'values': list(EXIT_LVLS), 'kind': 'ordinal', 'side': 'exit', 'default': 50.0},
]
DIM_NAMES = [d['name'] for d in DIMS]
SIGNAL_DIMS = tuple(d['name'] for d in DIMS if d['side'] == 'signal')
STRAT_DIMS = ('rsiLen', 'maLen', 'useEma', 'entryLvl', 'priorLvl')
FILTER_DIMS = ('fgfOn', 'fgfTf', 'fgfBandAtr')
EXIT_DIMS = tuple(d['name'] for d in DIMS if d['side'] == 'exit')
UNUSED_WHEN = {d['name']: next(iter(d['unused_when'].items())) for d in DIMS if 'unused_when' in d}
DIM_DOC = {
    'rsiLen': 'RSI length (ta.rsi of the close)',
    'maLen': 'Trend MA length (the close must be above it)',
    'useEma': 'Use EMA instead of SMA for the trend MA',
    'entryLvl': 'Buy when RSI below (after three falling RSI values)',
    'priorLvl': 'RSI 3 candles ago below',
    'fgfOn': 'Enable filter (the FlashGold Direction Filter; off = the unfused original)',
    'fgfTf': 'Filter timeframe; the parent obedience timeframe and the zones 1 / 2 / 3 move with it (T, T / 2T / 4T); '
             'None with the filter off',
    'fgfBandAtr': 'No-trade band around the level, ATR mult (None with the filter off)',
    'inv': 'Inverted direction (trsiInv, Update 1): a buy signal opens a short, closed when RSI > exitLvl',
    'exitLvl': 'Sell when RSI above (closes the trade really open)',
}
_DIM_TYPE = {'rsiLen': int, 'maLen': int, 'useEma': bool, 'entryLvl': float, 'priorLvl': float, 'fgfOn': bool,
             'fgfTf': str, 'fgfBandAtr': float, 'inv': bool, 'exitLvl': float}
_PA_TYPE = {str: pa.string(), int: pa.int64(), float: pa.float64(), bool: pa.bool_()}
# the Pine inputs that the derived dimension fgfTf sets, written as columns that are not dimensions
INPUT_COLS = (('fgfParentTf', str), ('fgfZTf1', str), ('fgfZTf2', str), ('fgfZTf3', str))
INPUT_NAMES = tuple(k for k, _ in INPUT_COLS)

# The script default (the fused file): the defaults of DIMS.
DEFAULT_P = {d['name']: d['default'] for d in DIMS}
DEFAULT = DEFAULT_P


def default_p(pair=None, tf=None, source='fgf'):
    """The script default of a cell as a grid row: source 'fgf' = the fused file (filter on, its defaults),
    'orig' = the unfused original (filter off)."""
    p = dict(DEFAULT_P)
    if source == 'orig':
        p.update(fgfOn=False, fgfTf=None, fgfBandAtr=None)
    elif source != 'fgf':
        raise ValueError('source %r is not fgf / orig' % (source,))
    return p


STRATEGY_SETTINGS = [{'rsiLen': r, 'maLen': m, 'useEma': e, 'entryLvl': en, 'priorLvl': pr}
                     for r in RSI_LENS for m in MA_LENS for e in USE_EMAS for en in ENTRY_LVLS for pr in PRIOR_LVLS]
FILTER_STATES = ([{'fgfOn': False, 'fgfTf': None, 'fgfBandAtr': None}]
                 + [{'fgfOn': True, 'fgfTf': t, 'fgfBandAtr': b} for t in FILTER_TFS for b in BANDS])
# SIGNAL settings: the parameters of trsi.prepare, in DIMS order (strategy outer, filter inner)
SIGNALS = [dict(s, **f) for s in STRATEGY_SETTINGS for f in FILTER_STATES]
# EXIT settings: the parameters of trsi.simulate (the same for every signal setting and cell)
EXITS = [{'inv': i, 'exitLvl': e} for i in INVS for e in EXIT_LVLS]
N_GRID = len(SIGNALS) * len(EXITS)                                         # 23,040


def signals(pair=None, tf=None):
    """The SIGNAL settings of a cell (3,840; the same for every cell)."""
    return SIGNALS


def exits_for(sig=None, pair=None, tf=None):
    """The EXIT settings of one SIGNAL setting (the same 6 for every signal setting and cell)."""
    return EXITS


def merge(sig, x):
    """One grid setting: every dimension of DIMS, in DIMS order."""
    d = dict(sig)
    d.update(x)
    return {k: d[k] for k in DIM_NAMES}


def grid(pair=None, tf=None, sig_idx=None):
    """Every setting of a cell, in file order: for each SIGNAL setting, its EXIT settings."""
    idx = range(len(SIGNALS)) if sig_idx is None else sig_idx
    return [merge(SIGNALS[si], x) for si in idx for x in EXITS]


def n_settings(pair=None, tf=None):
    return N_GRID


def key(p):
    return tuple(p[k] for k in DIM_NAMES)


def tf_set(t):
    """fgfTf T -> (fgfParentTf, fgfZTf1, fgfZTf2, fgfZTf3) = (T, T, 2T, 4T)."""
    m = int(str(t))
    return str(m), str(m), str(2 * m), str(4 * m)


def signal_params(sig):
    """A SIGNAL setting as trsi.prepare params (everything else at the script's defaults): the five strategy
    inputs, fgfOn, and with the filter on its timeframe with the parent / zones and the band."""
    q = {'rsiLen': int(sig['rsiLen']), 'maLen': int(sig['maLen']), 'useEma': bool(sig['useEma']),
         'entryLvl': float(sig['entryLvl']), 'priorLvl': float(sig['priorLvl']), 'fgfOn': bool(sig['fgfOn'])}
    if sig['fgfOn']:
        par, z1, z2, z3 = tf_set(sig['fgfTf'])
        q.update(fgfTf=str(int(str(sig['fgfTf']))), fgfParentTf=par, fgfZTf1=z1, fgfZTf2=z2, fgfZTf3=z3,
                 fgfBandAtr=float(sig['fgfBandAtr']))
    return q


def exit_params(x, path=PATH, cost=COST):
    """An EXIT setting as trsi.simulate params: inv (the module's alias of trsiInv), exitLvl, path and cost
    (qtyStep stays None = the pair's lot step)."""
    return {'inv': bool(x['inv']), 'exitLvl': float(x['exitLvl']), 'path': path, 'cost': cost}


def inputs_of(p):
    """The Pine inputs that fgfTf sets for a setting (the columns INPUT_NAMES; None with the filter off)."""
    if p['fgfOn']:
        par, z1, z2, z3 = tf_set(p['fgfTf'])
    else:
        par = z1 = z2 = z3 = None
    return {'fgfParentTf': par, 'fgfZTf1': z1, 'fgfZTf2': z2, 'fgfZTf3': z3}


def _typed(name, v, d, off_grid):
    ty = _DIM_TYPE[name]
    if ty is bool:
        if not (isinstance(v, (bool, np.bool_)) or (isinstance(v, (int, float)) and not isinstance(v, bool)
                                                       and v in (0, 1))):
            raise ValueError('%s: %r is not a boolean' % (name, v))
        v = bool(v)
    elif ty is float:
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)) \
                or not math.isfinite(v):
            raise ValueError('%s: %r is not a number' % (name, v))
        v = float(v)
    elif ty is int:
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)) \
                or not math.isfinite(v) or int(v) != v:
            raise ValueError('%s: %r is not an integer' % (name, v))
        v = int(v)
    elif name == 'fgfTf':
        if isinstance(v, bool) or not isinstance(v, (str, int, np.integer)) or not str(v).strip().isdigit() \
                or int(str(v)) <= 0:
            raise ValueError('fgfTf: %r is not a timeframe in minutes ("15", "60", "240")' % (v,))
        v = str(int(str(v)))
    else:
        if not isinstance(v, str):
            raise ValueError('%s: %r is not a text value' % (name, v))
    if v not in d['values']:
        if not (off_grid and (ty in (float, int) or name == 'fgfTf')):
            raise ValueError('%s: %r is not in the grid %r' % (name, v, d['values']))
        if name in ('rsiLen', 'maLen') and v < 1:
            raise ValueError('%s: %r is below the Pine minval 1' % (name, v))
        if name == 'fgfBandAtr' and v < 0:
            raise ValueError('fgfBandAtr: %r is below the Pine minval 0' % (v,))
    return v


def normalize(raw, off_grid=False):
    """A setting given as a mapping of p_ values (keys with or without 'p_'; None / NaN / missing = unused)
    -> the canonical dict over DIM_NAMES. fgfTf / fgfBandAtr with fgfOn False are set to None whatever was
    given (they cannot change the result). Raises ValueError for an unknown key, a missing used dimension, a
    value of the wrong type, or (unless off_grid) a value that is not in the grid. off_grid accepts other
    numbers (rsiLen / maLen >= 1, the levels, fgfBandAtr >= 0) and other filter timeframes (in minutes)."""
    vals = {}
    for k, v in raw.items():
        k = k[2:] if isinstance(k, str) and k.startswith('p_') else k
        if k not in DIM_NAMES:
            raise ValueError('unknown dimension %r (one of %s)' % (k, ', '.join(DIM_NAMES)))
        if isinstance(v, float) and math.isnan(v):
            v = None
        vals[k] = v
    out = {}
    for d in DIMS:
        name = d['name']
        if name in UNUSED_WHEN:
            continue
        v = vals.get(name)
        if v is None:
            raise ValueError('dimension %r has no value' % name)
        out[name] = _typed(name, v, d, off_grid)
    for d in DIMS:
        name = d['name']
        if name not in UNUSED_WHEN:
            continue
        other, when = UNUSED_WHEN[name]
        if out[other] == when:
            out[name] = None
            continue
        v = vals.get(name)
        if v is None:
            raise ValueError('dimension %r has no value' % name)
        out[name] = _typed(name, v, d, off_grid)
    return {k: out[k] for k in DIM_NAMES}


_ROWS: dict = {}


def row_of(pair, tf, p):
    """The row number of a setting in a cell's grid file (grid order; the same for every cell), None when it
    is not a grid row."""
    if not _ROWS:
        _ROWS.update({key(q): i for i, q in enumerate(grid())})
    return _ROWS.get(key(p))


def in_grid(pair, tf, p):
    return row_of(pair, tf, p) is not None


# ---------------------------------------------------------------------------------------------
# what a run must echo
# ---------------------------------------------------------------------------------------------
def _same_val(a, b):
    """Equal and of the same type (True is not 1, 5 is not 5.0)."""
    return type(a) is type(b) and a == b


def _diff(Q, want):
    return {k: (Q.get(k), want.get(k)) for k in set(want) | set(Q) if not _same_val(Q.get(k), want.get(k))}


def _check_prepared(sp, Pp, pair, tf):
    """trsi.prepare ran the SIGNAL setting it was asked for, and nothing else: its resolved signal inputs are
    the script's (trsi.SIG_DEFAULTS, trsi.CTRL_DEFAULTS) with every value given, the filter inputs are
    fgf.DEFAULTS with every value given, no exit default was given to prepare, and the window is the pair's."""
    want = dict(trsi.SIG_DEFAULTS)
    want.update(trsi.CTRL_DEFAULTS)
    want.update({k: v for k, v in sp.items() if k in trsi.SIG_DEFAULTS})
    d1 = _diff(Pp['params'], want)
    wf = dict(fgf.DEFAULTS)
    wf.update({k: v for k, v in sp.items() if k in fgf.DEFAULTS})
    d2 = _diff(Pp['fgf_params'], wf)
    ok = (not d1 and not d2 and not Pp['x_defaults'] and Pp['pair'] == pair and Pp['tf'] == str(tf)
          and (Pp['start'], Pp['end']) == tuple(trsi.WINDOWS[pair]) and Pp['rsiFlat'] == 'float')
    if not ok:
        raise RuntimeError('trsi.prepare did not run the signal setting %r: %r %r' % (sp, d1, d2))


def _check_run(X, Pp, R, s=None):
    """trsi.simulate ran the EXIT setting it was asked for, and nothing else: its resolved inputs R['X'] are
    the module's X_DEFAULTS with every value given (inv -> trsiInv), the pair's lot step and the cost's
    (fixed, frac); the summary echoes the same."""
    want = dict(trsi.X_DEFAULTS)
    want.update(exitLvl=X['exitLvl'], trsiInv=X['inv'], path=X['path'], cost=X['cost'])
    want['step'] = trsi.LOT_STEP[Pp['pair']]
    want['fixed'], want['frac'] = trsi.COSTS[X['cost']][Pp['pair']]
    d = _diff(R['X'], want)
    if s is not None:
        for k, v in (('inv', X['inv']), ('exitLvl', X['exitLvl']), ('path', X['path']), ('cost', X['cost']),
                     ('fgfOn', Pp['fgf_params']['fgfOn']), ('rsiFlat', 'float'),
                     ('qty_step', float(trsi.LOT_STEP[Pp['pair']]))):
            if not _same_val(s.get(k), v):
                d['summary ' + k] = (s.get(k), v)
    if d:
        raise RuntimeError('trsi.simulate did not run %r: %r' % (X, d))


# ---------------------------------------------------------------------------------------------
# one setting
# ---------------------------------------------------------------------------------------------
def one(pair, tf, p, path=PATH, cost=COST, off_grid=False, cache=None):
    """The full summary (trsi.summary) of one setting, computed alone: its own trsi.prepare and one
    trsi.simulate. p: a mapping of p_ values (see normalize). cache: a dict that keeps the prepared inputs
    between calls of one process (tests)."""
    tf = str(tf)
    if pair not in PAIRS or tf not in TFS:
        raise ValueError('unknown cell %r %r' % (pair, tf))
    if path not in trsi.PATHS or cost not in trsi.COSTS:
        raise ValueError('path %r / cost %r unknown' % (path, cost))
    p = normalize(p, off_grid)
    sig = {k: p[k] for k in SIGNAL_DIMS}
    x = {k: p[k] for k in EXIT_DIMS}
    sp = signal_params(sig)
    ck = (pair, tf, tuple(sorted(sp.items())))
    Pp = cache.get(ck) if cache is not None else None
    if Pp is None:
        Pp = trsi.prepare(pair, tf, sp)
        _check_prepared(sp, Pp, pair, tf)
        if cache is not None:
            cache[ck] = Pp
    X = exit_params(x, path, cost)
    R = trsi.simulate(Pp, X)
    s = trsi.summary(Pp, R)
    _check_run(X, Pp, R, s)
    out = dict(inputs_of(p))
    out['floor_ok'] = FLOOR_OK
    out.update(s)
    row = row_of(pair, tf, p)
    F = Pp['fgf_params']
    out['setting'] = {'strategy': STRATEGY, 'pair': pair, 'tf': tf, 'path': path, 'cost': cost, 'p': p,
                      'in_grid': row is not None, 'row': row,
                      'signal': {k: Pp['params'][k] for k in ('rsiLen', 'maLen', 'useEma', 'entryLvl', 'priorLvl',
                                                              'rsiFlat')},
                      'filter': {k: F[k] for k in ('fgfOn', 'fgfTf', 'fgfParentTf', 'fgfZTf1', 'fgfZTf2', 'fgfZTf3',
                                                   'fgfBandAtr', 'fgfLvMode', 'fgfCheck', 'fgfLast')},
                      'x': {k: R['X'][k] for k in ('exitLvl', 'trsiInv', 'path', 'cost', 'qtyStep', 'step')}}
    return out


def _json_default(v):
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    raise TypeError('not JSON serializable: %r' % (v,))


# ---------------------------------------------------------------------------------------------
# one cell
# ---------------------------------------------------------------------------------------------
_G: dict = {}            # shared with forked workers (copy-on-write)


def _cache_keys():
    """The keys of trsi.prepare's caches (RSI, MA, filter permissions), or None when the module has none."""
    c = getattr(trsi, '_CACHE', None)
    if not isinstance(c, dict):
        return None
    return tuple((k, tuple(v.keys())) for k, v in sorted(c.items()))


def _series_keys(sig):
    """The cached series a signal setting needs: its RSI, its MA, its filter state."""
    return [('rsi', sig['rsiLen']), ('ma', sig['maLen'], sig['useEma']),
            ('flt', sig['fgfOn'], sig['fgfTf'], sig['fgfBandAtr'])]


DEFAULT_SIG = SIGNALS.index({k: DEFAULT_P[k] for k in SIGNAL_DIMS})       # the default signal setting's index


def cover(idx):
    """A small set of the signal settings idx whose preparation fills every series idx needs: the default
    signal setting first when it is in idx, then greedy maximum coverage (ties to the lowest index): 10
    settings for the full grid (every rsiLen, MA and filter state)."""
    need = set()
    for si in idx:
        need.update(_series_keys(SIGNALS[si]))
    out = []
    have = set()
    if DEFAULT_SIG in set(idx):
        out.append(DEFAULT_SIG)
        have.update(_series_keys(SIGNALS[DEFAULT_SIG]))
    while have != need:
        best, gain = None, 0
        for si in idx:
            g = len(set(_series_keys(SIGNALS[si])) - have)
            if g > gain:
                best, gain = si, g
        out.append(best)
        have.update(_series_keys(SIGNALS[best]))
    return sorted(out)


def peak_rss_mb():
    """The peak resident memory of this process so far (MB; the forked workers are not included)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def _release_memory():
    """Hand freed memory back to the system (pyarrow's pool and glibc keep freed buffers)."""
    gc.collect()
    try:
        pa.default_memory_pool().release_unused()
    except Exception:       # noqa: BLE001  (a hint only)
        pass
    try:
        import ctypes
        ctypes.CDLL('libc.so.6').malloc_trim(0)
    except Exception:       # noqa: BLE001  (not glibc)
        pass


def _free_fgf(keep=None):
    """fgf's caches (direction series, filter series, bars), except the bars of `keep` = (pair, tf name)."""
    for name in ('_DIR', '_FILTER'):
        c = getattr(fgf, name, None)
        if isinstance(c, dict):
            c.clear()
    b = getattr(fgf, '_BARS', None)
    if isinstance(b, dict):
        for k in list(b):
            if k != keep:
                del b[k]


def _free_caches():
    """Every module cache: trsi's RSI / MA / permissions and sub-bars, fgf's bars and series."""
    trsi.clear_cache()
    s = getattr(trsi, '_SUB', None)
    if isinstance(s, dict):
        s.clear()
    _free_fgf()
    _G.clear()
    _release_memory()


def _same_R(a, b):
    """Two simulate results identical (every array and the stats; X apart from path)."""
    for k in ('dir', 'ek', 'xk', 'epx', 'xpx', 'qty', 'kind', 'gross', 'ecost', 'xcost', 'eqb', 'eq', 'inpos', 'stats'):
        x, y = a[k], b[k]
        if x.shape != y.shape or x.dtype != y.dtype:
            return False
        if x.dtype.kind == 'f':
            if not ((x == y) | (np.isnan(x) & np.isnan(y))).all():
                return False
        elif not (x == y).all():
            return False
    return True


def _mag_check(pair, tf, Pd):
    """The 1-minute sub-bars of the window built once and checked (trsi.get_sub: the chart bars rebuilt from
    them; trsi._check_sub inside simulate: coverage, each chart close = its last sub-bar's close), and the
    default exit setting simulated on Pd with the sub-bars ('mag'), without them, and with path 'tv':
    identical. Pd is not modified (get_sub runs on a shallow copy)."""
    Pc = dict(Pd)
    sub = trsi.get_sub(Pc)
    X = exit_params({'inv': False, 'exitLvl': DEFAULT_P['exitLvl']})
    Ra = trsi.simulate(Pd, X, sub=sub)
    Rb = trsi.simulate(Pd, X)
    Rc = trsi.simulate(Pd, dict(X, path='tv'))
    sa, sc = trsi.summary(Pd, Ra), trsi.summary(Pd, Rc)
    same_tv = _same_R(Ra, Rc) and all(_same_val(sa[k], sc[k]) or (isinstance(sa[k], float) and math.isnan(sa[k])
                                                                   and math.isnan(sc[k]))
                                      for k in sa if k != 'path')
    out = {'n_sub': int(len(sub[4])), 'sub_bars_equal_chart_bars': True, 'chart_close_is_last_sub_close': True,
           'mag_with_sub_equals_mag': _same_R(Ra, Rb), 'mag_equals_tv': bool(same_tv), 'simulate_calls': 3}
    s = getattr(trsi, '_SUB', None)
    if isinstance(s, dict):
        s.clear()
    del Pc, sub
    if not (out['mag_with_sub_equals_mag'] and out['mag_equals_tv']):
        raise RuntimeError('%s %s: the mag check failed: %r' % (pair, tf, out))
    return out


def prepare_cell(pair, tf, sig_idx=None, verbose=False):
    """Fill trsi.prepare's caches for the signal settings of the cell (all, or those of sig_idx) by preparing a
    covering set of them (kept: they are not prepared again), check the 1-minute sub-bars and 'mag' == 'tv'
    once, drop fgf's caches except the chart's bars, load the kernel. Returns the cell."""
    tf = str(tf)
    idx = list(range(len(SIGNALS))) if sig_idx is None else [int(i) for i in sig_idx]
    if len(set(idx)) != len(idx):
        raise ValueError('repeated signal settings')
    t0 = time.time()
    c0 = time.process_time()
    trsi.clear_cache()
    cov = cover(idx)
    P0 = {}
    t_each = []
    for si in cov:
        sp = signal_params(SIGNALS[si])
        t1 = time.time()
        Pp = trsi.prepare(pair, tf, sp)
        t_each.append(time.time() - t1)
        _check_prepared(sp, Pp, pair, tf)
        P0[si] = Pp
    t_warm = time.time() - t0
    pd0 = P0[cov[0]]
    win = (pd0['w0'], pd0['w1'], pd0['n'], pd0['mid'], pd0['mid_j'])
    for si, Pk in P0.items():
        if (Pk['w0'], Pk['w1'], Pk['n'], Pk['mid'], Pk['mid_j']) != win:
            raise ValueError('%s %s signal setting %d: window rows differ' % (pair, tf, si))
    t1 = time.time()
    # the default exit setting on the prepared input of the default signal setting (or the first one)
    mag = _mag_check(pair, tf, P0[DEFAULT_SIG if DEFAULT_SIG in P0 else cov[0]])
    t_mag = time.time() - t1
    _free_fgf(keep=(pair, fgf._tf_name(tf)))
    _release_memory()
    keys = _cache_keys()
    t2 = time.time()
    X0 = exit_params(EXITS[0])
    R0 = trsi.simulate(pd0, X0)                  # the kernel loaded before the fork
    s = trsi.summary(pd0, R0)
    _check_run(X0, pd0, R0, s)
    t_jit = time.time() - t2
    cols = list(s.keys())
    kinds = {}
    for k, v in s.items():
        if isinstance(v, (bool, np.bool_)):
            kinds[k] = bool
        elif isinstance(v, (int, np.integer)):
            kinds[k] = int
        elif isinstance(v, (float, np.floating)):
            kinds[k] = float
        elif isinstance(v, str):
            kinds[k] = str
        else:
            raise TypeError('trsi.summary field %r is not a scalar: %r' % (k, v))
    if _cache_keys() != keys:
        raise RuntimeError('the module caches changed after the warm-up')
    cell = dict(pair=pair, tf=tf, idx=idx, P0=P0, cover=cov, win=win, cols=cols, kinds=kinds, bars=int(pd0['n']),
                mag=mag, cache_keys=keys, prepares=len(cov), simulate_checks=mag['simulate_calls'] + 1,
                t_warm=t_warm, t_prep_each=t_each, t_mag=t_mag, t_jit=t_jit, t_prep=time.time() - t0,
                cpu_prep=time.process_time() - c0)
    if verbose:
        ck = {k: len(v) for k, v in keys} if keys else None
        print('  %s %s: %d chart bars, %d 1-minute sub-bars (checked: chart bars rebuilt, close = last sub-bar close; '
              'mag == tv: %s); warm-up: %d signal settings prepared in %.1fs (%.3f .. %.3fs each), trsi caches %s; '
              'mag check %.1fs, kernel %.1fs; peak RSS %.0f MB'
              % (pair, tf, cell['bars'], mag['n_sub'], mag['mag_equals_tv'], len(cov), t_warm, min(t_each), max(t_each),
                 ck, t_mag, t_jit, peak_rss_mb()), flush=True)
    return cell


def _work(task):
    i0, i1 = task
    t0 = time.time()
    c0 = time.process_time()
    pair, tf = _G['pair'], _G['tf']
    S, SP, XP, cols, P0, win = _G['S'], _G['SP'], _G['XP'], _G['cols'], _G['P0'], _G['win']
    out = []
    n_prep = 0
    for j in range(i0, i1):
        si = S[j]
        Pp = P0.get(si)
        if Pp is None:
            Pp = trsi.prepare(pair, tf, SP[si])
            n_prep += 1
            _check_prepared(SP[si], Pp, pair, tf)
            if (Pp['w0'], Pp['w1'], Pp['n'], Pp['mid'], Pp['mid_j']) != win:
                raise RuntimeError('%s %s signal setting %d: window rows differ' % (pair, tf, si))
        rows = []
        for X in XP:
            R = trsi.simulate(Pp, X)
            s = trsi.summary(Pp, R)
            _check_run(X, Pp, R, s)
            if len(s) != len(cols):
                raise RuntimeError('trsi.summary fields changed')
            rows.append(tuple(s[k] for k in cols))
        out.append(rows)
        del Pp
    if _cache_keys() != _G['cache_keys']:
        raise RuntimeError('a series of signal settings %d..%d was not in the module caches (a worker recomputed it)'
                           % (S[i0], S[i1 - 1]))
    return i0, out, n_prep, time.time() - t0, time.process_time() - c0


def run_prepared(cell, workers=MAX_WORKERS, sig_idx=None, chunk=CHUNK, verbose=False):
    """Simulate every exit setting of the signal settings of the cell (all, or sig_idx: a subset of the
    prepared cell's). Returns (res {signal index: [summary tuple per exit setting]}, info)."""
    pair, tf = cell['pair'], cell['tf']
    idx = list(cell['idx']) if sig_idx is None else [int(i) for i in sig_idx]
    if not set(idx) <= set(cell['idx']):
        raise ValueError('signal settings outside the prepared cell')
    XP = [exit_params(x) for x in EXITS]
    want = set(idx)
    _G.clear()
    _G.update(pair=pair, tf=tf, S=idx, SP={si: signal_params(SIGNALS[si]) for si in idx}, XP=XP, cols=cell['cols'],
              P0={si: P for si, P in cell['P0'].items() if si in want}, win=cell['win'],
              cache_keys=cell['cache_keys'])
    tasks = [(i0, min(i0 + chunk, len(idx))) for i0 in range(0, len(idx), chunk)]
    total = len(idx) * len(XP)
    res = {}
    t1 = time.time()
    state = dict(done=0, busy=0.0, cpu=0.0, next=0.1, prepares=0)

    def collect(result):
        i0, out, n_prep, dt, dc = result
        for j, rows in enumerate(out):
            res[idx[i0 + j]] = rows
        state['busy'] += dt
        state['cpu'] += dc
        state['prepares'] += n_prep
        state['done'] += len(out) * len(XP)
        done = state['done']
        if verbose and (done / total >= state['next'] or done == total):
            el = time.time() - t1
            print('    %5.1f%%  %d/%d settings  %.1fs elapsed  eta %.1fs'
                  % (100.0 * done / total, done, total, el, el / done * (total - done)), flush=True)
            while state['next'] <= done / total:
                state['next'] += 0.1

    if workers <= 1:
        for t in tasks:
            collect(_work(t))
    else:
        ctx = mp.get_context('fork')
        with ctx.Pool(processes=workers) as pool:
            for result in pool.imap_unordered(_work, tasks):
                collect(result)
    for si in idx:
        if si not in res or len(res[si]) != len(XP):
            raise RuntimeError('signal setting %d: missing results' % si)
    kept = sum(1 for si in idx if si in cell['P0'])
    if state['prepares'] + kept != len(idx):
        raise RuntimeError('%d signal settings, %d prepared in the workers + %d kept from the warm-up'
                           % (len(idx), state['prepares'], kept))
    t_run = time.time() - t1
    return res, dict(settings=total, signal_settings=len(idx), t_run=t_run, busy=state['busy'], cpu=state['cpu'],
                     workers=workers, tasks=len(tasks), worker_prepares=state['prepares'], kept_prepares=kept)


def table(cell, res, sig_idx=None):
    """The rows in grid order as an arrow table: p_<name> per dimension (null = None), the Pine inputs of
    fgfTf, floor_ok, then every summary field. Column types are fixed here (they do not depend on values)."""
    idx = list(cell['idx']) if sig_idx is None else [int(i) for i in sig_idx]
    G = grid(None, None, idx)
    vals = [r for si in idx for r in res[si]]
    if len(G) != len(vals):
        raise RuntimeError('grid and results differ in length')
    names, arrays = [], []
    for name in DIM_NAMES:
        names.append('p_' + name)
        arrays.append(pa.array([p[name] for p in G], type=_PA_TYPE[_DIM_TYPE[name]]))   # None -> null
    ins = [inputs_of(p) for p in G]
    for name, ty in INPUT_COLS:
        names.append(name)
        arrays.append(pa.array([q[name] for q in ins], type=_PA_TYPE[ty]))               # None -> null
    names.append('floor_ok')
    arrays.append(pa.array([FLOOR_OK] * len(G), type=pa.bool_()))
    for j, k in enumerate(cell['cols']):
        ty = cell['kinds'][k]
        col = [v[j] for v in vals]
        if k in names:
            raise RuntimeError('summary field %r collides with a column' % k)
        names.append(k)
        if ty is float:
            arrays.append(pa.array(np.asarray(col, dtype=np.float64), type=pa.float64()))     # NaN stays NaN, not null
        else:
            arrays.append(pa.array(col, type=_PA_TYPE[ty]))
    return pa.Table.from_arrays(arrays, names=names)


def frame(cell, res, sig_idx=None):
    """table() as the DataFrame that pd.read_parquet gives for the file."""
    return table(cell, res, sig_idx).to_pandas()


def _write_atomic(path, writer):
    tmp = path + '.tmp%d' % os.getpid()
    writer(tmp)
    os.replace(tmp, path)


def _sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


# The code that produces the rows of this process: trsi.py and fgf.py as they were when it imported them.
_SRC_SHA = {'trsi': _sha256(trsi.__file__), 'fgf': _sha256(fgf.__file__)}


def file_meta(pair, tf, n, mag=None):
    """What produced a cell's file (stored in the parquet's key-value metadata, key "calib")."""
    return {'strategy': STRATEGY, 'pair': pair, 'tf': str(tf), 'path': PATH, 'cost': COST, 'settings': int(n),
            'signal_settings': len(SIGNALS), 'exit_settings': len(EXITS),
            'window': [int(v) for v in trsi.WINDOWS[pair]],
            'controls': {'qtyStep': None, 'lot_step': trsi.LOT_STEP[pair], 'rsiFlat': 'float',
                         'filter_other_inputs': 'fgf.DEFAULTS', 'sizing': '100 % of equity, capital 10000'},
            'cost_ours': list(trsi.COSTS[COST][pair]),
            'filter_tf_sets': {t: list(tf_set(t)) for t in FILTER_TFS}, 'floor_ok': 'True on every row (no trailing)',
            'mag_check': mag, 'trsi_sha256': _SRC_SHA['trsi'], 'fgf_sha256': _SRC_SHA['fgf']}


def write_parquet(t, path, meta):
    """The arrow table to a parquet file, plus the key-value metadata "calib"."""
    md = dict(t.schema.metadata or {})
    md[b'calib'] = json.dumps(meta, sort_keys=True).encode()
    pq.write_table(t.replace_schema_metadata(md), path)


def read_meta(path):
    md = pq.read_schema(path).metadata or {}
    return json.loads(md[b'calib'].decode()) if b'calib' in md else None


def write_dims(out_dir):
    path = os.path.join(out_dir, 'calib_%s_dims.json' % STRATEGY)

    def wr(tmp):
        with open(tmp, 'w') as f:
            json.dump(DIMS, f, indent=1)
            f.write('\n')
    _write_atomic(path, wr)
    return path


def run_cell(pair, tf, workers=MAX_WORKERS, out_dir=None, sig_idx=None, write=True, chunk=CHUNK, verbose=True):
    """One (pair, tf) cell: prepare, simulate the grid, write the parquet (and DIMS). sig_idx: only those
    signal settings (tests; never written). Returns (DataFrame, info)."""
    tf = str(tf)
    if write and sig_idx is not None:
        raise ValueError('a partial grid is never written')
    t0 = time.time()
    cell = prepare_cell(pair, tf, sig_idx, verbose)
    res, info = run_prepared(cell, workers, None, chunk, verbose)
    t = table(cell, res)
    df = t.to_pandas()
    info.update(pair=pair, tf=tf, rows=len(df), bars=cell['bars'], n_sub=cell['mag']['n_sub'], t_prep=cell['t_prep'],
                t_warm=cell['t_warm'], t_mag=cell['t_mag'], t_jit=cell['t_jit'], cover=cell['cover'],
                prepares=cell['prepares'] + info['worker_prepares'], mag=cell['mag'], file=None)
    if write:
        if len(df) != n_settings(pair, tf):
            raise RuntimeError('%s %s: %d rows, the grid has %d' % (pair, tf, len(df), n_settings(pair, tf)))
        out_dir = out_dir or os.path.join(W, 'out')
        os.makedirs(out_dir, exist_ok=True)
        path_out = os.path.join(out_dir, 'calib_%s_%s_%s.parquet' % (STRATEGY, pair, tf))
        meta = file_meta(pair, tf, len(df), cell['mag'])
        _write_atomic(path_out, lambda tmp: write_parquet(t, tmp, meta))
        write_dims(out_dir)
        info['file'] = path_out
    info['t_total'] = time.time() - t0
    info['rows_zero_qty'] = int((df['zero_qty'] > 0).sum())
    el = (df['h1_trades'] >= 30) & (df['h2_trades'] >= 30)
    info['rows_30_trades_each_half'] = int(el.sum())
    info['rows_candidates'] = int((el & (df['h1r_pct'] > 0) & (df['h2r_pct'] > 0)).sum())
    info['max_trades_half'] = int(np.minimum(df['h1_trades'], df['h2_trades']).max())
    if verbose:
        w = max(info['workers'], 1)
        print('  %s %s done: %d rows%s | prep %.1fs, runs %.1fs with %d workers (%.2f worker-s, %.5fs per setting '
              'per worker, of which CPU %.5fs; workers busy %.0f%%), total %.1fs; trsi.prepare %d times (%d in the '
              'warm-up, kept); load average %.2f; peak RSS of the parent %.0f MB'
              % (pair, tf, len(df), (' -> ' + info['file']) if info['file'] else ' (not written)', info['t_prep'],
                 info['t_run'], w, info['busy'], info['busy'] / max(info['settings'], 1),
                 info['cpu'] / max(info['settings'], 1), 100.0 * info['busy'] / max(info['t_run'] * w, 1e-9),
                 info['t_total'], info['prepares'], cell['prepares'], os.getloadavg()[0], peak_rss_mb()), flush=True)
        print('  rows with zero_qty > 0: %d; rows with at least 30 trades in each half: %d (largest smaller half: %d '
              'trades), of which positive in both fair halves: %d'
              % (info['rows_zero_qty'], info['rows_30_trades_each_half'], info['max_trades_half'],
                 info['rows_candidates']), flush=True)
    _G.clear()
    return df, info


def estimate_cell(pair, tf, workers=MAX_WORKERS, sample=96, seed=20261130, verbose=True):
    """Estimated time of the full cell from ONE process: the real preparation (warm-up), then `sample` random
    signal settings each prepared and simulated with its 6 exit settings, timed; run time = mean per signal
    setting x 3,840 / workers. Two estimates: from the wall clock (the machine as loaded as it is now) and
    from this process' CPU time (the workers each having a free CPU). Writes nothing."""
    tf = str(tf)
    cell = prepare_cell(pair, tf, None, verbose)
    rng = np.random.default_rng(seed)
    XP = [exit_params(x) for x in EXITS]
    pick = sorted(int(i) for i in rng.choice(len(SIGNALS), size=min(sample, len(SIGNALS)), replace=False))
    tt, cc, tp = [], [], []
    n_el = 0
    t0 = time.time()
    for si in pick:
        t = time.time()
        c = time.process_time()
        sp = signal_params(SIGNALS[si])
        Pp = trsi.prepare(pair, tf, sp)
        _check_prepared(sp, Pp, pair, tf)
        tp.append(time.time() - t)
        for X in XP:
            R = trsi.simulate(Pp, X)
            s = trsi.summary(Pp, R)
            _check_run(X, Pp, R, s)
            n_el += s['h1_trades'] >= 30 and s['h2_trades'] >= 30
        tt.append(time.time() - t)
        cc.append(time.process_time() - c)
        del Pp
    if _cache_keys() != cell['cache_keys']:
        raise RuntimeError('the sample recomputed a cached series')
    n_sig = len(SIGNALS)
    w = max(workers, 1)
    run_wall = float(np.mean(tt)) * n_sig / w
    run_cpu = float(np.mean(cc)) * n_sig / w
    est = dict(pair=pair, tf=tf, bars=cell['bars'], n_sub=cell['mag']['n_sub'], settings=N_GRID, sampled_signal=len(pick),
               sampled_settings=len(pick) * len(XP), t_prep=cell['t_prep'], cpu_prep=cell['cpu_prep'],
               prepare_mean=float(np.mean(tp)), per_signal_setting=float(np.mean(tt)),
               per_setting=float(np.mean(tt)) / len(XP), workers=workers, est_run=run_wall,
               est_total=cell['t_prep'] + run_wall, est_total_free_cpus=cell['cpu_prep'] + run_cpu,
               sampled_eligible=int(n_el), t_sample=time.time() - t0, load1=os.getloadavg()[0], peak_rss_mb=peak_rss_mb())
    if verbose:
        print('  %s %s estimate: prep %.1fs + 3,840 signal settings x %.4fs (prepare %.4fs + 6 x simulate/summary; %d '
              'sampled) / %d workers = %.1fs runs -> %.1fs total (%.2f min) at the present load (load average %.2f); '
              'by CPU time: %.1fs (%.2f min) with a free CPU per worker; peak RSS so far %.0f MB; sampled settings '
              'with 30+ trades in each half: %d of %d'
              % (pair, tf, est['t_prep'], est['per_signal_setting'], est['prepare_mean'], len(pick), workers,
                 est['est_run'], est['est_total'], est['est_total'] / 60.0, est['load1'], est['est_total_free_cpus'],
                 est['est_total_free_cpus'] / 60.0, est['peak_rss_mb'], n_el, len(pick) * len(XP)), flush=True)
    _G.clear()
    return est


# ---------------------------------------------------------------------------------------------
# command line
# ---------------------------------------------------------------------------------------------
def _main_one(argv):
    ap = argparse.ArgumentParser(prog='calib_trsi.py --one', description='the full summary of one setting, as JSON')
    ap.add_argument('pair', choices=PAIRS)
    ap.add_argument('tf', choices=TFS)
    ap.add_argument('p', help='JSON object of the p_ values of the setting')
    ap.add_argument('--path', choices=tuple(trsi.PATHS), default=PATH)
    ap.add_argument('--cost', choices=tuple(trsi.COSTS), default=COST)
    ap.add_argument('--off-grid', action='store_true', help='accept values that are not in the grid')
    a = ap.parse_args(argv)
    try:
        raw = json.loads(a.p)
        if not isinstance(raw, dict):
            raise ValueError('the p_ values must be a JSON object')
        out = one(a.pair, a.tf, raw, a.path, a.cost, a.off_grid)
    except ValueError as e:
        print('calib_trsi.py --one: %s' % e, file=sys.stderr)
        return 2
    print(json.dumps(out, default=_json_default))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--one' in argv:
        argv.remove('--one')
        return _main_one(argv)
    ap = argparse.ArgumentParser(description='Triple RSI Pullback FGF [Update 1] calibration grid (CALIB_SPEC.md)')
    ap.add_argument('pair', choices=PAIRS)
    ap.add_argument('tfs', nargs='+')
    ap.add_argument('--workers', type=int, default=MAX_WORKERS)
    ap.add_argument('--out-dir', default=None)
    ap.add_argument('--estimate', action='store_true', help='time a sample in one process; write nothing')
    ap.add_argument('--sample', type=int, default=96, help='--estimate: sampled signal settings')
    a = ap.parse_args(argv)
    for tf in a.tfs:
        if tf not in TFS:
            ap.error('unknown TF %r (one of %s)' % (tf, ', '.join(TFS)))
    workers = max(1, min(int(a.workers), MAX_WORKERS))
    if workers != a.workers:
        print('workers capped at %d' % workers, flush=True)
    t0 = time.time()
    for tf in a.tfs:
        if a.estimate:
            print('== calib %s %s %s: estimate ==' % (STRATEGY, a.pair, tf), flush=True)
            est = estimate_cell(a.pair, tf, workers, a.sample)
            print('ESTIMATE ' + json.dumps(est), flush=True)
        else:
            print('== calib %s %s %s: %d settings (%d signal settings x %d exit settings), path %s, cost %s =='
                  % (STRATEGY, a.pair, tf, n_settings(a.pair, tf), len(SIGNALS), len(EXITS), PATH, COST), flush=True)
            run_cell(a.pair, tf, workers, a.out_dir)
        _free_caches()
    print('all done in %.1fs' % (time.time() - t0), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
