"""calib_tests_trsi.py: tests of calib_trsi.py (CALIB_SPEC.md, strategy "trsi"; the grid is section 14 of
SPEC_trsi.md: 23,040 settings per cell = 384 strategy settings x 10 filter states x 6 exit settings).

Usage: python3 -I calib_tests_trsi.py [name filter ...] [--cells XAU:240,BTC:240] [--files-only]

  test_1_grid             the grid is the full product of section 14 (23,040 = 384 x 10 x 6), keys unique, in
                          DIMS order; DIMS (names, values, kinds, sides, defaults, unused_when) = this file's own
                          reading of the spec; every setting maps to the trsi params the spec means (an
                          independent mapping written here: fgfParentTf = T, zones T / 2T / 4T, the same as
                          calib_fgds.tf_set / calib_amvi.tf_set); the Pine input defaults read from the two .pine
                          files = DEFAULT_P / default_p('orig') = the module defaults, both grid rows; the
                          dimensions listed once (fgfTf / fgfBandAtr with the filter off) cannot change a result;
                          normalize(); the files hold the grid in order with the columns of the docstring and the
                          metadata; calib_analyze.py reads the files (codes, the direction dimension 'inv', the
                          neighbours of the default rows)
  test_2_default_rows     the default rows (filter on = the fused file, filter off = the original), normal and
                          inverted, equal the saved default results of the module (out/inv_trsi_<PAIR>_<TF>.json
                          runs normal/on/mag/ours, inverted/on/mag/ours, normal/off/mag/ours, inverted/off/mag/ours)
                          for ALL 14 cells (the runner's path in memory, and trsi.run called directly), the rows of
                          the cell files, and through the command line (--one) on the --cells, with --cost stress
                          against runs_stress and --path tv --cost tv against the script-cost runs
  test_3_one_rows         30 random rows per cell recomputed one at a time through `calib_trsi.py --one` (a new
                          process each) equal the sweep rows (and echo the row number); the same rows through
                          trsi.run with this file's own mapping; --path tv == mag; --off-grid; bad input
  test_4_workers          XAU 240: 1 worker vs 3 workers identical (frames and file bytes); trsi.prepare runs once
                          per signal setting (3,840), fgf.fgf_permissions once per filter state (9), the RSI once
                          per rsiLen (4), the MA once per (maLen, useEma) (8), trsi.simulate once per row (+ 4
                          checks); equal to out/ when it exists
  test_5_timing_btc1      BTC 1: the real preparation and 3 passes of 48 signal settings (288 rows each) with 3
                          workers extrapolated to the full grid: under 45 minutes; 1 worker = 3 workers on a pass;
                          the memory the parent and its 3 workers hold together (sum of PSS, sampled): under 4 GB
  test_6_row_consistency  what every row must satisfy whatever the data (counts add up, the echoes, the signal
                          counts belong to the signal setting, the filter off leaves no trace, the inverted twin
                          trades the same bars on the other side), every dimension changes results
  test_7_all_rows         EVERY row of the cells' files recomputed in this process: trsi.prepare once per signal
                          setting, trsi.simulate + trsi.summary per row, with this file's own mapping; all equal
  test_8_other_cells      the sweep path in memory on XAU 1, BTC 5, BTC 60 and XAU 120 (the cells this task does
                          not run): 3 strategy settings x the 10 filter states each, every row recomputed with this
                          file's own mapping, 1 worker = 3 workers

The cells of tests 1 (files), 3, 6 and 7 are --cells (default XAU 240 and BTC 240): the file
out/calib_trsi_<PAIR>_<TF>.parquet when it exists, else the cell is run here with 3 workers into
calib_tmp_trsi/w3/ (never into out/). At most 2 processes at a time, except the sweep's own 3 workers.
Prints PASS / FAIL per test; exit code 1 on a failure.
"""
import gc
import hashlib
import itertools
import json
import math
import os
import re
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

W = os.path.dirname(os.path.abspath(__file__))
if W not in sys.path:
    sys.path.insert(0, W)
import trsi  # noqa: E402
import fgf   # noqa: E402
import calib_trsi as C  # noqa: E402

OUT = os.path.join(W, 'out')
TMP = os.path.join(W, 'calib_tmp_trsi')
PINE = '/home/user/master/Triple_RSI_Pullback_Strategy_FGF.pine'
PINE_ORIG = '/home/user/master/Triple_RSI_Pullback_Strategy.pine'
PAIRS = ('BTC', 'XAU')
TFS = ('1', '5', '15', '30', '60', '120', '240')
WIN = {'BTC': (1731801600, 1794873600), 'XAU': (1483315200, 1529366400)}
LOT = {'BTC': 0.000001, 'XAU': 1.0}
CELLS = [('XAU', '240'), ('BTC', '240')]
FILES_ONLY = False
MEM_LIMIT_MB = 4000

# ---------------------------------------------------------------------------------------------
# this file's own reading of the spec (SPEC_trsi.md section 14 and the task prompt)
# ---------------------------------------------------------------------------------------------
SPEC_DIMS = ['rsiLen', 'maLen', 'useEma', 'entryLvl', 'priorLvl', 'fgfOn', 'fgfTf', 'fgfBandAtr', 'inv', 'exitLvl']
SPEC_VALUES = {'rsiLen': [2, 3, 5, 8], 'maLen': [50, 100, 200, 400], 'useEma': [False, True],
               'entryLvl': [20.0, 30.0, 40.0, 50.0], 'priorLvl': [60.0, 75.0, 90.0], 'fgfOn': [False, True],
               'fgfTf': ['15', '60', '240'], 'fgfBandAtr': [0.0, 0.25, 0.75], 'inv': [False, True],
               'exitLvl': [40.0, 50.0, 60.0]}
SPEC_KIND = dict(zip(SPEC_DIMS, ['ordinal', 'ordinal', 'categorical', 'ordinal', 'ordinal', 'categorical', 'ordinal',
                                 'ordinal', 'categorical', 'ordinal']))
SPEC_SIDE = dict(zip(SPEC_DIMS, ['signal'] * 8 + ['exit'] * 2))
SPEC_DEFAULT = dict(zip(SPEC_DIMS, (5, 200, False, 30.0, 60.0, True, '60', 0.25, False, 50.0)))
SPEC_UNUSED = {'fgfTf': {'fgfOn': False}, 'fgfBandAtr': {'fgfOn': False}}
TFSET = {'15': ('15', '15', '30', '60'), '60': ('60', '60', '120', '240'), '240': ('240', '240', '480', '960')}
SUM_REQUIRED = ('trades', 'net_pct', 'pf', 'win_pct', 'max_dd_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades',
                'exit_rsi', 'exit_end', 'long', 'short', 'raw_long', 'blocked_long', 'zero_qty', 'sig_bars')
COLS_HEAD = ['p_' + k for k in SPEC_DIMS] + ['fgfParentTf', 'fgfZTf1', 'fgfZTf2', 'fgfZTf3', 'floor_ok']


def _p(*a):
    print(*a, flush=True)


def spec_grid():
    """The grid as this file reads the spec: the product in DIMS order, fgfTf / fgfBandAtr None with the
    filter off (listed once)."""
    out = []
    for r, m, e, en, pr in itertools.product(*(SPEC_VALUES[k] for k in SPEC_DIMS[:5])):
        flt = [(False, None, None)] + [(True, t, b) for t in SPEC_VALUES['fgfTf'] for b in SPEC_VALUES['fgfBandAtr']]
        for on, t, b in flt:
            for inv, x in itertools.product(SPEC_VALUES['inv'], SPEC_VALUES['exitLvl']):
                out.append(dict(zip(SPEC_DIMS, (r, m, e, en, pr, on, t, b, inv, x))))
    return out


