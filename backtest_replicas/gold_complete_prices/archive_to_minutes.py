"""Step 3. The second source (1-minute candles with a volume count) -> one parquet with UTC times.
usage: archive_to_minutes.py OUT.parquet BARE_REPOSITORY [BARE_REPOSITORY ...]

Its clock is Athens time, and Berlin time before 8 May 2011. Minutes that a clock change makes unclear are left out."""
import io, subprocess, sys, tarfile
import numpy as np, pandas as pd, pyarrow.csv as pc
def files(d):
    p = subprocess.Popen(['git', '-C', d, 'archive', 'data', 'XAUUSD/1m'], stdout=subprocess.PIPE)
    with tarfile.open(fileobj=p.stdout, mode='r|') as t:
        for m in t:
            if m.isfile() and m.name.endswith('.csv'):
                yield m.name, t.extractfile(m).read()
    if p.wait(): raise RuntimeError('git archive failed')
L = []
for repo in sys.argv[2:]:
    for name, raw in files(repo):
        d = pc.read_csv(io.BytesIO(raw)).to_pandas(); d.columns = [c.lower() for c in d.columns]
        L.append(d[['timestamp', 'datetime_utc', 'open', 'high', 'low', 'close', 'volume']])
d = pd.concat(L, ignore_index=True)
print('rows', len(d), 'duplicate timestamps', int(d.timestamp.duplicated().sum()))
lab = pd.DatetimeIndex(pd.to_datetime(d.timestamp, unit='ms'))
print('label equals datetime_utc column:', bool((lab == pd.DatetimeIndex(pd.to_datetime(d.datetime_utc))).all()))
d = d.drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)
label = pd.DatetimeIndex(pd.to_datetime(d.timestamp, unit='ms'))
early = np.asarray(label < '2011-05-08')
utc = np.full(len(label), np.datetime64('NaT', 'ns'))
for part, zone in ((early, 'Europe/Berlin'), (~early, 'Europe/Athens')):
    utc[part] = label[part].tz_localize(zone, ambiguous='NaT', nonexistent='NaT').tz_convert('UTC').tz_localize(None).as_unit('ns')
d['utc'] = utc
print('times made unclear by a clock change', int(d.utc.isna().sum()))
d = d.dropna(subset='utc').drop_duplicates('utc').sort_values('utc')
d[['utc', 'open', 'high', 'low', 'close', 'volume']].to_parquet(sys.argv[1], index=False)
print(len(d), d.utc.iloc[0], d.utc.iloc[-1], d[['open', 'high', 'low', 'close', 'volume']].describe().T[['min', '50%', 'max']])
