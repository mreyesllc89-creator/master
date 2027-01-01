"""Execution variants of the order simulation, for the improvement study. The verified engine
(amvi_engine.simulate) is not changed; simulate_x is a copy of it with two options:

  entry by limit order   at the signal candle's close the entry is not a market order for the
                         next open but a limit order at the close minus (long) / plus (short)
                         lim_off x the exit ATR, rounded to the tick away from the market, valid
                         for lim_bars candles. It fills only when price trades through it by at
                         least one tick (found second by second), at its own price, as a maker.
                         A signal against an open position closes that position at the next
                         open (market) and places the new entry as a limit order. Stop and
                         target are set from the fill price; the time stop counts from the
                         candle of the fill. A limit order not filled by the end of its last
                         candle is cancelled.
  volatility gate        no new trade on a signal candle whose exit ATR is below min_atr_pct
                         percent of its close (commission in R is 2 x fee / (Stop x ATR%)).

With limit entries a target, also a limit order, fills only when price goes a tick beyond it
(run_x's tp_ticks; the limit-entry Pine files set backtest_fill_limits_assumption=1, which
TradingView applies to both). With entry_mode = 0 and min_atr_pct = 0, simulate_x gives exactly simulate's trades
(test_exec.py checks it). Fees are charged outside (trades_x): maker on limit fills (limit
entries, targets), taker on everything else.
"""
import math
import os

import numpy as np
from numba import njit

import amvi_engine as E
import space
import sweep

X_STOP, X_TP, X_TRAIL, X_REV, X_VOL, X_TIME, X_END = E.X_STOP, E.X_TP, E.X_TRAIL, E.X_REV, E.X_VOL, E.X_TIME, E.X_END
EPS = E.EPS
TAKER, MAKER = 0.0005, 0.0002      # Binance USDT-M regular user (VIP 0); Bitget: 0.06% / 0.02%
BITGET_TAKER, BITGET_MAKER = 0.0006, 0.0002
# The execution the whole pipeline uses (sweep.evaluate, final_eval.trades_for): "market" (the
# calibration of REPORT.md) or "limit" (entry by limit order at the signal close, valid
# LIM_BARS candles; maker fee on limit fills). Set with the environment variable AMVI_EXEC.
LIM_OFF, LIM_BARS = 0.0, 1


def mode():
    m = os.environ.get("AMVI_EXEC", "market")
    if m not in ("market", "limit"):
        raise ValueError(f"AMVI_EXEC={m}")
    return m


def run_mode(ft, chart_tf, ep, slip_ticks=1, start_ms=None, end_ms=None, signals=None, walk="fine", trail_reset=False):
    """The trades of the pipeline's execution, before costs. In limit mode the arrays also carry
    tp (exit by target) so that the commission can be split into maker and taker parts."""
    if mode() == "market":
        return E.run(ft, chart_tf, ep, fee=0.0, slip_ticks=slip_ticks, start_ms=start_ms, end_ms=end_ms, signals=signals,
                     walk=walk, trail_reset=trail_reset)
    tr = run_x(ft, chart_tf, ep, entry_mode=1, lim_off=LIM_OFF, lim_bars=LIM_BARS, fee=0.0, slip_ticks=slip_ticks,
               start_ms=start_ms, end_ms=end_ms, signals=signals, walk=walk, trail_reset=trail_reset)
    for k in ("n_limit", "n_unfilled", "n_gated"):
        tr.pop(k)
    return tr


def fee_units(tr, base_fee, uniform=False, maker=None, taker=None):
    """Commission of every trade in units of base_fee x price / risk, so that base_fee x units
    is the commission in R. Market mode (or uniform, as TradingView's tester charges it): entry
    and exit at base_fee. Limit mode: the limit entry and a target at the maker fee, every
    other exit at the taker fee (maker / taker default to MAKER / TAKER)."""
    if mode() == "market" or uniform:
        return (tr["entry_px"] + tr["exit_px"]) / tr["risk"]
    mk = MAKER if maker is None else maker
    tk = TAKER if taker is None else taker
    f_out = np.where(tr["why"] == X_TP, mk, tk)
    return (mk * tr["entry_px"] + f_out * tr["exit_px"]) / tr["risk"] / base_fee


