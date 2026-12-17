"""fgft_analyze.py: Stage A analysis of the direction-filter TIME-settings search (FGFT_SPEC.md section 5).

Usage (python3 -I; 1 process):
  fgft_analyze.py [--reuse-rulec] [--no-btcb] [--btcb-only] [--perm-reps N]

Items (spec section 5):
 1. Rule C through the UNCHANGED $W/calib_analyze.py: `python3 -I $W/calib_analyze.py fgft_<host>` for every host
    -> $W/out/calib_rule_fgft_<host>.json (run here unless --reuse-rulec and the file already holds the host's 6 cells).
 2. Value added vs filter off, per host / cell / inv / blkClose: d_h1 = h1r_pct(setting) - h1r_pct(off), d_h2 likewise;
    consistent = both d > 0 and the setting positive in both halves with >= 30 trades per half. Counts per cell and
    marginal tables per time dimension (fgfTf, zoneMode, fgfLast, lastLen, duration = fgfLast+lastLen, fgfCheck).
 3. Null for the marginals: the same tables on the direction-flipped (inv True) rows; the day-flip / week-flip null of
    rc1_r240_06_null.py is NOT reused (it needs per-setting x per-entry-bar gross / cost matrices that Stage A did not
    store; see NULL_NOTE). A label-permutation reference for the between-value spread is added, clearly labelled.
 4. Best setting per cell by worst half among the consistent settings, with its rule-C-step-3 neighbours' mean
    (calib_analyze.neighbours, same code), labelled "best in sample, failed rule C" when it failed.
 5. Out-of-time BTCB (Binance 5-minute, 2023-11-01 .. 2024-11-17): every rule-C pass and every best-in-sample setting
    re-run at the cell's chart TF through calib_fgft.one (the function `calib_fgft.py --one` calls) on path mag
    ("5-minute magnifier") and tv, cost ours and stress, plus the filter-off control of the same host / TF / inv.
    The CLI itself fails for six hosts on BTCB (calib_<host>.FLOOR_PCT has no 'BTCB' key) and would give xpw the XAU
    cost model (sweep_core.metrics_raw keys the cost on pair == 'BTC'); this script registers FLOOR_PCT['BTCB'],
    danny.EXCH_TZ['BTCB'] and wraps sweep_core.metrics_raw in THIS process (no file edited) and cross-checks the
    in-process result against the CLI on the hosts where the CLI works.
Outputs: $W/out/fgft_summary.json, $W/out/fgft_tables.md; scratch under $W/fgft/analysis/ (btcb_runs.jsonl cache, logs).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.realpath(__file__))
W = os.path.dirname(HERE)
for _p in (W, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import calib_analyze as CA  # noqa: E402  (the unchanged rule-C module; only its helpers are imported)

HOSTS = ('xpw', 'xpw23', 'apex', 'hrd', 'danny', 'gvl', 'fgds', 'amvi', 'fgv5', 'trsi')
PAIRS = ('BTC', 'XAU')
TFS = ('15', '60', '240')
CELLS = [(p, t) for p in PAIRS for t in TFS]
OUT = os.path.join(W, 'out')
ANA = os.path.join(HERE, 'analysis')
os.makedirs(os.path.join(ANA, 'logs'), exist_ok=True)
MIN_TR = CA.MIN_TR
TIME_DIMS = ('fgfTf', 'zoneMode', 'fgfLast', 'lastLen', 'fgfCheck')
BTCB_WINDOW = (1698796800, 1731801600)
R_HOSTS = ('fgv5',)                       # scored in R units (net_r / h1_r / h2_r), not percent
# BTCB has no bars before its window (the Binance file starts 2023-11-01 00:00 UTC = the window start): two hosts cannot run on
# the spec window and are re-run on a warm-up-shifted window (same end, halves at ITS middle), labelled as such.
BTCB_SHIFT = {'xpw23': 1699056000,        # 2023-11-04: calib_xpw23.cell_floor needs ATR(14) / close finite on every window bar
              'amvi': 1717804800}         # 2024-06-08: the daily AMVI value (normalizationPeriod 200 + slow ATR 50) is NaN for the first 219 days
BTCB_SHIFT_WHY = {'xpw23': 'calib_xpw23.cell_floor raises when ATR(14) / close is not finite on every window bar; BTCB has no bars '
                           'before the window, so the start is moved 3 days (> 14 bars of the 240-minute chart) later',
                  'amvi': 'amvi.prepare asserts no NaN AMVI value of an enabled timeframe inside the window; the daily value needs '
                          '219 days of warm-up (fgft/analysis/probe_warmup.json: last NaN daily value at 2024-06-07), so the start is moved to '
                          '2024-06-08, the first day on which every enabled timeframe is finite: 162 days, under-powered'}
NO_OFF_HOSTS = ('fgds', 'amvi')           # their filter-off control rows take no trade (0 trades, halves 0)
NULL_NOTE = ('The day-flip / week-flip null generators ($W/rc1_r240_06_null.py) work on per-setting x per-entry-bar matrices of '
             'gross return, our cost and stressed cost (rc1_r240_grid_<PAIR>_<TF>.npz, built by rc1_r240_04_grid.py, which '
             're-simulated the whole apex grid of ONE cell directly on apex.py with trade frames). Stage A stored summaries only, '
             'and the ten hosts have ten different trade-frame APIs: reusing the method means a per-host trade-capture layer and a '
             're-run of all 45,984 rows of the 60 cells. Not cheap; not done. The null used here is the inverted-direction run '
             '(spec item 3, first half) plus a label-permutation reference computed on the summaries (added, labelled).')


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def num(v, nd=4):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return None if not np.isfinite(f) else round(f, nd)


def native(v):
    return CA.native(v)


def fmt(v, nd=2):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return '-'
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return ('%.' + str(nd) + 'f') % float(v)


def pct(v):
    return '-' if v is None else '%.0f%%' % (100.0 * v)


def fi(v):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return '-'
    return str(int(round(float(v))))


# ---------------------------------------------------------------------------------------------
# item 1: rule C through calib_analyze.py
# ---------------------------------------------------------------------------------------------
def rulec_file(host):
    return os.path.join(OUT, 'calib_rule_fgft_%s.json' % host)


def rulec_complete(host):
    fn = rulec_file(host)
    if not os.path.exists(fn):
        return False
    try:
        d = json.load(open(fn))
    except Exception:  # noqa: BLE001
        return False
    return all(('%s|%s' % c) in d for c in CELLS)


def run_rulec(host, log):
    cmd = [sys.executable, '-I', os.path.join(W, 'calib_analyze.py'), 'fgft_%s' % host]
    t0 = time.time()
    with open(os.path.join(ANA, 'logs', 'rulec_%s.log' % host), 'a') as f:
        f.write('\n## %s: %s\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), ' '.join(cmd)))
        f.flush()
        r = subprocess.run(cmd, cwd=W, stdout=f, stderr=subprocess.STDOUT, text=True)
    log.append({'host': host, 'cmd': ' '.join(cmd), 'rc': r.returncode, 'seconds': round(time.time() - t0, 1)})
    if r.returncode != 0:
        raise RuntimeError('calib_analyze.py fgft_%s failed (rc %d), see analysis/logs/rulec_%s.log' % (host, r.returncode, host))


def step_of_reason(r):
    r = r.lower()
    if r.startswith('no pick'):
        return 'step 2-3 (no pick)' if 'positive in both halves' in r else 'step 3 (no plateau)'
    if 'forward hold-out' in r:
        return 'step 4 (forward hold-out)'
    if 'reverse hold-out' in r:
        return 'step 4 (reverse hold-out)'
    if 'direction-flipped twin' in r:
        return 'step 5 (direction control)'
    if r.startswith('stressed costs'):
        return 'step 6 (stressed costs)'
    if 'does not reproduce' in r:
        return 'step 6 (recheck)'
    if r.startswith('nested forward'):
        return 'C2 step 7 (nested forward)'
    if r.startswith('nested reverse'):
        return 'C2 step 7 (nested reverse)'
    return r


# ---------------------------------------------------------------------------------------------
# the cells
# ---------------------------------------------------------------------------------------------
def load_cell(host, pair, tf):
    fn = os.path.join(OUT, 'calib_fgft_%s_%s_%s.parquet' % (host, pair, tf))
    t = pq.read_table(fn)
    md = json.loads(t.schema.metadata[b'calib']) if t.schema.metadata and b'calib' in t.schema.metadata else {}
    df = t.to_pandas().reset_index(drop=True)
    return df, md


def duration_of(row):
    if not bool(row['p_fgfOn']):
        return None
    last = row['p_fgfLast']
    if last == 'Until next signal':
        return 'Until next signal'
    return '%s %d' % (last, int(row['p_lastLen']))


def prep_cell(df, D):
    """sig / worst / in_floor / duration columns, codes; the same definitions as calib_analyze.analyze."""
    df = df.copy()
    df['worst'] = np.minimum(df.h1r_pct, df.h2r_pct)
    df['sig'] = (df.trades.astype(str) + '|' + df.net_pct.round(6).astype(str) + '|' + df.h1r_pct.round(6).astype(str) + '|'
                 + df.h2r_pct.round(6).astype(str))
    fl = df['floor_ok'].astype(bool) if 'floor_ok' in df.columns else pd.Series(True, index=df.index)
    df['in_floor'] = fl
    df['duration'] = [duration_of(r) for _, r in df.iterrows()]
    df['eligible'] = (df.h1_trades >= MIN_TR) & (df.h2_trades >= MIN_TR)
    df['both_pos'] = (df.h1r_pct > 0) & (df.h2r_pct > 0)
    C = CA.codes_of(df, D)
    return df, C


def check_dupes(df):
    """Tick rows == Candle close rows (byte-identical by construction in Stage A): count the differences."""
    on = df[df.p_fgfOn.astype(bool)]
    keys = ['p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen', 'p_inv', 'p_blkClose']
    a = on[on.p_fgfCheck == 'Tick'].copy()
    b = on[on.p_fgfCheck == 'Candle close'].copy()
    a['_k'] = [tuple(str(x) for x in r) for r in a[keys].to_numpy()]
    b['_k'] = [tuple(str(x) for x in r) for r in b[keys].to_numpy()]
    a = a.set_index('_k').sort_index()
    b = b.set_index('_k').sort_index()
    if len(a) != len(b) or not a.index.equals(b.index):
        return {'pairs': int(min(len(a), len(b))), 'differ': None, 'note': 'Tick / Candle close rows do not pair up'}
    cols = ['trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades']
    diff = 0
    for c in cols:
        x, y = a[c].to_numpy(float), b[c].to_numpy(float)
        diff += int((~((x == y) | (np.isnan(x) & np.isnan(y)))).sum())
    return {'pairs': int(len(a)), 'differ': diff}


def value_added(df):
    """d_h1 / d_h2 vs the filter-off control row of the same inv; consistent flag. Rows with fgfOn False get NaN."""
    df = df.copy()
    df['d_h1'] = np.nan
    df['d_h2'] = np.nan
    df['off_h1'] = np.nan
    df['off_h2'] = np.nan
    df['off_trades'] = np.nan
    for inv in (False, True):
        off = df[(~df.p_fgfOn.astype(bool)) & (df.p_inv.astype(bool) == inv)]
        if not len(off):
            continue
        o = off.iloc[0]
        m = df.p_fgfOn.astype(bool) & (df.p_inv.astype(bool) == inv)
        df.loc[m, 'd_h1'] = df.loc[m, 'h1r_pct'] - float(o['h1r_pct'])
        df.loc[m, 'd_h2'] = df.loc[m, 'h2r_pct'] - float(o['h2r_pct'])
        df.loc[m, 'off_h1'] = float(o['h1r_pct'])
        df.loc[m, 'off_h2'] = float(o['h2r_pct'])
        df.loc[m, 'off_trades'] = float(o['trades'])
    df['consistent'] = (df.d_h1 > 0) & (df.d_h2 > 0) & df.both_pos & df.eligible & df.p_fgfOn.astype(bool)
    return df


def blk_key(v):
    return 'none' if v is None or (isinstance(v, float) and np.isnan(v)) else str(bool(v))


def marginal(rows, dim, values):
    """Per value of a dimension on a set of filter-on Tick rows: n, consistent count / share, mean & median d."""
    out = {}
    for v in values:
        g = rows[rows[dim].astype(object).map(lambda x: str(x) if x is not None and not (isinstance(x, float) and np.isnan(x)) else None) == str(v)]
        n = int(len(g))
        out[str(v)] = {'n': n, 'consistent': int(g.consistent.sum()), 'share': (float(g.consistent.mean()) if n else None),
                       'mean_d_h1': num(g.d_h1.mean()) if n else None, 'mean_d_h2': num(g.d_h2.mean()) if n else None,
                       'mean_d': num(((g.d_h1 + g.d_h2) / 2).mean()) if n else None,
                       'median_d': num(((g.d_h1 + g.d_h2) / 2).median()) if n else None,
                       'mean_worst': num(g.worst.mean()) if n else None, 'eligible': int(g.eligible.sum()),
                       'both_pos_eligible': int((g.both_pos & g.eligible).sum())}
    return out


DIM_VALUES = {'fgfTf': ['5', '15', '30', '60', '120', '240', 'D'], 'zoneMode': ['follow', 'default', 'off'],
              'fgfLast': ['Until next signal', 'Minutes', 'Candles'], 'lastLen': ['1', '3', '10', '60', '240', '1440'],
              'duration': ['Until next signal', 'Minutes 60', 'Minutes 240', 'Minutes 1440', 'Candles 1', 'Candles 3', 'Candles 10'],
              'fgfCheck': ['Tick', 'Candle close']}
MARG_DIMS = ('fgfTf', 'zoneMode', 'fgfLast', 'lastLen', 'duration', 'fgfCheck')


def col_of(dim):
    return 'duration' if dim == 'duration' else 'p_' + dim


def str_col(df, dim):
    c = df[col_of(dim)]
    if dim == 'lastLen':
        return c.map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else str(int(x)))
    return c.map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else str(x))


def marginals_of(rows):
    out = {}
    for dim in MARG_DIMS:
        tmp = rows.copy()
        tmp[col_of(dim)] = str_col(rows, dim)
        out[dim] = marginal(tmp, col_of(dim), DIM_VALUES[dim])
    return out


def best_in_sample(df, C, D, jdir, cons_mask):
    """Best consistent row by worst half; its rule-C step-3 neighbours (same code as calib_analyze: differ in exactly
    one dimension, ordinal one step, same inv; own result and repeated results dropped; in-floor only)."""
    cand = df[cons_mask]
    if not len(cand):
        return None
    i = int(cand.worst.idxmax())
    r = df.loc[i]
    nb = CA.neighbours(C, D, jdir, i)
    nbd = df.loc[nb]
    nbd = nbd[nbd.in_floor & (nbd.sig != r['sig'])]
    nbd = nbd[~nbd.sig.duplicated(keep='first')]
    b = CA.brief(D, r)
    tw = C[i].copy()
    tw[jdir] = 1 - tw[jdir]
    tm = (C == tw).all(axis=1)
    twin = df[tm].iloc[0] if tm.any() else None
    b.update({'row': i, 'worst': num(r['worst']), 'd_h1': num(r['d_h1']), 'd_h2': num(r['d_h2']), 'off_h1': num(r['off_h1']),
              'off_h2': num(r['off_h2']), 'off_trades': num(r['off_trades']), 'perm_buy_share': num(r.get('perm_buy_share')),
              'perm_sell_share': num(r.get('perm_sell_share')),
              'n_nb': int(len(nbd)), 'nb_mean_worst': num(nbd.worst.mean()) if len(nbd) else None,
              'nb_share_pos': num(float((nbd.worst > 0).mean())) if len(nbd) else None,
              'nb_mean_h1': num(nbd.h1r_pct.mean()) if len(nbd) else None, 'nb_mean_h2': num(nbd.h2r_pct.mean()) if len(nbd) else None,
              'plateau': bool(len(nbd) >= CA.MIN_NB and len(nbd) and nbd.worst.mean() > 0),
              'twin': {'h1r_pct': num(twin['h1r_pct']), 'h2r_pct': num(twin['h2r_pct']), 'net_pct': num(twin['net_pct']),
                       'trades': int(twin['trades'])} if twin is not None else None,
              'direction_control': bool(twin is not None and r['h1r_pct'] > twin['h1r_pct'] and r['h2r_pct'] > twin['h2r_pct'])})
    # neighbours per time dimension (the sceptics' "neighbours in each time dimension")
    per_dim = {}
    for j, d in enumerate(D):
        if d['name'] not in TIME_DIMS:
            continue
        sel = nbd[(C[nbd.index.to_numpy(), j] != C[i, j]) if len(nbd) else np.zeros(0, bool)]
        if len(sel):
            per_dim[d['name']] = {'n': int(len(sel)), 'mean_worst': num(sel.worst.mean()), 'share_pos': num(float((sel.worst > 0).mean())),
                                  'values': [CA.label(D, x) for _, x in sel.iterrows()][:12]}
    b['nb_by_dim'] = per_dim
    return b


def cells_top(P, dim):
    """Per value of a dimension: the number of (host, pair, tf) blocks with at least one consistent setting in which that value has
    the strictly highest consistent share (normal and inverted separately)."""
    out = {v: {'normal': 0, 'inverted': 0} for v in DIM_VALUES[dim]}
    blocks = {'normal': 0, 'inverted': 0}
    tmp = P.copy()
    tmp['_v'] = str_col(P, dim)
    for dname, m in (('normal', ~tmp.inv), ('inverted', tmp.inv)):
        sub = tmp[m]
        for _, g in sub.groupby(['host', 'pair', 'tf']):
            if int(g.consistent.sum()) == 0:
                continue
            blocks[dname] += 1
            sh = g.groupby('_v').consistent.mean()
            if (sh == sh.max()).sum() == 1:
                out[str(sh.idxmax())][dname] += 1
    return {'values': out, 'blocks_with_consistent': blocks}


def perm_reference(pool_rows, dim, reps, seed=20261217):
    """Label-permutation reference (ADDED; not the spec's day/week-flip null): the observed range (max - min over
    values) of the consistent share of `dim` on the normal-direction Tick rows, against the same statistic when the
    dimension's values are permuted among the rows of each (host, cell, blkClose) block. Returns the observed range,
    the null's median / 95th percentile and P(null >= observed)."""
    rows = pool_rows.copy()
    rows['_v'] = str_col(rows, dim)
    rows = rows[rows['_v'].notna()]
    vals = DIM_VALUES[dim]
    codes = rows['_v'].map({v: k for k, v in enumerate(vals)}).to_numpy()
    cons = rows.consistent.to_numpy(bool)
    blocks = (rows.host + '|' + rows.pair + '|' + rows.tf + '|' + rows.blk).to_numpy()
    _, binv = np.unique(blocks, return_inverse=True)
    nv = len(vals)

    def stat(cd):
        cnt = np.bincount(cd, minlength=nv).astype(float)
        cs = np.bincount(cd, weights=cons, minlength=nv)
        with np.errstate(invalid='ignore', divide='ignore'):
            sh = cs / cnt
        sh = sh[cnt > 0]
        return float(sh.max() - sh.min()) if len(sh) else 0.0

    obs = stat(codes)
    rng = np.random.default_rng(seed)
    order = np.argsort(binv, kind='stable')
    bounds = np.flatnonzero(np.diff(binv[order])) + 1
    starts = np.concatenate([[0], bounds])
    ends = np.concatenate([bounds, [len(order)]])
    null = np.empty(reps)
    cd = codes.copy()
    for k in range(reps):
        keys = rng.random(len(order))
        for s, e in zip(starts, ends):
            idx = order[s:e]
            cd[idx] = codes[idx[np.argsort(keys[s:e])]]
        null[k] = stat(cd)
    return {'observed_range': num(obs), 'null_median': num(float(np.median(null))), 'null_q95': num(float(np.quantile(null, 0.95))),
            'p_null_ge_observed': num(float((null >= obs).mean())), 'reps': int(reps), 'rows': int(len(rows))}


