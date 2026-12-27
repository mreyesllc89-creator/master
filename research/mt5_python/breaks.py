#!/usr/bin/env python3
"""Do the tests notice mistakes? Breaks a copy of loma_mt5.py in one place at a time and runs the tests that should notice it.

    breaks.py            all breaks (about a minute on four cores)          breaks.py WORDS ...    only the breaks whose names contain one of these"""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
#: what is broken, the text of the program, the text instead, the tests that should notice
BREAKS = [
 ("joins any open MT5 again", 'want = self.path or self.set["mt5_path"]', 'want = self.set["mt5_path"]', "terminals"),
 ("a signal can wait twice", '            if any(w["s"] is s and w["bar"] == bar for w in self.waiting): continue\n', '', "interrupted"),
 ("forgets that an order went out", '            w["sent"] = True\n', '', "interrupted"),
 ("ignores a change of account", 'if self.login is not None and (a.login, a.server) != self.login:', 'if False:', "accounts"),
 ("trades on any real account", 'if str(a.login) != mine:', 'if False:', "accounts"),
 ("trades on a real account without a number", 'if not mine: return', 'if False: return', "accounts"),
 ("trades on a real account that is no cent account", 'if a.currency.upper() not in CENT:', 'if False:', "accounts"),
 ("trades on a netting account", 'if a.margin_mode != HEDGING:', 'if False:', "accounts"),
 ("trades late signals", 'if tick.time - w["first"] > LATE:', 'if False:', "start_in_the_middle long_sleep connection"),
 ("ignores the spread limit", 'if spread > most + 1e-9:', 'if False:', "spread"),
 ("a second trade beside the open one", 'if any(p.magic == s.magic for p in positions): return drop("its last trade is still open")', 'pass', "all_together trade_and_restart stop_follows"),
 ("trades again on the same bar after a restart", 'if any(d.magic == s.magic and d.entry == 0 and d.time >= w["bar"] for d in deals):', 'if False:', "trade_and_restart"),
 ("the stop also moves back", 'if p.sl != 0 and not ((new - p.sl) * up >= s.x["TrailStep_Points"] * 0.01 and (new - p.sl) * up > 0.5 * i.point): return', 'pass', "stop_follows"),
 ("believes any value of one lot", 'if check > 0 and not 0.7 < loss / check < 1.4:', 'if False:', "wrong_worth"),
 ("ignores the margin", 'if margin <= 0.95 * a.margin_free: break', 'break', "margin"),
 ("sends again after an unclear answer", 'if code in UNSURE: ', 'if False: ', "answers"),
 ("gives up while the market is still closed", 'if code == CLOSED:', 'if False:', "market_closed"),
 ("no loss limit", 'if 0 < limit <= lost or d["braked"]:', 'if False:', "loss_limit"),
 ("never closes at the end of the day", 'if s.closes is not None and tick.time >= day_end(p.time, s.closes):', 'if False:', "end_of_day"),
 ("a missing stop stays missing", 'else: new = n["stop"] ', 'else: return ', "stop_taken_away"),
 ("tries to trade while the button is off", 'if self.blocked and self.mode != "watch":', 'if False:', "algo_trading"),
 ("watching sends orders", 'if self.mode == "watch": self.say(f"{s.name}: WOULD {text}."); return True', 'pass', "watching"),
 ("risks ten times too much", 'want = a.equity * self.set["risk_percent"] / 100.0', 'want = a.equity * self.set["risk_percent"] / 10.0', "small_account trade_and_restart check_and_results"),
 ("shows the account number", 'self.say(f"Account: {', 'self.say(f"Account {a.login}: {', "trade_and_restart accounts"),
]


def run(b):
    name, old, new, tests = b; text = open(f"{HERE}/program/loma_mt5.py", encoding="utf-8").read(); assert text.count(old) == 1, (name, text.count(old))
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(f"{d}/program"); [shutil.copy(f"{HERE}/{f}", d) for f in ("tests.py", "fake_mt5.py", "replay.py")]
        with open(f"{d}/program/loma_mt5.py", "w", encoding="utf-8") as f: f.write(text.replace(old, new))
        r = subprocess.run([sys.executable, "tests.py", *tests.split()], cwd=d, capture_output=True, text=True, timeout=300)
    bad = [q.split()[1] for q in r.stdout.splitlines() if q.startswith("FAILED")]; print(f"{'noticed' if bad else 'MISSED '} {name}: {', '.join(bad) or tests}", flush=True); return bool(bad)


if __name__ == "__main__":
    todo = [b for b in BREAKS if len(sys.argv) < 2 or any(w in b[0] for w in sys.argv[1:])]
    with ThreadPoolExecutor(4) as pool: seen = list(pool.map(run, todo))
    print(f"{sum(seen)} of {len(todo)} noticed"); sys.exit(not all(seen))
