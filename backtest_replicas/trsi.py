"""Triple RSI Pullback FGF [Update 1] (key `trsi`): CANONICAL Python replica (stage 3 of REPLICA_SPEC.md,
brief SPEC_trsi.md, reconciliation reconcile_trsi.md, interpretations and limits trsi_notes.md).

Implementation B (trsi_b.py) after reconciliation with the independent implementation A (trsi_a.py): the
two agree on every trade and every summary field of all 560 compared cases (BTC / XAU, charts 1, 5, 15, 60,
240, full windows; 706,000 trades; the only float difference is the association of the two costs in `pnl`,
below 3e-14 $).
Taken from A: the literal two-`if` decision function `decide`, the `entry_cost` / `exit_cost` columns and
`pnl = pnl_gross - entry cost - exit cost` in that order. Added here: exit keys given to prepare are the
defaults of simulate(P); small caches for prepare reuse (RSI, MA, filter permissions); the 1-minute sub-bar
helpers of the 'mag' path.

Ground truth: /home/user/master/Triple_RSI_Pullback_Strategy_FGF.pine (HEAD, Pine v6, Update 1 built in;
Lnnn below are its line numbers). The unfused original: /home/user/master/Triple_RSI_Pullback_Strategy.pine.

    prepare(pair, chart_tf, params=None) -> P     RSI, trend MA, longCond, filter buyOk (fgf.fgf_permissions)
    simulate(P, x=None, sub=None) -> R            orders / fills at the bar close (numba kernel)
    trades(P, R) -> DataFrame                     one row per entry fill (dir = REAL side)
    summary(P, R) -> dict
    run(pair, chart_tf, params=None) -> (trades, summary)     one dict, split between prepare and simulate
    decide(pos, inv, long_cond, buy_ok, exit_cond)            the script run of one bar (L707-716)
    sub_bars / get_sub / fake_sub_bars            the 1-minute sub-bars of the window ('mag' checks)

The script (L696-726), one run per chart bar at its close (calc_on_every_tick and calc_on_order_fills off),
orders filled at THAT close (process_orders_on_close=true):
    r  = ta.rsi(close, rsiLen) ; ma = useEma ? ta.ema(close, maLen) : ta.sma(close, maLen)
    longCond = r < entryLvl and r < r[1] < r[2] < r[3] and r[3] < priorLvl and close > ma
    exitCond = r > exitLvl
    posN = trsiInv ? -position_size : position_size
    if longCond and fgfBuyOk and posN == 0 : strategy.entry(trsiInv ? "Short" : "Long", side)
    if exitCond and posN > 0               : strategy.close(that id)
Sizing: 100 % of strategy.equity / close rounded DOWN to the lot step (Q3: BTC 0.000001, XAU 1 unit), initial
capital 10,000, commission 0.01 % per fill (cost 'tv'), no slippage, margin 0 (no margin check, no margin call).

prepare params: rsiLen, maLen, useEma, entryLvl, priorLvl, every fgf* input of the filter block (fgfOn default
True), display inputs (ignored), controls start / end (window by t_close; default the pair's window) and
rsiFlat ('float' default | 'exact', Q8). ORDER / EXIT keys given to prepare are kept as the defaults of
simulate(P) (x overrides them).
simulate x: exitLvl (50), trsiInv / alias inv (False; both given and different raises), path ('tv' | 'mag'),
cost ('tv' | 'ours' | 'stress'), qtyStep (None = Q3 lot step, 0 = no rounding, > 0 = that step).

path 'mag' (Bar Magnifier, SWEEP_AH_SPEC section 2): every exit PRICE order walks the 1-minute sub-bars, stop /
limit entries fill along them, market orders / strategy.close / the script's run stay on the chart bar. This
script places no price order at all (no stop, limit, trailing, strategy.exit): its two orders are market
orders placed at the bar close and filled at that close. So 'mag' runs the same kernel as 'tv' and gives the
same result for every input, every chart and every "Check price on" mode (trsi_notes.md section 4). With
`sub` (a sub-bar table from get_sub / fake_sub_bars) simulate first checks that the table covers the window
bars and that each chart bar's close (the fill price of its on-close orders) is the close of its last
1-minute sub-bar, and raises otherwise.

Run as a script for a quick summary of BTC 60 / XAU 60:  python3 -I trsi.py
"""
import math
import os
import sys
import time as _time

import numpy as np
import pandas as pd
from numba import njit

