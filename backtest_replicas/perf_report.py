"""Performance report by timeframe for every strategy (defaults, normal vs inverted), from out/inv_<s>_<PAIR>_<TF>.json.
Usage: python3 -I perf_report.py > PERFORMANCE_BY_TIMEFRAME.md"""
import json
import math

TFS = ['1', '5', '15', '30', '60', '120', '240']
TFL = {'1': '1m', '5': '5m', '15': '15m', '30': '30m', '60': '1h', '120': '2h', '240': '4h'}
B = 'https://github.com/mreyesllc89-creator/master/blob/claude/exciting-tesla-xk8lqw/'
S = [
    dict(key='xpw', name='XPW Orientation TDI v2.8 (trailing TP)', file='xpw_orientation_tdi_v2.8_strategy_trailtp_FGF.pine', flt='on', unit='%',
         page='XPW_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe',
         money='10% of equity per entry, up to 20 entries open, 10,000 account; trailing TP $2 / $1; filter on.'),
    dict(key='xpw23', name='XPW Orientation TDI v2.8 (S2 / S3 exits)', file='xpw_orientation_tdi_v2.8_strategy_FGF.pine', flt='on', unit='%',
         page='XPW_by_timeframe/README.md#the-other-xpw-file-s2--s3-exits-normal-vs-inverted-by-timeframe',
         money='0.1 unit per entry on a 10,000 account (results in % of 10,000; on BTC below -100% means the account would be gone, margin is not modelled); stop 3 ATR, target 1R, ATR trail; filter on.'),
    dict(key='apex', name='ApexForge Flow Resonance', file='ApexForge_Flow_Resonance_Strategy_FGF.pine', flt='on', unit='%',
         page='ApexForge_HRD_by_timeframe/README.md#apexforge-normal-vs-inverted',
         money='1% of equity per trade (so the figures are small); Reward:Risk 3; filter on.'),
    dict(key='hrd', name='HRD Full Divergence v1.03', file='HRD_Full_Divergence_Strategy_v1_03_FGF.pine', flt='on', unit='%',
         page='ApexForge_HRD_by_timeframe/README.md#hrd-normal-vs-inverted',
         money='risk 1% of equity per trade; stop 2%, take profit 4%, close after 5 candles, hybrid exit; filter on.'),
    dict(key='danny', name='Danny Phantom FX V10.21.1 LiveSafe', file='DannyPhantomFX_V10_21_1_LiveSafe_FGF.pine', flt='on', unit='%',
         page='DannyPhantomFX_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data',
         money='risk 1% of equity on a 2,000 account (-100% = the account could no longer size a trade); "Signal direction" at its default "Inverted (V10 design)"; filter on.'),
    dict(key='gvl', name='GVLiveV2 Polymarket Pre-Candle', file='GVLiveV2_Polymarket_PreCandle_Strategy_FGF.pine', flt='off', unit='%',
         page='GVLiveV2_by_timeframe/README.md#inverted-direction-update-1-results-by-timeframe-on-new-data',
         money='risk 1% of equity on a 100,000 account, at most 50 units (gold is capped at 50 oz, so its percentages are small); filter OFF, as in the file.'),
    dict(key='fgds', name='FlashGold Direction Strategy', file='FlashGold_Direction_Strategy.pine', flt='on', unit='%',
         page='FlashGold_Direction_Strategy_by_timeframe/README.md',
         money='risk 0.5% of equity on a 10,000 account; trade at the start of each filter zone, stop 1 ATR, target 3R; the filter is always on.'),
    dict(key='amvi', name='AMVI Full MTF', file='AMVI_Full_MTF_Strategy_FGF.pine', flt='on', unit='%',
         page='AMVI_by_timeframe/README.md#results-by-timeframe-on-new-data-normal-vs-inverted',
         money='10% of equity per trade (so the figures are small); direction from the filter.'),
    dict(key='fgv5', name='FlashGold v5 (BTCUSD)', file='FlashGold_v5_Strategy_BTCUSD_FGF.pine', flt='on', unit='R',
         page='FlashGold_v5_by_timeframe/README.md',
         money='a fixed 10 units on a 100,000 account with no margin, so results are in R (1R = the $30 stop x 10 units = $300); filter on.'),
    dict(key='trsi', name='Triple RSI Pullback', file='Triple_RSI_Pullback_Strategy_FGF.pine', flt='on', unit='%',
         page='TripleRSI_Pullback_by_timeframe/README.md#normal-vs-inverted-at-the-defaults',
         money='100% of equity per trade on a 10,000 account; buy when RSI(5) is below 30 after three falls, sell when RSI is above 50; no stop or target; filter on.'),
]


def get(r, key):
    for k in (key, key.replace('/', '_'), key.replace('/', '|')):
        if isinstance(r, dict) and k in r:
            return r[k]
    x = r
    for part in key.split('/'):
        x = x[part]
    return x


def bad(x):
    return x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x)))


def v(x, unit):
    if bad(x):
        return 'n/a'
    if unit == 'R':
        return f'{x:+,.0f}R' if abs(x) >= 100 else f'{x:+.1f}R'
    if abs(x) >= 1000:
        return f'{x:+,.0f}%'
    if abs(x) >= 1:
        return f'{x:+.1f}%'
    return f'{x:+.2f}%'


