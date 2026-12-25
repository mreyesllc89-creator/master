"""tests_trsi.py: tests of the canonical replica trsi.py (Triple RSI Pullback FGF [Update 1]), stage 3 of
REPLICA_SPEC.md, SPEC_trsi.md section 13. Prints PASS / FAIL per test and exits non-zero on any failure.

Usage: python3 -I tests_trsi.py                 every section, each in its own process (one at a time)
       python3 -I tests_trsi.py --section NAME [ARGS]   one section in this process

Sections
  reconcile [supp] PAIR TF..  A (trsi_a) == B (trsi_b) == canonical (trsi) on the reconcile cases of
                       reconcile_trsi_cmp.py (per cell: filter off / on x inv x 3 cost modes x 2 paths at the
                       defaults, 8 random calibration-grid settings, 4 settings outside the grid), full windows;
                       'supp': its 20 supplementary cases per cell instead
  saved                the builders' saved trade lists and summaries (out/trsi_<a|b>_*) == canonical
  mag                  'mag' == 'tv' on every chart 1 .. 240 of both pairs (filter off / on x inv x 3 costs),
                       with the 1-minute sub-bar table checked against the chart bars; chart 1 (each sub-bar IS
                       the chart bar); one fake sub-bar per chart bar; "Check price on" Candle open / Candle
                       close; Tick == Candle close (buyOk); the sub-bar check fails on a corrupted table
  magref               'mag' against a slow pure-Python reference written here from the Pine (its own RSI with
                       the documented pine_sma seed order, its own MA, its own broker that walks the 1-minute
                       sub-bars of every chart bar), 30 random settings over 2-month windows
  money                fair halves, halves, drawdowns, exposure, PF, win %, costs of each cost mode and the qty
                       chain against a direct recomputation from the trade list (and the closes)
  halves               (stage-4 audit) the same recomputation on windows centred inside a trade, so that a trade
                       spans the mid-point and the account is in a trade at the mid bar (entry-time split, mid_j)
  inv                  the Update 1 properties of the Pine header (SPEC_trsi P1, P2, P4, P5, P6) and the static
                       check that the Pine has no other direction / reverse input
  p3                   fgfOn False, inv False == a plain-Python reference of the unfused 26-line original
  rsiflat              rsiFlat 'exact' only removes signals counted in ulp_sig
  intrabar             the decision never reads the inside of a chart bar: garbage chart highs / lows, and
                       garbage 1-minute bars, leave longCond and buyOk unchanged in the three "Check price on"
                       modes
  interface            parameter handling, run == prepare + simulate, prepare's exit keys as defaults
  timing               one simulate on BTC 1 well under 1 s; prepare under 2 minutes
"""
import json
import math
import os
import random
import resource
import subprocess
import sys
import time

import numpy as np
import pandas as pd

W = os.path.dirname(os.path.abspath(__file__))
if W not in sys.path:
    sys.path.insert(0, W)
DATA = os.path.join(W, 'data')
OUT = os.path.join(W, 'out')
PINE = '/home/user/master/Triple_RSI_Pullback_Strategy_FGF.pine'
PINE_ORIG = '/home/user/master/Triple_RSI_Pullback_Strategy.pine'

NFAIL = [0]
NPASS = [0]


def check(name, ok, detail=''):
    ok = bool(ok)
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, (': ' + detail) if detail else ''), flush=True)
    if ok:
        NPASS[0] += 1
    else:
        NFAIL[0] += 1
    return ok


def rss_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576.0


# ------------------------------------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------------------------------------
CMP_COLS = ('dir', 'sig', 'sig_bar', 'entry_bar', 'exit_bar', 'entry_time', 'exit_time', 'entry_px', 'qty',
            'exit_px', 'exit_kind', 'pnl', 'pnl_gross', 'costs', 'eq_before', 'r_entry', 'r_exit',
            'entry_comment', 'exit_comment')


def frames_equal(a, b, cols=CMP_COLS, rtol=0.0):
    if len(a) != len(b):
        return False, 'trades %d vs %d' % (len(a), len(b))
    if len(a) == 0:
        return True, ''
    for c in cols:
        x = a[c].to_numpy()
        y = b[c].to_numpy()
        if x.dtype.kind == 'f' or y.dtype.kind == 'f':
            x = x.astype(np.float64)
            y = y.astype(np.float64)
            same = (x == y) | (np.isnan(x) & np.isnan(y))
            if rtol > 0:
                same |= np.abs(x - y) <= rtol * np.maximum(np.abs(x), np.abs(y))
            if not same.all():
                return False, 'column %s (%d rows)' % (c, int((~same).sum()))
        elif not all(p == q for p, q in zip(x, y)):
            return False, 'column %s' % c
    return True, ''


def summaries_equal(a, b, skip=('path',), rtol=0.0):
    for k, v in a.items():
        if k in skip:
            continue
        w = b.get(k)
        if isinstance(v, float) and isinstance(w, float):
            if math.isnan(v) and math.isnan(w):
                continue
            if v == w or (rtol > 0 and abs(v - w) <= rtol * max(abs(v), abs(w))):
                continue
            return False, '%s %r vs %r' % (k, v, w)
        if v != w:
            return False, '%s %r vs %r' % (k, v, w)
    return True, ''


def read_close(pair, tf):
    t = pd.read_parquet(os.path.join(DATA, '%s_%s.parquet' % (pair, tf)), columns=['close', 't_open', 't_close'])
    return t


# the cost table, written here from REPLICA_SPEC.md / SWEEP_AH_SPEC.md (per fill, per unit: fixed $, fraction)
COST_TABLE = {
    'tv': {'BTC': (0.0, 0.01 / 100), 'XAU': (0.0, 0.01 / 100)},                 # strategy(): 0.01 % per side
    'ours': {'BTC': (0.20 / 2, 0.02 / 100), 'XAU': (0.30 / 2, 0.0)},            # $0.20 / $0.30 per unit per round trip
    'stress': {'BTC': (0.20 / 2 + 0.01, 0.035 / 100), 'XAU': (0.50 / 2 + 0.01, 0.0)},   # + 1 tick per fill
}
LOT = {'BTC': 0.000001, 'XAU': 1.0}


# ------------------------------------------------------------------------------------------------
# the slow pure-Python reference, written from the Pine (L696-726) and the unfused original
# ------------------------------------------------------------------------------------------------
def ref_rsi(c, L, exact):
    """pine_rsi with pine_rma literally: the seed is the DOCUMENTED pine_sma of u (sum of x[k] / L, newest
    first), then alpha * u + (1 - alpha) * prev; 100 when the down average is 0, 0 when the up average is 0.
    exact: rsiFlat 'exact' (Q8) on rows after the seed."""
    n = len(c)
    out = [math.nan] * n
    alpha = 1.0 / L
    up = dn = None
    for i in range(1, n):
        if up is None:
            if i < L:
                continue
            su = 0.0
            sd = 0.0
            for k in range(L):
                j = i - k
                su += max(c[j] - c[j - 1], 0.0) / L
                sd += max(c[j - 1] - c[j], 0.0) / L
            up, dn = su, sd
            seeded = True
        else:
            u = max(c[i] - c[i - 1], 0.0)
            d = max(c[i - 1] - c[i], 0.0)
            up = alpha * u + (1.0 - alpha) * up
            dn = alpha * d + (1.0 - alpha) * dn
            seeded = False
        if exact and not seeded and c[i] == c[i - 1]:
            out[i] = out[i - 1]
        elif dn == 0.0:
            out[i] = 100.0
        elif up == 0.0:
            out[i] = 0.0
        else:
            out[i] = 100.0 - 100.0 / (1.0 + up / dn)
    return out


