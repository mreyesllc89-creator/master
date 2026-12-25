"""calib_fgft_danny.py: the direction-filter TIME-settings search (FGFT_SPEC.md, Stage A) on host 'danny': a thin
wrapper of fgft/calib_fgft.py with HOST fixed, so that calib_analyze.py (strategy 'fgft_danny') can import
DEFAULT_P / DIMS from here and run `calib_fgft_danny.py --one PAIR TF '<json>' --path .. --cost ..`.
The full runner: fgft/calib_fgft.py HOST PAIR TF [TF ...] [--workers 2] [--out-dir DIR] (see its doc)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.join(HERE, 'fgft') not in sys.path:
    sys.path.insert(0, os.path.join(HERE, 'fgft'))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import calib_fgft as _R  # noqa: E402

HOST = 'danny'
STRATEGY = _R.strategy_name(HOST)
DIMS = _R.build_dims(HOST)
DIM_NAMES = _R.DIM_NAMES
DEFAULT_P = _R.default_setting(HOST)
DEFAULT = DEFAULT_P
PATH, COST = _R.PATH, _R.COST


def normalize(raw, off_grid=False):
    return _R.normalize(HOST, raw, off_grid)


def grid():
    return _R.grid(HOST)


def row_of(p):
    return _R.row_of(HOST, p)


def one(pair, tf, p, path=_R.PATH, cost=_R.COST, **kw):
    return _R.one(HOST, pair, tf, p, path, cost, **kw)


def main(argv=None):
    return _R.main(argv, host=HOST)


if __name__ == '__main__':
    sys.exit(main())