W = os.path.dirname(os.path.abspath(__file__))
if W not in sys.path:
    sys.path.insert(0, W)
import fgf  # noqa: E402  (the verified direction filter, never reimplemented here; also its bar reader)

INITIAL_CAPITAL = 10000.0          # strategy(initial_capital=10000)
MINTICK = 0.01                     # syminfo.mintick, both pairs (only the 'stress' tick uses it)
POINTVALUE = 1.0                   # syminfo.pointvalue, both pairs
WINDOWS = {'BTC': (1731801600, 1794873600), 'XAU': (1483315200, 1529366400)}
LOT_STEP = {'BTC': 0.000001, 'XAU': 1.0}          # assumption Q3

KINDS = ['', 'rsi', 'end']
K_RSI, K_END = 1, 2

# cost per fill per unit = fixed + frac * price
COSTS = {
    'tv': {'BTC': (0.0, 0.0001), 'XAU': (0.0, 0.0001)},          # the strategy() call: 0.01 % per fill, no slippage
    'ours': {'BTC': (0.10, 0.0002), 'XAU': (0.15, 0.0)},
    'stress': {'BTC': (0.11, 0.00035), 'XAU': (0.26, 0.0)},     # + the stress tick (0.01 per fill) as a cost
}
PATHS = ('tv', 'mag')

SIG_DEFAULTS = dict(rsiLen=5, maLen=200, useEma=False, entryLvl=30.0, priorLvl=60.0)
CTRL_DEFAULTS = dict(start=None, end=None, rsiFlat='float')
X_DEFAULTS = dict(exitLvl=50.0, trsiInv=False, path='tv', cost='tv', qtyStep=None)
DEFAULTS = dict(SIG_DEFAULTS)
DEFAULTS.update({k: v for k, v in fgf.DEFAULTS.items()})
DEFAULTS.update(X_DEFAULTS)
DEFAULTS.update(CTRL_DEFAULTS)

DISPLAY_KEYS = set(fgf._DISPLAY_KEYS)
X_KEYS = set(X_DEFAULTS) | {'inv'}


# ----------------------------------------------------------------------------------------------
# Indicators (numba)
# ----------------------------------------------------------------------------------------------
@njit(cache=True)
def _rsi(close, L, exact):
    """ta.rsi(close, L) (SPEC_trsi 4.1, Q6): u = max(c - c[1], 0), d = max(c[1] - c, 0); RMA seeded at row L
    with the mean of rows 1..L (summed in row order, then / L), then alpha * x + (1 - alpha) * prev, alpha = 1/L;
    r = 100 if dn == 0, else 0 if up == 0, else 100 - 100 / (1 + up / dn); na before row L.
    exact: on rows i > L with close[i] == close[i-1], r[i] = r[i-1] (Q8 control; up / dn still updated)."""
    n = close.shape[0]
    r = np.full(n, np.nan)
    if n <= L:
        return r
    su = 0.0
    sd = 0.0
    for i in range(1, L + 1):
        su += max(close[i] - close[i - 1], 0.0)
        sd += max(close[i - 1] - close[i], 0.0)
    up = su / L
    dn = sd / L
    alpha = 1.0 / L
    if dn == 0.0:
        r[L] = 100.0
    elif up == 0.0:
        r[L] = 0.0
    else:
        r[L] = 100.0 - 100.0 / (1.0 + up / dn)
    for i in range(L + 1, n):
        u = max(close[i] - close[i - 1], 0.0)
        d = max(close[i - 1] - close[i], 0.0)
        up = alpha * u + (1.0 - alpha) * up
        dn = alpha * d + (1.0 - alpha) * dn
        if exact and close[i] == close[i - 1]:
            r[i] = r[i - 1]
        elif dn == 0.0:
            r[i] = 100.0
        elif up == 0.0:
            r[i] = 0.0
        else:
            r[i] = 100.0 - 100.0 / (1.0 + up / dn)
    return r


@njit(cache=True)
def _sma_rows(close, L, a, b):
    """ta.sma(close, L) on rows a..b-1: a fresh sum oldest to newest / L; na for rows < L - 1 (Q7)."""
    out = np.full(b - a, np.nan)
    for i in range(a, b):
        if i < L - 1:
            continue
        s = 0.0
        for k in range(i - L + 1, i + 1):
            s += close[k]
        out[i - a] = s / L
    return out


