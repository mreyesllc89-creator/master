"""calib_fgft.py: Stage A of the search of the FlashGold Direction Filter's TIME settings on every host
strategy (FGFT_SPEC.md sections 3-4), on the canonical replica modules in $W (never edited; the filter
module fgf.py is wrapped in this process by a permissions cache, see below).

Usage (python3 -I; $W = the parent directory of this file's directory)
  calib_fgft.py HOST PAIR TF [TF ...] [--workers 2] [--out-dir DIR]
      runs the full grid of every (PAIR, TF) cell of HOST and writes
      $W/out/calib_fgft_<host>_<PAIR>_<TF>.parquet (one row per setting) and
      $W/out/calib_fgft_<host>_dims.json (DIMS). HOST in xpw, xpw23, apex, hrd, danny, gvl, fgds, amvi, fgv5,
      trsi; PAIR in BTC, XAU, BTCB; TF in 5, 15, 30, 60, 120, 240. Files are written to a temporary name
      first; safe to re-run. Prints the timing of every cell.
  calib_fgft.py --one HOST PAIR TF '<json of p_ values>' [--path tv|mag] [--cost tv|ours|stress] [--off-grid]
                [--no-cache]
      prints the full summary of ONE setting as one JSON document on stdout (default path mag, cost ours).
      The wrappers $W/calib_fgft_<host>.py take the same arguments without HOST (calib_analyze.py calls
      `calib_fgft_<host>.py --one PAIR TF '<json>' --path .. --cost ..`).
  calib_fgft.py --estimate HOST PAIR TF [TF ...] [--workers 2] [--sample 12]
      times the cell's preparation and a random sample of settings in ONE process and prints the estimated
      time of the full cell; writes nothing (the permissions it needs go to the cache).

The grid (per host; the same in every cell): see notes.md and DIMS.
  fgfOn {True, False}; with the filter on: fgfTf {5, 15, 30, 60, 120, 240, D} x zoneMode {follow, default, off}
  x fgfLast {Until next signal, Minutes 60 / 240 / 1440, Candles 1 / 3 / 10} (two dims: fgfLast + lastLen)
  x fgfCheck {Tick, Candle close} = 294 filter settings (Tick and Candle close are the SAME code path on closed history
  bars in fgf.py, so the 147 "Candle close" settings are byte-identical duplicates of the "Tick" ones; kept because the
  spec grid names them, see notes.md); host side inv {False, True} x blkClose {True, False} (xpw, apex, hrd; None
  elsewhere). Rows: 2 control rows (filter off, inv False / True, every filter dim None)
  first, then the 294 x 2 x (2 or 1) filter rows. 1178 or 590 rows per cell.
Every other input: the filter's at fgf.DEFAULTS, the host's at its calibration default (calib_<host>.py
DEFAULT_P, same sizing decisions; xpw: SCRIPT_DEFAULT, trailUnit price). Scored with path 'mag', cost 'ours'.

Columns: p_<dim> for every dimension of DIMS (null = unused), then the resolved filter inputs that the
composite dimensions set (fgfParentTf, fgfZTf1, fgfZTf2, fgfZTf3, fgfUseZones, fgfMinutes, fgfBars; null on
the control rows), perm_buy_share / perm_sell_share (share of window bars on which the host's own permission
arrays allow a long / a short; NaN where the host has none, e.g. the long-only trsi has no sell share),
floor_ok, then every scalar field of the host's summary in the host's order (fgv5: the R-based scoring of
calib_fgv5). The parquet key-value metadata "calib" holds strategy, host, pair, tf, path, cost, settings, the
window, the host default setting and sizing, the fixed filter inputs, the thinning, the sha256 of fgf.py, the
host module and its calib runner as imported, and the columns dropped (text fields).

Permissions cache: fgf.fgf_permissions is replaced in this process by cached_permissions(): the same
signature, the frame reduced to the columns the hosts read (t_close, buyOk, sellOk, open_, sigOk, sigDir,
newSig, level) and saved under $W/fgft/perm_cache/<PAIR>_<TF>/<hash>.parquet keyed on (pair, chart TF,
start, end, the full fgf._params). The file metadata also holds the sha256 of fgf.py and the size / mtime signature of
the pair's bar files under $W/data (data_sig); a frame whose metadata does not match is recomputed and rewritten, so a
rebuilt pair (BTCB) is never served stale. Shared by every host of a cell.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import importlib
import json
import math
import multiprocessing as mp
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.realpath(__file__))
W = os.path.dirname(HERE)
for _p in (W, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fgf  # noqa: E402

HOSTS = ('xpw', 'xpw23', 'apex', 'hrd', 'danny', 'gvl', 'fgds', 'amvi', 'fgv5', 'trsi')
PAIRS = ('BTC', 'XAU', 'BTCB')
TFS = ('5', '15', '30', '60', '120', '240')
STAGE_A_TFS = ('15', '60', '240')
STAGE_A_PAIRS = ('BTC', 'XAU')
MAX_WORKERS = 2
PATH = 'mag'
COST = 'ours'
COSTS = ('tv', 'ours', 'stress')
PATHS = ('tv', 'mag')
BTCB_WINDOW = (1698796800, 1731801600)       # 2023-11-01 .. 2024-11-17 UTC (the year before the Bitstamp window)
OUT_DIR = os.path.join(W, 'out')
PERM_DIR = os.path.join(HERE, 'perm_cache')
CHUNK = 4                                     # filter settings per worker task

# ---------------------------------------------------------------------------------------------
# the grid (FGFT_SPEC.md section 3)
# ---------------------------------------------------------------------------------------------
# THIN: values dropped by the thinning rule of spec test 7 (in order: fgfTf "5", then "Minutes 60", then
# zoneMode "default"); empty = nothing thinned. Set after the timing test; recorded in DIMS and notes.md.
THIN: tuple = ()
_ALL_FILTER_TFS = ('5', '15', '30', '60', '120', '240', 'D')
_ALL_ZONE_MODES = ('follow', 'default', 'off')
_ALL_MINUTES = (60, 240, 1440)
_ALL_CANDLES = (1, 3, 10)
UNTIL, MINUTES, CANDLES = 'Until next signal', 'Minutes', 'Candles'
LASTS = (UNTIL, MINUTES, CANDLES)
CHECKS = ('Tick', 'Candle close')
INVS = (False, True)
BLKS = (True, False)
HAS_BLK = {'xpw': True, 'apex': True, 'hrd': True}       # the other hosts have no blocked-signal close input
FILTER_TFS = tuple(t for t in _ALL_FILTER_TFS if ('fgfTf', t) not in THIN)
ZONE_MODES = tuple(z for z in _ALL_ZONE_MODES if ('zoneMode', z) not in THIN)
MINUTES_LENS = tuple(m for m in _ALL_MINUTES if ('lastLen', m) not in THIN)
CANDLES_LENS = tuple(c for c in _ALL_CANDLES if ('lastLen', c) not in THIN)
LAST_LENS = tuple(sorted(set(MINUTES_LENS) | set(CANDLES_LENS)))
FILTER_DIMS = ('fgfTf', 'zoneMode', 'fgfLast', 'lastLen', 'fgfCheck')
DEFAULT_FILTER = {'fgfTf': '60', 'zoneMode': 'default', 'fgfLast': UNTIL, 'lastLen': None, 'fgfCheck': 'Tick'}
# the filter's other inputs: fgf.DEFAULTS (named here so that the file metadata states them)
FIXED_FILTER = {k: fgf.DEFAULTS[k] for k in ('fgfBandAtr', 'fgfAgainst', 'fgfBurstAtr', 'fgfLvMode', 'fgfAllowBuy',
                                             'fgfAllowSell', 'fgfPreClose', 'fgfHtfClosed', 'fgfRsiLen', 'fgfFastLen',
                                             'fgfMinAligned', 'fgfFlatParent', 'fgfIgnoreNa')}
FILTER_KEYS = ('fgfOn', 'fgfTf', 'fgfParentTf', 'fgfZTf1', 'fgfZTf2', 'fgfZTf3', 'fgfUseZones', 'fgfLast',
               'fgfMinutes', 'fgfBars', 'fgfCheck')
INPUT_COLS = (('fgfParentTf', str), ('fgfZTf1', str), ('fgfZTf2', str), ('fgfZTf3', str), ('fgfUseZones', bool),
              ('fgfMinutes', int), ('fgfBars', int))
INPUT_NAMES = tuple(k for k, _ in INPUT_COLS)
PERM_COLS = ('perm_buy_share', 'perm_sell_share')
_PA_TYPE = {str: pa.string(), int: pa.int64(), float: pa.float64(), bool: pa.bool_()}
_DIM_TYPE = {'fgfOn': bool, 'fgfTf': str, 'zoneMode': str, 'fgfLast': str, 'lastLen': int, 'fgfCheck': str,
             'inv': bool, 'blkClose': bool}

DIM_DOC = {
    'fgfOn': 'direction filter: Enable filter (False = the control rows: every filter dimension None, blkClose None)',
    'fgfTf': 'Filter timeframe (fgfTf); the chart timeframe may be above or below it',
    'zoneMode': 'follow = parent T, zones T / 2T / 4T (D: D / W / M); default = parent 60, zones 60 / 120 / 240; off = '
                'fgfUseZones False with the parent and zones at the file defaults (parent 60), listed once per fgfTf. '
                'fgf._signal_arm reads parent_side in the raw signal condition whatever fgfUseZones is, but on this data '
                'another parent (240; 15 for fgfTf D) gave byte-identical permissions with the zones off (checked on XAU '
                '240 and BTC 60): no effect of the parent was found, see notes.md',
    'fgfLast': 'Permission lasts: Until next signal / Minutes (lastLen minutes) / Candles (lastLen filter candles)',
    'lastLen': 'length of the permission: 60 / 240 / 1440 with Minutes, 1 / 3 / 10 with Candles; None with Until next signal',
    'fgfCheck': 'Check price on: Tick / Candle close. Stage A CANNOT tell them apart: on closed history bars fgf.py runs '
                'the same code path for both (clock t_close, value close), so every Candle close row is a byte-identical '
                'copy of its Tick row and this dimension carries no information (rule C counts identical results once). '
                '"Candle open" (clock t_open, value open) IS modelled on history but is outside the spec grid; see notes.md',
    'inv': 'Inverted direction (Update 1 / the host\'s own direction input): the opposite side at the same entries',
    'blkClose': 'Blocked entry still closes the other side (xpw / apex / hrd; None with the filter off and on hosts without it)',
}


def thinned_of(name):
    return [v for d, v in THIN if d == name]


def build_dims(host):
    """DIMS of a host: name, values, kind, default, unused_when (+ doc, thinned)."""
    has_blk = HAS_BLK.get(host, False)
    off = {'fgfOn': False}
    D = [
        {'name': 'fgfOn', 'values': [True, False], 'kind': 'categorical', 'default': True},
        {'name': 'fgfTf', 'values': list(FILTER_TFS), 'kind': 'ordinal', 'default': '60', 'unused_when': dict(off)},
        {'name': 'zoneMode', 'values': list(ZONE_MODES), 'kind': 'categorical', 'default': 'default', 'unused_when': dict(off)},
        {'name': 'fgfLast', 'values': list(LASTS), 'kind': 'categorical', 'default': UNTIL, 'unused_when': dict(off)},
        {'name': 'lastLen', 'values': list(LAST_LENS), 'kind': 'ordinal', 'default': None,
         'unused_when': {'fgfLast': UNTIL}, 'values_by_fgfLast': {MINUTES: list(MINUTES_LENS), CANDLES: list(CANDLES_LENS)}},
        {'name': 'fgfCheck', 'values': list(CHECKS), 'kind': 'categorical', 'default': 'Tick', 'unused_when': dict(off)},
        {'name': 'inv', 'values': list(INVS), 'kind': 'categorical', 'default': False},
        {'name': 'blkClose', 'values': list(BLKS) if has_blk else [], 'kind': 'categorical',
         'default': True if has_blk else None, 'unused_when': dict(off), 'host_has': has_blk},
    ]
    for d in D:
        d['doc'] = DIM_DOC[d['name']]
        th = thinned_of(d['name'])
        if th:
            d['thinned'] = th
    return D


DIM_NAMES = ('fgfOn', 'fgfTf', 'zoneMode', 'fgfLast', 'lastLen', 'fgfCheck', 'inv', 'blkClose')


def strategy_name(host):
    return 'fgft_%s' % host


def default_setting(host):
    """The row of the file-default filter setting: fgfOn True, fgfTf 60, zoneMode default, Until next signal,
    Tick, inv False, blkClose True / None (what calib_analyze reports as the default)."""
    return {'fgfOn': True, 'fgfTf': '60', 'zoneMode': 'default', 'fgfLast': UNTIL, 'lastLen': None, 'fgfCheck': 'Tick',
            'inv': False, 'blkClose': True if HAS_BLK.get(host, False) else None}


# the filter settings, in DIMS order (fgfTf, zoneMode, fgfLast / lastLen, fgfCheck)
def _lasts():
    out = [(UNTIL, None)]
    out += [(MINUTES, m) for m in MINUTES_LENS]
    out += [(CANDLES, c) for c in CANDLES_LENS]
    return out


FSETTINGS = [{'fgfTf': t, 'zoneMode': z, 'fgfLast': l, 'lastLen': n, 'fgfCheck': c}
             for t in FILTER_TFS for z in ZONE_MODES for (l, n) in _lasts() for c in CHECKS]
N_FILTER = len(FSETTINGS)                              # 294 without thinning
# SIGNALS: what prepare() takes: None = the filter off (control), else a filter setting
SIGNALS = [None] + FSETTINGS


def exits_for(host, sig):
    """The host-side rows of one signal setting: inv x blkClose (blkClose None with the filter off and on hosts
    without the input)."""
    blks = BLKS if (sig is not None and HAS_BLK.get(host, False)) else (None,)
    return [{'inv': i, 'blkClose': b} for i in INVS for b in blks]


def merge(sig, x):
    d = {'fgfOn': sig is not None}
    for k in FILTER_DIMS:
        d[k] = None if sig is None else sig[k]
    d.update(x)
    return {k: d[k] for k in DIM_NAMES}


def grid(host, sig_idx=None):
    """Every setting of a host's cell, in file order (the same in every cell)."""
    idx = range(len(SIGNALS)) if sig_idx is None else sig_idx
    return [merge(SIGNALS[si], x) for si in idx for x in exits_for(host, SIGNALS[si])]


