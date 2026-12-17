"""review: run full cells with R.run_cell to a review out dir, own perm cache dir, 1 (or 2) workers; record timing,
perm-cache misses during the run phase, and max RSS."""
import json, os, resource, sys, time
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
RV = os.path.join(W, 'fgft', 'review')
for p in (W, os.path.join(W, 'fgft')):
    if p not in sys.path:
        sys.path.insert(0, p)
import calib_fgft as R
pair, tf, workers, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
hosts = sys.argv[5:] or list(R.HOSTS)
if os.environ.get('REVIEW_PERM', '1') == '1':
    R.PERM_DIR = os.path.join(RV, 'perm_cache')
orig = R.run_prepared
def rp(cell, *a, **k):
    m0, h0 = R.PERM_STATS['misses'], R.PERM_STATS['hits']
    res, info = orig(cell, *a, **k)
    info['run_misses'] = R.PERM_STATS['misses'] - m0
    info['run_hits'] = R.PERM_STATS['hits'] - h0
    return res, info
R.run_prepared = rp
log = open(os.path.join(RV, 'run_cells_%s_%s_w%d.jsonl' % (pair, tf, workers)), 'a')
for h in hosts:
    t0 = time.time()
    df, info = R.run_cell(h, pair, tf, workers=workers, out_dir=out, verbose=True)
    info['wall'] = time.time() - t0
    info['maxrss_self_mb'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    info['maxrss_children_mb'] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
    info['perm_dir'] = R.PERM_DIR
    print('REVIEW %s %s %s: wall %.1fs perm %.1fs warm %.1fs run %.1fs run_misses %d run_hits %d rss self %.0f MB children %.0f MB'
          % (h, pair, tf, info['wall'], info['t_perm'], info['t_warm'], info['t_run'], info['run_misses'], info['run_hits'],
             info['maxrss_self_mb'], info['maxrss_children_mb']), flush=True)
    log.write(json.dumps({k: v for k, v in info.items() if k != 'perm'}, default=str) + '\n'); log.flush()
