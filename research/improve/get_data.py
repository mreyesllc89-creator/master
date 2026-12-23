"""Downloads the public prices these tests use into $LOMA_IMPROVE and builds the one-minute tables. usage: get_data.py [first month, e.g. 2026-11, for a small trial]
OANDA CFDs, hourly from 2010, gold one-minute from 2006 and eight other markets from 2010 (public Hugging Face sets bunqi/OANDA_*); Binance spot, hourly and Bitcoin and Ethereum one-minute from August 2017,
three other coins one-minute from 2020, Bitcoin one-second for four months."""
import json, os, subprocess, sys, urllib.request
import core as K
FIRST = sys.argv[1] if len(sys.argv) > 1 else "0000-00"; H = K.HERE
SETS = {"XAUUSD": "OANDA_XAUUSD_Gold", "XAGUSD": "OANDA_XAGUSD_Silver", "WTICOUSD": "OANDA_WTICOUSD_West-Texas-Oil", "BCOUSD": "OANDA_BCOUSD_Brent-Crude-Oil", "SPX500USD": "OANDA_SPX500USD_US-SPX-500",
        "NAS100USD": "OANDA_NAS100USD_US-Nas-100", "US30USD": "OANDA_US30USD_US-Wall-St-30", "DE30EUR": "OANDA_DE30EUR_Germany-30", "UK100GBP": "OANDA_UK100GBP_UK-100", "JP225USD": "OANDA_JP225USD_Japan-225",
        **{s: f"OANDA_{s}_{s}" for s in ("EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "EURJPY", "GBPJPY")}}


def oanda(sym, tf, first):
    d = json.load(urllib.request.urlopen(f"https://huggingface.co/api/datasets/bunqi/{SETS[sym]}/tree/main/{tf}?limit=1000", timeout=30)); out = []
    for p in (x["path"] for x in d if x["path"].endswith(".parquet")):
        m = p.split("_to_")[0][-10:-3]
        if m >= max(first, FIRST): out.append((f"https://huggingface.co/datasets/bunqi/{SETS[sym]}/resolve/main/{p}", f"{H}/{'oanda' if tf == '60' else 'oanda_m1' if sym != 'XAUUSD' else 'oanda_old' if m < '2019' else 'oanda'}/{sym}_{tf}_{m}.parquet"))
    return out


def binance(sym, tf, first):
    M = [f"{y}-{m:02d}" for y in range(2017, 2027) for m in range(1, 13)]; u = "https://data.binance.vision/data/spot"
    return [(f"{u}/monthly/klines/{sym}/{tf}/{sym}-{tf}-{m}.zip", f"{H}/{'bin_old' if tf == '1m' and m < '2020' else 'bin'}/{sym}-{tf}-{m}.zip") for m in M if max(first, FIRST) <= m <= "2026-11"] + [(f"{u}/daily/klines/{sym}/{tf}/{sym}-{tf}-2026-12-{d:02d}.zip", f"{H}/bin/{sym}-{tf}-2026-12-{d:02d}.zip") for d in range(1, 16)]


CFD8 = ("XAGUSD", "WTICOUSD", "EURUSD", "GBPUSD", "USDJPY", "NAS100USD", "SPX500USD", "DE30EUR"); COINS = ("BNBUSDT", "XRPUSDT", "SOLUSDT")
want = [w for s in SETS for w in oanda(s, "60", "2010-01")] + oanda("XAUUSD", "1", "2006-01") + [w for s in CFD8 for w in oanda(s, "1", "2010-01")]
want += [w for s in K.COST if s.endswith("USDT") for w in binance(s, "1h", "2017-08")] + [w for s in ("BTCUSDT", "ETHUSDT") for w in binance(s, "1m", "2017-08")] + [w for s in COINS for w in binance(s, "1m", "2020-01")]
want += [(f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1s/BTCUSDT-1s-{y}-03.zip", f"{H}/sec/BTCUSDT-1s-{y}-03.zip") for y in (2023, 2024, 2025, 2026) if f"{y}-03" >= FIRST]
for f in ("oanda", "oanda_old", "oanda_m1", "bin", "bin_old", "sec", "res"): os.makedirs(f"{H}/{f}", exist_ok=True)
for _ in range(6):                                                     # a coin's months before its first trading day do not exist: they stay missing
    todo = [w for w in want if not (os.path.exists(w[1]) and os.path.getsize(w[1]) > 100)]; print(f"{len(todo)} of {len(want)} files left", flush=True)
    if not todo: break
    open(f"{H}/_curl", "w").write("".join(f'url = "{u}"\noutput = "{o}"\n' for u, o in todo)); subprocess.run(["curl", "-sSL", "-f", "--parallel", "--parallel-max", "16", "--max-time", "90", "-K", f"{H}/_curl"], capture_output=True)
K.btc_m1().to_pickle(f"{H}/btc_m1.pkl"); K.oanda("XAUUSD", "1").to_pickle(f"{H}/xau_m1.pkl")
for s in ("ETHUSDT",) + COINS: K.coin(s, "1m", f"{H}/bin").to_pickle(f"{H}/{s}_m1.pkl")
if FIRST < "2020":                                                     # the years no test had used; run_n.py builds the tables of gold 2006 to 2018 and of the eight other markets itself
    for s in ("BTCUSDT", "ETHUSDT"): K.coin(s, "1m", f"{H}/bin_old").to_pickle(f"{H}/{s}_2017_m1.pkl")