@njit(cache=True)
def _walk_x(bo, bh, bl, bc, pos, stop, limit, use_trail, act_px, off_dist, trail_on, best, slip, tp_tol):
    """amvi_engine._walk, except that the target (a limit order) fills only when price goes
    tp_tol beyond it (TradingView's backtest_fill_limits_assumption, in price units)."""
    s_eff = stop
    is_trail = False
    if trail_on:
        ts = best - pos * off_dist
        if np.isnan(s_eff) or pos * (ts - s_eff) > 0:
            s_eff = ts
            is_trail = True
    if not np.isnan(s_eff) and pos * (bo - s_eff) <= EPS:
        return (X_TRAIL if is_trail else X_STOP), bo - pos * slip, trail_on, best
    if not np.isnan(limit) and pos * (bo - limit) >= tp_tol - EPS:
        return X_TP, bo, trail_on, best
    if use_trail and pos * (bo - act_px) >= -EPS:
        if not trail_on:
            trail_on = True
            best = bo
        elif pos * (bo - best) > 0:
            best = bo
    high_first = (bh - bo) < (bo - bl) - EPS
    p0 = bo
    for seg in range(3):
        if seg == 0:
            p1 = bh if high_first else bl
        elif seg == 1:
            p1 = bl if high_first else bh
        else:
            p1 = bc
        if p1 == p0:
            continue
        if pos * (p1 - p0) > 0:
            if not np.isnan(limit) and pos * (p1 - limit) >= tp_tol - EPS:
                return X_TP, limit, trail_on, best
            if use_trail and pos * (p1 - act_px) >= -EPS:
                if not trail_on:
                    trail_on = True
                    best = p1
                elif pos * (p1 - best) > 0:
                    best = p1
        else:
            s_eff = stop
            is_trail = False
            if trail_on:
                ts = best - pos * off_dist
                if np.isnan(s_eff) or pos * (ts - s_eff) > 0:
                    s_eff = ts
                    is_trail = True
            if not np.isnan(s_eff) and pos * (p1 - s_eff) <= EPS:
                return (X_TRAIL if is_trail else X_STOP), s_eff - pos * slip, trail_on, best
        p0 = p1
    return 0, 0.0, trail_on, best


