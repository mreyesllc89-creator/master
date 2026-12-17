"""In-sample re-run of every listed setting (pull.json) through calib_fgft.one (the function behind --one):
mag/ours (reproduction), tv/ours, mag/stress. One process; host warm-up shared per cell. Appends JSONL."""
import sys, os, json, time, math
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W); sys.path.insert(0, W + '/fgft')
import calib_fgft as R
items = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pull.json')))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'insample_paths.jsonl')
done = set()
if os.path.exists(OUT):
    for line in open(OUT):
        d = json.loads(line); done.add((d['host'], d['pair'], d['tf'], json.dumps(d['p'], sort_keys=True), d['path'], d['cost']))
KEEP = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades', 'pf', 'max_dd_pct', 'perm_buy_share', 'perm_sell_share', 'floor_ok')
shared = {}
order = sorted(range(len(items)), key=lambda i: (items[i]['host'], items[i]['pair'], items[i]['tf']))
for i in order:
    e = items[i]; host, pair, tf, p = e['host'], e['pair'], e['tf'], e['p']
    key = (host, pair, tf)
    for path, cost in (('mag', 'ours'), ('tv', 'ours'), ('mag', 'stress')):
        k = (host, pair, tf, json.dumps(p, sort_keys=True), path, cost)
        if k in done: continue
        t0 = time.time()
        try:
            if key not in shared:
                shared[key] = R.get_host(host).warm(pair, tf)
            o = R.one(host, pair, tf, p, path, cost, shared=shared[key])
            s = {kk: (None if isinstance(o.get(kk), float) and not math.isfinite(o[kk]) else o.get(kk)) for kk in KEEP}
            s = {kk: (v.item() if hasattr(v, 'item') else v) for kk, v in s.items()}
            ex = {kk: int(v) for kk, v in o.items() if kk.startswith('exit_')}
            rec = dict(host=host, pair=pair, tf=tf, kind=e['kind'], p=p, path=path, cost=cost, summary=s, exits=ex, seconds=round(time.time() - t0, 2))
        except Exception as ex_:
            rec = dict(host=host, pair=pair, tf=tf, kind=e['kind'], p=p, path=path, cost=cost, error=repr(ex_)[:400], seconds=round(time.time() - t0, 2))
        with open(OUT, 'a') as f:
            f.write(json.dumps(rec, default=str) + '\n')
        print(host, pair, tf, path, cost, rec.get('summary', rec.get('error')), rec['seconds'], flush=True)
    # free the cell's warm data when the next item is another cell
    nxt = order[order.index(i) + 1] if order.index(i) + 1 < len(order) else None
    if nxt is None or (items[nxt]['host'], items[nxt]['pair'], items[nxt]['tf']) != key:
        shared.pop(key, None)
        try:
            R.get_host(host).clear_setting_caches()
        except Exception:
            pass
        import gc; gc.collect()
print('ALL DONE', flush=True)