def n_settings(host):
    return sum(len(exits_for(host, s)) for s in SIGNALS)


def key(p):
    return tuple(p[k] for k in DIM_NAMES)


_ROWS: dict = {}


def row_of(host, p):
    """Row number of a canonical setting in the host's grid file (None off the grid)."""
    if host not in _ROWS:
        _ROWS[host] = {key(q): i for i, q in enumerate(grid(host))}
    return _ROWS[host].get(key(p))


def in_grid(host, p):
    return row_of(host, p) is not None


def tf_set(t, mode):
    """(fgfParentTf, fgfZTf1, fgfZTf2, fgfZTf3) of a filter timeframe and a zoneMode."""
    if mode == 'follow':
        if str(t).upper() == 'D':
            return 'D', 'D', 'W', 'M'
        m = int(str(t))
        return str(m), str(m), str(2 * m), str(4 * m)
    return fgf.DEFAULTS['fgfParentTf'], fgf.DEFAULTS['fgfZTf1'], fgf.DEFAULTS['fgfZTf2'], fgf.DEFAULTS['fgfZTf3']


def filter_params(sig):
    """A filter setting (or None = off) as the 11 fgf inputs it sets (strings for timeframes, ints for the
    lengths); everything else of the filter stays at fgf.DEFAULTS."""
    if sig is None:
        fp = {k: fgf.DEFAULTS[k] for k in FILTER_KEYS}
        fp['fgfOn'] = False
        return fp
    par, z1, z2, z3 = tf_set(sig['fgfTf'], sig['zoneMode'])
    fp = {'fgfOn': True, 'fgfTf': str(sig['fgfTf']), 'fgfParentTf': par, 'fgfZTf1': z1, 'fgfZTf2': z2, 'fgfZTf3': z3,
          'fgfUseZones': sig['zoneMode'] != 'off', 'fgfLast': str(sig['fgfLast']),
          'fgfMinutes': int(fgf.DEFAULTS['fgfMinutes']), 'fgfBars': int(fgf.DEFAULTS['fgfBars']),
          'fgfCheck': str(sig['fgfCheck'])}
    if sig['fgfLast'] == MINUTES:
        fp['fgfMinutes'] = int(sig['lastLen'])
    elif sig['fgfLast'] == CANDLES:
        fp['fgfBars'] = int(sig['lastLen'])
    return fp


def inputs_of(p):
    """The INPUT_COLS of a setting (None on the control rows)."""
    if not p['fgfOn']:
        return {k: None for k in INPUT_NAMES}
    fp = filter_params({k: p[k] for k in FILTER_DIMS})
    return {k: fp[k] for k in INPUT_NAMES}


def _is_num(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, (bool, np.bool_))


def _typed(name, v, off_grid):
    ty = _DIM_TYPE[name]
    if ty is bool:
        if not (isinstance(v, (bool, np.bool_)) or (_is_num(v) and v in (0, 1))):
            raise ValueError('%s: %r is not a boolean' % (name, v))
        return bool(v)
    if ty is int:
        if not _is_num(v) or int(v) != v or int(v) < 1:
            raise ValueError('%s: %r is not a positive integer' % (name, v))
        return int(v)
    if name == 'fgfTf':
        if isinstance(v, bool) or not isinstance(v, (str, int, np.integer)):
            raise ValueError('fgfTf: %r is not a timeframe' % (v,))
        s = str(v).strip()
        if s.upper() == 'D':
            return 'D'
        if not s.isdigit() or int(s) <= 0:
            raise ValueError('fgfTf: %r is not a timeframe in minutes or "D"' % (v,))
        return str(int(s))
    if not isinstance(v, str):
        raise ValueError('%s: %r is not a text value' % (name, v))
    return v


