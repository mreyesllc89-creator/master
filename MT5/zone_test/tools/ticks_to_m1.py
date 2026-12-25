"""Dukascopy tick CSVs (UTC, ask/bid) -> 1-minute bars on the MT5 server clock (New York + 7 h).
usage: ticks_to_m1.py <tick_dir> <out.npz> [workers]
Per minute: bid OHLC, ask OHLC, ticks, spread at the first tick, mean spread.  Prices are NOT rounded here."""
import sys, glob, gzip, os
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor

def one(path):
    df = pd.read_csv(path, usecols=['timestamp', 'ask', 'bid'], dtype={'ask': 'float64', 'bid': 'float64'})
    ts = pd.to_datetime(df['timestamp'], format='%Y-%m-%d %H:%M:%S.%f')
    assert ts.is_monotonic_increasing, path
    ny = ts.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)
    srv = ny + pd.Timedelta(hours=7)                      # MT5 server clock
    m = srv.dt.floor('min')
    df['m'] = m.values
    df['sp'] = df['ask'] - df['bid']
    g = df.groupby('m', sort=True)
    out = pd.DataFrame({
        'bo': g['bid'].first(), 'bh': g['bid'].max(), 'bl': g['bid'].min(), 'bc': g['bid'].last(),
        'ao': g['ask'].first(), 'ah': g['ask'].max(), 'al': g['ask'].min(), 'ac': g['ask'].last(),
        'n': g['bid'].size(), 'sp0': g['sp'].first(), 'spm': g['sp'].mean(),
    })
    return out, len(df), float(df['sp'].min()), str(ts.iloc[0]), str(ts.iloc[-1])

if __name__ == '__main__':
    tick_dir, out_path = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    files = sorted(glob.glob(os.path.join(tick_dir, '*.csv.gz')))
    parts, nt, mn = [], 0, 9e9
    with ProcessPoolExecutor(workers) as ex:
        for f, (o, n, spmin, t0, t1) in zip(files, ex.map(one, files)):
            parts.append(o); nt += n; mn = min(mn, spmin)
    allm = pd.concat(parts)
    # a minute can straddle two weekly files only at a week boundary inside trading hours: merge properly
    dup = allm.index.duplicated(keep=False)
    if dup.any():
        d = allm[dup].groupby(level=0).agg(bo=('bo', 'first'), bh=('bh', 'max'), bl=('bl', 'min'), bc=('bc', 'last'),
                                             ao=('ao', 'first'), ah=('ah', 'max'), al=('al', 'min'), ac=('ac', 'last'),
                                             n=('n', 'sum'), sp0=('sp0', 'first'), spm=('spm', 'mean'))
        allm = pd.concat([allm[~dup], d]).sort_index()
    assert allm.index.is_monotonic_increasing and not allm.index.has_duplicates
    t = (allm.index.values.astype('datetime64[s]').astype('int64'))
    np.savez_compressed(out_path, t=t, **{c: allm[c].values for c in allm.columns})
    print(f'{os.path.basename(out_path)}: files {len(files)} ticks {nt} minutes {len(allm)} merged-dup-minutes {int(dup.sum())} '
          f'min tick spread {mn:.3f} first {allm.index[0]} last {allm.index[-1]} (server clock)')
