"""make_tables.py: build the plain-language tables of FGF_TIME_SEARCH.md from the machine-readable outputs
(out/fgft_summary.json, fgft/sceptic_mech/assemble.json, fgft/sceptic_stats/s3_out.json). Writes fgft/report/tables.md.
python3 -I make_tables.py"""
import json, os, collections
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
S = json.load(open(W + '/out/fgft_summary.json'))
A = json.load(open(W + '/fgft/sceptic_mech/assemble.json'))
S3 = json.load(open(W + '/fgft/sceptic_stats/s3_out.json'))
HOSTS = ['xpw', 'xpw23', 'apex', 'hrd', 'danny', 'gvl', 'fgds', 'amvi', 'fgv5', 'trsi']
NAMES = {'xpw': 'XPW v2.8 trailing TP', 'xpw23': 'XPW v2.8 S2 / S3 exits', 'apex': 'ApexForge Flow Resonance',
         'hrd': 'HRD Full Divergence v1.03', 'danny': 'DannyPhantomFX V10.21.1', 'gvl': 'GVLiveV2',
         'fgds': 'FlashGold Direction Strategy', 'amvi': 'AMVI Full MTF', 'fgv5': 'FlashGold v5 (BTCUSD)',
         'trsi': 'Triple RSI Pullback'}
CELLS = [('BTC', '15'), ('BTC', '60'), ('BTC', '240'), ('XAU', '15'), ('XAU', '60'), ('XAU', '240')]
def cellname(pair, tf):
    return ('BTC ' if pair == 'BTC' else 'gold ') + {'15': '15m', '60': '1h', '240': '4h'}[tf]
TF = {'5': '5 min', '15': '15 min', '30': '30 min', '60': '1 h', '120': '2 h', '240': '4 h', 'D': 'daily'}
ZM = {'follow': 'zones follow', 'default': 'zones default', 'off': 'zones off'}
def dur(p):
    if p['fgfLast'] == 'Until next signal':
        return 'until next signal'
    n = int(p['lastLen'])
    if p['fgfLast'] == 'Minutes':
        return f'{n} minutes'
    return f'{n} candle' + ('s' if n != 1 else '')
def words(p):
    s = f"filter {TF[p['fgfTf']]}, {ZM[p['zoneMode']]}, {dur(p)}, " + ('inverted' if p['inv'] else 'normal')
    if p.get('blkClose') is not None:
        s += ', blocked close ' + ('on' if p['blkClose'] else 'off')
    return s
def f2(x):
    return '-' if x is None else f'{x:+.2f}'
STEP = {'no cand': 'no candidate', 'no plateau': 'no plateau', 'fwd': 'hold-out fwd', 'rev': 'hold-out rev',
        'stress': 'stressed costs', 'dir': 'direction control', 'nest-f': 'nested fwd', 'nest-r': 'nested rev'}
out = []
# ---------- A. verdict grid
out.append('## A. verdict grid\n')
out.append('| Strategy | ' + ' | '.join(cellname(*c) for c in CELLS) + ' |')
out.append('|---|' + '---|' * 6)
for h in HOSTS:
    row = [NAMES[h]]
    for pair, tf in CELLS:
        c = S['cells'][f'{h}|{pair}|{tf}']
        rc = c['rule_c']
        if rc['passes']:
            txt = '**passed rule C** (fails C2: nested forward pick)'
        else:
            fs = [x for x in rc['failing_steps']]
            # normalise names
            short = []
            for x in fs:
                xl = x.lower()
                if 'no cand' in xl or 'candidate' in xl and 'no' in xl: short.append('no candidate')
                elif 'plateau' in xl: short.append('no plateau')
                elif 'forward' in xl or 'fwd' in xl: short.append('hold-out fwd')
                elif 'reverse' in xl or 'rev' in xl: short.append('hold-out rev')
                elif 'stress' in xl: short.append('stressed costs')
                elif 'direction' in xl: short.append('direction control')
                else: short.append(x)
            txt = 'no: ' + ', '.join(short)
        el = rc['eligible']
        txt += f"; {el} eligible" + (' (too few for the hold-outs)' if not rc['holdout_possible'] else '')
        txt += f"; candidates {rc['candidates_normal']} / {rc['candidates_inverted']}"
        row.append(txt)
    out.append('| ' + ' | '.join(row) + ' |')
# also print raw failing step strings seen
seen = collections.Counter()
for k, c in S['cells'].items():
    for x in c['rule_c']['failing_steps']: seen[x] += 1
out.append('\nraw failing-step labels: ' + json.dumps(seen))
# ---------- B. consistent per cell
out.append('\n## B. consistent settings per cell (normal / inverted) of N per direction\n')
out.append('| Strategy | ' + ' | '.join(cellname(*c) for c in CELLS) + ' |')
out.append('|---|' + '---|' * 6)
for h in HOSTS:
    row = [NAMES[h]]
    for pair, tf in CELLS:
        c = S['cells'][f'{h}|{pair}|{tf}']
        mc = c['my_counts']
        n = 294 if h in ('xpw', 'apex', 'hrd') else 147
        row.append(f"{mc['consistent_normal']} / {mc['consistent_inverted']} of {n}")
    out.append('| ' + ' | '.join(row) + ' |')
# ---------- C. bests with sceptic numbers
amap = {}
for e in A:
    ee = e['e']
    key = (ee['host'], ee['pair'], ee['tf'], json.dumps(ee['p'], sort_keys=True))
    amap[key] = e
