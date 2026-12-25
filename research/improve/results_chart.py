"""The results of the ten 1-hour presets in one picture: the $10,000 account in 2026, its months, and where the random years of the Monte Carlo end.
usage: results_chart.py [FOLDER]   -> results_chart.png in FOLDER (default research/results/best10/account), from the results.json and montecarlo.json there; the account's curve needs what account_best10.py needs"""
import json, os, sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path
import account_best10 as A, best10 as Z
INK, SOFT, GRID, LINE, BLUE, RED, GREY = "#191919", "#666666", "#e6e6e6", "#7d7d7d", "#257de0", "#ec4647", "#8a8a8a"; W, H = 7.2, 13.65; EDGE = 0.03
usd = lambda v: ("\u2212" if v < 0 else "") + f"${abs(v):,.0f}"


def column(a, x, v, col):
    """a column that is square at zero and rounded at its end"""
    w, rx, ry = 0.32, 0.05, min(60, abs(v)); e = v - np.sign(v) * ry
    a.add_patch(PathPatch(Path([(x - w, 0), (x - w, e), (x - w, v), (x - w + rx, v), (x + w - rx, v), (x + w, v), (x + w, e), (x + w, 0), (x - w, 0)], [1, 2, 3, 3, 2, 3, 3, 2, 79]), fc=col, lw=0, zorder=3))


