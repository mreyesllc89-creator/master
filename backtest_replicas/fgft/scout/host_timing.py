"""host_timing.py HOST [PAIR] [TF ...]: one process per host. For each (PAIR, TF) cell (default BTC 60 and
BTC 15): time the host's prepare at the host default (the calib_<host>.py DEFAULT_P / SCRIPT_DEFAULT) with
the default filter params, time three simulate runs (path mag, cost ours; the first includes any JIT
compile), then prepare again with fgfTf "15" (zoneMode follow: parent 15, zones 15 / 30 / 60) and compare
the permissions the host actually holds (buyOk / sellOk shares) and the trade count: forwards_ok = the
permissions differ. Writes fgft/scout/out/host_<HOST>.json.
Nothing here edits a canonical module: every host is driven exactly as its calib runner's one() drives it.
"""
import importlib
import json
import os
import sys
import time

W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W)
import numpy as np  # noqa: E402
import fgf  # noqa: E402

OUT = os.path.join(W, 'fgft', 'scout', 'out')
os.makedirs(OUT, exist_ok=True)
PATH, COST = 'mag', 'ours'
FP15 = dict(fgfTf='15', fgfParentTf='15', fgfZTf1='15', fgfZTf2='30', fgfZTf3='60')   # fgfTf "15", zoneMode follow


def perm_share(P, keys):
    out = {}
    for k in keys:
        a = P[k]
        if isinstance(a, tuple):
            a = a[0]
        out[k] = float(np.mean(np.asarray(a, dtype=bool)))
    return out


def make(host):
    """-> (prep(pair, tf, fp) -> P, sim(P, pair, tf) -> summary dict, perm_keys, default description)."""
    if host == 'xpw':
        C = importlib.import_module('calib_xpw')
        import run_tf
        p, unit = C.normalize(C.SCRIPT_DEFAULT, True)
        sig = {k: p[k] for k in C.SIGNAL_DIMS}
        x = {k: p[k] for k in C.EXIT_DIMS}

        def prep(pair, tf, fp):
            perm = None
            if fp:
                start, end = run_tf.WINDOWS[pair]
                df = fgf.fgf_permissions(pair, str(tf), start, end, fp)
                perm = (np.array(df['buyOk'].to_numpy(bool), copy=True), np.array(df['sellOk'].to_numpy(bool), copy=True))
            P = C.prepare(pair, str(tf), sig, perm=perm)
            P['_buyOk'], P['_sellOk'] = P['perm'][0], P['perm'][1]
            return P

        def sim(P, pair, tf):
            C.guard(P, x)
            R = C.simulate(P, x, PATH, unit)
            return dict(C.summary(P, R, x, COST))
        return prep, sim, ('_buyOk', '_sellOk'), dict(p=p, trailUnit=unit, note='SCRIPT_DEFAULT off-grid (DEFAULT_P None)')
    if host == 'apex':
        C = importlib.import_module('calib_apex')
        M = importlib.import_module('apex')
        cfg = C.setting_from(C.DEFAULT)

        def prep(pair, tf, fp):
            return M.prepare(pair, str(tf), {**C.prepare_params(cfg), **fp})

        def sim(S, pair, tf):
            _, s = M.simulate(S, C.exit_params(cfg, PATH, COST))
            return dict(s)
        return prep, sim, ('buy_ok', 'sell_ok'), dict(p=cfg)
    C = importlib.import_module('calib_' + host)
    M = importlib.import_module(host)
    if host == 'amvi':
        p = C.normalize(C.DEFAULT_P, '60')
    else:
        p = C.normalize(C.DEFAULT_P)
    sig = {k: p[k] for k in C.SIGNAL_DIMS}
    x = {k: p[k] for k in C.EXIT_DIMS}
    if 'fgfOn' in sig and not sig['fgfOn']:
        # the search runs the filter ON (gvl's file default is OFF: every permission true, no filter input
        # can matter); the host default's other inputs stay
        sig['fgfOn'] = True
        desc_note = 'fgfOn forced True (file default False)'
    else:
        desc_note = ''

    def sp_of(tf):
        if host == 'amvi':
            return C.signal_params(sig, str(tf))
        return C.signal_params(sig)

    def X_of(pair, tf):
        if host in ('xpw23', 'hrd', 'trsi'):
            return C.exit_params(x, PATH, COST)
        return C.exit_params(x, pair, str(tf), PATH, COST)

    def prep(pair, tf, fp):
        return M.prepare(pair, str(tf), {**sp_of(tf), **fp})

    def sim(P, pair, tf):
        R = M.simulate(P, X_of(pair, tf))
        if host == 'hrd':
            return dict(M.summary_fast(P, R))
        return dict(M.summary(P, R))
    keys = {'xpw23': ('buyOk', 'sellOk'), 'hrd': ('buy_ok', 'sell_ok'), 'danny': ('buy_ok', 'sell_ok'),
            'gvl': ('buyOk', 'sellOk'), 'fgds': ('buyOk', 'sellOk'), 'amvi': ('dirUp', 'dirDn'),
            'fgv5': ('buyOk', 'sellOk'), 'trsi': ('buy_ok',)}[host]
    return prep, sim, keys, dict(p=p, note=desc_note)


