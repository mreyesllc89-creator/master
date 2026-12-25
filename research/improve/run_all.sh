#!/bin/bash
# One full run of the improvement tests in a working folder of its own (REPEAT.md). The prices are linked from the folder they were downloaded to (get_data.py), nothing is written there.
# usage: LOMA_PRICES=<folder with the prices> LOMA_IMPROVE=<new, empty working folder> [LOMA_SEED=<seed of the random settings>] [PYTHON=python3] ./run_all.sh
# One run at a time: it uses up to four processes. About 15 minutes on four cores.
: "${LOMA_PRICES:?set LOMA_PRICES}" "${LOMA_IMPROVE:?set LOMA_IMPROVE}"; P=${PYTHON:-python3}; W=$LOMA_IMPROVE; L=$W/log
if [ -n "$(ls -A "$W/res" 2>/dev/null)" ]; then echo "$W/res is not empty: use a new folder"; exit 1; fi
mkdir -p "$W/res" "$L"; cd "$(dirname "$0")" || exit 1
for f in "$LOMA_PRICES"/*_m1.pkl; do ln -sfn "$f" "$W/$(basename "$f")"; done
for d in bin bin_old oanda oanda_m1 oanda_old sec; do ln -sfn "$LOMA_PRICES/$d" "$W/$d"; done
export PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=${NUMBA_CACHE_DIR:-$W/numba}
[ -n "$LOMA_SEED" ] || unset LOMA_SEED
date -u +%s > "$L/start"
r() { n=$1; shift; timeout 1800 "$@" > "$L/$n.log" 2>&1 || echo "$n" >> "$L/FAILED"; }
r draw $P -c 'import core as K, json, hashlib, os; s = K.settings(400); json.dump(dict(seed=os.environ.get("LOMA_SEED") or "loma-improve-2026-12-23", settings=len(s), fingerprint=hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()[:16]), open(K.HERE + "/res/draw.json", "w"))'
# C to F, the signals, G, I, K, M, J, gold from 2006, the look-ahead test
r run_ce $P run_ce.py BTCUSDT:M5,XAUUSD:M5,BTCUSDT:M10,XAUUSD:M10,BTCUSDT:M15,XAUUSD:M15,BTCUSDT:M30,XAUUSD:M30,BTCUSDT:H1,XAUUSD:H1 3
(r sig_ETHUSDT $P sig.py ETHUSDT; r sig_BTCUSDT $P sig.py BTCUSDT; r sig_XAUUSD $P sig.py XAUUSD) &
(r sig_BNBUSDT $P sig.py BNBUSDT; r sig_BTCUSDT_placebo $P sig.py BTCUSDT placebo) &
(r sig_XRPUSDT $P sig.py XRPUSDT; r sig_SOLUSDT $P sig.py SOLUSDT) &
wait
r run_g_BTCUSDT $P run_g.py BTCUSDT & r run_g_XAUUSD $P run_g.py XAUUSD & wait
r filt $P filt.py G1,G2,G3,G4,G5 4
r run_i $P run_i.py BTCUSDT,ETHUSDT,BNBUSDT,XRPUSDT,SOLUSDT,XAUUSD 3
(r run_k_BTCUSDT $P run_k.py BTCUSDT; r run_k_XRPUSDT $P run_k.py XRPUSDT; r run_k_BTCUSDT_seed2 $P run_k.py BTCUSDT 2) &
(r run_k_ETHUSDT $P run_k.py ETHUSDT; r run_k_SOLUSDT $P run_k.py SOLUSDT; r run_k_BTCUSDT_seed3 $P run_k.py BTCUSDT 3) &
(r run_k_BNBUSDT $P run_k.py BNBUSDT; r run_k_XAUUSD $P run_k.py XAUUSD; r run_k_BTCUSDT_seed4 $P run_k.py BTCUSDT 4) &
wait
r run_m_facts_M2 $P run_m.py facts M2; r run_m_facts_M1 $P run_m.py facts M1; r run_m_walk_M2 $P run_m.py walk M2; r run_m_walk_M1 $P run_m.py walk M1
r run_j $P run_j.py & r run_gold2006 $P run_gold2006.py & wait
r cut_1 $P cut.py BTCUSDT 3 1 & r cut_2 $P cut.py BTCUSDT 3 2 & r cut_3 $P cut.py XAUUSD 3 3 & wait
# N, N6, T, P
J=""; for t in M2 M3 M5 M10 M15 M30 H1 H2 H4; do for s in BTCUSDT ETHUSDT XAUUSD; do J="$J,$s:new:$t,$s:used:$t"; done; done
for t in H1 H2 H4; do for s in BNBUSDT XRPUSDT SOLUSDT XAGUSD WTICOUSD EURUSD GBPUSD USDJPY NAS100USD SPX500USD DE30EUR; do J="$J,$s:used:$t"; done; done
r run_n $P run_n.py jobs "${J#,}" 4
r run_n6_facts_XAUUSD $P run_n6.py facts XAUUSD & (r run_n6_facts_BTCUSDT $P run_n6.py facts BTCUSDT; r run_n6_facts_ETHUSDT $P run_n6.py facts ETHUSDT) & wait
r run_n6 $P run_n6.py test & r run_t $P run_t.py 1 & wait
r sum_n $P sum_n.py & r sum_p $P sum_p.py & wait
# A, B, H, L and the descriptions
J=$($P -c 'import core as K; print(",".join([f"{s}:M1:{t}" for t in ("M5", "M10", "M15", "M30", "H1", "H2", "H4", "D1") for s in ("BTCUSDT", "XAUUSD")] + [f"{s}:H1:{t}" for t in ("H4", "D1") for s in K.COST]))')
r run_ab $P run_ab.py "$J" 4; r sum_ab $P sum_ab.py; r run_h $P run_h.py
r run_l $P run_l.py & r sides $P sides.py & wait
r far $P far.py
r slip $P slip.py & r checks $P checks.py & wait
date -u +%s > "$L/end"; touch "$L/done"