def ref_ma(c, L, ema, w0, w1):
    if ema:
        a = 2.0 / (L + 1)
        e = c[0]
        full = [e]
        for i in range(1, w1):
            e = a * c[i] + (1.0 - a) * e
            full.append(e)
        return full[w0:w1]
    out = []
    for i in range(w0, w1):
        if i < L - 1:
            out.append(math.nan)
        else:
            s = 0.0
            for k in range(i - L + 1, i + 1):
                s += c[k]
            out.append(s / L)
    return out


def _lt(a, b):
    return (not math.isnan(a)) and (not math.isnan(b)) and a < b


def ref_signals(c, r, ma, w0, w1, entry, prior):
    lc = []
    for i in range(w0, w1):
        r0, r1, r2, r3 = r[i], r[i - 1], r[i - 2], r[i - 3]
        down3 = _lt(r0, r1) and _lt(r1, r2) and _lt(r2, r3)
        lc.append(_lt(r0, entry) and down3 and _lt(r3, prior) and _lt(ma[i - w0], c[i]))
    return lc


class RefBroker:
    """TradingView's broker for this script, process_orders_on_close: orders placed in the run at a bar's close
    fill at that close, in placement order; 100 % of equity rounded down to the lot step; cost per fill."""

    def __init__(self, pair, cost, step):
        self.cash = 10000.0
        self.pos = 0.0           # strategy.position_size (signed)
        self.trade = None
        self.trades = []
        self.fixed, self.frac = COST_TABLE[cost][pair]
        self.step = step
        self.price_orders = []   # pending stop / limit / trailing orders: this script never places one

    def fill(self, order, j, px):
        if order[0] == 'entry':
            side = order[1]
            q = self.cash * 100.0 / 100.0 / px
            if self.step > 0:
                q = math.floor(q / self.step + 1e-9) * self.step
            if q <= 0:
                return
            ec = q * (self.fixed + self.frac * px)
            self.trade = dict(dir=side, entry_bar=j, entry_px=px, qty=q, eq_before=self.cash, entry_cost=ec)
            self.cash -= ec
            self.pos = side * q
        else:                    # strategy.close / the window end
            t = self.trade
            g = t['dir'] * t['qty'] * (px - t['entry_px'])
            xc = t['qty'] * (self.fixed + self.frac * px)
            self.cash += g - xc
            t.update(exit_bar=j, exit_px=px, exit_kind=order[1], pnl=g - t['entry_cost'] - xc, pnl_gross=g)
            self.trades.append(t)
            self.trade = None
            self.pos = 0.0


def ref_run(pair, closes_w, lc, buy_ok, r_w, exit_lvl, inv, cost, step, sub=None, chart_close=None):
    """The fused script (L704-724), one run per chart bar at its close. sub (mag): per chart bar the list of its
    1-minute sub-bars (o, h, l, c): the broker walks them in time order for price orders (none exist), and the
    bar's close is the close of its last sub-bar."""
    B = RefBroker(pair, cost, step)
    raw = blk = 0
    n = len(closes_w)
    for j in range(n):
        px = closes_w[j]
        if sub is not None:
            for (o, h, l, cc) in sub[j]:
                assert not B.price_orders        # nothing to trigger inside the bar
            px = sub[j][-1][3]
            assert px == chart_close[j], 'sub-bar close differs from the chart close'
        # the run at the close
        posN = -B.pos if inv else B.pos                                   # L707
        flat = posN == 0                                                  # L708
        go = lc[j] and buy_ok[j]                                          # L709
        exit_cond = (not math.isnan(r_w[j])) and r_w[j] > exit_lvl        # L702
        orders = []
        if go and flat:                                                   # L713
            orders.append(('entry', -1 if inv else 1))
        if exit_cond and posN > 0:                                        # L715
            orders.append(('close', 'rsi'))
        if lc[j] and flat:                                                # L719
            raw += 1
            if not buy_ok[j]:
                blk += 1
        for o in orders:                                                  # process_orders_on_close
            B.fill(o, j, px)
        if j == n - 1 and B.trade is not None:
            B.fill(('close', 'end'), j, px)
    return B, raw, blk


def ref_original(pair, closes_w, lc, r_w, exit_lvl, cost, step):
    """/home/user/master/Triple_RSI_Pullback_Strategy.pine (26 lines): if longCond and position_size == 0:
    entry "Long"; if exitCond and position_size > 0: close "Long". Same Properties."""
    B = RefBroker(pair, cost, step)
    n = len(closes_w)
    for j in range(n):
        orders = []
        if lc[j] and B.pos == 0:
            orders.append(('entry', 1))
        if (not math.isnan(r_w[j])) and r_w[j] > exit_lvl and B.pos > 0:
            orders.append(('close', 'rsi'))
        for o in orders:
            B.fill(o, j, closes_w[j])
        if j == n - 1 and B.trade is not None:
            B.fill(('close', 'end'), j, closes_w[j])
    return B


_RREF = {}


def ref_inputs(pair, tf, sp, w0, w1):
    """Reference series for a setting: (closes of the window, r of the file, ma of the window, longCond)."""
    key = (pair, tf)
    if key not in _RREF:
        _RREF.clear()
        _RREF[key] = {'c': read_close(pair, tf)['close'].tolist()}
    d = _RREF[key]
    c = d['c']
    L = int(sp.get('rsiLen', 5))
    exact = sp.get('rsiFlat', 'float') == 'exact'
    if (L, exact) not in d:
        d[(L, exact)] = ref_rsi(c, L, exact)
    r = d[(L, exact)]
    ma = ref_ma(c, int(sp.get('maLen', 200)), bool(sp.get('useEma', False)), w0, w1)
    lc = ref_signals(c, r, ma, w0, w1, float(sp.get('entryLvl', 30.0)), float(sp.get('priorLvl', 60.0)))
    return c[w0:w1], r, ma, lc


def ref_frame(B, w0, tc_w):
    rows = []
    for t in B.trades:
        rows.append(dict(dir=t['dir'], entry_bar=t['entry_bar'] + w0, exit_bar=t['exit_bar'] + w0,
                         entry_time=int(tc_w[t['entry_bar']]), exit_time=int(tc_w[t['exit_bar']]),
                         entry_px=t['entry_px'], qty=t['qty'], exit_px=t['exit_px'], exit_kind=t['exit_kind'],
                         pnl=t['pnl'], pnl_gross=t['pnl_gross'], eq_before=t['eq_before']))
    return pd.DataFrame(rows, columns=['dir', 'entry_bar', 'exit_bar', 'entry_time', 'exit_time', 'entry_px', 'qty',
                                       'exit_px', 'exit_kind', 'pnl', 'pnl_gross', 'eq_before'])


