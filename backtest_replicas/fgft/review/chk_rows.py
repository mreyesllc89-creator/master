"""review: row-level checks on the review sweep frames (defaults vs calibration rows, controls, mutation,
durations, Tick vs Candle close, zoneMode, duplicates, eligibility)."""
import importlib, json, math, os, sys
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
RV = os.path.join(W, 'fgft', 'review')
for p in (W, os.path.join(W, 'fgft')):
    if p not in sys.path:
        sys.path.insert(0, p)
import calib_fgft as R
PAIR, TF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
HOSTS = sys.argv[4:] or list(R.HOSTS)
TOL = 1e-9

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
        return fa == fb or abs(fa - fb) <= tol
    except (TypeError, ValueError):
        return a == b

def find(df, p):
    m = np.ones(len(df), dtype=bool)
    for k, v in p.items():
        col = df['p_' + k]
        if isna(v):
            m &= col.isna().to_numpy()
        else:
            m &= np.array([(not isna(x)) and x == v for x in col.to_numpy(dtype=object)])
    r = df[m]
    assert len(r) == 1, (p, len(r))
    return r.iloc[0]

def setting(host, **kw):
    p = dict(R.default_setting(host)); p.update(kw)
    if p['fgfLast'] == R.UNTIL:
        p['lastLen'] = None
    return p

def scols(df):
    c = list(df.columns); return c[c.index('floor_ok') + 1:]

def ndiff(a, b, cols):
    return [c for c in cols if not same(a[c], b[c])]