def normalize(host, raw, off_grid=False):
    """A setting given as a mapping of p_ values (keys with or without 'p_'; None / NaN / missing = unused)
    -> the canonical dict over DIM_NAMES. Unused dimensions are set to None whatever was given (every filter
    dimension and blkClose with fgfOn False; lastLen with Until next signal; blkClose on a host without it).
    Raises ValueError for an unknown key, a missing used dimension, a wrong type, or (unless off_grid) a value
    that is not in the grid (lastLen must be a Minutes length with Minutes, a Candles length with Candles)."""
    if not isinstance(raw, dict):
        raise ValueError('the p_ values must be a JSON object')
    vals = {}
    for k, v in raw.items():
        k = k[2:] if isinstance(k, str) and k.startswith('p_') else k
        if k not in DIM_NAMES:
            raise ValueError('unknown dimension %r (one of %s)' % (k, ', '.join(DIM_NAMES)))
        if isinstance(v, float) and math.isnan(v):
            v = None
        vals[k] = v
    out = {}
    if vals.get('fgfOn') is None:
        raise ValueError('dimension fgfOn has no value')
    out['fgfOn'] = _typed('fgfOn', vals['fgfOn'], off_grid)
    if vals.get('inv') is None:
        raise ValueError('dimension inv has no value')
    out['inv'] = _typed('inv', vals['inv'], off_grid)
    if not out['fgfOn']:
        for k in FILTER_DIMS:
            out[k] = None
        out['blkClose'] = None
        return {k: out[k] for k in DIM_NAMES}
    for k in ('fgfTf', 'zoneMode', 'fgfLast', 'fgfCheck'):
        if vals.get(k) is None:
            raise ValueError('dimension %r has no value' % k)
        out[k] = _typed(k, vals[k], off_grid)
    if out['zoneMode'] not in _ALL_ZONE_MODES:
        raise ValueError('zoneMode: %r is not one of %r' % (out['zoneMode'], _ALL_ZONE_MODES))
    if out['fgfLast'] not in LASTS:
        raise ValueError('fgfLast: %r is not one of %r' % (out['fgfLast'], LASTS))
    if out['fgfCheck'] not in CHECKS:
        raise ValueError('fgfCheck: %r is not one of %r' % (out['fgfCheck'], CHECKS))
    if out['fgfLast'] == UNTIL:
        out['lastLen'] = None
    else:
        if vals.get('lastLen') is None:
            raise ValueError('dimension lastLen has no value (fgfLast %s)' % out['fgfLast'])
        out['lastLen'] = _typed('lastLen', vals['lastLen'], off_grid)
    if HAS_BLK.get(host, False):
        if vals.get('blkClose') is None:
            raise ValueError('dimension blkClose has no value')
        out['blkClose'] = _typed('blkClose', vals['blkClose'], off_grid)
    else:
        out['blkClose'] = None
    if not off_grid:
        if out['fgfTf'] not in FILTER_TFS:
            raise ValueError('fgfTf: %r is not in the grid %r' % (out['fgfTf'], FILTER_TFS))
        if out['zoneMode'] not in ZONE_MODES:
            raise ValueError('zoneMode: %r is not in the grid %r' % (out['zoneMode'], ZONE_MODES))
        if out['fgfLast'] == MINUTES and out['lastLen'] not in MINUTES_LENS:
            raise ValueError('lastLen: %r is not a Minutes length of the grid %r' % (out['lastLen'], MINUTES_LENS))
        if out['fgfLast'] == CANDLES and out['lastLen'] not in CANDLES_LENS:
            raise ValueError('lastLen: %r is not a Candles length of the grid %r' % (out['lastLen'], CANDLES_LENS))
    return {k: out[k] for k in DIM_NAMES}


# ---------------------------------------------------------------------------------------------
# the permissions cache (a wrapper of fgf.fgf_permissions in this process)
# ---------------------------------------------------------------------------------------------
PERM_FRAME_COLS = ('t_close', 'buyOk', 'sellOk', 'open_', 'sigOk', 'sigDir', 'newSig', 'level')
_PERM_DTYPE = {'t_close': np.int64, 'buyOk': bool, 'sellOk': bool, 'open_': bool, 'sigOk': bool, 'sigDir': np.int64,
               'newSig': bool, 'level': np.float64}
PERM_STATS = {'hits': 0, 'misses': 0, 'bypass': 0, 'seconds_compute': 0.0, 'seconds_read': 0.0}
PERM_CACHE_ENABLED = True
_REAL_PERMISSIONS = getattr(fgf.fgf_permissions, '_fgft_real', fgf.fgf_permissions)


def _sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


FGF_SHA = _sha256(fgf.__file__)
_DATA_TFS = ('1', '5', '15', '30', '60', '120', '240', 'D', 'W', 'M')      # the bar files fgf._bars can read for a pair
_DATA_SIG: dict = {}


def data_sig(pair):
    """Identity of the bar files fgf._bars can read for a pair: [name, size, mtime_ns] of every existing
    $W/data/<pair>_<tf>.parquet (tf in _DATA_TFS). Part of the permissions-cache metadata (a rebuilt file, e.g. BTCB,
    invalidates the cached frames of the pair) and of the output file metadata (data_files)."""
    pair = str(pair)
    if pair not in _DATA_SIG:
        out = []
        for t in _DATA_TFS:
            f = os.path.join(fgf.DATA, '%s_%s.parquet' % (pair, t))
            if os.path.exists(f):
                st = os.stat(f)
                out.append([os.path.basename(f), int(st.st_size), int(st.st_mtime_ns)])
        _DATA_SIG[pair] = out
    return _DATA_SIG[pair]


def perm_key(pair, chart_tf, start, end, params):
    """The cache key: pair, chart timeframe name, window, and the FULL resolved filter params."""
    P = fgf._params(params)
    return (str(pair), fgf._tf_name(chart_tf), int(start), int(end), tuple((k, repr(P[k])) for k in sorted(P)))


def perm_path(k):
    h = hashlib.sha1(json.dumps(k, sort_keys=False).encode()).hexdigest()[:24]
    return os.path.join(PERM_DIR, '%s_%s' % (k[0], k[1]), h + '.parquet')


def _frame_from_arrays(arrs, w0):
    n = len(arrs['t_close'])
    return pd.DataFrame({c: arrs[c] for c in PERM_FRAME_COLS}, index=pd.RangeIndex(w0, w0 + n))


def _write_atomic(path, writer):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp%d' % os.getpid()
    writer(tmp)
    os.replace(tmp, path)


def cached_permissions(pair, chart_tf, start, end, params=None):
    """fgf.fgf_permissions with the result reduced to PERM_FRAME_COLS and cached on disk (see the module doc).
    With PERM_CACHE_ENABLED False the real function is called and reduced (no file is read or written)."""
    k = perm_key(pair, chart_tf, start, end, params)
    path = perm_path(k) if PERM_CACHE_ENABLED else None
    meta_want = {'key': list(k[:4]) + [list(x) for x in k[4]], 'fgf_sha256': FGF_SHA, 'data_sig': data_sig(pair)}
    if path is not None and os.path.exists(path):
        t0 = time.time()
        try:
            t = pq.read_table(path)
            md = t.schema.metadata or {}
            meta = json.loads(md.get(b'fgft_perm', b'null').decode())
        except Exception as e:                      # noqa: BLE001  (a damaged file is recomputed)
            meta, t = None, None
            print('perm cache: unreadable %s (%s): recomputing' % (path, e), file=sys.stderr, flush=True)
        if (meta is not None and meta.get('key') == meta_want['key'] and meta.get('fgf_sha256') == FGF_SHA
                and meta.get('data_sig') == meta_want['data_sig']):
            arrs = {c: np.ascontiguousarray(t.column(c).to_numpy(zero_copy_only=False), dtype=_PERM_DTYPE[c])
                    for c in PERM_FRAME_COLS}
            w0 = int(meta['w0'])
            PERM_STATS['hits'] += 1
            PERM_STATS['seconds_read'] += time.time() - t0
            return _frame_from_arrays(arrs, w0)
    t0 = time.time()
    df = _REAL_PERMISSIONS(pair, chart_tf, start, end, params)
    PERM_STATS['seconds_compute'] += time.time() - t0
    arrs = {c: np.ascontiguousarray(df[c].to_numpy(), dtype=_PERM_DTYPE[c]) for c in PERM_FRAME_COLS}
    w0 = int(df.index[0]) if len(df) else 0
    out = _frame_from_arrays(arrs, w0)
    if path is None:
        PERM_STATS['bypass'] += 1
        return out
    PERM_STATS['misses'] += 1
    P = fgf._params(params)
    meta = dict(meta_want, w0=w0, rows=int(len(df)), pair=str(pair), chart_tf=fgf._tf_name(chart_tf), start=int(start),
                end=int(end), params={kk: P[kk] for kk in sorted(P) if P[kk] != fgf.DEFAULTS[kk]},
                buy_share=float(arrs['buyOk'].mean()) if len(df) else None,
                sell_share=float(arrs['sellOk'].mean()) if len(df) else None,
                open_share=float(arrs['open_'].mean()) if len(df) else None, written=time.strftime('%Y-%m-%d %H:%M:%S'))
    tbl = pa.Table.from_arrays([pa.array(arrs[c], type=_PA_TYPE[{np.int64: int, bool: bool, np.float64: float}[_PERM_DTYPE[c]]])
                                for c in PERM_FRAME_COLS], names=list(PERM_FRAME_COLS))
    tbl = tbl.replace_schema_metadata({b'fgft_perm': json.dumps(meta, default=_json_default).encode()})
    _write_atomic(path, lambda tmp: pq.write_table(tbl, tmp, compression='zstd'))
    try:
        with open(os.path.join(PERM_DIR, 'index.jsonl'), 'a') as f:
            f.write(json.dumps({'file': os.path.relpath(path, PERM_DIR), 'pair': meta['pair'], 'chart_tf': meta['chart_tf'],
                                'start': meta['start'], 'end': meta['end'], 'params': meta['params'], 'rows': meta['rows'],
                                'buy_share': meta['buy_share'], 'sell_share': meta['sell_share'],
                                'open_share': meta['open_share']}, default=_json_default) + '\n')
    except OSError:
        pass
    return out


