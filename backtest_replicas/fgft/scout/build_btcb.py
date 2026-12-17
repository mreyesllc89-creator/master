"""build_btcb.py: the out-of-time pair BTCB (Binance BTCUSDT, 5-minute bars 2023-11-01 .. 2026-11-11) in the
column contract of build_bars.py, for the replicas (FGFT_SPEC.md section 5).

Source: /home/user/master/crypto_lab/data/BTCUSDT_5m.parquet (open_time ms, open, high, low, close, volume,
...; read as data). Output, ONLY under $W/data/ with the BTCB_ prefix:
  data/BTCB_<tf>.parquet for tf in 5, 15, 30, 60, 120, 240, D, W, M: open, high, low, close (float), t_open,
      t_close (int64 UTC seconds; t_close = t_open + tf, or the day / week / month end), sess (int64 = UTC day
      id = t_open // 86400), built by build_bars.build_btc from the 5-minute rows (the same UTC grid as BTC:
      intraday bars aligned to UTC midnight, D = UTC day, W = Monday 00:00 UTC, M = calendar month). The 1-minute
      member of build_bars.MIN_TFS is skipped (there are no 1-minute rows).
  data/BTCB_1.parquet = the 5-minute rows themselves (t_close = t_open + 300), so that the Bar Magnifier path
      (<host>.sub_bars: rows of <pair>_1.parquet with t_open in [chart t_open, chart t_close)) steps through
      5-minute sub-bars. BTCB_1 and BTCB_5 hold the same bars.
  data/BTCB_<tf>_vol.parquet for the intraday tfs: 'volume' = sum of the 5-minute base volumes (build_vol.py's
      contract; apex reads it). BTCB_1_vol = the 5-minute volumes.
Checks: open_time strictly increasing after de-duplication (keep last), no NaN OHLC, 5-minute grid (open_time
multiple of 300 s), every chart bar's OHLC equals the aggregate of its 5-minute rows (sub_bars' check), and
the rows of BTCB_5 equal the rows of BTCB_1. Prints a table. Usage: python3 -I build_btcb.py
"""
import os
import sys

import numpy as np
import pandas as pd

W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W)
import build_bars  # noqa: E402  (column contract and the BTC aggregation)

SRC = '/home/user/master/crypto_lab/data/BTCUSDT_5m.parquet'
DATA = os.path.join(W, 'data')
PAIR = 'BTCB'
TFS_OUT = ['5', '15', '30', '60', '120', '240', 'D', 'W', 'M']


def load_5m():
    raw = pd.read_parquet(SRC, columns=['open_time', 'open', 'high', 'low', 'close', 'volume'])
    raw = raw.sort_values('open_time', kind='mergesort')
    dup = int(raw['open_time'].duplicated().sum())
    raw = raw.drop_duplicates('open_time', keep='last').reset_index(drop=True)
    ot = raw['open_time'].to_numpy(np.int64)
    if (ot % 300000 != 0).any():
        raise ValueError('open_time not on the 5-minute grid')
    if not (np.diff(ot) > 0).all():
        raise ValueError('open_time not strictly increasing')
    ohlc = raw[['open', 'high', 'low', 'close']].to_numpy(np.float64)
    if not np.isfinite(ohlc).all():
        raise ValueError('NaN / inf in OHLC')
    if not ((raw['high'] >= raw[['open', 'close']].max(axis=1)) & (raw['low'] <= raw[['open', 'close']].min(axis=1))).all():
        raise ValueError('high / low do not contain open / close')
    ts = ot // 1000
    m1 = pd.DataFrame({'open': raw['open'].to_numpy(np.float64), 'high': raw['high'].to_numpy(np.float64),
                       'low': raw['low'].to_numpy(np.float64), 'close': raw['close'].to_numpy(np.float64),
                       'volume': raw['volume'].to_numpy(np.float64)},
                      index=pd.DatetimeIndex(pd.to_datetime(ts, unit='s', utc=True)))
    gaps = int((np.diff(ts) != 300).sum())
    return m1, dup, gaps