REF_COLS = ('dir', 'entry_bar', 'exit_bar', 'entry_time', 'exit_time', 'entry_px', 'qty', 'exit_px', 'exit_kind',
            'pnl', 'pnl_gross', 'eq_before')


# ------------------------------------------------------------------------------------------------
# sections
# ------------------------------------------------------------------------------------------------
def sec_reconcile(args):
    import reconcile_trsi_cmp as RC
    import trsi
    import trsi_a
    import trsi_b
    supp = args[0] == 'supp'
    if supp:
        args = args[1:]
    pair, tfs = args[0], args[1:]
    mods = [('A', trsi_a), ('B', trsi_b), ('C', trsi)]
    for tf in tfs:
        n_cases, n_bad, n_tr = RC.run_cell(pair, tf, mods, 8, 4, 1, supp=supp)
        check('T1 reconcile%s %s %s: A == B == canonical' % (' (supplementary)' if supp else '', pair, tf), n_bad == 0,
              '%d cases (%s), %d trades, %d with differences' % (
                  n_cases, 'priorLvl above 100 / below entryLvl, exitLvl below entryLvl, filter x direction' if supp
                  else '24 fixed, 8 grid, 4 outside the grid', n_tr, n_bad))
        import fgf
        fgf._FILTER.clear()


def sec_saved(args):
    import trsi
    sa = json.load(open(os.path.join(OUT, 'trsi_a_summaries.json')))
    sb = json.load(open(os.path.join(OUT, 'trsi_b_summaries.json')))
    for cell in ('BTC_60', 'BTC_5', 'XAU_60', 'XAU_15'):
        pair, tf = cell.split('_')
        A = pd.read_parquet(os.path.join(OUT, 'trsi_a_%s.parquet' % cell))
        B = pd.read_parquet(os.path.join(OUT, 'trsi_b_%s.parquet' % cell))
        for flt in ('on', 'off'):
            P = trsi.prepare(pair, tf, {'fgfOn': flt == 'on'})
            for dname, inv in (('normal', False), ('inv', True)):
                v = '%s_%s' % (flt, dname)
                R = trsi.simulate(P, {'trsiInv': inv})
                t = trsi.trades(P, R)
                s = trsi.summary(P, R)
                ok = True
                why = []
                for lab, F, S in (('A', A, sa), ('B', B, sb)):
                    f = F[F['variant'] == v].reset_index(drop=True)
                    e, w = frames_equal(t, f, rtol=1e-9)
                    if not e:
                        ok = False
                        why.append('%s trades: %s' % (lab, w))
                    ss = S['%s/%s' % (cell, v)]
                    for k in ('trades', 'net_pct', 'pf', 'win_pct', 'max_dd_pct', 'h1r_pct', 'h2r_pct', 'raw_long',
                              'blocked_long', 'exit_rsi', 'exit_end', 'final_equity', 'exposure'):
                        a, b = s[k], ss[k]
                        if b is None or (isinstance(b, float) and math.isnan(b)):
                            if not (isinstance(a, float) and math.isnan(a)):
                                ok = False
                                why.append('%s %s' % (lab, k))
                        elif abs(float(a) - float(b)) > 1e-9 * max(1.0, abs(float(a))):
                            ok = False
                            why.append('%s %s %r vs %r' % (lab, k, a, b))
                check('T2 saved %s %s == canonical' % (cell, v), ok,
                      '%d trades, net %+.3f%%%s' % (len(t), s['net_pct'], ('; ' + '; '.join(why)) if why else ''))


def sec_mag(args):
    import trsi
    worst = []
    for pair in ('BTC', 'XAU'):
        for tf in ('1', '5', '15', '30', '60', '120', '240'):
            Ps = {flt: trsi.prepare(pair, tf, {'fgfOn': flt == 'on'}) for flt in ('off', 'on')}
            t0 = time.time()
            sub = trsi.get_sub(Ps['off'])              # built AND checked against the chart bars
            nsub = int(sub[0][-1])
            bad = []
            nr = 0
            for flt, P in Ps.items():
                for inv in (False, True):
                    for cost in ('tv', 'ours', 'stress'):
                        Rt = trsi.simulate(P, {'trsiInv': inv, 'cost': cost, 'path': 'tv'})
                        Rm = trsi.simulate(P, {'trsiInv': inv, 'cost': cost, 'path': 'mag'}, sub=sub)
                        e1, w1 = frames_equal(trsi.trades(P, Rt), trsi.trades(P, Rm))
                        e2, w2 = summaries_equal(trsi.summary(P, Rt), trsi.summary(P, Rm))
                        e3 = np.array_equal(Rt['eq'], Rm['eq'])
                        nr += 1
                        if not (e1 and e2 and e3):
                            bad.append('%s/%s/%s %s %s' % (flt, inv, cost, w1, w2))
            check('T3 mag == tv %s %s' % (pair, tf), not bad,
                  '%d runs, %d window bars, %d 1-minute sub-bars (OHLC of every chart bar = its sub-bars)%s' % (
                      nr, Ps['off']['n'], nsub, ('; ' + '; '.join(bad[:3])) if bad else ''))
            if tf == '1':
                ptr = sub[0]
                check('T3a chart 1: every sub-bar IS its chart bar (%s)' % pair,
                      np.array_equal(ptr, np.arange(Ps['off']['n'] + 1)) and np.array_equal(sub[4], Ps['off']['close']))
            if tf in ('60', '5'):
                fk = trsi.fake_sub_bars(Ps['on'])
                Rt = trsi.simulate(Ps['on'], {'path': 'tv'})
                Rm = trsi.simulate(Ps['on'], {'path': 'mag'}, sub=fk)
                e1, _ = frames_equal(trsi.trades(Ps['on'], Rt), trsi.trades(Ps['on'], Rm))
                check('T3b mag with one fake sub-bar per chart bar == tv (%s %s)' % (pair, tf), e1)
                # the sub-bar check can fail: one corrupted close
                bad_sub = list(sub)
                sc = sub[4].copy()
                sc[sub[0][7] - 1] += 0.01
                bad_sub[4] = sc
                try:
                    trsi.simulate(Ps['on'], {'path': 'mag'}, sub=tuple(bad_sub))
                    raised = False
                except ValueError:
                    raised = True
                check('T3c a sub-bar table whose last close differs from the chart close is refused (%s %s)' % (
                    pair, tf), raised)
            # Tick == Candle close: identical buyOk on history
            Pc = trsi.prepare(pair, tf, {'fgfCheck': 'Candle close'})
            check('T3d "Check price on" Tick == Candle close (buyOk, %s %s)' % (pair, tf),
                  np.array_equal(Pc['buy_ok'], Ps['on']['buy_ok']), '%d / %d bars allow buys' % (
                      int(Pc['buy_ok'].sum()), Pc['n']))
            if tf in ('5', '15', '60', '240'):
                for mode in ('Candle open', 'Candle close'):
                    Pm = trsi.prepare(pair, tf, {'fgfCheck': mode})
                    ok = True
                    for inv in (False, True):
                        for cost in ('tv', 'ours'):
                            Rt = trsi.simulate(Pm, {'trsiInv': inv, 'cost': cost})
                            Rm = trsi.simulate(Pm, {'trsiInv': inv, 'cost': cost, 'path': 'mag'}, sub=sub)
                            ok &= frames_equal(trsi.trades(Pm, Rt), trsi.trades(Pm, Rm))[0]
                    s = trsi.summary(Pm, trsi.simulate(Pm, {}))
                    check('T3e mag == tv with "Check price on" %s (%s %s)' % (mode, pair, tf), ok,
                          '%d trades, net %+.3f%% (Tick: %d trades)' % (
                              s['trades'], s['net_pct'], trsi.summary(Ps['on'], trsi.simulate(Ps['on'], {}))['trades']))
            worst.append(time.time() - t0)
            trsi._SUB.clear()
            trsi.clear_cache()
    print('  mag section: peak RSS %.2f GB' % rss_gb())