@njit(cache=True)
def _ema(close, L):
    """ta.ema(close, L): seeded with the first value, alpha = 2 / (L + 1) (Q7)."""
    n = close.shape[0]
    out = np.empty(n)
    if n == 0:
        return out
    alpha = 2.0 / (L + 1)
    e = close[0]
    out[0] = e
    for i in range(1, n):
        e = alpha * close[i] + (1.0 - alpha) * e
        out[i] = e
    return out


@njit(cache=True)
def _conditions(r, close, ma, entry_lvl, prior_lvl, a, b):
    """longCond (L700-701) on rows a..b-1 (r, close: whole file; ma: rows a..b-1). Comparisons with na are
    false (Q9). Also the smallest of the three falls of down3 where down3 holds (diagnostic for Q8)."""
    m = b - a
    lc = np.zeros(m, np.bool_)
    minfall = np.full(m, np.nan)
    for i in range(a, b):
        if i < 3:
            continue
        r0 = r[i]
        r1 = r[i - 1]
        r2 = r[i - 2]
        r3 = r[i - 3]
        down3 = (r0 < r1) and (r1 < r2) and (r2 < r3)
        c = (r0 < entry_lvl) and down3 and (r3 < prior_lvl) and (close[i] > ma[i - a])
        lc[i - a] = c
        if down3:
            minfall[i - a] = min(r1 - r0, min(r2 - r1, r3 - r2))
    return lc, minfall


# ----------------------------------------------------------------------------------------------
# params
# ----------------------------------------------------------------------------------------------
def _check_keys(params):
    for k in (params or {}):
        if k in SIG_DEFAULTS or k in CTRL_DEFAULTS or k in X_KEYS or k in DISPLAY_KEYS or k in fgf.DEFAULTS:
            continue
        raise ValueError('unknown parameter %r (signal inputs, fgf* filter inputs, display inputs, start / end / '
                         'rsiFlat, or the order / exit keys %s)' % (k, sorted(X_KEYS)))


def _as_bool(k, v):
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)) and v in (0, 1):
        return bool(v)
    raise ValueError('%s=%r is not a bool' % (k, v))


def _as_int_min1(k, v):
    if isinstance(v, (bool, np.bool_)) or float(v) != int(v) or int(v) < 1:
        raise ValueError('%s=%r: int, Pine minval 1' % (k, v))
    return int(v)


def _sig_params(params):
    _check_keys(params)
    p = dict(SIG_DEFAULTS)
    p.update(CTRL_DEFAULTS)
    fp = {}
    xd = {}
    for k, v in (params or {}).items():
        if k in SIG_DEFAULTS or k in CTRL_DEFAULTS:
            p[k] = v
        elif k in fgf.DEFAULTS:
            fp[k] = v
        elif k in X_KEYS:
            xd[k] = v
    p['rsiLen'] = _as_int_min1('rsiLen', p['rsiLen'])
    p['maLen'] = _as_int_min1('maLen', p['maLen'])
    p['useEma'] = _as_bool('useEma', p['useEma'])
    p['entryLvl'] = float(p['entryLvl'])
    p['priorLvl'] = float(p['priorLvl'])
    if p['rsiFlat'] not in ('float', 'exact'):
        raise ValueError("rsiFlat=%r is not 'float' or 'exact'" % (p['rsiFlat'],))
    F = fgf._params(fp)          # validates the filter inputs (options, minval) and fills fgf.DEFAULTS
    if xd:
        _x_params(xd, 'BTC')     # validate the exit defaults now
    return p, F, xd


def _norm_inv(x):
    """x with the alias inv folded into trsiInv (both given and different raises)."""
    x = dict(x or {})
    if 'inv' in x and 'trsiInv' in x and bool(x['inv']) != bool(x['trsiInv']):
        raise ValueError('inv and trsiInv disagree')
    if 'inv' in x:
        x['trsiInv'] = x.pop('inv')
    return x


def _x_params(x, pair, base=None):
    x = _norm_inv(x)
    for k in x:
        if k not in X_KEYS:
            raise ValueError('unknown order / exit parameter %r (signal inputs go to prepare)' % (k,))
    X = dict(X_DEFAULTS)
    X.update(_norm_inv(base))
    X.update(x)
    X['exitLvl'] = float(X['exitLvl'])
    X['trsiInv'] = _as_bool('trsiInv', X['trsiInv'])
    if X['path'] not in PATHS:
        raise ValueError('path=%r is not one of %s' % (X['path'], PATHS))
    if X['cost'] not in COSTS:
        raise ValueError('cost=%r is not one of %s' % (X['cost'], tuple(COSTS)))
    if X['qtyStep'] is None:
        step = LOT_STEP[pair]
    else:
        step = float(X['qtyStep'])
        if not step >= 0.0:
            raise ValueError('qtyStep must be None, 0 or > 0')
    X['step'] = step
    X['fixed'], X['frac'] = COSTS[X['cost']][pair]
    return X


