"""The picture of BEST30.md: what each of the thirty settings alone made of $10,000 in 2026, and how many tests it passed. usage: best30_chart.py -> research/results/best30/best30.png (needs matplotlib)"""
import csv, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "best30"); INK, SOFT, LINE, ALL, REST = "#191919", "#666666", "#9c9c9c", "#184f95", "#c3ccd6"; GAP = 0.9
P = list(csv.DictReader(open(f"{RES}/BEST30.csv"))); G = [float(p["profit_usd"]) for p in P]; assert len(P) == 30
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12.5, "text.parse_math": False})
f, A = plt.subplots(2, 1, figsize=(7.2, 13.6), dpi=200, facecolor="#ffffff", sharex=True)
for a, name in zip(A, ("Bitcoin", "Gold")):
    rows = [p for p in P if p["market"] == name]; Y = [-k - (GAP if k >= 5 else 0) for k in range(15)]
    for y, p in zip(Y, rows):
        g = float(p["profit_usd"]); n, of = p["tests_passed"].split(" of "); full = n == of; a.barh(y, g, height=0.62, color=ALL if full else REST, zorder=2); bold = "bold" if full else "normal"
        a.annotate(f"{'+' if g >= 0 else '-'}${abs(g):,.0f}", (max(g, 0), y), xytext=(6, 0), textcoords="offset points", va="center", color=INK, fontweight=bold, zorder=3)
        a.text(1.0, y, p["tests_passed"], transform=a.get_yaxis_transform(), ha="right", va="center", color=INK, fontweight=bold)
    a.axvline(0, color=LINE, lw=1, zorder=1); a.set_yticks(Y); a.set_yticklabels([f"{name} {p['no']}" for p in rows]); a.tick_params(length=0, colors=INK); a.set_xticks([]); a.set_xlim(min(G) * 1.12, max(G) * 1.62); a.set_ylim(Y[-1] - 0.6, 0.6)
    a.text(0, -5 - GAP / 2 + 0.42, "new", transform=a.get_yaxis_transform(), ha="right", va="center", color=SOFT, fontsize=11.5, fontstyle="italic"); a.axhline(-5 - GAP / 2 + 0.42, xmin=0.02, xmax=1, color="#dddddd", lw=0.8, zorder=0)
    for t, p in zip(a.get_yticklabels(), rows): t.set_fontweight("bold" if len(set(p["tests_passed"].split(" of "))) == 1 else "normal")
    for k in a.spines.values(): k.set_visible(False)
A[0].text(1.0, 0.86, "Tests passed", transform=A[0].get_yaxis_transform(), ha="right", color=SOFT, fontsize=11.5); A[0].text(0, 0.86, "Profit on $10,000", ha="left", color=SOFT, fontsize=11.5)
f.text(0.03, 0.976, f"The best 30: {sum(g > 0 for g in G)} made money in 2026", fontsize=18, fontweight="bold", color=INK, va="center")
f.text(0.03, 0.940, "Each one alone on $10,000, 1 January to 26 December 2026,\n0.5% risk per trade, after costs. Backtest, not MetaTrader.\nDark blue: passed every test (nearly all look at 2026 as well).", fontsize=11.8, color=SOFT, va="center", linespacing=1.45)
f.text(0.03, 0.029, "2026 was a good year: about 18 of 30 random settings made money too.\nThey often take the same trades: 30 settings are not 30 chances.\nAll 30 together at 0.5% each would have fallen 44% in between.", fontsize=11.8, color=SOFT, va="center", linespacing=1.45)
f.subplots_adjust(left=0.215, right=0.965, top=0.892, bottom=0.06, hspace=0.05); f.savefig(f"{RES}/best30.png", facecolor="#ffffff")