def trsi_params(p, path='mag', cost='ours'):
    """One setting as ONE trsi.run dict (this file's own mapping; the Pine's own key trsiInv, not the alias)."""
    q = {'rsiLen': p['rsiLen'], 'maLen': p['maLen'], 'useEma': p['useEma'], 'entryLvl': p['entryLvl'],
         'priorLvl': p['priorLvl'], 'fgfOn': p['fgfOn']}
    if p['fgfOn']:
        par, z1, z2, z3 = TFSET[p['fgfTf']]
        q.update(fgfTf=p['fgfTf'], fgfParentTf=par, fgfZTf1=z1, fgfZTf2=z2, fgfZTf3=z3, fgfBandAtr=p['fgfBandAtr'])
    q.update(trsiInv=p['inv'], exitLvl=p['exitLvl'], path=path, cost=cost)
    return q


def inputs_here(p):
    if p['fgfOn']:
        par, z1, z2, z3 = TFSET[p['fgfTf']]
        return {'fgfParentTf': par, 'fgfZTf1': z1, 'fgfZTf2': z2, 'fgfZTf3': z3}
    return {'fgfParentTf': None, 'fgfZTf1': None, 'fgfZTf2': None, 'fgfZTf3': None}


def pine_inputs(path):
    """name -> default of every input.int / float / bool / timeframe line of a .pine file."""
    out = {}
    for line in open(path):
        m = re.match(r'^\s*(\w+)\s*=\s*input\.(int|float|bool|timeframe)\(\s*([^,\)]+)', line)
        if not m:
            continue
        name, kind, v = m.group(1), m.group(2), m.group(3).strip()
        if kind == 'int':
            out[name] = int(v)
        elif kind == 'float':
            out[name] = float(v)
        elif kind == 'bool':
            out[name] = {'true': True, 'false': False}[v]
        else:
            out[name] = v.strip('"')
    return out


def _py(v):
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    if v is pd.NA:
        return None
    return v


def _isnan(v):
    return isinstance(v, float) and math.isnan(v)


def _same(a, b):
    """Equal values of the same kind (bool / int / float / text / missing); NaN == NaN; null == NaN for a
    missing float or text value read from the file."""
    a, b = _py(a), _py(b)
    if (a is None or _isnan(a)) and (b is None or _isnan(b)):
        return True
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, int) and isinstance(b, int):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return isinstance(a, float) and isinstance(b, float) and a == b
    return type(a) is type(b) and a == b


def _same_json(v, w):
    """A file / summary value v against a value of out/inv_trsi_*.json (written with NaN -> null, inf -> 'inf')."""
    v = _py(v)
    if w is None:
        return v is None or _isnan(v)
    if w == 'inf':
        return isinstance(v, float) and v == float('inf')
    if w == '-inf':
        return isinstance(v, float) and v == float('-inf')
    if isinstance(w, float) and isinstance(v, int) and not isinstance(v, bool):
        return False
    return _same(v, w)


def _pcols():
    return ['p_' + k for k in C.DIM_NAMES]


def _keys(df):
    """The canonical setting of every row of a file (p_ columns as python values, NaN -> None)."""
    out = []
    cols = [df[c].to_numpy(dtype=object) for c in _pcols()]
    for i in range(len(df)):
        d = {}
        for k, col in zip(C.DIM_NAMES, cols):
            v = _py(col[i])
            d[k] = None if (v is None or _isnan(v)) else v
        out.append(d)
    return out


def _rescols(df):
    return [c for c in df.columns if not c.startswith('p_')]


def _sumcols(df):
    return [c for c in df.columns if not c.startswith('p_') and c not in C.INPUT_NAMES and c != 'floor_ok']


def _out_file(pair, tf):
    return os.path.join(OUT, 'calib_trsi_%s_%s.parquet' % (pair, tf))


def _sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


_DF = {}


def _cell_df(pair, tf):
    """The file of a cell: out/ when it exists, else run here with 3 workers into calib_tmp_trsi/w3/."""
    k = (pair, tf)
    if k in _DF:
        return _DF[k]
    f = _out_file(pair, tf)
    if not os.path.exists(f):
        d = os.path.join(TMP, 'w3')
        f = os.path.join(d, 'calib_trsi_%s_%s.parquet' % (pair, tf))
        if not os.path.exists(f) or os.path.getmtime(f) < max(os.path.getmtime(C.__file__), os.path.getmtime(trsi.__file__)):
            _p('  (running %s %s with 3 workers into %s)' % (pair, tf, d))
            C.run_cell(pair, tf, workers=3, out_dir=d, verbose=False)
            C._free_caches()
    df = pd.read_parquet(f)
    _DF[k] = (df, f)
    return _DF[k]


def _free():
    C._free_caches()
    gc.collect()


def _cmp(row, ref, keys, tag, bad, limit=6, js=False):
    for k in keys:
        v, w = row[k], ref[k]
        if not (_same_json(v, w) if js else _same(v, w)):
            if len(bad) < limit:
                bad.append('%s %s: %r != %r' % (tag, k, _py(v), w))
            else:
                bad.append(None)


def _fmt_bad(bad):
    real = [b for b in bad if b]
    return '; '.join(real) + (' (+%d more)' % (len(bad) - len(real)) if len(bad) > len(real) else '')


SIG_ORIG = C.SIGNALS.index(dict({k: SPEC_DEFAULT[k] for k in SPEC_DIMS[:5]}, fgfOn=False, fgfTf=None, fgfBandAtr=None))
SIG_DEF = C.SIGNALS.index({k: SPEC_DEFAULT[k] for k in SPEC_DIMS[:8]})