cached_permissions._fgft_real = _REAL_PERMISSIONS     # type: ignore[attr-defined]


def install_perm_cache():
    """Make every host's `fgf.fgf_permissions(...)` call go through the cache (module attribute, not a file)."""
    if fgf.fgf_permissions is not cached_permissions:
        fgf.fgf_permissions = cached_permissions


def real_permissions(pair, chart_tf, start, end, params=None):
    """The canonical fgf.fgf_permissions, bypassing the cache (tests)."""
    return _REAL_PERMISSIONS(pair, chart_tf, start, end, params)


def perm_meta(pair, chart_tf, start, end, params):
    """The metadata of a cached frame (None when not cached)."""
    path = perm_path(perm_key(pair, chart_tf, start, end, params))
    if not os.path.exists(path):
        return None
    md = pq.read_schema(path).metadata or {}
    return json.loads(md[b'fgft_perm'].decode()) if b'fgft_perm' in md else None


def _filter_series_key(fp):
    """What fgf's filter-series cache depends on among our keys (everything but the chart-level duration / check)."""
    return (fp['fgfTf'], fp['fgfParentTf'], fp['fgfZTf1'], fp['fgfZTf2'], fp['fgfZTf3'], fp['fgfUseZones'])


def build_perm_cache(pair, tf, windows, verbose=False):
    """Compute (or find) the permissions of every filter setting of a cell for every (start, end) in
    windows, in the order of fgf's filter-series cache, dropping the series between keys. Returns timing."""
    t0 = time.time()
    order = sorted(range(N_FILTER), key=lambda i: (_filter_series_key(filter_params(FSETTINGS[i])), i))
    h0, m0 = PERM_STATS['hits'], PERM_STATS['misses']
    last = None
    for i in order:
        fp = filter_params(FSETTINGS[i])
        fk = _filter_series_key(fp)
        if last is not None and fk != last:
            fgf._FILTER.clear()
        last = fk
        for (s, e) in windows:
            cached_permissions(pair, tf, s, e, fp)
    fgf._FILTER.clear()
    info = dict(settings=N_FILTER, windows=len(windows), hits=PERM_STATS['hits'] - h0, misses=PERM_STATS['misses'] - m0,
                seconds=time.time() - t0)
    if verbose:
        print('  permissions cache %s %s: %d settings x %d windows: %d hits, %d computed, %.1fs'
              % (pair, tf, N_FILTER, len(windows), info['hits'], info['misses'], info['seconds']), flush=True)
    return info


# ---------------------------------------------------------------------------------------------
# the hosts
# ---------------------------------------------------------------------------------------------
def register_pair(pair):
    """BTCB (out-of-time): register its window and the BTC cost model on the imported module objects."""
    if pair != 'BTCB':
        return
    import run_tf
    for name in ('xpw23', 'apex', 'hrd', 'danny', 'gvl', 'fgds', 'amvi', 'fgv5', 'trsi'):
        try:
            M = importlib.import_module(name)
        except Exception:               # noqa: BLE001
            continue
        if isinstance(getattr(M, 'WINDOWS', None), dict):
            M.WINDOWS[pair] = BTCB_WINDOW
        C = getattr(M, 'COSTS', None)
        if isinstance(C, dict):
            for c in C:
                if isinstance(C[c], dict) and 'BTC' in C[c]:
                    C[c][pair] = C[c]['BTC']
        if isinstance(getattr(M, 'TICKER', None), dict):
            M.TICKER[pair] = M.TICKER['BTC']
        if isinstance(getattr(M, 'LOT_STEP', None), dict):
            M.LOT_STEP[pair] = M.LOT_STEP['BTC']
    run_tf.WINDOWS[pair] = BTCB_WINDOW
    for name in ('sweep_core', 'xpw', 'engine'):
        try:
            M = importlib.import_module(name)
        except Exception:               # noqa: BLE001
            continue
        if isinstance(getattr(M, 'LOT_STEP', None), dict) and 'BTC' in M.LOT_STEP:
            M.LOT_STEP[pair] = M.LOT_STEP['BTC']
        if isinstance(getattr(M, 'WINDOWS', None), dict):
            M.WINDOWS[pair] = BTCB_WINDOW


def _scalar_kind(v):
    if isinstance(v, (bool, np.bool_)):
        return bool
    if isinstance(v, (int, np.integer)):
        return int
    if isinstance(v, (float, np.floating)):
        return float
    return None


class Host:
    """One host strategy: how to prepare it with a filter setting and run one (inv, blkClose) row at the
    host's calibration default. Subclasses set name and implement _host_p, _prepare, _simulate, perm_arrays,
    echo_check; optionally warm_extra / floor / clear_setting_caches."""
    name = ''
    perm_keys = ('buyOk', 'sellOk')
    sizing = ''
    sub_in_P = False          # the host keeps the 1-minute sub-bar table only in the prepared input

    def __init__(self):
        self.C = importlib.import_module('calib_' + self.name)
        self.M = importlib.import_module(self.name) if self.name != 'xpw' else None
        self.has_blk = HAS_BLK.get(self.name, False)

    # --- the host's own setting
    def host_p(self, fgfOn, inv, blk):
        raise NotImplementedError

    def default_p(self):
        return self.host_p(True, False, True if self.has_blk else None)

    # --- prepare / simulate
    def prepare(self, pair, tf, sig, shared):
        """Prepared input of a filter setting (None = filter off) at the host default."""
        raise NotImplementedError

    def simulate(self, P, inv, blk, path, cost):
        """-> (summary dict of the host, floor_ok) for one host-side row."""
        raise NotImplementedError

    def warm(self, pair, tf):
        """Everything the settings share, built once per cell (signal arrays, sub-bar table, kernels): a dict."""
        return {}

    def perm_arrays(self, P):
        """(buy_ok, sell_ok) boolean arrays of the prepared input (sell None for a long-only host)."""
        raise NotImplementedError

    def resolved_filter(self, P):
        """The filter params the host resolved for the prepared input (a dict with fgf keys), or None."""
        return None

    def echo_check(self, P, fp):
        """Raise if the host did not resolve exactly the filter params given."""
        R = self.resolved_filter(P)
        if R is None:
            return
        want = fgf._params(fp)
        got = fgf._params({k: R[k] for k in fgf.DEFAULTS if k in R})
        diff = {k: (got.get(k), want.get(k)) for k in FILTER_KEYS if got.get(k) != want.get(k)}
        if diff:
            raise RuntimeError('%s.prepare did not resolve the filter params given: %r' % (self.name, diff))

    def clear_setting_caches(self):
        pass

    def perm_share(self, P):
        b, s = self.perm_arrays(P)
        sb = float(np.mean(np.asarray(b, dtype=bool))) if b is not None and len(b) else float('nan')
        ss = float(np.mean(np.asarray(s, dtype=bool))) if s is not None and len(s) else float('nan')
        return sb, ss

    def windows(self, pair, tf):
        """The (start, end) pairs this host asks fgf_permissions for (the pre-built cache)."""
        return [tuple(int(v) for v in self.window(pair))]

    def window(self, pair):
        return tuple(self.M.WINDOWS[pair])


