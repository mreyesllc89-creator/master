"""The picture of WHICH_BEST.md: what each of the ten presets and the 30-minute Bitcoin preset alone made of $10,000 in 2026, and how many tests it passed. usage: best_of_chart.py -> research/results/best_of/best_of.png (needs matplotlib)"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "best_of"); INK, SOFT, LINE, BEST, REST = "#191919", "#666666", "#9c9c9c", "#184f95", "#c3ccd6"
P = json.load(open(f"{RES}/points.json"))["markets"]; M = next(d for d in json.load(open(f"{RES}/seven_m30.json"))["picks"] if d["preset_file"]); P["BTCUSD"]["presets"].append(dict(no="30 min", points=M["points"], of=7, alone=M["alone"]))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12.5, "text.parse_math": False})
f, A = plt.subplots(2, 1, figsize=(7.2, 7.6), dpi=200, facecolor="#ffffff", sharex=True, gridspec_kw=dict(height_ratios=[6.2, 5.2])); top = max(v["alone"]["end"] for m in P.values() for v in m["presets"]) - 10000; low = min(v["alone"]["end"] for m in P.values() for v in m["presets"]) - 10000
for a, (s, name) in zip(A, (("BTCUSD", "Bitcoin"), ("XAUUSD", "Gold"))):
    for y, v in enumerate(P[s]["presets"]):
        g = v["alone"]["end"] - 10000; win = v["no"] == P[s]["best"]; a.barh(-y, g, height=0.62, color=BEST if win else REST, zorder=2)
        a.annotate(f"{'+' if g >= 0 else '-'}${abs(g):,.0f}", (max(g, 0), -y), xytext=(6, 0), textcoords="offset points", va="center", color=INK, fontweight="bold" if win else "normal", zorder=3)
        a.text(1.0, -y, f"{v['points']} of {v['of']}", transform=a.get_yaxis_transform(), ha="right", va="center", color=INK, fontweight="bold" if win else "normal")
    a.axvline(0, color=LINE, lw=1, zorder=1); n = len(P[s]["presets"]); a.set_yticks([-y for y in range(n)]); a.set_yticklabels([f"{name} {v['no']}" for v in P[s]["presets"]]); a.tick_params(length=0, colors=INK); a.set_xticks([]); a.set_xlim(low * 1.15, top * 1.62); a.set_ylim(0.4 - n, 0.6)
    for t, v in zip(a.get_yticklabels(), P[s]["presets"]): t.set_fontweight("bold" if v["no"] == P[s]["best"] else "normal")
    for k in a.spines.values(): k.set_visible(False)
A[0].text(1.0, 0.86, "Tests passed", transform=A[0].get_yaxis_transform(), ha="right", color=SOFT, fontsize=11.5); A[0].text(0, 0.86, "Profit on $10,000", ha="left", color=SOFT, fontsize=11.5)
f.text(0.03, 0.955, f"Best: Bitcoin {P['BTCUSD']['best']} and Gold {P['XAUUSD']['best']}", fontsize=18, fontweight="bold", color=INK)
f.text(0.03, 0.911, "Each preset alone on $10,000, 1 January to 26 December 2026,\n0.5% risk per trade, after costs. Backtest, not MetaTrader.", fontsize=11.8, color=SOFT, va="center", linespacing=1.45)
f.subplots_adjust(left=0.215, right=0.965, top=0.825, bottom=0.02, hspace=0.10); f.savefig(f"{RES}/best_of.png", facecolor="#ffffff")
