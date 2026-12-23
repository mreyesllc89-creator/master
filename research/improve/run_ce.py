"""C limit entries, D agreement, E pause after losses, F second market. usage: run_ce.py <SYM:TF,...> <workers>"""
import sys, time, json, numpy as np, pandas as pd, multiprocessing as mp, collections
import core as K
from run_ab import load
N = 400


def boot(month, x, w=None, reps=3000, seed=3):
    """Mean of x (or, with w = True/False, the difference of the two means) with its 95% interval, months resampled."""
    m, inv = np.unique(month, return_inverse=True); rng = np.random.default_rng(seed); i = rng.integers(len(m), size=(reps, len(m)))
    def part(k):
        s = np.bincount(inv[k], x[k], len(m)); n = np.bincount(inv[k], minlength=len(m)); return s, n
    if w is None:
        s, n = part(np.ones(len(x), bool)); b = s[i].sum(1) / n[i].sum(1); return [float(x.mean()), *map(float, np.percentile(b, [2.5, 97.5]))]
    (s1, n1), (s0, n0) = part(w), part(~w); b = s1[i].sum(1) / np.maximum(n1[i].sum(1), 1) - s0[i].sum(1) / np.maximum(n0[i].sum(1), 1)
    return [float(x[w].mean() - x[~w].mean()), *map(float, np.percentile(b, [2.5, 97.5]))]


def month(ms): return ms.astype("datetime64[ms]").astype("datetime64[M]").astype(int)


