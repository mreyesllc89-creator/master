"""The repeat (REPEAT.md): checks the twelve statements of the first run in every draw of settings and prints the figures side by side. Plain Python, no packages.
usage: repeat.py <results of the first run> <results of repeat 2> <repeat 3> <repeat 4> [<all four draws together>] [--json <file>]"""
import json, os, sys

FOUR = ("Bitcoin 2020 to 2026", "Gold 2019 to 2026", "Bitcoin and Ethereum 2017 to 2019", "Gold 2006 to 2018"); T5 = ("M5", "M10", "M15", "M30", "H1"); FIRST = "07bfd2c765199c85"
N1, N2, N3, N4, N5 = "N1 H1 instead of M5", "N2 cost rule", "N3 higher-timeframe filter on", "N4 trailing exit", "N5 H1, cost rule and filter"; NEED = ["n", "p", "settings", "ab", "n6", "k_BTCUSDT", "k_XAUUSD"] + [f"ce_{s}_{t}" for s in ("BTCUSDT", "XAUUSD") for t in T5]
f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; clear = lambda x: x[1] > 0; zero = lambda x: x[1] <= 0 <= x[2]


class Run:
    def __init__(self, folder, full=True):
        self.d = folder; self.full = full; J = lambda n: json.load(open(os.path.join(folder, n + ".json"))) if os.path.exists(os.path.join(folder, n + ".json")) else None
        miss = [n for n in (NEED if full else NEED[:3]) if J(n) is None]
        if miss: sys.exit(f"{folder}: missing {miss}")
        n = J("n"); self.gain = {(x["name"], x["change"]): x for x in n if "change" in x}; self.charts = {x["name"]: x["charts"] for x in n if "charts" in x}; self.p = {x["name"]: x["charts"] for x in J("p")}; self.settings = J("settings")
        self.draw = (J("draw") or dict(seed="loma-improve-2026-12-23", fingerprint=FIRST)) if full else dict(seed="all four", fingerprint="")
        if full: self.ab = {x["name"]: x for x in J("ab")}; self.n6 = {x["name"]: x for x in J("n6")}; self.k = {s: {(x["rule"], x["spread"]): x for x in J("k_" + s)} for s in ("BTCUSDT", "XAUUSD")}; self.ce = {(s, t): J(f"ce_{s}_{t}") for s in ("BTCUSDT", "XAUUSD") for t in T5}

    def c(self, s, key, tfs=T5):
        """Average trade after costs of an entry of test C (0, 0 = market order) over the charts given, each trade counted once."""
        v = [(c["trades"], c["after"][0]) for t in tfs for c in self.ce[(s, t)]["C"] if (c["off"], c["wait"]) == key]; return sum(n * a for n, a in v) / sum(n for n, _ in v)

    def statements(self):
        """Statement number -> (holds, list of the single comparisons that do not hold). Only what this folder has results for."""
        g = lambda name, ch: self.gain[(name, ch)]["gain"]; bad = lambda L: [n for n, ok in L if not ok]; S = {}; h = lambda n: self.p[n]["H1"]
        S[1] = [(f"{n}: {f(g(n, N1))}", clear(g(n, N1))) for n in FOUR]; S[2] = [(f"{n}: {f(g(n, N4))}", clear(g(n, N4))) for n in FOUR]
        S[4] = [(f"{n}: {f(g(n, N2))}", clear(g(n, N2))) for n in FOUR if n.startswith("Gold")]; S[5] = [(f"{n}: {f(g(n, N3))}", clear(g(n, N3))) for n in FOUR if n.startswith("Bitcoin")]
        S[6] = [(f"H1 with the new exit, {n}: {f(h(n)['trailing'])} PF {h(n)['trailing_pf']:.2f}", zero(h(n)["trailing"]) and h(n)["trailing_pf"] < 1.3) for n in FOUR[:2]]; S[7] = [(f"{FOUR[0]}: {f(h(FOUR[0])['gain'])}", not clear(h(FOUR[0])["gain"]))]
        S[8] = [(f"{FOUR[2]}: {f(g(FOUR[2], N2))}", not clear(g(FOUR[2], N2)))]; S[9] = [(f"{FOUR[3]}: {f(g(FOUR[3], N3))}", not clear(g(FOUR[3], N3)))]
        if self.full:
            kb, kx = self.k["BTCUSDT"], self.k["XAUUSD"]; k = kb[("learning filter minus no filter", "20")]["diff"]; a, b = self.n6[FOUR[2]]["gain"], self.n6[FOUR[3]]["gain"]; m = kb[("learning filter", "20")]
            S[3] = [(f"Bitcoin 2022 to 2026: {f(k)}", clear(k)), (f"{FOUR[2]}: {f(a)}", clear(a)), (f"{FOUR[3]}: {f(b)}", clear(b))]; S[6].append((f"kept by the learning filter, Bitcoin 2022 to 2026: {f(m['mean'])} PF {m['pf']:.2f}", zero(m["mean"]) and m["pf"] < 1.3))
            x = kx[("learning filter minus no filter", "20")]["diff"]; S[10] = [(f"gold 2022 to 2026: {f(x)}", not clear(x))]
            S[11] = [(f"{s} {t}: {f(self.ab[f'{s} {t}']['minus_random'])}", not clear(self.ab[f"{s} {t}"]["minus_random"])) for s in ("BTCUSDT", "XAUUSD") for t in T5]; L = []
            for s in ("BTCUSDT", "XAUUSD"):
                lim, mkt = self.c(s, (0.1, 10)), self.c(s, (0.0, 0)); L.append((f"{s} limit order {lim:+.4f} against the market order {mkt:+.4f}, all five charts", lim <= mkt))
                for t in T5:
                    c = self.ce[(s, t)]; d, e, x = c["D"]["top_minus_rest"], c["E"]["diff3"], c["F"]["after"]["diff"]
                    L += [(f"{s} {t} most agreed minus rest {f(d)}", not clear(d)), (f"{s} {t} after three losses minus the others {f(e)}", not e[2] < 0), (f"{s} {t} with the second market minus against {f(x)}", not clear(x))]
            S[12] = L
        return {k: (not bad(v), bad(v), len(v)) for k, v in sorted(S.items())}

    def figures(self):
        """The figures of the answer: name -> value, in the order of the report."""
        F = {}
        for n in FOUR[:2] + ("Bitcoin 2017 to 2019", "Gold 2006 to 2018"):
            F[f"{n}: average trade on M5"] = self.charts[n]["M5"]["after"][0]; F[f"{n}: average trade on H1"] = self.charts[n]["H1"]["after"][0]; F[f"{n}: average trade on H1 with the new exit"] = self.charts[n]["H1"]["trailing"][0]
        for n in FOUR[:2]: F[f"{n}: average trade on H1 with the cost rule and the higher-timeframe filter"] = self.gain[(n, N5)]["with_"][0]
        for ch in (N1, N4, N2, N3):
            for n in FOUR: F[f"gain {ch}, {n}"] = self.gain[(n, ch)]["gain"][0]
        if self.full:
            F["gain learning filter, Bitcoin 2022 to 2026"] = self.k["BTCUSDT"][("learning filter minus no filter", "20")]["diff"][0]; F["gain learning filter, gold 2022 to 2026"] = self.k["XAUUSD"][("learning filter minus no filter", "20")]["diff"][0]
            for n in FOUR[2:]: F[f"gain learning filter, {n}"] = self.n6[n]["gain"][0]
        for x in self.settings:
            if x["chart"] in ("M5", "H1") and x["market"] in ("BTCUSDT", "XAUUSD") and x["years"][0] >= "2019": F[f"middle setting, R a year: {x['market']} {x['chart']} {x['exit']}"] = x["middle_R_a_year"]; F[f"trades a year of a setting: {x['market']} {x['chart']} {x['exit']}"] = x["trades_a_year"]
        return F

    def levels(self):
        """The averages per trade after costs of README section 1 (every chart) and the gains of the answer table: for the spread between draws."""
        L = {f"{n} {t}": c[t]["after"][0] for n, c in self.charts.items() for t in c}; L.update({f"{n} | {ch}": self.gain[(n, ch)]["gain"][0] for n in FOUR for ch in (N1, N2, N3, N4)}); return L


