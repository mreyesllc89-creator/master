"""BTCB: is the 'mag' path really stepping through the 5-minute sub-bars? Inspect the sub-bar table the hosts build on
BTCB and re-run hrd BTC-15 best / amvi pass on BTCB with path mag and tv (in-process, the analysis' registrations)."""
import sys, os, json, time, math, importlib
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W); sys.path.insert(0, W + '/fgft')
import numpy as np
import calib_fgft as R
def setup(win):
    R.BTCB_WINDOW = tuple(win); R.register_pair('BTCB')
    for name in ('calib_xpw23', 'calib_danny', 'calib_gvl', 'calib_fgds', 'calib_amvi', 'calib_fgv5'):
        M = importlib.import_module(name); F = getattr(M, 'FLOOR_PCT', None)
        if isinstance(F, dict) and 'BTC' in F and 'BTCB' not in F: F['BTCB'] = F['BTC']
    danny = importlib.import_module('danny'); danny.EXCH_TZ.setdefault('BTCB', 'UTC')
    sc = importlib.import_module('sweep_core')
    if not getattr(sc.metrics_raw, '_fgft_btcb', False):
        orig = sc.metrics_raw
        def metrics_raw(pair, R_, t_close, start, end): return orig('BTC' if pair == 'BTCB' else pair, R_, t_close, start, end)
        metrics_raw._fgft_btcb = True; sc.metrics_raw = metrics_raw
KEEP = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades', 'pf')
out = {}
# hrd BTC 15 best on the spec window
setup((1698796800, 1731801600))
H = R.get_host('hrd'); sh = H.warm('BTCB', '15')
p = {"fgfOn": True, "fgfTf": "240", "zoneMode": "follow", "fgfLast": "Minutes", "lastLen": 1440, "fgfCheck": "Tick", "inv": False, "blkClose": True}
sig = {k: p[k] for k in R.FILTER_DIMS}
P = H.prepare('BTCB', '15', sig, sh)
sub = H.M.get_sub(P); ptr = sub[0]; d = np.diff(ptr)
out['hrd_sub'] = dict(chart_bars=int(len(d)), subbars_total=int(ptr[-1]), per_bar_counts={int(k): int(v) for k, v in zip(*np.unique(d, return_counts=True))})
print('hrd BTCB 15 sub-bars per chart bar:', out['hrd_sub'], flush=True)
for path in ('tv', 'mag'):
    o = R.one('hrd', 'BTCB', '15', p, path, 'ours', shared=sh)
    out['hrd_' + path] = {k: o.get(k) for k in KEEP}; out['hrd_' + path]['exits'] = {k: int(v) for k, v in o.items() if k.startswith('exit_')}
    print('hrd', path, out['hrd_' + path], flush=True)
# in-sample BTC 15 for comparison
sh2 = H.warm('BTC', '15')
for path in ('tv', 'mag'):
    o = R.one('hrd', 'BTC', '15', p, path, 'ours', shared=sh2)
    out['hrd_BTC_' + path] = {k: o.get(k) for k in KEEP}; out['hrd_BTC_' + path]['exits'] = {k: int(v) for k, v in o.items() if k.startswith('exit_')}
    print('hrd BTC in-sample', path, out['hrd_BTC_' + path], flush=True)
H.clear_setting_caches(); del sh, sh2
# amvi pass on the shifted window
setup((1717804800, 1731801600))
H = R.get_host('amvi'); sh = H.warm('BTCB', '60')
p = {"fgfOn": True, "fgfTf": "15", "zoneMode": "off", "fgfLast": "Candles", "lastLen": 1, "fgfCheck": "Tick", "inv": False, "blkClose": None}
sig = {k: p[k] for k in R.FILTER_DIMS}
P = H.prepare('BTCB', '60', sig, sh)
sub = H.M.get_sub(P); ptr = sub[0]; d = np.diff(ptr)
out['amvi_sub'] = dict(chart_bars=int(len(d)), subbars_total=int(ptr[-1]), per_bar_counts={int(k): int(v) for k, v in zip(*np.unique(d, return_counts=True))})
print('amvi BTCB 60 sub-bars per chart bar:', out['amvi_sub'], flush=True)
for path in ('tv', 'mag'):
    o = R.one('amvi', 'BTCB', '60', p, path, 'ours', shared=sh)
    out['amvi_' + path] = {k: o.get(k) for k in KEEP}; out['amvi_' + path]['exits'] = {k: int(v) for k, v in o.items() if k.startswith('exit_')}
    print('amvi', path, out['amvi_' + path], flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chk_btcb_sub.json'), 'w'), indent=1, default=str)
print('ALL DONE', flush=True)
