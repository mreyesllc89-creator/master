#!/usr/bin/env python3
"""Step 2 of the yearly gold test: the 4-hour gold setup of the FlashGold Direction Strategy, every year.

    python3 yearly_test.py [FOLDER]
        the whole test: rewrites results/ (trades.csv, years.csv, every_year.svg) and the two tables in
        README.md, and says whether a trade saved earlier has changed

    python3 yearly_test.py [FOLDER] --chart 10000 --out list.csv [--tick 0.01]
        only the trades that TradingView should show on a 4h gold chart with that many candles, to compare
        with the list exported there (--tick 0.01 for a symbol quoted in cents); nothing else is written

FOLDER holds the prices of step 1, prices.py (default: data/ beside this file).

The strategy is not rewritten here: fgds.py and fgf.py in backtest_replicas/ are the repository's Python
copies of FlashGold_Direction_Strategy.pine and its direction filter.
"""
import argparse
import glob
import os
import re
import signal
import sys
import tempfile
from multiprocessing import Pool

import numpy as np
import pandas as pd
from pandas.tseries.holiday import GoodFriday

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'backtest_replicas'))

# the setup: these inputs differ from the defaults of FlashGold_Direction_Strategy.pine
SETTINGS = dict(fgfAgainst=False,         # Allow trading against the signal: off
                dsZoneExit=False,         # Close when the entry zone ends: off
                dsReverse=False,          # Reverse on an opposite entry: off
                dsSlAtr=3.0,              # Stop loss, ATR mult
                dsTpR=2.0,                # Take profit, R multiple of SL
                dsTimeStop=100)           # Time stop, bars
CAPITAL = 100_000.0                       # Properties: initial capital
COST = 0.45                               # Properties: commission in USD per ounce, on entry and on exit
TICK = 0.001                              # price step of the symbol (OANDA:XAUUSD)
# the settings were chosen on these periods; only trades outside them are a test on unseen prices
CHOSEN = [('2011-05-10', '2018-06-20'), ('2023-01-01', '2026-12-24')]
# candles a TradingView plan loads on a chart, and the most 1h and 2h candles a script gets by default
PLANS = [(5_000, 'Basic'), (10_000, 'Essential, Plus'), (20_000, 'Premium'), (25_000, 'Expert'), (40_000, 'Ultimate')]
REQUESTED = 100_000
TESTS = [('candles', None)] + [('candles_tv', k) for k, _ in PLANS]       # the whole history, then what each plan shows
FEE = 3.0                                 # overnight fee for the estimate: % a year of the trade's value (an assumption)
SHAKE_RUNS, SHAKE = 24, 0.10              # runs on slightly different prices: how many, and the usual difference in USD.
                                          # 10 cents change as many trades as a second real price source does (see README.md)
REASON = dict(sl='Stop loss', tp='Target', opp='Opposite zone', time='100-candle limit')


