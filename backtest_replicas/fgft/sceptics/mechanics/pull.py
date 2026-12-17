"""Sceptic pull: for every listed setting (rule-C pass, best in sample per cell, failed rule-C picks) read the cell
parquet and report the row, its neighbours along each time dimension, the Until-next-signal row of the same fgfTf,
permitted-bar shares and mechanical flags. Reads only; writes pull.json next to itself."""
import json, math, os, sys
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
S = json.load(open(W + '/out/fgft_summary.json'))
TFS = ['5', '15', '30', '60', '120', '240', 'D']
TFMIN = {'5': 5, '15': 15, '30': 30, '60': 60, '120': 120, '240': 240, 'D': 1440}
PD = ['fgfOn', 'fgfTf', 'zoneMode', 'fgfLast', 'lastLen', 'fgfCheck', 'inv', 'blkClose']
_cache = {}
def cell_df(host, pair, tf):
    k = (host, pair, tf)
    if k not in _cache:
        df = pd.read_parquet(f'{W}/out/calib_fgft_{host}_{pair}_{tf}.parquet')
        df = df[df['p_fgfCheck'].isna() | (df['p_fgfCheck'] == 'Tick')].copy()
        _cache[k] = df
    return _cache[k]
def norm(v):
    if v is None: return None
    if isinstance(v, float) and math.isnan(v): return None
    if isinstance(v, (np.floating, np.integer)): v = v.item()
    return v
def match(df, p):
    m = np.ones(len(df), bool)
    for d in PD:
        col = 'p_' + d
        if col not in df.columns: continue
        v = norm(p.get(d))
        if d == 'lastLen' and v is not None: v = float(v)
        if d == 'fgfTf' and v is not None: v = str(v)
        c = df[col]
        if v is None: m &= c.isna().values
        else:
            if d == 'lastLen': m &= (c.astype(float) == v).values
            else: m &= (c.astype(object) == v).values
    r = df[m]
    return r
def rowinfo(r):
    if r is None or len(r) == 0: return None
    r = r.iloc[0]
    g = lambda k: norm(r[k]) if k in r.index else None
    ex = {k: int(r[k]) for k in r.index if k.startswith('exit_') and pd.notna(r[k])}
    return dict(h1=g('h1r_pct'), h2=g('h2r_pct'), t1=g('h1_trades'), t2=g('h2_trades'), trades=g('trades'), net=g('net_pct'),
                pf=g('pf'), dd=g('max_dd_pct'), pb=g('perm_buy_share'), ps=g('perm_sell_share'), floor=g('floor_ok'), exits=ex,
                worst=min(g('h1r_pct'), g('h2r_pct')) if g('h1r_pct') is not None else None)
def nb_list(df, p, host):
    """neighbours along each time dimension (one step), same inv / blk."""
    out = {}
    tf = str(p['fgfTf']); i = TFS.index(tf)
    for j in (i - 1, i + 1):
        if 0 <= j < len(TFS):
            q = dict(p); q['fgfTf'] = TFS[j]; out[f'fgfTf={TFS[j]}'] = rowinfo(match(df, q))
    for zm in ('follow', 'default', 'off'):
        if zm != p['zoneMode']:
            q = dict(p); q['zoneMode'] = zm; out[f'zoneMode={zm}'] = rowinfo(match(df, q))
    last = p['fgfLast']; ll = norm(p.get('lastLen'))
    if last == 'Until next signal':
        for L, lens in (('Minutes', (1440,)), ('Candles', (10,))):
            for n in lens:
                q = dict(p); q['fgfLast'] = L; q['lastLen'] = n; out[f'{L} {n}'] = rowinfo(match(df, q))
    else:
        lens = (60, 240, 1440) if last == 'Minutes' else (1, 3, 10)
        k = lens.index(int(ll))
        for j in (k - 1, k + 1):
            if 0 <= j < 3:
                q = dict(p); q['lastLen'] = lens[j]; out[f'{last} {lens[j]}'] = rowinfo(match(df, q))
        q = dict(p); q['fgfLast'] = 'Until next signal'; q['lastLen'] = None; out['Until'] = rowinfo(match(df, q))
        other = 'Candles' if last == 'Minutes' else 'Minutes'
        q = dict(p); q['fgfLast'] = other; q['lastLen'] = (1, 3, 10)[k] if other == 'Candles' else (60, 240, 1440)[k]
        out[f'{other} {q["lastLen"]}'] = rowinfo(match(df, q))
    return out