# ---------------------------------------------------------------------------------------------
# item 5: BTCB
# ---------------------------------------------------------------------------------------------
_BTCB_READY = False


def btcb_setup():
    """Import the runner and register what calib_fgft.register_pair misses for BTCB, in this process only."""
    global _BTCB_READY
    if _BTCB_READY:
        return
    import importlib
    import calib_fgft as R  # noqa: F401
    R.register_pair('BTCB')
    notes = []
    for name in ('calib_xpw23', 'calib_danny', 'calib_gvl', 'calib_fgds', 'calib_amvi', 'calib_fgv5'):
        M = importlib.import_module(name)
        F = getattr(M, 'FLOOR_PCT', None)
        if isinstance(F, dict) and 'BTC' in F and 'BTCB' not in F:
            F['BTCB'] = F['BTC']
            notes.append('%s.FLOOR_PCT[BTCB] = %r (BTC)' % (name, F['BTC']))
    danny = importlib.import_module('danny')
    if 'BTCB' not in danny.EXCH_TZ:
        danny.EXCH_TZ['BTCB'] = 'UTC'
        notes.append("danny.EXCH_TZ[BTCB] = 'UTC' (Binance, same as BTC)")
    sc = importlib.import_module('sweep_core')
    if not getattr(sc.metrics_raw, '_fgft_btcb', False):
        orig = sc.metrics_raw

        def metrics_raw(pair, R_, t_close, start, end):
            return orig('BTC' if pair == 'BTCB' else pair, R_, t_close, start, end)
        metrics_raw._fgft_btcb = True
        sc.metrics_raw = metrics_raw
        notes.append("sweep_core.metrics_raw: pair 'BTCB' scored with the BTC cost model (the kernel keys the cost on pair == 'BTC')")
    _BTCB_READY = True
    return notes


