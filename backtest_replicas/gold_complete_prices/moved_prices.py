"""Step 6. Candles from slightly different prices, to see how much of a result hangs on a few cents.
usage: moved_prices.py REPLICAS_DIR RAW_DIR DATA_DIR OUT_DIR SEED [SEED ...]

Every minute of the complete prices is moved by a normal random amount with a standard deviation of 0.10 USD (the same
amount for the four prices of a minute), then all candles are rebuilt: the rule of shaken() in the yearly gold test.
Prices keep their 3 decimals. The volume files are copied unchanged. Seed 0 moves nothing (a check of the mechanism)."""
import glob, os, shutil, sys, time
import numpy as np, pandas as pd
rep, raw, data, out = sys.argv[1:5]
sys.path.insert(0, rep)
import build_bars
SHAKE = 0.10
m = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(raw + '/xau_1m_*.parquet'))]).sort_index()
m = m[~m.index.duplicated(keep='last')]
C = ['open', 'high', 'low', 'close']
base = m[C].to_numpy(float)
for seed in map(int, sys.argv[5:]):
    t0 = time.time()
    move = np.random.default_rng(seed).normal(0, SHAKE, len(m)) if seed else np.zeros(len(m))
    k = pd.DataFrame(np.round(base + move[:, None], 3), index=m.index, columns=C)
    d = f'{out}/{seed}'; tmp = d + '.tmp'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for tf, b in build_bars.build_xau(k).items():
        b.sort_values('t_open').reset_index(drop=True).to_parquet(f'{tmp}/XAU_{tf}.parquet')
    for f in glob.glob(data + '/XAU_*_vol.parquet'):
        shutil.copyfile(f, f'{tmp}/{os.path.basename(f)}')
    shutil.rmtree(d, ignore_errors=True); os.rename(tmp, d)
    print('seed', seed, 'spread of the moves %.4f' % move.std(), '%.0fs' % (time.time() - t0), flush=True)