class HostXpw(Host):
    name = 'xpw'
    sizing = ("SCRIPT_DEFAULT through calib_xpw.normalize(off_grid): rsiLen 13, lblRead, labels all, trail 2.0 / 1.0 in "
              "PRICE units, no stop, maxOpen 20; 10,000 capital, 10 % of closed equity per entry (run_tf / sweep_core)")
    sub_in_P = True

    def __init__(self):
        super().__init__()
        import run_tf
        import sweep_core
        self.run_tf = run_tf
        self.sc = sweep_core

    def window(self, pair):
        return tuple(self.run_tf.WINDOWS[pair])

    def host_p(self, fgfOn, inv, blk):
        raw = dict(self.C.SCRIPT_DEFAULT, fgfOn=bool(fgfOn), inv=bool(inv), blkClose=(blk if fgfOn else None))
        p, unit = self.C.normalize(raw, True)
        self.unit = unit
        return p

    def warm(self, pair, tf):
        p = self.default_p()
        sig = {k: p[k] for k in self.C.SIGNAL_DIMS}
        S = self.C.signal_arrays(pair, tf, sig)
        B = self.C.load_bars(pair, tf, S['rows'], S['t_close'])
        sub = self.sc.sub_bars(pair, tf, B['rows'])
        return dict(S=S, B=B, sub=sub, guarded=False)

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, True if sig is not None else None)
        hsig = {k: p[k] for k in self.C.SIGNAL_DIMS}
        perm = None
        if sig is not None:
            start, end = self.window(pair)
            df = fgf.fgf_permissions(pair, str(tf), start, end, filter_params(sig))
            if not np.array_equal(np.asarray(df.index, dtype=np.int64), shared['S']['rows']):
                raise RuntimeError('xpw: permission rows differ from the signal rows')
            perm = (np.ascontiguousarray(df['buyOk'].to_numpy(bool)), np.ascontiguousarray(df['sellOk'].to_numpy(bool)))
        P = self.C.prepare(pair, str(tf), hsig, S=shared['S'], B=shared['B'], perm=perm, sub=shared['sub'])
        P['_fgft_perm'] = perm
        if not shared.get('guarded'):
            x = {k: p[k] for k in self.C.EXIT_DIMS}
            self.C.guard(P, x)
            shared['guarded'] = True
        return P

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(P['fgfOn'], inv, blk)
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        R = self.C.simulate(P, x, path, self.unit)
        return dict(self.C.summary(P, R, x, cost)), True

    def perm_arrays(self, P):
        if P['perm'] is None:
            return None, None
        return P['perm'][0], P['perm'][1]

    def echo_check(self, P, fp):
        if fp['fgfOn']:
            if P['perm'] is None or P['perm'][0] is not P['_fgft_perm'][0] or P['perm'][1] is not P['_fgft_perm'][1]:
                raise RuntimeError('xpw: the injected permissions are not the ones the gates read')
        elif P['perm'] is not None or P['fgfOn']:
            raise RuntimeError('xpw: filter off but permissions present')


class HostXpw23(Host):
    name = 'xpw23'
    sizing = "FIXED_X: Fixed quantity 0.1 (qtyMode Fixed), additive halves, exits ATR(14) at the Pine defaults"

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.DEFAULT_P, fgfOn=bool(fgfOn), inv=bool(inv)))

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), sp)

    def resolved_filter(self, P):
        return P['params']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(True, inv, None)
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        X = self.C.exit_params(x, path, cost)
        R = self.M.simulate(P, X)
        self.C._check_run(X, R)
        s = self.C._row(P, R, path, cost)
        s = {k: v for k, v in s.items() if k not in self.C.TEXT_FIELDS}
        fl = self.C.floor_ok(x, self.C.cell_floor(P['pair'], P))
        return s, bool(fl)

    def perm_arrays(self, P):
        return P['buyOk'], P['sellOk']


class HostApex(Host):
    name = 'apex'
    sizing = "the file's own (apex.DEFAULTS; initial capital 1,000,000, Pine defaults), htfTimeframe 15, trailing off"
    perm_keys = ('buy_ok', 'sell_ok')

    def host_p(self, fgfOn, inv, blk):
        return self.C.setting_from(dict(self.C.DEFAULT, fgfOn=bool(fgfOn), inv=bool(inv), blkClose=(blk if fgfOn else None)))

    def prepare(self, pair, tf, sig, shared):
        cfg = self.host_p(sig is not None, False, True if sig is not None else None)
        pp = self.C.prepare_params(cfg)
        pp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), pp)

    def resolved_filter(self, P):
        return P['P']['_fgf']

    def simulate(self, P, inv, blk, path, cost):
        cfg = self.host_p(P['P']['fgfOn'], inv, blk)
        _, s = self.M.simulate(P, self.C.exit_params(cfg, path, cost))
        self.C._check_echo(cfg, s, path, cost)
        return {k: s[k] for k in self.C.SUM_COLS}, True

    def perm_arrays(self, P):
        return P['buy_ok'], P['sell_ok']

    def clear_setting_caches(self):
        for k in [k for k in self.M._CACHE if isinstance(k, tuple) and k and k[0] == 'perm']:
            del self.M._CACHE[k]


class HostHrd(Host):
    name = 'hrd'
    sizing = "the file's own (hrd.DEFAULTS): SL 2 %, TP 4 %, exit after 5 candles, hybrid exit on, trailing off"
    perm_keys = ('buy_ok', 'sell_ok')
    sub_in_P = True

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.DEFAULT_P, fgfOn=bool(fgfOn), inv=bool(inv), blkClose=(blk if fgfOn else None)))

    def warm(self, pair, tf):
        return {}

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, True if sig is not None else None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        Pp = self.M.prepare(pair, str(tf), sp)
        Pp['S'] = None
        if shared.get('sub') is None:
            shared['sub'] = self.M.get_sub(Pp)
        Pp['sub'] = shared['sub']
        return Pp

    def resolved_filter(self, P):
        return P['fgfp']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(P['params']['fgfOn'], inv, blk)
        X = self.C.exit_params({k: p[k] for k in self.C.EXIT_DIMS}, path, cost)
        return dict(self.M.summary_fast(P, self.M.simulate(P, X))), True

    def perm_arrays(self, P):
        return P['buy_ok'], P['sell_ok']

    def clear_setting_caches(self):
        self.M._PERM.clear()


class HostDanny(Host):
    name = 'danny'
    sizing = "SCALE_FREE qtyStepS3 0.000001 / maxQtyS3 1e9 (calib_danny), varRollback True, signalDirection at the file default"
    perm_keys = ('buy_ok', 'sell_ok')
    sub_in_P = True

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.DEFAULT_P, fgfOn=bool(fgfOn), inv=bool(inv)))

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        Pp = self.M.prepare(pair, str(tf), sp)
        if shared.get('sub') is None:
            shared['sub'] = self.M.get_sub(Pp)
        Pp['sub'] = shared['sub']
        return Pp

    def resolved_filter(self, P):
        return P['fgfp']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(P['params']['fgfOn'], inv, None)
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        X = self.C.exit_params(x, P['pair'], P['tf'], path, cost)
        R = self.M.simulate(P, X)
        self.C._check_run(x, X, P, R)
        return dict(self.M.summary(P, R)), True

    def perm_arrays(self, P):
        return P['buy_ok'], P['sell_ok']

    def clear_setting_caches(self):
        self.M._PERM.clear()


class HostGvl(Host):
    name = 'gvl'
    sizing = ("SCALE_FREE maxQty 1e9 / qtyStep 0.000001 (calib_gvl), tvMargin 0; fgfOn True on the filter rows (the file "
              "default is OFF), the control rows are the file default")

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.DEFAULT_P, fgfOn=bool(fgfOn), inv=bool(inv)))

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), sp)

    def resolved_filter(self, P):
        return P['params']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(P['params']['fgfOn'], inv, None)
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        X = self.C.exit_params(x, P['pair'], P['tf'], path, cost)
        R = self.M.simulate(P, X)
        self.C._check_run(X, P, R)
        s = dict(self.M.summary(P, R))
        fl = self.C.floor_ok(p, self.C.cell_floor(P['pair'], P['tf'], P))
        return s, bool(fl)

    def perm_arrays(self, P):
        return P['buyOk'], P['sellOk']

    def clear_setting_caches(self):
        self.M._PERM.clear()


class HostFgds(Host):
    name = 'fgds'
    sizing = "SCALE_FREE dsMaxQty 1e9 / dsQtyStep 0.000001 (calib_fgds); trigger Zone start, tp3, zone exit, reverse on"

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.DEFAULT_P, inv=bool(inv)))

    def windows(self, pair, tf):
        start, end = self.window(pair)
        b = fgf._bars(pair, str(tf))
        tcf = b['t_close']
        w0 = int(np.searchsorted(tcf, start, side='left'))
        return [(int(tcf[w0 - 1]), int(end))] if w0 >= 1 else [(int(start), int(end))]

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(True, False, None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), sp)

    def resolved_filter(self, P):
        return P['fgfp']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(True, inv, None)
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        X = self.C.exit_params(x, P['pair'], P['tf'], path, cost)
        R = self.M.simulate(P, X)
        self.C._check_run(X, P, R)
        s = dict(self.M.summary(P, R))
        fl = self.C.floor_ok(p, self.C.cell_floor(P['pair'], P['tf'], P))
        return s, bool(fl)

    def perm_arrays(self, P):
        return P['buyOk'], P['sellOk']


class HostAmvi(Host):
    name = 'amvi'
    sizing = "the file's own (10 % of equity), dirSource fgf, ltfRule first, band 0.25 / level Entry price (file defaults)"
    perm_keys = ('dirUp', 'dirDn')

    def host_p(self, fgfOn, inv, blk, pair=None, tf='60'):
        return self.C.normalize(dict(self.C.default_p(pair, tf), inv=bool(inv)), tf)

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(True, False, None, pair, str(tf))
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS}, str(tf))
        sp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), sp)

    def resolved_filter(self, P):
        return P['params']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(True, inv, None, P['pair'], P['tf'])
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        X = self.C.exit_params(x, P['pair'], P['tf'], path, cost)
        R = self.M.simulate(P, X)
        self.C._check_run(X, P, R)
        s = dict(self.M.summary(P, R))
        return s, bool(self.C.floor_ok(s['min_trail_off_pct'], P['pair']))

    def perm_arrays(self, P):
        return P['dirUp'], P['dirDn']


