#!/usr/bin/env python3
"""Puts the strategies into program/mirador.py and packs the zip.

    build.py strategies   writes the block between the two marker lines from the preset files (.set), value for value
    build.py check        compares that block with the preset files again; also run before every zip
    build.py zip          Mirador_MT5.zip from the folder program/ (same bytes for the same files)

The preset files are the 122 of the 48 rows in list48.csv (presets/trailing15, best_trailing and shadow48), and, off by default,
the ten of presets/best10_h1 and one of presets/btc_wf. The usual stop distance is the median over the preset's trades of 2026
(list48.csv, research/results). It is only used to show the usual lot size."""
import csv, glob, hashlib, json, os, pprint, statistics, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); PROGRAM = f"{HERE}/program/mirador.py"
BEGIN, END = "# ---- strategies: written by build.py from the preset files, do not edit ----\n", "# ---- end of strategies ----\n"
M30 = "Loma_WF_BTC_M30_xlzc_stoch_01_Buy_AllDay_NoFilter"
#: only for the look of the EA's chart, or used nowhere in the rules: not needed here
LOOKS = ("VerboseLog", "ShowLevels", "ShowStatusPanel", "MarkSignals", "ShowHumpLabels", "MACD_Signal", "Stoch_D", "NewsCurrency", "NewsWindowMinutes", "TradeComment", "RiskPercent")


def value(v):
    if v in ("true", "false"): return v == "true"
    if ":" in v: return v
    return float(v) if "." in v else int(v)


def preset(path):
    b = open(path, "rb").read(); t = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig"); d = {}
    for line in t.splitlines():
        if line.strip() and not line.startswith(";"): k, v = line.strip().split("=", 1); d[k] = v.split("||")[0]
    assert len(d) == 68, (path, len(d)); return d


def usual_stop(kind, no):
    if no is None: f = f"{ROOT}/research/results/mt5_python/replay_2026.csv"; rows = [r for r in csv.DictReader(open(f)) if r["preset"] == "bitcoin_30min"] if os.path.exists(f) else []       # its trades of 2026 are listed there with their stops
    else: f = f"{ROOT}/research/results/best10/ticks_2026_{kind}_until_2026-12-27.csv"; rows = [r for r in csv.DictReader(open(f)) if r["preset"] == str(no)]
    return round(statistics.median(abs(float(r["entry_price"]) - float(r["first_stop"])) / float(r["entry_price"]) * 100 for r in rows), 2) if rows else None


def strategies():
    rows = []
    for kind, folder, word, market in (("BTCUSD", "btc", "Bitcoin", "BTC"), ("XAUUSD", "gold", "Gold", "XAU")):
        for path in sorted(glob.glob(f"{ROOT}/presets/best10_h1/{folder}/*.set")):
            no = int(path.split("_Best")[1][0]); rows.append((f"{word.lower()}_{no}", f"{word} {no}", market, not (word == "Gold" and no == 2), path, usual_stop(kind, no)))
        if market == "BTC": rows.append(("bitcoin_30min", "Bitcoin 30min", "BTC", True, f"{ROOT}/presets/btc_wf/{M30}.set", usual_stop(kind, None)))
    assert len(rows) == 11; rows = [r[:4] + r[4:] + (r[0],) for r in rows]
    mine = [(f"{q['row']}_{q['setup']}", f"{q['market']} {q['tf']} {q['short']} {q['setup']}", "XAU" if q["market"] == "Gold" else "BTC", True, f"{ROOT}/{q['preset']}", float(q["usual_stop"]), q["row"]) for q in the_list()]; assert len(mine) == 122; rows = mine + [r[:3] + (False,) + r[4:] for r in rows]
    inputs = [{k: value(v) for k, v in preset(r[4]).items() if k not in LOOKS} for r in rows]
    same = {k: v for k, v in inputs[0].items() if all(i[k] == v and type(i[k]) is type(v) for i in inputs)}
    return same, [dict(key=r[0], name=r[1], row=r[6], market=r[2], on=r[3], preset=os.path.basename(r[4])[:-4], usual_stop=r[5], inputs={k: v for k, v in i.items() if k not in same}) for r, i in zip(rows, inputs)]


