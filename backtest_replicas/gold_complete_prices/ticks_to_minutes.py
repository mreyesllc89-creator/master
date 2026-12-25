"""Step 2. One year of the hourly tick files -> 1-minute candles of BOTH price columns, with the number of ticks.
usage: ticks_to_minutes.py BARE_REPOSITORY OUT.parquet WORKERS

Columns: a* = second column of the tick file, b* = third column (prices as in the file), n = ticks.
The printed counts show which column is the bid: a_lt_b = ticks in which the second column is lower. In all 211.7
million ticks of 2011 to 2018 it is, so the second column is the bid and the third the ask. The older script
../ticks_to_1m.py names them the other way round."""
import io, re, subprocess, sys, tarfile, time
from multiprocessing import Pool
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.compute as pac, pyarrow.csv as pc

def files(d):
    p = subprocess.Popen(['git', '-C', d, 'archive', 'data', 'XAUUSD'], stdout=subprocess.PIPE)
    with tarfile.open(fileobj=p.stdout, mode='r|') as t:
        for m in t:
            if m.isfile() and m.name.endswith('_ticks.csv'):
                yield m.name, t.extractfile(m).read()
    if p.wait():
        raise RuntimeError('git archive failed')

def one(job):
    name, raw = job
    if not raw:
        return name, None, dict(empty=1)
    d = pc.read_csv(io.BytesIO(raw), read_options=pc.ReadOptions(column_names=['t', 'a', 'b', 'x', 'y'], use_threads=False),
                    convert_options=pc.ConvertOptions(column_types={'t': pa.string(), 'a': pa.float64(), 'b': pa.float64()},
                                                      include_columns=['t', 'a', 'b']))
    t = d['t'].combine_chunks()
    if len(t) == 0:
        return name, None, dict(empty=1)
    # '2017.01.20 10:00:00.042' -> minutes since the epoch
    u = pd.to_datetime(pac.utf8_slice_codeunits(t, 0, 16).to_pandas(), format='%Y.%m.%d %H:%M')
    mi = ((u - pd.Timestamp(0)) // pd.Timedelta(minutes=1)).to_numpy('int64')
    a, b = d['a'].to_numpy(), d['b'].to_numpy()
    m = re.search(r'(\d{4})-(\d\d)-(\d\d)--(\d\d)h_ticks\.csv$', name)
    hour = int(pd.Timestamp(f'{m[1]}-{m[2]}-{m[3]} {m[4]}:00').timestamp()) // 60
    info = dict(rows=len(a), a_lt_b=int((a < b).sum()), a_gt_b=int((a > b).sum()), eq=int((a == b).sum()),
                unsorted=int((np.diff(mi) < 0).sum()), other_hour=int(((mi < hour) | (mi >= hour + 60)).sum()),
                nan=int(np.isnan(a).sum() + np.isnan(b).sum()))
    s = np.flatnonzero(np.r_[True, mi[1:] != mi[:-1]]); e = np.r_[s[1:], len(mi)]
    out = pd.DataFrame({'min': mi[s], 'ao': a[s], 'ah': np.maximum.reduceat(a, s), 'al': np.minimum.reduceat(a, s), 'ac': a[e - 1],
                        'bo': b[s], 'bh': np.maximum.reduceat(b, s), 'bl': np.minimum.reduceat(b, s), 'bc': b[e - 1], 'n': e - s})
    return name, out, info

if __name__ == '__main__':
    src, dst, w = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t0 = time.time(); parts = []; tot = {}
    with Pool(w) as pool:
        for name, out, info in pool.imap(one, files(src), chunksize=16):
            for k, v in info.items(): tot[k] = tot.get(k, 0) + v
            tot['files'] = tot.get('files', 0) + 1
            if out is not None: parts.append(out)
    d = pd.concat(parts, ignore_index=True)
    dup = int(d['min'].duplicated().sum())
    d.to_parquet(dst)
    print(dst.split('/')[-1], len(d), 'minutes, duplicated minutes', dup, tot, f'{time.time()-t0:.0f}s', flush=True)
