"""Monte Carlo of the $10,000 account of account_best10.py: how much luck is in the result?
usage: montecarlo_best10.py [FOLDER]   -> montecarlo.json, montecarlo.csv and montecarlo_2026.png in FOLDER (default research/results/best10/account); needs what account_best10.py needs

The account is cut into days, each with all its open trades valued every minute, and a new year is put together from blocks of 28 days in a row that start on any day, drawn at random with repeats (a circular block bootstrap).
Whole blocks, because the presets often hold the same move together and trades stay open for days: drawing single trades would tear both apart. 28 days: four whole weeks and longer than any trade (26 days at most).
The length hardly matters, because one day's result says next to nothing about the next day's. Every drawn year has the 349 days of 1 January to 16 December.
Three sources: the ten in 2026 (prices and costs of ticks_2026_*.csv); ten presets picked by the same rule before each year from 2020 to 2025 (account_best10.py picked_before: one-minute prices and the costs of BEST10.md section 1);
the same from 2021 on, an account of its own.
Also: 2026 without its two best moves; both 2026 and 2020 to 2025 without the Bitcoin trades opened on a weekend (in 2026 a preset that skips one is free for its next signal; from 2020 to 2025 they are only struck from the list);
the days of 2026 in another order, each once (the end stays the same, only the drop changes); other block lengths; single trades one after the other, to show what that would hide.
It can only mix what happened: no larger move, no other costs, no wider spread. And it takes the average result of its source as given: whether that was luck it cannot tell."""
import json, os, sys, numpy as np, pandas as pd, numba as nb
import account_best10 as A, best10 as Z
DRAWS = 50000; FEW = 10000; BLOCK = 28; YEAR = 349; D = 1440; SEED = 5; Q = (1, 5, 25, 50, 75, 95, 99); LOSS = (15, 20, 25, 30, 40, 50); BELOW = (9000, 8000, 7000, 5000)


