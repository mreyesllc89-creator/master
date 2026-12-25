import json, math
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
S = json.load(open(W + '/out/fgft_summary.json'))
items = json.load(open('pull.json'))
runs = {}
for line in open('insample_paths.jsonl'):
    d = json.loads(line); runs[(d['host'], d['pair'], d['tf'], json.dumps(d['p'], sort_keys=True), d['path'], d['cost'])] = d
def pk(p):
    q = dict(p); q['lastLen'] = None if q.get('lastLen') is None else float(q['lastLen']); return json.dumps(q, sort_keys=True)
btcb = {}
for r in S['btcb']['runs']:
    q = dict(r['p']); q['lastLen'] = None if q.get('lastLen') is None else float(q['lastLen'])
    btcb[(r['host'], r['tf'], json.dumps(q, sort_keys=True))] = r
def f(x): return 'NA' if x is None else f'{x:+.2f}'
rows = []
for e in items:
    host, pair, tf, p = e['host'], e['pair'], e['tf'], e['p']
    key = json.dumps(p, sort_keys=True)
    g = lambda path, cost: runs.get((host, pair, tf, key, path, cost), {}).get('summary')
    mo, to, ms = g('mag', 'ours'), g('tv', 'ours'), g('mag', 'stress')
    r = e['row']
    repro = mo and abs(mo['h1r_pct'] - r['h1']) < 1e-6 and abs(mo['h2r_pct'] - r['h2']) < 1e-6
    b = btcb.get((host, tf, pk(p)))
    bres = None
    if b and 'mag/ours' in b['results'] and 'error' not in b['results']['mag/ours']:
        x = b['results']; bres = dict(win=b.get('window_note') or 'spec', tr=x['mag/ours']['trades'], h1=x['mag/ours']['h1r_pct'], h2=x['mag/ours']['h2r_pct'],
                                     s1=x['mag/stress']['h1r_pct'], s2=x['mag/stress']['h2r_pct'], t1=x['tv/ours']['h1r_pct'], t2=x['tv/ours']['h2r_pct'],
                                     off=b.get('off_control'), oot=b.get('oot'))
    rows.append(dict(e=e, mo=mo, to=to, ms=ms, repro=repro, b=bres))
    print(f"{host} {pair} {tf} [{e['kind']}] {p['fgfTf']}/{p['zoneMode']}/{p['fgfLast']} {p['lastLen']} inv={p['inv']} blk={p['blkClose']}")
    print(f"   parquet mag/ours {f(r['h1'])}/{f(r['h2'])} tr {r['t1']}/{r['t2']} | repro {repro} | tv/ours {f(to['h1r_pct']) if to else 'NA'}/{f(to['h2r_pct']) if to else 'NA'} | mag/stress {f(ms['h1r_pct']) if ms else 'NA'}/{f(ms['h2r_pct']) if ms else 'NA'} | stress both>0: {bool(ms and ms['h1r_pct']>0 and ms['h2r_pct']>0)} | tv both>0: {bool(to and to['h1r_pct']>0 and to['h2r_pct']>0)}")
    if bres:
        oc = bres['off']; ocs = f"off {f(oc.get('h1r_pct'))}/{f(oc.get('h2r_pct'))} ({oc.get('trades')} tr)" if isinstance(oc, dict) else f"off {oc}"
        print(f"   BTCB [{bres['win']}] tr {bres['tr']} mag/ours {f(bres['h1'])}/{f(bres['h2'])} stress {f(bres['s1'])}/{f(bres['s2'])} tv {f(bres['t1'])}/{f(bres['t2'])} {ocs} oot {bres['oot']}")
    else:
        print('   BTCB: not run (XAU cell or missing)' if pair == 'XAU' else f'   BTCB: {b["results"] if b else "no entry"}')
json.dump(rows, open('assemble.json', 'w'), indent=1, default=str)