@njit(cache=True)
def simulate_x(ct, co, cc, ci0, ci1, catr, mt, mo, mh, ml, mc, trig, zone, volc,
               inverted, sl, tp, use_trail, trail_act, trail_off, use_vol_exit, max_bars, wait,
               fee, slip_ticks, mintick, i_start, i_end, tf_ms,
               fine, ms0, ms1, fh, fl, st, so, sh, sl_, sc, pmult, trail_reset,
               entry_mode, lim_off, lim_bars, min_atr_pct, tp_ticks):
    cap = 2 * (i_end - i_start) + 4
    tp_tol = tp_ticks * mintick
    e_t = np.empty(cap, np.int64)
    x_t = np.empty(cap, np.int64)
    dr = np.empty(cap, np.int8)
    e_px = np.empty(cap)
    x_px = np.empty(cap)
    risk = np.empty(cap)
    r_net = np.empty(cap)
    why = np.empty(cap, np.int8)
    sbar = np.empty(cap, np.int64)
    nt = 0

    slip = slip_ticks * mintick
    pos = 0
    entry_px = 0.0
    entry_time = 0
    entry_bar = -1
    sig_bar = -1
    entry_atr = np.nan
    risk_dist = 1.0
    stop = np.nan
    limit = np.nan
    act_px = np.nan
    off_dist = 0.0
    trail_on = False
    best = 0.0
    pend_dir = 0
    pend_close = 0
    pend_ref = 0.0
    last_sig = -1
    # the pending limit entry
    lim_dir = 0
    lim_px = 0.0
    lim_until = -1
    lim_atr = np.nan
    lim_sig = -1
    n_limit = 0
    n_unfilled = 0
    n_gated = 0

    for i in range(i_start, i_end):
        o = co[i]
        if pos != 0 and (pend_close != 0 or pend_dir == -pos):
            px = o - pos * slip
            e_t[nt] = entry_time
            x_t[nt] = ct[i]
            dr[nt] = pos
            e_px[nt] = entry_px
            x_px[nt] = px
            risk[nt] = risk_dist
            r_net[nt] = (pos * (px - entry_px) - fee * (px + entry_px)) / risk_dist
            why[nt] = X_REV if pend_dir == -pos else pend_close
            sbar[nt] = sig_bar
            nt += 1
            pos = 0
        if pend_dir != 0 and pos == 0:
            pos = pend_dir
            entry_px = o + pos * slip
            entry_time = ct[i]
            entry_bar = i
            sig_bar = i - 1
            risk_dist = sl * entry_atr
            stop = pend_ref - pos * entry_atr * sl if sl > 0 else np.nan
            limit = pend_ref + pos * entry_atr * tp if tp > 0 else np.nan
            trail_on = False
            if use_trail:
                a_t = max(1.0, E._round_half_up(entry_atr * trail_act / mintick))
                o_t = max(1.0, E._round_half_up(entry_atr * trail_off / mintick))
                act_px = entry_px + pos * a_t * mintick
                off_dist = o_t * mintick
        pend_dir = 0
        pend_close = 0

        # ---- a pending limit entry: does it fill inside this bar? ----
        j_from = ci0[i]
        k_from = -1
        if lim_dir != 0 and pos == 0:
            filled = False
            for j in range(ci0[i], ci1[i]):
                if lim_dir > 0:
                    through = ml[j] <= lim_px - mintick + EPS
                else:
                    through = mh[j] >= lim_px + mintick - EPS
                if not through:
                    continue
                fill_t = mt[j]
                kf = -1
                if fine and ms1[j] > ms0[j]:
                    for k in range(ms0[j], ms1[j]):
                        if lim_dir > 0:
                            hit = sl_[k] / pmult <= lim_px - mintick + EPS
                        else:
                            hit = sh[k] / pmult >= lim_px + mintick - EPS
                        if hit:
                            kf = k
                            fill_t = np.int64(st[k]) * 1000
                            break
                    if kf < 0:
                        continue      # the minute's own bar shows it, its seconds do not (off-market print)
                pos = lim_dir
                entry_px = lim_px
                entry_time = fill_t
                entry_bar = i
                sig_bar = lim_sig
                entry_atr = lim_atr
                risk_dist = sl * entry_atr
                stop = entry_px - pos * entry_atr * sl if sl > 0 else np.nan
                limit = entry_px + pos * entry_atr * tp if tp > 0 else np.nan
                trail_on = False
                if use_trail:
                    a_t = max(1.0, E._round_half_up(entry_atr * trail_act / mintick))
                    o_t = max(1.0, E._round_half_up(entry_atr * trail_off / mintick))
                    act_px = entry_px + pos * a_t * mintick
                    off_dist = o_t * mintick
                lim_dir = 0
                filled = True
                if kf >= 0:
                    j_from = j
                    k_from = kf
                else:
                    j_from = j + 1     # no seconds: exits are checked from the next minute on
                break
            if not filled and i >= lim_until:
                lim_dir = 0
                n_unfilled += 1

        # ---- stop / target / trailing stop inside the bar ----
        if pos != 0:
            for j in range(j_from, ci1[i]):
                reason = 0
                xp = 0.0
                xt = mt[j]
                if j == j_from and k_from >= 0:
                    # the rest of the minute in which the limit entry filled, second by second
                    for k in range(k_from + 1, ms1[j]):
                        reason, xp, trail_on, best = _walk_x(so[k] / pmult, sh[k] / pmult, sl_[k] / pmult, sc[k] / pmult,
                                                           pos, stop, limit, use_trail, act_px, off_dist, trail_on, best, slip, tp_tol)
                        if reason != 0:
                            xt = np.int64(st[k]) * 1000
                            break
                elif fine and ms1[j] > ms0[j]:
                    fav = fh[j] if pos > 0 else fl[j]
                    adv = fl[j] if pos > 0 else fh[j]
                    s_eff = stop
                    if trail_on:
                        ts = best - pos * off_dist
                        if np.isnan(s_eff) or pos * (ts - s_eff) > 0:
                            s_eff = ts
                    stop_hit = (not np.isnan(s_eff)) and pos * (adv - s_eff) <= EPS
                    lim_hit = (not np.isnan(limit)) and pos * (fav - limit) >= tp_tol - EPS
                    ratchet = use_trail and pos * (fav - act_px) >= -EPS and ((not trail_on) or pos * (fav - best) > 0)
                    trail_intra = ratchet and pos * (fav - adv) >= off_dist - EPS
                    if not (stop_hit or lim_hit or trail_intra):
                        if ratchet:
                            trail_on = True
                            best = fav
                        continue
                    for k in range(ms0[j], ms1[j]):
                        reason, xp, trail_on, best = _walk_x(so[k] / pmult, sh[k] / pmult, sl_[k] / pmult, sc[k] / pmult,
                                                           pos, stop, limit, use_trail, act_px, off_dist, trail_on, best, slip, tp_tol)
                        if reason != 0:
                            xt = np.int64(st[k]) * 1000
                            break
                else:
                    reason, xp, trail_on, best = _walk_x(mo[j], mh[j], ml[j], mc[j],
                                                         pos, stop, limit, use_trail, act_px, off_dist, trail_on, best, slip, tp_tol)
                if reason != 0:
                    e_t[nt] = entry_time
                    x_t[nt] = xt
                    dr[nt] = pos
                    e_px[nt] = entry_px
                    x_px[nt] = xp
                    risk[nt] = risk_dist
                    r_net[nt] = (pos * (xp - entry_px) - fee * (xp + entry_px)) / risk_dist
                    why[nt] = reason
                    sbar[nt] = sig_bar
                    nt += 1
                    pos = 0
                    break

        # ---- the script's single execution at this bar's close ----
        want = 0
        z = zone[i]
        if trig[i] and z != 0 and (wait == 0 or last_sig < 0 or i - last_sig > wait):
            want = -z if inverted else z
        go = 0
        if want > 0 and pos <= 0:
            go = 1
        elif want < 0 and pos >= 0:
            go = -1
        a = catr[i]
        if go != 0 and min_atr_pct > 0 and not np.isnan(a) and a / cc[i] * 100.0 < min_atr_pct:
            go = 0
            n_gated += 1
        if go != 0:
            if sl > 0 and not np.isnan(a) and a > 0:
                last_sig = i
                if entry_mode == 0:
                    entry_atr = a
                    pend_dir = go
                    pend_ref = cc[i]
                else:
                    if pos == -go:
                        pend_close = X_REV
                    if lim_dir != 0:
                        n_unfilled += 1      # a pending limit replaced by the new one
                    lim_dir = go
                    lim_atr = a
                    lim_sig = i
                    lim_until = i + lim_bars
                    off = lim_off * a
                    if go > 0:
                        lim_px = math.floor((cc[i] - off) / mintick + 1e-9) * mintick
                    else:
                        lim_px = math.ceil((cc[i] + off) / mintick - 1e-9) * mintick
                    n_limit += 1
            elif pos == -go:
                pend_close = X_REV
        if pos != 0:
            if not np.isnan(entry_atr):
                if sl > 0:
                    stop = entry_px - pos * entry_atr * sl
                if tp > 0:
                    limit = entry_px + pos * entry_atr * tp
            if trail_reset:
                trail_on = False
            if use_vol_exit and volc[i]:
                pend_close = X_VOL
            if max_bars > 0 and i - entry_bar >= max_bars:
                pend_close = X_TIME

    if pos != 0:
        last = i_end - 1
        px = cc[last]
        e_t[nt] = entry_time
        x_t[nt] = ct[last] + tf_ms
        dr[nt] = pos
        e_px[nt] = entry_px
        x_px[nt] = px
        risk[nt] = risk_dist
        r_net[nt] = (pos * (px - entry_px) - fee * (px + entry_px)) / risk_dist
        why[nt] = X_END
        sbar[nt] = sig_bar
        nt += 1
    return (e_t[:nt], x_t[:nt], dr[:nt], e_px[:nt], x_px[:nt], risk[:nt], r_net[:nt], why[:nt], sbar[:nt],
            n_limit, n_unfilled, n_gated)


