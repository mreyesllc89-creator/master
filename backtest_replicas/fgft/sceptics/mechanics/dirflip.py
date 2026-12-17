import json, numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
for host, pair, tf in (('amvi', 'BTC', '60'), ('amvi', 'BTC', '240'), ('amvi', 'BTC', '15')):
    df = pd.read_parquet(f'{W}/out/calib_fgft_{host}_{pair}_{tf}.parquet')
    df = df[(df.p_fgfOn == True) & (df.p_fgfCheck == 'Tick')].copy()
    df['mean'] = (df.h1r_pct + df.h2r_pct) / 2; df['worst'] = df[['h1r_pct', 'h2r_pct']].min(axis=1)
    df['el'] = (df.h1_trades >= 30) & (df.h2_trades >= 30); df['bp'] = df.el & (df.h1r_pct > 0) & (df.h2r_pct > 0)
    g = df.groupby(['p_fgfTf', 'p_inv']).agg(n=('mean', 'size'), mean=('mean', 'mean'), worst_mean=('worst', 'mean'), both_pos=('bp', 'sum'), el=('el', 'sum')).round(2)
    print(f'\n{host} {pair} {tf}: per fgfTf x inv (147 Tick settings x 2 directions)'); print(g.unstack('p_inv').to_string())
    # the pass and its inverted twin per duration at fgfTf 15 off
    if tf == '60':
        s = df[(df.p_fgfTf == '15') & (df.p_zoneMode == 'off')][['p_fgfLast', 'p_lastLen', 'p_inv', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades', 'perm_buy_share']].sort_values(['p_fgfLast', 'p_lastLen', 'p_inv'])
        print('\namvi BTC 60, fgfTf 15 zoneMode off, every duration x direction:'); print(s.to_string(index=False))
