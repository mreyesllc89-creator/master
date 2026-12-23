"""P: H1 without a target, the stop trailing 1R behind from +1R, against the settings' own exits on H1; H2 and H4 for information. Also both periods of Bitcoin and of gold together,
and what the single settings did: trades a year, share above zero, R a year of the middle setting (settings.json)."""
import json, os, numpy as np
import core as K
from sum_n import get, level, gain, f, T7, V
CFD = ("XAGUSD", "WTICOUSD", "EURUSD", "GBPUSD", "USDJPY", "NAS100USD", "SPX500USD", "DE30EUR"); COINS = ("BNBUSDT", "XRPUSDT", "SOLUSDT")
G = [("P1", "Bitcoin 2020 to 2026", ("BTCUSDT",), "used"), ("P1", "Ethereum 2020 to 2026", ("ETHUSDT",), "used"), ("P1", "Gold 2019 to 2026", ("XAUUSD",), "used"), ("P2", "BNB, XRP and SOL 2020 to 2026", COINS, "used"), *[("P2", s, (s,), "used") for s in COINS],
     ("P3", "Eight other markets 2010 to 2026", CFD, "used"), *[("P3", s, (s,), "used") for s in CFD], ("lead", "Bitcoin 2017 to 2019", ("BTCUSDT",), "new"), ("lead", "Ethereum 2017 to 2019", ("ETHUSDT",), "new"), ("lead", "Gold 2006 to 2018", ("XAUUSD",), "new")]


def both(sym, tfs, v):
    a, m0 = get((sym,), "new", tfs, v); b, m1 = get((sym,), "used", tfs, v); X = np.zeros((m1 + len(b) - m0, 5)); X[:len(a)] += a; X[m1 - m0:] += b; return X, m0


if __name__ == "__main__":
    res = []
    for part, name, syms, per in G + [("all years", "Bitcoin 2017 to 2026", ("BTCUSDT",), "both"), ("all years", "Gold 2006 to 2026", ("XAUUSD",), "both")]:
        x = dict(part=part, name=name, charts={})
        for t in ("H1", "H2", "H4"):
            if not all(os.path.exists(f"{K.HERE}/res/n_{s}_{'used' if per == 'both' else per}_{t}.npz") for s in syms): continue
            (A, m0), (B, _) = (both(syms[0], (t,), (v,)) if per == "both" else get(syms, per, (t,), (v,)) for v in ("trailing exit", "as it is")); g, y, n = gain(A, B, m0); a, b = level(A), level(B)
            x["charts"][t] = dict(own=b, own_pf=float(B[:, 2].sum() / B[:, 3].sum()), trailing=a, trailing_pf=float(A[:, 2].sum() / A[:, 3].sum()), gain=g, years_better=y, years=n, trades=int(A[:, 0].sum()))
        res.append(x)
        if "H1" in x["charts"]: h = x["charts"]["H1"]; print(f"{part:9s} {name:34s} H1 own {f(h['own'])} PF {h['own_pf']:.2f} | trailing {f(h['trailing'])} PF {h['trailing_pf']:.2f} | gain {f(h['gain'])} better {h['years_better']}/{h['years']} || " + ", ".join(f"{t} {x['charts'][t]['own'][0]:+.3f} -> {x['charts'][t]['trailing'][0]:+.3f}" for t in ("H2", "H4") if t in x["charts"]))
    json.dump(res, open(f"{K.HERE}/res/p.json", "w"), indent=1)
    out = []; SPAN = {("coins", "new"): ("2017-08-17", "2020-01-01"), ("coins", "used"): ("2020-01-01", "2026-12-16"), ("gold", "new"): ("2006-03-20", "2019-01-01"), ("gold", "used"): ("2019-01-01", "2026-12-12")}
    for per in ("used", "new"):
        for s in ("BTCUSDT", "ETHUSDT", "XAUUSD"):
            a, b = SPAN[("gold" if s == "XAUUSD" else "coins", per)]; yrs = float((np.datetime64(b) - np.datetime64(a)) / np.timedelta64(1, "D")) / 365.25
            for t in T7:
                for v in ("as it is", "trailing exit"):
                    q = np.load(f"{K.HERE}/res/n_{s}_{per}_{t}.npz")["P"][V[v]]; q = q[q[:, 0] >= 20]; out.append(dict(market=s, years=[a, b], chart=t, exit=v, settings=len(q), trades_a_year=float(q[:, 0].mean() / yrs), above_zero=float((q[:, 1] > 0).mean()), middle_R_a_year=float(np.median(q[:, 1]) / yrs)))
                    if t in ("M5", "H1"): print(f"{s} {a[:4]} {t} {v:14s} {len(q)} settings with 20 trades or more, {out[-1]['trades_a_year']:.0f} trades a year each, {100 * out[-1]['above_zero']:.0f}% above zero, middle setting {out[-1]['middle_R_a_year']:+.1f}R a year")
    json.dump(out, open(f"{K.HERE}/res/settings.json", "w"), indent=1)
