"""Draw example entries of the StochMACD Pullback EA on 1-minute gold, laid out like the
MT5 screenshots: candles + 20 MA + Bollinger on top, Stochastic over the MACD histogram
in the middle (80 / 20 lines), RSI(12) below. Entry bar marked, placeholder exit marked.

Usage: python3 -I plot_examples.py <xau_1m.parquet> <out_dir> [n_short] [n_long]
"""
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entry_check as ec

BEFORE, AFTER = 90, 60


def draw(df, i, is_short, st, ma, bbu, bbl, macd, rsi, exit_i, path):
    a, b = max(0, i - BEFORE), min(len(df), i + AFTER)
    w = df.iloc[a:b]
    x = np.arange(a, b)
    o, h, l, c = (w[k].to_numpy() for k in ('open', 'high', 'low', 'close'))
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10), sharex=True,
                                        gridspec_kw={'height_ratios': [3, 2, 1]}, facecolor='black')
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor('black'); ax.tick_params(colors='white'); ax.grid(alpha=0.15)
        for s in ax.spines.values(): s.set_color('#444')
    up = c >= o
    ax1.vlines(x, l, h, color=np.where(up, '#2ecc71', '#e74c3c'), lw=0.8)
    ax1.bar(x, (c - o), bottom=o, color=np.where(up, '#2ecc71', '#e74c3c'), width=0.7)
    ax1.plot(x, ma[a:b], color='#9b59b6', lw=2, label='MA 20')
    ax1.plot(x, bbu[a:b], '--', color='#bbb', lw=0.8); ax1.plot(x, bbl[a:b], '--', color='#bbb', lw=0.8)
    e = i + 1
    ax1.annotate('', xy=(e, o[e - a]), xytext=(e, o[e - a] + (1.2 if is_short else -1.2)),
                 arrowprops=dict(facecolor='#e74c3c' if is_short else '#3498db', edgecolor='none', width=6, headwidth=14))
    if exit_i is not None and a <= exit_i < b:
        ax1.annotate('', xy=(exit_i, o[exit_i - a]), xytext=(exit_i, o[exit_i - a] + (-1.2 if is_short else 1.2)),
                     arrowprops=dict(facecolor='#3498db' if is_short else '#e74c3c', edgecolor='none', width=6, headwidth=14))
        ax1.plot([e, exit_i], [o[e - a], o[exit_i - a]], '--', color='#e74c3c' if is_short else '#3498db', lw=1)
    side = 'SHORT' if is_short else 'LONG'
    ax1.set_title(f'XAUUSD M1  {side} entry at {df.index[e]:%Y-%m-%d %H:%M} UTC  (entry {o[e-a]:.2f}'
                  + (f', placeholder exit {o[exit_i-a]:.2f}, {o[e-a]-o[exit_i-a] if is_short else o[exit_i-a]-o[e-a]:+.2f})' if exit_i is not None and a <= exit_i < b else ')'),
                  color='white')
    ax1.legend(loc='upper left', facecolor='black', labelcolor='white')
    # middle: MACD histogram (own scale, right) under Stochastic (left)
    ax2.plot(x, st[a:b], color='red', lw=2, label='Stoch(7,1,7)')
    ax2.axhline(80, color='#ccc', ls='--', lw=0.8); ax2.axhline(20, color='#ccc', ls='--', lw=0.8)
    ax2.text(a + 1, 82, 'SOBRE COMPRA', color='white', fontsize=8); ax2.text(a + 1, 14, 'SOBRE VENTA', color='white', fontsize=8)
    ax2.set_ylim(-5, 105); ax2.set_ylabel('Stoch', color='white')
    ax2b = ax2.twinx(); ax2b.set_facecolor('none')
    ax2b.bar(x, macd[a:b], color='#1f3a93', width=0.6, alpha=0.9, label='MACD(12,26,1)')
    ax2b.plot(x, macd[a:b], ':', color='white', lw=0.8); ax2b.axhline(0, color='#ccc', lw=0.6, ls='--')
    ax2b.tick_params(colors='white'); ax2b.set_ylabel('MACD', color='white')
    ax2.axvline(e, color='yellow', lw=0.8, alpha=0.6)
    ax3.plot(x, rsi[a:b], color='#3498db', lw=1.2); ax3.axhline(80, color='#555', ls='--', lw=0.6)
    ax3.axhline(50, color='#555', ls='--', lw=0.6); ax3.axhline(20, color='#555', ls='--', lw=0.6)
    ax3.set_ylim(0, 100); ax3.set_ylabel('RSI(12)', color='white'); ax3.axvline(e, color='yellow', lw=0.8, alpha=0.6)
    ticks = x[::15]
    ax3.set_xticks(ticks); ax3.set_xticklabels([f'{df.index[t]:%H:%M}' for t in ticks], color='white')
    fig.tight_layout(); fig.savefig(path, dpi=110, facecolor='black'); plt.close(fig)


def main(parquet, out, n_short=3, n_long=3):
    os.makedirs(out, exist_ok=True)
    df = pd.read_parquet(parquet)
    short, long_, st, ma = ec.signals(df)
    c = df['close'].to_numpy(dtype=float)
    _, bbu, bbl = ec.bands(c, ec.P['bb'], ec.P['bbdev'])
    macd = ec.ema(c, ec.P['mf']) - ec.ema(c, ec.P['ms'])
    rsi = ec.rsi_wilder(c, ec.P['rsi'])
    rng = np.random.default_rng(7)
    for is_short, idx, n in ((True, np.flatnonzero(short), n_short), (False, np.flatnonzero(long_), n_long)):
        pick = rng.choice(idx, size=min(n, len(idx)), replace=False)
        for k, i in enumerate(sorted(pick)):
            e = i + 1; j = e
            if is_short:
                while j < len(df) - 1 and not (st[j - 1] > ec.P['os_'] and st[j] <= ec.P['os_']): j += 1
            else:
                while j < len(df) - 1 and not (st[j - 1] < ec.P['ob'] and st[j] >= ec.P['ob']): j += 1
            x = min(j + 1, len(df) - 1)
            name = f'{"short" if is_short else "long"}_{k+1}_{df.index[e]:%Y%m%d_%H%M}.png'
            draw(df, i, is_short, st, ma, bbu, bbl, macd, rsi, x, os.path.join(out, name))
            print('wrote', name)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], *(int(v) for v in sys.argv[3:]))