def run_x(ft, chart_tf, p, entry_mode=0, lim_off=0.0, lim_bars=1, min_atr_pct=0.0, fee=0.0, slip_ticks=1,
          start_ms=None, end_ms=None, signals=None, walk="fine", trail_reset=False, tp_ticks=None):
    """E.run with the execution options. Returns the trade arrays plus n_limit (limit orders
    placed), n_unfilled (cancelled or replaced unfilled) and n_gated (signals the gate stopped)."""
    ch = ft.mk.tf(chart_tf)
    if signals is None:
        trig, volc, _ = E.trigger_arrays(ft, chart_tf, p)
        zone = E.zone_array(ft, chart_tf, p)
    else:
        trig, volc, zone = signals
    i0 = 0 if start_ms is None else int(np.searchsorted(ch.t, start_ms, side="left"))
    i1 = len(ch) if end_ms is None else int(np.searchsorted(ch.t, end_ms, side="left"))
    i0 = max(i0 - 1, 0)
    w = E.walk_args(ft, chart_tf, walk)
    out = simulate_x(ch.t, ch.o, ch.c, w[0], w[1], ft.atr(chart_tf, p["exit_atr"]),
                     w[2], w[3], w[4], w[5], w[6], trig, zone, volc,
                     bool(p["inverted"]), float(p["sl"]), float(p["tp"]), bool(p["trail"]),
                     float(p["trail_act"]), float(p["trail_off"]), bool(p["vol_exit"]),
                     int(p["max_bars"]), int(p["wait"]), float(fee), float(slip_ticks), E.MINTICK,
                     i0, i1, chart_tf * E.MIN_MS,
                     *w[7:17], float(w[17]), bool(trail_reset),
                     int(entry_mode), float(lim_off), int(lim_bars), float(min_atr_pct),
                     int((1 if entry_mode == 1 else 0) if tp_ticks is None else tp_ticks))
    keys = ("entry_t", "exit_t", "dir", "entry_px", "exit_px", "risk", "r", "why", "sig_bar")
    d = dict(zip(keys, out[:9]))
    d["n_limit"], d["n_unfilled"], d["n_gated"] = int(out[9]), int(out[10]), int(out[11])
    return d


