"""Per-trade table and summary of FGF_ZoneTester runs.  usage: analyze.py <runs_dir> <tag> [<tag> ...]
R = result / amount risked (lots x contract x stop distance).  Commission is NOT charged by the tester; it is
subtracted here: 0.07 USD per oz round trip.  Swap is what the tester charged (DEAL_SWAP)."""
import sys, os, math
import pandas as pd, numpy as np
COMM_PER_OZ = 0.07; CONTRACT = 100.0
def load(runs, tag):
    d = pd.read_csv(os.path.join(runs, tag, f'fgf_{tag}_deals.csv'))
    s = pd.read_csv(os.path.join(runs, tag, f'fgf_{tag}_signals.csv'))
    d['time'] = pd.to_datetime(d['time'], format='%Y.%m.%d %H:%M:%S')
    ent = s[s.action == 'enter'].set_index('position')
    rows = []
    for pos, g in d[d.type != 'DEAL_TYPE_BALANCE'].groupby('position'):
        i = g[g.entry == 'DEAL_ENTRY_IN']; o = g[g.entry == 'DEAL_ENTRY_OUT']
        assert len(i) == 1 and len(o) == 1, (tag, pos, len(i), len(o))
        i = i.iloc[0]; o = o.iloc[0]; e = ent.loc[pos]
        side = 1 if i.type == 'DEAL_TYPE_BUY' else -1
        dist = float(e.stop_dist); lots = float(i.volume); risk = lots * CONTRACT * dist
        assert abs(i.price - e.fill_price) < 1e-9 and lots == float(e.lots) == float(o.volume)
        move = side * (o.price - i.price)
        assert abs(move * lots * CONTRACT - o.profit) < 0.011, (tag, pos, move * lots * CONTRACT, o.profit)
        reason = {'DEAL_REASON_SL': 'stop', 'DEAL_REASON_TP': 'target', 'DEAL_REASON_EXPERT': 'time'}.get(o.reason, o.reason)
        if reason not in ('stop', 'target', 'time'): reason = 'test end' if 'end of test' in str(o.comment) else reason
        rows.append(dict(run=tag, pos=pos, signal_candle=e.signal_candle, side='buy' if side > 0 else 'sell', entry_time=i.time, entry=i.price,
                         atr=float(e.atr), stop_dist=dist, sl=float(e.sl), tp=float(e.tp), lots=lots, exit_time=o.time, exit=o.price,
                         reason=reason, profit=o.profit, swap=o.swap + i.swap, tester_comm=o.commission + i.commission + o.fee + i.fee,
                         R_price=move / dist, R_comm=-COMM_PER_OZ / dist, R_swap=(o.swap + i.swap) / risk,
                         days=(o.time - i.time).total_seconds() / 86400, equity=float(e.equity),
                         spread_at_entry=float(e.ask) - float(e.bid)))
    t = pd.DataFrame(rows).sort_values('entry_time').reset_index(drop=True)
    t['R_net'] = t.R_price + t.R_comm            # after spread and commission, before swap
    t['R_net_swap'] = t.R_net + t.R_swap         # after swap too
    bal = d[d.type == 'DEAL_TYPE_BALANCE'].profit.sum()
    return t, s, d, bal
def stats(x):
    x = np.asarray(x, float); n = len(x)
    if n == 0: return 'n=0'
    m = x.mean(); sd = x.std(ddof=1) if n > 1 else float('nan'); tval = m / (sd / math.sqrt(n)) if n > 1 and sd > 0 else float('nan')
    return f'n={n:3d} mean {m:+.3f}R  sum {x.sum():+.2f}R  t {tval:+.2f}  wins {int((x > 0).sum())}/{n}'
if __name__ == '__main__':
    runs = sys.argv[1]; alls = []
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 40)
    for tag in sys.argv[2:]:
        t, s, d, bal = load(runs, tag); alls.append(t)
        print(f'\n===== {tag}: deposit {bal:,.2f}; zone starts {len(s)}: entered {int((s.action=="enter").sum())}, skipped while in a trade {int((s.action=="skip_in_trade").sum())}, other {int((~s.action.isin(["enter","skip_in_trade"])).sum())}')
        v = t.copy(); v['entry_time'] = v.entry_time.dt.strftime('%Y-%m-%d %H:%M'); v['exit_time'] = v.exit_time.dt.strftime('%Y-%m-%d %H:%M')
        print(v[['entry_time', 'side', 'entry', 'atr', 'stop_dist', 'lots', 'exit_time', 'exit', 'reason', 'days', 'profit', 'swap', 'R_price', 'R_net', 'R_net_swap']].round(
            {'atr': 2, 'stop_dist': 2, 'days': 1, 'R_price': 3, 'R_net': 3, 'R_net_swap': 3}).to_string(index=False))
        fin = bal + t.profit.sum() + t.swap.sum() + t.tester_comm.sum()
        comm_money = (t.lots * CONTRACT * COMM_PER_OZ).sum()
        print(f'  tester: profit {t.profit.sum():+,.2f}  swap {t.swap.sum():+,.2f}  tester commission {t.tester_comm.sum():+,.2f}  -> final balance {fin:,.2f} ({(fin/bal-1)*100:+.2f}%)')
        print(f'  my commission (0.07/oz round trip, not in the tester): {-comm_money:,.2f} -> {(fin-comm_money):,.2f} ({((fin-comm_money)/bal-1)*100:+.2f}%)')
        print('  exits:', t.reason.value_counts().to_dict(), ' sides:', t.side.value_counts().to_dict(), f' avg days in trade {t.days.mean():.1f}, median stop {t.stop_dist.median():.2f} USD/oz')
        for lab, col in (('price only (spread included)', 'R_price'), ('after commission', 'R_net'), ('after commission and swap', 'R_net_swap')):
            print(f'  {lab:30s} all   {stats(t[col])}')
            print(f'  {"":30s} buys  {stats(t[t.side=="buy"][col])}')
            print(f'  {"":30s} sells {stats(t[t.side=="sell"][col])}')
    if len(alls) > 1:
        a = pd.concat(alls)
        print(f'\n===== ALL RUNS TOGETHER ({len(a)} trades)')
        for lab, col in (('price only (spread included)', 'R_price'), ('after commission', 'R_net'), ('after commission and swap', 'R_net_swap')):
            print(f'  {lab:30s} all   {stats(a[col])}')
            print(f'  {"":30s} buys  {stats(a[a.side=="buy"][col])}')
            print(f'  {"":30s} sells {stats(a[a.side=="sell"][col])}')
        print('  exits:', a.reason.value_counts().to_dict())
        a.to_csv(os.path.join(runs, 'trades_' + '_'.join(sys.argv[2:]) + '.csv'), index=False)