# ---------------------------------------------------------------------------------------------
# 1. the grid
# ---------------------------------------------------------------------------------------------
def test_1_grid():
    ok = True
    G = C.grid()
    S = spec_grid()
    keys = [C.key(p) for p in G]
    full = len(G) == 23040 == C.N_GRID == C.n_settings('BTC', '1') == len(S) == 384 * 10 * 6
    uniq = len(set(keys)) == len(keys)
    order = G == S and all(all(_same(p[k], q[k]) for k in SPEC_DIMS) for p, q in zip(G, S))
    sig = len(C.SIGNALS) == 3840 and C.EXITS == [{'inv': i, 'exitLvl': e} for i in (False, True) for e in (40.0, 50.0, 60.0)]
    sig &= all(C.merge(C.SIGNALS[i // 6], C.EXITS[i % 6]) == G[i] for i in range(len(G)))
    _p('  grid: %d settings (384 x 10 x 6 = 23,040), keys unique: %s; equal to this file\'s product in DIMS order, '
       'value for value and type for type: %s; 3,840 signal x 6 exit settings, row i = (signal i // 6, exit i %% 6): %s'
       % (len(G), uniq, order, sig))
    ok &= full and uniq and order and sig
    # DIMS
    dims_ok = [d['name'] for d in C.DIMS] == SPEC_DIMS
    for d in C.DIMS:
        n = d['name']
        dims_ok &= (d['values'] == SPEC_VALUES[n] and all(type(a) is type(b) for a, b in zip(d['values'], SPEC_VALUES[n]))
                    and d['kind'] == SPEC_KIND[n] and d['side'] == SPEC_SIDE[n] and _same(d['default'], SPEC_DEFAULT[n])
                    and d.get('unused_when') == SPEC_UNUSED.get(n))
    dir_ok = 'inv' in [d['name'] for d in C.DIMS]
    _p('  DIMS = this file\'s reading of section 14 (names, values and their types, kinds, sides, defaults, unused_when): '
       '%s; the direction dimension is named inv (calib_analyze.DIR_NAMES): %s' % (dims_ok, dir_ok))
    ok &= dims_ok and dir_ok
    # values per dimension and None pattern
    cnt = {k: {} for k in SPEC_DIMS}
    for p in G:
        for k in SPEC_DIMS:
            cnt[k][repr(p[k])] = cnt[k].get(repr(p[k]), 0) + 1
    want = {'rsiLen': 5760, 'maLen': 5760, 'useEma': 11520, 'entryLvl': 5760, 'priorLvl': 7680, 'inv': 11520,
            'exitLvl': 7680}
    bal = all(set(cnt[k].values()) == {v} for k, v in want.items())
    bal &= cnt['fgfOn'] == {'False': 2304, 'True': 20736}
    bal &= cnt['fgfTf'] == {'None': 2304, "'15'": 6912, "'60'": 6912, "'240'": 6912}
    bal &= cnt['fgfBandAtr'] == {'None': 2304, '0.0': 6912, '0.25': 6912, '0.75': 6912}
    nn = all((p['fgfTf'] is None) == (not p['fgfOn']) == (p['fgfBandAtr'] is None) for p in G)
    _p('  every value appears equally often; fgfOn False on 2,304 rows (384 x 6), and exactly there fgfTf / fgfBandAtr '
       'are None: %s' % (bal and nn))
    ok &= bal and nn
    # mapping to the module's params
    bad = []
    for p in G[::6]:
        sp = C.signal_params({k: p[k] for k in C.SIGNAL_DIMS})
        q = trsi_params(p)
        mine, xq = trsi.split_params(q)
        if sp.keys() != mine.keys() or not all(_same(sp[k], mine[k]) for k in sp):
            bad.append((p, sp, mine))
    xbad = []
    for x in C.EXITS:
        X = C.exit_params(x)
        Xm = {'trsiInv': x['inv'], 'exitLvl': x['exitLvl'], 'path': 'mag', 'cost': 'ours'}
        if trsi._x_params(X, 'BTC') != trsi._x_params(Xm, 'BTC') or X['path'] != 'mag' or X['cost'] != 'ours':
            xbad.append(x)
    ts = all(C.tf_set(t) == TFSET[t] for t in TFSET)
    try:
        import calib_fgds
        import calib_amvi
        ts &= all(C.tf_set(t) == calib_fgds.tf_set(t) == calib_amvi.tf_set(t) for t in TFSET)
        ts_note = 'and = calib_fgds.tf_set = calib_amvi.tf_set'
    except Exception as e:      # noqa: BLE001
        ts_note = '(calib_fgds / calib_amvi not importable: %s)' % e
    _p('  every signal setting -> trsi.prepare params = this file\'s mapping (fgfParentTf = T, zones T / 2T / 4T): %d '
       'differ; every exit setting -> trsi.simulate params (inv = trsiInv, path mag, cost ours): %d differ; tf_set = '
       '15 / 15 30 60, 60 / 60 120 240, 240 / 240 480 960 %s: %s' % (len(bad), len(xbad), ts_note, ts))
    ok &= not bad and not xbad and ts
    # the defaults: the Pine files, the module, DIMS
    pi = pine_inputs(PINE)
    po = pine_inputs(PINE_ORIG)
    pine_def = {'rsiLen': pi['rsiLen'], 'maLen': pi['maLen'], 'useEma': pi['useEma'], 'entryLvl': pi['entryLvl'],
                'priorLvl': pi['priorLvl'], 'fgfOn': pi['fgfOn'], 'fgfTf': pi['fgfTf'], 'fgfBandAtr': pi['fgfBandAtr'],
                'inv': pi['trsiInv'], 'exitLvl': pi['exitLvl']}
    pine_ok = all(_same(pine_def[k], SPEC_DEFAULT[k]) for k in SPEC_DIMS) and C.DEFAULT_P == SPEC_DEFAULT \
        and all(_same(C.DEFAULT_P[k], SPEC_DEFAULT[k]) for k in SPEC_DIMS)
    pine_ok &= (pi['fgfParentTf'], pi['fgfZTf1'], pi['fgfZTf2'], pi['fgfZTf3']) == TFSET[pi['fgfTf']]
    orig_ok = all(_same(po[k], SPEC_DEFAULT[k]) for k in ('rsiLen', 'maLen', 'useEma', 'entryLvl', 'priorLvl', 'exitLvl'))
    mod_ok = all(_same(trsi.SIG_DEFAULTS[k], SPEC_DEFAULT[k]) for k in trsi.SIG_DEFAULTS) \
        and _same(trsi.X_DEFAULTS['exitLvl'], 50.0) and trsi.X_DEFAULTS['trsiInv'] is False \
        and fgf.DEFAULTS['fgfOn'] is True and fgf.DEFAULTS['fgfTf'] == '60' and fgf.DEFAULTS['fgfBandAtr'] == 0.25 \
        and (fgf.DEFAULTS['fgfParentTf'], fgf.DEFAULTS['fgfZTf1'], fgf.DEFAULTS['fgfZTf2'], fgf.DEFAULTS['fgfZTf3']) == TFSET['60'] \
        and trsi.X_DEFAULTS['qtyStep'] is None and trsi.CTRL_DEFAULTS['rsiFlat'] == 'float'
    dp, do = C.default_p(), C.default_p(source='orig')
    rows = (C.row_of('BTC', '1', dp), C.row_of('BTC', '1', do), C.row_of('XAU', '240', dict(dp, inv=True)))
    in_g = all(r is not None for r in rows) and G[rows[0]] == dp and G[rows[1]] == do
    _p('  defaults: the fused Pine (%s) = DEFAULT_P = the module defaults (trsi.SIG_DEFAULTS / X_DEFAULTS, fgf.DEFAULTS, '
       'qtyStep None, rsiFlat float): %s; the original Pine\'s strategy inputs equal them: %s; both script defaults '
       '(and their inverted twins) are grid rows (rows %s): %s'
       % (', '.join('%s=%r' % kv for kv in pine_def.items()), pine_ok and mod_ok, orig_ok, rows, in_g))
    ok &= pine_ok and mod_ok and orig_ok and in_g
    # fgfTf / fgfBandAtr cannot change a result with the filter off
    base = dict(SPEC_DEFAULT, fgfOn=False)
    P1 = trsi.prepare('XAU', '240', trsi.split_params(dict(trsi_params(dict(base, fgfTf='60', fgfBandAtr=0.25)),
                                                            fgfOn=False))[0])
    q = trsi.split_params(trsi_params(dict(base, fgfOn=True, fgfTf='15', fgfBandAtr=0.75)))[0]
    q['fgfOn'] = False
    P2 = trsi.prepare('XAU', '240', q)
    same_off = (np.array_equal(P1['long_cond'], P2['long_cond']) and np.array_equal(P1['buy_ok'], P2['buy_ok'])
                and bool(P1['buy_ok'].all()))
    for inv in (False, True):
        a = trsi.summary(P1, trsi.simulate(P1, {'trsiInv': inv, 'path': 'mag', 'cost': 'ours'}))
        b = trsi.summary(P2, trsi.simulate(P2, {'trsiInv': inv, 'path': 'mag', 'cost': 'ours'}))
        same_off &= all(_same(a[k], b[k]) for k in a)
    _p('  with the filter off, other fgfTf / fgfBandAtr / parent / zones change nothing (XAU 240: the same long_cond, '
       'buyOk all true, the same summaries): %s' % same_off)
    ok &= same_off
    # normalize
    cases = []

    def nz(raw, good, off=False, want=None):
        try:
            r = C.normalize(raw, off)
            res = good and (want is None or (r == want and all(_same(r[k], want[k]) for k in want)))
        except ValueError:
            res = not good
        cases.append(res)
    full_p = {('p_' + k): v for k, v in SPEC_DEFAULT.items()}
    nz(full_p, True, want=SPEC_DEFAULT)
    nz(SPEC_DEFAULT, True, want=SPEC_DEFAULT)
    nz(dict(SPEC_DEFAULT, fgfOn=False), True, want=dict(SPEC_DEFAULT, fgfOn=False, fgfTf=None, fgfBandAtr=None))
    nz(dict(SPEC_DEFAULT, fgfOn=False, fgfTf=None, fgfBandAtr=float('nan')), True,
       want=dict(SPEC_DEFAULT, fgfOn=False, fgfTf=None, fgfBandAtr=None))
    nz(dict(SPEC_DEFAULT, fgfTf=None), False)
    nz(dict(SPEC_DEFAULT, fgfTf=60), True, want=SPEC_DEFAULT)
    nz(dict(SPEC_DEFAULT, entryLvl=30), True, want=SPEC_DEFAULT)
    nz(dict(SPEC_DEFAULT, rsiLen=5.0), True, want=SPEC_DEFAULT)
    nz(dict(SPEC_DEFAULT, rsiLen=5.5), False)
    nz(dict(SPEC_DEFAULT, rsiLen=14), False)
    nz(dict(SPEC_DEFAULT, rsiLen=14), True, off=True, want=dict(SPEC_DEFAULT, rsiLen=14))
    nz(dict(SPEC_DEFAULT, rsiLen=0), False, off=True)
    nz(dict(SPEC_DEFAULT, fgfTf='30'), False)
    nz(dict(SPEC_DEFAULT, fgfTf='30'), True, off=True, want=dict(SPEC_DEFAULT, fgfTf='30'))
    nz(dict(SPEC_DEFAULT, fgfBandAtr=-0.1), False, off=True)
    nz(dict(SPEC_DEFAULT, useEma='yes'), False)
    nz(dict(SPEC_DEFAULT, inv=1), True, want=dict(SPEC_DEFAULT, inv=True))
    nz(dict(SPEC_DEFAULT, inv=True, trsiInv=True), False)
    nz({k: v for k, v in SPEC_DEFAULT.items() if k != 'exitLvl'}, False)
    nz(dict(SPEC_DEFAULT, exitLvl=True), False)
    _p('  normalize(): %d of %d cases as expected (p_ prefix, NaN / None for unused, int / float / str forms, off-grid '
       'numbers and filter timeframes, minval, unknown key, missing dimension, wrong type)' % (sum(cases), len(cases)))
    ok &= all(cases)
    # the files
    for pair, tf in CELLS:
        df, f = _cell_df(pair, tf)
        K = _keys(df)
        same_rows = len(df) == len(G) and all(a == b for a, b in zip(K, G)) and \
            all(all(_same(a[k], b[k]) for k in SPEC_DIMS) for a, b in zip(K, G))
        cols = list(df.columns)
        meta = C.read_meta(f)
        sc = trsi.summary(*_default_PR(pair, tf))
        want_cols = COLS_HEAD + list(sc.keys())
        types = (df['p_rsiLen'].dtype == np.int64 and df['p_maLen'].dtype == np.int64 and df['p_useEma'].dtype == bool
                 and df['p_fgfOn'].dtype == bool and df['p_inv'].dtype == bool and df['p_entryLvl'].dtype == np.float64
                 and df['p_fgfBandAtr'].dtype == np.float64 and df['p_exitLvl'].dtype == np.float64
                 and df['floor_ok'].dtype == bool and bool(df['floor_ok'].all()))
        ins = [inputs_here(p) for p in G]
        ins_ok = all(all(_same(df[c].iloc[i], ins[i][c]) for c in C.INPUT_NAMES) for i in range(0, len(G), 7))
        meta_ok = (meta is not None and meta['strategy'] == 'trsi' and meta['pair'] == pair and meta['tf'] == tf
                   and meta['path'] == 'mag' and meta['cost'] == 'ours' and meta['settings'] == 23040
                   and meta['window'] == list(WIN[pair]) and meta['mag_check']['mag_equals_tv']
                   and meta['mag_check']['mag_with_sub_equals_mag'] and meta['mag_check']['n_sub'] > 0)
        sha_now = {'trsi': _sha(trsi.__file__), 'fgf': _sha(fgf.__file__)}
        sha_ok = meta is not None and meta.get('fgf_sha256') == sha_now['fgf']
        sha_trsi = meta is not None and meta.get('trsi_sha256') == sha_now['trsi']
        dims_file = os.path.join(os.path.dirname(f), 'calib_trsi_dims.json')
        dj = os.path.exists(dims_file) and json.load(open(dims_file)) == C.DIMS
        _p('  %s %s file %s: %d rows = the grid in order: %s; columns = p_ x 10, fgfParentTf .. fgfZTf3, floor_ok, then '
           'the %d fields of trsi.summary in order: %s; column types, floor_ok all True: %s; input columns = this '
           'file\'s mapping: %s; metadata (strategy, cell, path mag, cost ours, 23,040, window, mag check): %s; fgf.py '
           'sha256 = now: %s, trsi.py sha256 = now: %s%s; dims.json = DIMS: %s'
           % (pair, tf, os.path.relpath(f, W), len(df), same_rows, len(sc), cols == want_cols, types, ins_ok, meta_ok,
              sha_ok, sha_trsi, '' if sha_trsi else ' (trsi.py changed since the file was written: re-run the cell)',
              dj))
        ok &= same_rows and cols == want_cols and types and ins_ok and meta_ok and sha_ok and dj
        # calib_analyze reads it
        try:
            import calib_analyze as A
            D = json.loads(json.dumps(C.DIMS))
            Cd = A.codes_of(df, D)
            jdir = next(j for j, d in enumerate(D) if d['name'].lower() in A.DIR_NAMES)
            A.RD = None
            i_def = C.row_of(pair, tf, C.default_p())
            i_org = C.row_of(pair, tf, C.default_p(source='orig'))
            nb_def = A.neighbours(Cd, D, jdir, i_def)
            nb_org = A.neighbours(Cd, D, jdir, i_org)
            # default: rsiLen 2, maLen 2, useEma 1, entryLvl 2, priorLvl 1, fgfOn 1, fgfTf 2, band 2, exitLvl 2 = 15
            # original: rsiLen 2, maLen 2, useEma 1, entryLvl 2, priorLvl 1, fgfOn 9 (every filter state), exitLvl 2 = 19
            an_ok = (D[jdir]['name'] == 'inv' and (Cd >= -1).all() and len(nb_def) == 15 and len(nb_org) == 19
                     and not (df['p_inv'].to_numpy()[nb_def] != df['p_inv'].iloc[i_def]).any())
            _p('  calib_analyze.py reads it: codes of every dimension, direction dimension %r; the default row has %d grid '
               'neighbours (15 expected), the original\'s default %d (19 expected: its filter-off row neighbours every '
               'filter state), none of them flips inv: %s' % (D[jdir]['name'], len(nb_def), len(nb_org), an_ok))
        except Exception as e:      # noqa: BLE001
            an_ok = False
            _p('  calib_analyze.py cannot read it: %r' % (e,))
        ok &= an_ok
    _free()
    return ok


def _default_PR(pair, tf):
    P = trsi.prepare(pair, tf, {})
    return P, trsi.simulate(P, {'path': 'mag', 'cost': 'ours'})


# ---------------------------------------------------------------------------------------------
# 2. the default rows
# ---------------------------------------------------------------------------------------------
def _one(pair, tf, p, *extra):
    r = subprocess.run([sys.executable, '-I', os.path.join(W, 'calib_trsi.py'), '--one', pair, tf, json.dumps(p)] + list(extra),
                       capture_output=True, text=True, cwd=W)
    return r.returncode, (json.loads(r.stdout) if r.returncode == 0 else r.stderr)


DEF_KEYS = (('normal', 'on', False, 'fgf'), ('inverted', 'on', True, 'fgf'), ('normal', 'off', False, 'orig'),
            ('inverted', 'off', True, 'orig'))


def test_2_default_rows():
    ok = True
    t0 = time.time()
    lines = []
    for pair in PAIRS:
        for tf in TFS:
            ref = json.load(open(os.path.join(OUT, 'inv_trsi_%s_%s.json' % (pair, tf))))
            bad = []
            f = _out_file(pair, tf)
            src = []
            if not FILES_ONLY:
                _free()
                cell = C.prepare_cell(pair, tf, sorted([SIG_DEF, SIG_ORIG]))
                res, info = C.run_prepared(cell, workers=1)
                df = C.frame(cell, res)
                K = _keys(df)
                src.append(('runner in memory', df, {C.key(k): i for i, k in enumerate(K)}))
                if info['worker_prepares'] + info['kept_prepares'] != 2:
                    bad.append('prepared %d times' % (info['worker_prepares'] + info['kept_prepares']))
            if os.path.exists(f) or (pair, tf) in CELLS:
                dff, _ = _cell_df(pair, tf)
                src.append(('file', dff, None))
            for name, df, pos in src:
                for dname, flt, inv, source in DEF_KEYS:
                    p = dict(C.default_p(source=source), inv=inv)
                    i = pos[C.key(p)] if pos is not None else C.row_of(pair, tf, p)
                    row = df.iloc[i]
                    r = ref['runs']['%s/%s/mag/ours' % (dname, flt)]
                    keys = [k for k in _sumcols(df)]
                    missing = [k for k in keys if k not in r]
                    if missing:
                        bad.append('%s: keys not in the saved run: %s' % (name, missing))
                    _cmp(row, r, [k for k in keys if k in r], '%s %s/%s' % (name, dname, flt), bad, js=True)
                    if not (row['floor_ok'] and all(_same(row[c], v) for c, v in inputs_here(p).items())):
                        bad.append('%s %s/%s: input columns / floor_ok' % (name, dname, flt))
            # trsi.run directly with the script's defaults (no runner mapping): the same as the saved runs
            for dname, flt, inv, source in DEF_KEYS:
                _, s = trsi.run(pair, tf, {'fgfOn': flt == 'on', 'trsiInv': inv, 'path': 'mag', 'cost': 'ours'})
                r = ref['runs']['%s/%s/mag/ours' % (dname, flt)]
                _cmp(s, r, list(s.keys()), 'trsi.run %s/%s' % (dname, flt), bad, js=True)
                if src:
                    df, pos = src[0][1], src[0][2]
                    p = dict(C.default_p(source=source), inv=inv)
                    _cmp(df.iloc[pos[C.key(p)]], s, list(s.keys()), 'runner vs trsi.run', bad)
            r0 = ref['runs']['normal/on/mag/ours']
            lines.append('%s %s: %s (normal/on: %d trades, net %+.3f%%, halves %+.2f / %+.2f%%)%s'
                         % (pair, tf, '+'.join(s[0] for s in src) + ' + trsi.run', r0['trades'], r0['net_pct'],
                            r0['h1r_pct'], r0['h2r_pct'], (' DIFFER: ' + _fmt_bad(bad)) if bad else ' = saved'))
            ok &= not bad
    _free()
    for ln in lines:
        _p('  ' + ln)
    _p('  the 4 default rows (normal / inverted x filter on / off, exitLvl 50) of all 14 cells equal '
       'out/inv_trsi_<PAIR>_<TF>.json runs[<direction>/<filter>/mag/ours], every summary field: %s (%.1fs)'
       % (ok, time.time() - t0))
    # the command line, on the --cells
    for pair, tf in CELLS:
        ref = json.load(open(os.path.join(OUT, 'inv_trsi_%s_%s.json' % (pair, tf))))
        bad = []
        n = 0
        for dname, flt, inv, source in DEF_KEYS:
            p = dict(C.default_p(source=source), inv=inv)
            runs = [('mag/ours', [], ref['runs']['%s/%s/mag/ours' % (dname, flt)]),
                    ('mag/stress', ['--cost', 'stress'], ref['runs_stress']['%s/%s/mag/stress' % (dname, flt)])]
            if dname == 'normal':
                runs.append(('tv/script', ['--path', 'tv', '--cost', 'tv'], ref['runs']['%s/%s/tv/script' % (dname, flt)]))
            for nm, extra, r in runs:
                rc, out = _one(pair, tf, {'p_' + k: v for k, v in p.items()}, *extra)
                n += 1
                if rc != 0:
                    bad.append('%s %s/%s: exit %d %s' % (nm, dname, flt, rc, str(out)[-300:]))
                    continue
                keys = [k for k in out if k not in ('setting',) and k not in C.INPUT_NAMES and k != 'floor_ok']
                # run_inv_trsi.py stores its own cost label in the saved run ('script' for the module's cost 'tv')
                if nm == 'tv/script':
                    keys.remove('cost')
                    if not (out['cost'] == 'tv' and r['cost'] == 'script' and r['params']['cost'] == 'tv'):
                        bad.append('--one tv/script %s/%s: cost echo %r / saved %r' % (dname, flt, out['cost'], r['cost']))
                _cmp(out, r, keys, '--one %s %s/%s' % (nm, dname, flt), bad, js=True)
                st = out['setting']
                if not (st['in_grid'] and st['row'] == C.row_of(pair, tf, p) and st['p'] == p and out['floor_ok'] is True
                        and st['path'] == nm.split('/')[0]):
                    bad.append('--one %s %s/%s: setting echo %r' % (nm, dname, flt, st))
        _p('  %s %s through the command line (%d calls: the 4 defaults with mag / ours and mag / stress, the 2 normal ones '
           'with tv / tv): equal to runs[...mag/ours], runs_stress[...mag/stress], runs[...tv/script]: %s%s'
           % (pair, tf, n, not bad, (' DIFFER: ' + _fmt_bad(bad)) if bad else ''))
        ok &= not bad
    return ok


# ---------------------------------------------------------------------------------------------
# 3. random rows through --one
# ---------------------------------------------------------------------------------------------
_PREP = {}


def _own(pair, tf, p, path='mag', cost='ours'):
    """One setting through trsi with this file's own mapping (prepared inputs cached here)."""
    q = trsi_params(p, path, cost)
    sp, x = trsi.split_params(q)
    ck = (pair, tf, tuple(sorted(sp.items())))
    P = _PREP.get(ck)
    if P is None:
        if len(_PREP) > 64:
            _PREP.clear()
        P = trsi.prepare(pair, tf, sp)
        _PREP[ck] = P
    return trsi.summary(P, trsi.simulate(P, x))


def test_3_one_rows():
    ok = True
    for pair, tf in CELLS:
        df, f = _cell_df(pair, tf)
        K = _keys(df)
        rng = np.random.default_rng(20261130 + (pair == 'BTC'))
        rows = sorted(int(i) for i in rng.choice(len(df), 30, replace=False))
        bad, bad_own = [], []
        t0 = time.time()
        cols = _rescols(df)
        for i in rows:
            p = K[i]
            rc, out = _one(pair, tf, {'p_' + k: v for k, v in p.items()})
            if rc != 0:
                bad.append('row %d: exit %d %s' % (i, rc, str(out)[-300:]))
                continue
            _cmp(df.iloc[i], out, cols, 'row %d' % i, bad)
            if out['setting']['row'] != i or out['setting']['p'] != p or not out['setting']['in_grid']:
                bad.append('row %d: setting %r' % (i, out['setting']))
            s = _own(pair, tf, p)
            _cmp(df.iloc[i], s, list(s.keys()), 'own row %d' % i, bad_own)
        dt = time.time() - t0
        n_on = sum(1 for i in rows if K[i]['fgfOn'])
        n_inv = sum(1 for i in rows if K[i]['inv'])
        _p('  %s %s: 30 random rows (%d with the filter on, %d inverted; rows %s ..) through --one, a new process each '
           '(%.1fs): every column equal and the row number echoed: %s%s; the same rows through trsi with this file\'s '
           'mapping: %s%s'
           % (pair, tf, n_on, n_inv, rows[:4], dt, not bad, (' DIFFER: ' + _fmt_bad(bad)) if bad else '', not bad_own,
              (' DIFFER: ' + _fmt_bad(bad_own)) if bad_own else ''))
        ok &= not bad and not bad_own
    # --path tv == mag; --off-grid; bad input
    pair, tf = CELLS[0]
    df, _ = _cell_df(pair, tf)
    K = _keys(df)
    i = C.row_of(pair, tf, dict(C.default_p(), rsiLen=2, entryLvl=50.0, fgfTf='15', inv=True))
    rc1, a = _one(pair, tf, K[i])
    rc2, b = _one(pair, tf, K[i], '--path', 'tv')
    tvmag = rc1 == 0 and rc2 == 0 and all(_same(a[k], b[k]) for k in a if k not in ('path', 'setting')) \
        and a['path'] == 'mag' and b['path'] == 'tv' and b['setting']['path'] == 'tv'
    rc3, c = _one(pair, tf, dict(C.default_p(), rsiLen=14, fgfTf='30', fgfBandAtr=0.5), '--off-grid')
    q = trsi_params(dict(C.default_p(), rsiLen=14, fgfTf='15'))
    q.update(fgfTf='30', fgfParentTf='30', fgfZTf1='30', fgfZTf2='60', fgfZTf3='120', fgfBandAtr=0.5)
    _, s3 = trsi.run(pair, tf, q)
    off = rc3 == 0 and not c['setting']['in_grid'] and c['setting']['row'] is None and all(_same(c[k], s3[k]) for k in s3) \
        and c['fgfZTf3'] == '120' and c['setting']['filter']['fgfZTf2'] == '60'
    rc4, e4 = _one(pair, tf, dict(C.default_p(), rsiLen=14))
    rc5, e5 = _one(pair, tf, dict(C.default_p(), rsiLenX=5))
    rc6, e6 = _one(pair, tf, '[1, 2]')
    rc7, e7 = _one(pair, tf, {k: v for k, v in C.default_p().items() if k != 'inv'})
    r_bad = rc4 == 2 and rc5 == 2 and rc6 == 2 and rc7 == 2
    _p('  %s %s: --path tv = mag on every field but the path echo: %s; --off-grid (rsiLen 14, fgfTf "30" with its parent / '
       'zones 30 / 30 60 120, band 0.5) = trsi.run, not a grid row: %s; refused with exit code 2 (not in the grid without '
       '--off-grid, unknown key, not an object, missing dimension): %s' % (pair, tf, tvmag, off, r_bad))
    ok &= tvmag and off and r_bad
    _PREP.clear()
    _free()
    return ok


# ---------------------------------------------------------------------------------------------
# 4. 1 worker vs 3 workers
# ---------------------------------------------------------------------------------------------
def test_4_workers():
    d1 = os.path.join(TMP, 'w1')
    d3 = os.path.join(TMP, 'w3')
    n = 23040
    calls = dict(prepare=0, simulate=0, fgf=0, rsi=0, ma=0)
    orig = dict(prepare=trsi.prepare, simulate=trsi.simulate, fgf=fgf.fgf_permissions, rsi=trsi._rsi,
                sma=trsi._sma_rows, ema=trsi._ema)

    def wrap(name, fn):
        def w(*a, **k):
            calls[name] += 1
            return fn(*a, **k)
        return w

    _free()
    trsi.prepare, trsi.simulate, fgf.fgf_permissions = wrap('prepare', orig['prepare']), wrap('simulate', orig['simulate']), \
        wrap('fgf', orig['fgf'])
    trsi._rsi, trsi._sma_rows, trsi._ema = wrap('rsi', orig['rsi']), wrap('ma', orig['sma']), wrap('ma', orig['ema'])
    try:
        a, ia = C.run_cell('XAU', '240', workers=1, out_dir=d1, verbose=False)
    finally:
        trsi.prepare, trsi.simulate, fgf.fgf_permissions = orig['prepare'], orig['simulate'], orig['fgf']
        trsi._rsi, trsi._sma_rows, trsi._ema = orig['rsi'], orig['sma'], orig['ema']
    _free()
    b, ib = C.run_cell('XAU', '240', workers=3, out_dir=d3, verbose=False)
    _free()
    _DF.pop(('XAU', '240'), None)
    f1 = os.path.join(d1, 'calib_trsi_XAU_240.parquet')
    f3 = os.path.join(d3, 'calib_trsi_XAU_240.parquet')
    fa = pd.read_parquet(f1)
    fb = pd.read_parquet(f3)
    same = fa.equals(fb) and a.equals(b) and a.equals(fa) and len(fa) == n and list(fa.columns) == list(fb.columns) \
        and all(fa[c].dtype == fb[c].dtype for c in fa.columns)
    byt = _sha(f1) == _sha(f3)
    dims = json.load(open(os.path.join(d1, 'calib_trsi_dims.json'))) == C.DIMS == json.load(open(os.path.join(d3, 'calib_trsi_dims.json')))
    want = dict(prepare=3840, simulate=n + 4, fgf=9, rsi=4, ma=8)
    once = calls == want and ia['prepares'] == 3840 == ib['prepares']
    _p('  XAU 240: %d rows x %d columns; 1 worker %.1fs (runs %.1fs), 3 workers %.1fs (runs %.1fs): frames %s, files %s '
       '(sha256 %s), dims.json = DIMS: %s'
       % (len(fa), len(fa.columns), ia['t_total'], ia['t_run'], ib['t_total'], ib['t_run'],
          'identical' if same else 'DIFFERENT', 'byte for byte equal' if byt else 'DIFFERENT bytes', _sha(f3)[:16], dims))
    _p('  the 1-worker run called trsi.prepare %d times (3,840 signal settings: %d in the warm-up, kept, + %d in the task '
       'loop), fgf.fgf_permissions %d (9 filter-on states), the RSI %d (4 rsiLen), the MA %d (8 maLen x useEma), '
       'trsi.simulate %d (23,040 rows + 3 mag checks + 1 kernel load): expected %r: %s; 3 workers: %d prepares (%d kept '
       '+ %d in the workers)'
       % (calls['prepare'], ia['kept_prepares'], ia['worker_prepares'], calls['fgf'], calls['rsi'], calls['ma'],
          calls['simulate'], want, once, ib['prepares'], ib['kept_prepares'], ib['worker_prepares']))
    ok = same and byt and dims and once
    fo = _out_file('XAU', '240')
    if os.path.exists(fo):
        fo_df = pd.read_parquet(fo)
        again = fo_df.equals(fb)
        _p('  out/calib_trsi_XAU_240.parquet (the production run) equals this re-run: %s (bytes %s)'
           % (again, 'equal' if _sha(fo) == _sha(f3) else 'different: the metadata differs only if trsi.py / fgf.py changed'))
        ok &= again
    return ok


# ---------------------------------------------------------------------------------------------
# 5. timing and memory, BTC 1
# ---------------------------------------------------------------------------------------------
_MEM_CODE = r"""
import os, sys, time
root = int(sys.argv[1])
def kb(pid, name, key):
    try:
        with open('/proc/%d/%s' % (pid, name)) as f:
            for line in f:
                if line.startswith(key):
                    return int(line.split()[1])
    except OSError:
        pass
    return 0
def children(pid):
    out = []
    for p in os.listdir('/proc'):
        if p.isdigit() and int(p) != os.getpid():
            try:
                with open('/proc/%s/stat' % p) as f:
                    s = f.read()
                if int(s[s.rindex(')') + 2:].split()[1]) == pid:
                    out.append(int(p))
            except (OSError, ValueError):
                pass
    return out
while os.path.exists('/proc/%d' % root):
    ch = children(root)
    pss = [kb(p, 'smaps_rollup', 'Pss:') for p in [root] + ch]
    prv = [kb(p, 'smaps_rollup', 'Private_Dirty:') for p in ch]
    print(len(ch), sum(pss), kb(root, 'status', 'VmRSS:'), max(prv or [0]), flush=True)
    time.sleep(0.25)
"""


class _MemWatch:
    """Samples four times a second, from a helper process, this process and its child processes (the forked
    workers): n children, the sum of their PSS (a page shared copy-on-write by k processes counts 1 / k in each,
    so the sum is the physical memory they hold together), this process' RSS and the largest private dirty memory
    of a child. peak() = the sample with the largest PSS sum."""

    def __enter__(self):
        self.p = subprocess.Popen([sys.executable, '-I', '-c', _MEM_CODE, str(os.getpid())], stdout=subprocess.PIPE,
                                  text=True)
        return self

    def __exit__(self, *exc):
        time.sleep(0.3)
        self.p.terminate()
        out = self.p.communicate()[0]
        self.samples = [tuple(int(v) for v in line.split()) for line in out.splitlines() if len(line.split()) == 4]
        return False

    def peak(self, min_children=0):
        s = [x for x in self.samples if x[0] >= min_children]
        return max(s, key=lambda x: x[1]) if s else None


def test_5_timing_btc1():
    _free()
    n_sig = 3840
    load0 = os.getloadavg()[0]
    with _MemWatch() as mw0:
        cell = C.prepare_cell('BTC', '1')
    pk0 = mw0.peak(0)
    _p('  BTC 1: %d chart bars, %d sub-bars; preparation %.1fs (warm-up: %d signal settings %.1fs, %.3f .. %.3fs each; '
       'sub-bar / mag check %.1fs; kernel %.1fs); memory during it (one process, PSS): %.0f MB'
       % (cell['bars'], cell['mag']['n_sub'], cell['t_prep'], cell['prepares'], cell['t_warm'], min(cell['t_prep_each']),
          max(cell['t_prep_each']), cell['t_mag'], cell['t_jit'], (pk0[1] / 1024.0) if pk0 else float('nan')))
    S = C.SIGNALS
    dflt = [si for si in range(n_sig) if all(S[si][k] == SPEC_DEFAULT[k] for k in ('rsiLen', 'maLen', 'useEma'))][:48]
    busy = [si for si in range(n_sig) if S[si]['rsiLen'] == 2 and S[si]['entryLvl'] == 50.0 and S[si]['priorLvl'] == 90.0][:48]
    quiet = [si for si in range(n_sig) if S[si]['rsiLen'] == 8 and S[si]['entryLvl'] == 20.0 and S[si]['priorLvl'] == 60.0][:48]
    passes = (('default', dflt), ('busiest', busy), ('quietest', quiet))
    per = []
    keep = None
    mem = []
    for name, idx in passes:
        with _MemWatch() as mw:
            res, info = C.run_prepared(cell, workers=3, sig_idx=idx)
        mem.append(mw)
        per.append(info['t_run'] / info['signal_settings'])
        tr = [res[si][0][cell['cols'].index('trades')] for si in idx]
        _p('  pass %-8s (%d signal settings, %d rows; %d .. %d trades per row): 3 workers %.1fs (%.3fs per signal setting, '
           'workers busy %.0f%%)' % (name, len(idx), info['settings'], min(tr), max(tr), info['t_run'], per[-1],
                                     100.0 * info['busy'] / (3 * info['t_run'])))
        if name == 'default':
            keep = res
    res1, info1 = C.run_prepared(cell, workers=1, sig_idx=passes[0][1])
    same = all(len(res1[si]) == len(keep[si]) and all(_same(x, y) for a, b in zip(res1[si], keep[si]) for x, y in zip(a, b))
               for si in passes[0][1])
    _p('  pass default with 1 worker: %.1fs (%.3fs per signal setting); speed-up of 3 workers x%.2f; rows identical to '
       'the 3-worker pass: %s' % (info1['t_run'], info1['t_run'] / info1['signal_settings'],
                                  info1['t_run'] / (per[0] * info1['signal_settings']), same))
    est = cell['t_prep'] + n_sig * float(np.mean(per))
    hi = cell['t_prep'] + n_sig * max(per)
    cpu = cell['t_prep'] + n_sig * info1['t_run'] / info1['signal_settings'] / 3.0
    _p('  full grid BTC 1 with 3 workers = preparation %.1fs + 3,840 signal settings (23,040 rows): %.1fs = %.1f min (mean '
       'of the passes), %.1f min (every signal setting as slow as in the slowest pass); from the 1-worker pass / 3: %.1f '
       'min; limit 45 min; load average %.2f -> %.2f'
       % (cell['t_prep'], est, est / 60.0, hi / 60.0, cpu / 60.0, load0, os.getloadavg()[0]))
    pk = [m.peak(3) for m in mem]
    mem_ok = all(p is not None for p in pk)
    if mem_ok:
        top = max(pk, key=lambda x: x[1])
        import resource
        rss_self = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        mem_ok = top[1] / 1024.0 < MEM_LIMIT_MB and (pk0 is None or pk0[1] / 1024.0 < MEM_LIMIT_MB)
        _p('  memory during the 3-worker passes: parent + workers hold %.0f MB together (sum of PSS; parent RSS %.0f MB, '
           'a worker\'s own private memory at most %.0f MB); peak RSS of this test process: %.0f MB; limit %d MB: %s'
           % (top[1] / 1024.0, top[2] / 1024.0, max(p[3] for p in pk) / 1024.0, rss_self, MEM_LIMIT_MB, mem_ok))
    else:
        _p('  memory: no sample with the parent and 3 workers alive (a pass shorter than the sampling interval?)')
        mem_ok = True
    del cell
    _free()
    return same and hi < 45 * 60.0 and mem_ok


# ---------------------------------------------------------------------------------------------
# 6. what every row must satisfy
# ---------------------------------------------------------------------------------------------
def test_6_row_consistency():
    ok = True
    for pair, tf in CELLS:
        df, _ = _cell_df(pair, tf)
        n = len(df)
        g = lambda c: df[c].to_numpy()          # noqa: E731
        tr = g('trades')
        c1 = (tr == g('h1_trades') + g('h2_trades')).all() and (tr == g('exit_rsi') + g('exit_end')).all() \
            and (tr == g('long') + g('short')).all()
        inv = g('p_inv')
        c2 = (g('short')[~inv] == 0).all() and (g('long')[inv] == 0).all()
        c3 = (tr == g('raw_long') - g('blocked_long') - g('zero_qty')).all() and (g('raw_short') == 0).all() \
            and (g('blocked_short') == 0).all()
        on = g('p_fgfOn')
        c4 = (g('blocked_long')[~on] == 0).all() and (g('sig_bars_ok')[~on] == g('sig_bars')[~on]).all() \
            and (g('sig_bars_ok') <= g('sig_bars')).all()
        echo = ((g('inv') == inv).all() and (g('exitLvl') == g('p_exitLvl')).all() and (g('fgfOn') == on).all()
                and (df['path'] == 'mag').all() and (df['cost'] == 'ours').all() and (df['rsiFlat'] == 'float').all()
                and (g('qty_step') == LOT[pair]).all() and (df['pair'] == pair).all() and (df['tf'] == tf).all()
                and (g('start') == WIN[pair][0]).all() and (g('end') == WIN[pair][1]).all()
                and len(set(g('bars'))) == 1 and bool(df['floor_ok'].all()))
        zq = int((g('zero_qty') > 0).sum()) + int((g('eq_le_zero') > 0).sum())
        # the signal counts belong to the signal setting (6 equal rows), sig_bars to the strategy setting (60 rows)
        sc = df[['sig_bars', 'sig_bars_ok', 'ulp_sig']].to_numpy().reshape(-1, 6, 3)
        c5 = (sc == sc[:, :1, :]).all()
        sb = g('sig_bars').reshape(384, 60)
        c5 &= (sb == sb[:, :1]).all()
        # raw_long / blocked_long do not depend on inv (same entries); the inverted twin trades the same bars
        a = df[~df['p_inv']].reset_index(drop=True)
        b = df[df['p_inv']].reset_index(drop=True)
        tw_keys = [k for k in SPEC_DIMS if k != 'inv']
        aligned = all(_same(x, y) for k in tw_keys for x, y in zip(a['p_' + k].to_numpy(dtype=object)[::97],
                                                                       b['p_' + k].to_numpy(dtype=object)[::97]))
        # rows i (normal) and i + 3 (inverted) in the file are twins
        ia = np.flatnonzero(~inv)
        twin_ok = aligned and (inv[ia + 3]).all() and zq == 0 and all(
            np.array_equal(g(k)[ia], g(k)[ia + 3], equal_nan=g(k).dtype.kind == 'f')
            for k in ('trades', 'h1_trades', 'h2_trades', 'exit_rsi', 'exit_end', 'raw_long', 'blocked_long',
                      'avg_bars_held', 'exposure', 'zero_length', 'sig_bars', 'sig_bars_ok'))
        _p('  %s %s (%d rows): trades = h1 + h2 = exit_rsi + exit_end = long + short: %s; normal rows long only, '
           'inverted short only: %s; trades = raw_long - blocked_long - zero_qty: %s; filter off: no block, sig_bars_ok = '
           'sig_bars: %s; echoes (inv, exitLvl, fgfOn, path mag, cost ours, rsiFlat float, lot step, cell, window, '
           'floor_ok): %s; rows with zero_qty or equity <= 0: %d; signal counts constant over the 6 exit settings and '
           'sig_bars over the 10 filter states: %s; every inverted twin trades the same bars (trades, halves, exit kinds, '
           'holding, exposure): %s'
           % (pair, tf, n, c1, c2, c3, c4, echo, zq, c5, twin_ok))
        ok &= c1 and c2 and c3 and c4 and echo and zq == 0 and c5 and twin_ok
        # every dimension changes results
        sigs = (df['trades'].astype(str) + '|' + df['net_pct'].round(9).astype(str) + '|'
                + df['h1r_pct'].round(9).astype(str) + '|' + df['h2r_pct'].round(9).astype(str)).to_numpy()
        K = _keys(df)
        live = {}
        for k in SPEC_DIMS:
            sel = [i for i in range(n) if K[i][k] is not None]
            groups = {}
            # a dimension unused on one side follows its switch: fgfOn groups ignore fgfTf / fgfBandAtr
            skip = {k} | ({'fgfTf', 'fgfBandAtr'} if k == 'fgfOn' else set())
            for i in sel:
                gk = tuple(repr(K[i][j]) for j in SPEC_DIMS if j not in skip)
                groups.setdefault(gk, set()).add(sigs[i])
            live[k] = sum(1 for v in groups.values() if len(v) > 1)
        all_live = all(v > 0 for v in live.values())
        dup = int(pd.Series(sigs).duplicated().sum())
        _p('  %s %s: groups (rows equal but for one dimension) in which that dimension changes the result: %s -> every '
           'dimension matters: %s; rows whose result repeats another row\'s: %d of %d'
           % (pair, tf, ', '.join('%s %d' % kv for kv in live.items()), all_live, dup, n))
        ok &= all_live
    return ok


# ---------------------------------------------------------------------------------------------
# 7. every row recomputed
# ---------------------------------------------------------------------------------------------
def _recompute(df, K, pair, tf, rows, tag):
    """rows of df recomputed with trsi (this file's mapping): trsi.prepare once per signal setting."""
    groups = {}
    for i in rows:
        sk = tuple(repr(K[i][k]) for k in SPEC_DIMS[:8])
        groups.setdefault(sk, []).append(i)
    bad = []
    cols = _sumcols(df)
    n_prep = 0
    for sk, idx in groups.items():
        sp, _ = trsi.split_params(trsi_params(K[idx[0]]))
        P = trsi.prepare(pair, tf, sp)
        n_prep += 1
        for i in idx:
            _, x = trsi.split_params(trsi_params(K[i]))
            s = trsi.summary(P, trsi.simulate(P, x))
            if list(s.keys()) != cols:
                bad.append('%s row %d: summary fields %r' % (tag, i, list(s.keys())))
            _cmp(_RowView(df, i), s, cols, '%s row %d' % (tag, i), bad)
            ins = inputs_here(K[i])
            for c, v in ins.items():
                if not _same(df[c].iloc[i], v):
                    bad.append('%s row %d: %s' % (tag, i, c))
    return bad, n_prep, len(groups)


class _RowView:
    """df row i without building a pandas Series (fast element access through cached numpy columns)."""
    _cache = {}

    def __init__(self, df, i):
        self.i = i
        if _RowView._cache.get('df') is not df:          # the frame itself is held: its id cannot be reused
            _RowView._cache = {'df': df, 'cols': {c: df[c].to_numpy(dtype=object) for c in df.columns}}

    def __getitem__(self, k):
        return _RowView._cache['cols'][k][self.i]


def test_7_all_rows():
    ok = True
    for pair, tf in CELLS:
        df, _ = _cell_df(pair, tf)
        K = _keys(df)
        t0 = time.time()
        bad, n_prep, n_g = _recompute(df, K, pair, tf, range(len(df)), '%s %s' % (pair, tf))
        _p('  %s %s: all %d rows recomputed in this process (trsi.prepare %d times, once per signal setting; trsi.simulate '
           '+ summary per row; this file\'s mapping) in %.1fs: every summary field and input column equal: %s%s'
           % (pair, tf, len(df), n_prep, time.time() - t0, not bad, (' DIFFER: ' + _fmt_bad(bad)) if bad else ''))
        ok &= not bad and n_prep == 3840
        trsi.clear_cache()
    _free()
    return ok


# ---------------------------------------------------------------------------------------------
# 8. other cells in memory
# ---------------------------------------------------------------------------------------------
def test_8_other_cells():
    ok = True
    rng = np.random.default_rng(20261131)
    for pair, tf in (('XAU', '1'), ('BTC', '5'), ('BTC', '60'), ('XAU', '120')):
        strat = sorted(int(i) for i in rng.choice(384, 3, replace=False))
        idx = [s * 10 + f for s in strat for f in range(10)]
        _free()
        t0 = time.time()
        cell = C.prepare_cell(pair, tf, idx)
        r1, i1 = C.run_prepared(cell, workers=1)
        r3, i3 = C.run_prepared(cell, workers=3)
        df = C.frame(cell, r3)
        same13 = C.frame(cell, r1).equals(df)
        K = _keys(df)
        G = C.grid(None, None, idx)
        in_order = K == G
        trsi.clear_cache()
        bad, n_prep, _ = _recompute(df, K, pair, tf, range(len(df)), '%s %s' % (pair, tf))
        el = int(((df['h1_trades'] >= 30) & (df['h2_trades'] >= 30)).sum())
        _p('  %s %s: 3 strategy settings (%s) x 10 filter states = %d rows in memory (%d prepared in the warm-up, %d in the '
           'tasks; mag check %s on %d sub-bars) in %.1fs: 1 worker = 3 workers: %s; grid order: %s; every row recomputed '
           'with this file\'s mapping: %s%s; rows with 30+ trades in each half: %d'
           % (pair, tf, strat, len(df), cell['prepares'], i3['worker_prepares'], cell['mag']['mag_equals_tv'],
              cell['mag']['n_sub'], time.time() - t0, same13, in_order, not bad, (' DIFFER: ' + _fmt_bad(bad)) if bad else '',
              el))
        ok &= same13 and in_order and not bad and i1['worker_prepares'] + i1['kept_prepares'] == 30
        del cell
    _free()
    return ok


# ---------------------------------------------------------------------------------------------
def main(argv):
    global CELLS, FILES_ONLY
    names = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--cells':
            CELLS = [tuple(c.split(':')) for c in argv[i + 1].split(',')]
            i += 2
            continue
        if a == '--files-only':
            FILES_ONLY = True
        else:
            names.append(a)
        i += 1
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    if names:
        tests = [(k, v) for k, v in tests if any(n in k for n in names)]
    _p('calib_tests_trsi: cells %s; trsi.py sha256 %s, fgf.py %s' % (CELLS, _sha(trsi.__file__)[:16], _sha(fgf.__file__)[:16]))
    fails = []
    t00 = time.time()
    for k, fn in tests:
        _p('== %s ==' % k)
        t0 = time.time()
        try:
            r = bool(fn())
        except Exception as e:      # noqa: BLE001
            import traceback
            traceback.print_exc()
            r = False
            _p('  exception: %r' % (e,))
        _p('%s %s (%.1fs)' % ('PASS' if r else 'FAIL', k, time.time() - t0))
        if not r:
            fails.append(k)
    _p('== %d tests, %d failed%s; %.1fs ==' % (len(tests), len(fails), (': ' + ', '.join(fails)) if fails else '',
                                              time.time() - t00))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
