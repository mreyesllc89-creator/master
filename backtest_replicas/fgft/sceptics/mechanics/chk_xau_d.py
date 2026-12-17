"""XAU 'D' filter bars: session-day close, weekday of the daily signals, and what Minutes windows do across the weekend."""
import sys, json
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W)
import fgf
a, b = 1483315200, 1529366400
D = fgf._bars('XAU', 'D')
tc = pd.to_datetime(D['t_close'], unit='s', utc=True).tz_convert('America/New_York')
to = pd.to_datetime(D['t_open'], unit='s', utc=True).tz_convert('America/New_York')
m = (D['t_close'] > a) & (D['t_close'] <= b)
print('XAU D bars in window', int(m.sum()), 'close hours ET (unique, count):', pd.Series(tc[m].hour).value_counts().to_dict(),
      'open hours ET:', pd.Series(to[m].hour).value_counts().to_dict(), 'close weekdays:', pd.Series(tc[m].dayofweek).value_counts().sort_index().to_dict())
out = {}
for chart, last, ll, label in (('60', 'Minutes', 1440, 'xpw23/fgds XAU 60 best: D default Minutes 1440'),
                               ('60', 'Until next signal', None, 'D default Until (reference)'),
                               ('60', 'Candles', 1, 'D default Candles 1 (reference)'),
                               ('15', 'Until next signal', None, 'xpw XAU 15 best: D off Until'),
                               ('240', 'Candles', 3, 'fgds XAU 240 best: D follow Candles 3')):
    zm = 'off' if '15' == chart else ('follow' if chart == '240' else 'default')
    par, z1, z2, z3 = ('D', 'D', 'W', 'M') if zm == 'follow' else ('60', '60', '120', '240')
    P = dict(fgfOn=True, fgfTf='D', fgfParentTf=par, fgfZTf1=z1, fgfZTf2=z2, fgfZTf3=z3, fgfUseZones=(zm != 'off'), fgfLast=last,
             fgfMinutes=(ll if last == 'Minutes' else 60), fgfBars=(ll if last == 'Candles' else 1), fgfCheck='Tick')
    df = fgf.fgf_permissions('XAU', chart, a, b, P)
    t = pd.to_datetime(df.t_close.values, unit='s', utc=True).tz_convert('America/New_York')
    ns = df[df.newSig]
    wd_sig = pd.Series(pd.to_datetime(ns.sigAt.values, unit='s', utc=True).tz_convert('America/New_York').dayofweek).value_counts().sort_index().to_dict()
    # open bars per signal weekday
    sig_wd = pd.to_datetime(df.sigAt.values, unit='s', utc=True).tz_convert('America/New_York').dayofweek
    op = pd.Series(df.open_.values).groupby(np.asarray(sig_wd)).sum().to_dict()
    arm = pd.Series(df.armed.values).groupby(np.asarray(sig_wd)).sum().to_dict()
    r = dict(label=label, chart=chart, newSig=int(df.newSig.sum()), signal_weekday_counts=wd_sig,
             open_bars_by_signal_weekday={int(k): int(v) for k, v in op.items()}, armed_bars_by_signal_weekday={int(k): int(v) for k, v in arm.items()},
             open_share=round(float(df.open_.mean()), 4), buyOk=int(df.buyOk.sum()), sellOk=int(df.sellOk.sum()),
             sigAt_hour_ET=pd.Series(pd.to_datetime(ns.sigAt.values, unit='s', utc=True).tz_convert('America/New_York').hour).value_counts().to_dict())
    out[label] = r; print(json.dumps(r))
# weekend crossing of Minutes 240 at fgfTf 240 on XAU 15 (hrd XAU 15 best): signals on Friday after 13:00 ET
P = dict(fgfOn=True, fgfTf='240', fgfParentTf='60', fgfZTf1='60', fgfZTf2='120', fgfZTf3='240', fgfUseZones=False, fgfLast='Minutes', fgfMinutes=240, fgfBars=1, fgfCheck='Tick')
df = fgf.fgf_permissions('XAU', '15', a, b, P)
ns = df[df.newSig]
st = pd.to_datetime(ns.sigAt.values, unit='s', utc=True).tz_convert('America/New_York')
fri_late = ((st.dayofweek == 4) & (st.hour >= 13)).sum()
sig_wd = pd.to_datetime(df.sigAt.values, unit='s', utc=True).tz_convert('America/New_York')
cut = (sig_wd.dayofweek == 4) & (sig_wd.hour >= 13)
r = dict(label='hrd XAU 15 best: 240 off Minutes 240', newSig=int(len(ns)), friday_signals_after_13ET=int(fri_late),
         open_bars_from_those=int(df.open_.values[np.asarray(cut)].sum()), open_bars_per_other_signal=round(float(df.open_.values[~np.asarray(cut)].sum() / max(1, len(ns) - fri_late)), 2),
         open_bars_per_friday_late_signal=round(float(df.open_.values[np.asarray(cut)].sum() / max(1, fri_late)), 2))
print(json.dumps(r)); out['hrd'] = r
json.dump(out, open('chk_xau_d.json', 'w'), indent=1, default=str)
