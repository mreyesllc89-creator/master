#!/usr/bin/env python3
"""Step 1 of the yearly gold test: 1-minute gold prices from June 2004 until now.

    python3 prices.py [FOLDER]          FOLDER: where the prices go (default: data/ beside this file)

Fetches the public price repositories below with git and writes 1-minute candles of the bid price, times in
UTC, to FOLDER/minutes:

    archive.parquet        2004-06 to 2022-12   parshant65-lang/gold-xauusd-1m-...   1-minute candles
    ticks_<year>.parquet   2011-05 to 2018-06   FX-Data/fx-data-xauusd-ds            Dukascopy ticks, a branch per year
    ticks_<year>.parquet   2023-01 to now       touhid-hz/xauusd-tick-data-<year>    Dukascopy ticks, refreshed weekly

yearly_test.py uses the ticks, and the archive for every hour without ticks. The FX-Data ticks need that: they
have no prices from 00:00 to 01:00 UTC on any day.

What is complete is not loaded again. The current year is, because its repository grows every week; so is a
year whose file was written before that year was over.

The prices belong to their sources. They stay on your machine (git ignores data/), only the scripts and the
results are part of this repository. In a Claude cloud session, the price repositories have to be added to the
session first (read access). Next step: yearly_test.py.
"""
import argparse
import gzip
import io
import os
import re
import signal
import subprocess
import tarfile
from datetime import datetime, timezone
from multiprocessing import Pool

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pac
import pyarrow.csv as pc

HERE = os.path.dirname(os.path.abspath(__file__))
OHLC = ['open', 'high', 'low', 'close']
ARCHIVE = [f'parshant65-lang/gold-xauusd-1m-{years}-historical-data' for years in ('2004-2009', '2010-2014', '2015-2019', '2020-2025')]


def fetch(folder, repo, ref='HEAD'):
    """Newest state of one branch of a public GitHub repository, without history or checkout.
    A second call loads only what changed. Returns the local folder, or None if it cannot be fetched."""
    d = os.path.join(folder, 'repos', repo.split('/')[1] + ('' if ref == 'HEAD' else '_' + ref))
    if not os.path.isdir(d):
        subprocess.run(['git', 'init', '-q', '--bare', d], check=True)
    lock = os.path.join(d, 'shallow.lock')
    if os.path.exists(lock):                                    # left behind when an earlier run was killed
        os.remove(lock)
    r = subprocess.run(['git', '-c', 'credential.helper=', '-C', d, 'fetch', '-q', '--depth', '1', f'https://github.com/{repo}',
                        f'+{ref}:refs/heads/data'], capture_output=True, text=True,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))     # public repositories: never ask for a login
    if r.returncode:
        print(f'  cannot fetch {repo} ({ref}): {r.stderr.strip()}')
        return None
    return d


def files(d, path):
    """(name, content) of every file below path, read straight from git."""
    p = subprocess.Popen(['git', '-C', d, 'archive', 'data', path], stdout=subprocess.PIPE)
    with tarfile.open(fileobj=p.stdout, mode='r|') as t:
        for m in t:
            if m.isfile():
                yield m.name, t.extractfile(m).read()
    if p.wait():
        raise RuntimeError(f'cannot read {path} from {d}')


def week_of_ticks(job):
    """One weekly tick file since 2023 -> 1-minute bid candles."""
    name, raw = job
    if not name.endswith('.csv.gz'):
        return None
    d = pc.read_csv(io.BytesIO(gzip.decompress(raw))).to_pandas()
    d.columns = [c.lower() for c in d.columns]
    minute = pd.to_datetime(d.timestamp).dt.floor('min').rename('utc')
    g = d.bid.groupby(minute, sort=True)
    return pd.DataFrame({'open': g.first(), 'high': g.max(), 'low': g.min(), 'close': g.last()}).reset_index()


def hour_of_ticks(job):
    """One hourly tick file of 2011 to 2018 -> 1-minute bid candles. The file has two price columns, bid and
    ask in either order: the lower one is the bid."""
    name, raw = job
    m = re.search(r'(\d{4})-(\d\d)-(\d\d)--(\d\d)h_ticks\.csv$', name)
    if not m or not raw:
        return None
    d = pc.read_csv(io.BytesIO(raw), read_options=pc.ReadOptions(column_names=['t', 'a', 'b', 'x', 'y'], use_threads=False),
                    convert_options=pc.ConvertOptions(column_types={'t': pa.string(), 'a': pa.float64(), 'b': pa.float64()},
                                                      include_columns=['t', 'a', 'b']))
    if len(d) == 0 or d['t'][0].as_py()[:13] != f'{m[1]}.{m[2]}.{m[3]} {m[4]}':
        return None
    minute = pac.cast(pac.utf8_slice_codeunits(d['t'].combine_chunks(), 14, 16), pa.int32()).to_numpy()
    bid = np.minimum(d['a'].to_numpy(), d['b'].to_numpy())
    s = np.flatnonzero(np.r_[True, minute[1:] != minute[:-1]])          # first tick of each minute
    e = np.r_[s[1:], len(minute)]
    return pd.DataFrame({'utc': pd.Timestamp(f'{m[1]}-{m[2]}-{m[3]} {m[4]}:00') + pd.to_timedelta(minute[s], unit='min'),
                         'open': bid[s], 'high': np.maximum.reduceat(bid, s), 'low': np.minimum.reduceat(bid, s),
                         'close': bid[e - 1]})