report = {}
for host in HOSTS:
    f = os.path.join(OUT, 'calib_fgft_%s_%s_%s.parquet' % (host, PAIR, TF))
    if not os.path.exists(f):
        print('MISSING', f); continue
    df = pd.read_parquet(f)
    S = scols(df)
    rep = {'rows': len(df), 'summary_fields': len(S)}
    # --- (a) defaults / inverted / controls vs the host's own calibration rows
    cmp = {}
    if host == 'xpw':
        jf = os.path.join(W, 'out', 'inv_xpw_%s_%s.json' % (PAIR, TF))
        J = json.load(open(jf))['runs']
        cases = [(setting(host), J['normal']['on']['mag']['ours'], 'on/normal'),
                 (setting(host, inv=True), J['inverted']['on']['mag']['ours'], 'on/inverted'),
                 ({'fgfOn': False, 'inv': False}, J['normal']['off']['mag']['ours'], 'off/normal'),
                 ({'fgfOn': False, 'inv': True}, J['inverted']['off']['mag']['ours'], 'off/inverted')]
        for p, saved, lab in cases:
            row = find(df, R.normalize(host, p))
            common = [c for c in saved if c in row.index and not c.startswith('p_')]
            d = {c: (row[c], saved[c]) for c in common if not same(row[c], saved[c])}
            cmp[lab] = dict(common=len(common), diffs={k: (float(v[0]) if not isna(v[0]) else None, v[1]) for k, v in d.items()},
                            trades=int(row['trades']), net_pct=float(row['net_pct']), saved_trades=saved.get('trades'), saved_net=saved.get('net_pct'))
    else:
        C = importlib.import_module('calib_' + host)
        cf = os.path.join(W, 'out', 'calib_%s_%s_%s.parquet' % (host, PAIR, TF))
        Sv = pd.read_parquet(cf)
        names = [d['name'] for d in json.load(open(os.path.join(W, 'out', 'calib_%s_dims.json' % host)))]
        dp = dict(C.default_p(PAIR, TF)) if host == 'amvi' else dict(getattr(C, 'DEFAULT_P', None) or C.DEFAULT)
        for fgfOn, inv in ((True, False), (True, True), (False, False), (False, True)):
            lab = '%s/%s' % ('on' if fgfOn else 'off', 'inverted' if inv else 'normal')
            if not fgfOn and 'fgfOn' not in names:
                cmp[lab] = 'no filter-off twin in the host calibration grid (fgfOn is not a dim)'; continue
            want = dict(dp, inv=inv)
            if 'fgfOn' in names: want['fgfOn'] = fgfOn
            if 'blkClose' in names: want['blkClose'] = True if fgfOn else None
            if host == 'danny' and not fgfOn: want['signalDirection'] = None
            if host == 'trsi' and not fgfOn: want = dict(C.default_p(source='orig'), inv=inv)
            want = {k: want[k] for k in names if k in want}
            m = np.ones(len(Sv), dtype=bool)
            for k, v in want.items():
                col = Sv['p_' + k]
                m &= col.isna().to_numpy() if isna(v) else np.array([(not isna(x)) and x == v for x in col.to_numpy(dtype=object)])
            if m.sum() != 1:
                cmp[lab] = 'calibration row not unique: %d rows for %r' % (int(m.sum()), want); continue
            saved = Sv[m].iloc[0]
            p = setting(host, inv=inv) if fgfOn else {'fgfOn': False, 'inv': inv}
            row = find(df, R.normalize(host, p))
            common = [c for c in Sv.columns if c in row.index and not c.startswith('p_')]
            d = {c: (row[c], saved[c]) for c in common if not same(row[c], saved[c])}
            cmp[lab] = dict(common=len(common), diffs={k: (None if isna(v[0]) else float(v[0]), None if isna(v[1]) else float(v[1])) for k, v in d.items()},
                            trades=int(row['trades']), net_pct=float(row['net_pct']), saved_trades=int(saved['trades']), saved_net=float(saved['net_pct']))
    rep['vs_calibration'] = cmp
    # --- (b) mutation fgfTf 15 / 60 / D (zoneMode default and follow)
    mut = {}
    for zm in ('default', 'follow', 'off'):
        base = find(df, setting(host, zoneMode=zm))
        for t in ('5', '15', '30', '120', '240', 'D'):
            r = find(df, setting(host, fgfTf=t, zoneMode=zm))
            mut['%s/%s' % (zm, t)] = dict(buy_share=(round(float(base['perm_buy_share']), 4), round(float(r['perm_buy_share']), 4)),
                                         sell_share=(None if isna(base['perm_sell_share']) else round(float(base['perm_sell_share']), 4), None if isna(r['perm_sell_share']) else round(float(r['perm_sell_share']), 4)),
                                         n_summary_diff=len(ndiff(base, r, S)), trades=(int(base['trades']), int(r['trades'])),
                                         net=(round(float(base['net_pct']), 4), round(float(r['net_pct']), 4)))
    rep['mutation'] = mut
    # --- (c) durations
    dur = {}
    for t in ('60', '15', 'D'):
        until = find(df, setting(host, fgfTf=t))
        for last, n in ((R.MINUTES, 60), (R.MINUTES, 1440), (R.CANDLES, 3), (R.CANDLES, 1)):
            r = find(df, setting(host, fgfTf=t, fgfLast=last, lastLen=n))
            dur['%s/%s %d' % (t, last, n)] = dict(buy_share=(round(float(until['perm_buy_share']), 4), round(float(r['perm_buy_share']), 4)),
                                                  fewer=bool(r['perm_buy_share'] < until['perm_buy_share']),
                                                  n_summary_diff=len(ndiff(until, r, S)), trades=(int(until['trades']), int(r['trades'])))
    rep['duration'] = dur
    # --- (d) Tick vs Candle close across the whole grid
    on = df[df['p_fgfOn'] == True]  # noqa: E712
    keyc = ['p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen', 'p_inv', 'p_blkClose']
    tick = on[on['p_fgfCheck'] == 'Tick'].set_index(keyc)
    cc = on[on['p_fgfCheck'] == 'Candle close'].set_index(keyc)
    vc = [c for c in df.columns if not c.startswith('p_')]
    cc = cc.loc[tick.index]
    nd = 0
    for i in range(len(tick)):
        if ndiff(tick.iloc[i], cc.iloc[i], vc):
            nd += 1
    rep['tick_vs_candleclose_rows_differing'] = (nd, len(tick))
    # --- (e) zoneMode follow vs default at fgfTf 60 (expect identical), off vs default (expect different)
    z = {}
    for t in R.FILTER_TFS:
        a = find(df, setting(host, fgfTf=t, zoneMode='default')); b = find(df, setting(host, fgfTf=t, zoneMode='follow')); c = find(df, setting(host, fgfTf=t, zoneMode='off'))
        z[t] = dict(follow_vs_default=len(ndiff(a, b, S + list(R.PERM_COLS))), off_vs_default=len(ndiff(a, c, S + list(R.PERM_COLS))))
    rep['zoneMode'] = z
    # --- (f) duplicates / eligibility
    sig = on['trades'].astype(str) + '|' + on['net_pct'].round(6).astype(str) + '|' + on['h1r_pct'].round(6).astype(str) + '|' + on['h2r_pct'].round(6).astype(str)
    rep['distinct_results_filter_rows'] = (int(sig.nunique()), len(on))
    rep['rows_30_trades_each_half'] = int(((df['h1_trades'] >= 30) & (df['h2_trades'] >= 30)).sum())
    rep['rows_zero_trades'] = int((df['trades'] == 0).sum())
    rep['rows_buy_share_zero'] = int((on['perm_buy_share'] == 0).sum())
    rep['floor_ok_false'] = int((~df['floor_ok'].astype(bool)).sum())
    rep['control_rows'] = [dict(inv=bool(r['p_inv']), trades=int(r['trades']), net=round(float(r['net_pct']), 4), buy_share=None if isna(r['perm_buy_share']) else round(float(r['perm_buy_share']), 4)) for _, r in df[df['p_fgfOn'] == False].iterrows()]  # noqa: E712
    report[host] = rep
    print('==', host, PAIR, TF, json.dumps(rep, default=str, indent=None)[:6000], flush=True)
json.dump(report, open(os.path.join(RV, 'chk_rows_%s_%s.json' % (PAIR, TF)), 'w'), indent=1, default=str)
