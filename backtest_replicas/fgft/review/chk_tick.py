import json, math, os, sys
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
RV = os.path.join(W, 'fgft', 'review')
OUT, PAIR, TF = sys.argv[1], sys.argv[2], sys.argv[3]
hosts = sys.argv[4:]
def isna(v): return v is None or (isinstance(v, (float, np.floating)) and math.isnan(v))
keyc = ['p_fgfTf', 'p_zoneMode', 'p_fgfLast', 'p_lastLen', 'p_inv', 'p_blkClose']
for h in hosts:
    df = pd.read_parquet(os.path.join(OUT, 'calib_fgft_%s_%s_%s.parquet' % (h, PAIR, TF)))
    df['row'] = np.arange(len(df))
    on = df[df['p_fgfOn'] == True]  # noqa
    tick = on[on['p_fgfCheck'] == 'Tick'].set_index(keyc); cc = on[on['p_fgfCheck'] == 'Candle close'].set_index(keyc).loc[tick.index]
    vc = [c for c in df.columns if not c.startswith('p_') and c != 'row']
    for i in range(len(tick)):
        a, b = tick.iloc[i], cc.iloc[i]
        d = {c: (a[c], b[c]) for c in vc if not ((isna(a[c]) and isna(b[c])) or a[c] == b[c])}
        if d:
            mx = max(abs(float(x) - float(y)) for x, y in d.values() if not isinstance(x, (bool, np.bool_)))
            print(h, 'rows', int(a['row']), int(b['row']), dict(zip(keyc, tick.index[i])), 'n_diff', len(d), 'max abs diff %.3g' % mx, {k: (float(x), float(y)) for k, (x, y) in list(d.items())[:4]})
    # compare with the builder's smoke output if it exists (same rows?)
    bf = os.path.join(W, 'fgft', 'out', 'calib_fgft_%s_%s_%s.parquet' % (h, PAIR, TF))
    if os.path.exists(bf):
        B = pd.read_parquet(bf)
        same_cols = list(B.columns) == [c for c in df.columns if c != 'row']
        nd = 0; worst = 0.0; rows_bad = []
        for c in vc:
            x, y = df[c].to_numpy(), B[c].to_numpy()
            if x.dtype.kind in 'fi' and y.dtype.kind in 'fi':
                m = ~(np.isnan(x.astype(float)) & np.isnan(y.astype(float))) & (x.astype(float) != y.astype(float))
            else:
                m = np.array([not ((isna(p) and isna(q)) or p == q) for p, q in zip(x, y)])
            if m.any():
                nd += 1; rows_bad += list(np.flatnonzero(m)[:5])
                if x.dtype.kind in 'fi': worst = max(worst, float(np.nanmax(np.abs(x.astype(float)[m] - y.astype(float)[m]))))
        import pyarrow.parquet as pq
        mb = json.loads(pq.read_schema(bf).metadata[b'calib']); mm = json.loads(pq.read_schema(os.path.join(OUT, 'calib_fgft_%s_%s_%s.parquet' % (h, PAIR, TF))).metadata[b'calib'])
        print(h, 'vs builder smoke output: same columns', same_cols, 'columns differing', nd, 'worst abs diff %.3g' % worst, 'rows', sorted(set(rows_bad))[:10], '| same calib_fgft sha', mb['calib_fgft_sha256'] == mm['calib_fgft_sha256'], 'same fgf sha', mb['fgf_sha256'] == mm['fgf_sha256'])
