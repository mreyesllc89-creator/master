"""How many signals of the first run are also in each repeat (written after the repeats had run). python3 -I overlap.py <working folder of the first draw> <repeat 2> <repeat 3> <repeat 4>
Reads sig_*.npz (every signal of the 400 settings once) and k_XAUUSD.pkl, k_BTCUSDT.pkl (the trades of the learning filter test) from <folder>/res. Same signal = same bar and same side; same trade = same chart and same entry time."""
import sys, os, glob, numpy as np, pandas as pd
R = [f"{x}/res" for x in sys.argv[1:]]; names = sorted(os.path.basename(f)[4:-4] for f in glob.glob(R[0] + "/sig_*.npz")); names = [n for n in names if "placebo" not in n]
group = lambda n: "Bitcoin, the other coins and gold in the earlier years" if n.startswith("NEW") else "27 markets, and gold on slow charts" if n.startswith(("M1", "M2")) else "Bitcoin, the other coins and gold in the later years"
def key(d, n): z = np.load(f"{d}/sig_{n}.npz"); return set(zip(z["bar"].tolist(), z["side"].astype(int).tolist()))
T = {}
for n in names:
    K = [key(d, n) for d in R]; t = T.setdefault(group(n), [0, 0, 0, [0] * len(R)]); t[0] += len(K[0]); t[1] += len(set.union(*K)); t[2] += sum(map(len, K))
    for i, k in enumerate(K): t[3][i] += len(K[0] & k)
for g, (n, u, s, same) in T.items(): print(f"{g}: {n} signals in the first run; also in each repeat " + ", ".join(f"{100 * x / n:.1f}%" for x in same[1:]) + f"; all draws together hold {u / (s / len(R)):.2f} times the signals of one")
for sym in ("BTCUSDT", "XAUUSD"):
    X = [pd.read_pickle(f"{d}/k_{sym}.pkl") for d in R]
    for rule in ("no filter", "learning filter"):
        Y = [set(zip(x.chart, x.te)) for x in (t[(t.rule == rule) & (t.spread == "20")] for t in X)]; print(f"{sym} 2022 to 2026, {rule}: {', '.join(str(len(y)) for y in Y)} trades; of the first run's also in each repeat " + ", ".join(f"{100 * len(Y[0] & y) / len(Y[0]):.0f}%" for y in Y[1:]))