def trades_x(ft, fund, chart_tf, p, start, end, entry_mode=0, lim_off=0.0, lim_bars=1, min_atr_pct=0.0,
             taker=TAKER, maker=MAKER, maker_targets=False, slip=1, funding=True, walk="fine", signals=None):
    """final_eval.trades_for with the execution options and maker / taker commission:
    a limit entry pays `maker`, a market entry `taker`; a target exit pays `maker` when
    maker_targets (it is a limit order) else `taker`; every other exit `taker`."""
    ep = E.P(**space.engine_params(p))
    tr = run_x(ft, chart_tf, ep, entry_mode, lim_off, lim_bars, min_atr_pct, fee=0.0, slip_ticks=slip,
               start_ms=sweep.ms(start), end_ms=sweep.ms(end), walk=walk, signals=signals)
    keep = tr["entry_t"] >= sweep.ms(start)
    info = {k: tr.pop(k) for k in ("n_limit", "n_unfilled", "n_gated")}
    tr = {k: v[keep] for k, v in tr.items()}
    f_in = maker if entry_mode == 1 else taker
    f_out = np.where((tr["why"] == X_TP) & maker_targets, maker, taker)
    fee_r = (f_in * tr["entry_px"] + f_out * tr["exit_px"]) / tr["risk"]
    fd = fund.paid(tr["entry_t"], tr["exit_t"], tr["dir"].astype(np.float64), tr["entry_px"], tr["risk"]) if (funding and fund is not None) else np.zeros(fee_r.size)
    tr["gross"] = tr["r"]
    tr["fee_r"] = fee_r
    tr["fund_r"] = fd
    tr["r"] = tr["gross"] - fee_r - fd
    tr.update(info)
    return tr