def split_params(params):
    """One dict (run) -> (prepare params, simulate params)."""
    params = dict(params or {})
    _check_keys(params)
    x = {k: v for k, v in params.items() if k in X_KEYS}
    p = {k: v for k, v in params.items() if k not in X_KEYS}
    return p, x


# ----------------------------------------------------------------------------------------------
# prepare
# ----------------------------------------------------------------------------------------------
_CACHE = {'rsi': {}, 'ma': {}, 'perm': {}}
_CACHE_MAX = {'rsi': 8, 'ma': 16, 'perm': 16}


def _cached(kind, key, fn):
    c = _CACHE[kind]
    v = c.get(key)
    if v is None:
        v = fn()
        if len(c) >= _CACHE_MAX[kind]:
            c.pop(next(iter(c)))
        c[key] = v
    return v


def clear_cache():
    for c in _CACHE.values():
        c.clear()


def prepare(pair, chart_tf, params=None):
    """Signals and gates (everything that does not depend on the ORDER / EXIT inputs). See the module doc."""
    pair = str(pair).upper()
    if pair not in WINDOWS:
        raise ValueError('pair %r is not BTC or XAU' % (pair,))
    tf = str(chart_tf)
    p, F, xd = _sig_params(params)
    start = WINDOWS[pair][0] if p['start'] is None else int(p['start'])
    end = WINDOWS[pair][1] if p['end'] is None else int(p['end'])
    b = fgf._bars(pair, tf, ('open', 'high', 'low', 'close', 't_open', 't_close'))
    if b is None:
        raise ValueError('no data for chart timeframe %r (seconds charts cannot be reproduced)' % (tf,))
    close = np.ascontiguousarray(b['close'], dtype=np.float64)
    tcl = np.asarray(b['t_close'], dtype=np.int64)
    w0 = int(np.searchsorted(tcl, start, side='left'))
    w1 = int(np.searchsorted(tcl, end, side='right'))
    n = w1 - w0
    if n <= 0:
        raise ValueError('empty window')
    exact = p['rsiFlat'] == 'exact'
    nrow = close.shape[0]
    r_all = _cached('rsi', (pair, tf, nrow, p['rsiLen'], exact), lambda: _rsi(close, p['rsiLen'], exact))
    if p['useEma']:
        ma = _cached('ma', (pair, tf, nrow, 'ema', p['maLen'], w0, w1),
                     lambda: _ema(close, p['maLen'])[w0:w1].copy())
    else:
        ma = _cached('ma', (pair, tf, nrow, 'sma', p['maLen'], w0, w1),
                     lambda: _sma_rows(close, p['maLen'], w0, w1))
    lc, minfall = _conditions(r_all, close, ma, p['entryLvl'], p['priorLvl'], w0, w1)
    if F['fgfOn']:
        def _perm():
            perm = fgf.fgf_permissions(pair, tf, start, end, F)
            if len(perm) != n or not np.array_equal(perm['t_close'].to_numpy(), tcl[w0:w1]):
                raise RuntimeError('filter rows do not match the window rows')
            return np.ascontiguousarray(perm['buyOk'].to_numpy(), dtype=np.bool_)
        fkey = (pair, tf, start, end) + tuple(sorted((k, repr(v)) for k, v in F.items()))
        buy_ok = _cached('perm', fkey, _perm)
    else:
        buy_ok = np.ones(n, np.bool_)            # fgfBuyOk = not fgfOn or (...) (L506)
    tcw = tcl[w0:w1].copy()
    mid = start + (end - start) // 2
    mid_j = int(np.searchsorted(tcw, mid, side='right')) - 1
    P = dict(
        pair=pair, tf=tf, start=start, end=end, w0=w0, w1=w1, n=n, mid=mid, mid_j=mid_j,
        t_close=tcw, t_open=np.asarray(b['t_open'], dtype=np.int64)[w0:w1].copy(),
        open=np.ascontiguousarray(b['open'][w0:w1]), high=np.ascontiguousarray(b['high'][w0:w1]),
        low=np.ascontiguousarray(b['low'][w0:w1]),
        close=np.ascontiguousarray(close[w0:w1]), r=np.ascontiguousarray(r_all[w0:w1]),
        r_prev=np.ascontiguousarray(r_all[max(w0 - 3, 0):w1]), ma=ma, long_cond=lc, buy_ok=buy_ok,
        minfall=minfall, params=p, fgf_params=F, rsiFlat=p['rsiFlat'], x_defaults=dict(xd),
        lot_step=LOT_STEP[pair],
        sig_bars=int(lc.sum()), sig_bars_ok=int((lc & buy_ok).sum()),
        ulp_sig=int((lc & (minfall < 1e-9)).sum()),
    )
    return P


