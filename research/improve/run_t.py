"""T: the trailing exit of N4 inside the minute. Bitcoin signals of four months, each once, on one-second and on one-minute prices. usage: run_t.py <workers>"""
import sys, json, zipfile, numpy as np, pandas as pd, multiprocessing as mp
import core as K
from run_ab import load
EX = {"standard exit": (2.0, 0.0, 0.5), "no target, trailing from 1R at 1R": (99.0, 1.0, 1.0)}


def month(y):
    with zipfile.ZipFile(f"{K.HERE}/sec/BTCUSDT-1s-{y}-03.zip") as z: d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), dtype=float)
    t = d[0].astype("int64"); d = pd.DataFrame(dict(open=d[1].values, high=d[2].values, low=d[3].values, close=d[4].values, v=d[5].values), index=pd.to_datetime(np.where(t > 1e14, t // 1000, t), unit="ms")); d = d[d.v > 0]; d.index = K.server(d.index); s = d[~d.index.duplicated()].sort_index()
    m = load("BTCUSDT", "M1"); m = m[(m.index >= s.index[0].ceil("min")) & (m.index <= s.index[-1].floor("min"))]; bps, rate = K.COST["BTCUSDT"]; out = []
    for tf in ("M5", "M10", "M15", "M30", "H1"):
        z = np.load(f"{K.HERE}/res/sig_BTCUSDT_{tf}.npz"); ms = m.index.values.astype("datetime64[ms]").astype(np.int64); k = (z["te"] >= ms[0]) & (z["te"] < ms[-1]); R = {}
        for res, b in (("minutes", m), ("seconds", s)):
            t = b.index.values.astype("datetime64[ms]").astype(np.int64); e = np.searchsorted(t, z["te"][k]); a = [b[c].values.astype(float) for c in ("open", "high", "low", "close")]
            for nm, (rr, ts, td) in EX.items():
                x = K.sim(e, z["side"][k], z["sl"][k], z["sl"][k], *a, t // 86400000, bps * K.BPS / 2, rate, 1, rr, 0.0, 0.0, ts, td, 0, 0.0, np.zeros(len(e), np.int64)); r = np.full(len(e), np.nan); r[x[:, 0].astype(int)] = x[:, 3]; R[(res, nm)] = r
        d = pd.DataFrame(R); d.columns = ["|".join(c) for c in d.columns]; out.append(d.dropna().assign(tf=tf, year=y))
    return pd.concat(out)


if __name__ == "__main__":
    with mp.get_context("spawn").Pool(int(sys.argv[1])) as p: d = pd.concat(p.map(month, (2023, 2024, 2025, 2026), chunksize=1))
    a, b = list(EX); res = []
    for nm, g in [("all", d)] + [(t, d[d.tf == t]) for t in ("M5", "M10", "M15", "M30", "H1")]:
        x = {r: float((g[f"{r}|{b}"] - g[f"{r}|{a}"]).mean()) for r in ("minutes", "seconds")}; res.append(dict(chart=nm, signals=len(g), **{f"{r} {n}": float(g[f"{r}|{n}"].mean()) for r in ("minutes", "seconds") for n in EX}, gain_minutes=x["minutes"], gain_seconds=x["seconds"]))
        print(f"{nm:4s} {len(g):5d} signals: gain of the trailing exit on minutes {x['minutes']:+.3f}R, on seconds {x['seconds']:+.3f}R; the exit itself {g['minutes|' + b].mean():+.3f} on minutes, {g['seconds|' + b].mean():+.3f} on seconds; standard exit {g['minutes|' + a].mean():+.3f} and {g['seconds|' + a].mean():+.3f}")
    json.dump(res, open(f"{K.HERE}/res/t.json", "w"), indent=1)