def _two_month(rng, pair):
    s0, e0 = {'BTC': (1731801600, 1794873600), 'XAU': (1483315200, 1529366400)}[pair]
    span = 61 * 86400
    st = rng.randrange(s0, e0 - span)
    return st, st + span


def _sub_lists(pair, tf, P):
    """Per chart bar of P's window, its 1-minute sub-bars (o, h, l, c), read here from the 1-minute file."""
    m = pd.read_parquet(os.path.join(DATA, '%s_1.parquet' % pair), columns=['open', 'high', 'low', 'close', 't_open'])
    to = m['t_open'].to_numpy()
    o, h, l, c = (m[k].to_numpy() for k in ('open', 'high', 'low', 'close'))
    out = []
    for k in range(P['n']):
        a = int(np.searchsorted(to, P['t_open'][k], side='left'))
        b = int(np.searchsorted(to, P['t_close'][k], side='left'))
        out.append([(float(o[i]), float(h[i]), float(l[i]), float(c[i])) for i in range(a, b)])
    return out


def sec_magref(args):
    import reconcile_trsi_cmp as RC
    import trsi
    rng = random.Random(20261130)
    tfs = ['5', '15', '30', '60', '120', '240', '60', '15', '1']
    n_ok = 0
    for k in range(30):
        pair = rng.choice(('BTC', 'XAU'))
        tf = rng.choice(tfs) if not (pair == 'BTC' and k % 9 == 8) else '5'
        st, en = _two_month(rng, pair)
        if rng.random() < 0.7:
            s = RC.grid_setting(rng)
        else:
            s = dict(rng.choice(RC.extra_templates(tf)))
            s.setdefault('cost', 'tv')
        s['path'] = 'mag'
        s.setdefault('trsiInv', rng.random() < 0.5)
        if rng.random() < 0.2:
            s['qtyStep'] = 0.0
        sp, sx = RC.split(s)
        sp = dict(sp, start=st, end=en)
        P = trsi.prepare(pair, tf, sp)
        sub = trsi.get_sub(P)
        R = trsi.simulate(P, sx, sub=sub)
        t = trsi.trades(P, R)
        sm = trsi.summary(P, R)
        # the reference
        cw, r, ma, lc = ref_inputs(pair, tf, sp, P['w0'], P['w1'])
        r_w = r[P['w0']:P['w1']]
        sub_l = _sub_lists(pair, tf, P)
        step = float(sx['qtyStep']) if sx.get('qtyStep') is not None else LOT[pair]
        B, raw, blk = ref_run(pair, cw, lc, P['buy_ok'].tolist(), r_w, float(sx.get('exitLvl', 50.0)),
                              bool(sx.get('trsiInv', False)), sx.get('cost', 'tv'), step, sub=sub_l,
                              chart_close=P['close'].tolist())
        f = ref_frame(B, P['w0'], P['t_close'])
        e, why = frames_equal(t, f, cols=REF_COLS, rtol=1e-9)
        sig_ok = np.array_equal(np.array(lc, bool), P['long_cond'])
        cnt_ok = raw == sm['raw_long'] and blk == sm['blocked_long']
        eq_ok = abs(B.cash - sm['final_equity']) <= 1e-9 * abs(B.cash)
        ok = e and sig_ok and cnt_ok and eq_ok
        n_ok += ok
        check('T4 mag vs pure-Python reference #%02d %s %s %s..%s' % (
            k, pair, tf, time.strftime('%Y-%m-%d', time.gmtime(st)), time.strftime('%Y-%m-%d', time.gmtime(en))), ok,
            '%d trades (%d sig bars, %d sub-bars), net %+.3f%%, %s%s' % (
                len(t), int(P['long_cond'].sum()), sum(len(x) for x in sub_l), sm['net_pct'],
                {kk: v for kk, v in s.items() if kk not in ('path', 'fgfParentTf', 'fgfZTf1', 'fgfZTf2', 'fgfZTf3')},
                '' if ok else ' | %s sig %s cnt %s eq %s' % (why, sig_ok, cnt_ok, eq_ok)))
        trsi._SUB.clear()
    check('T4 total: 30 / 30 random 2-month settings agree with the reference', n_ok == 30, '%d agree' % n_ok)


