"""Prints the tables of README.md (the answer and sections 1 to 3) from the result files. Plain Python, no packages. usage: tables.py [folder with the json files, else ../results/improve]"""
import json, os, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "improve")
J = lambda n: json.load(open(f"{R}/{n}.json")); f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; ff = lambda x: f"{x:+.3f}"
N = J("n"); P = {(x["part"], x["name"]): x["charts"] for x in J("p")}; N6 = {x["name"]: x for x in J("n6")}
C = {(x["name"], x["change"]): x for x in N if "change" in x}; CH = {x["name"]: x["charts"] for x in N if "charts" in x}
COLS = (("Bitcoin 2020 to 2026", "Bitcoin"), ("Ethereum 2020 to 2026", "Ethereum"), ("Gold 2019 to 2026", "Gold"), ("Bitcoin and Ethereum 2017 to 2019", "Bitcoin and Ethereum"), ("Gold 2006 to 2018", "Gold"))
KM = {s: {(x["rule"], x["spread"]): x for x in J(f"k_{s}")} for s in ("BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "SOLUSDT", "XAUUSD")}


def years(s):
    """Years in which the filtered trades did better than all trades (20 USD spread)."""
    a, b = KM[s][("learning filter", "20")]["by_year"], KM[s][("no filter", "20")]["by_year"]; return f"{sum(a[y] > b[y] for y in b)}/{len(b)}"


print("## gains"); print("| Change | " + " | ".join(n for n, _ in COLS) + " |")
for c in sorted({k[1] for k in C}): print(f"| {c} | " + " | ".join(f"{f(C[(n, c)]['gain'])}, {C[(n, c)]['years_better']}/{C[(n, c)]['years']}" for n, _ in COLS) + " |")
print("| N6 learning filter | " + " | ".join(f"{f(KM[s][('learning filter minus no filter', '20')]['diff'])}, {years(s)}" for s in ("BTCUSDT", "ETHUSDT", "XAUUSD")) + " | " + " | ".join(f"{f(N6[n]['gain'])}, {N6[n]['years_better']}/{N6[n]['years']}" for n in ("Bitcoin and Ethereum 2017 to 2019", "Gold 2006 to 2018")) + " |")
print("## level after each change"); print("| Change | " + " | ".join(n for n, _ in COLS) + " |")
for c in sorted({k[1] for k in C}): print(f"| {c} | " + " | ".join(f"{ff(C[(n, c)]['without'][0])} to {f(C[(n, c)]['with_'])}, PF {C[(n, c)]['pf']:.2f}" for n, _ in COLS) + " |")
print("| N6 | " + " | ".join(f"{ff(KM[s][('no filter', '20')]['mean'][0])} to {f(KM[s][('learning filter', '20')]['mean'])}, PF {KM[s][('learning filter', '20')]['pf']:.2f}" for s in ("BTCUSDT", "ETHUSDT", "XAUUSD")) + " | " + " | ".join(f"{ff(N6[n]['none'][0])} to {f(N6[n]['filter'])}, PF {N6[n]['filter_pf']:.2f}" for n in ("Bitcoin and Ethereum 2017 to 2019", "Gold 2006 to 2018")) + " |")
print("## charts: after costs, before costs, cost share of the stop"); T = ("M2", "M3", "M5", "M10", "M15", "M30", "H1"); print("| Market | " + " | ".join(T) + " |")
for n in CH: print(f"| {n} | " + " | ".join(f"{ff(CH[n][t]['after'][0])} ({ff(CH[n][t]['before'])}, {100 * CH[n][t]['cost_share']:.0f}%)" for t in T) + " |")
print("## P: H1, own exits, trailing exit, gain")
for (part, n), c in P.items():
    h = c["H1"]; print(f"| {part} | {n} | {f(h['own'])}, PF {h['own_pf']:.2f} | {f(h['trailing'])}, PF {h['trailing_pf']:.2f} | {f(h['gain'])}, {h['years_better']}/{h['years']} | " + ", ".join(f"{t} {ff(c[t]['own'][0])} to {ff(c[t]['trailing'][0])}" for t in ("H2", "H4") if t in c) + " |")
print("## K"); 
for s in KM:
    for c in ("20", "10", "5", "none"): print(f"| {s} {c} | " + " | ".join(f"{f(KM[s][(r, c)]['mean'])}, PF {KM[s][(r, c)]['pf']:.2f}" for r in ("no filter", "plain trend rule", "learning filter")) + f" | gain {f(KM[s][('learning filter minus no filter', c)]['diff'])} | largest fall {KM[s][('no filter', c)]['drawdown']:.0f} to {KM[s][('learning filter', c)]['drawdown']:.0f} | 2026 {KM[s][('no filter', c)]['by_year']['2026']:+.3f} to {KM[s][('learning filter', c)]['by_year']['2026']:+.3f} | years {years(s)}")
print("## T")
for x in J("t"): print(x["chart"], x["signals"], f"minutes {x['gain_minutes']:+.3f} seconds {x['gain_seconds']:+.3f}")
print("## settings: trades a year, share above zero, R a year of the middle setting")
for x in J("settings"):
    if x["chart"] in ("M5", "M10", "M15", "H1"): print(x["market"], x["years"][0][:4], x["chart"], x["exit"], f"{x['trades_a_year']:.0f} trades, {100 * x['above_zero']:.0f}% above zero, {x['middle_R_a_year']:+.1f}R")
print("## buys and sells")
for x in J("sides"): print(x["market"], x["period"], x["chart"], x["exit"], f"buys {f(x['buys'])} sells {f(x['sells'])}")
