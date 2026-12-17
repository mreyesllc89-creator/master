import sys, json
import pandas as pd, pyarrow.parquet as pq
W = sys.argv[1]
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 80)
for host, pair, tf in (('xpw','BTC','15'), ('fgds','BTC','60'), ('trsi','XAU','240'), ('fgv5','BTC','15'), ('gvl','XAU','60'), ('amvi','BTC','240')):
    f = f'{W}/out/calib_fgft_{host}_{pair}_{tf}.parquet'
    t = pq.read_table(f)
    md = json.loads(t.schema.metadata[b'calib'])
    df = t.to_pandas()
    print('=====', host, pair, tf, df.shape)
    print('cols:', list(df.columns))
    print('meta keys:', list(md.keys()))
    print('window', md.get('window'), 'path', md.get('path'), 'cost', md.get('cost'), 'thinned', md.get('thinned'))
    print(df[['p_fgfOn','p_fgfTf','p_zoneMode','p_fgfLast','p_lastLen','p_fgfCheck','p_inv','p_blkClose','perm_buy_share','perm_sell_share','floor_ok','trades','net_pct','h1r_pct','h2r_pct','h1_trades','h2_trades','pf','max_dd_pct']].head(6).to_string())
    print('dtypes p_:', {c: str(df[c].dtype) for c in df.columns if c.startswith('p_')})
    print('floor_ok False:', int((~df.floor_ok.astype(bool)).sum()), ' eligible(>=30 both):', int(((df.h1_trades>=30)&(df.h2_trades>=30)).sum()))
print('===== BTCB data')
for tf in ('1','5','15','30','60','120','240','D','W','M'):
    d = pd.read_parquet(f'{W}/data/BTCB_{tf}.parquet')
    print(tf, len(d), list(d.columns)[:8], int(d.t_open.min()), int(d.t_close.max()))