# ----------------------------------------------------------------------------------------------
# the script run and the broker (numba)
# ----------------------------------------------------------------------------------------------
@njit(cache=True)
def decide(pos, inv, long_cond, buy_ok, exit_cond):
    """The run of one bar (L707-716), from strategy.position_size = pos (signed, REAL, before this run's fill).
    Returns (enter, close, side): enter = strategy.entry placed (L713), close = strategy.close placed (L715),
    side = the entry order's side (+1 long, -1 short; L714). The Pine has two independent ifs; flat and
    posN > 0 exclude each other, so at most one order is placed per run."""
    pos_n = -pos if inv else pos               # L707 trsiPosN
    flat = pos_n == 0.0                        # L708 trsiFlat
    go = long_cond and buy_ok                  # L709 trsiGo (the normal-frame gate fgfBuyOk)
    enter = go and flat                        # L713
    close = exit_cond and pos_n > 0.0          # L715
    side = -1 if inv else 1                    # L714 trsiInv ? strategy.short : strategy.long
    return enter, close, side


@njit(cache=True)
def _kernel(close, r, long_cond, buy_ok, exit_lvl, inv, step, fixed, frac, init, mid_j):
    n = close.shape[0]
    cap = n // 2 + 2
    t_dir = np.zeros(cap, np.int64)
    t_ek = np.zeros(cap, np.int64)
    t_xk = np.zeros(cap, np.int64)
    t_epx = np.zeros(cap)
    t_xpx = np.zeros(cap)
    t_qty = np.zeros(cap)
    t_kind = np.zeros(cap, np.int64)
    t_gross = np.zeros(cap)
    t_ecost = np.zeros(cap)
    t_xcost = np.zeros(cap)
    t_eqb = np.zeros(cap)
    eq = np.empty(n)
    inpos = np.zeros(n, np.bool_)
    cash = init
    d = 0                   # real side of the open trade (0 flat)
    qty = 0.0
    epx = 0.0
    ek = 0
    ecost = 0.0
    eqb = 0.0
    nt = 0
    raw_l = 0
    blk_l = 0
    zero_q = 0
    eq_le0 = 0
    peak = init
    dd = 0.0
    dd_abs = 0.0
    for j in range(n):
        c = close[j]
        # step A: the script run at the close of bar j, with the position left by bar j-1
        pos = d * qty
        exit_c = r[j] > exit_lvl                                  # L702 exitCond (na -> false)
        enter, do_close, side = decide(pos, inv, long_cond[j], buy_ok[j], exit_c)
        pos_n = -pos if inv else pos
        if long_cond[j] and pos_n == 0.0:         # FGD counters (L719-724): normal frame, before the fill
            raw_l += 1
            if not buy_ok[j]:
                blk_l += 1
        # step B: the order of this run fills at this close (never both: decide)
        if enter:
            q = cash * 100.0 / 100.0 / c                         # 100 % of strategy.equity (flat: the cash)
            if step > 0.0:
                q = math.floor(q / step + 1e-9) * step           # Q3: down to the lot step
            if q > 0.0:
                d = side
                qty = q
                epx = c
                ek = j
                eqb = cash
                ecost = q * (fixed + frac * c)
                cash -= ecost
            else:
                zero_q += 1                                      # Q11: nothing placed
        elif do_close and d != 0:
            g = d * qty * (c - epx)
            xc = qty * (fixed + frac * c)
            cash += g - xc
            t_dir[nt] = d
            t_ek[nt] = ek
            t_xk[nt] = j
            t_epx[nt] = epx
            t_xpx[nt] = c
            t_qty[nt] = qty
            t_kind[nt] = 1
            t_gross[nt] = g
            t_ecost[nt] = ecost
            t_xcost[nt] = xc
            t_eqb[nt] = eqb
            nt += 1
            d = 0
            qty = 0.0
        if j == n - 1 and d != 0:                 # Q10: window end, close at the last close ('end')
            g = d * qty * (c - epx)
            xc = qty * (fixed + frac * c)
            cash += g - xc
            t_dir[nt] = d
            t_ek[nt] = ek
            t_xk[nt] = j
            t_epx[nt] = epx
            t_xpx[nt] = c
            t_qty[nt] = qty
            t_kind[nt] = 2
            t_gross[nt] = g
            t_ecost[nt] = ecost
            t_xcost[nt] = xc
            t_eqb[nt] = eqb
            nt += 1
            d = 0
            qty = 0.0
        # step C: bar-close equity
        if d != 0:
            e = cash + d * qty * (c - epx)
            inpos[j] = True
        else:
            e = cash
        eq[j] = e
        if e <= 0.0:
            eq_le0 += 1
        if e > peak:
            peak = e
        x = (peak - e) / peak
        if x > dd:
            dd = x
        if peak - e > dd_abs:
            dd_abs = peak - e
    eq_mid = eq[mid_j] if mid_j >= 0 else init
    final = eq[n - 1] if n > 0 else init
    expo = 0
    for j in range(n):
        if inpos[j]:
            expo += 1
    stats = np.array([final, eq_mid, dd, dd_abs, float(expo), float(raw_l), float(blk_l),
                      float(zero_q), float(eq_le0)])
    return (t_dir[:nt].copy(), t_ek[:nt].copy(), t_xk[:nt].copy(), t_epx[:nt].copy(), t_xpx[:nt].copy(),
            t_qty[:nt].copy(), t_kind[:nt].copy(), t_gross[:nt].copy(), t_ecost[:nt].copy(),
            t_xcost[:nt].copy(), t_eqb[:nt].copy(), eq, inpos, stats)