class HostFgv5(Host):
    name = 'fgv5'
    sizing = ("GRID_SIZING 'script' (Fixed 10 units, maxQty 50, qtyStep 1; the file's own) with calib_fgv5's R-based scoring: "
              "net_pct / h1r_pct / h2r_pct = net_r / h1_r / h2_r, money in *_money")

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.DEFAULT_P, fgfOn=bool(fgfOn), inv=bool(inv)))

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), sp)

    def resolved_filter(self, P):
        return P['sigQ']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(P['sigQ']['fgfOn'], inv, None)
        x = {k: p[k] for k in self.C.EXIT_DIMS}
        X = self.C.exit_params(x, P['pair'], P['tf'], path, cost)
        R = self.M.simulate(P, X)
        self.C._check_run(X, R)
        s = self.C.scored(self.M.summary(P, R))
        fl = self.C.cell_floor(P['pair'], P['tf'], P)['floor_ok'][p['exitStyle']]
        return dict(s), bool(fl)

    def perm_arrays(self, P):
        return P['buyOk'], P['sellOk']

    def clear_setting_caches(self):
        self.M._PERM.clear()


class HostTrsi(Host):
    name = 'trsi'
    sizing = "the file's own (lot step by pair, trsi.X_DEFAULTS); long-only signals, inv opens shorts on them"
    perm_keys = ('buy_ok',)

    def host_p(self, fgfOn, inv, blk):
        return self.C.normalize(dict(self.C.default_p(source='fgf' if fgfOn else 'orig'), inv=bool(inv)))

    def prepare(self, pair, tf, sig, shared):
        p = self.host_p(sig is not None, False, None)
        sp = self.C.signal_params({k: p[k] for k in self.C.SIGNAL_DIMS})
        sp.update(filter_params(sig))
        return self.M.prepare(pair, str(tf), sp)

    def resolved_filter(self, P):
        return P['fgf_params']

    def simulate(self, P, inv, blk, path, cost):
        p = self.host_p(P['fgf_params']['fgfOn'], inv, None)
        X = self.C.exit_params({k: p[k] for k in self.C.EXIT_DIMS}, path, cost)
        R = self.M.simulate(P, X)
        s = self.M.summary(P, R)
        self.C._check_run(X, P, R, s)
        return dict(s), bool(self.C.FLOOR_OK)

    def perm_arrays(self, P):
        return P['buy_ok'], None


_HOST_CLASSES = {'xpw': HostXpw, 'xpw23': HostXpw23, 'apex': HostApex, 'hrd': HostHrd, 'danny': HostDanny, 'gvl': HostGvl,
                 'fgds': HostFgds, 'amvi': HostAmvi, 'fgv5': HostFgv5, 'trsi': HostTrsi}
_HOSTS: dict = {}


def get_host(name):
    if name not in _HOST_CLASSES:
        raise ValueError('unknown host %r (one of %s)' % (name, ', '.join(HOSTS)))
    if name not in _HOSTS:
        install_perm_cache()
        _HOSTS[name] = _HOST_CLASSES[name]()
    return _HOSTS[name]


def _scalars(s):
    """The scalar (bool / int / float) fields of a host summary, in order, and the names dropped."""
    keep, dropped = {}, []
    for k, v in s.items():
        if _scalar_kind(v) is None:
            dropped.append(k)
        else:
            keep[k] = v
    return keep, dropped


# ---------------------------------------------------------------------------------------------
# one setting
# ---------------------------------------------------------------------------------------------
def run_setting(H, pair, tf, sig, shared, rows, path=PATH, cost=COST):
    """Prepare one signal setting (None = off) and run the host-side rows given ([{inv, blkClose}, ...]).
    Returns (list of summary dicts, list of floor flags, (buy share, sell share))."""
    fp = filter_params(sig)
    P = H.prepare(pair, tf, sig, shared)
    H.echo_check(P, fp)
    share = H.perm_share(P)
    outs, floors = [], []
    for x in rows:
        s, fl = H.simulate(P, x['inv'], x['blkClose'], path, cost)
        outs.append(s)
        floors.append(bool(fl))
    H.clear_setting_caches()
    return outs, floors, share


def one(host, pair, tf, p, path=PATH, cost=COST, off_grid=False, use_cache=True, shared=None):
    """The full summary of one setting, computed alone (its own prepare and one simulate). p: a mapping of
    p_ values (see normalize). shared: the host's warm() dict to reuse between calls of one process (tests)."""
    global PERM_CACHE_ENABLED
    tf = str(tf)
    if pair not in PAIRS or tf not in TFS:
        raise ValueError('unknown cell %r %r' % (pair, tf))
    if path not in PATHS or cost not in COSTS:
        raise ValueError('path %r / cost %r unknown' % (path, cost))
    register_pair(pair)
    H = get_host(host)
    p = normalize(host, p, off_grid)
    sig = {k: p[k] for k in FILTER_DIMS} if p['fgfOn'] else None
    x = {'inv': p['inv'], 'blkClose': p['blkClose']}
    old = PERM_CACHE_ENABLED
    PERM_CACHE_ENABLED = bool(use_cache)
    try:
        if shared is None:
            shared = H.warm(pair, tf)
        outs, floors, share = run_setting(H, pair, tf, sig, shared, [x], path, cost)
    finally:
        PERM_CACHE_ENABLED = old
    s, dropped = _scalars(outs[0])
    out = dict(inputs_of(p))
    out['perm_buy_share'], out['perm_sell_share'] = share
    out['floor_ok'] = floors[0]
    out.update(s)
    row = row_of(host, p)
    out['setting'] = {'strategy': strategy_name(host), 'host': host, 'pair': pair, 'tf': tf, 'path': path, 'cost': cost,
                      'p': p, 'in_grid': row is not None, 'row': row, 'filter': filter_params(sig),
                      'fixed_filter': FIXED_FILTER, 'host_p': H.host_p(p['fgfOn'], p['inv'], p['blkClose'])
                      if host != 'amvi' else H.host_p(p['fgfOn'], p['inv'], p['blkClose'], pair, tf),
                      'sizing': H.sizing, 'perm_cache': bool(use_cache), 'dropped_fields': dropped}
    return out