def flags(p, tf, pair, info, until):
    f = []
    ftf = str(p['fgfTf']); fm = TFMIN[ftf]; cm = int(tf)
    if p['fgfLast'] == 'Candles' and fm < cm:
        f.append(f'CANDLES_BELOW_CHART: Candles {int(p["lastLen"])} x {fm}m = {int(p["lastLen"])*fm}m window inside a {cm}m chart bar -> only signals in the last {int(p["lastLen"])*fm}m of the chart bar are ever seen open on history')
    if p['fgfLast'] == 'Minutes' and int(p['lastLen']) < cm:
        f.append(f'MINUTES_BELOW_CHART: Minutes {int(p["lastLen"])} < {cm}m chart bar -> only signals in the last {int(p["lastLen"])}m of the chart bar are seen open')
    if fm > cm:
        f.append(f'HTF_FILTER: fgfTf {ftf} above chart {cm}m: history reads the filter only at the HTF close (fgf _map_off); the Pine request.security(fgfTfEff, fgfRead(), lookahead_off) reads the FORMING HTF bar live -> history/live differ')
    if ftf == 'D' and pair == 'XAU':
        f.append('D_ON_XAU: daily bar = 18:00 ET session day')
    if p['fgfLast'] == 'Minutes' and pair == 'XAU' and int(p['lastLen']) >= 240:
        f.append('MINUTES_WEEKEND_XAU: wall-clock expiry runs over the weekend close')
    if info and info['pb'] is not None:
        sh = max(info['pb'] or 0, info['ps'] or 0)
        if sh < 0.05: f.append(f'LOW_PERMITTED_SHARE: max(buy,sell) share {sh:.4f} < 5%')
    if until and info and info['pb'] is not None and until['pb'] is not None and until['pb'] > 0:
        f.append(f'share vs Until: buy {info["pb"]:.4f}/{until["pb"]:.4f} sell {info["ps"] if info["ps"] is None else round(info["ps"],4)}/{until["ps"] if until["ps"] is None else round(until["ps"],4)}')
    return f
items = []
for key, c in S['cells'].items():
    host, pair, tf = key.split('|')
    rc = c['rule_c']
    bis = c.get('best_in_sample')
    if bis:
        items.append((host, pair, tf, 'best' if not rc.get('passes') else 'PASS', bis['p']))
    pk = rc.get('pick')
    if pk and not rc.get('passes') and not (bis and pk['p'] == bis['p']):
        items.append((host, pair, tf, 'failed_pick', pk['p']))
    elif pk and not rc.get('passes') and bis and pk['p'] == bis['p']:
        items[-1] = (host, pair, tf, 'best+failed_pick', bis['p'])
res = []
for host, pair, tf, kind, p in items:
    df = cell_df(host, pair, tf)
    p = {k: norm(p.get(k)) for k in PD}
    r = match(df, p)
    info = rowinfo(r)
    q = dict(p); q['fgfLast'] = 'Until next signal'; q['lastLen'] = None
    until = rowinfo(match(df, q)) if p['fgfLast'] != 'Until next signal' else info
    tw = dict(p); tw['inv'] = not p['inv']; twin = rowinfo(match(df, tw))
    off = rowinfo(match(df, {'fgfOn': False, 'inv': p['inv']}))
    nb = nb_list(df, p, host)
    # base rate: share of Tick rows (same direction, filter on) with both halves positive and >=30 trades each
    d = df[(df['p_fgfOn'] == True) & (df['p_inv'] == p['inv'])]
    if 'p_blkClose' in df.columns and p.get('blkClose') is not None:
        d = d[d['p_blkClose'] == p['blkClose']]
    el = d[(d['h1_trades'] >= 30) & (d['h2_trades'] >= 30)]
    bp = el[(el['h1r_pct'] > 0) & (el['h2r_pct'] > 0)]
    res.append(dict(host=host, pair=pair, tf=tf, kind=kind, p=p, row=info, until=until, twin=twin, off=off, nb=nb,
                    flags=flags(p, tf, pair, info, until),
                    base=dict(rows_dir=int(len(d)), eligible=int(len(el)), both_pos=int(len(bp)),
                              rank_worst=int((el[['h1r_pct', 'h2r_pct']].min(axis=1) > (info['worst'] if info else -1e9)).sum()) + 1 if info else None)))
json.dump(res, open('pull.json', 'w'), indent=1, default=str)
def f(x): return 'NA' if x is None else (f'{x:.2f}' if isinstance(x, float) else str(x))
for e in res:
    r = e['row']; u = e['until']
    print(f"\n### {e['host']} {e['pair']} {e['tf']} [{e['kind']}] {e['p']['fgfTf']}/{e['p']['zoneMode']}/{e['p']['fgfLast']} {e['p']['lastLen']} inv={e['p']['inv']} blk={e['p']['blkClose']}")
    print(f"  row: h1 {f(r['h1'])} h2 {f(r['h2'])} tr {r['t1']}/{r['t2']} pf {f(r['pf'])} perm b/s {f(r['pb'])}/{f(r['ps'])} floor {r['floor']} exits {r['exits']}")
    if u is not r: print(f"  Until same fgfTf: h1 {f(u['h1']) if u else 'NA'} h2 {f(u['h2']) if u else 'NA'} tr {u['t1'] if u else ''}/{u['t2'] if u else ''} perm {f(u['pb']) if u else ''}/{f(u['ps']) if u else ''}")
    print(f"  twin(inv flip): h1 {f(e['twin']['h1'])} h2 {f(e['twin']['h2'])} tr {e['twin']['t1']}/{e['twin']['t2']} | off: h1 {f(e['off']['h1']) if e['off'] else 'NA'} h2 {f(e['off']['h2']) if e['off'] else 'NA'} tr {e['off']['trades'] if e['off'] else ''}")
    print(f"  base: eligible same-dir {e['base']['eligible']} of {e['base']['rows_dir']} rows, both-pos {e['base']['both_pos']}, rank by worst half {e['base']['rank_worst']}")
    for k, v in e['nb'].items():
        print(f"  nb {k:14s}: " + (f"h1 {f(v['h1'])} h2 {f(v['h2'])} tr {v['t1']}/{v['t2']} perm {f(v['pb'])}/{f(v['ps'])}" if v else 'missing'))
    for fl in e['flags']: print('  FLAG', fl)
print('\nitems', len(res))