def job(j):
    sym, tf = j.split(":"); t0 = time.time(); bps, rate = K.COST[sym]; mk = K.Mk(load(sym, "M1"), bps, rate); S = K.settings(N); out = dict(job=j); L = []
    # C
    C = collections.defaultdict(list); votes = collections.Counter(); ref = {}
    for n, p in enumerate(S):
        sg = mk.signals(tf, p)
        if not len(sg): continue
        for r in sg: votes[(int(r[0]), int(r[1]))] += 1; ref[(int(r[0]), int(r[1]))] = r[2] + r[1] * p["buf"] * r[4]
        for off, wait in [(0.0, 0)] + [(o, w) for o in (0.1, 0.25, 0.5) for w in (3, 10)]:
            for free in (False, True):
                a, _ = K.trades(mk, tf, p, free=free, sg=sg, off=off, wait=wait * K.TFMIN[tf])
                if len(a): C[(off, wait, free)].append(np.column_stack([np.full(len(a), n), mk.ms[a[:, 1].astype(int)], mk.ms[a[:, 2].astype(int)], sg[a[:, 0].astype(int), 1], a[:, 3]]))
    C = {k: np.vstack(v) for k, v in C.items()}
    out["C"] = [dict(off=k[0], wait=k[1], trades=len(C[k]), after=boot(month(C[k][:, 1]), C[k][:, 4]), sum_after=float(C[k][:, 4].sum() / N), before=float(C[(k[0], k[1], True)][:, 4].mean()),
                     sum_before=float(C[(k[0], k[1], True)][:, 4].sum() / N)) for k in C if not k[2]]
    # D: every signal once, standard exit
    d = mk.tf(tf); keys = sorted(votes); i = np.array([k[0] for k in keys]); s = np.array([k[1] for k in keys], float); a = d["atr"][i]; e = d["row"][i]
    sl = np.array([ref[k] for k in keys]) - s * 0.1 * a; v = np.array([votes[k] for k in keys]); z = np.zeros(len(e), np.int64); R = {}
    for free in (False, True):
        t = K.sim(e, s, sl, sl, mk.o, mk.h, mk.l, mk.c, mk.day, 0.0 if free else bps * K.BPS / 2, 0.0 if free else rate, 1, 2.0, 0.0, 0.0, 0.0, 0.5, 0, 0.0, z)
        r = np.full(len(e), np.nan); x = np.full(len(e), -1, np.int64); r[t[:, 0].astype(int)] = t[:, 3]; x[t[:, 0].astype(int)] = mk.ms[t[:, 2].astype(int)]; R[free] = (r, x)
    ok = R[False][0] == R[False][0]; m = month(mk.ms[e]); q = np.quantile(v[ok], [.25, .5, .75])
    out["D"] = dict(signals=int(ok.sum()), quart=q.tolist(), after=[float(np.nanmean(R[False][0][ok & (g == b)])) for g in [np.searchsorted(q, v, side="left")] for b in range(4)],
                    before=[float(np.nanmean(R[True][0][ok & (g == b)])) for g in [np.searchsorted(q, v, side="left")] for b in range(4)],
                    top_minus_rest=boot(m[ok], R[False][0][ok], v[ok] > q[2]), all_after=boot(m[ok], R[False][0][ok]), all_before=boot(m[ok], R[True][0][ok]))
    np.savez_compressed(f"{K.HERE}/res/sig_{sym}_{tf}.npz", bar=i, side=s, sl=sl, atr=a, votes=v, te=mk.ms[e], tx=R[False][1], after=R[False][0], before=R[True][0], entry=mk.o[e])
    # E: the last 10 trades of the same setting (closed before the entry: one position at a time), and three losses in a row
    t = C[(0.0, 0, False)]; g = []
    for n in np.unique(t[:, 0]):
        r = t[t[:, 0] == n, 4]; te = t[t[:, 0] == n, 1]
        if len(r) < 11: continue
        cs = np.cumsum(np.r_[0, r]); prev = cs[10:-1] - cs[:-11]; l3 = (r[7:-3] < 0) & (r[8:-2] < 0) & (r[9:-1] < 0); g.append(np.column_stack([te[10:], r[10:], prev, l3]))
    g = np.vstack(g); out["E"] = dict(trades=len(g), after_good=float(g[g[:, 2] > 0, 1].mean()), after_bad=float(g[g[:, 2] <= 0, 1].mean()), diff=boot(month(g[:, 0]), g[:, 1], g[:, 2] > 0),
                                      after_3_losses=float(g[g[:, 3] == 1, 1].mean()), diff3=boot(month(g[:, 0]), g[:, 1], g[:, 3] == 1))
    # F: H4 trend of the second market at the entry
    o = K.oanda("EURUSD" if sym == "XAUUSD" else "NAS100USD"); hb = K.B.resample(o, "H4"); b = np.sign(hb.close - K.B.ema(hb.close, 50)); known = (hb.index + pd.Timedelta(hours=4)).values.astype("datetime64[ms]").astype(np.int64)
    F = {}
    for free in (False, True):
        t = C[(0.0, 0, free)]; k = np.searchsorted(known, t[:, 1], side="right") - 1; good = k >= 50; w = b.values[np.maximum(k, 0)] == t[:, 3]
        F["before" if free else "after"] = dict(with_=boot(month(t[good & w, 1]), t[good & w, 4]), against=float(t[good & ~w, 4].mean()), diff=boot(month(t[good, 1]), t[good, 4], w[good]), share=float(w[good].mean()))
    out["F"] = F; out["sec"] = time.time() - t0
    json.dump(out, open(f"{K.HERE}/res/ce_{sym}_{tf}.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    with mp.get_context("spawn").Pool(int(sys.argv[2]), maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(job, sys.argv[1].split(",")):
            f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"
            print(f"== {r['job']} ({r['sec']:.0f}s)"); print("  C " + " | ".join(f"{c['off']}/{c['wait']}: n {c['trades']} after {f(c['after'])} before {c['before']:+.3f} sum {c['sum_after']:+.1f}R" for c in r["C"]))
            print(f"  D {r['D']['signals']} signals, after costs {f(r['D']['all_after'])}, before {f(r['D']['all_before'])}; by agreement before {[round(x, 3) for x in r['D']['before']]}, after {[round(x, 3) for x in r['D']['after']]}, most agreed minus rest {f(r['D']['top_minus_rest'])}")
            print(f"  E after a good run {r['E']['after_good']:+.3f}, after a bad run {r['E']['after_bad']:+.3f}, difference {f(r['E']['diff'])}; after three losses {r['E']['after_3_losses']:+.3f}, difference {f(r['E']['diff3'])}")
            print(f"  F with the second market {f(r['F']['after']['with_'])}, against {r['F']['after']['against']:+.3f}, difference {f(r['F']['after']['diff'])}; before costs with {f(r['F']['before']['with_'])}", flush=True)