def pick(s):
    keep = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades', 'pf', 'max_dd_pct')
    out = {}
    for k in keep:
        v = s.get(k)
        if isinstance(v, (np.floating, float)):
            v = float(v)
            if v != v:
                v = None
        elif isinstance(v, (np.integer, int)):
            v = int(v)
        out[k] = v
    return out


def main():
    host = sys.argv[1]
    pair = sys.argv[2] if len(sys.argv) > 2 else 'BTC'
    tfs = sys.argv[3:] or ['60', '15']
    t_imp = time.time()
    prep, sim, keys, desc = make(host)
    t_imp = time.time() - t_imp
    res = {'host': host, 'pair': pair, 'import_s': round(t_imp, 3), 'default': {k: str(v) for k, v in desc.items()}, 'cells': {}}
    for tf in tfs:
        r = {}
        t0 = time.time()
        P = prep(pair, tf, {})
        r['prepare_default_s'] = round(time.time() - t0, 3)
        r['perm_default'] = perm_share(P, keys)
        sims = []
        for i in range(3):
            t0 = time.time()
            s = sim(P, pair, tf)
            sims.append(round(time.time() - t0, 4))
        r['simulate_s'] = sims
        r['simulate_steady_s'] = min(sims[1:])
        r['summary_default'] = pick(s)
        t0 = time.time()
        P15 = prep(pair, tf, dict(FP15))
        r['prepare_fgfTf15_s'] = round(time.time() - t0, 3)
        r['perm_fgfTf15'] = perm_share(P15, keys)
        s15 = sim(P15, pair, tf)
        r['summary_fgfTf15'] = pick(s15)
        # a second prepare of the default again (module caches warm): the cost of a prepare whose
        # signals and permissions are already cached
        t0 = time.time()
        P0 = prep(pair, tf, {})
        r['prepare_default_again_s'] = round(time.time() - t0, 3)
        r['perms_differ'] = any(abs(r['perm_default'][k] - r['perm_fgfTf15'][k]) > 1e-12 for k in keys)
        r['trades_differ'] = r['summary_default']['trades'] != r['summary_fgfTf15']['trades']
        res['cells'][tf] = r
        print(f'{host} {pair} {tf}: prepare {r["prepare_default_s"]:.2f}s (again {r["prepare_default_again_s"]:.2f}s, '
              f'fgfTf15 {r["prepare_fgfTf15_s"]:.2f}s) simulate {sims} | perms default {r["perm_default"]} '
              f'fgfTf15 {r["perm_fgfTf15"]} | trades {r["summary_default"]["trades"]} vs {r["summary_fgfTf15"]["trades"]} '
              f'| forwards_ok={r["perms_differ"]}', flush=True)
    res['forwards_ok'] = all(c['perms_differ'] for c in res['cells'].values())
    name = f'host_{host}.json' if tfs == ['60', '15'] and pair == 'BTC' else f'host_{host}_{pair}_{"_".join(tfs)}.json'
    json.dump(res, open(os.path.join(OUT, name), 'w'), indent=1)
    print('wrote', os.path.join(OUT, name), 'forwards_ok', res['forwards_ok'])


if __name__ == '__main__':
    main()