def check_against_sub(b, m1t, m1):
    """Every chart bar's OHLC == aggregate of the 5-minute rows with t_open in [t_open, t_close)."""
    s = np.searchsorted(m1t, b['t_open'].to_numpy(), 'left')
    e = np.searchsorted(m1t, b['t_close'].to_numpy(), 'left')
    if (e <= s).any():
        raise ValueError('chart bar without 5-minute rows')
    o = m1['open'].to_numpy()[s]
    c = m1['close'].to_numpy()[e - 1]
    h = np.maximum.reduceat(m1['high'].to_numpy(), s)
    lo = np.minimum.reduceat(m1['low'].to_numpy(), s)
    # reduceat over [s[i], s[i+1]) differs from [s[i], e[i]) only when bars are not contiguous: they are
    # (every 5-minute row belongs to exactly one chart bar on the UTC grid)
    if not (np.array_equal(o, b['open'].to_numpy()) and np.array_equal(c, b['close'].to_numpy())
            and np.array_equal(h, b['high'].to_numpy()) and np.array_equal(lo, b['low'].to_numpy())):
        raise ValueError('chart bars differ from their 5-minute rows')
    return e - s


def main():
    m1, dup, gaps = load_5m()
    print(f'5-minute rows {len(m1)} ({dup} duplicates dropped, {gaps} gaps in the 5-minute grid) '
          f'{m1.index[0]} .. {m1.index[-1]}', flush=True)
    res = build_bars.build_btc(m1[['open', 'high', 'low', 'close']])
    ts = build_bars.epoch_s(m1.index)
    # BTCB_1 = the 5-minute rows themselves
    one = pd.DataFrame({'open': m1['open'].to_numpy(), 'high': m1['high'].to_numpy(), 'low': m1['low'].to_numpy(),
                        'close': m1['close'].to_numpy(), 't_open': ts, 't_close': ts + 300, 'sess': ts // 86400})
    os.makedirs(DATA, exist_ok=True)
    one.to_parquet(os.path.join(DATA, f'{PAIR}_1.parquet'))
    pd.DataFrame({'volume': m1['volume'].to_numpy()}).to_parquet(os.path.join(DATA, f'{PAIR}_1_vol.parquet'))
    vol1 = m1['volume'].to_numpy()
    cum = np.concatenate([[0.0], np.cumsum(vol1)])
    rows = []
    for tf in TFS_OUT:
        b = res[tf].sort_values('t_open').reset_index(drop=True)
        b = b[['open', 'high', 'low', 'close', 't_open', 't_close', 'sess']]
        b['t_open'] = b['t_open'].astype(np.int64)
        b['t_close'] = b['t_close'].astype(np.int64)
        b['sess'] = b['sess'].astype(np.int64)
        n_sub = check_against_sub(b, ts, m1)
        if tf == '5' and not (np.array_equal(b['t_open'].to_numpy(), one['t_open'].to_numpy())
                              and np.array_equal(b['close'].to_numpy(), one['close'].to_numpy())):
            raise ValueError('BTCB_5 differs from BTCB_1')
        b.to_parquet(os.path.join(DATA, f'{PAIR}_{tf}.parquet'))
        if tf not in ('D', 'W', 'M'):
            lo = np.searchsorted(ts, b['t_open'].to_numpy(), 'left')
            hi = np.searchsorted(ts, b['t_close'].to_numpy(), 'left')
            pd.DataFrame({'volume': cum[hi] - cum[lo]}).to_parquet(os.path.join(DATA, f'{PAIR}_{tf}_vol.parquet'))
        rows.append((tf, len(b), int(n_sub.min()), int(n_sub.max()),
                     str(pd.to_datetime(int(b.t_open.iloc[0]), unit='s')), str(pd.to_datetime(int(b.t_close.iloc[-1]), unit='s'))))
        print(f'{PAIR}_{tf}: {len(b)} bars, 5-minute rows per bar {n_sub.min()}..{n_sub.max()}, '
              f'{rows[-1][4]} .. {rows[-1][5]}', flush=True)
    print('wrote', ', '.join(f'{PAIR}_{t}.parquet' for t in ['1'] + TFS_OUT), 'and the _vol files under', DATA)


if __name__ == '__main__':
    main()