def _nan_to_none(v):
    """NaN and +-inf -> None recursively (strict JSON for the --one output: no NaN / Infinity constants; the parquet
    columns keep NaN and inf, e.g. pf inf when no trade lost)."""
    if isinstance(v, dict):
        return {k: _nan_to_none(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_nan_to_none(x) for x in v]
    if isinstance(v, (float, np.floating)) and not math.isfinite(v):
        return None
    return v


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
# a gc.collect() costs about 0.04-0.05 s in a loaded process (measured: 0.047-0.055 s); per filter setting it was 3-4x the
# host's own work on the small cells. A worker holds one prepared setting at a time (freed by reference counting), so a
# collection every GC_EVERY settings is plenty.
GC_EVERY = 25
_GC = {'n': 0}


def _maybe_gc(force=False):
    _GC['n'] += 1
    if force or _GC['n'] >= GC_EVERY:
        _GC['n'] = 0
        gc.collect()


def _work(task):
    i0, i1 = task
    t0 = time.time()
    c0 = time.process_time()
    H, pair, tf, shared, cols, kinds = _G['H'], _G['pair'], _G['tf'], _G['shared'], _G['cols'], _G['kinds']
    out = []
    for si in range(i0, i1):
        sig = SIGNALS[si]
        rows = exits_for(H.name, sig)
        outs, floors, share = run_setting(H, pair, tf, sig, shared, rows)
        vals = []
        for s in outs:
            if list(s.keys()) != list(_G['allcols']):
                raise RuntimeError('%s: summary fields differ between settings: %r vs %r' % (H.name, list(s), list(_G['allcols'])))
            vals.append(tuple(s[k] for k in cols))
        out.append((si, vals, floors, share))
        _maybe_gc()
    return out, time.time() - t0, time.process_time() - c0


def prepare_cell(H, pair, tf, verbose=False):
    """The permissions cache of the cell, the host's shared inputs, the kernels compiled, the summary columns
    (from the default filter setting), and the two control rows (filter off) run here."""
    tf = str(tf)
    t0 = time.time()
    c0 = time.process_time()
    pc = build_perm_cache(pair, tf, H.windows(pair, tf), verbose)
    t1 = time.time()
    shared = H.warm(pair, tf)
    # the default filter setting: columns and kinds; also compiles the kernels
    d = default_setting(H.name)
    sig_d = {k: d[k] for k in FILTER_DIMS}
    outs, floors, share = run_setting(H, pair, tf, sig_d, shared, exits_for(H.name, sig_d))
    s0, dropped = _scalars(outs[0])
    cols = list(s0.keys())
    kinds = {k: _scalar_kind(v) for k, v in s0.items()}
    allcols = list(outs[0].keys())
    # the control rows (filter off)
    outs_off, floors_off, share_off = run_setting(H, pair, tf, None, shared, exits_for(H.name, None))
    for s in outs_off:
        if list(s.keys()) != allcols:
            raise RuntimeError('%s: the filter-off summary has other fields: %r vs %r' % (H.name, list(s), allcols))
    off_rows = [tuple(s[k] for k in cols) for s in outs_off]
    t_warm = time.time() - t1
    cell = dict(H=H, pair=pair, tf=tf, shared=shared, cols=cols, kinds=kinds, allcols=allcols, dropped=dropped,
                off=(off_rows, floors_off, share_off), perm_info=pc, t_perm=pc['seconds'], t_warm=t_warm,
                t_prep=time.time() - t0, cpu_prep=time.process_time() - c0,
                bars=int(len(H.perm_arrays(H.prepare(pair, tf, sig_d, shared))[0])))
    H.clear_setting_caches()
    if verbose:
        print('  %s %s %s: %d chart bars; %d summary fields (%d text fields dropped: %s); perm cache %.1fs, warm-up '
              '(signals, sub-bars, kernels, default + control rows) %.1fs'
              % (H.name, pair, tf, cell['bars'], len(cols), len(dropped), dropped, pc['seconds'], t_warm), flush=True)
    return cell


def run_prepared(cell, workers=MAX_WORKERS, sig_idx=None, chunk=CHUNK, verbose=False):
    """Run every filter setting (or those of sig_idx, 1-based in SIGNALS: 0 is the control) with at most
    `workers` forked processes. Returns (res {si: (vals, floors, share)}, info)."""
    H, pair, tf = cell['H'], cell['pair'], cell['tf']
    idx = list(range(1, len(SIGNALS))) if sig_idx is None else [int(i) for i in sig_idx if int(i) >= 1]
    _G.clear()
    _G.update(H=H, pair=pair, tf=tf, shared=cell['shared'], cols=cell['cols'], kinds=cell['kinds'], allcols=cell['allcols'])
    # contiguous chunks of the (sorted) indices
    idx = sorted(idx)
    tasks = []
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and j + 1 - i < chunk and idx[j + 1] == idx[j] + 1:
            j += 1
        tasks.append((idx[i], idx[j] + 1))
        i = j + 1
    res = {}
    t1 = time.time()
    state = dict(done=0, busy=0.0, cpu=0.0, next=0.1)
    total = len(idx)

    def collect(result):
        out, dt, dc = result
        for si, vals, floors, share in out:
            res[si] = (vals, floors, share)
        state['busy'] += dt
        state['cpu'] += dc
        state['done'] += len(out)
        done = state['done']
        if verbose and total and (done / total >= state['next'] or done == total):
            el = time.time() - t1
            print('    %5.1f%%  %d/%d filter settings  %.1fs elapsed  eta %.1fs'
                  % (100.0 * done / total, done, total, el, el / max(done, 1) * (total - done)), flush=True)
            while state['next'] <= done / total:
                state['next'] += 0.1

    if workers <= 1:
        for t in tasks:
            collect(_work(t))
    else:
        ctx = mp.get_context('fork')
        # numba / pyarrow keep helper threads; the forked workers only run the host code (the pattern of
        # calib_fgds.py and the earlier sweeps), so the fork warning is noise here
        warnings.filterwarnings('ignore', message='This process .* is multi-threaded', category=DeprecationWarning)
        with ctx.Pool(processes=workers) as pool:
            for result in pool.imap_unordered(_work, tasks):
                collect(result)
    missing = [si for si in idx if si not in res]
    if missing:
        raise RuntimeError('filter settings without results: %r' % (missing[:10],))
    _G.clear()
    t_run = time.time() - t1
    n_rows = sum(len(res[si][0]) for si in idx)
    return res, dict(settings=total, rows=n_rows, t_run=t_run, busy=state['busy'], cpu=state['cpu'], workers=workers,
                     tasks=len(tasks))


def table(cell, res, sig_idx=None):
    """The rows in grid order as an arrow table. sig_idx: the signal settings included (0 = the control rows;
    default all)."""
    H = cell['H']
    host = H.name
    idx = list(range(len(SIGNALS))) if sig_idx is None else [int(i) for i in sig_idx]
    G = grid(host, idx)
    vals, floors, shares = [], [], []
    for si in idx:
        v, f, sh = cell['off'] if si == 0 else res[si]
        n = len(exits_for(host, SIGNALS[si]))
        if len(v) != n or len(f) != n:
            raise RuntimeError('signal setting %d: %d results for %d rows' % (si, len(v), n))
        vals += list(v)
        floors += list(f)
        shares += [sh] * n
    if len(G) != len(vals):
        raise RuntimeError('grid and results differ in length')
    names, arrays = [], []
    for name in DIM_NAMES:
        names.append('p_' + name)
        arrays.append(pa.array([p[name] for p in G], type=_PA_TYPE[_DIM_TYPE[name]]))
    ins = [inputs_of(p) for p in G]
    for name, ty in INPUT_COLS:
        names.append(name)
        arrays.append(pa.array([q[name] for q in ins], type=_PA_TYPE[ty]))
    names += list(PERM_COLS)
    arrays.append(pa.array(np.asarray([s[0] for s in shares], dtype=np.float64), type=pa.float64()))
    arrays.append(pa.array(np.asarray([s[1] for s in shares], dtype=np.float64), type=pa.float64()))
    names.append('floor_ok')
    arrays.append(pa.array([bool(f) for f in floors], type=pa.bool_()))
    for j, k in enumerate(cell['cols']):
        ty = cell['kinds'][k]
        col = [v[j] for v in vals]
        if k in names:
            raise RuntimeError('summary field %r collides with a column' % k)
        names.append(k)
        if ty is float:
            arrays.append(pa.array(np.asarray(col, dtype=np.float64), type=pa.float64()))
        elif ty is int:
            arrays.append(pa.array([int(v) for v in col], type=pa.int64()))
        else:
            arrays.append(pa.array([bool(v) for v in col], type=pa.bool_()))
    return pa.Table.from_arrays(arrays, names=names)


def frame(cell, res, sig_idx=None):
    return table(cell, res, sig_idx).to_pandas()


def _mod_sha(name):
    try:
        return _sha256(importlib.import_module(name).__file__)
    except Exception:               # noqa: BLE001
        return None


def file_meta(H, pair, tf, n, cell=None):
    host = H.name
    return {'strategy': strategy_name(host), 'host': host, 'pair': pair, 'tf': str(tf), 'path': PATH, 'cost': COST,
            'settings': int(n), 'filter_settings': N_FILTER, 'window': [int(v) for v in H.window(pair)],
            'host_default_p': H.default_p() if host != 'amvi' else H.host_p(True, False, None, pair, str(tf)),
            'host_sizing': H.sizing, 'fixed_filter': FIXED_FILTER, 'default_filter': DEFAULT_FILTER,
            'thinned': [list(t) for t in THIN], 'has_blk': H.has_blk,
            'dropped_fields': cell['dropped'] if cell else None,
            'perm_cache': os.path.relpath(PERM_DIR, W), 'data_files': data_sig(pair),
            'fgf_sha256': FGF_SHA, '%s_sha256' % host: _mod_sha(host) if host != 'xpw' else _mod_sha('xpw'),
            'calib_%s_sha256' % host: _mod_sha('calib_' + host), 'calib_fgft_sha256': _sha256(os.path.abspath(__file__)),
            'engine_sha256': _mod_sha('engine') if host == 'xpw' else None,
            'sweep_core_sha256': _mod_sha('sweep_core') if host == 'xpw' else None}


def write_parquet(t, path, meta):
    md = dict(t.schema.metadata or {})
    md[b'calib'] = json.dumps(meta, sort_keys=True, default=_json_default).encode()
    pq.write_table(t.replace_schema_metadata(md), path)


def read_meta(path):
    md = pq.read_schema(path).metadata or {}
    return json.loads(md[b'calib'].decode()) if b'calib' in md else None


def write_dims(host, out_dir):
    path = os.path.join(out_dir, 'calib_%s_dims.json' % strategy_name(host))

    def wr(tmp):
        with open(tmp, 'w') as f:
            json.dump(build_dims(host), f, indent=1)
            f.write('\n')
    _write_atomic(path, wr)
    return path


def out_file(host, pair, tf, out_dir=None):
    return os.path.join(out_dir or OUT_DIR, 'calib_%s_%s_%s.parquet' % (strategy_name(host), pair, tf))


def run_cell(host, pair, tf, workers=MAX_WORKERS, out_dir=None, sig_idx=None, write=True, chunk=CHUNK, verbose=True):
    """One (host, pair, tf) cell: prepare, run, write (and DIMS). sig_idx: only those signal settings (tests;
    never written; the control rows (index 0) are always computed). Returns (DataFrame, info)."""
    tf = str(tf)
    if write and sig_idx is not None:
        raise ValueError('a partial grid is never written')
    if pair not in PAIRS or tf not in TFS:
        raise ValueError('unknown cell %r %r' % (pair, tf))
    register_pair(pair)
    H = get_host(host)
    t0 = time.time()
    cell = prepare_cell(H, pair, tf, verbose)
    res, info = run_prepared(cell, workers, sig_idx, chunk, verbose)
    idx = None if sig_idx is None else sorted(set([0] + [int(i) for i in sig_idx]))
    t = table(cell, res, idx)
    df = t.to_pandas()
    info.update(host=host, pair=pair, tf=tf, rows=len(df), bars=cell['bars'], t_prep=cell['t_prep'], t_perm=cell['t_perm'],
                t_warm=cell['t_warm'], perm=cell['perm_info'], file=None)
    if write:
        if len(df) != n_settings(host):
            raise RuntimeError('%s %s %s: %d rows, the grid has %d' % (host, pair, tf, len(df), n_settings(host)))
        out_dir = out_dir or OUT_DIR
        os.makedirs(out_dir, exist_ok=True)
        path_out = out_file(host, pair, tf, out_dir)
        meta = file_meta(H, pair, tf, len(df), cell)
        _write_atomic(path_out, lambda tmp: write_parquet(t, tmp, meta))
        write_dims(host, out_dir)
        info['file'] = path_out
    info['t_total'] = time.time() - t0
    info['rows_30_trades_each_half'] = int(((df['h1_trades'] >= 30) & (df['h2_trades'] >= 30)).sum())
    info['rows_floor_ok'] = int(df['floor_ok'].sum())
    info['perm_stats'] = dict(PERM_STATS)
    if verbose:
        w = max(info['workers'], 1)
        print('  %s %s %s done: %d rows%s | prep %.1fs (perm cache %.1fs, warm-up %.1fs), runs %.1fs with %d workers '
              '(%.2f worker-s, %.4fs per row per worker, of which CPU %.4fs; workers busy %.0f%%), total %.1fs; load '
              'average %.2f'
              % (host, pair, tf, len(df), (' -> ' + info['file']) if info['file'] else ' (not written)', info['t_prep'],
                 info['t_perm'], info['t_warm'], info['t_run'], w, info['busy'], info['busy'] / max(info['rows'], 1),
                 info['cpu'] / max(info['rows'], 1), 100.0 * info['busy'] / max(info['t_run'] * w, 1e-9), info['t_total'],
                 os.getloadavg()[0]), flush=True)
        print('  rows with floor_ok: %d of %d; rows with at least 30 trades in each half: %d'
              % (info['rows_floor_ok'], len(df), info['rows_30_trades_each_half']), flush=True)
    return df, info


def estimate_cell(host, pair, tf, workers=MAX_WORKERS, sample=12, seed=20261217, verbose=True):
    """Estimated time of the full cell from ONE process: the real preparation (permissions cache + warm-up),
    then `sample` random filter settings timed one by one through the whole per-setting path of the sweep (prepare,
    echo check, permission shares, the rows, the host's per-setting caches dropped) plus the gc share (one collection
    per GC_EVERY settings); run time = mean per setting x the number of filter settings / workers. Not in the sample:
    the fork / pool / assembly overhead and the imperfect scaling of 2 workers (test 7 calibrates for them with the
    measured full XAU 240 cells). Writes nothing but the permissions cache."""
    tf = str(tf)
    register_pair(pair)
    H = get_host(host)
    cell = prepare_cell(H, pair, tf, verbose)
    rng = np.random.default_rng(seed)
    picks = sorted(int(i) for i in rng.choice(np.arange(1, len(SIGNALS)), size=min(sample, N_FILTER), replace=False))
    tt, tp, ts = [], [], []
    n_rows = 0
    t0 = time.time()
    for si in picks:
        sig = SIGNALS[si]
        rows = exits_for(host, sig)
        a = time.time()
        P = H.prepare(pair, tf, sig, cell['shared'])
        b = time.time()
        H.echo_check(P, filter_params(sig))
        H.perm_share(P)
        for x in rows:
            s, fl = H.simulate(P, x['inv'], x['blkClose'], PATH, COST)
            _scalars(s)
        c = time.time()
        del P, s
        H.clear_setting_caches()
        d = time.time()
        tp.append(b - a)
        ts.append((c - b) / len(rows))
        tt.append(d - a)
        n_rows += len(rows)
    a = time.time()
    gc.collect()
    t_gc = time.time() - a
    per_setting = float(np.mean(tt)) + t_gc / GC_EVERY
    w = max(workers, 1)
    est = dict(host=host, pair=pair, tf=tf, bars=cell['bars'], filter_settings=N_FILTER, rows=n_settings(host), sampled=len(picks),
               t_perm_cache=cell['t_perm'], perm_computed=cell['perm_info']['misses'], t_warm=cell['t_warm'], t_prep=cell['t_prep'],
               prepare_mean=float(np.mean(tp)), prepare_max=float(np.max(tp)), simulate_mean=float(np.mean(ts)),
               setting_path_mean=float(np.mean(tt)), gc_collect_s=t_gc, gc_every=GC_EVERY, per_setting=per_setting, rows_per_setting=len(exits_for(host, SIGNALS[1])),
               single_process_run=per_setting * N_FILTER, workers=workers, est_run=per_setting * N_FILTER / w,
               est_total=cell['t_prep'] + per_setting * N_FILTER / w, t_sample=time.time() - t0, load1=os.getloadavg()[0])
    if verbose:
        print('  %s %s %s estimate: prep %.1fs (perm cache %.1fs with %d computed, warm-up %.1fs) + %d filter settings x '
              '%.3fs (prepare %.3fs + %d rows x %.4fs + checks / caches; gc %.3fs every %d) / %d workers = %.1fs runs -> '
              '%.1fs total (%.2f min) at load %.2f; %d sampled. Fork / pool overhead not sampled (see test 7)'
              % (host, pair, tf, est['t_prep'], est['t_perm_cache'], est['perm_computed'], est['t_warm'], N_FILTER, per_setting,
                 est['prepare_mean'], est['rows_per_setting'], est['simulate_mean'], t_gc, GC_EVERY, w, est['est_run'],
                 est['est_total'], est['est_total'] / 60.0, est['load1'], len(picks)), flush=True)
    return est


# ---------------------------------------------------------------------------------------------
# command line
# ---------------------------------------------------------------------------------------------
def _main_one(argv, host=None):
    ap = argparse.ArgumentParser(prog='calib_fgft.py --one', description='the full summary of one setting, as JSON')
    if host is None:
        ap.add_argument('host', choices=HOSTS)
    ap.add_argument('pair', choices=PAIRS)
    ap.add_argument('tf', choices=TFS)
    ap.add_argument('p', help='JSON object of the p_ values of the setting')
    ap.add_argument('--path', choices=PATHS, default=PATH)
    ap.add_argument('--cost', choices=COSTS, default=COST)
    ap.add_argument('--off-grid', action='store_true', help='accept values that are not in the grid')
    ap.add_argument('--no-cache', action='store_true', help='compute the permissions without the cache')
    a = ap.parse_args(argv)
    h = host or a.host
    try:
        raw = json.loads(a.p)
        if not isinstance(raw, dict):
            raise ValueError('the p_ values must be a JSON object')
        out = one(h, a.pair, a.tf, raw, a.path, a.cost, a.off_grid, not a.no_cache)
    except ValueError as e:
        print('calib_fgft.py --one: %s' % e, file=sys.stderr)
        return 2
    print(json.dumps(_nan_to_none(out), default=_json_default))
    return 0


def main(argv=None, host=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--one' in argv:
        argv.remove('--one')
        return _main_one(argv, host)
    ap = argparse.ArgumentParser(description='Stage A of the filter time-settings search (FGFT_SPEC.md)')
    if host is None:
        ap.add_argument('host', choices=HOSTS)
    ap.add_argument('pair', choices=PAIRS)
    ap.add_argument('tfs', nargs='+')
    ap.add_argument('--workers', type=int, default=MAX_WORKERS)
    ap.add_argument('--out-dir', default=None)
    ap.add_argument('--estimate', action='store_true', help='time a sample in one process; write nothing')
    ap.add_argument('--sample', type=int, default=12, help='--estimate: sampled filter settings')
    a = ap.parse_args(argv)
    h = host or a.host
    for tf in a.tfs:
        if tf not in TFS:
            ap.error('unknown TF %r (one of %s)' % (tf, ', '.join(TFS)))
    workers = max(1, min(int(a.workers), MAX_WORKERS))
    if workers != a.workers:
        print('workers capped at %d' % workers, flush=True)
    t0 = time.time()
    for tf in a.tfs:
        if a.estimate:
            print('== calib fgft %s %s %s: estimate ==' % (h, a.pair, tf), flush=True)
            est = estimate_cell(h, a.pair, tf, workers, a.sample)
            print('ESTIMATE ' + json.dumps(est), flush=True)
        else:
            print('== calib fgft %s %s %s: %d settings (%d filter settings x %d host rows + 2 control rows), path %s, '
                  'cost %s, thinned %r ==' % (h, a.pair, tf, n_settings(h), N_FILTER, len(exits_for(h, SIGNALS[1])), PATH,
                                               COST, list(THIN)), flush=True)
            run_cell(h, a.pair, tf, workers, a.out_dir)
        gc.collect()
    print('all done in %.1fs' % (time.time() - t0), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