def main(out):
    R = json.load(open(f"{out}/results.json"))["risk"]; M = json.load(open(f"{out}/montecarlo.json")); half, one = R["0.5"], R["1"]; day = lambda *d: pd.Timestamp(2026, *d)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.parse_math": False}); f = plt.figure(figsize=(W, H), dpi=200, facecolor="#ffffff")
    say = lambda y, text, **k: f.text(EDGE, 1 - y / H, text, **{"color": INK, "va": "center", "linespacing": 1.4, **k}); part = lambda y, head, sub: (say(y, head, fontsize=14, fontweight="bold"), say(y + 0.27, sub, fontsize=11.5, color=SOFT))
    axes = lambda y, h, x=0.115, w=0.87: f.add_axes([x, 1 - (y + h) / H, w, h / H])
    say(0.35, "Your ten presets: the results", fontsize=18, fontweight="bold"); say(0.85, "$10,000 account, 1 January to 16 December 2026, after costs.\nBacktest on past prices, not a run in MetaTrader.", fontsize=12.2)

    part(1.55, f"$10,000 became {usd(half['end'])}, or {usd(one['end'])} at 1% risk", f"Biggest drop on the way: {half['biggest_drop']['percent']:.0f}% at 0.5% risk per trade, {one['biggest_drop']['percent']:.0f}% at 1%")
    a = axes(2.05, 2.6); now = {s: A.Market(s) for s in Z.SYM}
    for risk, col, lw, z in (("1", GREY, 1.1, 3), ("0.5", BLUE, 1.7, 4)):
        h, _, grid, e, _ = A.account(now, float(risk)); assert h["end"] == R[risk]["end"]; t = pd.to_datetime(grid, unit="ms"); a.plot(t, e, color=col, lw=lw, zorder=z, solid_joinstyle="round"); a.plot(t[-1], e[-1], "o", ms=6.5, color=col, mec="#ffffff", mew=1.2, zorder=5)
        a.annotate(f"{risk}% risk\n{usd(e[-1])}", (t[-1], e[-1]), xytext=(9, 0), textcoords="offset points", va="center", color=INK, fontweight="bold")
    a.hlines(range(12000, 18000, 2000), day(1, 1), t[-1], color=GRID, lw=1, zorder=1); a.hlines(10000, day(1, 1), t[-1], color=LINE, lw=1, zorder=2)
    a.set_xlim(day(1, 1), pd.Timestamp(2027, 2, 24)); a.set_ylim(9600, 17400); a.set_yticks(range(10000, 18000, 2000)); a.yaxis.set_major_formatter(lambda v, _: usd(v)); a.set_xticks([day(m, 1) for m in range(1, 13, 2)]); a.xaxis.set_major_formatter(md.DateFormatter("%b"))

    mo = [v["result"] for v in half["months"].values()]; two = mo[0] + mo[10]; assert len(mo) == 12 and abs(sum(mo) - half["result"]) < 0.1 and two > sum(mo) and sorted(mo)[-2:] == [mo[10], mo[0]]
    part(5.55, "January and November made all of the profit", f"Result of each month in USD at 0.5% risk. The other ten months together: {usd(sum(mo) - two)}"); b = axes(5.98, 2.15)
    for i, v in enumerate(mo): column(b, i, v, BLUE if v > 0 else RED); b.annotate(f"{v:+,.0f}".replace("-", "\u2212"), (i, v), xytext=(0, np.sign(v) * 5), textcoords="offset points", ha="center", va="bottom" if v > 0 else "top", fontsize=10.8, color=INK, fontweight="bold" if i in (0, 10) else "normal")
    b.hlines((1000, 2000), -0.6, 11.6, color=GRID, lw=1, zorder=1); b.axhline(0, color=LINE, lw=1, zorder=4); b.set_xlim(-0.6, 11.6); b.set_ylim(-1130, 2430); b.set_yticks([0, 1000, 2000]); b.yaxis.set_major_formatter(lambda v, _: usd(v)); b.set_xticks(range(12)); b.set_xticklabels([day(m, 1).strftime("%b") for m in range(1, 13)])

    part(8.87, "Where another year could end", f"{int(M['what'].split()[0]):,} random years (Monte Carlo). Bar: where 9 of 10 years end. Dot: the middle.")
    c = axes(9.42, 3.15, EDGE, 0.94); c.set_xlim(3800, 37000); c.set_ylim(-3.75, 0.55); c.set_xticks([]); c.set_yticks([]); at = lambda text, x, y, dx, dy, **k: c.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", **{"color": INK, "fontsize": 11, "va": "center", "zorder": 6, **k}); white = dict(fc="#ffffff", ec="none", pad=1)
    for i, (years, risk) in enumerate((y, r) for y in ("2026", "2020 to 2025") for r in ("0.5", "1")):
        v = M[f"drawn from {years}"][risk]; lo, mid, hi = (v["end"][q] for q in ("5", "50", "95")); col = BLUE if risk == "0.5" else GREY
        c.add_patch(FancyBboxPatch((lo, -i - 0.08), hi - lo, 0.16, boxstyle="round,pad=0,rounding_size=260", mutation_aspect=0.08 / 260, fc=col, lw=0, zorder=3)); c.plot(mid, -i, "o", ms=9.5, color="#ffffff", mec=col, mew=2.4, zorder=5)
        at(f"Years like {years}, {risk}% risk", 3800, -i, 0, 19, fontsize=11.8, bbox=white); at(f"{v['years_with_a_loss_percent']:.0f} of 100 lose money", 37000, -i, 0, 19, fontsize=11.8, ha="right", fontweight="bold")
        at(usd(lo), lo, -i, -7, 0, ha="right"); at(usd(hi), hi, -i, 7, 0, ha="left"); at(usd(mid), mid, -i, 0, -14.5, ha="center", bbox=white)
    c.plot([10000] * 2, [-3.46, 0.2], color=LINE, lw=1.4, ls=(0, (4, 3)), zorder=2); c.text(10000, -3.63, "start: $10,000", fontsize=11, color=SOFT, ha="center", va="center")
    loss = lambda k: f"{M[f'drawn from {k}']['0.5']['years_with_a_loss_percent']:.0f}"; assert [k.split()[0] for k in M["the two best moves of 2026"]["0.5"]] == ["five", "five"]
    say(13.13, f"Careful: ten trades decide 2026. Without them {loss('2026, without its two best moves')} of 100 years lose money.\n2020 to 2025: ten presets picked the same way before each year, mostly others.\nWithout the strong year 2020, {loss('2021 to 2025')} of 100 years lose money. (Both at 0.5% risk.)", fontsize=11.5)
    for x in (a, b, c): x.set_axisbelow(True); x.tick_params(length=0, colors=SOFT); [s.set_visible(False) for s in x.spines.values()]
    f.savefig(f"{out}/results_chart.png", facecolor="#ffffff"); plt.close(f)


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(Z.OUT, "account"))