BTCB_CACHE = os.path.join(ANA, 'btcb_runs.jsonl')
KEEP_BTCB = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades', 'pf', 'win_pct', 'max_dd_pct', 'perm_buy_share',
             'perm_sell_share', 'floor_ok', 'long_trades', 'short_trades', 'long', 'short')


def btcb_key(host, tf, p, path, cost, win=BTCB_WINDOW):
    return json.dumps([host, tf, {k: p[k] for k in sorted(p)}, path, cost, list(win)], sort_keys=True, default=str)


def load_btcb_cache():
    out = {}
    if os.path.exists(BTCB_CACHE):
        for line in open(BTCB_CACHE):
            line = line.strip()
            if line:
                d = json.loads(line)
                out[d['key']] = d
    return out


def btcb_run(host, tf, p, path, cost, cache, shared, win=BTCB_WINDOW):
    """One setting on BTCB through calib_fgft.one (the function behind `calib_fgft.py --one`); win = the window registered
    for BTCB in this process before the call (calib_fgft.register_pair reads the module constant BTCB_WINDOW)."""
    import calib_fgft as R
    win = tuple(int(v) for v in win)
    k = btcb_key(host, tf, p, path, cost, win)
    if k in cache:
        return cache[k]
    t0 = time.time()
    R.BTCB_WINDOW = win
    R.register_pair('BTCB')
    if (host, tf, win) not in shared:
        H = R.get_host(host)
        shared[(host, tf, win)] = H.warm('BTCB', tf)
    out = R.one(host, 'BTCB', tf, p, path, cost, shared=shared[(host, tf, win)])
    s = {kk: native(out.get(kk)) for kk in KEEP_BTCB if kk in out}
    s = {kk: (None if isinstance(v, float) and not math.isfinite(v) else v) for kk, v in s.items()}
    exits = {kk: native(v) for kk, v in out.items() if kk.startswith('exit_')}
    rec = {'key': k, 'host': host, 'pair': 'BTCB', 'tf': tf, 'p': p, 'path': path, 'cost': cost, 'summary': s, 'exits': exits,
           'seconds': round(time.time() - t0, 2), 'window': list(win)}
    with open(BTCB_CACHE, 'a') as f:
        f.write(json.dumps(rec, default=str) + '\n')
    cache[k] = rec
    return rec


def btcb_cli_check(host, tf, p, path, cost):
    """The same setting through the CLI wrapper (works on hosts without a FLOOR_PCT lookup); returns its summary or the error."""
    cmd = [sys.executable, '-I', os.path.join(W, 'calib_fgft_%s.py' % host), '--one', 'BTCB', tf, json.dumps(p), '--path', path, '--cost', cost]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=W)
    if r.returncode != 0:
        return {'rc': r.returncode, 'error': r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else ''}
    txt = r.stdout
    d = json.loads(txt[txt.index('{'):])
    return {'rc': 0, 'summary': {kk: d.get(kk) for kk in ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'pf')}}


