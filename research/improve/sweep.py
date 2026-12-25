"""Every interval of the result files, draw against draw (written after the repeats had run; it judges nothing, it only lists).
python3 -I sweep.py <first run results> <repeat 2> <repeat 3> <repeat 4> [--json <file>]
An interval is a list [average, lower end, upper end]. Its side is "above" (lower end above zero), "below" (upper end below zero) or "includes zero".
Entries of a list are matched by their names (name, rule, spread, change, market, period, chart, exit ...), never by their place in the file."""
import json, os, sys, glob

a = [x for x in sys.argv[1:] if not x.startswith("--")]; out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
if out: a.remove(out)
NAMES = ["first run", "repeat 2", "repeat 3", "repeat 4"][:len(a)]
KEYS = ("name", "part", "sym", "rule", "spread", "change", "market", "period", "chart", "exit", "tf", "off", "wait", "kind", "job", "seed", "cost")


def is_iv(x): return isinstance(x, list) and len(x) == 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x) and x[1] <= x[0] <= x[2]
def side(x): return "above" if x[1] > 0 else "below" if x[2] < 0 else "includes zero"


def walk(x, path, got):
    if is_iv(x): got[path] = x; return
    if isinstance(x, dict):
        for k, v in x.items(): walk(v, f"{path}/{k}", got)
    elif isinstance(x, list) and x and all(isinstance(e, dict) for e in x):
        seen = {}
        for e in x:
            ident = [k for k in KEYS if k in e and not isinstance(e[k], (list, dict))] + [k for k in ("years",) if isinstance(e.get(k), list) and all(isinstance(s, str) for s in e[k])]
            key = ", ".join("-".join(e[k]) if isinstance(e[k], list) else f"{e[k]}" for k in ident)
            assert key and key not in seen, (path, key); seen[key] = 1
            walk({k: v for k, v in e.items() if k not in ident}, f"{path}/[{key}]", got)


runs = []
for d in a:
    got = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        if os.path.basename(f) in ("draw.json", "repeat.json", "sweep.json"): continue
        walk(json.load(open(f)), os.path.basename(f)[:-5], got)
    runs.append(got)
common = [p for p in runs[0] if all(p in r for r in runs)]
missing = sorted({p for r in runs for p in r} - set(common))
print(f"{len(common)} intervals are in all {len(runs)} draws" + (f"; {len(missing)} are a number in some draws and missing (NaN) in others:" if missing else "; none is missing in a draw"))
for p in missing: print("   ", p, "| a number in: " + (", ".join(n for n, r in zip(NAMES, runs) if p in r) or "no draw"))
same_numbers = [p for p in common if all(r[p] == runs[0][p] for r in runs)]
if same_numbers: print(f"{len(same_numbers)} of them are equal in every number in all draws")
flips = [p for p in common if len({side(r[p]) for r in runs}) > 1]
moved = [p for p in common if p not in same_numbers]
print(f"{len(moved)} intervals depend on the draw; {len(moved) - len(flips)} of them are on the same side of zero in all draws, {len(flips)} change side in at least one draw")
f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"
rows = []
for p in flips:
    near = max(min(abs(r[p][1]), abs(r[p][2])) for r in runs)      # how far the end nearest to zero is from zero, at most, over the draws
    rows.append({"where": p, "draws": {n: {"interval": r[p], "side": side(r[p])} for n, r in zip(NAMES, runs)}, "largest_distance_of_the_nearest_end_from_zero": near})
rows.sort(key=lambda r: -r["largest_distance_of_the_nearest_end_from_zero"])
print("\n## intervals that change side between the draws (last column: how far the end nearest to zero is from zero, at most, over the draws)\n| where | " + " | ".join(NAMES) + " | at most |\n|---|" + "---|" * (len(NAMES) + 1))
for r in rows: print(f"| {r['where']} | " + " | ".join(f(r["draws"][n]["interval"]) + (" *" if r["draws"][n]["side"] != r["draws"][NAMES[0]]["side"] else "") for n in NAMES) + f" | {r['largest_distance_of_the_nearest_end_from_zero']:.3f} |")
print("\n(* = another side than in the first run)")
print(f"in every draw the end nearest to zero is within 0.02R of it: {sum(r['largest_distance_of_the_nearest_end_from_zero'] <= .02 for r in rows)} of {len(rows)}")
by = {}
for r in rows:
    for n in NAMES[1:]:
        if r["draws"][n]["side"] != r["draws"][NAMES[0]]["side"]: by[n] = by.get(n, 0) + 1
print("another side than in the first run: " + ", ".join(f"{n} {by.get(n, 0)}" for n in NAMES[1:]) + f"; in at least one repeat {sum(any(r['draws'][n]['side'] != r['draws'][NAMES[0]]['side'] for n in NAMES[1:]) for r in rows)}")
# how far the averages move
d = sorted(max(r[p][0] for r in runs) - min(r[p][0] for r in runs) for p in moved)
print(f"spread of the averages over the draws, {len(moved)} intervals: middle {d[len(d) // 2]:.3f}R, nine in ten up to {d[int(len(d) * .9)]:.4f}R, largest {d[-1]:.3f}R")
w = sorted(moved, key=lambda p: -(max(r[p][0] for r in runs) - min(r[p][0] for r in runs)))[:5]
for p in w: print("   ", p, ", ".join(f"{r[p][0]:+.3f}" for r in runs))
if out: json.dump({"intervals": len(common), "equal_in_all_draws": len(same_numbers), "depend_on_the_draw": len(moved), "change_side": rows}, open(out, "w"), indent=1)
