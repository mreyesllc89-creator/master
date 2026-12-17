"""review: direct fgf checks: zone TFs irrelevant when fgfUseZones False? parent relevant? Candle open on history? Minutes/Candles."""
import os, sys, time
import numpy as np
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W); sys.path.insert(0, os.path.join(W, 'fgft'))
import calib_fgft as R, fgf
pair, tf = sys.argv[1], sys.argv[2]
import importlib
M = importlib.import_module('hrd')
start, end = M.WINDOWS[pair]
def perm(**kw):
    fp = dict(R.filter_params(dict(R.DEFAULT_FILTER))); fp.update(kw)
    return R.real_permissions(pair, tf, start, end, fp)
def sh(df): return (round(float(df.buyOk.mean()), 5), round(float(df.sellOk.mean()), 5), round(float(df.open_.mean()), 5))
def eq(a, b): return all(np.array_equal(a[c].to_numpy(), b[c].to_numpy(), equal_nan=(c == 'level')) for c in R.PERM_FRAME_COLS)
for t in ('15', '60', 'D'):
    off = perm(fgfTf=t, fgfUseZones=False)
    off2 = perm(fgfTf=t, fgfUseZones=False, fgfZTf1='5', fgfZTf2='15', fgfZTf3='D')
    offp = perm(fgfTf=t, fgfUseZones=False, fgfParentTf='240' if t != 'D' else '15')
    on = perm(fgfTf=t, fgfUseZones=True)
    print('fgfTf', t, 'off', sh(off), '| off with other zone TFs identical:', eq(off, off2), '| off with other parent identical:', eq(off, offp), sh(offp), '| on', sh(on), 'on==off:', eq(on, off))
# Tick vs Candle close vs Candle open
for t in ('15', '60', 'D'):
    a = perm(fgfTf=t, fgfCheck='Tick'); b = perm(fgfTf=t, fgfCheck='Candle close'); c = perm(fgfTf=t, fgfCheck='Candle open')
    print('fgfTf', t, 'Tick==Candle close:', eq(a, b), '| Tick==Candle open:', eq(a, c), sh(a), sh(c))
# durations
for t in ('15', '60', 'D'):
    u = perm(fgfTf=t); m60 = perm(fgfTf=t, fgfLast='Minutes', fgfMinutes=60); m1440 = perm(fgfTf=t, fgfLast='Minutes', fgfMinutes=1440)
    c1 = perm(fgfTf=t, fgfLast='Candles', fgfBars=1); c3 = perm(fgfTf=t, fgfLast='Candles', fgfBars=3); c10 = perm(fgfTf=t, fgfLast='Candles', fgfBars=10)
    print('fgfTf', t, 'open share: until', sh(u)[2], 'min60', sh(m60)[2], 'min1440', sh(m1440)[2], 'c1', sh(c1)[2], 'c3', sh(c3)[2], 'c10', sh(c10)[2], '| buy share until/m60/c3', sh(u)[0], sh(m60)[0], sh(c3)[0])
# the cache key: does it include every fgf param? compare perm_key for two settings differing in a non-FILTER_KEYS param
k1 = R.perm_key(pair, tf, start, end, R.filter_params(dict(R.DEFAULT_FILTER)))
k2 = R.perm_key(pair, tf, start, end, dict(R.filter_params(dict(R.DEFAULT_FILTER)), fgfBandAtr=0.5))
k3 = R.perm_key(pair, tf, start + 1, end, R.filter_params(dict(R.DEFAULT_FILTER)))
k4 = R.perm_key('BTC' if pair == 'XAU' else 'XAU', tf, start, end, R.filter_params(dict(R.DEFAULT_FILTER)))
k5 = R.perm_key(pair, '60', start, end, R.filter_params(dict(R.DEFAULT_FILTER)))
k6 = R.perm_key(pair, tf, start, end, dict(R.filter_params(dict(R.DEFAULT_FILTER)), fgfShowBg=True))   # display key: ignored by fgf
print('key differs on band:', k1 != k2, 'on start:', k1 != k3, 'on pair:', k1 != k4, 'on chart tf:', k1 != k5, 'on display key (should be same):', k1 == k6)
print('key len', len(k1[4]), 'all DEFAULTS keys in key:', set(k for k, _ in k1[4]) == set(fgf.DEFAULTS))
# gc.collect cost in this process
import gc; t0 = time.time(); gc.collect(); print('gc.collect() in this process: %.3fs' % (time.time() - t0))