# ----------------------------------------------------------------------------------------------
# the 1-minute sub-bars of the chart bars (path 'mag' checks)
# ----------------------------------------------------------------------------------------------
def sub_bars(pair, chart_tf, w0, w1, check=True):
    """The 1-minute sub-bars of the chart rows w0..w1-1 of data/<pair>_<chart_tf>.parquet: the rows of
    data/<pair>_1.parquet with t_open in [chart t_open, chart t_close). Returns (ptr, o, h, l, c, t_open): ptr
    int64 (n + 1); the sub-bars of window bar k are the rows [ptr[k], ptr[k+1]). With check, every chart bar has
    at least one sub-bar and its OHLC equals the sub-bars' first open / highest high / lowest low / last close."""
    b = fgf._bars(pair, str(chart_tf))
    m = fgf._bars(pair, '1')
    bo = b['t_open'][w0:w1]
    bc = b['t_close'][w0:w1]
    s = np.searchsorted(m['t_open'], bo, side='left')
    e = np.searchsorted(m['t_open'], bc, side='left')
    ln = (e - s).astype(np.int64)
    ptr = np.zeros(len(bo) + 1, np.int64)
    np.cumsum(ln, out=ptr[1:])
    if len(bo) and (ln <= 0).any():
        raise ValueError('%s %s: %d chart bars without 1-minute sub-bars' % (pair, chart_tf, int((ln <= 0).sum())))
    if len(bo) > 1 and (s[1:] < e[:-1]).any():
        raise ValueError('%s %s: chart bars share 1-minute sub-bars' % (pair, chart_tf))
    idx = np.repeat(s - ptr[:-1], ln) + np.arange(int(ptr[-1]), dtype=np.int64)
    ca = np.ascontiguousarray
    so, sh, sl, sc = ca(m['open'][idx]), ca(m['high'][idx]), ca(m['low'][idx]), ca(m['close'][idx])
    st = ca(m['t_open'][idx])
    if check and len(bo):
        a = ptr[:-1]
        ok = ((so[a] == b['open'][w0:w1]) & (sc[ptr[1:] - 1] == b['close'][w0:w1])
              & (np.maximum.reduceat(sh, a) == b['high'][w0:w1])
              & (np.minimum.reduceat(sl, a) == b['low'][w0:w1]))
        if not ok.all():
            raise ValueError('%s %s: %d chart bars differ from their sub-bars' % (pair, chart_tf, int((~ok).sum())))
    return ptr, so, sh, sl, sc, st


