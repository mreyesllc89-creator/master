"""The rule-C pass (amvi BTC 60) and the one BTCB-consistent best (hrd BTC 15) re-run with the HOST at neighbouring
inputs (grid values of the host's own calibration DIMS), filter setting fixed. The runner's --one accepts only the filter
dims, so the host's host_p is patched on the Host instance in this process (no module edited)."""
import sys, os, json, time, math
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W); sys.path.insert(0, W + '/fgft')
import calib_fgft as R
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'host_neighbours.jsonl')
KEEP = ('trades', 'net_pct', 'h1r_pct', 'h2r_pct', 'h1_trades', 'h2_trades', 'pf', 'max_dd_pct', 'perm_buy_share', 'perm_sell_share')
def run(host, pair, tf, p, mods, shared, paths=(('mag', 'ours'),)):
    H = R.get_host(host); C = H.C
    orig = H.host_p
    if host == 'amvi':
        H.host_p = lambda fgfOn, inv, blk, pair_=None, tf_='60': C.normalize(dict(C.default_p(pair_, tf_), inv=bool(inv), **mods), tf_)
    elif host == 'hrd':
        H.host_p = lambda fgfOn, inv, blk: C.normalize(dict(C.DEFAULT_P, fgfOn=bool(fgfOn), inv=bool(inv), blkClose=(blk if fgfOn else None), **mods))
    else:
        raise SystemExit('no patch for ' + host)
    try:
        for path, cost in paths:
            t0 = time.time()
            o = R.one(host, pair, tf, p, path, cost, shared=shared)
            s = {k: (None if isinstance(o.get(k), float) and not math.isfinite(o[k]) else o.get(k)) for k in KEEP}
            s = {k: (v.item() if hasattr(v, 'item') else v) for k, v in s.items()}
            rec = dict(host=host, pair=pair, tf=tf, p=p, mods=mods, path=path, cost=cost, host_p=o['setting']['host_p'], summary=s, seconds=round(time.time() - t0, 2))
            with open(OUT, 'a') as f: f.write(json.dumps(rec, default=str) + '\n')
            print(host, pair, tf, mods, path, cost, s, rec['seconds'], flush=True)
    finally:
        H.host_p = orig
        try: H.clear_setting_caches()
        except Exception: pass
amvi_p = {"fgfOn": True, "fgfTf": "15", "zoneMode": "off", "fgfLast": "Candles", "lastLen": 1, "fgfCheck": "Tick", "inv": False, "blkClose": None}
sh = R.get_host('amvi').warm('BTC', '60')
for mods in ({}, {'highVolThreshold': 60.0}, {'highVolThreshold': 80.0}, {'minConfluence': 2}, {'slMult': 1.0}, {'slMult': 2.5}, {'useVolExit': False}):
    run('amvi', 'BTC', '60', amvi_p, mods, sh)
hrd_p = {"fgfOn": True, "fgfTf": "240", "zoneMode": "follow", "fgfLast": "Minutes", "lastLen": 1440, "fgfCheck": "Tick", "inv": False, "blkClose": True}
sh = R.get_host('hrd').warm('BTC', '15')
for mods in ({}, {'InpSlPct': 1.0}, {'InpSlPct': 4.0}, {'InpExitCandles': 20}, {'InpTpPct': 0.0}, {'pivotStrength': 3}, {'pivotStrength': 8}):
    run('hrd', 'BTC', '15', hrd_p, mods, sh)
print('ALL DONE', flush=True)