s3map = {}
for r in S3['best_table']:
    s3map[(r['host'], r['cell'])] = r
btcb = {}
for r in S['btcb']['runs']:
    btcb[(r['host'], r['tf'], r['setting'])] = r
out.append('\n## C. best in sample per cell\n')
out.append('| Strategy | Cell | Setting | Halves % | Trades (h1 / h2) | Neighbours: n, mean worst half, share positive | Stressed costs halves | Binance 2023-24 halves (trades) | Filter off on Binance | Verdict |')
out.append('|---|---|---|---|---|---|---|---|---|---|')
nbest = 0; ninv = 0; nnbneg = 0
for h in HOSTS:
    for pair, tf in CELLS:
        c = S['cells'][f'{h}|{pair}|{tf}']
        b = c['best_in_sample']
        if not b:
            continue
        nbest += 1
        p = b['p']
        if p['inv']: ninv += 1
        if b['nb_mean_worst'] < 0: nnbneg += 1
        key = (h, pair, tf, json.dumps(p, sort_keys=True))
        e = amap.get(key)
        stress = '-'
        if e and e.get('ms'):
            st = e['ms']
            stress = f"{f2(st['h1r_pct'])} / {f2(st['h2r_pct'])}"
        br = btcb.get((h, tf, b['setting']))
        bt = '-'; off = '-'
        if br:
            m = br['results'].get('mag/ours')
            if m:
                bt = f"{f2(m['h1r_pct'])} / {f2(m['h2r_pct'])} ({m['trades']})"
                if br.get('window_note') != 'spec window':
                    bt += ' (162-day window)' if h == 'amvi' else ' (from 2023-11-04)'
            oc = br.get('off_control')
            if oc and oc.get('mag/ours'):
                o = oc['mag/ours']
                off = f"{f2(o['h1r_pct'])} / {f2(o['h2r_pct'])} ({o['trades']})"
            elif oc:
                off = json.dumps(oc)[:60]
        label = 'passes rule C' if c['rule_c']['passes'] else 'best in sample, failed rule C'
        s3r = s3map.get((h, f'{pair} {tf}'))
        if s3r:
            label += f"; P_best {s3r['P_best']:.2f}"
        units = '' if h != 'fgv5' else ' (R)'
        out.append(f"| {NAMES[h]} | {cellname(pair, tf)} | {words(p)} | {f2(b['h1r_pct'])} / {f2(b['h2r_pct'])}{units} | {int(b['h1_trades'])} / {int(b['h2_trades'])} | {b['n_nb']}, {b['nb_mean_worst']:+.2f}, {round(b['nb_share_pos']*100)}% | {stress} | {bt} | {off} | {label} |")
out.append(f'\nbests {nbest}, inverted {ninv}, neighbours mean worst negative {nnbneg}')
# keys available in assemble entries
out.append('assemble entry keys: ' + json.dumps(sorted(A[0].keys())))
out.append('assemble insample keys: ' + json.dumps(sorted((A[0].get('insample') or {}).keys())))
out.append('btcb run keys: ' + json.dumps(sorted(S['btcb']['runs'][0].keys())) + ' results keys ' + json.dumps(sorted(S['btcb']['runs'][0]['results'].keys())) + ' off_control ' + json.dumps(S['btcb']['runs'][0].get('off_control'))[:300] + ' window_note ' + json.dumps(S['btcb']['runs'][0].get('window_note'))[:200])
# ---------- D. failed picks
out.append('\n## D. rule-C picks that failed\n')
out.append('| Strategy | Cell | Pick | Halves % | Trades | Neighbours n / mean worst half | Stressed halves | Failing steps |')
out.append('|---|---|---|---|---|---|---|---|')
for h in HOSTS:
    for pair, tf in CELLS:
        c = S['cells'][f'{h}|{pair}|{tf}']
        rc = c['rule_c']
        if rc['pick'] and not rc['passes']:
            pk = rc['pick']; st = rc.get('pick_stress') or {}
            out.append(f"| {NAMES[h]} | {cellname(pair, tf)} | {words(pk['p'])} | {f2(pk['h1r_pct'])} / {f2(pk['h2r_pct'])} | {int(pk['trades'])} | {pk['n_nb']} / {pk['nb_mean']:+.2f} | {f2(st.get('h1r_pct'))} / {f2(st.get('h2r_pct'))} | {', '.join(rc['failing_steps'])} |")
out.append('\n## A2. compact verdict grid\n')
out.append('| Strategy | ' + ' | '.join(cellname(*c) for c in CELLS) + ' |')
out.append('|---|' + '---|' * 6)
for h in HOSTS:
    row = [NAMES[h]]
    for pair, tf in CELLS:
        c = S['cells'][f'{h}|{pair}|{tf}']
        rc = c['rule_c']
        if rc['passes']:
            txt = '**pass** (C2 fails)'
        else:
            fs = [x.lower() for x in rc['failing_steps']]
            r = []
            if any('no pick' in x for x in fs): r.append('no candidate')
            if any('plateau' in x for x in fs): r.append('no plateau')
            if any('stress' in x for x in fs): r.append('stressed costs')
            if any('hold-out' in x for x in fs): r.append('hold-outs')
            txt = 'no: ' + ', '.join(r)
        mark = '' if rc['holdout_possible'] else ' (a)'
        txt += f"<br>{rc['eligible']} eligible{mark}; {rc['candidates_normal']} / {rc['candidates_inverted']} candidates"
        row.append(txt)
    out.append('| ' + ' | '.join(row) + ' |')
open(W + '/fgft/report/tables.md', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
