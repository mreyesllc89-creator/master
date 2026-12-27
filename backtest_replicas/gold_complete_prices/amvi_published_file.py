"""The published AMVI gold 15m file with its own inputs, and the same trades at the size of its risk-sized copies.
usage: amvi_published_file.py WORKDIR

AMVI_by_timeframe/AMVI_FGF_XAUUSD_15m.pine trades 10% of equity. The files ending in _risk_sized trade more: "S3. Sizing" at its
defaults is 1% of equity lost at the stop (1 x ATR), at most 50 oz, at most what 1% margin allows, rounded down to 0.001 oz.
The size never changes a trade's prices, so the copies are the trades of the replica (amvi.py) replayed at that size."""
import math, os, sys
W = sys.argv[1]; os.chdir(W); sys.path.insert(0, W)
import amvi as M

INPUTS = dict(fastATRPeriod=7, slowATRPeriod=100, candleRangePeriod=20, highVolThreshold=60.0, minConfluence=1,
              en1s=False, en5s=False, en15s=False, en30s=False, en45s=False, en1=False, en5=False, en15=True, en30=False, en60=True,
              en240=True, enD=False, slMult=1.0, tpMult=0.0, useVolExit=False, fgfLvMode='Signal close', fgfBandAtr=0.5,
              fgfUseBurst=False, fgfAnyCombo=True, fgfMinAligned=0)
VIEWS = dict(ours=('mag', 'ours'), tradingview=('tv', 'tv'), stressed=('mag', 'stress'))      # fills, costs
ACCOUNT = 10000.0


def replay(P, t, cost, risk_sized):
    """Result in % of the account, and the size of the first order. Slippage is already in the replica's fill prices."""
    fixed, pct, _ = M.COSTS[cost]['XAU']; cash, last, first = ACCOUNT, None, None
    for r in t.itertuples():
        close = P['close'][r.sig_bar - P['w0']]; equity = cash
        if last:                                                    # the trade before this one: still open (a reversal) or closed by now
            equity += last['side'] * last['qty'] * (close - last['entry']) - last['entry_cost'] if last['exit_bar'] > r.sig_bar else last['pnl']
            cash += last['pnl']
        qty = 0.10 * equity / close
        if risk_sized:                                              # f_qty() of the Pine file
            qty = min(equity * 0.01 / r.atr, 50.0, equity / (close * 0.01)); qty = math.floor(qty / 0.001 + 1e-9) * 0.001
        entry_cost = qty * (fixed + pct * r.entry_px); exit_cost = qty * (fixed + pct * r.exit_px)
        last = dict(side=r.dir, qty=qty, entry=r.entry_px, entry_cost=entry_cost, exit_bar=r.exit_bar, pnl=r.dir * qty * (r.exit_px - r.entry_px) - entry_cost - exit_cost)
        first = first or qty
    return (cash + last['pnl']) / ACCOUNT * 100 - 100, first


for name, direction in (('Inverted (as published)', 'Inverted'), ('Follow the filter', 'Follow the filter')):
    P = M.prepare('XAU', '15', dict(INPUTS, amviTradeDir=direction)); s, sized = {}, {}
    for view, (path, cost) in VIEWS.items():
        run = M.simulate(P, dict(path=path, cost=cost)); t = M.trades(P, run); s[view] = M.summary(P, run)
        same, small = replay(P, t, cost, False); assert abs(same - s[view]['net_pct']) < 1e-6, 'the replay does not match the replica'
        sized[view], first = replay(P, t, cost, True)
    a = s['ours']
    print(f"{name}: {a['trades']} trades | 10% of equity: {a['net_pct']:+.2f}% (halves {a['h1r_pct']:+.2f}% / {a['h2r_pct']:+.2f}%), as TradingView shows {s['tradingview']['net_pct']:+.2f}%, "
          f"stressed costs {s['stressed']['net_pct']:+.2f}% | risk-sized: {sized['ours']:+.1f}%, as TradingView shows {sized['tradingview']:+.1f}%, first order {first:.1f} oz instead of {small:.2f} oz")