if __name__ == "__main__":
    a = sys.argv[1:]; out = a[a.index("--json") + 1] if "--json" in a else None; a = a[:a.index("--json")] if "--json" in a else a
    names = ["first run", "repeat 2", "repeat 3", "repeat 4", "all four together"][:len(a)]; R = [Run(d, i < 4) for i, d in enumerate(a)]; S = [r.statements() for r in R]; four = R[:4]; head = "| | " + " | ".join(names) + " |\n|---|" + "---|" * len(names)
    print("draws: " + ", ".join(f"{n}: {r.draw['seed']} {r.draw['fingerprint']}" for n, r in zip(names, four)))
    if len({r.draw["fingerprint"] for r in four}) < len(four): print("WARNING: two folders hold the same draw of settings")
    print("\n## statements\n" + head)
    for k in range(1, 13): print(f"| {k} | " + " | ".join(("-" if k not in s else "holds" if s[k][0] else f"{len(s[k][1])} of {s[k][2]} not") for s in S) + " |")
    for nm, s in zip(names, S):
        for k, (ok, bad, _) in s.items():
            for b in bad: print(f"   {nm}, statement {k}, does not hold: {b}")
    rule = all(s[k][0] for s in S[1:4] for k in range(1, 8)); print(f"\nthe rule (statements 1 to 7 hold in every repeat): {'yes' if rule else 'NO'}")
    for k in (8, 9, 10): print(f"statement {k}: " + ", ".join(f"{n} {'holds' if s[k][0] else 'NOT'}" for n, s in zip(names, S) if k in s))
    print(f"single comparisons of statements 11 and 12 that differ from the first run: " + ", ".join(f"{n} {len(s[11][1])} of {s[11][2]} and {len(s[12][1])} of {s[12][2]}" for n, s in zip(names[1:4], S[1:4])))
    F = [r.figures() for r in R]; print("\n## figures\n" + head)
    for k in F[0]: print(f"| {k} | " + " | ".join((f"{x[k]:+.3f}" if "a year" not in k else f"{x[k]:+.1f}" if "R a year" in k else f"{x[k]:.0f}") if k in x else "-" for x in F) + " |")
    print("\n## intervals\n" + head)
    for ch in (N1, N4, N2, N3):
        for n in FOUR: print(f"| {ch}, {n} | " + " | ".join(f"{f(r.gain[(n, ch)]['gain'])}, {r.gain[(n, ch)]['years_better']}/{r.gain[(n, ch)]['years']}" for r in R) + " |")
    for lab, get in (("learning filter minus no filter, Bitcoin 2022 to 2026", lambda r: f(r.k["BTCUSDT"][("learning filter minus no filter", "20")]["diff"])), ("kept by the learning filter, Bitcoin 2022 to 2026", lambda r: f(r.k["BTCUSDT"][("learning filter", "20")]["mean"]) + f" PF {r.k['BTCUSDT'][('learning filter', '20')]['pf']:.2f}"),
                     ("learning filter minus no filter, gold 2022 to 2026", lambda r: f(r.k["XAUUSD"][("learning filter minus no filter", "20")]["diff"])), ("learning filter, " + FOUR[2], lambda r: f(r.n6[FOUR[2]]["gain"]) + f", {r.n6[FOUR[2]]['years_better']}/{r.n6[FOUR[2]]['years']}"), ("learning filter, " + FOUR[3], lambda r: f(r.n6[FOUR[3]]["gain"]) + f", {r.n6[FOUR[3]]['years_better']}/{r.n6[FOUR[3]]['years']}")):
        print(f"| {lab} | " + " | ".join(get(r) for r in four) + " |" + (" - |" if len(R) > 4 else ""))
    print("\n## the new exit on H1 (P): average trade with it, PF | its gain over the settings' own exits, years better\n" + head)
    for n in R[0].p:
        if "H1" in R[0].p[n]: print(f"| {n} | " + " | ".join(f"{f(r.p[n]['H1']['trailing'])} PF {r.p[n]['H1']['trailing_pf']:.2f}; gain {f(r.p[n]['H1']['gain'])}, {r.p[n]['H1']['years_better']}/{r.p[n]['H1']['years']}" for r in R) + " |")
    print("\n## limit order (0.1 of the risk better, 10 bars) against the market order, average trade after costs\n| | " + " | ".join(names[:4]) + " |\n|---|" + "---|" * 4)
    for s in ("BTCUSDT", "XAUUSD"):
        for lab, tfs in [("all five charts", T5)] + [(t, (t,)) for t in T5]: print(f"| {s} {lab} | " + " | ".join(f"{r.c(s, (0.1, 10), tfs):+.3f} against {r.c(s, (0.0, 0), tfs):+.3f}" for r in four) + " |")
    L = [r.levels() for r in four]; keys = [k for k in L[0] if all(k in x for x in L)]; spread = {k: max(x[k] for x in L) - min(x[k] for x in L) for k in keys}; far = {k: max(abs(x[k] - L[0][k]) for x in L[1:]) for k in keys}; w = max(spread, key=spread.get); v = max(far, key=far.get)
    print(f"\n## how far the averages move between the {len(four)} draws ({len(keys)} figures: every chart's average trade after costs, and the gains of N1 to N4)")
    print(f"largest distance from the first run: {far[v]:.3f}R ({v}: " + ", ".join(f"{x[v]:+.3f}" for x in L) + f"); largest spread: {spread[w]:.3f}R ({w}: " + ", ".join(f"{x[w]:+.3f}" for x in L) + f"); middle spread {sorted(spread.values())[len(spread) // 2]:.3f}R")
    if out: json.dump(dict(runs=names, draws=[r.draw for r in R], rule_holds=rule, statements=[{str(k): dict(holds=ok, comparisons=n, not_holding=bad) for k, (ok, bad, n) in s.items()} for s in S], figures=F), open(out, "w"), indent=1)
