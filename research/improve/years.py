"""The slower chart and the new exit year by year, and 2026 alone (written after the repeats had run; not part of the plan, it judges nothing).
python3 -I years.py <working folder of the first draw> <repeat 2> <repeat 3> <repeat 4>     reads res/n_<market>_used_<chart>.npz: for each variant and month the trades, the sum of R, the gains, the losses"""
import sys, numpy as np
D = sys.argv[1:]; NAMES = ["first run", "repeat 2", "repeat 3", "repeat 4"][:len(D)]; OWN, NEW = 0, 5                     # places of "as it is" and "trailing exit" in VAR of run_n.py
COL = (("M5", OWN, "M5"), ("H1", OWN, "H1"), ("H1", NEW, "H1 with the new exit"))


def months(d, sym, chart, var): z = np.load(f"{d}/res/n_{sym}_used_{chart}.npz"); a = z["A"][var]; return a, 1970 + (int(z["m0"]) + np.arange(len(a))) // 12


def interval(a, b=None):
    """Average trade of a (minus that of b) with its 95% interval, months resampled as in sum_n.py."""
    w = np.random.default_rng(5).integers(len(a), size=(4000, len(a))); r = lambda x: x[w, 1].sum(1) / x[w, 0].sum(1); m = lambda x: x[:, 1].sum() / x[:, 0].sum(); s = r(a) - (0 if b is None else r(b))
    return "{:+.3f} [{:+.3f} {:+.3f}]".format(m(a) - (0 if b is None else m(b)), *np.percentile(s, [2.5, 97.5]))


for sym, name in (("BTCUSDT", "Bitcoin"), ("XAUUSD", "Gold")):
    X = [[months(d, sym, c, v) for d in D] for c, v, _ in COL]; years = [y for y in np.unique(X[0][0][1]) if all(x[0][x[1] == y, 0].sum() >= 100 for c in X for x in c)]
    print(f"\n{name}: average trade after costs in R, {', '.join(NAMES)}, then all draws together\n| Year | " + " | ".join(c[2] for c in COL) + " |\n|---|---|---|---|")
    for y in years:
        q = [[x[0][x[1] == y].sum(0) for x in c] for c in X]; print(f"| {y} | " + " | ".join(", ".join(f"{s[1] / s[0]:+.3f}" for s in c) + f"; {sum(s[1] for s in c) / sum(s[0] for s in c):+.3f}" for c in q) + " |")
    print(f"\n{name}, 2026 alone (to the middle of December): average trade [95% interval], PF\n| | " + " | ".join(NAMES + ["all together"]) + " |\n|---|" + "---|" * (len(D) + 1))
    Q = [[x[0][x[1] == 2026] for x in c] for c in X]; Q = [c + [sum(c)] for c in Q]
    for c, q in zip(COL, Q): print(f"| {c[2]} | " + " | ".join(f"{interval(a)}, PF {a[:, 2].sum() / a[:, 3].sum():.2f}" for a in q) + " |")
    print("| H1 minus M5 | " + " | ".join(interval(a, b) for a, b in zip(Q[1], Q[0])) + " |\n| new exit minus the settings' own exits, on H1 | " + " | ".join(interval(a, b) for a, b in zip(Q[2], Q[1])) + " |")
