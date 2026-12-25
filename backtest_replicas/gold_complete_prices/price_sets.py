"""Step 4. raw/xau_1m_<year>.parquet for three price sets, in the layout that ../build_bars.py reads.
usage: price_sets.py MINUTES_DIR SETS_DIR

MINUTES_DIR holds <year>.parquet (step 2, 2011 to 2018) and archive.parquet (step 3). SETS_DIR gets three folders:
  first      as the first gold tests had them: the ask (third column of the tick files), no prices from 00:00 to 01:00 UTC
  bid        the same minutes, but the bid (second column)
  complete   the bid, and the second source for every hour that has no tick at all
Volume of a filled minute = volume of the second source x (ticks / volume of the second source), the ratio being the
median of the two hours before and the two hours after. The script tests that rule on hours whose ticks are known."""
import os, sys
import numpy as np, pandas as pd
B, LAB = sys.argv[1], sys.argv[2]
OHLC = ['open', 'high', 'low', 'close']
def table(d, p, q):
    sc = 100.0 if d[p + 'c'].median() < 100 else 1.0
    o = pd.DataFrame({n: (d[p + k] * sc).round(3).to_numpy() for n, k in zip(OHLC, 'ohlc')}
                     | {'a' + n: (d[q + k] * sc).round(3).to_numpy() for n, k in zip(OHLC, 'ohlc')} | {'ticks': d.n.to_numpy()})
    o.index = pd.DatetimeIndex(pd.to_datetime(d['min'] * 60, unit='s', utc=True), name='time')
    return o
T = {}
for y in range(2011, 2019):
    d = pd.read_parquet(f'{B}/{y}.parquet')
    T[y] = d
    for name, p, q in (('first', 'b', 'a'), ('bid', 'a', 'b')):
        os.makedirs(f'{LAB}/{name}/raw', exist_ok=True)
        table(d, p, q).to_parquet(f'{LAB}/{name}/raw/xau_1m_{y}.parquet')
t = pd.concat([table(T[y], 'a', 'b') for y in T]); t = t[~t.index.duplicated(keep='last')].sort_index()
a = pd.read_parquet(f'{B}/archive.parquet'); a.index = pd.DatetimeIndex(a.utc).tz_localize('UTC')
hour = lambda i: np.asarray((i - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(hours=1))
th = hour(t.index)
# ticks per archive tick, from the minutes both sources have, per hour; for a filled hour the median of the nearest hours
both = a[['volume']].join(t[['ticks']], how='inner')
g = both.groupby(hour(both.index)).sum(); g = g[g.volume > 0]
r = np.log(g.ticks / g.volume)
have = np.unique(th)
a = a[(a.index >= t.index[0]) & (a.index <= t.index[-1])]
fill = a[~np.isin(hour(a.index), have)].copy()
fh = np.unique(hour(fill.index))
ri, rv = r.index.to_numpy(), r.to_numpy()
ratio = {}
for h in fh:                                                  # the 2 hours before and the 2 hours after, with both sources
    j = np.searchsorted(ri, h); k = np.r_[max(0, j - 2):min(len(ri), j + 2)]
    ratio[h] = float(np.exp(np.median(rv[k])))
f = pd.DataFrame({c: fill[c].round(3) for c in OHLC})
f['ticks'] = np.maximum(1, np.rint(fill.volume.to_numpy() * np.array([ratio[h] for h in hour(fill.index)]))).astype('int64')
f['filled'] = True
n = t[OHLC + ['ticks']].copy(); n['filled'] = False
n = pd.concat([n, f]).sort_index(); assert not n.index.duplicated().any(); n.index.name = 'time'
os.makedirs(f'{LAB}/complete/raw', exist_ok=True)
for y, d in n.groupby(n.index.year): d.to_parquet(f'{LAB}/complete/raw/xau_1m_{y}.parquet')
print('tick minutes', len(t), 'filled minutes', len(f), 'filled hours', len(fh))
u = pd.DatetimeIndex(pd.to_datetime(fh * 3600, unit='s'))
print('filled hours by UTC hour', pd.Series(1, index=u).groupby(u.hour).sum().to_dict())
w = f[(f.index >= '2017-01-02') & (f.index < '2018-06-19')]
wu = pd.DatetimeIndex(pd.to_datetime(np.unique(hour(w.index)) * 3600, unit='s'))
print('in the window: minutes', len(w), 'hours', len(wu), 'by UTC hour', pd.Series(1, index=wu).groupby(wu.hour).sum().to_dict())
rr = pd.Series(ratio); print('volume ratio: min %.2f median %.2f max %.2f' % (rr.min(), rr.median(), rr.max()))
# how good is the volume estimate? the same rule on hours where the ticks are known (01:00-02:00 and 23:00-24:00)
chk = both.copy(); chk['h'] = hour(both.index); res = []
gg = g.copy(); gi = gg.index.to_numpy()
for hh in (1, 23):
    for h in gi[(gi % 24 == hh)]:
        j = np.searchsorted(ri, h); k = [x for x in (j - 2, j - 1, j + 1, j + 2) if 0 <= x < len(ri)]
        res.append((h, float(np.exp(np.median(rv[k]))) * gg.volume[h], gg.ticks[h]))
c = pd.DataFrame(res, columns=['h', 'est', 'real']); e = np.log(c.est / c.real)
print('volume rule tested on %d known hours: median error %+.1f%%, middle 80%% of the errors %+.0f%% to %+.0f%%' % (len(c), 100*(np.exp(e.median())-1), 100*(np.exp(e.quantile(.1))-1), 100*(np.exp(e.quantile(.9))-1)))