@nb.njit(parallel=True, cache=True)
def draw(c, hi, lo, fall, order, start):
    """c: equity at the start and after every minute; hi, lo: highest and lowest value of each day against its start; fall: largest drop inside the day; order: the days of every drawn year.
    Returns end, largest drop and lowest value of each year, and the equity after every week"""
    R, n = order.shape; end, drop, low = np.empty(R), np.empty(R), np.empty(R); week = np.empty((R, -(-n // 7)), np.float32)
    for r in nb.prange(R):
        e = start; top = start; worst = 0.0; least = start
        for k in range(n):
            d = order[r, k]; f = e / c[d * D]; least = min(least, e * lo[d])
            if fall[d] > worst or e * lo[d] < top * (1.0 - worst):                                      # only such a day can hold a new largest drop: look at every minute
                for i in range(d * D + 1, d * D + D + 1):
                    v = c[i] * f
                    if v > top: top = v
                    elif v < top * (1.0 - worst): worst = 1.0 - v / top
            else: top = max(top, e * hi[d])
            e = c[d * D + D] * f; week[r, k // 7] = e
        end[r] = e; drop[r] = 100.0 * worst; low[r] = least
    return end, drop, low, week


def curve(M, risk, first, last):
    """the account's equity at the start and after every minute, whole days only, and what draw needs of each day"""
    h, T, grid, e, _ = A.account(M, risk, first, last=last); n = len(e) // D; c = np.r_[h["deposit"], e][:n * D + 1]; assert abs(c[-1] - e[-1]) < 1e-9, "a trade ends after the last whole day"
    x = np.maximum(c[1:].reshape(n, D) / c[:-1:D][:, None], 0.0); top = np.maximum.accumulate(np.maximum(x, 1.0), 1); return (c, np.maximum(x.max(1), 1.0), np.minimum(x.min(1), 1.0), (1 - x / top).max(1)), h, T


def blocks(n, length, reps, rng, days=YEAR):
    """days of the drawn years: pieces of so many days in a row, each from a random day on; a year begins inside its first piece"""
    s = rng.integers(0, n, (reps, -(-days // length) + 1)); x = ((s[:, :, None] + np.arange(length)) % n).reshape(reps, -1); return np.take_along_axis(x, rng.integers(0, length, (reps, 1)) + np.arange(days), 1)


def shuffled(n, length, reps, rng):
    """each day once: the year cut into pieces from a random day on, the pieces in a random order"""
    out = np.empty((reps, n), np.int64); P = [np.arange(i, min(i + length, n)) for i in range(0, n, length)]
    for r in range(reps): out[r] = (np.concatenate([P[k] for k in rng.permutation(len(P))]) + rng.integers(n)) % n
    return out


def summary(end, drop, low):
    q = lambda v, d: {str(p): round(float(np.quantile(v, p / 100)), d) for p in Q}; share = lambda k: round(100 * float(np.mean(k)), 1)
    return dict(end=q(end, 0), biggest_drop_percent=q(drop, 1), years_with_a_loss_percent=share(end < A.DEPOSIT), years_with_a_drop_over={str(v): share(drop > v) for v in LOSS}, years_with_the_account_once_below={str(v): share(low < v) for v in BELOW})


def one_by_one(T, reps, rng):
    """single trades drawn with repeats and closed one after the other, each with its own result in percent of the account"""
    x = (T.usd / T.equity).values; b = A.DEPOSIT * np.cumprod(1 + x[rng.integers(0, len(x), (reps, len(x)))], 1); top = np.maximum(np.maximum.accumulate(b, 1), A.DEPOSIT); return b[:, -1], 100 * (1 - b / top).max(1), np.minimum(b.min(1), A.DEPOSIT)


def without(m, side, days):
    """a market without the signals of one side on some days"""
    m.sig = m.sig[~((m.sig.side == side) & np.isin(m.sig.entry_ms // A.DAY, [A.ms(d) // A.DAY for d in days]))]; return m


def fan(keep, J, out):
    """the range of the account over the year at 0.5% risk, drawn from 2026 and from 2020 to 2025"""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, SOFT, GRID, LINE = "#191919", "#666666", "#e6e6e6", "#7d7d7d"; plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.parse_math": False}); x = np.r_[np.arange(0, YEAR, 7), YEAR] / 7
    f, ax = plt.subplots(2, 1, figsize=(7.2, 8.8), dpi=200, facecolor="#ffffff")
    for a, name, head in zip(ax, ("2026", "2020 to 2025"), ("Years like 2026", "Years like 2020 to 2025 (presets picked the same way)")):
        q = np.quantile(keep[name], (0.05, 0.25, 0.5, 0.75, 0.95), axis=0); q = np.column_stack([np.full(5, A.DEPOSIT), q]); h = J[f"drawn from {name}"]["0.5"]; assert (np.abs(q[[0, 2, 4], -1] - [h["end"][k] for k in ("5", "50", "95")]) < 1).all()
        a.hlines(range(8000, 20000, 2000), 0, x[-1], color=GRID, lw=1, zorder=1); a.fill_between(x, q[0], q[4], color="#cfe0f7", lw=0, zorder=2); a.fill_between(x, q[1], q[3], color="#86b6ef", lw=0, zorder=3); a.plot([0, x[-1]], [A.DEPOSIT] * 2, color=LINE, lw=1, ls=(0, (4, 3)), zorder=4); a.plot(x, q[2], color="#184f95", lw=2, zorder=5)
        for k, t in ((4, "1 in 20 is better"), (2, "middle"), (0, "1 in 20 is worse")):
            for text, dy, c, w, z in ((f"${h['end'][('5', '', '50', '', '95')[k]]:,.0f}", 7, INK, "bold", 12), (t, -8, SOFT, "normal", 11)): a.annotate(text, (x[-1], q[k, -1]), xytext=(8, dy), textcoords="offset points", va="center", color=c, fontweight=w, fontsize=z)
        a.set_title(head, loc="left", fontsize=12.5, color=INK, fontweight="bold", pad=26); a.text(0, 1.035, f"{h['years_with_a_loss_percent']:.0f}% of the years lose money. Biggest drop: half over {h['biggest_drop_percent']['50']:.0f}%, 1 in 20 over {h['biggest_drop_percent']['95']:.0f}%.", transform=a.transAxes, fontsize=11.5, color=INK)
        a.set_xlim(0, 65); a.set_ylim(7700, 19400); a.set_xticks([0, 10, 20, 30, 40, 50]); a.xaxis.set_major_formatter(lambda v, _: f"week {v:.0f}" if v else "start"); a.set_yticks(range(8000, 20000, 2000)); a.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}"); a.tick_params(length=0, colors=SOFT); [v.set_visible(False) for v in a.spines.values()]
    n, o, u = (J[f"drawn from {k}"]["0.5"]["years_with_a_loss_percent"] for k in ("2026", "2020 to 2025", "2021 to 2025")); f.text(0.03, 0.937, f"Chance of a losing year: {n:.0f}% if it goes like 2026,\n{o:.0f}% like 2020 to 2025, {u:.0f}% without the strong 2020", fontsize=15, fontweight="bold", color=INK, linespacing=1.3)
    f.text(0.03, 0.895, f"{DRAWS:,} random years, $10,000 at 0.5% risk per trade. Backtest, not MetaTrader.\nIn any one week the dark band holds half of the years, both bands 9 of 10.", fontsize=12, color=INK, va="center", linespacing=1.4)
    f.subplots_adjust(left=0.115, right=0.985, top=0.795, bottom=0.035, hspace=0.36); f.savefig(f"{out}/montecarlo_2026.png", facecolor="#ffffff"); plt.close(f)


def main(out):
    os.makedirs(out, exist_ok=True); btc = lambda: A.Market("BTCUSD"); now = {s: A.Market(s) for s in Z.SYM}; best = dict(XAUUSD=(1, ["2026-01-19"]), BTCUSD=(-1, ["2026-11-07", "2026-11-08"])); R = lambda: np.random.default_rng(SEED)
    few = {s: without(A.Market(s), *v) for s, v in best.items()}; Z.setup(); old = {s: A.picked_before(s) for s in Z.SYM}; J = {}; table = {}; keep = {}; short = lambda s: {q: s[q] for q in ("end", "biggest_drop_percent", "years_with_a_loss_percent")}; day = (A.FIRST, A.LAST)
    SOURCES = {"2026": (now, *day), "2026, without its two best moves": (few, *day), "2026, no Bitcoin trades opened on weekends": (dict(now, BTCUSD=A.weekdays_only(btc())), *day), "2020 to 2025": (old, "2020-01-01", "2026-01-01"),
               "2020 to 2025, no Bitcoin trades opened on weekends": (dict(old, BTCUSD=A.weekdays_only(A.picked_before("BTCUSD"))), "2020-01-01", "2026-01-01"), "2021 to 2025": (old, "2021-01-01", "2026-01-01")}
    for risk in ("0.5", "1"):
        for name, (M, first, last) in SOURCES.items():
            c, h, T = curve(M, float(risk), first, last); n = len(c[1]); r = draw(*c, blocks(n, BLOCK, DRAWS, R()), A.DEPOSIT); J.setdefault(f"drawn from {name}", {})[risk] = summary(*r[:3]); table[f"{name}, {risk}% risk"] = r[:2]
            J.setdefault("sources", {}).setdefault(risk, {})[name] = dict(days=n, trades=h["trades"], end=h["end"], biggest_drop=h["biggest_drop"], skipped=len(h["skipped"]), cut_for_margin=h["cut_for_margin"])
            if risk == "0.5" and "," not in name: keep[name] = r[3]; J.setdefault("other block lengths, 0.5% risk", {})[name] = {f"{b} days": short(summary(*draw(*c, blocks(n, b, FEW, R()), A.DEPOSIT)[:3])) for b in (1, 7, 14, 56)}
            if name != "2026": continue
            r = draw(*c, np.arange(n)[None], A.DEPOSIT); assert abs(r[0][0] - h["end"]) < 0.01 and abs(r[1][0] - h["biggest_drop"]["percent"]) < 0.006      # the days in their own order are the account itself
            r = draw(*c, shuffled(n, BLOCK, FEW, R()), A.DEPOSIT); assert np.ptp(r[0]) < 1e-6 and abs(r[0][0] - h["end"]) < 0.01; J.setdefault("2026 in another order", {})[risk] = dict(end=h["end"], biggest_drop_percent=summary(*r[:3])["biggest_drop_percent"], real_drop_percent=h["biggest_drop"]["percent"], orders_with_a_smaller_drop_percent=round(100 * float(np.mean(r[1] < h["biggest_drop"]["percent"])), 1))
            J.setdefault("single trades of 2026, closed one after the other", {})[risk] = short(summary(*one_by_one(T, FEW, R())))
            g = [T[(T.sym == s) & (T.side == side) & np.isin(T.entry_ms // A.DAY, [A.ms(d) // A.DAY for d in days])] for s, (side, days) in best.items()]; assert [len(v) for v in g] == [5, 5]; J.setdefault("the two best moves of 2026", {})[risk] = {k: round(float(v.usd.sum()), 2) for k, v in zip(("five gold buys of 19 January, USD", "five Bitcoin sells of 7 and 8 November, USD"), g)}
    b = old["BTCUSD"].sig; w = (b.entry_ms // A.DAY + 3) % 7 >= 5; J["Bitcoin trades of 2020 to 2025 by the day they were opened"] = {k: dict(trades=len(v), R=round(float(v.sum()), 1), pf=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2)) for k, v in (("weekend", b.r[w]), ("weekday", b.r[~w]))}
    json.dump(dict(what=f"{DRAWS} years of {YEAR} days, each from blocks of {BLOCK} days drawn with repeats; $10,000 at the start; open trades valued every minute; percentiles. Other block lengths, another order and single trades: {FEW} draws. 2026: prices and costs of ticks_2026_*.csv; 2020 to 2025: one-minute prices and the costs of BEST10.md section 1", **J), open(f"{out}/montecarlo.json", "w"), indent=1)
    pd.DataFrame({"years out of 100 that are worse": range(1, 100)} | {f"{k}: {w}": np.round(np.quantile(r[i], q), d) for k, r in table.items() for w, i, d, q in (("end in USD", 0, 0, np.arange(1, 100) / 100), ("biggest drop in %", 1, 1, np.arange(99, 0, -1) / 100))}).to_csv(f"{out}/montecarlo.csv", index=False)      # both columns: the worst first
    try: fan(keep, J, out)
    except ImportError: print("matplotlib is not installed: no picture")
    return J


if __name__ == "__main__":
    for k, v in main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(Z.OUT, "account")).items():
        for r, w in v.items(): print(k, "|", r, "|", json.dumps(w)[:900])
