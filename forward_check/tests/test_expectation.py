"""Tests for forward_check/expectation.py, webhook_log.py and alert_message.json.

Synthetic data only, written into a temporary directory. Standard library
only. Run from the repository root:
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s forward_check/tests -p "test_expectation.py"
"""
import contextlib
import csv
import http.client
import io
import json
import math
import os
import random
import shutil
import socket
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
FWD = os.path.dirname(HERE)
sys.path.insert(0, FWD)
import expectation  # noqa: E402
import webhook_log  # noqa: E402

NEW_TRADES_HEADER = [
    "Trade #", "Type", "Date/Time", "Signal", "Price USDT",
    "Position size (qty)", "Position size (value)", "Net P&L USDT", "Net P&L %",
    "Run-up USDT", "Run-up %", "Drawdown USDT", "Drawdown %",
    "Cumulative P&L USDT", "Cumulative P&L %",
]
START = datetime(2026, 1, 1, 0, 0)
R = 400          # resamples used in most tests (fast; seeded)


# --------------------------------------------------------------------------
# synthetic TradingView "List of trades" exports
# --------------------------------------------------------------------------
def make_trades(profits, qty=0.05, gap_minutes=360, start=START, price0=90000.0, seed=1):
    """One trade per profit value, entries every gap_minutes, exits half a gap later.
    The exit price is chosen so that the net P&L equals the given profit exactly
    (to the cent)."""
    rng = random.Random(seed)
    out = []
    for k, p in enumerate(profits):
        side = "long" if k % 2 == 0 else "short"
        d = 1 if side == "long" else -1
        ep = round(price0 + rng.uniform(-500, 500), 1)
        p = round(p, 2)
        xp = round(ep + d * p / qty, 1)
        profit = round(d * (xp - ep) * qty, 2)
        et = start + timedelta(minutes=gap_minutes * k)
        xt = et + timedelta(minutes=gap_minutes // 2)
        out.append({"side": side, "et": et, "ep": ep, "xt": xt, "xp": xp, "qty": qty, "profit": profit})
    return out


def write_trades_csv(path, trades, header=NEW_TRADES_HEADER, open_last=False, delim=","):
    rows = []
    cum = 0.0
    for k, tr in enumerate(trades, 1):
        profit = round(tr["profit"], 2)
        cum = round(cum + profit, 2)
        value = round(tr["ep"] * tr["qty"], 2)
        pct = round(100.0 * profit / value, 2)
        side = tr["side"]
        is_open = open_last and k == len(trades)
        entry_sig = "Long" if side == "long" else "Short"
        exit_sig = "Open" if is_open else ("Close L" if side == "long" else "Close S")
        for typ, sig, t, p in (("Entry " + side, entry_sig, tr["et"], tr["ep"]),
                               ("Exit " + side, exit_sig, tr["xt"], tr["xp"])):
            if is_open and typ.startswith("Exit"):
                rows.append([k, typ, "", sig, "", "%g" % tr["qty"], "", "", "", "", "", "", "", "", ""])
                continue
            rows.append([k, typ, t.strftime("%Y-%m-%d %H:%M"), sig, "%.1f" % p, "%g" % tr["qty"],
                         "%.2f" % value, "%.2f" % profit, "%.2f" % pct, "1.00", "0.00", "-1.00", "0.00",
                         "%.2f" % cum, "0.00"])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=delim)
        w.writerow(header)
        w.writerows(rows)
    return path


def gauss_profits(n, mean, sd, seed):
    rng = random.Random(seed)
    return [rng.gauss(mean, sd) for _ in range(n)]


def load(path):
    trades, info = expectation.lac.load_trades(path)
    return trades


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="fwd_expect_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.tmp, name)

    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = expectation.main(argv)
            except SystemExit as e:   # argparse errors
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def finding(self, report, fid):
        for d in report["findings"]:
            if d["id"] == fid:
                return d
        return None


