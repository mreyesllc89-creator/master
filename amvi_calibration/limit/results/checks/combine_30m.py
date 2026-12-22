# The 30m limit file with the 15m and 3m market-order files, as in IMPROVEMENT.md section 2:
# R in units of 0.5% of the account; drawdown trade by trade (by exit time); months by the month a
# trade was opened, every calendar month of the period. Run from amvi_calibration: python3 limit/results/checks/combine_30m.py
import pandas as pd, numpy as np
def load(path, name):
    d = pd.read_csv(path, parse_dates=['entry_utc', 'exit_utc']); d['file'] = name; return d
T = pd.concat([load('results/trades_BTCUSDT_15m.csv', '15m'), load('results/trades_BTCUSDT_3m.csv', '3m'),
               load('limit/results/trades_BTCUSDT_30m.csv', '30m limit'), load('results/trades_BTCUSDT_4h.csv', '4h')])
PER = {'untouched': ('2021-01-01', '2023-11-01'), 'search': ('2023-11-01', '2026-11-01')}
def stats(per, weights):
    x = T[(T.period == per) & T.file.isin(weights)].copy()
    x['w'] = x.file.map(weights) * x.net_R
    x = x.sort_values('exit_utc', kind='stable'); eq = x.w.cumsum().values
    dd = float((np.maximum.accumulate(np.maximum(eq, 0)) - eq).max()) if len(eq) else 0.0
    months = pd.period_range(PER[per][0], pd.Timestamp(PER[per][1]) - pd.Timedelta(days=1), freq='M')
    m = x.groupby(x.entry_utc.dt.to_period('M')).w.sum().reindex(months, fill_value=0.0)
    return float(x.w.sum()), dd, float((m > 0).mean()), float(m.min()), float(m.mean() / m.std(ddof=1)), m
for per in ('untouched', 'search'):
    print(f'== {per}')
    for label, w in [('15m alone, 0.5%', {'15m': 1}), ('3m alone, 0.5%', {'3m': 1}), ('30m limit alone, 0.5%', {'30m limit': 1}),
                     ('15m + 3m, 0.25% each', {'15m': .5, '3m': .5}),
                     ('15m + 3m + 30m limit, 0.25% each', {'15m': .5, '3m': .5, '30m limit': .5}),
                     ('15m + 3m + 30m limit, 0.167% each', {'15m': 1/3, '3m': 1/3, '30m limit': 1/3})]:
        tot, dd, mp, worst, ms, _ = stats(per, w)
        print(f'{label:<36} {tot:+6.1f}R ({tot*0.5:+5.1f}%)  DD {dd:4.1f}R ({dd*0.5:3.1f}%)  months positive {mp*100:3.0f}%  worst month {worst:+5.1f}R  mean/spread {ms:4.2f}')
    ms = {f: stats(per, {f: 1})[5] for f in ('15m', '3m', '30m limit', '4h')}
    c = pd.DataFrame(ms).corr()
    print('monthly correlation:', ', '.join(f'{a} and {b} {c.loc[a, b]:+.2f}' for a, b in [('15m', '3m'), ('15m', '30m limit'), ('3m', '30m limit'), ('4h', '30m limit')]))