_SUB = {}


def get_sub(P):
    """The sub-bar table of P's window: built and checked once per (pair, tf, window), kept in P['sub']."""
    if P.get('sub') is None:
        key = (P['pair'], P['tf'], int(P['w0']), int(P['w1']))
        if key not in _SUB:
            if len(_SUB) >= 2:
                _SUB.clear()
            _SUB[key] = sub_bars(P['pair'], P['tf'], P['w0'], P['w1'])
        P['sub'] = _SUB[key]
    return P['sub']


def fake_sub_bars(P):
    """One sub-bar per chart bar, equal to the bar (tests: 'mag' on it == 'tv')."""
    n = P['n']
    return (np.arange(n + 1, dtype=np.int64), P['open'], P['high'], P['low'], P['close'], P['t_open'])


def _check_sub(P, sub):
    ptr, so, sh, sl, sc, st = sub
    n = P['n']
    if len(ptr) != n + 1 or int(ptr[0]) != 0 or int(ptr[-1]) != len(sc) or (np.diff(ptr) <= 0).any():
        raise ValueError("path 'mag': the sub-bar table does not cover the window's %d chart bars" % n)
    if not np.array_equal(sc[ptr[1:] - 1], P['close']):
        raise ValueError("path 'mag': a chart bar's close (its on-close fill price) is not its last sub-bar's close")
    # every sub-bar inside its chart bar (a chart bar's first minute can be missing: no trade in that minute,
    # e.g. 111 of 17,518 BTC 60 window bars; the chart bar keeps its grid open time)
    if (st[ptr[:-1]] < P['t_open']).any() or (st[ptr[1:] - 1] >= P['t_close']).any():
        raise ValueError("path 'mag': a sub-bar lies outside its chart bar")


# ----------------------------------------------------------------------------------------------
# simulate / trades / summary / run
# ----------------------------------------------------------------------------------------------
def simulate(P, x=None, sub=None):
    """Orders and fills (see the module doc). x: exitLvl, trsiInv (alias inv), path, cost, qtyStep; the
    defaults are the Pine's, or the order / exit keys given to prepare (x overrides them). sub: on path 'mag',
    a sub-bar table to check against the chart bars first (get_sub / fake_sub_bars)."""
    X = _x_params(x, P['pair'], P.get('x_defaults'))
    if X['path'] == 'mag' and sub is not None:
        _check_sub(P, sub)
    # 'mag' == 'tv': no price order exists, every fill is at a chart-bar close (module doc)
    out = _kernel(P['close'], P['r'], P['long_cond'], P['buy_ok'], float(X['exitLvl']), bool(X['trsiInv']),
                  float(X['step']), float(X['fixed']), float(X['frac']), float(INITIAL_CAPITAL), int(P['mid_j']))
    keys = ('dir', 'ek', 'xk', 'epx', 'xpx', 'qty', 'kind', 'gross', 'ecost', 'xcost', 'eqb', 'eq',
            'inpos', 'stats')
    R = dict(zip(keys, out))
    R['X'] = X
    return R


def trades(P, R):
    w0 = P['w0']
    tc = P['t_close']
    ek = R['ek']
    xk = R['xk']
    d = R['dir']
    inv = R['X']['trsiInv']
    kind = R['kind']
    pnl = R['gross'] - R['ecost'] - R['xcost']                # pnl_gross - entry cost - exit cost
    ecom = np.where(d > 0, 'Triple RSI BUY', 'Triple RSI SELL (inverted)')
    xcom = np.where(kind == K_END, 'end', np.where(d > 0, 'Triple RSI exit long', 'Triple RSI exit short'))
    return pd.DataFrame({
        'dir': d.astype(np.int64),
        'sig': (-d if inv else d).astype(np.int64),
        'sig_bar': ek + w0,
        'entry_bar': ek + w0,
        'exit_bar': xk + w0,
        'entry_time': tc[ek],
        'exit_time': tc[xk],
        'entry_px': R['epx'],
        'qty': R['qty'],
        'exit_px': R['xpx'],
        'exit_kind': [KINDS[k] for k in kind],
        'pnl': pnl,
        'pnl_gross': R['gross'],
        'costs': R['ecost'] + R['xcost'],
        'entry_cost': R['ecost'],
        'exit_cost': R['xcost'],
        'eq_before': R['eqb'],
        'r_entry': P['r'][ek],
        'r_exit': P['r'][xk],
        'entry_comment': ecom,
        'exit_comment': xcom,
    })