def recompute(P, t, pair, cost, step, s):
    """Every money field of the summary from the trade list and the window closes only."""
    fixed, frac = COST_TABLE[cost][pair]
    cash = 10000.0
    bad = []
    n = P['n']
    w0 = P['w0']
    close = P['close']
    eq = np.empty(n)
    j0 = 0
    for k in range(len(t)):
        tr = t.iloc[k]
        eb, xb = int(tr['entry_bar']) - w0, int(tr['exit_bar']) - w0
        eq[j0:eb] = cash
        if abs(tr['eq_before'] - cash) > 1e-9 * cash:
            bad.append('eq_before #%d' % k)
        q = math.floor(cash * 100.0 / 100.0 / tr['entry_px'] / step + 1e-9) * step if step > 0 else cash / tr['entry_px']
        if abs(q - tr['qty']) > 1e-12 * max(q, 1e-12):
            bad.append('qty #%d %r vs %r' % (k, q, tr['qty']))
        if tr['entry_px'] != close[eb] or tr['exit_px'] != close[xb]:
            bad.append('fill prices #%d' % k)
        ec = q * (fixed + frac * tr['entry_px'])
        xc = q * (fixed + frac * tr['exit_px'])
        g = tr['dir'] * q * (tr['exit_px'] - tr['entry_px'])
        if abs(ec + xc - tr['costs']) > 1e-9 * max(1.0, ec + xc) or abs(g - tr['pnl_gross']) > 1e-9 * max(1.0, abs(g)):
            bad.append('costs / gross #%d' % k)
        cash_in = cash - ec
        eq[eb:xb] = cash_in + tr['dir'] * q * (close[eb:xb] - tr['entry_px'])
        cash = cash_in + g - xc
        eq[xb] = cash
        j0 = xb + 1
    eq[j0:] = cash
    pnl = t['pnl'].to_numpy()
    eqb = t['eq_before'].to_numpy()
    curve = np.concatenate([[10000.0], eq])
    peak = np.maximum.accumulate(curve)
    mid = P['start'] + (P['end'] - P['start']) // 2
    mj = int(np.searchsorted(P['t_close'], mid, side='right')) - 1
    emid = eq[mj] if mj >= 0 else 10000.0
    first = t['entry_time'].to_numpy() <= mid

    def fair(m):
        if not m.any():
            return 0.0
        return (float(np.prod(1.0 + pnl[m] / eqb[m])) - 1.0) * 100.0
    gp, gl = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum()
    exp = dict(final_equity=cash, net_pct=(cash - 10000.0) / 100.0,
               max_dd_pct=float(np.max((peak - curve) / peak) * 100), max_dd_init_pct=float(np.max(peak - curve) / 100.0),
               half1_pct=(emid - 10000.0) / 100.0, half2_pct=(cash - emid) / 100.0,
               h1r_pct=fair(first), h2r_pct=fair(~first), h1_trades=int(first.sum()), h2_trades=int((~first).sum()),
               exposure=float((t['exit_bar'] - t['entry_bar']).sum()) / n,
               win_pct=float((pnl > 0).mean() * 100) if len(t) else float('nan'),
               pf=(gp / gl) if gl > 0 else (float('inf') if gp > 0 else float('nan')),
               costs=float(t['costs'].sum()), avg_bars_held=float((t['exit_bar'] - t['entry_bar']).mean()) if len(t) else float('nan'),
               exit_rsi=int((t['exit_kind'] == 'rsi').sum()), exit_end=int((t['exit_kind'] == 'end').sum()),
               long=int((t['dir'] > 0).sum()), short=int((t['dir'] < 0).sum()),
               zero_length=int((t['exit_bar'] == t['entry_bar']).sum()))
    for k, v in exp.items():
        w = s[k]
        if isinstance(v, float) and math.isnan(v) and isinstance(w, float) and math.isnan(w):
            continue
        if isinstance(v, float) and math.isinf(v):
            if v != w:
                bad.append(k)
            continue
        if abs(float(v) - float(w)) > 1e-9 * max(1.0, abs(float(v))):
            bad.append('%s %r vs %r' % (k, v, w))
    return bad


def sec_money(args):
    import trsi
    for pair, tf in (('BTC', '60'), ('XAU', '60'), ('BTC', '5'), ('XAU', '15'), ('XAU', '1'), ('BTC', '1')):
        nrun = 0
        bad = []
        for flt in (False, True):
            P = trsi.prepare(pair, tf, {'fgfOn': flt})
            for inv in (False, True):
                for cost in ('tv', 'ours', 'stress'):
                    for qs in (None, 0.0):
                        R = trsi.simulate(P, {'trsiInv': inv, 'cost': cost, 'qtyStep': qs})
                        t = trsi.trades(P, R)
                        s = trsi.summary(P, R)
                        step = LOT[pair] if qs is None else qs
                        b = recompute(P, t, pair, cost, step, s)
                        if s['zero_qty'] or s['eq_le_zero']:
                            b.append('zero_qty / eq_le_zero')
                        nrun += 1
                        if b:
                            bad.append('%s/%s/%s/%s: %s' % (flt, inv, cost, qs, '; '.join(b[:4])))
            trsi.clear_cache()
        check('T5 money recomputed from the trade list (%s %s)' % (pair, tf), not bad,
              '%d runs (filter x inv x 3 costs x qtyStep lot / 0): qty chain, costs per fill, final equity, bar-close '
              'equity, max DD, halves, fair halves h1r / h2r, exposure, PF, win, hold%s' % (
                  nrun, ('; ' + '; '.join(bad[:3])) if bad else ''))


