import json, sys, os, glob
import pyarrow.parquet as pq
W = sys.argv[1]
est = json.load(open(os.path.join(W, "fgft/out/stage_a_estimate.json")))
exp_rows = est["rows_per_host_cell"]
hosts = ["xpw","xpw23","apex","hrd","danny","gvl","fgds","amvi","fgv5","trsi"]
bad = 0; total_rows = 0
print("host PAIR TF rows cols exp ok thinned n_data_files size_bytes")
for h in hosts:
    for pair in ["BTC","XAU"]:
        for tf in ["15","60","240"]:
            p = os.path.join(W, f"out/calib_fgft_{h}_{pair}_{tf}.parquet")
            if not os.path.exists(p):
                print(h, pair, tf, "MISSING"); bad += 1; continue
            try:
                t = pq.read_table(p)
            except Exception as e:
                print(h, pair, tf, "OPEN-ERROR", repr(e)); bad += 1; continue
            md = t.schema.metadata or {}
            meta = {}
            for k, v in md.items():
                if k != b"pandas":
                    try: meta[k.decode()] = json.loads(v.decode())
                    except Exception: meta[k.decode()] = v.decode()[:60]
            thinned = meta.get("thinned", "?")
            dfiles = meta.get("data_files", None)
            ndf = len(dfiles) if isinstance(dfiles, (list, dict)) else "?"
            ok = (t.num_rows == exp_rows[h])
            if not ok: bad += 1
            total_rows += t.num_rows
            print(h, pair, tf, t.num_rows, t.num_columns, exp_rows[h], "OK" if ok else "MISMATCH", thinned, ndf, os.path.getsize(p))
print("total_rows", total_rows, "expected", est["stage_a_rows"], "bad", bad)
