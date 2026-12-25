"""Candles/Minutes windows shorter than the chart bar: which share of the filter's own signals is EVER seen open at a
chart-bar close (fgf maps the filter series onto chart bars with the last filter bar whose t_close <= chart t_close).
Computes, per listed case: filter signals in the window, those visible at >= 1 chart close, chart bars open_, buyOk/sellOk."""
import sys, json, time
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W)
import fgf
WIN = {'BTC': (1731801600, 1794873600), 'XAU': (1483315200, 1529366400)}
def tf_set(t, mode):
    if mode == 'follow':
        if t == 'D': return 'D', 'D', 'W', 'M'
        m = int(t); return str(m), str(m), str(2*m), str(4*m)
    return '60', '60', '120', '240'
def params(ftf, zm, last, ll):
    par, z1, z2, z3 = tf_set(ftf, zm)
    p = dict(fgfOn=True, fgfTf=ftf, fgfParentTf=par, fgfZTf1=z1, fgfZTf2=z2, fgfZTf3=z3, fgfUseZones=(zm != 'off'),
             fgfLast=last, fgfMinutes=60, fgfBars=1, fgfCheck='Tick')
    if last == 'Minutes': p['fgfMinutes'] = int(ll)
    elif last == 'Candles': p['fgfBars'] = int(ll)
    return p
CASES = [  # host, pair, chart, ftf, zm, last, ll
    ('amvi PASS', 'BTC', '60', '15', 'off', 'Candles', 1),
    ('trsi best', 'BTC', '15', '5', 'off', 'Candles', 1),
    ('trsi best', 'XAU', '15', '5', 'off', 'Candles', 1),
    ('xpw best', 'BTC', '15', '5', 'follow', 'Candles', 1),
    ('hrd best', 'BTC', '60', '15', 'off', 'Candles', 3),
    ('hrd best', 'BTC', '240', '15', 'follow', 'Candles', 10),
    ('danny best', 'BTC', '240', '5', 'default', 'Candles', 3),
    ('danny best', 'XAU', '60', '5', 'default', 'Candles', 10),
    ('gvl best', 'BTC', '60', '5', 'follow', 'Candles', 10),
    ('xpw23 best', 'BTC', '240', '5', 'follow', 'Minutes', 60),
    ('amvi best', 'XAU', '15', '15', 'off', 'Candles', 1),
    ('amvi best', 'BTC', '15', '30', 'default', 'Candles', 1),
    ('apex best', 'BTC', '60', '15', 'default', 'Candles', 10),
    ('hrd best', 'XAU', '60', '30', 'off', 'Candles', 3),
]
out = []
for host, pair, ctf, ftf, zm, last, ll in CASES:
    t0 = time.time()
    P = params(ftf, zm, last, ll)
    a, b = WIN[pair]
    df = fgf.fgf_permissions(pair, ctf, a, b, P)
    FS = fgf.filter_signals(pair, ftf, P)
    sig = FS[(FS.buy | FS.sell)]
    sig = sig[(sig.t_close > a) & (sig.t_close <= b)]
    cb = fgf._bars(pair, ctf)
    ctc = cb['t_close']
    # chart bar at which the signal's filter bar is first mapped: first chart bar with t_close >= sig t_close
    k = np.searchsorted(ctc, sig.t_close.values, side='left')
    k = np.minimum(k, len(ctc) - 1)
    ch_close = ctc[k]
    # visibility: is_open at that chart close under the duration (the signal bar is the last filter bar <= chart close)
    fb_tc = FS.t_close.values
    j = np.searchsorted(fb_tc, ch_close, side='right') - 1          # filter bar mapped at that chart close
    sig_idx = sig.index.values
    if last == 'Candles':
        visible = (j < sig_idx + int(ll))
    elif last == 'Minutes':
        visible = (ch_close < sig.t_close.values + int(ll) * 60)
    else:
        visible = np.ones(len(sig), bool)
    # also: the signal is still the latest signal at that chart close (no newer signal in between)
    latest = (FS['id'].values[j] == FS['id'].values[sig_idx])
    vis = visible & latest
    r = dict(case=host, pair=pair, chart=ctf, ftf=ftf, zm=zm, last=last, ll=ll, filter_signals=int(len(sig)),
             visible_at_a_chart_close=int(vis.sum()), share_visible=round(float(vis.mean()), 4) if len(sig) else None,
             superseded_before_chart_close=int((~latest).sum()),
             chart_bars=int(len(df)), newSig_on_chart=int(df.newSig.sum()), open_bars=int(df.open_.sum()),
             buyOk=int(df.buyOk.sum()), sellOk=int(df.sellOk.sum()), armed=int(df.armed.sum()), sec=round(time.time()-t0, 1))
    # the offset of the visible signals inside the chart bar (minutes before the chart close)
    off_min = (ch_close - sig.t_close.values) / 60.0
    r['offset_minutes_of_visible'] = sorted(set(np.round(off_min[vis], 1).tolist()))[:12]
    r['offset_minutes_all_unique'] = len(set(np.round(off_min, 1).tolist()))
    out.append(r); print(json.dumps(r), flush=True)
json.dump(out, open('chk_candles.json', 'w'), indent=1)
