"""review: random sweep rows recomputed through the wrappers' --one (subprocess, real perm cache) vs the review sweep."""
import json, math, os, random, subprocess, sys, time
import numpy as np, pandas as pd
W = '/tmp/claude-0/-home-user-master/945e8df4-8527-5484-84f3-50cef64e8e3c/scratchpad/xpwbt'
sys.path.insert(0, W); sys.path.insert(0, os.path.join(W, 'fgft'))
import calib_fgft as R
PAIR, TF, OUT, N, SEED = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
hosts = sys.argv[6:] or list(R.HOSTS)
rng = random.Random(SEED)
def isna(v): return v is None or (isinstance(v, (float, np.floating)) and math.isnan(v))
def native(v):
    if isna(v): return None
    if isinstance(v, np.bool_): return bool(v)
    if isinstance(v, np.integer): return int(v)
    if isinstance(v, np.floating): return float(v)
    return v
picks = []
frames = {h: pd.read_parquet(os.path.join(OUT, 'calib_fgft_%s_%s_%s.parquet' % (h, PAIR, TF))) for h in hosts}
allrows = [(h, i) for h in hosts for i in range(len(frames[h]))]
picks = rng.sample(allrows, N)
bad = 0
for h, i in picks:
    df = frames[h]; row = df.iloc[i]
    p = {k: native(row['p_' + k]) for k in R.DIM_NAMES}
    cmd = [sys.executable, '-I', os.path.join(W, 'calib_fgft_%s.py' % h), '--one', PAIR, TF, json.dumps(p), '--path', 'mag', '--cost', 'ours']
    t0 = time.time(); r = subprocess.run(cmd, capture_output=True, text=True, cwd=W); dt = time.time() - t0
    if r.returncode != 0:
        print('FAIL rc', h, i, r.stderr[-1500:]); bad += 1; continue
    txt = r.stdout
    lead = txt[:txt.index('{')]
    out = json.loads(txt[txt.index('{'):])
    vc = [c for c in df.columns if not c.startswith('p_')]
    diffs = {}
    for c in vc:
        a, b = row[c], out.get(c, 'MISSING')
        if b == 'MISSING': diffs[c] = 'missing'; continue
        if isna(a) and b is None: continue
        if isinstance(a, (bool, np.bool_)) or isinstance(b, bool):
            if bool(a) != bool(b): diffs[c] = (native(a), b)
        elif isna(a) or b is None or float(a) != float(b):
            diffs[c] = (native(a), b)
    print('%s row %d %s -> rc 0 in %.1fs, exact diffs: %s, row echo %s, leading stdout %r' % (h, i, json.dumps(p), dt, diffs or 'none', out['setting']['row'] == i, lead[:80]), flush=True)
    if diffs or out['setting']['row'] != i: bad += 1
print('BAD', bad, 'of', N)
