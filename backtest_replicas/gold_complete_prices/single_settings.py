"""Single settings, scored exactly as the calibrations score them (1-minute fills, our costs). One process per price set.
usage: single_settings.py WORKDIR SETTINGS.json OUT.json

SETTINGS: a list of {id, module, pair, tf, p, path, cost}; module = calib_<strategy> (or calib_fgft with a field "host");
p = the setting, with the names of the p_ columns of the calibration files."""
import importlib, json, os, sys, time
W, fn, out = sys.argv[1:4]; os.chdir(W); sys.path[:0] = [W, W + '/fgft']
J = json.load(open(fn)); res = {}; t0 = time.time(); mods = {}
KEEP = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'net_r', 'h1_r', 'h2_r', 'pf', 'max_dd_pct', 'h1_trades', 'h2_trades')
for j in J:
    if j['module'] == 'calib_fgft':
        M = mods.setdefault('calib_fgft', importlib.import_module('calib_fgft')); r = M.one(j['host'], j['pair'], j['tf'], j['p'], j['path'], j['cost'])
    else:
        M = mods.setdefault(j['module'], importlib.import_module(j['module'])); r = M.one(j['pair'], j['tf'], j['p'], j['path'], j['cost'])
    res[j['id']] = {k: (None if r.get(k) is None else float(r[k])) for k in KEEP if k in r}
json.dump(res, open(out, 'w')); print(len(res), 'settings', round(time.time() - t0, 1), 's')