def the_list(): return list(csv.DictReader(open(f"{HERE}/list48.csv")))
def table():
    out = []
    for q in the_list():
        v = (q["row"], q["market"], q["tf"], f"{q['system']} ({q['trail_mode']})", float(q["list_pf"]), int(q["list_trades"]))
        if v not in out: out.append(v)
    assert len(out) == 48; return out


def block():
    same, rows = strategies(); f = lambda o: pprint.pformat(o, width=150, compact=True, sort_dicts=False); names = tuple(rows[0]["inputs"]); assert all(tuple(r["inputs"]) == names for r in rows)
    lines = "".join(f"    {tuple(r[k] for k in ('key', 'name', 'row', 'market', 'on', 'preset', 'usual_stop')) + (tuple(r['inputs'].values()),)!r},\n" for r in rows)
    return (BEGIN + "#: the 48 rows: name in settings.txt, market, time frame, trailing system (TrailMode), and what the list says: profit factor and trades of 16 May to 13 November 2026\nLIST = [\n" + "".join(f"    {v!r},\n" for v in table()) + "]\n\n"
            + "#: inputs that are the same in all preset files\nSAME = " + f(same) + "\n\n#: the other inputs, and one line per preset file with their values\nNAMES = " + f(names) + "\nSTRATEGIES = [dict(key=key, name=name, row=row, market=market, on=on, preset=preset, usual_stop=stop, inputs=dict(zip(NAMES, values))) for key, name, row, market, on, preset, stop, values in [\n" + lines + "]]\n" + END)


def split(text):
    a, b = text.index(BEGIN), text.index(END) + len(END); return text[:a], text[a:b], text[b:]


def check():
    sys.path.insert(0, f"{HERE}/program"); sys.dont_write_bytecode = True; import mirador as L
    same, rows = strategies(); assert L.SAME == same and L.STRATEGIES == rows and L.LIST == table(), "the strategies in the program are not those of the preset files: run build.py strategies"
    n = 0
    for r in L.STRATEGIES:
        path = glob.glob(f"{ROOT}/presets/*/**/{r['preset']}.set", recursive=True); d = preset(path[0]); x = dict(L.SAME, **r["inputs"])
        for k, v in d.items():
            if k not in LOOKS: assert x[k] == value(v), (r["key"], k, x[k], v); n += 1
        assert set(x) | set(LOOKS) == set(d)
    print(f"{len(L.STRATEGIES)} strategies, {n} values equal to the preset files; on:", sum(r["on"] for r in L.STRATEGIES)); magic = [s.magic for s in (L.Strategy(r) for r in L.STRATEGIES)]; assert len(set(magic)) == len(magic); assert all(len(f"Mirador {r['name']}") <= 29 for r in L.STRATEGIES)
    set_ = L.read_settings(f"{HERE}/program/settings.txt"); assert all(set_[r["row"]] == ("shadow" if r["on"] else "no") for r in L.STRATEGIES), "settings.txt switches something else on"


FILES = ["1_INSTALL.bat", "2_CHECK.bat", "3_SHADOW.bat", "4_TRADE.bat", "5_RESULTS.bat", "START_HERE.txt", "mirador.py", "requirements.txt", "settings.txt"]


def pack():
    check(); out = f"{HERE}/Mirador_MT5.zip"; names = FILES; more = set(os.listdir(f"{HERE}/program")) - set(FILES) - {"__pycache__"}
    if more: print("not packed:", sorted(more))                                 # a program that was run in that folder leaves notes and logs there: never pack those
    s = open(f"{HERE}/program/settings.txt").read(); assert "real_cent_account =\n" in s, "settings.txt names an account"; assert "\ntrading = no\n" in s, "4_TRADE is not locked"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            b = open(f"{HERE}/program/{n}", "rb").read()
            if n.endswith((".bat", ".txt")): b = b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")          # Windows line ends for what is opened in Notepad or run by Windows
            i = zipfile.ZipInfo(f"Mirador_MT5/{n}", (2026, 12, 28, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, b)
    print(out, os.path.getsize(out), hashlib.sha256(open(out, "rb").read()).hexdigest())


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "check"
    if what == "strategies":
        a, _, c = split(open(PROGRAM, encoding="utf-8").read()); open(PROGRAM, "w", encoding="utf-8", newline="\n").write(a + block() + c); check()
    elif what == "check": check()
    elif what == "zip": pack()
    elif what == "print": print(block())
    else: sys.exit(__doc__)
