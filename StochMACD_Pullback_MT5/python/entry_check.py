"""Entry-only check of StochMACD_Pullback.mq5 on 1-minute gold bars.

Replicates the EA's indicators the way MT5 computes them (SMA, Bollinger with
population std dev, Stochastic with MT5 'slowing' = sum of numerators over sum of
denominators, MACD = EMA(fast) - EMA(slow) with signal 1, Wilder RSI), finds every
bar where the EA's ShortSignal() / LongSignal() is true, and reports what price did
afterwards: MFE / MAE over the next N bars, and the placeholder exit (Stochastic
reaching the opposite zone).

Usage: python3 -I entry_check.py <xau_1m.parquet> [more parquet files...]
Input columns: open high low close (bid), aopen ahigh alow aclose (ask), index = UTC time.
"""
import sys
import numpy as np
import pandas as pd

# --- EA inputs (defaults of the .mq5) -------------------------------------
P = dict(ma=20, bb=20, bbdev=2.0, stK=7, stD=1, stSlow=7, mf=12, ms=26, msig=1, rsi=12,
         ob=80.0, os_=20.0, pullback=5, band_touch=False, slope=10, structure=True,
         struct_bars=60, macd_zero=False, use_rsi=True, rsi_short_min=0.0, rsi_long_max=100.0)
HORIZON = [15, 30, 60]       # bars for MFE / MAE
SPREAD_FALLBACK = 0.30       # if no ask columns


def sma(x, n):
    s = pd.Series(x).rolling(n).mean().to_numpy()
    return s


def ema(x, n):
    # MT5 ExponentialMA: first value = price, then alpha = 2/(n+1)
    a = 2.0 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def rsi_wilder(c, n):
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = np.full_like(c, np.nan)
    ad = np.full_like(c, np.nan)
    au[n] = up[1:n + 1].mean()
    ad[n] = dn[1:n + 1].mean()
    for i in range(n + 1, len(c)):
        au[i] = (au[i - 1] * (n - 1) + up[i]) / n
        ad[i] = (ad[i - 1] * (n - 1) + dn[i]) / n
    with np.errstate(divide='ignore', invalid='ignore'):
        out = np.where(ad == 0, 100.0, 100.0 - 100.0 / (1.0 + au / ad))
    out[:n] = np.nan
    return out


def stoch_mt5(h, l, c, k, slowing):
    hh = pd.Series(h).rolling(k).max().to_numpy()
    ll = pd.Series(l).rolling(k).min().to_numpy()
    num = pd.Series(c - ll).rolling(slowing).sum().to_numpy()
    den = pd.Series(hh - ll).rolling(slowing).sum().to_numpy()
    with np.errstate(divide='ignore', invalid='ignore'):
        st = np.where(den == 0, 100.0, 100.0 * num / den)     # MT5 iStochastic returns 100 on a zero-range window
    return st


def bands(c, n, dev):
    s = pd.Series(c)
    mid = s.rolling(n).mean().to_numpy()
    sd = s.rolling(n).std(ddof=0).to_numpy()      # MT5 StdDev: population
    return mid, mid + dev * sd, mid - dev * sd


def signals(df):
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ('open', 'high', 'low', 'close'))
    n = len(c)
    ma = sma(c, P['ma'])
    _, bbu, bbl = bands(c, P['bb'], P['bbdev'])
    st = stoch_mt5(h, l, c, P['stK'], P['stSlow'])      # %D period 1 => main line
    macd = ema(c, P['mf']) - ema(c, P['ms'])            # signal period 1 => same
    rsi = rsi_wilder(c, P['rsi'])
    pb, sb, sl = P['pullback'], P['struct_bars'], P['slope']
    hmax_pb = pd.Series(h).rolling(pb).max().to_numpy()                 # highest high of bars [i-pb+1 .. i]
    lmin_pb = pd.Series(l).rolling(pb).min().to_numpy()
    hmax_prior = pd.Series(h).shift(pb).rolling(sb - pb).max().to_numpy()   # bars [i-sb+1 .. i-pb]
    lmin_prior = pd.Series(l).shift(pb).rolling(sb - pb).min().to_numpy()
    touch_ref_s = bbu if P['band_touch'] else ma
    touch_ref_l = bbl if P['band_touch'] else ma
    touched_s = pd.Series(h >= touch_ref_s).rolling(pb).max().to_numpy() > 0
    touched_l = pd.Series(l <= touch_ref_l).rolling(pb).max().to_numpy() > 0
    ma_prev = np.roll(ma, sl); ma_prev[:sl] = np.nan
    st1 = np.roll(st, 1); macd1 = np.roll(macd, 1); rsi1 = np.roll(rsi, 1)

    short = (ma < ma_prev) & touched_s & (st1 >= P['ob']) & (st < P['ob']) & (macd < macd1)
    long_ = (ma > ma_prev) & touched_l & (st1 <= P['os_']) & (st > P['os_']) & (macd > macd1)
    if P['macd_zero']:
        short &= macd < 0; long_ &= macd > 0
    if P['use_rsi']:
        short &= (rsi >= P['rsi_short_min']) & (rsi < rsi1)
        long_ &= (rsi <= P['rsi_long_max']) & (rsi > rsi1)
    if P['structure']:
        short &= hmax_pb < hmax_prior
        long_ &= lmin_pb > lmin_prior
    short[:sb + 2] = False; long_[:sb + 2] = False
    short[-1] = False; long_[-1] = False            # no next bar to enter on
    return short, long_, st, ma


