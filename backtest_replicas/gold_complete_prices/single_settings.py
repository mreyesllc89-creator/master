"""Single settings, scored exactly as the calibrations score them (1-minute fills, our costs). One process per price set.
usage: single_settings.py WORKDIR SETTINGS.json OUT.json [FIRST_DAY LAST_DAY]

SETTINGS: a list of {id, module, pair, tf, p, path, cost}; module = calib_<strategy> (or calib_fgft with a field "host");
p = the setting, with the names of the p_ columns of the calibration files.
FIRST_DAY LAST_DAY (YYYY-MM-DD, UTC): another gold period than 2017-01-02 to 2018-06-19, for years the setting was not chosen on."""
import calendar, importlib, json, os, sys, time
W, fn, out = sys.argv[1:4]; J = json.load(open(fn)); out = os.path.abspath(out); os.chdir(W); sys.path[:0] = [W, W + '/fgft']; res = {}; t0 = time.time()
mods = {j['module']: importlib.import_module(j['module']) for j in J}
if len(sys.argv) > 5:                                      # the strategy modules each hold the tested period in WINDOWS
    day = lambda s: calendar.timegm(time.strptime(s, '%Y-%m-%d')); w = [m.WINDOWS for m in list(sys.modules.values()) if isinstance(getattr(m, 'WINDOWS', None), dict) and 'XAU' in m.WINDOWS]
    assert w, 'no period found'
    for x in w: x['XAU'] = (day(sys.argv[4]), day(sys.argv[5]))
KEEP = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'net_r', 'h1_r', 'h2_r', 'pf', 'max_dd_pct', 'h1_trades', 'h2_trades')
for j in J:
    M = mods[j['module']]; a = (j['pair'], j['tf'], j['p'], j['path'], j['cost']); r = M.one(j['host'], *a) if j['module'] == 'calib_fgft' else M.one(*a)
    res[j['id']] = {k: (None if r.get(k) is None else float(r[k])) for k in KEEP if k in r}
json.dump(res, open(out, 'w')); print(len(res), 'settings', round(time.time() - t0, 1), 's')
