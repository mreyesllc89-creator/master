"""npz of 1-minute bars -> binary file of MqlRates structs (60 bytes each) for CustomRatesReplace.
usage: m1_to_mqlrates.py <in.npz> <out.bin> <digits>
Bid OHLC rounded to <digits>; spread = spread at the minute's first tick in points (>=1)."""
import sys, numpy as np
src, dst, digits = sys.argv[1], sys.argv[2], int(sys.argv[3])
d = np.load(src); pt = 10.0 ** -digits
dt = np.dtype([('time', '<i8'), ('open', '<f8'), ('high', '<f8'), ('low', '<f8'), ('close', '<f8'),
               ('tick_volume', '<i8'), ('spread', '<i4'), ('real_volume', '<i8')])
assert dt.itemsize == 60
r = np.zeros(len(d['t']), dt)
rnd = lambda x: np.round(np.round(x / pt) * pt, digits)
r['time'] = d['t']; r['open'] = rnd(d['bo']); r['high'] = rnd(d['bh']); r['low'] = rnd(d['bl']); r['close'] = rnd(d['bc'])
r['high'] = np.maximum(r['high'], np.maximum(r['open'], r['close'])); r['low'] = np.minimum(r['low'], np.minimum(r['open'], r['close']))
r['tick_volume'] = d['n']; r['spread'] = np.maximum(1, np.round(d['sp0'] / pt)).astype('int32'); r['real_volume'] = 0
assert (np.diff(r['time']) > 0).all()
r.tofile(dst)
print(dst, 'bars', len(r), 'first', r['time'][0], 'last', r['time'][-1], 'spread pts median', int(np.median(r['spread'])), 'max', int(r['spread'].max()))