def after(df, idx, is_short, st):
    """Entry at next bar open (bid for shorts, ask for longs); MFE/MAE in price units."""
    o = df['open'].to_numpy(dtype=float); h = df['high'].to_numpy(dtype=float); l = df['low'].to_numpy(dtype=float)
    has_ask = 'aopen' in df.columns
    ao = df['aopen'].to_numpy(dtype=float) if has_ask else o + SPREAD_FALLBACK
    ah = df['ahigh'].to_numpy(dtype=float) if has_ask else h + SPREAD_FALLBACK
    al = df['alow'].to_numpy(dtype=float) if has_ask else l + SPREAD_FALLBACK
    rows = []
    n = len(o)
    for i in idx:
        e = i + 1
        if e >= n: continue
        r = {'time': df.index[e], 'side': 'short' if is_short else 'long'}
        if is_short:
            entry = o[e]                      # sell at bid
            for H in HORIZON:
                seg_h, seg_l = ah[e:e + H], al[e:e + H]   # cover at ask
                r[f'mfe{H}'] = entry - seg_l.min(); r[f'mae{H}'] = seg_h.max() - entry
            # placeholder exit: stoch crosses down through oversold, close at next bar open (ask)
            j = e
            while j < n - 1 and not (st[j - 1] > P['os_'] and st[j] <= P['os_']): j += 1
            x = min(j + 1, n - 1)
            r['exit_bars'] = x - e; r['exit_pnl'] = entry - ao[x]
        else:
            entry = ao[e]                     # buy at ask
            for H in HORIZON:
                seg_h, seg_l = h[e:e + H], l[e:e + H]     # sell at bid
                r[f'mfe{H}'] = seg_h.max() - entry; r[f'mae{H}'] = entry - seg_l.min()
            j = e
            while j < n - 1 and not (st[j - 1] < P['ob'] and st[j] >= P['ob']): j += 1
            x = min(j + 1, n - 1)
            r['exit_bars'] = x - e; r['exit_pnl'] = o[x] - entry
        rows.append(r)
    return pd.DataFrame(rows)


def report(t, label):
    if t.empty:
        print(f'{label}: no signals'); return
    print(f'\n== {label}: {len(t)} signals ==')
    for H in HORIZON:
        mfe, mae = t[f'mfe{H}'], t[f'mae{H}']
        print(f'  next {H:>2} bars: median MFE {mfe.median():+.2f}  median MAE {mae.median():+.2f}  '
              f'MFE>=1.0: {100*(mfe>=1.0).mean():.0f}%  MAE>=1.0: {100*(mae>=1.0).mean():.0f}%')
    p = t['exit_pnl']
    print(f'  placeholder exit (Stoch opposite zone): mean {p.mean():+.3f}  median {p.median():+.3f}  '
          f'win {100*(p>0).mean():.0f}%  bars held median {t["exit_bars"].median():.0f}  total {p.sum():+.1f}')


def main(paths):
    df = pd.concat([pd.read_parquet(p) for p in paths]).sort_index()
    df = df[~df.index.duplicated(keep='last')]
    print(f'bars: {len(df)}  {df.index.min()} .. {df.index.max()}  median close {df["close"].median():.2f}')
    short, long_, st, ma = signals(df)
    si, li = np.flatnonzero(short), np.flatnonzero(long_)
    days = df.index.normalize().nunique()
    print(f'short signals: {len(si)}  long signals: {len(li)}  trading days: {days}  '
          f'=> {(len(si)+len(li))/days:.1f} signals per day')
    ts = after(df, si, True, st); tl = after(df, li, False, st)
    report(ts, 'SHORT'); report(tl, 'LONG')
    both = pd.concat([ts, tl]).sort_values('time')
    hour = pd.DatetimeIndex(both['time']).hour
    print('\nsignals by UTC hour:', dict(pd.Series(hour).value_counts().sort_index()))
    out = 'entry_signals.csv'
    both.to_csv(out, index=False)
    print(f'\nwrote {out}')
    print('\nfirst 12 signals:'); print(both.head(12).to_string(index=False))


if __name__ == '__main__':
    main(sys.argv[1:])