# ---------------------------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--reuse-rulec', action='store_true', help='do not re-run calib_analyze.py for a host whose JSON holds its 6 cells')
    ap.add_argument('--no-btcb', action='store_true')
    ap.add_argument('--perm-reps', type=int, default=2000)
    ap.add_argument('--cli-checks', type=int, default=3, help='BTCB settings cross-checked through the CLI wrapper (hosts hrd / apex / trsi)')
    a = ap.parse_args(argv)
    T0 = time.time()
    summary = {'spec': 'FGFT_SPEC.md section 5', 'work_dir': W, 'generated_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               'min_trades_per_half': MIN_TR, 'hosts': list(HOSTS), 'cells': ['%s|%s' % c for c in CELLS],
               'sha256': {'calib_analyze.py': sha256(os.path.join(W, 'calib_analyze.py')), 'fgft/calib_fgft.py': sha256(os.path.join(HERE, 'calib_fgft.py')),
                          'fgf.py': sha256(os.path.join(W, 'fgf.py')), 'fgft/fgft_analyze.py': sha256(os.path.abspath(__file__))},
               'caveats': [], 'null_note': NULL_NOTE}
    caveats = summary['caveats']

    # ---- item 1
    print('== item 1: rule C (calib_analyze.py fgft_<host>) ==', flush=True)
    rulec_log = []
    for h in HOSTS:
        if a.reuse_rulec and rulec_complete(h):
            rulec_log.append({'host': h, 'reused': True, 'file': rulec_file(h)})
            print('  %s: reusing %s' % (h, rulec_file(h)), flush=True)
            continue
        print('  %s: running calib_analyze.py ...' % h, flush=True)
        run_rulec(h, rulec_log)
        print('    done in %.0fs' % rulec_log[-1]['seconds'], flush=True)
    summary['rulec_runs'] = rulec_log
    RULE = {h: json.load(open(rulec_file(h))) for h in HOSTS}

    # ---- items 2-4 on the cells
    print('== items 2-4: value added, marginals, best in sample ==', flush=True)
    cells = {}
    pool_rows = []        # filter-on Tick rows of every cell with host / pair / tf / blk columns (for the pooled marginals)
    pool_all_rows = []    # filter-on rows of BOTH check modes (for the fgfCheck marginal only)
    dupe_report = {}
    for h in HOSTS:
        D = json.load(open(os.path.join(OUT, 'calib_fgft_%s_dims.json' % h)))
        jdir = next(j for j, d in enumerate(D) if d['name'].lower() in CA.DIR_NAMES)
        CA.RD = None
        for pair, tf in CELLS:
            key = '%s|%s' % (pair, tf)
            df, md = load_cell(h, pair, tf)
            df, C = prep_cell(df, D)
            df = value_added(df)
            dupe_report['%s %s %s' % (h, pair, tf)] = check_dupes(df)
            on = df[df.p_fgfOn.astype(bool)]
            tick = on[on.p_fgfCheck == 'Tick']
            r = RULE[h].get(key, {})
            rc_steps = [step_of_reason(x) for x in r.get('reasons', [])]
            c2_steps = [step_of_reason(x) for x in r.get('reasons_c2', [])]
            # counts per inv x blk (distinct filter settings: Tick rows; Candle close rows are identical copies)
            va = {}
            for inv in (False, True):
                for bk in sorted(set(blk_key(v) for v in tick.p_blkClose.tolist())):
                    g = tick[(tick.p_inv.astype(bool) == inv) & (tick.p_blkClose.map(blk_key) == bk)]
                    o = g.iloc[0] if len(g) else None
                    va['%s|blk=%s' % ('inverted' if inv else 'normal', bk)] = {
                        'settings': int(len(g)), 'eligible': int(g.eligible.sum()), 'both_pos_eligible': int((g.both_pos & g.eligible).sum()),
                        'consistent': int(g.consistent.sum()), 'share_d_h1_pos': num(float((g.d_h1 > 0).mean())) if len(g) else None,
                        'share_d_h2_pos': num(float((g.d_h2 > 0).mean())) if len(g) else None,
                        'share_both_d_pos': num(float(((g.d_h1 > 0) & (g.d_h2 > 0)).mean())) if len(g) else None,
                        'mean_d_h1': num(g.d_h1.mean()) if len(g) else None, 'mean_d_h2': num(g.d_h2.mean()) if len(g) else None,
                        'off': {'h1r_pct': num(o['off_h1']), 'h2r_pct': num(o['off_h2']), 'trades': num(o['off_trades'], 0)} if o is not None else None,
                        'consistent_settings': [{'setting': CA.label(D, x), 'h1r_pct': num(x.h1r_pct), 'h2r_pct': num(x.h2r_pct),
                                                 'h1_trades': int(x.h1_trades), 'h2_trades': int(x.h2_trades), 'd_h1': num(x.d_h1), 'd_h2': num(x.d_h2),
                                                 'trades': int(x.trades), 'net_pct': num(x.net_pct)}
                                                for _, x in g[g.consistent].sort_values('worst', ascending=False).iterrows()]}
            n_norm = int(tick[(~tick.p_inv.astype(bool))].consistent.sum())
            n_inv = int(tick[tick.p_inv.astype(bool)].consistent.sum())
            # marginals per direction (Tick rows, all blk)
            marg = {'normal': marginals_of(tick[~tick.p_inv.astype(bool)]), 'inverted': marginals_of(tick[tick.p_inv.astype(bool)])}
            # best in sample: among consistent rows (any inv / blk), by worst half; also the best normal-direction one
            best = best_in_sample(df, C, D, jdir, df.consistent)
            best_normal = best_in_sample(df, C, D, jdir, df.consistent & ~df.p_inv.astype(bool))
            pick = r.get('pick')
            lab = None
            if best is not None:
                lab = 'passes rule C' if r.get('passes') and pick and pick.get('setting') == best['setting'] else 'best in sample, failed rule C'
                if r.get('passes') and not (pick and pick.get('setting') == best['setting']):
                    lab = 'best in sample (rule C passed with another pick)'
                best['label'] = lab
            cells['%s|%s' % (h, key)] = {
                'host': h, 'pair': pair, 'tf': tf, 'rows': int(len(df)), 'filter_settings_distinct': int(len(tick) // (2 * tick.p_blkClose.map(blk_key).nunique())),
                'window': md.get('window'), 'thinned': md.get('thinned'), 'path': md.get('path'), 'cost': md.get('cost'),
                'units': 'R' if h in R_HOSTS else 'percent',
                'rule_c': {'pool': r.get('pool'), 'eligible': r.get('eligible'), 'candidates': r.get('candidates'),
                           'candidates_normal': (r.get('by_direction') or {}).get('normal', {}).get('candidates'),
                           'candidates_inverted': (r.get('by_direction') or {}).get('inverted', {}).get('candidates'),
                           'passes': r.get('passes'), 'passes_c2': r.get('passes_c2'), 'failing_steps': rc_steps, 'failing_steps_c2': c2_steps,
                           'reasons': r.get('reasons'), 'reasons_c2': r.get('reasons_c2'), 'pick': pick, 'pick_twin': r.get('pick_twin'),
                           'control_pass': r.get('control_pass'), 'stress_pass': r.get('stress_pass'), 'pick_stress': r.get('pick_stress'),
                           'pick_tv': r.get('pick_tv'), 'pick_recheck_ok': r.get('pick_recheck_ok'),
                           'forward': r.get('forward'), 'reverse': r.get('reverse'), 'nested_fwd': r.get('nested_fwd'), 'nested_rev': r.get('nested_rev'),
                           'why_no_pick': r.get('why_no_pick'), 'default': r.get('default'),
                           'holdout_possible': bool((r.get('eligible') or 0) >= 2 * CA.TOPN)},
                'my_counts': {'eligible_tick_rows': int(tick.eligible.sum()), 'both_pos_eligible_tick_rows': int((tick.both_pos & tick.eligible).sum()),
                              'consistent_normal': n_norm, 'consistent_inverted': n_inv, 'consistent_total': int(tick.consistent.sum())},
                'value_added': va, 'marginals': marg, 'best_in_sample': best, 'best_in_sample_normal': best_normal,
            }
            t2 = tick.copy()
            t2['host'], t2['pair'], t2['tf'] = h, pair, tf
            t2['blk'] = t2.p_blkClose.map(blk_key)
            POOL_COLS = ['host', 'pair', 'tf', 'blk', 'p_inv', 'p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen', 'p_fgfCheck', 'duration',
                         'consistent', 'd_h1', 'd_h2', 'worst', 'eligible', 'both_pos', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades']
            pool_rows.append(t2[POOL_COLS])
            t3 = on.copy()
            t3['host'], t3['pair'], t3['tf'] = h, pair, tf
            t3['blk'] = t3.p_blkClose.map(blk_key)
            pool_all_rows.append(t3[POOL_COLS])
            print('  %-5s %s %-3s rows %4d | elig %4s cand %3s | C %s C2 %s | consistent normal %3d inverted %3d | best %s'
                  % (h, pair, tf, len(df), r.get('eligible'), r.get('candidates'), 'PASS' if r.get('passes') else 'no', 'PASS' if r.get('passes_c2') else 'no',
                     n_norm, n_inv, (best['setting'] + ' worst %.2f' % best['worst']) if best else '-'), flush=True)
    summary['cells'] = cells
    summary['tick_vs_candle_close'] = dupe_report
    nd = sum(1 for v in dupe_report.values() if v.get('differ'))
    caveats.append('fgfCheck: "Tick" and "Candle close" are the same code path on closed history bars (fgf.py); every Candle close row is '
                   'a byte-identical copy of its Tick row (%d of %d cells show any difference). Stage A searched ONE check mode; counts of '
                   '"settings" here are over the 147 distinct Tick settings and the fgfCheck marginal is identical by construction.' % (nd, len(dupe_report)))

    # ---- pooled marginals (items 2-3)
    P = pd.concat(pool_rows, ignore_index=True)
    P['inv'] = P.p_inv.astype(bool)
    real_off = P[~P.host.isin(NO_OFF_HOSTS)]
    pct_hosts = real_off[~real_off.host.isin(R_HOSTS)]
    pooled = {}
    for name, sub in (('all_hosts', P), ('hosts_with_off_control', real_off), ('percent_hosts_with_off_control', pct_hosts)):
        pooled[name] = {'hosts': sorted(sub.host.unique().tolist()), 'rows_normal': int((~sub.inv).sum()), 'rows_inverted': int(sub.inv.sum()),
                        'normal': marginals_of(sub[~sub.inv]), 'inverted': marginals_of(sub[sub.inv])}
    # the fgfCheck marginal needs both check modes (identical by construction; shown to prove it)
    PA = pd.concat(pool_all_rows, ignore_index=True)
    PA['inv'] = PA.p_inv.astype(bool)
    for name, sub in (('all_hosts', PA), ('hosts_with_off_control', PA[~PA.host.isin(NO_OFF_HOSTS)]),
                      ('percent_hosts_with_off_control', PA[~PA.host.isin(NO_OFF_HOSTS) & ~PA.host.isin(R_HOSTS)])):
        for dname, m in (('normal', ~sub.inv), ('inverted', sub.inv)):
            tmp = sub[m].copy()
            tmp['p_fgfCheck'] = str_col(tmp, 'fgfCheck')
            pooled[name][dname]['fgfCheck'] = marginal(tmp, 'p_fgfCheck', DIM_VALUES['fgfCheck'])
    # breadth: in how many (host, cell) blocks with at least one consistent setting is each value the (strict) top value
    pooled['all_hosts']['cells_top'] = {dim: cells_top(P, dim) for dim in ('fgfTf', 'zoneMode', 'duration')}
    # per host (normal / inverted) consistent share by fgfTf and duration, for the tables
    per_host = {}
    for h in HOSTS:
        sub = P[P.host == h]
        per_host[h] = {'normal': marginals_of(sub[~sub.inv]), 'inverted': marginals_of(sub[sub.inv]),
                       'rows_normal': int((~sub.inv).sum()), 'consistent_normal': int(sub[~sub.inv].consistent.sum()),
                       'consistent_inverted': int(sub[sub.inv].consistent.sum())}
    per_cell = {}
    for pair, tf in CELLS:
        sub = P[(P.pair == pair) & (P.tf == tf)]
        per_cell['%s|%s' % (pair, tf)] = {'normal': marginals_of(sub[~sub.inv]), 'inverted': marginals_of(sub[sub.inv])}
    # twin pairs: normal vs inverted consistency of the same filter setting / blk
    keyc = ['host', 'pair', 'tf', 'blk', 'p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen']
    Pn = P[~P.inv].copy()
    Pi = P[P.inv].copy()
    Pn['_k'] = [tuple(str(x) for x in r) for r in Pn[keyc].to_numpy()]
    Pi['_k'] = [tuple(str(x) for x in r) for r in Pi[keyc].to_numpy()]
    mrg = Pn[['_k', 'consistent']].merge(Pi[['_k', 'consistent']], on='_k', suffixes=('_n', '_i'))
    twins = {'pairs': int(len(mrg)), 'normal_only': int((mrg.consistent_n & ~mrg.consistent_i).sum()), 'inverted_only': int((~mrg.consistent_n & mrg.consistent_i).sum()),
             'both': int((mrg.consistent_n & mrg.consistent_i).sum()), 'neither': int((~mrg.consistent_n & ~mrg.consistent_i).sum())}
    # label-permutation reference (added)
    print('== label-permutation reference (%d reps) ==' % a.perm_reps, flush=True)
    perm = {}
    normal_pool = P[~P.inv].copy()
    inv_pool = P[P.inv].copy()
    for dim in ('fgfTf', 'zoneMode', 'duration', 'fgfLast', 'lastLen'):
        perm[dim] = {'normal': perm_reference(normal_pool, dim, a.perm_reps), 'inverted': perm_reference(inv_pool, dim, a.perm_reps, seed=20261218)}
        print('  %-9s normal range %.3f (null median %.3f, q95 %.3f, p %.3f) | inverted range %.3f (p %.3f)'
              % (dim, perm[dim]['normal']['observed_range'], perm[dim]['normal']['null_median'], perm[dim]['normal']['null_q95'],
                 perm[dim]['normal']['p_null_ge_observed'], perm[dim]['inverted']['observed_range'], perm[dim]['inverted']['p_null_ge_observed']), flush=True)
    summary['marginals'] = {'pooled': pooled, 'per_host': per_host, 'per_cell': per_cell, 'twin_pairs': twins, 'label_permutation_reference': perm,
                            'definition': 'rows = the 147 distinct filter settings (Tick rows) x blkClose of every host x cell; consistent = d_h1 > 0 and '
                                          'd_h2 > 0 vs the filter-off control of the same inv, the setting positive in both halves with >= 30 trades in each; '
                                          'share = consistent / rows with that value; mean_d = mean over rows of (d_h1 + d_h2) / 2 in the host\'s units '
                                          '(percent; fgv5 in R)'}
    caveats.append('Value added vs filter off is undefined for fgds and amvi: their filter-off control rows take no trade (0 trades, halves 0), so '
                   'd_h1 / d_h2 equal the setting\'s own halves and "consistent" collapses to "positive in both halves with 30+ trades each". '
                   'gvl\'s control is the file default (fgfOn False, every permission True). The pooled tables are given with and without these hosts.')
    caveats.append('fgv5 is scored in R units (net_r / h1_r / h2_r as net_pct / h1r_pct / h2r_pct, calib_fgv5): its d values are in R, not percent; '
                   'excluded from the percent-only pooled mean d, included in every count / share.')
    caveats.append('xpw on BTC runs the file-default trailing TP 2.0 / 1.0 in PRICE units (no 1-minute noise floor in calib_xpw.py); its BTC rows are '
                   'trail-noise results, not filter-timing evidence (notes.md). They are counted here and flagged.')
    caveats.append('calib_analyze\'s hold-outs need >= 80 eligible settings after its duplicate-signature drop (holdout(): len(el) < 2 * TOPN fails); cells '
                   'below that fail both hold-outs by construction, not by evidence: see rule_c.holdout_possible per cell.')
    caveats.append(NULL_NOTE)
    caveats.append('No cell was skipped (60 of 60 parquets present; fgds XAU 240 is the fixer\'s smoke-test cell, byte-identical to a run of the same '
                   'runner); nothing was thinned (metadata thinned == [] in every file).')

    # ---- passes
    passes = []
    for h in HOSTS:
        for pair, tf in CELLS:
            r = RULE[h].get('%s|%s' % (pair, tf), {})
            if r.get('passes'):
                passes.append({'host': h, 'pair': pair, 'tf': tf, 'pick': r.get('pick'), 'pick_twin': r.get('pick_twin'), 'control_pass': r.get('control_pass'),
                               'stress_pass': r.get('stress_pass'), 'pick_stress': r.get('pick_stress'), 'pick_tv': r.get('pick_tv'), 'passes_c2': r.get('passes_c2'),
                               'nested_fwd': r.get('nested_fwd'), 'nested_rev': r.get('nested_rev'), 'forward': r.get('forward'), 'reverse': r.get('reverse'),
                               'reasons_c2': r.get('reasons_c2'), 'eligible': r.get('eligible'), 'candidates': r.get('candidates'), 'pool': r.get('pool')})
    summary['passes'] = passes
    summary['totals'] = {'cells': len(cells), 'rows': int(sum(c['rows'] for c in cells.values())),
                         'cells_holdout_possible': int(sum(1 for c in cells.values() if c['rule_c']['holdout_possible'])),
                         'cells_with_candidates': int(sum(1 for c in cells.values() if (c['rule_c']['candidates'] or 0) > 0)),
                         'cells_with_pick': int(sum(1 for c in cells.values() if c['rule_c']['pick'])),
                         'cells_pass_c': int(sum(1 for c in cells.values() if c['rule_c']['passes'])),
                         'cells_pass_c2': int(sum(1 for c in cells.values() if c['rule_c']['passes_c2'])),
                         'cells_with_consistent_normal': int(sum(1 for c in cells.values() if c['my_counts']['consistent_normal'] > 0)),
                         'cells_with_consistent_inverted': int(sum(1 for c in cells.values() if c['my_counts']['consistent_inverted'] > 0)),
                         'consistent_rows_normal': int(sum(c['my_counts']['consistent_normal'] for c in cells.values())),
                         'consistent_rows_inverted': int(sum(c['my_counts']['consistent_inverted'] for c in cells.values())),
                         'tick_rows_per_direction': int((~P.inv).sum())}
    summary['n_passes_rule_c'] = len(passes)
    summary['n_passes_c2'] = sum(1 for p in passes if p['passes_c2'])
    print('== rule C passes: %d (C2: %d) ==' % (len(passes), summary['n_passes_c2']), flush=True)

    # ---- item 5: BTCB
    btcb = {'window': list(BTCB_WINDOW), 'mid': BTCB_WINDOW[0] + (BTCB_WINDOW[1] - BTCB_WINDOW[0]) // 2, 'label_mag': '5-minute magnifier (data/BTCB_1.parquet holds the 5-minute rows)',
            'cost_model': 'BTC (registered by calib_fgft.register_pair)', 'runs': [], 'controls': [], 'skipped': [], 'cli_checks': [], 'registrations': None}
    pre_days = {}
    for pr, win0 in (('BTC', 1731801600), ('XAU', 1483315200), ('BTCB', BTCB_WINDOW[0])):
        fn = os.path.join(W, 'data', '%s_60.parquet' % pr)
        if os.path.exists(fn):
            t0_ = int(pd.read_parquet(fn, columns=['t_open']).t_open.min())
            pre_days[pr] = round((win0 - t0_) / 86400.0, 1)
    btcb['pre_window_days'] = pre_days
    if not a.no_btcb:
        print('== item 5: BTCB out-of-time ==', flush=True)
        for tf in ('5', '15', '30', '60', '120', '240', 'D', 'W', 'M', '1'):
            fn = os.path.join(W, 'data', 'BTCB_%s.parquet' % tf)
            if not os.path.exists(fn):
                btcb['skipped'].append('data file missing: %s' % fn)
        if btcb['skipped']:
            caveats.append('BTCB not run: ' + '; '.join(btcb['skipped']))
        else:
            btcb['data_files'] = {tf: int(pq.read_metadata(os.path.join(W, 'data', 'BTCB_%s.parquet' % tf)).num_rows) for tf in ('1', '5', '15', '60', '240', 'D', 'W', 'M')}
            btcb['registrations'] = btcb_setup()
            cache = load_btcb_cache()
            shared = {}
            todo = []     # (host, tf, p, why, origin cell)
            for p_ in passes:
                todo.append((p_['host'], p_['tf'], p_['pick']['p'], 'rule-C pass', '%s %s' % (p_['pair'], p_['tf'])))
            for ck, c in cells.items():
                b = c.get('best_in_sample')
                if b is not None:
                    todo.append((c['host'], c['tf'], b['p'], b['label'], '%s %s' % (c['pair'], c['tf'])))
            def run_all(host, tf, p, win):
                res, errs = {}, []
                for path in ('mag', 'tv'):
                    for cost in ('ours', 'stress'):
                        try:
                            x = btcb_run(host, tf, p, path, cost, cache, shared, win)
                            d = dict(x['summary'])
                            d['exits'] = x['exits']
                            d['seconds'] = x['seconds']
                            res['%s/%s' % (path, cost)] = d
                        except Exception as e:  # noqa: BLE001
                            res['%s/%s' % (path, cost)] = {'error': repr(e)[:300]}
                            errs.append(repr(e)[:200])
                return res, errs

            seen = {}
            btcb['shifted'] = []
            for host, tf, p, why, origin in todo:
                p = dict(p)
                if p.get('lastLen') is not None:
                    p['lastLen'] = int(p['lastLen'])
                k0 = (host, tf, json.dumps(p, sort_keys=True, default=str))
                if k0 in seen:
                    seen[k0]['origins'].append({'cell': origin, 'why': why})
                    continue
                rec = {'host': host, 'tf': tf, 'p': p, 'setting': ', '.join('%s=%s' % (kk, v) for kk, v in p.items() if v is not None),
                       'origins': [{'cell': origin, 'why': why}], 'results': {}, 'window': list(BTCB_WINDOW), 'window_note': 'spec window',
                       'spec_window_error': None}
                res, errs = run_all(host, tf, p, BTCB_WINDOW)
                if errs and host in BTCB_SHIFT:
                    rec['spec_window_error'] = errs[0]
                    win = (BTCB_SHIFT[host], BTCB_WINDOW[1])
                    res, errs = run_all(host, tf, p, win)
                    rec['window'] = list(win)
                    rec['window_note'] = 'warm-up-shifted window %s .. %s (%d days, halves at %d): %s' % (
                        time.strftime('%Y-%m-%d', time.gmtime(win[0])), time.strftime('%Y-%m-%d', time.gmtime(win[1])), (win[1] - win[0]) // 86400,
                        win[0] + (win[1] - win[0]) // 2, BTCB_SHIFT_WHY[host])
                    btcb['shifted'].append({'host': host, 'tf': tf, 'setting': rec['setting'], 'spec_window_error': rec['spec_window_error'], 'window': list(win)})
                rec['results'] = res
                rec['errors'] = errs
                for e in errs:
                    btcb['skipped'].append('%s %s %s (%s): %s' % (host, tf, rec['setting'], rec['window_note'][:40], e))
                win = tuple(rec['window'])
                # the filter-off control of the same host / tf / inv, same window
                poff = {'fgfOn': False, 'inv': p['inv']}
                ctl, cerr = run_all(host, tf, poff, win)
                rec['off_control'] = ctl
                # value added out of time (mag/ours)
                m, o = rec['results'].get('mag/ours', {}), ctl.get('mag/ours', {})
                if m.get('h1r_pct') is not None and o.get('h1r_pct') is not None:
                    rec['oot'] = {'d_h1': num(m['h1r_pct'] - o['h1r_pct']), 'd_h2': num(m['h2r_pct'] - o['h2r_pct']),
                                  'both_halves_positive': bool(m['h1r_pct'] > 0 and m['h2r_pct'] > 0),
                                  'eligible': bool((m.get('h1_trades') or 0) >= MIN_TR and (m.get('h2_trades') or 0) >= MIN_TR),
                                  'consistent': bool(m['h1r_pct'] > 0 and m['h2r_pct'] > 0 and m['h1r_pct'] > o['h1r_pct'] and m['h2r_pct'] > o['h2r_pct']
                                                     and (m.get('h1_trades') or 0) >= MIN_TR and (m.get('h2_trades') or 0) >= MIN_TR),
                                  'stress_both_positive': bool((rec['results'].get('mag/stress', {}).get('h1r_pct') or -1) > 0 and (rec['results'].get('mag/stress', {}).get('h2r_pct') or -1) > 0),
                                  'tv_both_positive': bool((rec['results'].get('tv/ours', {}).get('h1r_pct') or -1) > 0 and (rec['results'].get('tv/ours', {}).get('h2r_pct') or -1) > 0)}
                seen[k0] = rec
                btcb['runs'].append(rec)
                mo = rec['results'].get('mag/ours', {})
                print('  %-5s BTCB %-3s %-70s mag/ours trades %5s net %8s h1 %8s h2 %8s | %s%s' % (host, tf, rec['setting'][:70], mo.get('trades'), fmt(mo.get('net_pct')),
                      fmt(mo.get('h1r_pct')), fmt(mo.get('h2r_pct')), why, '' if rec['window_note'] == 'spec window' else ' [SHIFTED WINDOW]'), flush=True)
            # CLI cross-check, every host: the default filter setting on BTCB 60 (spec window) through the CLI wrapper
            # (`calib_fgft_<host>.py --one BTCB 60 ...`) against the same setting through calib_fgft.one in this process
            import calib_fgft as R
            for host in HOSTS:
                pdef = R.default_setting(host)
                mine, err = None, None
                try:
                    x = btcb_run(host, '60', pdef, 'mag', 'ours', cache, shared, BTCB_WINDOW)
                    mine = {kk: x['summary'].get(kk) for kk in ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'pf')}
                except Exception as e:  # noqa: BLE001
                    err = repr(e)[:200]
                c = btcb_cli_check(host, '60', pdef, 'mag', 'ours')
                same = None
                if c.get('rc') == 0 and mine is not None:
                    same = all(abs(float(c['summary'][kk] or 0) - float(mine.get(kk) or 0)) < 1e-9 for kk in ('trades', 'net_pct', 'h1r_pct', 'h2r_pct'))
                verdict = ('CLI failed: ' + c.get('error', '')) if c.get('rc') != 0 else ('in-process failed: ' + err if err else ('equal' if same else 'DIFFERENT'))
                btcb['cli_checks'].append({'host': host, 'tf': '60', 'setting': 'default filter setting (fgfTf 60, default zones, Until next signal, Tick, inv False)',
                                           'cli': c, 'in_process': mine, 'in_process_error': err, 'equal': same, 'verdict': verdict})
                print('  CLI check %-5s BTCB 60 default: %s' % (host, verdict), flush=True)
            n_chk = sum(1 for c in btcb['cli_checks'] if c.get('equal'))
            cli_fail = [c['host'] for c in btcb['cli_checks'] if c['cli'].get('rc') != 0]
            cli_diff = [c['host'] for c in btcb['cli_checks'] if c.get('equal') is False]
            caveats.append('BTCB runs went through calib_fgft.one() in-process (the function behind `calib_fgft.py --one`) after registering FLOOR_PCT[BTCB] on '
                           'calib_xpw23 / danny / gvl / fgds / amvi / fgv5, danny.EXCH_TZ[BTCB] and the BTC cost model in sweep_core.metrics_raw for pair BTCB in '
                           'this process (no file edited). Measured on the default filter setting, BTCB 60: the CLI wrapper fails for %s and gives a DIFFERENT result '
                           'for %s (xpw: sweep_core.metrics_raw keys the cost model on pair == \'BTC\', so the CLI scores BTCB with the XAU cost model); it is equal '
                           'to the in-process result for %d hosts. These three registrations belong in calib_fgft.register_pair for Stage B. The magnifier on BTCB '
                           'steps through 5-minute sub-bars ("5-minute magnifier"), coarser than BTC\'s 1-minute.' % (', '.join(cli_fail) or 'no host', ', '.join(cli_diff) or 'no host', n_chk))
            caveats.append('BTCB has NO history before its window (the Binance file starts 2023-11-01 00:00 UTC = the window start; the BTC data had %.0f days '
                           'and the XAU data %.0f days before their windows): every host\'s indicators and the filter\'s own series (fgfTf D with W / M zones '
                           'most of all) warm up inside the BTCB window, so its first weeks carry fewer signals and permissions than steady state. Two hosts '
                           'cannot run on the spec window at all and were run on a warm-up-shifted window (labelled in the table): %s.'
                           % (pre_days.get('BTC', float('nan')), pre_days.get('XAU', float('nan')),
                              '; '.join('%s: %s' % (h, BTCB_SHIFT_WHY[h]) for h in BTCB_SHIFT)))
    summary['btcb'] = btcb

    # ---- write
    json.dump(summary, open(os.path.join(OUT, 'fgft_summary.json'), 'w'), indent=1, default=str)
    write_tables(summary)
    print('wrote %s and %s in %.0fs' % (os.path.join(OUT, 'fgft_summary.json'), os.path.join(OUT, 'fgft_tables.md'), time.time() - T0), flush=True)
    return 0


# ---------------------------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------------------------
def md_table(header, rows):
    out = ['| ' + ' | '.join(header) + ' |', '|' + '|'.join('---' for _ in header) + '|']
    for r in rows:
        out.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    return '\n'.join(out)


def short_steps(steps):
    m = {'step 2-3 (no pick)': 'no cand', 'step 3 (no plateau)': 'no plateau', 'step 4 (forward hold-out)': 'fwd', 'step 4 (reverse hold-out)': 'rev',
         'step 5 (direction control)': 'dir', 'step 6 (stressed costs)': 'stress', 'step 6 (recheck)': 'recheck', 'C2 step 7 (nested forward)': 'nest-f',
         'C2 step 7 (nested reverse)': 'nest-r'}
    return ','.join(m.get(s, s) for s in steps)


def write_tables(S):
    L = []
    L.append('# FGFT Stage A analysis (FGFT_SPEC.md section 5)')
    L.append('')
    L.append('Generated %s from the 60 Stage A cells `out/calib_fgft_<host>_<PAIR>_<TF>.parquet` (path mag, cost ours, fair halves h1r/h2r). '
             'Rule C = the unchanged `calib_analyze.py` (`out/calib_rule_fgft_<host>.json`). "Consistent" = both halves better than the filter-off '
             'control of the same direction, positive in both halves, >= %d trades per half. Counts of settings are over the 147 distinct filter settings '
             '(the "Candle close" rows are byte-identical copies of the "Tick" rows, see caveats). fgv5 is scored in R units.' % (S['generated_utc'], S['min_trades_per_half']))
    L.append('')
    cells = S['cells']
    T = S['totals']
    L.append('**Totals**: %d cells, %d rows; cells where the hold-outs were possible (80+ eligible): %d; cells with at least one candidate: %d; with a rule-C pick '
             '(steps 1-3): %d; rule C passes: %d; C2 passes: %d. Consistent (value-added) settings: %d normal / %d inverted of %d per direction; cells with any: '
             '%d normal / %d inverted of 60.' % (T['cells'], T['rows'], T['cells_holdout_possible'], T['cells_with_candidates'], T['cells_with_pick'], T['cells_pass_c'],
                                                T['cells_pass_c2'], T['consistent_rows_normal'], T['consistent_rows_inverted'], T['tick_rows_per_direction'],
                                                T['cells_with_consistent_normal'], T['cells_with_consistent_inverted']))
    L.append('')
    # 1. verdict grid
    L.append('## 1. Rule C verdicts, hosts x cells')
    L.append('')
    L.append('Each cell: `C`/`C2` verdict with the failing steps (no cand = no setting positive in both halves with 30+ trades each; no plateau = no pick with '
             '5+ neighbours of positive mean worst half; fwd/rev = hold-outs; dir = direction control; stress = stressed costs; nest-f/nest-r = C2 nested picks); '
             '`el` = eligible pool after the duplicate drop, `cand` = candidates (normal/inverted). `el < 80` means the hold-outs fail by construction.')
    L.append('')
    hdr = ['host'] + ['%s %s' % c for c in [tuple(x.split('|')) for x in S['cells_order']]] if 'cells_order' in S else ['host'] + ['%s %s' % (p, t) for p in PAIRS for t in TFS]
    rows = []
    for h in S['hosts']:
        r = [h]
        for p in PAIRS:
            for t in TFS:
                c = cells['%s|%s|%s' % (h, p, t)]
                rc = c['rule_c']
                v = ('**PASS C%s**' % ('2' if rc['passes_c2'] else '') if rc['passes'] else 'no (%s)' % short_steps(rc['failing_steps']))
                r.append('%s; el %s cand %s/%s' % (v, rc['eligible'], rc['candidates_normal'], rc['candidates_inverted']))
        rows.append(r)
    L.append(md_table(hdr, rows))
    L.append('')
    # 2. consistent counts grid
    L.append('## 2. Value added vs filter off: consistent settings per cell (normal / inverted direction)')
    L.append('')
    L.append('Of the 147 distinct filter settings x blkClose rows per direction (294 for xpw / apex / hrd, 147 for the others). fgds and amvi have no '
             'filter-off trades (their count = positive in both halves with 30+ trades each).')
    L.append('')
    rows = []
    for h in S['hosts']:
        r = [h]
        for p in PAIRS:
            for t in TFS:
                c = cells['%s|%s|%s' % (h, p, t)]
                mc = c['my_counts']
                nrow = sum(v['settings'] for k, v in c['value_added'].items() if k.startswith('normal'))
                r.append('%d / %d of %d' % (mc['consistent_normal'], mc['consistent_inverted'], nrow))
        rows.append(r)
    L.append(md_table(hdr, rows))
    L.append('')
    # 3. per host x cell detail
    L.append('## 3. Per host x cell: rows, eligible, candidates, rule C, best in sample')
    L.append('')
    L.append('best = the consistent setting with the best worst half (any direction / blkClose); nb = its rule-C step-3 neighbours (n, mean worst half, share positive). '
             'Units: percent (fgv5: R).')
    L.append('')
    hdr3 = ['host', 'cell', 'rows', 'eligible', 'cand n/i', 'rule C', 'C2', 'failing steps', 'consistent n/i', 'best in sample (label)', 'h1 / h2', 'trades h1/h2', 'd vs off h1/h2', 'nb n / mean / pos', 'twin h1/h2']
    rows = []
    for h in S['hosts']:
        for p in PAIRS:
            for t in TFS:
                c = cells['%s|%s|%s' % (h, p, t)]
                rc, b, mc = c['rule_c'], c['best_in_sample'], c['my_counts']
                if b:
                    bs = '%s (%s)' % (b['setting'].replace('fgfOn=True, ', ''), b['label'])
                    hh = '%s / %s' % (fmt(b['h1r_pct']), fmt(b['h2r_pct']))
                    tt = '%s / %s' % (fi(b['h1_trades']), fi(b['h2_trades']))
                    dd = '%s / %s' % (fmt(b['d_h1']), fmt(b['d_h2']))
                    nb = '%s / %s / %s' % (b['n_nb'], fmt(b['nb_mean_worst']), pct(b['nb_share_pos']))
                    tw = '%s / %s' % (fmt(b['twin']['h1r_pct']), fmt(b['twin']['h2r_pct'])) if b.get('twin') else '-'
                else:
                    bs = hh = tt = dd = nb = tw = '-'
                rows.append([h, '%s %s' % (p, t), c['rows'], rc['eligible'], '%s/%s' % (rc['candidates_normal'], rc['candidates_inverted']),
                             'PASS' if rc['passes'] else 'no', 'PASS' if rc['passes_c2'] else 'no', short_steps(rc['failing_steps_c2']) or '-',
                             '%d/%d' % (mc['consistent_normal'], mc['consistent_inverted']), bs, hh, tt, dd, nb, tw])
    L.append(md_table(hdr3, rows))
    L.append('')
    # 4. marginals
    M = S['marginals']
    L.append('## 4. Which times help? Marginal tables per time dimension (normal vs inverted direction)')
    L.append('')
    L.append(M['definition'] + '.')
    L.append('')
    L.append('"cells where top" = the number of (host, cell) blocks with at least one consistent setting in which the value has the strictly highest consistent share: '
             'a value that helps "from the whole grid" should top many blocks, not one. Median d in 4.1 mixes percent and R units (fgv5) and hosts without an off control; 4.2 is the clean table.')
    L.append('')
    L.append('Null: the inverted-direction rows (the same settings, the opposite side at the same entries). A value that is "consistent" as often in the inverted '
             'direction as in the normal one, or whose mean d is alike in both, is not evidence of timing. The day-flip / week-flip null was not run (caveats). '
             'The label-permutation reference (added, not the spec\'s null) tests whether the spread of consistent shares across the values of a dimension exceeds '
             'what a random assignment of the same rows to the values gives (within host x cell x blkClose blocks).')
    L.append('')
    for pool_name, title in (('all_hosts', 'All 10 hosts, 60 cells'), ('percent_hosts_with_off_control', 'Hosts with a real filter-off control, percent units (xpw, xpw23, apex, hrd, danny, gvl, trsi)')):
        pool = M['pooled'][pool_name]
        L.append('### 4.%d %s (rows: normal %d, inverted %d)' % (1 if pool_name == 'all_hosts' else 2, title, pool['rows_normal'], pool['rows_inverted']))
        L.append('')
        for dim in ('fgfTf', 'zoneMode', 'duration', 'fgfCheck'):
            rows = []
            ct = pool.get('cells_top', {}).get(dim)
            for v, mn in pool['normal'][dim].items():
                mi = pool['inverted'][dim][v]
                if pool_name == 'all_hosts':
                    rows.append([v, mn['n'], mn['consistent'], pct(mn['share']), fmt(mn['median_d']), (ct['values'][v]['normal'] if ct else '-'),
                                 mi['consistent'], pct(mi['share']), fmt(mi['median_d']), (ct['values'][v]['inverted'] if ct else '-')])
                else:
                    rows.append([v, mn['n'], mn['consistent'], pct(mn['share']), fmt(mn['mean_d']), fmt(mn['median_d']), mi['consistent'], pct(mi['share']), fmt(mi['mean_d']), fmt(mi['median_d'])])
            L.append('**%s**' % dim + (' (both check modes are the same code path: identical by construction)' if dim == 'fgfCheck' else ''))
            L.append('')
            if pool_name == 'all_hosts':
                bw = ct['blocks_with_consistent'] if ct else None
                L.append(md_table([dim, 'rows (per dir)', 'consistent normal', 'share normal', 'median d normal (mixed units)', 'cells where top (normal)%s' % (' of %d' % bw['normal'] if bw else ''),
                                   'consistent inverted', 'share inverted', 'median d inverted (mixed units)', 'cells where top (inverted)%s' % (' of %d' % bw['inverted'] if bw else '')], rows))
            else:
                L.append(md_table([dim, 'rows (per dir)', 'consistent normal', 'share normal', 'mean d normal', 'median d normal', 'consistent inverted', 'share inverted', 'mean d inverted', 'median d inverted'], rows))
            L.append('')
    L.append('### 4.3 Label-permutation reference for the spread of consistent shares (added; all hosts)')
    L.append('')
    rows = []
    for dim, v in M['label_permutation_reference'].items():
        n, i = v['normal'], v['inverted']
        rows.append([dim, fmt(n['observed_range'], 3), fmt(n['null_median'], 3), fmt(n['null_q95'], 3), fmt(n['p_null_ge_observed'], 3), fmt(i['observed_range'], 3), fmt(i['null_q95'], 3), fmt(i['p_null_ge_observed'], 3), n['reps']])
    L.append(md_table(['dimension', 'normal: observed range', 'null median', 'null q95', 'P(null >= obs)', 'inverted: observed range', 'null q95', 'P(null >= obs)', 'reps'], rows))
    L.append('')
    tw = M['twin_pairs']
    L.append('Twin pairs (same filter setting and blkClose, normal vs inverted): %d pairs; consistent in the normal direction only %d, inverted only %d, both %d, neither %d.'
             % (tw['pairs'], tw['normal_only'], tw['inverted_only'], tw['both'], tw['neither']))
    L.append('')
    L.append('### 4.4 Per host: consistent share by fgfTf (normal direction; inverted in brackets)')
    L.append('')
    rows = []
    for h in S['hosts']:
        ph = M['per_host'][h]
        r = [h, '%d / %d' % (ph['consistent_normal'], ph['rows_normal'])]
        for v in DIM_VALUES['fgfTf']:
            mn, mi = ph['normal']['fgfTf'][v], ph['inverted']['fgfTf'][v]
            r.append('%s (%s)' % (pct(mn['share']), pct(mi['share'])))
        rows.append(r)
    L.append(md_table(['host', 'consistent / rows'] + ['fgfTf %s' % v for v in DIM_VALUES['fgfTf']], rows))
    L.append('')
    L.append('### 4.5 Per host: consistent share by duration (normal direction; inverted in brackets)')
    L.append('')
    rows = []
    for h in S['hosts']:
        ph = M['per_host'][h]
        r = [h]
        for v in DIM_VALUES['duration']:
            mn, mi = ph['normal']['duration'][v], ph['inverted']['duration'][v]
            r.append('%s (%s)' % (pct(mn['share']), pct(mi['share'])))
        rows.append(r)
    L.append(md_table(['host'] + DIM_VALUES['duration'], rows))
    L.append('')
    L.append('### 4.6 Per cell (pair x chart TF, all hosts): consistent share by fgfTf, normal (inverted)')
    L.append('')
    rows = []
    for ck, pc in M['per_cell'].items():
        r = [ck.replace('|', ' ')]
        for v in DIM_VALUES['fgfTf']:
            mn, mi = pc['normal']['fgfTf'][v], pc['inverted']['fgfTf'][v]
            r.append('%s (%s)' % (pct(mn['share']), pct(mi['share'])))
        rows.append(r)
    L.append(md_table(['cell'] + ['fgfTf %s' % v for v in DIM_VALUES['fgfTf']], rows))
    L.append('')
    # 5. passes
    L.append('## 5. Rule C passes (%d; C2 %d)' % (S['n_passes_rule_c'], S['n_passes_c2']))
    L.append('')
    if not S['passes']:
        L.append('No (host, cell) passed rule C.')
    for p in S['passes']:
        pk = p['pick']
        L.append('- **%s %s %s**: %s | halves %s / %s, trades %s (h1 %s, h2 %s), net %s, pf %s | neighbours %s, mean worst %s, share positive %s | '
                 'direction control %s (twin halves %s / %s) | stress halves %s / %s (%s) | tv path net %s halves %s / %s | hold-outs fwd %s rev %s | C2 %s (nested fwd %s: %s; rev %s: %s) | eligible %s candidates %s'
                 % (p['host'], p['pair'], p['tf'], pk['setting'], fmt(pk['h1r_pct']), fmt(pk['h2r_pct']), fi(pk['trades']), fi(pk.get('h1_trades')), fi(pk.get('h2_trades')), fmt(pk['net_pct']), fmt(pk.get('pf')),
                    pk.get('n_nb'), fmt(pk.get('nb_mean')), pct(pk.get('nb_share_pos')), 'pass' if p['control_pass'] else 'FAIL',
                    fmt((p['pick_twin'] or {}).get('h1r_pct')), fmt((p['pick_twin'] or {}).get('h2r_pct')),
                    fmt((p['pick_stress'] or {}).get('h1r_pct')), fmt((p['pick_stress'] or {}).get('h2r_pct')), 'pass' if p['stress_pass'] else 'FAIL',
                    fmt((p['pick_tv'] or {}).get('net_pct')), fmt((p['pick_tv'] or {}).get('h1r_pct')), fmt((p['pick_tv'] or {}).get('h2r_pct')),
                    'ok' if (p['forward'] or {}).get('pass') else 'no', 'ok' if (p['reverse'] or {}).get('pass') else 'no',
                    'PASS' if p['passes_c2'] else 'no', 'ok' if (p['nested_fwd'] or {}).get('pass') else 'no', (p['nested_fwd'] or {}).get('setting') or (p['nested_fwd'] or {}).get('why'),
                    'ok' if (p['nested_rev'] or {}).get('pass') else 'no', (p['nested_rev'] or {}).get('setting') or (p['nested_rev'] or {}).get('why'), p['eligible'], p['candidates']))
    L.append('')
    # near misses: picks that exist but failed
    L.append('### 5b. Rule C picks that failed (the pick exists: steps 1-3 passed)')
    L.append('')
    rows = []
    for h in S['hosts']:
        for p in PAIRS:
            for t in TFS:
                rc = cells['%s|%s|%s' % (h, p, t)]['rule_c']
                pk = rc.get('pick')
                if pk and not rc['passes']:
                    rows.append([h, '%s %s' % (p, t), pk['setting'].replace('fgfOn=True, ', ''), '%s / %s' % (fmt(pk['h1r_pct']), fmt(pk['h2r_pct'])), fi(pk['trades']),
                                 '%s / %s' % (pk.get('n_nb'), fmt(pk.get('nb_mean'))), 'pass' if rc['control_pass'] else 'FAIL',
                                 '%s / %s' % (fmt((rc['pick_stress'] or {}).get('h1r_pct')), fmt((rc['pick_stress'] or {}).get('h2r_pct'))), short_steps(rc['failing_steps'])])
    L.append(md_table(['host', 'cell', 'pick', 'h1 / h2', 'trades', 'nb n / mean', 'dir control', 'stress h1 / h2', 'failing steps'], rows) if rows else 'none')
    L.append('')
    # 6. BTCB
    B = S['btcb']
    L.append('## 6. Out-of-time: BTCB (Binance BTCUSDT, %s .. %s UTC, halves at %s)' % (B['window'][0], B['window'][1], B['mid']))
    L.append('')
    L.append('Every rule-C pass and every best-in-sample setting re-run at its cell\'s chart TF on BTCB over the year before the Bitstamp window; path mag = %s; '
             'cost ours / stress = the BTC cost model. "off" = the filter-off control of the same host / TF / direction (mag/ours). Units percent (fgv5: R).' % B['label_mag'])
    L.append('')
    if B['runs']:
        rows = []
        for r in B['runs']:
            R = r['results']
            mo, ms, to, ts = R.get('mag/ours', {}), R.get('mag/stress', {}), R.get('tv/ours', {}), R.get('tv/stress', {})
            off = (r.get('off_control') or {}).get('mag/ours', {})
            wn = 'spec' if r['window_note'] == 'spec window' else 'SHIFTED %s..%s' % (time.strftime('%Y-%m-%d', time.gmtime(r['window'][0])), time.strftime('%Y-%m-%d', time.gmtime(r['window'][1])))
            rows.append([r['host'], r['tf'], r['setting'].replace('fgfOn=True, ', ''), '; '.join('%s (%s)' % (o['why'], o['cell']) for o in r['origins']), wn,
                         mo.get('trades', ('ERROR: ' + mo['error'][:90]) if 'error' in mo else '-'), '%s / %s' % (fmt(mo.get('h1r_pct')), fmt(mo.get('h2r_pct'))), fmt(mo.get('net_pct')),
                         '%s / %s' % (fmt(ms.get('h1r_pct')), fmt(ms.get('h2r_pct'))), '%s / %s' % (fmt(to.get('h1r_pct')), fmt(to.get('h2r_pct'))),
                         '%s / %s' % (fmt(ts.get('h1r_pct')), fmt(ts.get('h2r_pct'))), '%s / %s (%s tr)' % (fmt(off.get('h1r_pct')), fmt(off.get('h2r_pct')), off.get('trades', '-')),
                         ('yes' if r.get('oot', {}).get('consistent') else 'no') if 'oot' in r else '-'])
        L.append(md_table(['host', 'TF', 'setting', 'origin', 'window', 'trades', 'mag/ours h1 / h2', 'mag/ours net', 'mag/stress h1 / h2', 'tv/ours h1 / h2', 'tv/stress h1 / h2', 'off mag/ours h1 / h2', 'consistent OOT'], rows))
        L.append('')
        n_cons = sum(1 for r in B['runs'] if r.get('oot', {}).get('consistent'))
        n_pos = sum(1 for r in B['runs'] if r.get('oot', {}).get('both_halves_positive'))
        n_err = sum(1 for r in B['runs'] if r.get('errors'))
        n_sh = sum(1 for r in B['runs'] if r['window_note'] != 'spec window')
        n_st = sum(1 for r in B['runs'] if r.get('oot', {}).get('stress_both_positive'))
        n_tv = sum(1 for r in B['runs'] if r.get('oot', {}).get('tv_both_positive'))
        n_el = sum(1 for r in B['runs'] if r.get('oot', {}).get('eligible'))
        L.append('BTCB summary: %d distinct settings re-run (%d on a warm-up-shifted window, %d with errors); with 30+ trades in each BTCB half: %d; positive in both '
                 'BTCB halves (mag/ours): %d; also under stressed costs: %d; on the tv path: %d; consistent out of time (both halves positive, both above the off control, '
                 '30+ trades each): %d.' % (len(B['runs']), n_sh, n_err, n_el, n_pos, n_st, n_tv, n_cons))
        if B.get('shifted'):
            L.append('')
            errs = {}
            for x in B['shifted']:
                errs.setdefault(x['host'], set()).add(x['spec_window_error'].split('(')[0] + ': ' + x['spec_window_error'].split("'")[1][:90] if "'" in x['spec_window_error'] else x['spec_window_error'][:100])
            L.append('Warm-up-shifted runs (%d): ' % len(B['shifted']) + '; '.join('%s %s on the spec window raised %s' % (
                h, 'x'.join(str(sum(1 for x in B['shifted'] if x['host'] == h))), ' / '.join(sorted(e))) for h, e in errs.items()) + '. Windows: ' + '; '.join(
                '%s %s..%s' % (h, time.strftime('%Y-%m-%d', time.gmtime(BTCB_SHIFT[h])), time.strftime('%Y-%m-%d', time.gmtime(BTCB_WINDOW[1]))) for h in BTCB_SHIFT) + '.')
        L.append('')
        L.append('Pre-window history in the data (days before the window start): ' + ', '.join('%s %.0f' % (k, v) for k, v in (B.get('pre_window_days') or {}).items()) + '.')
        if B.get('cli_checks'):
            L.append('CLI cross-check (default filter setting, BTCB 60, mag/ours, `calib_fgft_<host>.py --one` vs calib_fgft.one in-process): ' + '; '.join('%s: %s' % (c['host'], c.get('verdict', '')[:90]) for c in B['cli_checks']) + '.')
        if B.get('registrations'):
            L.append('In-process registrations for BTCB: ' + '; '.join(B['registrations']))
    else:
        L.append('BTCB not run: ' + ('; '.join(B['skipped']) if B['skipped'] else 'disabled'))
    L.append('')
    # 7. caveats
    L.append('## 7. Caveats')
    L.append('')
    for c in S['caveats']:
        L.append('- ' + c)
    L.append('')
    with open(os.path.join(OUT, 'fgft_tables.md'), 'w') as f:
        f.write('\n'.join(L))


if __name__ == '__main__':
    sys.exit(main())
