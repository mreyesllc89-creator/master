"""trailing_singles.py: single trailing settings on the prices in FOLDER/data, scored like the sweeps
(1-minute fills, our costs). For the best settings of the sweeps on moved prices.

usage: trailing_singles.py FOLDER SETTINGS.json OUT.json

SETTINGS is a list of {id, strategy, tf, filter, exit}: strategy xpw, apex or hrd, tf in minutes as
text, filter "off" or "on", exit = the values of the sweep grid, for example
  xpw   {"trailOn": true, "trailAct": 0.75, "trailOff": 1.5, "slOn": true, "slDist": 2}
  apex  {"trailOn": true, "trailAct": 0.15, "trailOff": 1.5, "useTarget": true}
  hrd   {"trailOn": true, "trailAct": 0.3, "trailOff": 1, "InpTpPct": 4, "InpExitCandles": 20}
Use a new process for every set of prices: the strategy modules remember candles.
"""
import json
import os
import sys

NAN = float('nan')
KEEP = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct')


def value(x):
    return NAN if x is None else float(x)


def xpw(jobs):
    import run_tf
    import sweep_core as sc
    start, end = run_tf.WINDOWS['XAU']
    sc._IMPORTED_MTIMES = None                  # never use the signal cache of other prices
    sc.warmup()
    out = {}
    for tf in dict.fromkeys(j['tf'] for j in jobs):
        sig, perm = sc.load_inputs('XAU', tf, verbose=False)
        sub = None
        for flt in ('off', 'on'):
            todo = [j for j in jobs if j['tf'] == tf and j['filter'] == flt]
            if not todo:
                continue
            prep = sc.prep('XAU', tf, sig, perm, flt == 'on')
            if tf != '1':
                sub = sub if sub is not None else sc.sub_bars('XAU', tf, prep['rows'])
                prep['sub'] = sub
            for j in todo:
                e = j['exit']
                cfg = dict(tag='grid', trailOn=bool(e['trailOn']), trailUnit='percent', trailAct=value(e['trailAct']),
                           trailOff=value(e['trailOff']), slOn=bool(e['slOn']), slDist=value(e['slDist']))
                run = sc.run_cfg(prep, cfg, 'tv' if tf == '1' else 'mag')
                r = sc.metrics_fast('XAU', run, prep['t_close'], start, end)['cost']
                out[j['id']] = {k: float(r[k]) for k in KEEP}
    return out


def apex_or_hrd(name, jobs):
    strategy, sweep = __import__(name), __import__('sweep_' + name)
    out = {}
    for tf, flt in dict.fromkeys((j['tf'], j['filter']) for j in jobs):
        prep = strategy.prepare('XAU', tf, {'fgfOn': flt == 'on', 'reverse': False})
        if tf != '1':
            prep['sub'] = strategy.sub_bars(prep) if name == 'apex' else strategy.get_sub(prep)
        for j in jobs:
            if (j['tf'], j['filter']) != (tf, flt):
                continue
            e = dict(j['exit'], trailAct=value(j['exit'].get('trailAct')), trailOff=value(j['exit'].get('trailOff')))
            run = strategy.simulate(prep, sweep.exit_params(e, 'tv' if tf == '1' else 'mag', 'ours'))
            r = run[1] if name == 'apex' else strategy.summary_fast(prep, run)
            out[j['id']] = {k: float(r[k]) for k in KEEP}
    return out


if __name__ == '__main__':
    folder, settings, target = (os.path.abspath(p) for p in sys.argv[1:4])
    todo = json.load(open(settings))
    os.chdir(folder)
    sys.path.insert(0, folder)
    result = {}
    for s in ('xpw', 'apex', 'hrd'):
        mine = [j for j in todo if j['strategy'] == s]
        if mine:
            result.update(xpw(mine) if s == 'xpw' else apex_or_hrd(s, mine))
    json.dump(result, open(target, 'w'))
    print(len(result), 'settings')