def summary(P, R):
    init = INITIAL_CAPITAL
    X = R['X']
    st = R['stats']
    pnl = R['gross'] - R['ecost'] - R['xcost']
    final = float(st[0])
    eq_mid = float(st[1])
    gp = float(pnl[pnl > 0].sum())
    gl = float(-pnl[pnl < 0].sum())
    nt = len(pnl)
    d = R['dir']
    kc = np.bincount(R['kind'], minlength=len(KINDS)) if nt else np.zeros(len(KINDS), np.int64)
    first = P['t_close'][R['ek']] <= P['mid']
    eqb = R['eqb']

    def fair(mask):
        if not mask.any():
            return 0.0
        if (eqb[mask] <= 0).any():
            return float('nan')
        return (float(np.prod(1.0 + pnl[mask] / eqb[mask])) - 1.0) * 100.0

    out = dict(
        pair=P['pair'], tf=P['tf'],
        start=int(P['start']), end=int(P['end']), bars=int(P['n']),
        trades=nt,
        net_pct=(final - init) / init * 100,
        pf=(gp / gl) if gl > 0 else (float('inf') if gp > 0 else float('nan')),
        win_pct=float((pnl > 0).mean() * 100) if nt else float('nan'),
        max_dd_pct=float(st[2] * 100),
        max_dd_init_pct=float(st[3] / init * 100),
        long=int((d > 0).sum()), short=int((d < 0).sum()),
        raw_long=int(st[5]), raw_short=0, blocked_long=int(st[6]), blocked_short=0,
        half1_pct=(eq_mid - init) / init * 100,
        half2_pct=(final - eq_mid) / init * 100,
        exposure=float(st[4] / P['n']) if P['n'] else 0.0,
        final_equity=final,
    )
    for i, nm in enumerate(KINDS[1:], 1):
        out['exit_' + nm] = int(kc[i])
    out['zero_length'] = int((R['ek'] == R['xk']).sum())
    out['h1r_pct'] = fair(first)
    out['h2r_pct'] = fair(~first)
    out['h1_trades'] = int(first.sum())
    out['h2_trades'] = int(nt - first.sum())
    out['avg_bars_held'] = float((R['xk'] - R['ek']).mean()) if nt else float('nan')
    out['costs'] = float((R['ecost'] + R['xcost']).sum())
    out.update(sig_bars=P['sig_bars'], sig_bars_ok=P['sig_bars_ok'], ulp_sig=P['ulp_sig'],
               zero_qty=int(st[7]), eq_le_zero=int(st[8]), qty_step=float(X['step']),
               path=X['path'], cost=X['cost'], inv=bool(X['trsiInv']), exitLvl=float(X['exitLvl']),
               rsiFlat=P['rsiFlat'], fgfOn=bool(P['fgf_params']['fgfOn']))
    return out


def run(pair, chart_tf, params=None):
    p, x = split_params(params)
    P = prepare(pair, chart_tf, p)
    R = simulate(P, x)
    return trades(P, R), summary(P, R)


def fmt(s):
    return ('%s %s fgfOn=%s inv=%s path=%s cost=%s: trades=%d (L %d / S %d) net=%+.3f%% pf=%.3f win=%.1f%% '
            'dd=%.2f%% h1r=%+.2f%% h2r=%+.2f%% raw/blk=%d/%d sig=%d ulp=%d rsi/end=%d/%d hold=%.2f' % (
                s['pair'], s['tf'], s['fgfOn'], s['inv'], s['path'], s['cost'], s['trades'], s['long'], s['short'],
                s['net_pct'], s['pf'], s['win_pct'], s['max_dd_pct'], s['h1r_pct'], s['h2r_pct'], s['raw_long'],
                s['blocked_long'], s['sig_bars'], s['ulp_sig'], s['exit_rsi'], s['exit_end'], s['avg_bars_held']))


if __name__ == '__main__':
    for pair in ('BTC', 'XAU'):
        for on in (False, True):
            t0 = _time.time()
            P = prepare(pair, '60', {'fgfOn': on})
            t1 = _time.time()
            for inv in (False, True):
                R = simulate(P, {'trsiInv': inv})
                print(fmt(summary(P, R)), 'prepare %.2fs' % (t1 - t0))
