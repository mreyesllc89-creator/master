"""N6: the learning filter in years that no test has used. usage: run_n6.py facts <BTCUSDT|ETHUSDT|XAUUSD> | run_n6.py test [seed]"""
import sys, json, numpy as np, pandas as pd
import core as K, run_g as G, sig as SG, filt as F, run_n as NN
from run_ce import boot, month
from run_m import single
f = lambda x: f"{x[0]:+.3f} [{x[1]:+.3f} {x[2]:+.3f}]"; OUT = ("EURUSD_", "NAS100_", "SILVER_", "BTC_", "GOLD_")


def facts(sym):
    mk = K.Mk(NN.minutes(sym, "new"), *K.COST[sym]); out = {} if sym == "XAUUSD" else dict(EURUSD=K.oanda("EURUSD"), NAS100=K.oanda("NAS100USD"), GOLD=K.oanda("XAUUSD")); L = []
    for tf in G.TFS: SG.signals(mk, f"NEW{sym}", tf); L.append(G.facts(f"NEW{sym}", tf, mk, out))
    d = pd.concat(L).reset_index(drop=True).assign(sym=sym); d["year"] = 1970 + month(d.te.values) // 12; d.to_pickle(f"{K.HERE}/res/facts_NEW{sym}.pkl"); print(sym, len(d), "signals", d.year.min(), d.year.max(), f"before {d.before.mean():+.3f} after {d.after.mean():+.3f}")


def diff(a, b, reps=4000):
    """Mean of a minus mean of b, the same months drawn for both."""
    ma, mb = month(a.te.values), month(b.te.values); M = np.unique(np.r_[ma, mb]); ia, ib = np.searchsorted(M, ma), np.searchsorted(M, mb); n = len(M); w = np.random.default_rng(5).integers(n, size=(reps, n)); c = lambda i, x=None: np.bincount(i, x, n)[w].sum(1)
    d = c(ia, a.after.values) / c(ia) - c(ib, b.after.values) / c(ib); return [float(a.after.mean() - b.after.mean()), *map(float, np.percentile(d, [2.5, 97.5]))]


def test(seed):
    res = []
    for name, train, tests, own in (("Bitcoin and Ethereum 2017 to 2019", "BTCUSDT", ("BTCUSDT", "ETHUSDT"), False), ("Gold 2006 to 2018", "XAUUSD", ("XAUUSD",), True)):
        t = F.get(train); u = pd.concat([pd.read_pickle(f"{K.HERE}/res/facts_NEW{s}.pkl") for s in tests]).reset_index(drop=True); u = u[u.year < 2020].reset_index(drop=True); X = [c for c in t.columns if c not in F.NOT + ("year", "sym") and not (own and c.startswith(OUT))]
        g = F.HGB(**{**F.BASE, "random_state": seed}).fit(t[X], t.after.values.clip(-3, 3)); u["keep"] = g.predict(u[X]) > np.quantile(g.predict(t[X]), .7); m = month(u.te.values); w = u.keep.values
        for nm, z in [(name, u)] + ([(s, u[u.sym == s]) for s in tests] if len(tests) > 1 else []):
            a, b = single(z[z.keep]), single(z); ya, yb = a.groupby("year").after.mean(), b.groupby("year").after.mean(); y = (ya - yb).dropna(); wz = z.keep.values; mz = month(z.te.values); pf = lambda r: float(r[r > 0].sum() / -r[r < 0].sum())
            x = dict(name=nm, seed=seed, facts=len(X), signals=len(z), kept=float(wz.mean()), none=boot(month(b.te.values), b.after.values), none_pf=pf(b.after), none_trades=len(b), filter=boot(month(a.te.values), a.after.values), filter_pf=pf(a.after), filter_trades=len(a), gain=diff(a, b), years_better=int((y > 0).sum()), years=len(y),
                     by_year={int(k): [round(float(yb[k]), 3), round(float(ya.get(k, np.nan)), 3)] for k in yb.index}, every_signal=dict(all=boot(mz, z.after.values), kept=boot(mz[wz], z.after.values[wz]), kept_minus_rest=boot(mz, z.after.values, wz), kept_minus_rest_before=boot(mz, z.before.values, wz)),
                     buys=[float((b.side > 0).mean()), float((a.side > 0).mean())]); res.append(x)
            print(f"{nm}: {len(z)} signals, kept {100 * wz.mean():.0f}% | one position at a time: without {f(x['none'])} PF {x['none_pf']:.2f}, with the filter {f(x['filter'])} PF {x['filter_pf']:.2f} ({len(a)} trades), gain {f(x['gain'])}, better in {x['years_better']}/{x['years']} years | every signal: kept {f(x['every_signal']['kept'])}, kept minus rest {f(x['every_signal']['kept_minus_rest'])} | buys {100 * x['buys'][0]:.0f}% -> {100 * x['buys'][1]:.0f}%\n   {x['by_year']}", flush=True)
    json.dump(res, open(f"{K.HERE}/res/n6{'' if seed == 1 else f'_seed{seed}'}.json", "w"), indent=1)


if __name__ == "__main__":
    facts(sys.argv[2]) if sys.argv[1] == "facts" else test(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
