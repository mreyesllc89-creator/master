"""What it costs when every stop is filled 0.01% of the price worse: Bitcoin 2020 to 2026, every signal once, stop as in the tests and a target of 2R. usage: slip.py"""
import json, numpy as np
import core as K
from sig import m1
mk = K.Mk(m1("BTCUSDT"), *K.COST["BTCUSDT"]); out = {}; S = N = 0
for tf in ("M5", "M10", "M15", "M30", "H1"):
    z = np.load(f"{K.HERE}/res/sig_BTCUSDT_{tf}.npz"); e = np.searchsorted(mk.ms, z["te"]); t = K.sim(e, z["side"], z["sl"], z["sl"], mk.o, mk.h, mk.l, mk.c, mk.day, mk.bps * K.BPS / 2, mk.rate, 1, 2.0, 0.0, 0.0, 0.0, 0.5, 0, 0.0, np.zeros(len(e), np.int64))
    x = mk.o[t[:, 1].astype(int)] * K.BPS / t[:, 4] * (t[:, 3] <= -1 + 1e-9); out[tf] = float(x.mean()); S += x.sum(); N += len(x)                # only trades that ended at their stop
out["M5 to H1"] = float(S / N); json.dump(out, open(f"{K.HERE}/res/slip.json", "w"), indent=1); print({k: round(v, 4) for k, v in out.items()})
