"""The picture of BEST10.md: the five presets of each market in 2026, results added up trade by trade. usage: best10_chart.py -> research/results/best10/best10_2026.png (needs matplotlib)"""
import csv, datetime as dt, json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "best10"); INK, SOFT, GRID, LINE = "#191919", "#666666", "#e6e6e6", "#9c9c9c"; D = dt.datetime
F = json.load(open(f"{RES}/facts_2026.json")); C = {s: json.load(open(f"{RES}/check_{s}.json"))["five"] for s in ("BTCUSD", "XAUUSD")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12}); f, a = plt.subplots(figsize=(7.2, 6.0), dpi=200, facecolor="#ffffff")
for s, name, color in (("BTCUSD", "Bitcoin", "#257de0"), ("XAUUSD", "Gold", "#f47230")):
    x, y = [D(2026, 1, 1)], [0.0]
    for t in sorted(csv.DictReader(open(f"{RES}/trades_2026_{s}.csv")), key=lambda t: t["exit"]): x.append(D.fromisoformat(t["exit"])); y.append(y[-1] + float(t["result_R"]))
    a.step(x, y, where="post", color=color, lw=2, solid_joinstyle="round", solid_capstyle="round", zorder=3); a.plot(x[-1], y[-1], "o", ms=8, color=color, mec="#ffffff", mew=2, zorder=4)
    a.annotate(f"{name}\n{y[-1]:+.1f}R", (x[-1], y[-1]), xytext=(9, 0), textcoords="offset points", va="center", color=INK, fontweight="bold")
a.axhline(0, color=LINE, lw=1, zorder=1); a.set_xlim(D(2026, 1, 1), D(2027, 2, 1)); a.set_xticks([D(2026, m, 1) for m in (1, 3, 5, 7, 9, 11)]); a.xaxis.set_major_formatter(md.DateFormatter("%b"))
a.set_ylim(-14, 54); a.set_yticks(range(-10, 51, 10)); a.set_yticklabels([f"{v:+d}R" if v else "0" for v in range(-10, 51, 10)]); a.grid(axis="y", color=GRID, lw=1); a.set_axisbelow(True); a.tick_params(length=0, colors=SOFT)
for k in a.spines: a.spines[k].set_visible(False)
note = dict(color=INK, fontsize=11, ha="left", arrowprops=dict(arrowstyle="-", color=LINE, lw=1, shrinkA=2, shrinkB=3))
a.annotate(f"29 January: one gold move,\nall five presets, {F['XAUUSD']['best_move']['sum']:+.1f}R", (D(2026, 1, 29, 2), 34.6), xytext=(D(2026, 2, 20), 44), **note); a.annotate(f"November:\nBitcoin {C['BTCUSD']['months']['2026-11']:+.1f}R", (D(2026, 11, 8, 12), 40.5), xytext=(D(2026, 7, 22), 41), **note)
f.text(0.03, 0.955, "January and November made all the profit", fontsize=16, fontweight="bold", color=INK)
f.text(0.03, 0.905, "The five presets of each market in 2026, results added up trade by trade,\nafter costs. 1R = the risk of one trade. Backtest, not MetaTrader.", fontsize=11, color=SOFT, va="center", linespacing=1.4)
f.subplots_adjust(left=0.09, right=0.985, top=0.85, bottom=0.07); f.savefig(f"{RES}/best10_2026.png", facecolor="#ffffff")