# ---------------------------------------------------------------------------------------------- candles
def new_york(utc_seconds):
    t = pd.to_datetime(utc_seconds, unit='s', utc=True).tz_convert('America/New_York').tz_localize(None)
    return ((t - pd.Timestamp(0)) // pd.Timedelta(seconds=1)).to_numpy('int64')


def to_utc(clock):
    t = pd.to_datetime(clock - 7 * 3600, unit='s').tz_localize('America/New_York', ambiguous=False, nonexistent='shift_forward')
    return ((t.tz_convert('UTC') - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(seconds=1)).to_numpy('int64')


def load_minutes(folder):
    """One history from the files of prices.py: the ticks, and the 1-minute archive for every hour without ticks."""
    read = lambda name: [pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(folder, 'minutes', name)))]
    ticks, archive = read('ticks_*.parquet'), read('archive.parquet')
    if not ticks or not archive:
        raise SystemExit(f'prices are missing in {folder}: run prices.py first')
    ticks, archive = pd.concat(ticks), archive[0]
    rest = archive[~archive.utc.dt.floor('h').isin(ticks.utc.dt.floor('h').unique())]
    d = pd.concat([ticks, rest]).drop_duplicates('utc').sort_values('utc')
    utc = ((d.utc - pd.Timestamp(0)) // pd.Timedelta(seconds=1)).to_numpy('int64')
    ny = new_york(utc)
    keep = ny // 3600 % 24 != 17                             # 17:00 to 18:00 in New York is the daily break
    m = {c: d[c].to_numpy(float)[keep].round(2) for c in ('open', 'high', 'low', 'close')}
    m['utc'], m['clock'] = utc[keep], ny[keep] + 7 * 3600    # midnight on this clock = 17:00 in New York, the start of the gold day
    i = int(np.diff(m['utc']).argmax())
    if m['utc'][i + 1] - m['utc'][i] > 5 * 86400:            # weekends and holidays are shorter: a file is missing
        raise SystemExit(f'no prices from {pd.Timestamp(m["utc"][i], unit="s")} to {pd.Timestamp(m["utc"][i + 1], unit="s")} UTC: '
                         'run prices.py again')
    return m


def holes(m):
    """Years with many hours or weekdays without prices. An early close counts as a holiday, not as a hole."""
    h = np.unique(m['clock'] // 3600)
    d = pd.Series(h % 24).groupby(h // 24).agg(['max', 'size'])                # the day's hours are 1 (18:00 New York) to 23
    d.index = pd.to_datetime(d.index * 86400, unit='s')
    hours = (d['max'] - d['size']).groupby(d.index.year).sum()
    gone = pd.bdate_range(d.index[0], d.index[-1]).difference(d.index)
    gone = gone[~gone.strftime('%m-%d').isin(['12-25', '01-01'])].difference(GoodFriday.dates(d.index[0], d.index[-1]))
    days = pd.Series(1, gone).groupby(gone.year).sum()
    names = {'hours without prices inside the trading days': hours[hours > 10], 'weekdays without any price': days[days > 1]}
    return [f'{name}: ' + ', '.join(f'{y} {n}' for y, n in v.items()) for name, v in names.items() if len(v)]


def write_candles(m, folder):
    """1h, 2h and 4h candles from the minutes; in candles_tv/ only as many 1h and 2h ones as TradingView gives a script."""
    for tf in (60, 120, 240):
        k = m['clock'] // (tf * 60)
        s = np.r_[0, np.flatnonzero(np.diff(k)) + 1]
        e = np.r_[s[1:], len(k)]
        start = k[s] * tf * 60
        d = pd.DataFrame(dict(open=m['open'][s], high=np.maximum.reduceat(m['high'], s), low=np.minimum.reduceat(m['low'], s),
                              close=m['close'][e - 1], t_open=to_utc(start), t_close=to_utc(start + tf * 60)))
        for name, x in (('candles', d), ('candles_tv', d if tf == 240 else d.iloc[-REQUESTED:])):
            os.makedirs(os.path.join(folder, name), exist_ok=True)
            x.reset_index(drop=True).to_parquet(os.path.join(folder, name, f'XAU_{tf}.parquet'))


# ---------------------------------------------------------------------------------------------- the test
def run(job):
    """All trades of the setup; an open one at the end has exit_kind 'end'."""
    candles, last, tick = job
    import fgds
    import fgf
    for memory in (fgf._BARS, fgf._DIR, fgf._FILTER, fgds._ATR_FULL, fgds._SUB):
        memory.clear()                                       # the replicas remember the candles of their last run
    fgf.DATA = candles
    fgf.MINTICK = fgds.MINTICK = tick
    fgds.INITIAL_CAPITAL = CAPITAL
    fgds.COSTS['ours'] = dict(XAU=(COST, 0.0), BTC=(COST, 0.0))
    b = fgf._bars('XAU', '240')
    first = max(0, len(b['t_open']) - last) if last else 0
    P = fgds.prepare('XAU', '240', dict(SETTINGS, start=int(b['t_close'][first]), end=int(b['t_close'][-1])))
    return fgds.trades(P, fgds.simulate(P, dict(path='tv', cost='ours')))


def shaken(job):
    """Results in % of all TESTS on slightly different prices, as another price source would have them: every minute
    is moved by a few cents at random."""
    folder, seed = job
    with np.load(os.path.join(folder, 'joined.npz')) as z:
        m = {c: z[c] for c in z.files}
    move = np.random.default_rng(seed).normal(0, SHAKE, len(m['utc']))
    for c in ('open', 'high', 'low', 'close'):
        m[c] = (m[c] + move).round(2)
    with tempfile.TemporaryDirectory(dir=folder) as d:
        write_candles(m, d)
        return [100 * closed(run((os.path.join(d, name), last, TICK))).pnl.sum() / CAPITAL for name, last in TESTS]


def closed(X):
    C = X[X.exit_kind != 'end'].reset_index(drop=True)
    return C.assign(entry=pd.to_datetime(C.entry_time, unit='s'), exit=pd.to_datetime(C.exit_time, unit='s'),
                    balance=CAPITAL + C.pnl.cumsum())


def trade_list(C):
    f = '%Y-%m-%d %H:%M'
    ny = lambda t: t.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.strftime(f)
    return pd.DataFrame({
        'No': np.arange(1, len(C) + 1), 'Side': np.where(C.dir > 0, 'Buy', 'Sell'),
        'Entry (New York)': ny(C.entry), 'Entry (UTC)': C.entry.dt.strftime(f), 'Entry price': C.entry_px.round(3),
        'Exit (New York)': ny(C.exit), 'Exit (UTC)': C.exit.dt.strftime(f), 'Exit price': C.exit_px.round(3),
        'Exit reason': C.exit_kind.map(REASON).fillna(C.exit_kind), 'Ounces': C.qty.round(3),
        'Profit USD': C.pnl.round(2), 'Balance USD': C.balance.round(2)})


def fall(balance):
    """Largest fall from a high of the balance, in %, and the positions of the high and the low."""
    b = np.r_[CAPITAL, balance]
    f = 1 - b / np.maximum.accumulate(b)
    low = int(f.argmax())
    return 100 * f[low], int(b[:low + 1].argmax()), low


def year_list(C):
    R = []
    for y, g in C.groupby(C.exit.dt.year):
        b0 = g.balance.iloc[0] - g.pnl.iloc[0]
        b = np.r_[b0, g.balance]
        R.append(dict(Year=y, Trades=len(g), Winners=int((g.pnl > 0).sum()), **{
            'Profit USD': g.pnl.sum(), 'Result %': 100 * g.pnl.sum() / b0,
            'Worst fall %': 100 * (1 - b / np.maximum.accumulate(b)).max(), 'Balance USD': g.balance.iloc[-1]}))
    return pd.DataFrame(R)


def no_new_high(C):
    """Longest time between two highs of the balance (or since the last one): start, end."""
    b, t = np.r_[CAPITAL, C.balance], [C.entry.iloc[0]] + list(C.exit)
    highs = [0] + [i for i in range(1, len(b)) if b[i] > b[:i].max()]
    return max(((t[j] - t[i], t[i], t[j]) for i, j in zip(highs, highs[1:] + [len(b) - 1])))[1:]


# ---------------------------------------------------------------------------------------------- words, tables, chart
def day(t):
    return f'{t.day} {t:%B %Y}'


def pct(v, digits=1):
    return f'{v:+.{digits}f}%'.replace('-', '\u2212')


def usd(v):
    return ('\u2212' if v < 0 else '') + f'${abs(v):,.0f}'


def results_text(C, Y, X, end, S):
    net, w = C.pnl.sum(), C.pnl > 0
    years = (C.exit.iloc[-1] - C.entry.iloc[0]).days / 365.25
    worst, hi, lo = fall(C.balance)
    t = [C.entry.iloc[0]] + list(C.exit)
    a, b = no_new_high(C)
    in_chosen = np.zeros(len(C), bool)
    for x, y in CHOSEN:
        in_chosen |= ((C.entry >= x) & (C.entry < y)).to_numpy()
    periods = ' and '.join(f'{pd.Timestamp(x):%B %Y} to {pd.Timestamp(y):%B %Y}' for x, y in CHOSEN)
    after = C[C.entry >= CHOSEN[-1][1]]
    fee = C.entry_px * C.qty * ((C.exit_time - C.entry_time) / 86400 / 365) * FEE / 100
    before = C[~in_chosen & (C.entry < CHOSEN[-1][1]).to_numpy()]
    L = [f'**{len(C)} closed trades, {day(C.entry.iloc[0])} to {day(end)}: {usd(CAPITAL)} became {usd(C.balance.iloc[-1])} '
         f'({pct(100 * net / CAPITAL)}, about {100 * ((C.balance.iloc[-1] / CAPITAL) ** (1 / years) - 1):.1f}% a year).**', '',
         '![Balance after each closed trade and result of each year](results/every_year.svg)', '',
         '| | |', '|---|---|',
         f'| Winning trades | {100 * w.mean():.0f}% |',
         f'| Profit factor (money won / money lost) | {C.pnl[w].sum() / -C.pnl[~w].sum():.2f} |',
         f'| Years up / down | {(Y["Profit USD"] > 0).sum()} / {(Y["Profit USD"] <= 0).sum()} |',
         f'| Worst fall of the balance | {worst:.1f}%, {t[hi]:%B %Y} to {t[lo]:%B %Y} |',
         f'| Longest time without a new high | {a:%B %Y} to {b:%B %Y} |',
         f'| Buys / sells | {usd(C.pnl[C.dir > 0].sum())} / {usd(C.pnl[C.dir < 0].sum())} |',
         f'| Trades in the periods the settings were chosen on ({periods}) | {in_chosen.sum()} trades, {100 * C.pnl[in_chosen].sum() / net:.0f}% of the profit |',
         f'| Trades in the other periods before {day(pd.Timestamp(CHOSEN[-1][1]))} | {len(before)} trades, {usd(before.pnl.sum())} |',
         f'| The same test when every minute\'s price is moved by about {100 * SHAKE:.0f} cents at random, {len(S)} runs | '
         f'{pct(S.min())} to {pct(S.max())}, middle {pct(np.median(S))} |',
         f'| Overnight fee, not included: at {FEE:.0f}% a year of the trade\'s value it would cost about | {usd(fee.sum())} in total, '
         f'{usd(fee[before.index].sum())} of it in the other periods |',
         f'| Trades since then, on prices nobody had seen | {f"{len(after)} trades, {usd(after.pnl.sum())}" if len(after) else "none yet"} |']
    for _, o in X[X.exit_kind == 'end'].iterrows():
        L.append(f'| Open at the end, not counted | {"buy" if o.dir > 0 else "sell"} from '
                 f'{pd.to_datetime(o.entry_time, unit="s"):%d %B %Y, %H:%M} UTC at {o.entry_px:,.2f} |')
    L += ['', '| Year | Trades | Winners | Result | Worst fall in the year | Balance at the end |', '|---|---|---|---|---|---|']
    L += [f'| {r["Year"]} | {r["Trades"]} | {r["Winners"]} | {pct(r["Result %"])} | {r["Worst fall %"]:.1f}% | {usd(r["Balance USD"])} |'
          for r in Y.to_dict('records')]
    return '\n'.join(L)


def tradingview_text(T, n, S):
    L = ['| 4h candles on the chart | TradingView plan | First trade | Closed trades | Result | Range with random price differences | Worst fall |',
         '|---|---|---|---|---|---|---|']
    for (k, plan), X, s in zip(PLANS, T, S.T):
        C = closed(X)
        L.append(f'| {f"{k:,}" if k < n else f"all {n:,}"} | {plan} | {day(C.entry.iloc[0])} | {len(C)} | '
                 f'{pct(100 * C.pnl.sum() / CAPITAL)} | {pct(s.min())} to {pct(s.max())} | {fall(C.balance)[0]:.1f}% |')
    return '\n'.join(L)


def chart(C, Y, X, end):
    """The picture of the README: a drawing (SVG), so it needs no browser or plotting package."""
    W, H, L, R = 1040, 838, 64, 96
    ink, grey, grid, blue, red = '#191919', '#666666', '#e6e6e6', '#257de0', '#ec4647'
    y0, y1 = int(Y.Year.iloc[0]), int(Y.Year.iloc[-1]) + 1
    x0, x1 = pd.Timestamp(y0, 1, 1), pd.Timestamp(y1, 1, 1)
    px = lambda t: L + (W - L - R) * ((t - x0) / (x1 - x0))
    slot = (W - L - R) / (y1 - y0)
    o = []

    def text(x, y, s, size=13, fill=grey, anchor='start', weight=400):
        o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

    text(24, 38, f'FlashGold 4h gold test, every year from {C.entry.iloc[0]:%B %Y} to {day(end)}', 21, ink, weight=600)
    text(24, 62, f'{usd(CAPITAL)} start, 0.5% risk per trade, ${COST:.2f} per ounce for each order. No overnight fee included. '
                 'Simulation, not real trades.', 13.5)
    # balance
    b = np.r_[CAPITAL, C.balance]
    t = [C.entry.iloc[0]] + list(C.exit)
    lo, hi = 5000 * np.floor((b.min() - 500) / 5000), 5000 * np.ceil((b.max() + 500) / 5000)
    step = next(s for s in (10_000, 20_000, 50_000, 100_000) if (hi - lo) / s <= 7)
    top, bottom = 128, 432
    py = lambda v: bottom - (v - lo) / (hi - lo) * (bottom - top)
    lines = np.arange(step * np.ceil(lo / step), hi + 1, step)
    text(24, 104, 'Account balance after each closed trade', 14.5, ink, weight=600)
    for v in lines:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="{grid}"/>')
        text(L - 8, py(v) + 4.5, f'${v / 1000:.0f}K', 12.5, anchor='end')
    a, z = no_new_high(C)
    o.append(f'<rect x="{px(a):.1f}" y="{top}" width="{px(z) - px(a):.1f}" height="{bottom - top}" fill="{grey}" opacity="0.07"/>')
    inside = [v for v, s in zip(b, t) if a <= s <= z]
    mid = max((lines[:-1] + lines[1:]) / 2, key=lambda v: max(min(inside) - v, v - max(inside)))    # between two grid lines, far from the curve
    text((px(a) + px(z)) / 2, py(mid) - 4, f'No new high for {(z - a).days / 365.25:.1f} years', 13, ink, 'middle', 500)
    text((px(a) + px(z)) / 2, py(mid) + 14, f'{a:%B %Y} to {z:%B %Y}', 12.5, anchor='middle')
    o.append(f'<polyline points="{" ".join(f"{px(s):.1f},{py(v):.1f}" for s, v in zip(t, b))}" fill="none" stroke="{blue}" '
             'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    o.append(f'<circle cx="{px(t[-1]):.1f}" cy="{py(b[-1]):.1f}" r="5" fill="{blue}" stroke="#ffffff" stroke-width="2"/>')
    text(px(t[-1]) + 11, py(b[-1]) + 5, usd(b[-1]), 14, ink, weight=600)
    # years
    text(24, 480, 'Result of each year, as % of the balance at the start of that year', 14.5, ink, weight=600)
    v = Y['Result %'].to_numpy()
    k = 172 / (max(v.max(), 0) - min(v.min(), 0))
    zero = 526 + max(v.max(), 0) * k
    for y, r in zip(Y.Year, v):
        x, h, s = L + slot * (y - y0 + .5), abs(r) * k, 1 if r > 0 else -1
        w, c = min(11, slot * .29), min(4, h)
        o.append(f'<path d="M{x - w:.1f},{zero:.1f} V{zero - s * (h - c):.1f} Q{x - w:.1f},{zero - s * h:.1f} {x - w + c:.1f},{zero - s * h:.1f} '
                 f'H{x + w - c:.1f} Q{x + w:.1f},{zero - s * h:.1f} {x + w:.1f},{zero - s * (h - c):.1f} V{zero:.1f} Z" fill="{blue if r > 0 else red}"/>')
        text(x, zero - h - 7 if r > 0 else zero + h + 16, pct(r)[:-1], 12.5, ink, 'middle', 500)
        text(x, 746, y, 12, anchor='middle')
    o.append(f'<line x1="{L}" x2="{W - R}" y1="{zero:.1f}" y2="{zero:.1f}" stroke="#9c9c9c"/>')
    for a, z in CHOSEN:
        q0, q1 = px(pd.Timestamp(a)) + 2, px(pd.Timestamp(z)) - 2
        o.append(f'<path d="M{q0:.1f},758 V764 H{q1:.1f} V758" fill="none" stroke="{grey}" stroke-width="1.5"/>')
        text((q0 + q1) / 2, 782, 'Settings chosen here', 12.5, ink, 'middle', 500)
    n_open = int((X.exit_kind == 'end').sum())
    text(24, 818, f'{y0} starts in {C.entry.iloc[0]:%B}. {end.year} ends on {end.day} {end:%B}.'
                  + (' One trade was still open at the end and is not counted.' if n_open else ''), 12.5)
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" font-family="{font}" '
            f'style="font-variant-numeric:tabular-nums"><title>FlashGold 4h gold test: balance and result of each year</title>'
            f'<rect width="{W}" height="{H}" fill="#ffffff"/>\n' + '\n'.join(o) + '\n</svg>\n')


def compare(new, path):
    """Do the trades saved earlier come out again?"""
    if not os.path.exists(path):
        return 'no saved list yet'
    key = ['Side', 'Entry (UTC)', 'Entry price', 'Exit (UTC)', 'Exit price', 'Exit reason', 'Ounces']
    old = pd.read_csv(path)
    m = old.merge(new[key].assign(again=True), on=key, how='left')
    lost = m[m.again.isna()]
    s = f'saved trades found again: {len(old) - len(lost)} of {len(old)}; new trades: {len(new) - len(old) + len(lost)}'
    return s if lost.empty else s + '\nCHANGED (prices or scripts are different now):\n' + lost[key].head(10).to_string(index=False)


def with_block(text, name, body):
    a, b = f'<!-- begin {name}: written by yearly_test.py -->', f'<!-- end {name} -->'
    if text.count(a) != 1 or text.count(b) != 1:
        raise SystemExit(f'README.md: the markers of the block "{name}" are missing')
    return re.sub(re.escape(a) + '.*?' + re.escape(b), lambda _: f'{a}\n{body}\n{b}', text, flags=re.S)


def main():
    p = argparse.ArgumentParser(description='Yearly test of the 4-hour gold setup (see the top of this file).')
    p.add_argument('folder', nargs='?', default=os.path.join(HERE, 'data'))
    p.add_argument('--chart', type=int, metavar='N', help='only the trades of a TradingView chart with N candles')
    p.add_argument('--out', help='with --chart: the CSV file to write')
    p.add_argument('--tick', type=float, default=TICK, help='with --chart: price step of the symbol')
    p.add_argument('--results', default=HERE, help='folder of README.md and results/ (default: the folder of this file)')
    a = p.parse_args()
    if bool(a.chart) != bool(a.out):
        p.error('--chart and --out belong together')
    out, readme = os.path.join(a.results, 'results'), os.path.join(a.results, 'README.md')
    saved = os.path.join(out, 'trades.csv')
    m = load_minutes(a.folder)
    end = pd.Timestamp(int(m['utc'][-1]), unit='s')
    if not a.chart and os.path.exists(saved) and pd.to_datetime(pd.read_csv(saved)['Exit (UTC)']).max() > end:
        raise SystemExit(f'the prices end on {end} UTC, before the last saved trade: run prices.py first. Nothing was changed.')
    write_candles(m, a.folder)
    n = len(pd.read_parquet(os.path.join(a.folder, 'candles', 'XAU_240.parquet'), columns=['t_open']))
    print(f'prices to {end} UTC, {n:,} candles of 4 hours', flush=True)
    for line in holes(m):
        print('  ' + line)
    if a.chart:
        C = closed(run((os.path.join(a.folder, 'candles_tv'), a.chart, a.tick)))
        trade_list(C).to_csv(a.out, index=False)
        print(f'{len(C)} closed trades, {100 * C.pnl.sum() / CAPITAL:+.1f}%, first on {day(C.entry.iloc[0])}: {a.out}')
        return
    with tempfile.TemporaryDirectory(dir=a.folder) as tmp, Pool(min(4, os.cpu_count() or 1), signal.signal, (signal.SIGINT, signal.SIG_IGN)) as pool:
        X, *T = pool.map(run, [(os.path.join(a.folder, name), last, TICK) for name, last in TESTS], chunksize=1)
        np.savez(os.path.join(tmp, 'joined.npz'), **m)
        S = np.array(pool.map(shaken, [(tmp, seed) for seed in range(1, SHAKE_RUNS + 1)], chunksize=1))
    C = closed(X)
    Y, D = year_list(C), trade_list(C)
    page = with_block(open(readme, encoding='utf-8').read(), 'results', results_text(C, Y, X, end, S[:, 0]))
    page = with_block(page, 'tradingview', tradingview_text(T, n, S[:, 1:]))
    picture = chart(C, Y, X, end)
    print(compare(D, saved))
    os.makedirs(out, exist_ok=True)                          # everything is ready: only now write
    D.to_csv(saved, index=False)
    Y.round(2).to_csv(os.path.join(out, 'years.csv'), index=False)
    for path, text in ((os.path.join(out, 'every_year.svg'), picture), (readme, page)):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
    print(f'{len(C)} closed trades, {usd(CAPITAL)} -> {usd(C.balance.iloc[-1])}; README.md and results/ written')


if __name__ == '__main__':
    main()