def sec_halves(args):
    """(stage-4 audit) The half split where it matters: at the defaults no trade spans the mid-point and every cell
    is flat at the mid bar, so T5 cannot tell an entry-time split from an exit-time one, nor mid_j = the last bar
    with t_close <= mid from the bar before it. Here each window is centred on a bar INSIDE a trade, so a trade
    spans mid and the account is in a trade at mid_j; the summary must match the recomputation from the trade list
    (trades entered at or before mid -> first half; mid_j = the last bar with t_close <= mid)."""
    import trsi
    for pair, tf, flt in (('BTC', '60', False), ('XAU', '15', False), ('BTC', '5', True), ('XAU', '60', True)):
        Pf = trsi.prepare(pair, tf, {'fgfOn': flt})
        tf_ = trsi.trades(Pf, trsi.simulate(Pf, {}))
        nwin = 0
        bad = []
        for k in range(len(tf_)):
            if nwin == 3:
                break
            tr = tf_.iloc[len(tf_) // 4 + 7 * k]
            if tr['exit_bar'] - tr['entry_bar'] < 3:
                continue
            j = int(tr['entry_bar']) - Pf['w0'] + 1
            mid = int(Pf['t_close'][j])
            start, end = mid - 40 * 86400, mid + 40 * 86400          # start + (end - start) // 2 == mid
            P = trsi.prepare(pair, tf, {'fgfOn': flt, 'start': start, 'end': end})
            for inv in (False, True):
                for cost in ('tv', 'ours'):
                    R = trsi.simulate(P, {'trsiInv': inv, 'cost': cost})
                    t = trsi.trades(P, R)
                    s = trsi.summary(P, R)
                    span = int(((t['entry_time'] <= mid) & (t['exit_time'] > mid)).sum())
                    mj = P['mid_j']
                    live = (P['mid'] == mid and P['t_close'][mj] == mid and bool(R['inpos'][mj])
                            and R['eq'][mj] != R['eq'][mj - 1])
                    b = recompute(P, t, pair, cost, LOT[pair], s)
                    if span != 1 or not live or b:
                        bad.append('%s..%s inv=%s %s: spanning %d, in a trade at mid_j %s %s' % (
                            start, end, inv, cost, span, live, '; '.join(b[:3])))
            nwin += 1
        check('T12 fair halves and halves with a trade open across the mid-point (%s %s, filter %s)' % (
            pair, tf, 'on' if flt else 'off'), nwin == 3 and not bad,
            '%d windows x inv x 2 costs%s' % (nwin, ('; ' + '; '.join(bad[:2])) if bad else ''))
        trsi.clear_cache()


def _positions_before(t, w0, n):
    """strategy.position_size seen by the run of each window bar (before its fill), from a trade list."""
    pos = np.zeros(n)
    for tr in t.itertuples():
        a, b = tr.entry_bar - w0, tr.exit_bar - w0
        pos[a + 1:b + 1] = tr.dir * tr.qty
    return pos


def sec_inv(args):
    import reconcile_trsi_cmp as RC
    import trsi
    # static: the only direction input of the strategy part is trsiInv; no reverse option
    src = open(PINE).read().splitlines()
    outside = [ln for i, ln in enumerate(src, 1) if (i < 100 or i > 680) and 'input.' in ln]
    names = sorted(ln.split('=')[0].strip() for ln in outside)
    check('T6 Pine: the inputs outside the filter block are the six strategy inputs and trsiInv only',
          names == sorted(['rsiLen', 'maLen', 'useEma', 'entryLvl', 'priorLvl', 'exitLvl', 'trsiInv']),
          'found %s; no reverse / Long-only option, so the INV_BT_SPEC R2 comparison has no older option to match' % names)
    rng = random.Random(7)
    settings = [dict()] + [RC.grid_setting(rng) for _ in range(12)] + [
        dict(rsiLen=2, maLen=20, fgfCheck='Candle open', fgfOn=True), dict(rsiLen=3, priorLvl=101.0, exitLvl=25.0),
        dict(fgfLast='Candles', fgfBars=3), dict(fgfLast='Minutes', fgfMinutes=120, fgfAgainst=False)]
    for pair, tf in (('BTC', '60'), ('XAU', '60'), ('BTC', '15'), ('XAU', '15'), ('BTC', '240'), ('XAU', '5')):
        p1bad, p6bad, n_tr, nset = [], [], 0, 0
        for s in settings:
            sp, sx = RC.split(s)
            P = trsi.prepare(pair, tf, sp)
            for cost in ('tv', 'ours', 'stress'):
                x = dict(sx, cost=cost)
                x.pop('trsiInv', None)
                Rn = trsi.simulate(P, dict(x, trsiInv=False))
                Ri = trsi.simulate(P, dict(x, trsiInv=True))
                tn, ti = trsi.trades(P, Rn), trsi.trades(P, Ri)
                sn, si = trsi.summary(P, Rn), trsi.summary(P, Ri)
                nset += 1
                if sn['zero_qty'] or si['zero_qty']:
                    continue
                same = len(tn) == len(ti) and all(
                    np.array_equal(tn[c].to_numpy(), ti[c].to_numpy())
                    for c in ('entry_bar', 'exit_bar', 'entry_px', 'exit_px', 'exit_kind', 'sig'))
                same &= bool((tn['dir'] == 1).all() and (ti['dir'] == -1).all() and (ti['sig'] == 1).all())
                same &= all(sn[k] == si[k] or (isinstance(sn[k], float) and math.isnan(sn[k]) and math.isnan(si[k]))
                            for k in ('raw_long', 'blocked_long', 'sig_bars', 'sig_bars_ok', 'exposure', 'trades',
                                      'avg_bars_held', 'h1_trades', 'h2_trades', 'zero_length', 'exit_rsi', 'exit_end'))
                same &= np.array_equal(Rn['inpos'], Ri['inpos'])
                if not same:
                    p1bad.append(str(s))
                if len(tn) and len(tn) == len(ti):
                    gn = tn['pnl_gross'].to_numpy() / tn['qty'].to_numpy()
                    gi = ti['pnl_gross'].to_numpy() / ti['qty'].to_numpy()
                    if not (np.abs(gi + gn) <= 1e-9 * tn['entry_px'].to_numpy()).all():
                        p6bad.append(str(s))
                n_tr += len(tn)
            trsi.clear_cache()
        check('T6 P1 same candles, same prices, real side flipped, same counters (%s %s)' % (pair, tf), not p1bad,
              '%d settings x 3 costs, %d trades%s' % (len(settings), n_tr // 3, ('; ' + p1bad[0]) if p1bad else ''))
        check('T6 P6 gross P/L per unit mirrored (%s %s)' % (pair, tf), not p6bad)
    # P2 single decisions, on every bar of real runs, both directions
    import trsi as M
    for pair, tf in (('BTC', '60'), ('XAU', '60'), ('BTC', '5')):
        P = M.prepare(pair, tf, {})
        nb = 0
        bad = 0
        kinds = {}
        for exl in (50.0, 25.0):
            for inv_run in (False, True):
                R = M.simulate(P, {'trsiInv': inv_run, 'exitLvl': exl})
                t = M.trades(P, R)
                pos = _positions_before(t, P['w0'], P['n'])
                ex = P['r'] > exl
                for j in range(P['n']):
                    p = pos[j]
                    a = M.decide(p, True, bool(P['long_cond'][j]), bool(P['buy_ok'][j]), bool(ex[j]))
                    b = M.decide(-p, False, bool(P['long_cond'][j]), bool(P['buy_ok'][j]), bool(ex[j]))
                    nb += 1
                    if not (a[0] == b[0] and a[1] == b[1] and a[2] == -b[2]):
                        bad += 1
                    kinds[(a[0], a[1], p != 0)] = kinds.get((a[0], a[1], p != 0), 0) + 1
                    if a[0] and a[1]:
                        bad += 1
        check('T6 P2 decide(p, inverted) == mirror of decide(-p, normal) on every bar (%s %s)' % (pair, tf), bad == 0,
              '%d decisions; (enter, close, in trade) counts %s' % (nb, dict(sorted(kinds.items()))))
    # P4 / P5
    for pair, tf in (('BTC', '60'), ('XAU', '60'), ('BTC', '5'), ('XAU', '15')):
        P4 = M.prepare(pair, tf, {'fgfAllowBuy': False})
        ok4 = True
        for inv in (False, True):
            s = M.summary(P4, M.simulate(P4, {'trsiInv': inv}))
            ok4 &= s['trades'] == 0 and s['raw_long'] == s['blocked_long'] == s['sig_bars'] and s['sig_bars'] > 0
        check('T6 P4 Allow buys off: no trade in either direction, raw = blocked = signal bars (%s %s)' % (pair, tf), ok4,
              'sig_bars %d' % s['sig_bars'])
        P0 = M.prepare(pair, tf, {})
        P5 = M.prepare(pair, tf, {'fgfAllowSell': False})
        ok5 = np.array_equal(P0['buy_ok'], P5['buy_ok'])
        for inv in (False, True):
            a = M.simulate(P0, {'trsiInv': inv})
            b = M.simulate(P5, {'trsiInv': inv})
            ok5 &= frames_equal(M.trades(P0, a), M.trades(P5, b))[0] and summaries_equal(M.summary(P0, a), M.summary(P5, b))[0]
        check('T6 P5 Allow sells off changes nothing (%s %s)' % (pair, tf), ok5)


def sec_p3(args):
    import reconcile_trsi_cmp as RC
    import trsi
    cases = [('BTC', '60', None), ('BTC', '240', None), ('XAU', '60', None), ('XAU', '240', None), ('XAU', '15', None),
             ('BTC', '15', None), ('BTC', '5', (1760000000, 1765000000)), ('BTC', '1', (1780000000, 1782600000)),
             ('XAU', '5', (1500000000, 1505000000)), ('XAU', '1', (1520000000, 1522600000))]
    rng = random.Random(3)
    for k in range(12):
        pair = rng.choice(('BTC', 'XAU'))
        cases.append((pair, rng.choice(('15', '30', '60', '120', '240')), 'rand'))
    for pair, tf, win in cases:
        if win == 'rand':
            s = RC.grid_setting(rng)
            sp = {k: v for k, v in s.items() if k in ('rsiLen', 'maLen', 'useEma', 'entryLvl', 'priorLvl')}
            ex = s['exitLvl']
            cost = s['cost']
            if rng.random() < 0.3:
                sp['rsiFlat'] = 'exact'
            label = str(dict(sp, exitLvl=ex, cost=cost))
        else:
            sp, ex, cost, label = {}, 50.0, 'tv', 'defaults'
            if win:
                sp = dict(start=win[0], end=win[1])
        P = trsi.prepare(pair, tf, dict(sp, fgfOn=False))
        R = trsi.simulate(P, {'exitLvl': ex, 'cost': cost})
        t = trsi.trades(P, R)
        cw, r, ma, lc = ref_inputs(pair, tf, sp, P['w0'], P['w1'])
        B = ref_original(pair, cw, lc, r[P['w0']:P['w1']], ex, cost, LOT[pair])
        f = ref_frame(B, P['w0'], P['t_close'])
        e, why = frames_equal(t, f, cols=REF_COLS, rtol=1e-9)
        e &= abs(B.cash - trsi.summary(P, R)['final_equity']) <= 1e-9 * B.cash
        check('T7 P3 filter off == the unfused original (plain-Python reference) %s %s %s%s' % (
            pair, tf, label, (' window %s..%s' % win) if win and win != 'rand' else ' full window'), e,
            '%d trades%s' % (len(t), ('; ' + why) if why else ''))


def sec_rsiflat(args):
    import trsi
    for pair, tf in (('BTC', '1'), ('BTC', '5'), ('BTC', '60'), ('XAU', '1'), ('XAU', '15')):
        Pf = trsi.prepare(pair, tf, {'fgfOn': False})
        Pe = trsi.prepare(pair, tf, {'fgfOn': False, 'rsiFlat': 'exact'})
        lf, le = Pf['long_cond'], Pe['long_cond']
        ulp = lf & (Pf['minfall'] < 1e-9)
        changed = lf != le
        ok = (not (le & ~lf).any()) and (not (changed & ~ulp).any())
        sf = trsi.summary(Pf, trsi.simulate(Pf, {}))
        se = trsi.summary(Pe, trsi.simulate(Pe, {}))
        check('T8 rsiFlat exact removes only ulp_sig signals (%s %s)' % (pair, tf), ok,
              '%d signal bars, %d changed, ulp_sig %d; trades %d -> %d, net %+.2f%% -> %+.2f%%' % (
                  int(lf.sum()), int(changed.sum()), Pf['ulp_sig'], sf['trades'], se['trades'], sf['net_pct'],
                  se['net_pct']))
        trsi.clear_cache()


def sec_intrabar(args):
    import fgf
    import trsi
    rng = np.random.default_rng(11)
    modes = ('Tick', 'Candle open', 'Candle close')
    for pair, tf in (('BTC', '5'), ('XAU', '15'), ('BTC', '30')):
        base = {}
        for m in modes:
            trsi.clear_cache()
            P = trsi.prepare(pair, tf, {'fgfCheck': m})
            base[m] = (P['buy_ok'].copy(), P['long_cond'].copy())
        key = (pair, tf)
        orig = fgf._BARS[key]
        pert = dict(orig)
        nn = len(orig['high'])
        pert['high'] = orig['high'] + rng.uniform(0.0, 500.0, nn)
        pert['low'] = orig['low'] - rng.uniform(0.0, 500.0, nn)
        fgf._BARS[key] = pert
        try:
            ok = True
            for m in modes:
                trsi.clear_cache()
                fgf._FILTER.clear()
                fgf._DIR.clear()
                P = trsi.prepare(pair, tf, {'fgfCheck': m})
                ok &= np.array_equal(P['buy_ok'], base[m][0]) and np.array_equal(P['long_cond'], base[m][1])
        finally:
            fgf._BARS[key] = orig
        check('T9 garbage chart highs / lows change neither longCond nor buyOk, all three "Check price on" modes '
              '(%s %s, filter 60)' % (pair, tf), ok)
        # controls (the perturbation machinery does reach the module): garbage OPENS change buyOk in "Candle
        # open" only (that mode compares the bar's open, known at the open); garbage CLOSES change longCond
        pert = dict(orig)
        pert['open'] = orig['open'] * rng.uniform(0.9, 1.1, nn)
        fgf._BARS[key] = pert
        try:
            ch = {}
            for m in modes:
                trsi.clear_cache()
                fgf._FILTER.clear()
                P = trsi.prepare(pair, tf, {'fgfCheck': m})
                ch[m] = int((P['buy_ok'] != base[m][0]).sum())
        finally:
            fgf._BARS[key] = orig
        check('T9 control: garbage chart OPENS change buyOk with "Candle open" only (%s %s)' % (pair, tf),
              ch['Candle open'] > 0 and ch['Tick'] == 0 and ch['Candle close'] == 0, 'bars changed %s' % ch)
        pert = dict(orig)
        pert['close'] = orig['close'] * rng.uniform(0.99, 1.01, nn)
        fgf._BARS[key] = pert
        try:
            trsi.clear_cache()
            fgf._FILTER.clear()
            P = trsi.prepare(pair, tf, {})
            nlc = int((P['long_cond'] != base['Tick'][1]).sum())
        finally:
            fgf._BARS[key] = orig
            trsi.clear_cache()
        check('T9 control: garbage chart CLOSES change longCond (%s %s)' % (pair, tf), nlc > 0, '%d bars changed' % nlc)
    for pair in ('BTC', 'XAU'):
        base = {}
        for m in modes:
            trsi.clear_cache()
            P = trsi.prepare(pair, '60', {'fgfCheck': m})
            base[m] = (P['buy_ok'].copy(), P['long_cond'].copy())
        b1 = fgf._bars(pair, '1')
        orig = fgf._BARS[(pair, '1')]
        pert = dict(orig)
        nn = len(orig['close'])
        for c in ('open', 'high', 'low', 'close'):
            pert[c] = orig[c] * rng.uniform(0.5, 1.5, nn)
        fgf._BARS[(pair, '1')] = pert
        try:
            ok = True
            for m in modes:
                trsi.clear_cache()
                fgf._FILTER.clear()
                fgf._DIR.clear()
                P = trsi.prepare(pair, '60', {'fgfCheck': m})
                ok &= np.array_equal(P['buy_ok'], base[m][0]) and np.array_equal(P['long_cond'], base[m][1])
        finally:
            fgf._BARS[(pair, '1')] = orig
        del b1
        check('T9 garbage 1-minute bars (the inside of every 60-minute bar) change nothing (%s 60, three modes)' % pair,
              ok)
        trsi.clear_cache()


def sec_interface(args):
    import trsi

    def raises(fn, exc=ValueError):
        try:
            fn()
        except exc:
            return True
        return False
    P = trsi.prepare('XAU', '60', {})
    check('T10 unknown key raises', raises(lambda: trsi.prepare('XAU', '60', {'fgfTF': '60'})))
    check('T10 unknown exit key raises', raises(lambda: trsi.simulate(P, {'rsiLen': 3})))
    check('T10 inv / trsiInv disagreeing raises', raises(lambda: trsi.simulate(P, {'inv': True, 'trsiInv': False})))
    check('T10 bad path / cost / rsiFlat / fgfCheck / rsiLen raise',
          raises(lambda: trsi.simulate(P, {'path': 'x'})) and raises(lambda: trsi.simulate(P, {'cost': 'x'}))
          and raises(lambda: trsi.prepare('XAU', '60', {'rsiFlat': 'x'}))
          and raises(lambda: trsi.prepare('XAU', '60', {'fgfCheck': 'x'}))
          and raises(lambda: trsi.prepare('XAU', '60', {'rsiLen': 0}))
          and raises(lambda: trsi.prepare('XAU', '60', {'rsiLen': 2.5}))
          and raises(lambda: trsi.simulate(P, {'qtyStep': -1})))
    check('T10 display keys accepted and ignored',
          np.array_equal(trsi.prepare('XAU', '60', {'fgfShowBg': False, 'fgsShow': True, 'fgfTblPos': 'top_left'})['buy_ok'],
                         P['buy_ok']))
    t1, s1 = trsi.run('XAU', '60', {'rsiLen': 3, 'exitLvl': 40.0, 'inv': True, 'cost': 'ours'})
    P2 = trsi.prepare('XAU', '60', {'rsiLen': 3})
    R2 = trsi.simulate(P2, {'exitLvl': 40.0, 'trsiInv': True, 'cost': 'ours'})
    check('T10 run == prepare + simulate (alias inv)', frames_equal(t1, trsi.trades(P2, R2))[0]
          and summaries_equal(s1, trsi.summary(P2, R2))[0])
    P3 = trsi.prepare('XAU', '60', {'rsiLen': 3, 'exitLvl': 40.0, 'inv': True, 'cost': 'ours'})
    R3 = trsi.simulate(P3)
    R4 = trsi.simulate(P3, {'trsiInv': False})
    check('T10 exit keys given to prepare are the defaults of simulate (x overrides them)',
          frames_equal(trsi.trades(P3, R3), trsi.trades(P2, R2))[0] and R4['X']['trsiInv'] is False
          and R4['X']['exitLvl'] == 40.0)
    s = trsi.summary(P, trsi.simulate(P))
    need = ('start', 'end', 'bars', 'trades', 'net_pct', 'pf', 'win_pct', 'max_dd_pct', 'max_dd_init_pct', 'long', 'short',
            'raw_long', 'raw_short', 'blocked_long', 'blocked_short', 'half1_pct', 'half2_pct', 'exposure',
            'final_equity', 'exit_rsi', 'exit_end', 'zero_length', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades',
            'avg_bars_held', 'costs', 'sig_bars', 'sig_bars_ok', 'ulp_sig', 'zero_qty', 'eq_le_zero', 'qty_step',
            'path', 'cost', 'inv')
    check('T10 summary has every field of SPEC_trsi section 12', all(k in s for k in need),
          'missing %s' % [k for k in need if k not in s])
    ok = True
    for a in (False, True):
        for b in (False, True):
            for c in (False, True):
                for p in (0.0, 1.5, -1.5):
                    for inv in (False, True):
                        e, cl, side = trsi.decide(p, inv, a, b, c)
                        ok &= not (e and cl)
                        ok &= e == (a and b and (p == 0.0))
                        ok &= cl == (c and ((-p if inv else p) > 0))
                        ok &= side == (-1 if inv else 1)
    check('T10 decide: the two ifs of L713 / L715, never both', ok)


def sec_timing(args):
    import trsi
    t0 = time.time()
    P = trsi.prepare('BTC', '1', {})
    tp = time.time() - t0
    trsi.simulate(P, {})
    ts = []
    for x in ({}, {'trsiInv': True}, {'cost': 'ours', 'path': 'mag'}, {'exitLvl': 40.0}):
        t1 = time.time()
        R = trsi.simulate(P, x)
        ts.append(time.time() - t1)
    t2 = time.time()
    trsi.summary(P, R)
    tsum = time.time() - t2
    check('T11 timing: BTC 1 (%d bars) prepare (filter on) %.2f s < 120 s, simulate %.3f-%.3f s < 1 s, summary %.3f s'
          % (P['n'], tp, min(ts), max(ts), tsum), tp < 120 and max(ts) < 1.0, 'peak RSS %.2f GB' % rss_gb())


SECTIONS = dict(reconcile=sec_reconcile, saved=sec_saved, mag=sec_mag, magref=sec_magref, money=sec_money,
                halves=sec_halves, inv=sec_inv, p3=sec_p3, rsiflat=sec_rsiflat, intrabar=sec_intrabar, interface=sec_interface,
                timing=sec_timing)
PLAN = [('interface',), ('timing',), ('saved',), ('reconcile', 'BTC', '240', '60', '15', '5'), ('reconcile', 'BTC', '1'),
        ('reconcile', 'XAU', '240', '60', '15', '5', '1'), ('reconcile', 'supp', 'BTC', '240', '60', '15', '5', '1'),
        ('reconcile', 'supp', 'XAU', '240', '60', '15', '5', '1'), ('mag',), ('magref',), ('money',), ('halves',), ('inv',), ('p3',),
        ('rsiflat',), ('intrabar',)]


def main():
    if '--section' in sys.argv:
        i = sys.argv.index('--section')
        name = sys.argv[i + 1]
        t0 = time.time()
        SECTIONS[name](sys.argv[i + 2:])
        print('-- section %s: %d PASS, %d FAIL, %.1f s, peak RSS %.2f GB' % (
            name, NPASS[0], NFAIL[0], time.time() - t0, rss_gb()), flush=True)
        return 1 if NFAIL[0] else 0
    t0 = time.time()
    npass = nfail = 0
    rc_all = 0
    for item in PLAN:
        cmd = [sys.executable, '-I', os.path.abspath(__file__), '--section'] + list(item)
        print('== %s' % ' '.join(item), flush=True)
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        sys.stdout.write(p.stdout)
        sys.stdout.flush()
        npass += sum(1 for ln in p.stdout.splitlines() if ln.startswith('PASS '))
        nf = sum(1 for ln in p.stdout.splitlines() if ln.startswith('FAIL '))
        nfail += nf
        if p.returncode != 0 and nf == 0:
            print('FAIL section %s exited with code %d' % (' '.join(item), p.returncode), flush=True)
            nfail += 1
        rc_all = rc_all or p.returncode
    print('TOTAL: %d PASS, %d FAIL, %.1f s' % (npass, nfail, time.time() - t0), flush=True)
    return 1 if (nfail or rc_all) else 0


if __name__ == '__main__':
    sys.exit(main())