def day_of_minutes(job):
    """One daily file of the archive, as published."""
    name, raw = job
    if not name.endswith('.csv'):
        return None
    d = pc.read_csv(io.BytesIO(raw)).to_pandas()
    d.columns = [c.lower() for c in d.columns]
    return d[['timestamp'] + OHLC]


def archive_times(timestamp):
    """The times of the archive in UTC. They are not UTC as its README says: compared with the tick data they are
    Athens time, before 8 May 2011 Berlin time."""
    label = pd.DatetimeIndex(pd.to_datetime(timestamp, unit='ms'))
    early = label < '2011-05-08'
    utc = np.full(len(label), np.datetime64('NaT', 'ns'))
    for part, zone in ((early, 'Europe/Berlin'), (~early, 'Europe/Athens')):
        utc[part] = label[part].tz_localize(zone, ambiguous='NaT', nonexistent='NaT').tz_convert('UTC').tz_localize(None).as_unit('ns')
    return utc


def collect(pool, d, path, read, chunk):
    return pd.concat([x for x in pool.imap(read, files(d, path), chunksize=chunk) if x is not None], ignore_index=True)


def main():
    p = argparse.ArgumentParser(description='Loads the gold prices for the yearly test (see the top of this file).')
    p.add_argument('folder', nargs='?', default=os.path.join(HERE, 'data'), help='where the prices go (default: data/ beside this file)')
    folder = os.path.abspath(p.parse_args().folder)
    minutes = os.path.join(folder, 'minutes')
    os.makedirs(minutes, exist_ok=True)
    now = datetime.now(timezone.utc)

    def written(name):
        """When this file was written, or None."""
        f = os.path.join(minutes, name + '.parquet')
        return datetime.fromtimestamp(os.path.getmtime(f), timezone.utc) if os.path.exists(f) else None

    def save(d, name):
        d = d.drop_duplicates('utc').sort_values('utc')[['utc'] + OHLC]
        f = os.path.join(minutes, name + '.parquet')
        d.to_parquet(f + '.part', index=False)
        os.replace(f + '.part', f)                              # an interrupted run leaves no half file behind
        print(f'  {name}: {len(d):,} minutes, {d.utc.iloc[0]} to {d.utc.iloc[-1]} UTC', flush=True)

    # the helpers ignore Ctrl+C, so that it ends this program and not only them
    with Pool(min(4, os.cpu_count() or 1), signal.signal, (signal.SIGINT, signal.SIG_IGN)) as pool:
        if not written('archive'):
            L = []
            for repo in ARCHIVE:
                d = fetch(folder, repo)
                if d is None:
                    raise SystemExit('the 1-minute archive is needed for 2004 to 2022')
                L.append(collect(pool, d, 'XAUUSD/1m', day_of_minutes, 32))
            d = pd.concat(L, ignore_index=True).drop_duplicates('timestamp').sort_values('timestamp')
            d['utc'] = archive_times(d.timestamp)
            save(d[d.utc < '2023-01-01'], 'archive')            # times that a clock change makes unclear are dropped here
        for y in range(2011, 2019):
            if not written(f'ticks_{y}'):
                d = fetch(folder, 'FX-Data/fx-data-xauusd-ds', f'XAUUSD-{y}')
                if d is None:
                    raise SystemExit(f'the tick data of {y} are needed')
                m = collect(pool, d, 'XAUUSD', hour_of_ticks, 16)
                if m.close.median() < 100:                      # these files carry the price divided by 100
                    m[OHLC] = (m[OHLC] * 100).round(3)
                save(m, f'ticks_{y}')
        for y in range(2023, now.year + 1):
            t = written(f'ticks_{y}')
            if t and t >= datetime(y + 1, 2, 1, tzinfo=timezone.utc):
                continue                                        # written after the year was over
            d = fetch(folder, f'touhid-hz/xauusd-tick-data-{y}')
            if d and '.csv.gz' not in subprocess.run(['git', '-C', d, 'ls-tree', '--name-only', 'data', 'data/tick/'],
                                                     capture_output=True, text=True).stdout:
                d = None                                        # the repository is there, but has no prices yet
            if d:
                save(collect(pool, d, 'data/tick', week_of_ticks, 1), f'ticks_{y}')
            elif t:
                print(f'  ticks_{y}: not refreshed, the prices loaded earlier stay')
            elif y == now.year and now.month == 1:
                print(f'  ticks_{y}: nothing published yet')
            else:
                raise SystemExit(f'the tick data of {y} are needed')


if __name__ == '__main__':
    main()