def pf(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return 'n/a'
    if isinstance(x, float) and math.isinf(x):
        return 'no loss'
    return f'{x:.2f}'


def pct(x):
    return 'n/a' if bad(x) else f'{x:.0f}%'


def dd(x):
    return 'n/a' if bad(x) else f'{x:.1f}%'


def cell(s, pair, tf, direction, path, cost):
    d = json.load(open(f'out/inv_{s["key"]}_{pair}_{tf}.json'))
    return get(d['runs'], f'{direction}/{s["flt"]}/{path}/{cost}')


def net(r, s):
    return r['net_r'] if s['unit'] == 'R' else r['net_pct']


def halves(r, s):
    if s['unit'] == 'R':
        return r.get('h1_r'), r.get('h2_r')
    return r.get('h1r_pct'), r.get('h2r_pct')


out = []
P = out.append
P('# Performance report by timeframe')
P('')
P('Every strategy at its own default inputs, on every timeframe from 1m to 4h, **normal** against **inverted** (the Update 1 option "Inverted direction", or the file\'s own "Trade direction: Inverted").')
P('')
P('- **Data.** BTCUSD: Bitstamp, 2024-11-17 to 2026-11-17 (2 years). XAUUSD: Dukascopy, 2017-01-02 to 2018-06-19 (18 months).')
P('- **"Realistic"** = stop, target and trailing checked on 1-minute candles, with costs: gold $0.30 per ounce per round trip, BTC 0.02% per side + $0.20. This is the figure to trust.')
P('- **"TradingView"** = what TradingView\'s Strategy Tester should show with the file\'s own Properties and no Bar Magnifier.')
P('- **Halves** = the trades entered in each half of the window, each half from a fresh start. A real edge should be positive in both.')
P('- **Calibration.** Each strategy\'s inputs were also searched per timeframe, with the direction as an input (2,756,881 backtests). No setting survived on any timeframe (two ApexForge settings and one Triple RSI setting passed the selection rule and were refuted by independent reviews). See [CALIBRATION_SUMMARY.md](CALIBRATION_SUMMARY.md).')
P('- Nothing was compiled or run in TradingView. The results come from Python replicas of each Pine file (two independent builds each, audited; code in [backtest_replicas](backtest_replicas/README.md)).')
P('')
P('## Overview: realistic net result, normal / inverted')
P('')
P('Bold = profitable in both halves (a half shown as +0.00% is positive but under 0.005%). FlashGold v5 is in R; all others in % of the account.')
P('')
P('"No trades": on gold 5m DannyPhantomFX switches to its built-in XAUUSD 5m preset, whose cost filter never passes on this data; on 1h with the filter on, FlashGold v5\'s own signal is the filter\'s 1h signal, and the filter blocks every one of them.')
P('')
for pair, pname in (('BTC', 'BTCUSD'), ('XAU', 'XAUUSD')):
    P(f'### {pname}')
    P('')
    P('| Strategy | ' + ' | '.join(TFL[t] for t in TFS) + ' |')
    P('|---|' + '---|' * len(TFS))
    for s in S:
        cells = []
        for tf in TFS:
            parts = []
            for dr in ('normal', 'inverted'):
                r = cell(s, pair, tf, dr, 'mag', 'ours')
                if r['trades'] == 0:
                    parts.append('no trades')
                    continue
                h1, h2 = halves(r, s)
                txt = v(net(r, s), s['unit'])
                if not bad(h1) and not bad(h2) and h1 > 0 and h2 > 0:
                    txt = f'**{txt}**'
                parts.append(txt)
            cells.append(' / '.join(parts) if parts[0] != parts[-1] or parts[0] != 'no trades' else 'no trades')
        P(f"| [{s['name']}]({s['page']}) | " + ' | '.join(cells) + ' |')
    P('')

P('## By strategy')
P('')
for s in S:
    P(f"### {s['name']}")
    P('')
    P(f"File: [`{s['file']}`]({s['file']}). Defaults: {s['money']} Full page: [{s['page'].split('#')[0]}]({s['page']}).")
    P('')
    for pair, pname in (('BTC', 'BTCUSD'), ('XAU', 'XAUUSD')):
        P(f'#### {pname}')
        P('')
        if s['unit'] == 'R':
            P('| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | TradingView net N / I |')
            P('|---|---|---|---|---|---|---|---|')
        else:
            P('| TF | Trades N / I | Realistic net N / I | Halves normal | Halves inverted | PF N / I | Win % N / I | Max drawdown N / I | TradingView net N / I |')
            P('|---|---|---|---|---|---|---|---|---|')
        for tf in TFS:
            rn, ri = cell(s, pair, tf, 'normal', 'mag', 'ours'), cell(s, pair, tf, 'inverted', 'mag', 'ours')
            tn, ti = cell(s, pair, tf, 'normal', 'tv', 'script'), cell(s, pair, tf, 'inverted', 'tv', 'script')
            if rn['trades'] == 0 and ri['trades'] == 0 and tn['trades'] == 0 and ti['trades'] == 0:
                P(f"| {TFL[tf]} | 0 / 0 | no trades | | | | | " + ('' if s['unit'] == 'R' else '| ') + '|')
                continue
            hn, hi = halves(rn, s), halves(ri, s)
            u = s['unit']
            row = [TFL[tf], f"{rn['trades']:,} / {ri['trades']:,}", f"{v(net(rn, s), u)} / {v(net(ri, s), u)}",
                   f"{v(hn[0], u)} / {v(hn[1], u)}", f"{v(hi[0], u)} / {v(hi[1], u)}",
                   f"{pf(rn.get('pf'))} / {pf(ri.get('pf'))}", f"{pct(rn.get('win_pct'))} / {pct(ri.get('win_pct'))}"]
            if u != 'R':
                row.append(f"{dd(rn.get('max_dd_pct'))} / {dd(ri.get('max_dd_pct'))}")
            row.append(f"{v(net(tn, s), u)} / {v(net(ti, s), u)}")
            P('| ' + ' | '.join(row) + ' |')
        P('')
print('\n'.join(out))