# --------------------------------------------------------------------------
# expectation
# --------------------------------------------------------------------------
class TestExpectation(Base):
    @classmethod
    def setUpClass(cls):
        super(TestExpectation, cls).setUpClass()
        cls.pos_trades = make_trades(gauss_profits(300, 15.0, 60.0, seed=7))
        cls.pos_csv = write_trades_csv(os.path.join(cls.tmp, "pos.csv"), cls.pos_trades)
        cls.pos = load(cls.pos_csv)

    def test_deterministic_with_seed(self):
        a = expectation.run_expectation(self.pos, resamples=R, seed=5)
        b = expectation.run_expectation(self.pos, resamples=R, seed=5)
        self.assertEqual(json.dumps(a["report"], sort_keys=True), json.dumps(b["report"], sort_keys=True))
        self.assertEqual(a["markdown"], b["markdown"])
        c = expectation.run_expectation(self.pos, resamples=R, seed=6)
        self.assertNotEqual(a["report"]["band"]["effective"]["total"]["p50"],
                            c["report"]["band"]["effective"]["total"]["p50"])

    def test_percentiles_ordered_and_probabilities_in_range(self):
        rep = expectation.run_expectation(self.pos, resamples=R, seed=1)["report"]
        band = rep["band"]["effective"]
        for key in ("total", "max_drawdown", "win_rate", "longest_losing_streak", "lowest_point"):
            vals = [band[key]["p%d" % p] for p in (5, 25, 50, 75, 95)]
            self.assertEqual(vals, sorted(vals), key)
        for key in ("p_total_le_0", "p_drawdown_ge_historical"):
            self.assertGreaterEqual(band[key], 0.0)
            self.assertLessEqual(band[key], 1.0)
        for g in rep["min_trades"]["grid"]:
            self.assertGreaterEqual(g["p_total_le_0"], 0.0)
            self.assertLessEqual(g["p_total_le_0"], 1.0)
        self.assertLessEqual(band["lowest_point"]["p95"], 0.0)   # the path starts at 0
        for c in rep["tripwire"]["curve"]:
            self.assertLessEqual(c["p5"], c["p50"])

    def test_all_losing_trades_is_no_edge_exit_2(self):
        trades = make_trades([-abs(x) - 1 for x in gauss_profits(60, 10, 20, seed=3)])
        p = write_trades_csv(self.path("lose.csv"), trades)
        code, out, err = self.run_main(["--backtest", p, "--resamples", str(R), "--json", self.path("lose.json")])
        self.assertEqual(code, 2, err)
        self.assertTrue(out.startswith("# Forward-test expectation — NO EDGE:"), out[:120])
        with open(self.path("lose.json"), encoding="utf-8") as f:
            rep = json.load(f)
        self.assertEqual(rep["verdict"], "NO EDGE")
        self.assertEqual(rep["exit_code"], 2)
        neg = self.finding(rep, "EXP_NEGATIVE")
        self.assertEqual(neg["severity"], "FAIL")
        self.assertEqual(neg["evidence"]["series"], "raw")
        self.assertEqual(rep["trades"]["raw"]["win_rate"], 0.0)
        self.assertIsNone(rep["min_trades"]["min_trades"])
        self.assertEqual(self.finding(rep, "EXP_MIN_TRADES")["severity"], "WARN")
        self.assertEqual(rep["band"]["effective"]["p_total_le_0"], 1.0)
        self.assertTrue(rep["next"][0].startswith("Stop here"))

    def test_haircut_lowers_median_total_by_the_expected_amount(self):
        # constant quantity 0.05, 2 ticks of 0.5: 2 x 2 x 0.5 x 0.05 = 0.1 per trade
        raw = expectation.run_expectation(self.pos, forward_trades=50, resamples=R, seed=2)["report"]
        hc = expectation.run_expectation(self.pos, forward_trades=50, resamples=R, seed=2,
                                         slippage_ticks=2, tick=0.5)["report"]
        expected = 50 * 0.1
        shift = raw["band"]["effective"]["total"]["p50"] - hc["band"]["effective"]["total"]["p50"]
        self.assertAlmostEqual(shift, expected, delta=0.01 * expected)
        # the raw band is reported next to the haircut band, from the same draws
        self.assertAlmostEqual(hc["band"]["raw"]["total"]["p50"], raw["band"]["effective"]["total"]["p50"], places=9)
        self.assertEqual(hc["band"]["series"], "after haircut")
        ev = self.finding(hc, "EXP_HAIRCUT")["evidence"]
        self.assertAlmostEqual(ev["slippage_subtracted_total"], 0.1 * len(self.pos), places=6)
        self.assertIsNone(ev["fees_subtracted_total"])
        self.assertEqual(ev["tick_source"], "given with --tick")
        self.assertAlmostEqual(hc["trades"]["haircut"]["expectancy"], hc["trades"]["raw"]["expectancy"] - 0.1, places=9)
        self.assertIn("twice per trade", self.finding(hc, "EXP_HAIRCUT")["detail"])
        self.assertIn("reversal", self.finding(hc, "EXP_HAIRCUT")["detail"])

    def test_fee_haircut_arithmetic_minus_backtest_commission(self):
        rows, _ = expectation.extract_rows(self.pos)
        want_net = sum(0.04 / 100.0 * r["qty"] * (r["entry_price"] + r["exit_price"]) for r in rows)
        want_full = sum(0.06 / 100.0 * r["qty"] * (r["entry_price"] + r["exit_price"]) for r in rows)
        rep = expectation.run_expectation(self.pos, forward_trades=10, resamples=50, seed=1,
                                          fee_pct=0.06, backtest_fee_pct=0.02)["report"]
        ev = self.finding(rep, "EXP_HAIRCUT")["evidence"]
        self.assertAlmostEqual(ev["fees_subtracted_total"], want_net, places=6)
        self.assertAlmostEqual(ev["net_fee_pct"], 0.04, places=12)
        self.assertIsNone(ev["slippage_subtracted_total"])
        self.assertIn("already charged", self.finding(rep, "EXP_HAIRCUT")["detail"])
        self.assertAlmostEqual(rep["trades"]["raw"]["total"] - rep["trades"]["haircut"]["total"], want_net, places=6)
        rep2 = expectation.run_expectation(self.pos, forward_trades=10, resamples=50, seed=1, fee_pct=0.06)["report"]
        ev2 = self.finding(rep2, "EXP_HAIRCUT")["evidence"]
        self.assertAlmostEqual(ev2["fees_subtracted_total"], want_full, places=6)
        self.assertIn("counted twice", self.finding(rep2, "EXP_HAIRCUT")["detail"])
        # a backtest that charged more than you pay adds back, and says so
        rep3 = expectation.run_expectation(self.pos, forward_trades=10, resamples=50, seed=1,
                                           fee_pct=0.02, backtest_fee_pct=0.06)["report"]
        self.assertLess(self.finding(rep3, "EXP_HAIRCUT")["evidence"]["fees_subtracted_total"], 0.0)
        self.assertIn("adds back", self.finding(rep3, "EXP_HAIRCUT")["detail"])

    def test_haircut_turning_expectancy_negative_is_no_edge_after_haircut(self):
        trades = make_trades(gauss_profits(200, 3.0, 20.0, seed=11))    # small edge, mean about 3
        p = write_trades_csv(self.path("thin.csv"), trades)
        rep = expectation.run_expectation(load(p), resamples=R, seed=1, slippage_ticks=100, tick=1.0)   # 2 x 100 x 1.0 x 0.05 = 10 per trade
        self.assertEqual(rep["verdict"], "NO EDGE")
        self.assertEqual(rep["exit_code"], 2)
        r = rep["report"]
        self.assertGreater(r["trades"]["raw"]["expectancy"], 0.0)
        self.assertLessEqual(r["trades"]["haircut"]["expectancy"], 0.0)
        self.assertEqual(self.finding(r, "EXP_HAIRCUT")["severity"], "WARN")
        self.assertEqual(self.finding(r, "EXP_NEGATIVE")["evidence"]["series"], "after haircut")
        self.assertIn("after haircut", r["verdict_line"])

    def test_min_trades_grid_monotone_and_days(self):
        rep = expectation.run_expectation(self.pos, resamples=R, seed=1)["report"]
        grid = rep["min_trades"]["grid"]
        ns = [g["n"] for g in grid]
        self.assertEqual(ns, list(expectation.MIN_TRADES_GRID))
        probs = [g["p_total_le_0"] for g in grid]
        for a, b in zip(probs, probs[1:]):
            self.assertGreaterEqual(a, b, probs)
        mn = rep["min_trades"]["min_trades"]
        self.assertIsNotNone(mn)
        self.assertEqual(mn, next(g["n"] for g in grid if g["p_total_le_0"] <= 0.05))
        rate = rep["trades"]["raw"]["trades_per_day"]
        self.assertAlmostEqual(rep["min_trades"]["days_at_backtest_rate"], mn / rate, places=9)
        self.assertEqual(rep["min_trades"]["resamples_used"], R)
        self.assertIn("You need about %d trades" % mn, rep["findings"] and expectation.render_markdown(
            rep, "You need about %d trades" % mn))

    def test_tripwire_curve_length_N_and_points(self):
        N = 37
        rep = expectation.run_expectation(self.pos, forward_trades=N, resamples=R, seed=1)["report"]
        curve = rep["tripwire"]["curve"]
        self.assertEqual(len(curve), N)
        self.assertEqual([c["k"] for c in curve], list(range(1, N + 1)))
        self.assertFalse(rep["tripwire"]["curve_thinned"])
        ks = [c["k"] for c in rep["tripwire"]["points"]]
        self.assertEqual(ks, sorted(set([round(N / 4.0), round(N / 2.0), round(3 * N / 4.0), N])))
        self.assertAlmostEqual(curve[-1]["p5"], rep["band"]["effective"]["total"]["p5"], places=9)
        self.assertAlmostEqual(rep["tripwire"]["ruin_line"], rep["band"]["effective"]["lowest_point"]["p5"], places=9)
        self.assertLessEqual(rep["tripwire"]["ruin_line"], 0.0)
        # the whole curve is in the JSON, the quarter points in the markdown
        md = expectation.run_expectation(self.pos, forward_trades=N, resamples=R, seed=1)["markdown"]
        for c in rep["tripwire"]["points"]:
            self.assertIn("| %d | %s |" % (c["k"], expectation.fnum(c["p5"])), md)

    def test_block_bootstrap_keeps_streaks(self):
        # 6 wins then 6 losses, repeated: a plain bootstrap mixes them, blocks keep the runs
        profits = []
        for _ in range(20):
            profits += [10.0] * 6 + [-10.0] * 6
        trades = make_trades(profits)
        p = write_trades_csv(self.path("streaky.csv"), trades)
        tr = load(p)
        plain = expectation.run_expectation(tr, forward_trades=60, resamples=R, seed=1, block=1)["report"]
        blocky = expectation.run_expectation(tr, forward_trades=60, resamples=R, seed=1, block=6)["report"]
        ps, bs = plain["band"]["effective"]["longest_losing_streak"], blocky["band"]["effective"]["longest_losing_streak"]
        self.assertGreaterEqual(bs["p50"], ps["p50"])
        self.assertGreaterEqual(bs["p95"], ps["p95"])
        self.assertGreaterEqual(bs["p50"], 6.0)
        self.assertEqual(blocky["inputs"]["block_used"], 6)

    def test_forward_days_horizon_arithmetic(self):
        rep = expectation.run_expectation(self.pos, resamples=50, seed=1)["report"]      # default 30 days
        st = rep["trades"]["raw"]
        span = (self.pos_trades[-1]["et"] - self.pos_trades[0]["et"]).total_seconds() / 86400.0
        self.assertAlmostEqual(st["span_days"], span, places=9)
        self.assertAlmostEqual(st["trades_per_day"], 300 / span, places=9)
        self.assertEqual(rep["horizon"]["n_forward"], max(10, int(round(30.0 * 300 / span))))
        self.assertEqual(rep["horizon"]["source"], "--forward-days x trades per day")
        rep2 = expectation.run_expectation(self.pos, forward_days=7, resamples=50, seed=1)["report"]
        self.assertEqual(rep2["horizon"]["n_forward"], max(10, int(round(7.0 * 300 / span))))
        rep3 = expectation.run_expectation(self.pos, forward_days=0.01, resamples=50, seed=1)["report"]
        self.assertEqual(rep3["horizon"]["n_forward"], 10)
        self.assertIn("raised to the minimum of 10", self.finding(rep3, "EXP_HORIZON")["detail"])
        rep4 = expectation.run_expectation(self.pos, forward_trades=7, resamples=50, seed=1)["report"]
        self.assertEqual(rep4["horizon"]["n_forward"], 7)
        self.assertEqual(rep4["horizon"]["source"], "--forward-trades")
        self.assertAlmostEqual(rep4["horizon"]["horizon_days"], 7 / (300 / span), places=9)

    def test_cli_json_out_quiet_and_exit_code(self):
        j, m = self.path("cli.json"), self.path("cli.md")
        code, out, err = self.run_main(["--backtest", self.pos_csv, "--resamples", str(R), "--json", j, "--out", m, "--quiet"])
        self.assertIn(code, (0, 1), err)
        self.assertEqual(err, "")
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertTrue(out.startswith(("USABLE:", "WEAK:")), out)
        with open(j, encoding="utf-8") as f:
            rep = json.load(f)
        self.assertEqual(rep["tool"], "forward_check expect")
        self.assertEqual(rep["version"], "1.0")
        self.assertEqual(rep["exit_code"], code)
        self.assertEqual(rep["inputs"]["backtest"], self.pos_csv)
        self.assertEqual(rep["inputs"]["unit"], "USDT")
        with open(m, encoding="utf-8") as f:
            md = f.read()
        self.assertTrue(md.startswith("# Forward-test expectation — " + rep["verdict"]), md[:100])
        for sec in ("## What to expect in the next", "## Tripwire", "## Minimum trades", "## Findings",
                    "## Not checked", "## What to do next", "## Inputs"):
            self.assertIn(sec, md)
        # without --quiet and without --out the report goes to stdout
        code2, out2, _ = self.run_main(["--backtest", self.pos_csv, "--resamples", str(R)])
        self.assertEqual(code2, code)
        self.assertTrue(out2.startswith("# Forward-test expectation — "))
        self.assertEqual(out2.strip(), md.strip())

    def test_bad_input_exit_3(self):
        cases = [
            ["--backtest", self.path("missing.csv")],
            ["--backtest", self.pos_csv, "--block", "0"],
            ["--backtest", self.pos_csv, "--forward-trades", "5", "--forward-days", "3"],
            ["--backtest", self.pos_csv, "--since", "yesterday"],
            ["--backtest", self.pos_csv, "--slippage-ticks", "nan"],     # negative is valid (adds back), nan is not
            ["--backtest", self.pos_csv, "--forward-days", "0"],
            ["--backtest", self.pos_csv, "--risk-unit", "BTC"],
            ["--backtest", self.pos_csv, "--resamples", "0"],
            ["--backtest", self.pos_csv, "--since", "2026-03-01", "--until", "2026-02-01"],
        ]
        for argv in cases:
            code, out, err = self.run_main(argv + ["--resamples", "20"] if "--resamples" not in argv else argv)
            self.assertEqual(code, 3, argv)
            self.assertTrue(err.startswith("Input error:"), (argv, err))
        # a header-only file, a one-trade file and no --backtest at all
        hdr = self.path("hdr.csv")
        with open(hdr, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(NEW_TRADES_HEADER)
        code, _, err = self.run_main(["--backtest", hdr])
        self.assertEqual(code, 3)
        self.assertTrue(err.startswith("Input error:"), err)
        one = write_trades_csv(self.path("one.csv"), make_trades([5.0]))
        code, _, err = self.run_main(["--backtest", one])
        self.assertEqual(code, 3)
        self.assertIn("at least 2 closed trades", err)
        code, _, err = self.run_main([])
        self.assertEqual(code, 3)
        self.assertIn("Input error:", err)
        # a haircut on an export without a quantity column
        noqty = self.path("noqty.csv")
        with open(noqty, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Trade #", "Type", "Date/Time", "Signal", "Price USDT", "Net P&L USDT"])
            for k, tr in enumerate(self.pos_trades[:30], 1):
                w.writerow([k, "Entry " + tr["side"], tr["et"].strftime("%Y-%m-%d %H:%M"), "Long", "%.1f" % tr["ep"], "%.2f" % tr["profit"]])
                w.writerow([k, "Exit " + tr["side"], tr["xt"].strftime("%Y-%m-%d %H:%M"), "Close", "%.1f" % tr["xp"], "%.2f" % tr["profit"]])
        code, _, err = self.run_main(["--backtest", noqty, "--slippage-ticks", "2", "--tick", "0.1", "--resamples", "20"])
        self.assertEqual(code, 3)
        self.assertIn("quantity", err)
        code, _, err = self.run_main(["--backtest", noqty, "--resamples", "20", "--quiet"])
        self.assertIn(code, (0, 1, 2), err)      # without a haircut the file is fine

    def test_since_until_filter_and_open_trade_skipped(self):
        p = write_trades_csv(self.path("open.csv"), self.pos_trades, open_last=True)
        rep = expectation.run_expectation(load(p), resamples=50, seed=1)["report"]
        self.assertEqual(rep["inputs"]["trades_used"], 299)
        self.assertEqual(rep["inputs"]["skipped"]["open"], 1)
        rep2 = expectation.run_expectation(self.pos, since="2026-01-10", until="2026-01-19", resamples=50, seed=1)["report"]
        want = [t for t in self.pos_trades if datetime(2026, 1, 10) <= t["et"] < datetime(2026, 1, 20)]
        self.assertEqual(rep2["inputs"]["trades_used"], len(want))
        self.assertEqual(rep2["inputs"]["skipped"]["outside_range"], 300 - len(want))
        self.assertEqual(rep2["inputs"]["since"], "2026-01-10 00:00")
        self.assertEqual(rep2["inputs"]["until"], "2026-01-20 00:00")   # date-only --until covers the whole day
        self.assertEqual(rep2["trades"]["raw"]["first_entry"], want[0]["et"].strftime("%Y-%m-%d %H:%M"))

    def test_concentration_warning(self):
        profits = [2.0] * 119 + [1000.0]
        p = write_trades_csv(self.path("conc.csv"), make_trades(profits))
        rep = expectation.run_expectation(load(p), resamples=R, seed=1)
        self.assertEqual(rep["verdict"], "WEAK")
        self.assertEqual(rep["exit_code"], 1)
        f = self.finding(rep["report"], "EXP_CONCENTRATION")
        self.assertEqual(f["severity"], "WARN")
        self.assertGreater(f["evidence"]["best_trade_share"], 0.25)
        self.assertGreater(f["evidence"]["best_5pct_share"], 0.5)
        self.assertIsNone(self.finding(rep["report"], "EXP_SMALL_SAMPLE"))
        self.assertTrue(any("best 6 trades" in x for x in rep["report"]["next"]))
        # no concentration finding when the total is not positive (shares undefined)
        neg = make_trades([-1.0] * 50 + [20.0])
        rep2 = expectation.run_expectation(load(write_trades_csv(self.path("negconc.csv"), neg)), resamples=50, seed=1)["report"]
        self.assertIsNone(self.finding(rep2, "EXP_CONCENTRATION"))
        self.assertIsNone(rep2["trades"]["raw"]["best_5pct_share"])
        self.assertTrue(any("not positive" in x for x in rep2["not_checked"]))

    def test_small_sample_warning(self):
        p = write_trades_csv(self.path("small.csv"), make_trades(gauss_profits(30, 50.0, 10.0, seed=2)))
        rep = expectation.run_expectation(load(p), resamples=R, seed=1)
        f = self.finding(rep["report"], "EXP_SMALL_SAMPLE")
        self.assertEqual(f["severity"], "WARN")
        self.assertEqual(f["evidence"]["n"], 30)
        self.assertEqual(rep["verdict"], "WEAK")
        self.assertIn("EXP_SMALL_SAMPLE", rep["report"]["verdict_line"])

    def test_usable_verdict_exit_0(self):
        p = write_trades_csv(self.path("good.csv"), make_trades(gauss_profits(200, 40.0, 30.0, seed=4)))
        rep = expectation.run_expectation(load(p), resamples=R, seed=1)
        self.assertEqual(rep["verdict"], "USABLE")
        self.assertEqual(rep["exit_code"], 0)
        self.assertEqual(rep["report"]["counts"], {"FAIL": 0, "WARN": 0, "INFO": 6})
        ids = sorted(d["id"] for d in rep["findings"])
        self.assertEqual(ids, ["EXP_BAND", "EXP_HORIZON", "EXP_INPUTS", "EXP_MIN_TRADES", "EXP_TRADES", "EXP_TRIPWIRE"])

    def test_json_serialisable_no_nan_no_datetime(self):
        rep = expectation.run_expectation(self.pos, resamples=50, seed=1, slippage_ticks=1, tick=0.1, fee_pct=0.05)["report"]
        text = json.dumps(rep, allow_nan=False)
        self.assertNotIn("NaN", text)
        self.assertNotIn("Infinity", text)
        self.assertIsInstance(rep["trades"]["raw"]["first_entry"], str)

    def test_edge_cases_n1_identical_trades_block_longer_than_series(self):
        rep = expectation.run_expectation(self.pos, forward_trades=1, resamples=50, seed=1)["report"]
        self.assertEqual(len(rep["tripwire"]["curve"]), 1)
        self.assertEqual([c["k"] for c in rep["tripwire"]["points"]], [1])
        ident = make_trades([5.0] * 12)
        tr = load(write_trades_csv(self.path("ident.csv"), ident))
        rep2 = expectation.run_expectation(tr, resamples=50, seed=1, block=500, slippage_ticks=1)["report"]
        band = rep2["band"]["effective"]["total"]
        self.assertEqual(len(set(band.values())), 1)          # identical trades: a point whatever the block
        self.assertEqual(rep2["inputs"]["block_used"], 12 // expectation.BLOCK_SHARE)   # 500 -> 2, not 12
        self.assertEqual(rep2["inputs"]["tick_source"], "estimated from the price decimals")   # 24 prices
        self.assertEqual(rep2["trades"]["raw"]["max_drawdown"], 0.0)
        self.assertEqual(rep2["trades"]["raw"]["p_value_mean_gt_0"], 0.0)
        self.assertIsNone(rep2["trades"]["raw"]["profit_factor"])
        self.assertIn("--block 500 was cut to 2", self.finding(rep2, "EXP_INPUTS")["detail"])
        self.assertIn("1 tick of slippage", self.finding(rep2, "EXP_INPUTS")["detail"])
        # 2..4 trades: a fifth is 0, so the block is 1 (plain)
        self.assertEqual(expectation.effective_block(3, 4), 1)
        self.assertEqual(expectation.effective_block(1, 4), 1)

    def test_block_cap_keeps_the_band_random(self):
        # MUST 1: block = series length left ONE possible path: a point band, p-value 0, a
        # minimum-trades grid of zeros. The block is now capped at a fifth of the series and
        # the report says so; the p-value and the grid use the same cap.
        trades = make_trades(gauss_profits(60, 5.0, 60.0, seed=22))      # a thin edge: p-values well above 0
        tr = load(write_trades_csv(self.path("sixty.csv"), trades))
        full = expectation.run_expectation(tr, resamples=R, seed=1, block=60)["report"]
        twelve = expectation.run_expectation(tr, resamples=R, seed=1, block=12)["report"]
        plain = expectation.run_expectation(tr, resamples=R, seed=1, block=1)["report"]
        self.assertEqual(full["inputs"]["block"], 60)
        self.assertEqual(full["inputs"]["block_used"], 12)
        band = full["band"]["effective"]["total"]
        self.assertLess(band["p5"], band["p50"])
        self.assertLess(band["p50"], band["p95"])
        self.assertGreater(full["trades"]["raw"]["p_value_mean_gt_0"], 0.0)
        self.assertGreater(plain["trades"]["raw"]["p_value_mean_gt_0"], 0.0)
        self.assertEqual(plain["inputs"]["block_used"], 1)
        probs = [g["p_total_le_0"] for g in full["min_trades"]["grid"]]
        self.assertGreater(probs[0], 0.0)
        self.assertNotEqual(full["min_trades"]["min_trades"], 10)
        # block 60 and block 12 are the same computation (same seed, same cap)
        self.assertEqual(full["band"], twelve["band"])
        self.assertEqual(full["min_trades"], twelve["min_trades"])
        self.assertEqual(full["trades"]["raw"]["p_value_mean_gt_0"], twelve["trades"]["raw"]["p_value_mean_gt_0"])
        self.assertIn("--block 60 was cut to 12", self.finding(full, "EXP_INPUTS")["detail"])
        self.assertIn("a fifth", self.finding(full, "EXP_INPUTS")["detail"])
        self.assertTrue(any(x.startswith("Block bootstrap: --block 60 was cut to 12") for x in full["not_checked"]))
        self.assertFalse(any(x.startswith("Block bootstrap") for x in twelve["not_checked"]))
        self.assertNotIn("was cut", self.finding(twelve, "EXP_INPUTS")["detail"])
        for block, n, want in [(1, 60, 1), (60, 60, 12), (12, 60, 12), (13, 60, 12), (30, 60, 12),
                               (500, 12, 2), (2, 9, 1), (2, 10, 2), (None, 60, 1), (0, 60, 1)]:
            self.assertEqual(expectation.effective_block(block, n), want, (block, n))
        # the minimum is the first grid value from which P stays <= 5%, not the first dip
        self.assertEqual(expectation.first_stable([0.247, 0.41, 0.0, 0.049, 0.06, 0.02, 0.0]), 5)
        self.assertEqual(expectation.first_stable([0.5, 0.1]), None)
        self.assertEqual(expectation.first_stable([0.0]), 0)
        self.assertEqual(expectation.first_stable([0.05, 0.05]), 0)
        self.assertEqual(expectation.first_stable([0.2, 0.051, 0.05]), 2)

    def test_same_minute_trades_keep_trade_number_order(self):
        # MUST 2: trades 9 (-100) and 10 (+100) enter in the same minute; sorted as text
        # '10' came before '9', so the path, the max drawdown and the streaks were scrambled.
        profits = [-10, -10, 5, 5, 5, 5, 5, 5, -100, 100, -10, 5]
        trades = make_trades(profits, gap_minutes=60)
        trades[9]["et"] = trades[8]["et"]            # trade 10 enters when trade 9 does
        trades[9]["xt"] = trades[8]["xt"]
        tr = load(write_trades_csv(self.path("samemin.csv"), trades))
        rows, _ = expectation.extract_rows(tr)
        self.assertEqual([r["num"] for r in rows], [str(k) for k in range(1, 13)])
        self.assertEqual([r["profit"] for r in rows], [float(p) for p in profits])
        rep = expectation.run_expectation(tr, resamples=50, seed=1)["report"]
        self.assertEqual(rep["trades"]["raw"]["max_drawdown"], 100.0)     # 110 in the scrambled order
        self.assertEqual(rep["trades"]["raw"]["longest_losing_streak"], 2)
        # numbers sort as numbers, anything else as text after them
        keys = sorted(["10", "9", "100", "99", "b", "a", None], key=expectation._num_sort_key)
        self.assertEqual(keys, ["9", "10", "99", "100", None, "a", "b"])

    def test_forward_days_none_means_the_default_30(self):
        # SHOULD 3: the reconcile builder passes forward_days=None (flag absent); with
        # forward_trades this raised "--forward-days must be positive"
        a = expectation.run_expectation(self.pos, forward_trades=10, forward_days=None, resamples=20, seed=1)["report"]
        self.assertEqual(a["horizon"]["n_forward"], 10)
        b = expectation.run_expectation(self.pos, forward_days=None, resamples=20, seed=1)["report"]
        c = expectation.run_expectation(self.pos, forward_days=30.0, resamples=20, seed=1)["report"]
        self.assertEqual(b["horizon"], c["horizon"])
        self.assertEqual(b["inputs"]["forward_days"], 30.0)
        with self.assertRaises(expectation.InputError):
            expectation.run_expectation(self.pos, forward_days=0, resamples=20, seed=1)
        with self.assertRaises(expectation.InputError):
            expectation.run_expectation(self.pos, forward_days=-3, resamples=20, seed=1)
        # the markdown prints the default as 30, not 30.0
        md = expectation.run_expectation(self.pos, resamples=20, seed=1)["markdown"]
        self.assertIn("- forward_days: 30\n", md)
        self.assertNotIn("30.0", md.split("## Inputs")[1])

    def test_negative_slippage_is_a_price_improvement_that_adds_back(self):
        # SHOULD 4: reconcile passes the measured median slippage, which can be below zero
        # (limit-order exits); this used to raise and kill the --full-backtest run
        res = expectation.run_expectation(self.pos, slippage_ticks=-0.5, tick=0.5, resamples=50, seed=1,
                                          title="Re-estimate with the measured costs")
        rep = res["report"]
        ev = self.finding(rep, "EXP_HAIRCUT")["evidence"]
        self.assertAlmostEqual(ev["slippage_subtracted_total"], -2 * 0.5 * 0.5 * 0.05 * 300, places=9)
        self.assertTrue(ev["adds_back"])
        self.assertAlmostEqual(rep["trades"]["haircut"]["expectancy"], rep["trades"]["raw"]["expectancy"] + 0.025, places=9)
        self.assertEqual(rep["band"]["series"], "after cost adjustment")
        d = self.finding(rep, "EXP_HAIRCUT")
        self.assertIn("adds back", d["detail"])
        self.assertIn("price improvement", d["detail"])
        self.assertIn("adds back", d["title"])
        self.assertIn("added back", self.finding(rep, "EXP_INPUTS")["detail"])
        self.assertIn("after cost adjustment", rep["verdict_line"])
        self.assertTrue(res["markdown"].startswith("**"))
        # the CLI accepts it too
        code, out, err = self.run_main(["--backtest", self.pos_csv, "--slippage-ticks", "-0.5", "--tick", "0.5",
                                        "--resamples", "20", "--quiet"])
        self.assertIn(code, (0, 1, 2), err)
        self.assertEqual(err, "")
        # a backtest that charged more commission than you pay is the same case
        rep3 = expectation.run_expectation(self.pos, fee_pct=0.0, backtest_fee_pct=0.06, resamples=20, seed=1)["report"]
        self.assertEqual(rep3["band"]["series"], "after cost adjustment")
        self.assertTrue(self.finding(rep3, "EXP_HAIRCUT")["evidence"]["adds_back"])

    def test_backtest_fee_without_fee_is_stated_not_ignored(self):
        # SHOULD 5: --backtest-fee-pct alone has nothing to subtract from; the report says so
        plain = expectation.run_expectation(self.pos, resamples=50, seed=1)["report"]
        rep = expectation.run_expectation(self.pos, backtest_fee_pct=0.05, resamples=50, seed=1)["report"]
        self.assertIsNone(self.finding(rep, "EXP_HAIRCUT"))
        self.assertEqual(rep["band"], plain["band"])
        self.assertIn("--backtest-fee-pct 0.05 was given without --fee-pct", self.finding(rep, "EXP_INPUTS")["detail"])
        self.assertIn("nothing to subtract", self.finding(rep, "EXP_INPUTS")["detail"])
        self.assertTrue(any(x.startswith("Fees: --backtest-fee-pct 0.05 was given without --fee-pct") for x in rep["not_checked"]))
        self.assertNotIn("No cost haircut asked for", self.finding(rep, "EXP_INPUTS")["detail"])

    def test_tick_estimated_from_few_prices_is_flagged(self):
        # SHOULD 6: with fewer than 20 prices lookahead_check.estimate_tick falls back to the
        # decimal place, so half-tick prices (88637.5) give 0.1 and the slippage haircut is 5x too small
        trades = make_trades([5.0, -3.0, 4.0, -2.0, 6.0, -1.0, 3.0, 2.0], gap_minutes=60)
        for k, tr in enumerate(trades):
            tr["ep"] = 88600.0 + 0.5 * (k * 7 % 11)
            tr["xp"] = 88620.0 + 0.5 * (k * 5 % 13)
        p = write_trades_csv(self.path("eight.csv"), trades)
        with open(p, encoding="utf-8") as f:
            self.assertIn("88603.5", f.read())
        rep = expectation.run_expectation(load(p), slippage_ticks=2, resamples=20, seed=1)["report"]
        self.assertEqual(rep["inputs"]["tick"], 0.1)
        self.assertIn("only 16 prices (fewer than 20", rep["inputs"]["tick_source"])
        self.assertEqual(rep["haircut"]["prices_for_tick_estimate"], 16)
        self.assertTrue(any(x.startswith("Tick size: estimated from only 16 prices") for x in rep["not_checked"]))
        self.assertTrue(any("the estimate here was 0.1" in x for x in rep["not_checked"]))
        # with --tick given there is no such line
        rep2 = expectation.run_expectation(load(p), slippage_ticks=2, tick=0.5, resamples=20, seed=1)["report"]
        self.assertEqual(rep2["inputs"]["tick_source"], "given with --tick")
        self.assertFalse(any(x.startswith("Tick size") for x in rep2["not_checked"]))

    def test_haircut_finding_reports_both_series_in_words(self):
        # SHOULD 7: spec 4.1 wants both series reported; the haircut series' stats were JSON-only
        res = expectation.run_expectation(self.pos, slippage_ticks=2, tick=0.5, fee_pct=0.06, resamples=50, seed=1)
        rep = res["report"]
        d = self.finding(rep, "EXP_HAIRCUT")
        hc, raw = rep["trades"]["haircut"], rep["trades"]["raw"]
        self.assertIn("After the haircut: win rate %s (raw %s)" % (expectation.fpct(hc["win_rate"]),
                                                                   expectation.fpct(raw["win_rate"])), d["detail"])
        self.assertIn("profit factor %s (raw %s)" % (expectation.fnum(hc["profit_factor"]),
                                                     expectation.fnum(raw["profit_factor"])), d["detail"])
        self.assertIn("max drawdown %s (raw %s)" % (expectation.fnum(hc["max_drawdown"]),
                                                    expectation.fnum(raw["max_drawdown"])), d["detail"])
        self.assertIn("longest losing streak %d (raw %d)" % (hc["longest_losing_streak"], raw["longest_losing_streak"]), d["detail"])
        self.assertIn("p-value of 'mean > 0' %s (raw %s)" % (expectation.fnum(hc["p_value_mean_gt_0"], 4),
                                                             expectation.fnum(raw["p_value_mean_gt_0"], 4)), d["detail"])
        self.assertIn("After the haircut: win rate", res["markdown"])
        self.assertEqual(d["evidence"]["stats_after_haircut"]["n"], 300)

    def test_stdout_that_cannot_encode_utf8_does_not_crash(self):
        # SHOULD 14: a Windows console / redirect under an OEM code page cannot encode the em dash
        buf = io.BytesIO()
        wrapper = io.TextIOWrapper(buf, encoding="cp437", newline="")
        err = io.StringIO()
        with contextlib.redirect_stdout(wrapper), contextlib.redirect_stderr(err):
            code = expectation.main(["--backtest", self.pos_csv, "--resamples", "20"])
        wrapper.flush()
        text = buf.getvalue().decode("cp437")
        self.assertIn(code, (0, 1, 2), err.getvalue())
        self.assertTrue(text.startswith("# Forward-test expectation ? "), text[:60])
        self.assertIn("## Tripwire", text)
        with self.assertRaises(UnicodeEncodeError):
            "—".encode("cp437")

    def test_risk_unit_pct(self):
        rep = expectation.run_expectation(self.pos, resamples=50, seed=1, risk_unit="pct")["report"]
        self.assertEqual(rep["inputs"]["unit"], "%")
        rows, _ = expectation.extract_rows(self.pos)
        want = sum(r["profit"] / (r["qty"] * r["entry_price"]) * 100.0 for r in rows) / len(rows)
        self.assertAlmostEqual(rep["trades"]["raw"]["expectancy"], want, places=9)

    def test_honesty_lines_and_embedded_title_mode(self):
        res = expectation.run_expectation(self.pos, resamples=50, seed=1)
        md = res["markdown"]
        self.assertIn("same distribution as the backtest's trades", md)
        self.assertIn("backtest is honest (run lookahead_check first)", md)
        self.assertIn("floor of the uncertainty, not the ceiling", md)
        self.assertIn("1 in 20 false alarms", md)
        self.assertTrue(md.startswith("# Forward-test expectation — %s" % res["report"]["verdict_line"]))
        emb = expectation.run_expectation(self.pos, resamples=50, seed=1, title="Re-estimate with the measured costs")
        md2 = emb["markdown"]
        self.assertTrue(md2.startswith("**" + emb["report"]["verdict_line"] + "**"), md2[:120])
        self.assertNotIn("\n# ", "\n" + md2)
        self.assertIn("### Tripwire", md2)
        self.assertEqual(emb["report"]["inputs"]["title"], "Re-estimate with the measured costs")
        self.assertEqual(emb["verdict"], res["verdict"])

    def test_semicolon_decimal_comma_export(self):
        p = self.path("semi.csv")
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(NEW_TRADES_HEADER)
            for k, tr in enumerate(self.pos_trades[:40], 1):
                for typ, t, pr in (("Entry " + tr["side"], tr["et"], tr["ep"]), ("Exit " + tr["side"], tr["xt"], tr["xp"])):
                    w.writerow([k, typ, t.strftime("%Y-%m-%d %H:%M"), "Long", ("%.1f" % pr).replace(".", ","),
                                "0,05", "0", ("%.2f" % tr["profit"]).replace(".", ","), "0", "0", "0", "0", "0", "0", "0"])
        rep = expectation.run_expectation(load(p), resamples=50, seed=1)["report"]
        self.assertEqual(rep["inputs"]["trades_used"], 40)
        want = sum(round(t["profit"], 2) for t in self.pos_trades[:40])
        self.assertAlmostEqual(rep["trades"]["raw"]["total"], want, places=6)


# --------------------------------------------------------------------------
# webhook logger
# --------------------------------------------------------------------------
class TestWebhook(Base):
    TOKEN = "t0k3n_ABCDEFGHIJKLMNOPQRSTUVWX"

    def start(self, name, max_body=256, tv_only=False, verbose=False, timeout=webhook_log.DEFAULT_TIMEOUT):
        out = self.path(name)
        srv = webhook_log.make_server("127.0.0.1", 0, self.TOKEN, out, max_body=max_body, tv_only=tv_only,
                                      verbose=verbose, timeout=timeout)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv, srv.server_address[1], out

    @staticmethod
    def post(port, path, body, method="POST", headers=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(method, path, body=body, headers=headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data

    @staticmethod
    def lines(out):
        """One record per "\\n"-terminated line; str.splitlines() would also
        break on U+2028 and friends, which the file must never contain raw."""
        if not os.path.exists(out):
            return []
        with open(out, encoding="utf-8") as f:
            return [json.loads(x) for x in f.read().split("\n") if x]

    def test_good_token_json_and_text_bad_token_oversize(self):
        srv, port, out = self.start("a.jsonl")
        alert = {"ticker": "BTCUSDT.P", "action": "buy", "contracts": "0.05", "price": "89423.5",
                 "bar_time": "2026-12-16T23:40:00Z", "fired": "2026-12-16T23:50:03Z"}
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, json.dumps(alert).encode()), (200, b"ok"))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"Long entry at 89423.5"), (200, b"ok"))
            self.assertEqual(self.post(port, "/tv/wrong" + self.TOKEN[5:], b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN[:-1], b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"x" * 257), (413, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"x" * 256), (200, b"ok"))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, None, method="GET"), (404, b""))
            self.assertEqual(self.post(port, "/", b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN + "?x=1", b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/?token=" + self.TOKEN, b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/../tv/" + self.TOKEN, b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN + "/", b"{}"), (404, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"[1, 2]"), (200, b"ok"))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"\xff\xfe\x00abc"), (200, b"ok"))
        recs = self.lines(out)
        self.assertEqual(len(recs), 5)
        for r in recs:
            self.assertEqual(r["remote"], "127.0.0.1")
            self.assertRegex(r["received"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
            self.assertEqual(sorted(r.keys()), sorted(["received", "remote", "body" if "body" in r else "raw"]))
        self.assertEqual(recs[0]["body"], alert)
        self.assertEqual(recs[1]["raw"], "Long entry at 89423.5")
        self.assertEqual(recs[2]["raw"], "x" * 256)
        self.assertEqual(recs[3]["raw"], "[1, 2]")       # only a JSON object counts as a parsed body
        self.assertIn("abc", recs[4]["raw"])
        with open(out, encoding="utf-8") as f:
            raw_lines = f.read().split("\n")
        self.assertEqual(len([x for x in raw_lines if x]), 5)   # exactly one line per accepted request
        self.assertEqual(raw_lines[-1], "")

    def test_no_content_length_and_bad_length(self):
        srv, port, out = self.start("b.jsonl")
        s = socket.create_connection(("127.0.0.1", port), timeout=10)
        s.sendall(("POST /tv/%s HTTP/1.0\r\nHost: x\r\n\r\n" % self.TOKEN).encode())
        first = s.recv(1000).split(b"\r\n")[0]
        s.close()
        self.assertIn(b" 411 ", first)
        s = socket.create_connection(("127.0.0.1", port), timeout=10)
        s.sendall(("POST /tv/%s HTTP/1.0\r\nHost: x\r\nContent-Length: abc\r\n\r\n" % self.TOKEN).encode())
        first = s.recv(1000).split(b"\r\n")[0]
        s.close()
        self.assertIn(b" 400 ", first)
        s = socket.create_connection(("127.0.0.1", port), timeout=10)
        s.sendall(("POST /tv/%s HTTP/1.0\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n" % self.TOKEN).encode())
        first = s.recv(1000).split(b"\r\n")[0]
        s.close()
        self.assertIn(b" 411 ", first)
        self.assertEqual(self.lines(out), [])

    def test_concurrent_posts_one_line_each(self):
        srv, port, out = self.start("c.jsonl", max_body=4096)
        results = []
        lock = threading.Lock()

        def worker(i):
            st, data = self.post(port, "/tv/" + self.TOKEN, json.dumps({"i": i, "pad": "z" * 500}).encode())
            with lock:
                results.append((st, data))
        ths = [threading.Thread(target=worker, args=(i,)) for i in range(25)]
        for t in ths:
            t.start()
        for t in ths:
            t.join(30)
        self.assertEqual(results, [(200, b"ok")] * 25)
        recs = self.lines(out)
        self.assertEqual(sorted(r["body"]["i"] for r in recs), list(range(25)))

    def test_allow_tradingview_only_drops_localhost(self):
        srv, port, out = self.start("d.jsonl", tv_only=True)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b'{"a": 1}'), (404, b""))
        self.assertEqual(self.lines(out), [])
        self.assertIn("not a TradingView address", err.getvalue())
        self.assertEqual(webhook_log.TRADINGVIEW_IPS,
                         frozenset(["52.89.214.238", "34.212.75.30", "54.218.53.128", "52.32.178.7"]))

    def test_stalled_body_gets_408_and_frees_the_connection(self):
        # SHOULD 8: "Content-Length: 100" plus 5 bytes and silence held rfile.read() and its
        # thread for as long as the socket stayed open; the handler now has a socket timeout
        srv, port, out = self.start("stall.jsonl", timeout=1.0)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            s = socket.create_connection(("127.0.0.1", port), timeout=10)
            s.sendall(("POST /tv/%s HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\nhello" % self.TOKEN).encode())
            data = b""
            while b"\r\n" not in data:
                chunk = s.recv(1000)
                if not chunk:
                    break
                data += chunk
            first = data.split(b"\r\n")[0]
            # the server closes the connection after the 408
            s.settimeout(5)
            rest = b""
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    break
                rest += chunk
            s.close()
        self.assertIn(b" 408 ", first)
        self.assertEqual(self.lines(out), [])
        self.assertIn("timed out", err.getvalue())
        # a normal request on the same server still works
        self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b'{"ok": 1}'), (200, b"ok"))
        self.assertEqual(len(self.lines(out)), 1)

    def test_unicode_line_separators_stay_on_one_ascii_line(self):
        # SHOULD 9: U+2028 written raw made str.splitlines() (used by the reconciler) see two
        # unparsable fragments; json.dumps now escapes everything non-ASCII
        srv, port, out = self.start("u2028.jsonl", max_body=4096)
        comment = "a\u2028b\u2029c\u0085d\x1ce\x0bf\x0cg\u00e9"
        alert = {"comment": comment, "action": "buy"}
        self.assertEqual(self.post(port, "/tv/" + self.TOKEN, json.dumps(alert, ensure_ascii=False).encode("utf-8")), (200, b"ok"))
        self.assertEqual(self.post(port, "/tv/" + self.TOKEN, comment.encode("utf-8")), (200, b"ok"))
        with open(out, "rb") as f:
            raw = f.read()
        raw.decode("ascii")                                   # pure ASCII
        text = raw.decode("utf-8")
        self.assertEqual(len(text.split("\n")), 3)            # two lines plus the final newline
        self.assertEqual(len(text.splitlines()), 2)           # and splitlines() agrees
        recs = [json.loads(x) for x in text.splitlines()]
        self.assertEqual(recs[0]["body"], alert)              # the text round-trips unchanged
        self.assertEqual(recs[1]["raw"], comment)
        self.assertEqual(self.lines(out), recs)

    def test_verbose_request_log_never_shows_the_token(self):
        # SHOULD 10 (security): the default request log printed the full request line, token included
        srv, port, out = self.start("log.jsonl", verbose=True)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b'{"a": 1}'), (200, b"ok"))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN + "x", b'{"a": 1}'), (404, b""))
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, None, method="GET"), (404, b""))
        log = err.getvalue()
        self.assertIn('"POST /tv/<token> HTTP/1.1" 200', log)
        self.assertIn('"GET /tv/<token> HTTP/1.1" 404', log)
        self.assertNotIn(self.TOKEN, log)
        self.assertEqual(len(self.lines(out)), 1)

    def test_bom_before_the_json_is_dropped(self):
        # SHOULD 11: a UTF-8 BOM made json.loads fail and the alert was stored as raw (which reconcile skips)
        srv, port, out = self.start("bom.jsonl")
        alert = {"ticker": "BTCUSDT.P", "action": "sell"}
        self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"\xef\xbb\xbf" + json.dumps(alert).encode()), (200, b"ok"))
        recs = self.lines(out)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["body"], alert)
        self.assertNotIn("raw", recs[0])

    def test_deeply_nested_body_is_stored_raw_not_500(self):
        # SHOULD 12: 60 KB of "[" raised RecursionError (not a ValueError): 500 and nothing written
        srv, port, out = self.start("deep.jsonl", max_body=65536)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.post(port, "/tv/" + self.TOKEN, b"[" * 60000), (200, b"ok"))
        recs = self.lines(out)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["raw"], "[" * 60000)
        self.assertNotIn("error handling", err.getvalue())

    def test_cli_rejects_bad_token_and_unwritable_out(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(webhook_log.main(["--token", "a/b", "--out", self.path("x.jsonl")]), 3)
            self.assertEqual(webhook_log.main(["--token", "abc?def", "--out", self.path("x.jsonl")]), 3)
            self.assertEqual(webhook_log.main(["--token", self.TOKEN, "--out", os.path.join(self.tmp, "no_dir", "x.jsonl")]), 3)
            try:
                webhook_log.main(["--out", self.path("x.jsonl")])      # --token missing
                code = 0
            except SystemExit as e:
                code = e.code
            self.assertEqual(code, 3)
        self.assertEqual(err.getvalue().count("Input error:"), 4)


class TestAlertTemplate(unittest.TestCase):
    EXPECTED = ('{"ticker":"{{ticker}}","exchange":"{{exchange}}","interval":"{{interval}}",'
                '"action":"{{strategy.order.action}}","contracts":"{{strategy.order.contracts}}",'
                '"price":"{{strategy.order.price}}","id":"{{strategy.order.id}}","comment":"{{strategy.order.comment}}",'
                '"position":"{{strategy.market_position}}","position_size":"{{strategy.market_position_size}}",'
                '"prev_position":"{{strategy.prev_market_position}}","prev_position_size":"{{strategy.prev_market_position_size}}",'
                '"bar_time":"{{time}}","fired":"{{timenow}}","close":"{{close}}"}')

    def test_alert_message_is_one_exact_line_of_json(self):
        p = os.path.join(FWD, "alert_message.json")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.rstrip("\n"), self.EXPECTED)
        self.assertEqual(len(text.rstrip("\n").splitlines()), 1)
        d = json.loads(text)
        self.assertEqual(list(d.keys()), ["ticker", "exchange", "interval", "action", "contracts", "price", "id",
                                          "comment", "position", "position_size", "prev_position",
                                          "prev_position_size", "bar_time", "fired", "close"])
        for v in d.values():
            self.assertRegex(v, r"^\{\{[a-z_.]+\}\}$")


if __name__ == "__main__":
    unittest.main()
