"""Tests of fgft/calib_fgft.py (FGFT_SPEC.md section 4, tests 1-7, plus the regression tests of the review fixes:
1c Tick == Candle close on history, 3b strict JSON of --one with inf, 6c permissions cache and the bar-file signature,
8 the driver run_stage_a.sh on a mirror with a fake runner), on XAU 240 (fast); the timing test on BTC 15 and XAU 240
samples. Run:
  python3 -I /tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt/fgft/calib_fgft_tests.py -v
Every host's full XAU 240 cell is computed once (2 workers, not written) and shared by the tests. Test 7
writes fgft/out/stage_a_estimate.json (labelled estimate). Nothing under $W/out is written."""
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time
import unittest

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
for _p in (W, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import calib_fgft as R  # noqa: E402
import fgf  # noqa: E402

PAIR, TF = 'XAU', '240'
HOSTS = R.HOSTS
SEED = 20261217
TOL = 1e-9
HOURS_LIMIT = 4.0
_CELLS = {}


def cell(host):
    """(DataFrame, info) of the host's full XAU 240 cell, 2 workers, computed once per test process."""
    if host not in _CELLS:
        t0 = time.time()
        df, info = R.run_cell(host, PAIR, TF, workers=2, write=False, verbose=False)
        info['seconds_here'] = time.time() - t0
        _CELLS[host] = (df, info)
        print('  [cell %s %s %s: %d rows in %.1fs]' % (host, PAIR, TF, len(df), info['seconds_here']), file=sys.stderr, flush=True)
    return _CELLS[host]


def isna(v):
    return v is None or (isinstance(v, (float, np.floating)) and math.isnan(v))


def same(a, b, tol=TOL):
    if isna(a) and isna(b):
        return True
    if isna(a) or isna(b):
        return False
    if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
        return bool(a) == bool(b)
    try:
        fa, fb = float(a), float(b)
    except (TypeError, ValueError):
        return a == b
    if fa == fb:
        return True                 # inf == inf too (abs(inf - inf) is nan)
    return abs(fa - fb) <= tol


def jsonish(v):
    """What the strict JSON of --one carries for a value: None for NaN and +-inf (review finding 3)."""
    v = native(v)
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def find_rows(df, p):
    m = np.ones(len(df), dtype=bool)
    for k, v in p.items():
        col = df['p_' + k]
        if isna(v):
            m &= col.isna().to_numpy()
        else:
            m &= np.array([(not isna(x)) and x == v for x in col.to_numpy(dtype=object)])
    return df[m]


def find_row(df, p):
    rows = find_rows(df, p)
    if len(rows) != 1:
        raise AssertionError('%d rows for %r' % (len(rows), p))
    return rows.iloc[0]


def summary_cols(df):
    cols = list(df.columns)
    return cols[cols.index('floor_ok') + 1:]


def value_cols(df):
    return [c for c in df.columns if not c.startswith('p_')]


def setting(host, **kw):
    p = dict(R.default_setting(host))
    p.update(kw)
    if p['fgfLast'] == R.UNTIL:
        p['lastLen'] = None
    return p


def native(v):
    if isna(v):
        return None
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    return v


def row_p(row):
    return {k: native(row['p_' + k]) for k in R.DIM_NAMES}


class T1Grid(unittest.TestCase):
    def test_1_grid_is_the_full_product(self):
        n_last = 1 + len(R.MINUTES_LENS) + len(R.CANDLES_LENS)
        self.assertEqual(R.N_FILTER, len(R.FILTER_TFS) * len(R.ZONE_MODES) * n_last * len(R.CHECKS))
        if not R.THIN:
            self.assertEqual(R.N_FILTER, 294)
        for host in HOSTS:
            G = R.grid(host)
            n_x = 2 * (2 if R.HAS_BLK.get(host, False) else 1)
            self.assertEqual(len(G), 2 + R.N_FILTER * n_x, host)
            self.assertEqual(len(G), R.n_settings(host), host)
            keys = [R.key(p) for p in G]
            self.assertEqual(len(set(keys)), len(keys), host)
            # control rows first, every filter dim None
            self.assertFalse(G[0]['fgfOn'])
            self.assertFalse(G[1]['fgfOn'])
            for p in G[:2]:
                self.assertTrue(all(p[k] is None for k in R.FILTER_DIMS) and p['blkClose'] is None)
            self.assertTrue(all(p['fgfOn'] for p in G[2:]))
            # the full product of the filter dims
            seen = set()
            for p in G[2:]:
                seen.add((p['fgfTf'], p['zoneMode'], p['fgfLast'], p['lastLen'], p['fgfCheck'], p['inv'], p['blkClose']))
            want = set()
            for t in R.FILTER_TFS:
                for z in R.ZONE_MODES:
                    for (l, n) in [(R.UNTIL, None)] + [(R.MINUTES, m) for m in R.MINUTES_LENS] + [(R.CANDLES, c) for c in R.CANDLES_LENS]:
                        for c in R.CHECKS:
                            for i in R.INVS:
                                for b in (R.BLKS if R.HAS_BLK.get(host, False) else (None,)):
                                    want.add((t, z, l, n, c, i, b))
            self.assertEqual(seen, want, host)
            # DIMS: names, values, kinds, defaults, unused_when
            D = R.build_dims(host)
            self.assertEqual([d['name'] for d in D], list(R.DIM_NAMES))
            vals = {d['name']: d['values'] for d in D}
            for d in D:
                self.assertIn(d['kind'], ('ordinal', 'categorical'))
                self.assertIn('default', d)
                if d['name'] != 'fgfOn' and d['name'] != 'inv':
                    self.assertIn('unused_when', d)
            for p in G:
                for k in R.DIM_NAMES:
                    if p[k] is None:
                        continue
                    self.assertIn(p[k], vals[k], (host, k, p[k]))
                # unused exactly when unused_when says
                self.assertEqual(p['lastLen'] is None, p['fgfLast'] in (None, R.UNTIL))
                for k in R.FILTER_DIMS:
                    if k != 'lastLen':
                        self.assertEqual(p[k] is None, not p['fgfOn'], (host, k))
                self.assertEqual(p['blkClose'] is None, (not p['fgfOn']) or not R.HAS_BLK.get(host, False))
                # normalize is the identity on grid rows, with or without p_ keys, NaN as None
                self.assertEqual(R.normalize(host, p), p)
                raw = {'p_' + k: (float('nan') if v is None else v) for k, v in p.items()}
                self.assertEqual(R.normalize(host, raw), p)
                self.assertTrue(R.in_grid(host, p))
                self.assertEqual(R.row_of(host, p), G.index(p))
            # the default setting is a grid row; the DIMS defaults are the default setting
            d0 = R.default_setting(host)
            self.assertTrue(R.in_grid(host, d0))
            self.assertEqual({d['name']: d['default'] for d in D}, d0)
            # off-grid values are refused unless off_grid
            bad = dict(d0, fgfTf='45')
            with self.assertRaises(ValueError):
                R.normalize(host, bad)
            self.assertEqual(R.normalize(host, bad, off_grid=True)['fgfTf'], '45')
            with self.assertRaises(ValueError):
                R.normalize(host, dict(d0, fgfLast=R.MINUTES, lastLen=3))
            with self.assertRaises(ValueError):
                R.normalize(host, dict(d0, nonsense=1))
            with self.assertRaises(ValueError):
                R.normalize(host, {'fgfOn': True, 'inv': False})
            # the DIMS file written equals build_dims
            with tempfile.TemporaryDirectory() as td:
                path = R.write_dims(host, td)
                with open(path) as f:
                    self.assertEqual(json.load(f), json.loads(json.dumps(D)))
            # the thinning is recorded
            for (dn, v) in R.THIN:
                d = next(d for d in D if d['name'] == dn)
                self.assertIn(v, d.get('thinned', []))
                self.assertNotIn(v, d['values'])

    def test_1c_tick_equals_candle_close_on_history_and_candle_open_differs(self):
        """Review finding 1: fgf.py runs the same code path for "Tick" and "Candle close" on closed history bars
        (clock t_close, value close), so Stage A cannot tell them apart and every Candle close row duplicates its
        Tick row; "Candle open" (clock t_open, value open) IS modelled on history and gives other permissions.
        If fgf.py changes, this test tells and the DIMS doc / notes.md must be revised."""
        import run_tf
        start, end = run_tf.WINDOWS[PAIR]
        rng = random.Random(SEED + 1)
        ticks = [s for s in R.FSETTINGS if s['fgfCheck'] == 'Tick']
        n_open_diff = 0
        for s in rng.sample(ticks, 4):
            fp_t = R.filter_params(s)
            fp_c = R.filter_params(dict(s, fgfCheck='Candle close'))
            fp_o = dict(fp_t, fgfCheck='Candle open')
            a = R.cached_permissions(PAIR, TF, start, end, fp_t)
            b = R.cached_permissions(PAIR, TF, start, end, fp_c)
            fgf._FILTER.clear()
            o = R.real_permissions(PAIR, TF, start, end, fp_o)
            fgf._FILTER.clear()
            for c in R.PERM_FRAME_COLS:
                self.assertTrue(np.array_equal(a[c].to_numpy(), b[c].to_numpy(), equal_nan=(c == 'level')), (s, c))
            if not np.array_equal(a['buyOk'].to_numpy(), o['buyOk'].to_numpy()):
                n_open_diff += 1
        self.assertGreater(n_open_diff, 0, 'Candle open gave the Tick permissions on every sampled setting')
        self.assertIn('CANNOT tell them apart', R.DIM_DOC['fgfCheck'])
        # every host: the Candle close rows are byte-identical copies of their Tick rows (FSETTINGS order: Candle
        # close follows Tick; the rows of filter setting i start at 2 + i * n_x)
        for host in HOSTS:
            df, _ = cell(host)
            n_x = len(R.exits_for(host, R.SIGNALS[1]))
            it = (2 + np.arange(0, R.N_FILTER, 2)[:, None] * n_x + np.arange(n_x)[None, :]).ravel()
            ic = it + n_x
            t, c = df.iloc[it], df.iloc[ic]
            self.assertTrue((t['p_fgfCheck'] == 'Tick').all() and (c['p_fgfCheck'] == 'Candle close').all(), host)
            for k in R.DIM_NAMES:
                if k == 'fgfCheck':
                    continue
                x, y = t['p_' + k].to_numpy(dtype=object), c['p_' + k].to_numpy(dtype=object)
                self.assertTrue(all((isna(u) and isna(v)) or u == v for u, v in zip(x, y)), (host, k))
            diff = []
            for col in value_cols(df):
                x, y = t[col].to_numpy(), c[col].to_numpy()
                ok = np.array_equal(x, y, equal_nan=True) if x.dtype.kind == 'f' else np.array_equal(x, y)
                if not ok:
                    diff.append(col)
            self.assertEqual(diff, [], (host, 'Candle close rows differ from their Tick rows'))

    def test_1b_filter_params(self):
        fp = R.filter_params({'fgfTf': '15', 'zoneMode': 'follow', 'fgfLast': R.MINUTES, 'lastLen': 240, 'fgfCheck': 'Candle close'})
        self.assertEqual((fp['fgfParentTf'], fp['fgfZTf1'], fp['fgfZTf2'], fp['fgfZTf3']), ('15', '15', '30', '60'))
        self.assertTrue(fp['fgfUseZones'])
        self.assertEqual((fp['fgfMinutes'], fp['fgfBars'], fp['fgfCheck']), (240, 1, 'Candle close'))
        fp = R.filter_params({'fgfTf': 'D', 'zoneMode': 'follow', 'fgfLast': R.CANDLES, 'lastLen': 3, 'fgfCheck': 'Tick'})
        self.assertEqual((fp['fgfParentTf'], fp['fgfZTf1'], fp['fgfZTf2'], fp['fgfZTf3']), ('D', 'D', 'W', 'M'))
        self.assertEqual((fp['fgfMinutes'], fp['fgfBars']), (60, 3))
        fp = R.filter_params({'fgfTf': '240', 'zoneMode': 'off', 'fgfLast': R.UNTIL, 'lastLen': None, 'fgfCheck': 'Tick'})
        self.assertFalse(fp['fgfUseZones'])
        self.assertEqual(fp['fgfParentTf'], fgf.DEFAULTS['fgfParentTf'])
        fp = R.filter_params(None)
        self.assertFalse(fp['fgfOn'])
        # every filter setting resolves through fgf._params (validity of the inputs)
        for s in R.FSETTINGS:
            fgf._params(R.filter_params(s))


class T2Defaults(unittest.TestCase):
    def _compare(self, host, ours, saved, label):
        common = [c for c in saved if c in ours.index and not c.startswith('p_')]
        self.assertGreaterEqual(len(common), 20, (host, label, common))
        diffs = {c: (native(ours[c]), saved[c]) for c in common if not same(ours[c], saved[c])}
        self.assertEqual(diffs, {}, (host, label))
        return len(common)

    def test_2_default_rows_equal_the_hosts_calibration_defaults(self):
        import importlib
        for host in HOSTS:
            df, _ = cell(host)
            if host == 'xpw':
                with open(os.path.join(W, 'out', 'inv_xpw_XAU_240.json')) as f:
                    J = json.load(f)['runs']
                cases = [(setting(host), J['normal']['on']['mag']['ours'], 'normal on'),
                         (setting(host, inv=True), J['inverted']['on']['mag']['ours'], 'inverted on'),
                         ({'fgfOn': False, 'inv': False}, J['normal']['off']['mag']['ours'], 'normal off'),
                         ({'fgfOn': False, 'inv': True}, J['inverted']['off']['mag']['ours'], 'inverted off')]
                for p, saved, label in cases:
                    row = find_row(df, R.normalize(host, p))
                    n = self._compare(host, row, saved, label)
                self.assertGreaterEqual(n, 28)
                continue
            C = importlib.import_module('calib_' + host)
            S = pd.read_parquet(os.path.join(W, 'out', 'calib_%s_%s_%s.parquet' % (host, PAIR, TF)))
            with open(os.path.join(W, 'out', 'calib_%s_dims.json' % host)) as f:
                names = [d['name'] for d in json.load(f)]
            dp = dict(C.default_p(PAIR, TF)) if host == 'amvi' else dict(getattr(C, 'DEFAULT_P', None) or C.DEFAULT)
            for fgfOn, inv in ((True, False), (True, True), (False, False), (False, True)):
                if not fgfOn and 'fgfOn' not in names:
                    continue             # fgds / amvi: the filter is the signal source; the control rows have no twin
                want = dict(dp, inv=inv)
                if 'fgfOn' in names:
                    want['fgfOn'] = fgfOn
                if 'blkClose' in names:
                    want['blkClose'] = True if fgfOn else None
                if host == 'danny' and not fgfOn:
                    want['signalDirection'] = None
                if host == 'trsi' and not fgfOn:
                    want = dict(C.default_p(source='orig'), inv=inv)
                want = {k: want[k] for k in names if k in want}
                saved_rows = find_rows(S, want)
                self.assertEqual(len(saved_rows), 1, (host, want))
                saved = saved_rows.iloc[0]
                p = setting(host, inv=inv) if fgfOn else {'fgfOn': False, 'inv': inv}
                row = find_row(df, R.normalize(host, p))
                saved_d = {c: native(saved[c]) for c in S.columns if not c.startswith('p_')}
                self._compare(host, row, saved_d, 'fgfOn %s inv %s' % (fgfOn, inv))

    def test_2b_default_row_has_the_file_default_filter_inputs(self):
        for host in HOSTS:
            df, _ = cell(host)
            row = find_row(df, R.default_setting(host))
            self.assertEqual((row['fgfParentTf'], row['fgfZTf1'], row['fgfZTf2'], row['fgfZTf3']), ('60', '60', '120', '240'))
            self.assertTrue(bool(row['fgfUseZones']))
            self.assertEqual((int(row['fgfMinutes']), int(row['fgfBars'])), (60, 1))


class T3One(unittest.TestCase):
    def test_3_twenty_random_rows_through_one_equal_the_sweep_rows(self):
        rng = random.Random(SEED)
        picks = []
        for host in HOSTS:
            df, _ = cell(host)
            picks += [(host, i) for i in rng.sample(range(len(df)), 2)]
        self.assertEqual(len(picks), 20)
        for host, i in picks:
            df, _ = cell(host)
            row = df.iloc[i]
            p = row_p(row)
            cmd = [sys.executable, '-I', os.path.join(W, 'calib_fgft_%s.py' % host), '--one', PAIR, TF, json.dumps(p),
                   '--path', R.PATH, '--cost', R.COST]
            r = subprocess.run(cmd, capture_output=True, text=True, cwd=W)
            self.assertEqual(r.returncode, 0, (host, i, r.stderr[-2000:]))
            txt = r.stdout
            out = json.loads(txt[txt.index('{'):])
            self.assertEqual(out['setting']['row'], i, (host, p))
            self.assertEqual(out['setting']['p'], p)
            diffs = {c: (native(row[c]), out.get(c)) for c in value_cols(df) if not same(jsonish(row[c]), out.get(c))}
            self.assertEqual(diffs, {}, (host, i, p))
            missing = [c for c in value_cols(df) if c not in out]
            self.assertEqual(missing, [], host)

    def test_3b_one_output_is_strict_json_with_inf_as_null(self):
        """Review finding 3: pf is inf on a row without a losing trade; the --one JSON must carry null, not the
        non-standard Infinity constant (and no NaN), and nothing before the JSON on stdout."""
        self.assertEqual(R._nan_to_none({'a': float('inf'), 'b': [float('-inf'), float('nan'), 1.5, 'x', True]}),
                         {'a': None, 'b': [None, None, 1.5, 'x', True]})
        df, _ = cell('hrd')
        inf_rows = df[np.isinf(df['pf'].to_numpy(dtype=float))]
        self.assertGreater(len(inf_rows), 0, 'no hrd XAU 240 row with pf inf')
        i = int(inf_rows.index[0])
        row = df.iloc[i]
        p = row_p(row)
        r = subprocess.run([sys.executable, '-I', os.path.join(W, 'calib_fgft_hrd.py'), '--one', PAIR, TF, json.dumps(p)],
                           capture_output=True, text=True, cwd=W)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

        def bad(c):
            raise ValueError('non-strict JSON constant %s in the --one output' % c)
        out = json.loads(r.stdout, parse_constant=bad)
        self.assertIsNone(out['pf'])
        self.assertTrue(math.isinf(float(row['pf'])))
        self.assertEqual(out['setting']['row'], i)
        for c in ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades'):
            self.assertTrue(same(jsonish(row[c]), out[c]), (c, row[c], out[c]))


class T4Workers(unittest.TestCase):
    def test_4_one_worker_equals_two_workers(self):
        rng = random.Random(SEED + 4)
        for host in ('hrd', 'fgds', 'xpw', 'amvi', 'trsi'):
            df2, _ = cell(host)
            sig_idx = sorted(rng.sample(range(1, len(R.SIGNALS)), 10))
            df1, _ = R.run_cell(host, PAIR, TF, workers=1, sig_idx=sig_idx, write=False, verbose=False)
            self.assertEqual(len(df1), sum(len(R.exits_for(host, R.SIGNALS[i])) for i in [0] + sig_idx))
            self.assertEqual(list(df1.columns), list(df2.columns), host)
            for _, r1 in df1.iterrows():
                r2 = find_row(df2, row_p(r1))
                for c in value_cols(df2):
                    a, b = r1[c], r2[c]
                    self.assertTrue((isna(a) and isna(b)) or a == b, (host, c, a, b))
            # and the 2-worker result is reproducible
            df2b, _ = R.run_cell(host, PAIR, TF, workers=2, sig_idx=sig_idx[:4], write=False, verbose=False)
            for _, r1 in df2b.iterrows():
                r2 = find_row(df2, row_p(r1))
                for c in value_cols(df2):
                    a, b = r1[c], r2[c]
                    self.assertTrue((isna(a) and isna(b)) or a == b, (host, c, a, b))


class T5Mutation(unittest.TestCase):
    def test_5_filter_timeframe_changes_permissions_and_results_on_every_host(self):
        for host in HOSTS:
            df, _ = cell(host)
            base = find_row(df, setting(host))
            cols = summary_cols(df)
            changed_any = False
            for t in ('15', 'D'):
                row = find_row(df, setting(host, fgfTf=t))
                self.assertFalse(same(base['perm_buy_share'], row['perm_buy_share']), (host, t, 'buy share'))
                if not isna(base['perm_sell_share']):
                    self.assertFalse(same(base['perm_sell_share'], row['perm_sell_share']), (host, t, 'sell share'))
                changed = [c for c in cols if not same(base[c], row[c])]
                if changed:
                    changed_any = True
                elif host == 'apex':
                    # apex has 5 raw long / 6 raw short signals in the whole XAU 240 window: fgfTf 15 lets the same
                    # 2 of them through as 60 (D: 5 trades, 5: 4 trades, 120 / 240: none); prove the mutation on XAU 60
                    a = R.one(host, 'XAU', '60', setting(host))
                    b = R.one(host, 'XAU', '60', setting(host, fgfTf=t))
                    self.assertFalse(same(a['perm_buy_share'], b['perm_buy_share']), (host, t, 'XAU 60 buy share'))
                    changed2 = [c for c in cols if c in a and not same(a[c], b[c])]
                    self.assertTrue(changed2, (host, t, 'no summary field changed on XAU 240 nor on XAU 60'))
                else:
                    self.fail((host, t, 'no summary field changed'))
                # the resolved inputs follow the dims
                self.assertEqual(row['fgfParentTf'], '60')
            self.assertTrue(changed_any, host)
            r15 = find_row(df, setting(host, fgfTf='15'))
            rD = find_row(df, setting(host, fgfTf='D'))
            self.assertFalse(same(r15['perm_buy_share'], rD['perm_buy_share']), host)
            # zoneMode off and follow differ from default too (at fgfTf 15)
            r_off = find_row(df, setting(host, fgfTf='15', zoneMode='off'))
            r_fol = find_row(df, setting(host, fgfTf='15', zoneMode='follow'))
            self.assertFalse(r_off['fgfUseZones'])
            self.assertEqual(r_fol['fgfZTf3'], '60')
            self.assertFalse(same(r15['perm_buy_share'], r_off['perm_buy_share']) and same(r15['perm_buy_share'], r_fol['perm_buy_share']), host)
            # the control rows differ from the default row
            ctrl = find_row(df, {'fgfOn': False, 'inv': False})
            self.assertTrue([c for c in cols if not same(base[c], ctrl[c])], host)
            # the inverted row differs from the normal row
            inv = find_row(df, setting(host, inv=True))
            self.assertTrue([c for c in cols if not same(base[c], inv[c])], host)
            # the filter settings give many distinct results (not one result repeated)
            fon = df[(df['p_fgfOn'] == True) & (df['p_inv'] == False)]  # noqa: E712
            n_distinct = fon[cols].round(9).drop_duplicates().shape[0]
            self.assertGreaterEqual(n_distinct, 10, (host, n_distinct))


class T6Duration(unittest.TestCase):
    def _permitted(self, row):
        b = 0.0 if isna(row['perm_buy_share']) else float(row['perm_buy_share'])
        s = 0.0 if isna(row['perm_sell_share']) else float(row['perm_sell_share'])
        return b + s

    def test_6_minutes_60_permits_fewer_bars_than_until_next_signal(self):
        for host in HOSTS:
            df, _ = cell(host)
            until = find_row(df, setting(host))
            m60 = find_row(df, setting(host, fgfLast=R.MINUTES, lastLen=60))
            self.assertLess(self._permitted(m60), self._permitted(until), host)
            c1 = find_row(df, setting(host, fgfLast=R.CANDLES, lastLen=1))
            self.assertLess(self._permitted(c1), self._permitted(until), host)
            self.assertEqual(int(m60['fgfMinutes']), 60)
            self.assertEqual(int(c1['fgfBars']), 1)
        # and in the filter's own frames (the cache), host independent
        import run_tf
        start, end = run_tf.WINDOWS[PAIR]
        f_until = R.cached_permissions(PAIR, TF, start, end, R.filter_params(setting('hrd')))
        f_m60 = R.cached_permissions(PAIR, TF, start, end, R.filter_params(setting('hrd', fgfLast=R.MINUTES, lastLen=60)))
        n_until = int((f_until['buyOk'] | f_until['sellOk']).sum())
        n_m60 = int((f_m60['buyOk'] | f_m60['sellOk']).sum())
        self.assertLess(n_m60, n_until)
        self.assertGreater(n_m60, 0)


class T6bPermCache(unittest.TestCase):
    def test_6b_cached_permissions_equal_the_real_ones(self):
        import run_tf
        start, end = run_tf.WINDOWS[PAIR]
        rng = random.Random(SEED + 6)
        for s in rng.sample(R.FSETTINGS, 3):
            fp = R.filter_params(s)
            a = R.cached_permissions(PAIR, TF, start, end, fp)
            h0 = R.PERM_STATS['hits']
            b = R.cached_permissions(PAIR, TF, start, end, fp)
            self.assertEqual(R.PERM_STATS['hits'], h0 + 1)
            fgf._FILTER.clear()
            real = R.real_permissions(PAIR, TF, start, end, fp)
            self.assertEqual(list(a.columns), list(R.PERM_FRAME_COLS))
            self.assertTrue(a.index.equals(real.index))
            for c in R.PERM_FRAME_COLS:
                x, y = a[c].to_numpy(), real[c].to_numpy()
                if c == 'level':
                    self.assertTrue(np.array_equal(x, y, equal_nan=True), c)
                else:
                    self.assertTrue(np.array_equal(x, y), c)
            pd.testing.assert_frame_equal(a, b)
            meta = R.perm_meta(PAIR, TF, start, end, fp)
            self.assertEqual(meta['fgf_sha256'], R.FGF_SHA)
            self.assertEqual(meta['rows'], len(real))
        # the no-cache path gives the same frame
        fp = R.filter_params(R.FSETTINGS[0])
        old = R.PERM_CACHE_ENABLED
        R.PERM_CACHE_ENABLED = False
        try:
            c = R.cached_permissions(PAIR, TF, start, end, fp)
        finally:
            R.PERM_CACHE_ENABLED = old
        pd.testing.assert_frame_equal(c, R.cached_permissions(PAIR, TF, start, end, fp))
        # fgf.fgf_permissions is the cached function in this process
        self.assertIs(fgf.fgf_permissions, R.cached_permissions)


class T6cPermCacheData(unittest.TestCase):
    def test_6c_perm_cache_rejects_a_frame_of_other_bar_files(self):
        """Review finding 5: the cache metadata carries the size / mtime signature of the pair's bar files; a frame
        written from other data (a rebuilt pair) is recomputed and rewritten, not served."""
        import run_tf
        import pyarrow.parquet as pq
        start, end = run_tf.WINDOWS[PAIR]
        fp = R.filter_params(R.FSETTINGS[5])
        a = R.cached_permissions(PAIR, TF, start, end, fp)
        meta = R.perm_meta(PAIR, TF, start, end, fp)
        sig = R.data_sig(PAIR)
        self.assertEqual(meta['data_sig'], sig)
        f = os.path.join(fgf.DATA, '%s_%s.parquet' % (PAIR, TF))
        self.assertIn(['%s_%s.parquet' % (PAIR, TF), os.path.getsize(f), os.stat(f).st_mtime_ns], sig)
        self.assertTrue(all(len(x) == 3 and x[0].startswith(PAIR + '_') for x in sig))
        self.assertGreaterEqual(len(sig), 8)
        path = R.perm_path(R.perm_key(PAIR, TF, start, end, fp))
        t = pq.read_table(path)
        md = dict(t.schema.metadata)
        fake = dict(meta, data_sig=[['%s_%s.parquet' % (PAIR, TF), 1, 1]])
        md[b'fgft_perm'] = json.dumps(fake).encode()
        pq.write_table(t.replace_schema_metadata(md), path)
        self.assertEqual(R.perm_meta(PAIR, TF, start, end, fp)['data_sig'], fake['data_sig'])
        m0, h0 = R.PERM_STATS['misses'], R.PERM_STATS['hits']
        fgf._FILTER.clear()
        b = R.cached_permissions(PAIR, TF, start, end, fp)
        self.assertEqual((R.PERM_STATS['misses'], R.PERM_STATS['hits']), (m0 + 1, h0), 'the stale frame was served')
        self.assertEqual(R.perm_meta(PAIR, TF, start, end, fp)['data_sig'], sig, 'the frame was not rewritten')
        pd.testing.assert_frame_equal(a, b)
        c = R.cached_permissions(PAIR, TF, start, end, fp)
        self.assertEqual(R.PERM_STATS['hits'], h0 + 1)
        pd.testing.assert_frame_equal(a, c)
        # the output file metadata names the data files too
        meta_out = R.file_meta(R.get_host('hrd'), PAIR, TF, 0)
        self.assertEqual(meta_out['data_files'], sig)


FAKE_RUNNER = """import os, sys
host, pair, tf = sys.argv[1], sys.argv[2], sys.argv[3]
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
print('fake runner', host, pair, tf, sys.argv[4:])
for spec in os.environ.get('FAKE_FAIL', '').split():
    h, p, t, rc = spec.split(':')
    if (h, p, t) == (host, pair, tf):
        print('fake failure, exit', rc)
        sys.exit(int(rc))
os.makedirs(os.path.join(W, 'out'), exist_ok=True)
with open(os.path.join(W, 'out', 'calib_fgft_%s_%s_%s.parquet' % (host, pair, tf)), 'w') as f:
    f.write('fake')
"""


class T8Driver(unittest.TestCase):
    def test_8_run_stage_a_continues_after_a_failed_cell_and_resumes(self):
        """Review finding 6: the driver logs FAIL and goes on with the next cell, exits 1 at the end, skips the done
        cells on a re-run (a zero-byte output is not done) and FGFT_ONLY limits it to one cell. On a mirror work dir
        (FGFT_W) with a fake runner."""
        script = os.path.join(HERE, 'run_stage_a.sh')
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, 'fgft'))
            with open(os.path.join(td, 'fgft', 'calib_fgft.py'), 'w') as f:
                f.write(FAKE_RUNNER)
            env = dict(os.environ, FGFT_W=td, FAKE_FAIL='hrd:BTC:60:1 hrd:XAU:15:0')
            env.pop('FGFT_ONLY', None)
            r = subprocess.run(['bash', script, 'hrd', 'xpw23'], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            with open(os.path.join(td, 'fgft', 'progress.txt')) as f:
                prog = f.read().splitlines()
            kinds = [l.split()[0] for l in prog]
            self.assertEqual((kinds.count('RUN'), kinds.count('DONE'), kinds.count('FAIL'), kinds.count('SKIP')), (12, 10, 2, 0), prog)
            fails = [l for l in prog if l.startswith('FAIL')]
            self.assertTrue(fails[0].startswith('FAIL hrd BTC 60 rc=1 after '), fails[0])
            self.assertTrue(fails[1].startswith('FAIL hrd XAU 15 rc=0 after '), fails[1])
            self.assertTrue(any(l.startswith('DONE') for l in prog[prog.index(fails[0]) + 1:]), 'nothing ran after the failure')
            self.assertTrue(prog[-1].startswith('ALL DONE') and ' 2 FAILED cell(s): hrd/BTC/60 hrd/XAU/15 ' in prog[-1], prog[-1])
            outs = sorted(os.listdir(os.path.join(td, 'out')))
            self.assertEqual(len(outs), 10)
            self.assertNotIn('calib_fgft_hrd_BTC_60.parquet', outs)
            self.assertNotIn('calib_fgft_hrd_XAU_15.parquet', outs)
            for cell_ in ('hrd_BTC_60', 'hrd_XAU_15', 'xpw23_XAU_240'):
                self.assertTrue(os.path.exists(os.path.join(td, 'fgft', 'logs', cell_ + '.log')), cell_)
            # second pass, the failing cells now succeed: 10 SKIP, 2 DONE, exit 0
            env2 = dict(env, FAKE_FAIL='')
            r = subprocess.run(['bash', script, 'hrd', 'xpw23'], capture_output=True, text=True, env=env2)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            k2 = [l.split()[0] for l in r.stdout.splitlines()]
            self.assertEqual((k2.count('SKIP'), k2.count('RUN'), k2.count('DONE'), k2.count('FAIL')), (10, 2, 2, 0), r.stdout)
            self.assertEqual(len(os.listdir(os.path.join(td, 'out'))), 12)
            # FGFT_ONLY: one cell, re-run when its output is missing or empty
            os.remove(os.path.join(td, 'out', 'calib_fgft_xpw23_XAU_240.parquet'))
            r = subprocess.run(['bash', script], capture_output=True, text=True, env=dict(env2, FGFT_ONLY='xpw23 XAU 240'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            k3 = [l.split()[0] for l in r.stdout.splitlines()]
            self.assertEqual((k3.count('RUN'), k3.count('DONE'), k3.count('SKIP')), (1, 1, 0), r.stdout)
            self.assertIn('DONE xpw23 XAU 240 ', r.stdout)
            open(os.path.join(td, 'out', 'calib_fgft_xpw23_XAU_240.parquet'), 'w').close()
            r = subprocess.run(['bash', script, 'hrd'], capture_output=True, text=True, env=dict(env2, FGFT_ONLY='xpw23 XAU 240'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('RUN xpw23 XAU 240 ', r.stdout)
            self.assertNotIn('hrd', r.stdout.replace('FGFT', ''))
            self.assertGreater(os.path.getsize(os.path.join(td, 'out', 'calib_fgft_xpw23_XAU_240.parquet')), 0)
            r = subprocess.run(['bash', script], capture_output=True, text=True, env=dict(env2, FGFT_ONLY='xpw23 XAU 240'))
            self.assertEqual(r.returncode, 0)
            self.assertIn('SKIP xpw23 XAU 240 ', r.stdout)
            # a malformed FGFT_ONLY is refused
            r = subprocess.run(['bash', script], capture_output=True, text=True, env=dict(env2, FGFT_ONLY='xpw23 XAU'))
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


def window_bars(pair, tf):
    import run_tf
    start, end = run_tf.WINDOWS[pair] if pair != 'BTCB' else R.BTCB_WINDOW
    tc = fgf._bars(pair, str(tf))['t_close']
    w0 = int(np.searchsorted(tc, start, side='left'))
    w1 = int(np.searchsorted(tc, end, side='right'))
    return w1 - w0


class T7Timing(unittest.TestCase):
    def test_7_stage_a_estimate_fits_in_four_hours_with_two_workers(self):
        import run_tf
        sample_cells = (('BTC', '15'), ('XAU', '240'))
        cells = [(p, t) for p in R.STAGE_A_PAIRS for t in R.STAGE_A_TFS]
        bars = {c: window_bars(*c) for c in cells}
        # python start + imports of a host (one process per cell in run_stage_a.sh)
        t0 = time.time()
        subprocess.run([sys.executable, '-I', os.path.join(W, 'calib_fgft_hrd.py'), '--estimate', PAIR, TF, '--sample', '1'],
                       capture_output=True, text=True, cwd=W, check=True)
        t_proc = time.time() - t0
        # the permissions: the time of computing one setting cold (the filter series dropped), per sample cell
        perm_cold = {}
        rng = random.Random(SEED + 7)
        for (p, t) in sample_cells:
            start, end = run_tf.WINDOWS[p]
            ts = []
            for s in rng.sample(R.FSETTINGS, 3):
                fgf._FILTER.clear()
                a = time.time()
                R.real_permissions(p, t, start, end, R.filter_params(s))
                ts.append(time.time() - a)
            fgf._FILTER.clear()
            perm_cold[(p, t)] = float(np.mean(ts))
        est = {}
        for host in HOSTS:
            est[host] = {}
            for (p, t) in sample_cells:
                e = R.estimate_cell(host, p, t, workers=2, sample=6, seed=SEED, verbose=False)
                est[host][(p, t)] = e
                print('  [estimate %s %s %s: %.3fs per filter setting (%d rows), warm-up %.1fs, perm cache %.1fs (%d computed)]'
                      % (host, p, t, e['per_setting'], e['rows_per_setting'], e['t_warm'], e['t_perm_cache'], e['perm_computed']),
                      file=sys.stderr, flush=True)

        def interp(c, y_lo, y_hi):
            """linear in chart bars between the two sample cells (clamped to the sampled range)"""
            b_lo, b_hi = bars[('XAU', '240')], bars[('BTC', '15')]
            b = min(max(bars[c], b_lo), b_hi)
            return y_lo + (y_hi - y_lo) * (b - b_lo) / (b_hi - b_lo)

        # calibration: the measured full XAU 240 cell of every host (2 workers, in this process, not written) against
        # the estimate of the same cell; the ratio (floor 1) scales that host's warm-up + run time in every cell. It
        # covers what the one-process sample cannot see (fork / pool / assembly overhead, the scaling of 2 workers),
        # measured on the smallest cell where those overheads weigh most (an upper-leaning correction)
        calib = {}
        for host in HOSTS:
            meas = cell(host)[1]['seconds_here']
            e = est[host][('XAU', '240')]['est_total']
            calib[host] = {'measured_xau240_s': meas, 'estimated_xau240_s': e, 'factor': max(1.0, meas / e)}
            print('  [calibration %s: XAU 240 measured %.1fs vs estimated %.1fs -> factor %.2f]'
                  % (host, meas, e, calib[host]['factor']), file=sys.stderr, flush=True)
        total = 0.0
        total_raw = 0.0
        upper = 0.0
        per_cell = {}
        for c in cells:
            perm_s = R.N_FILTER * interp(c, perm_cold[('XAU', '240')], perm_cold[('BTC', '15')])
            perm_u = R.N_FILTER * perm_cold[('BTC', '15') if c[0] == 'BTC' else ('XAU', '240')]
            if c[0] == 'XAU':
                perm_u = R.N_FILTER * max(perm_cold[('XAU', '240')], perm_cold[('BTC', '15')] * bars[c] / bars[('BTC', '15')])
            cell_s, cell_u = perm_s * 2, perm_u * 2        # fgds asks for its own (one bar earlier) window: twice
            cell_raw = perm_s * 2
            hosts_s, hosts_raw = {}, {}
            for host in HOSTS:
                lo, hi = est[host][('XAU', '240')], est[host][('BTC', '15')]
                run_s = R.N_FILTER * interp(c, lo['per_setting'], hi['per_setting']) / 2.0
                warm_s = interp(c, lo['t_warm'], hi['t_warm'])
                s_raw = t_proc + warm_s + run_s
                s = t_proc + calib[host]['factor'] * (warm_s + run_s)
                hosts_s[host] = s
                hosts_raw[host] = s_raw
                cell_s += s
                cell_raw += s_raw
                hi_pair = hi if c[0] == 'BTC' else lo
                if c[0] == 'XAU':
                    # upper bound: the BTC 15 per-setting time scaled by bars, if above the XAU 240 sample
                    u_run = R.N_FILTER * max(lo['per_setting'], hi['per_setting'] * bars[c] / bars[('BTC', '15')]) / 2.0
                    u_warm = max(lo['t_warm'], hi['t_warm'] * bars[c] / bars[('BTC', '15')])
                else:
                    u_run = R.N_FILTER * hi_pair['per_setting'] / 2.0
                    u_warm = hi_pair['t_warm']
                cell_u += t_proc + calib[host]['factor'] * (u_warm + u_run)
            per_cell['%s_%s' % c] = {'bars': bars[c], 'perm_cache_s': perm_s, 'hosts_s': hosts_s, 'hosts_raw_s': hosts_raw,
                                     'cell_s': cell_s, 'cell_raw_s': cell_raw, 'cell_upper_s': cell_u}
            total += cell_s
            total_raw += cell_raw
            upper += cell_u
        out = {'label': 'estimate', 'what': 'whole Stage A (10 hosts x 6 cells, permissions included) with 2 workers',
               'method': 'per host: 6 random filter settings timed in one process on BTC 15 and XAU 240 through the whole '
                         'per-setting path of the sweep (prepare, echo check, permission shares, rows, caches dropped, gc share), '
                         'the per-setting time and the warm-up interpolated linearly in chart bars for the other cells; '
                         'the run time of a cell = filter settings x per-setting time / 2 workers; the permissions cache: 3 cold '
                         'fgf calls timed per sample cell, x filter settings, x 2 windows (fgds), interpolated in bars; one '
                         'process start per host-cell. Calibration: every host\'s full XAU 240 cell measured with 2 workers in '
                         'this process divided by its estimate (floor 1) scales that host\'s warm-up + run time in every cell '
                         '(total_raw_s is the uncalibrated sum). The upper bound uses, for every cell of a pair, the per-setting '
                         'time of the 15-minute cell (BTC) or the BTC 15 time scaled by bars (XAU), whichever is larger, calibrated.',
               'thinned': [list(t) for t in R.THIN], 'filter_settings': R.N_FILTER,
               'rows_per_host_cell': {h: R.n_settings(h) for h in HOSTS},
               'stage_a_rows': sum(R.n_settings(h) * len(cells) for h in HOSTS),
               'bars': {'%s_%s' % c: bars[c] for c in cells}, 'process_start_s': t_proc,
               'perm_cold_s_per_setting': {'%s_%s' % c: perm_cold[c] for c in sample_cells},
               'samples': {h: {'%s_%s' % c: est[h][c] for c in sample_cells} for h in HOSTS},
               'calibration': calib, 'gc_every': R.GC_EVERY,
               'per_cell': per_cell, 'total_raw_s': total_raw, 'total_raw_hours': total_raw / 3600.0,
               'total_s': total, 'total_hours': total / 3600.0, 'upper_s': upper, 'upper_hours': upper / 3600.0,
               'limit_hours': HOURS_LIMIT, 'fits': total / 3600.0 < HOURS_LIMIT, 'load1_at_end': os.getloadavg()[0],
               'written': time.strftime('%Y-%m-%d %H:%M:%S')}
        os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
        with open(os.path.join(HERE, 'out', 'stage_a_estimate.json'), 'w') as f:
            json.dump(out, f, indent=1, default=R._json_default)
        print('  [Stage A estimate: %.2f h = %.0f s with 2 workers, calibrated (raw %.0f s; upper bound %.2f h); limit %.1f h; thinned %r]'
              % (out['total_hours'], total, total_raw, out['upper_hours'], HOURS_LIMIT, list(R.THIN)), file=sys.stderr, flush=True)
        self.assertLess(out['total_hours'], HOURS_LIMIT,
                        'Stage A estimate %.2f h > %.1f h: thin (fgfTf "5", then "Minutes 60", then zoneMode "default") in calib_fgft.THIN'
                        % (out['total_hours'], HOURS_LIMIT))


if __name__ == '__main__':
    unittest.main()
