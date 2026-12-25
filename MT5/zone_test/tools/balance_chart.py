"""Balance after each closed trade, switch off against default inputs, both test windows.  usage: balance_chart.py <results folder> <out.png>"""
import sys, pandas as pd, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as mdates
runs, out = sys.argv[1], sys.argv[2]
SURF, TEXT, TEXT2, GRID = '#ffffff', '#191919', '#666666', '#e6e6e6'
SERIES = [('Switch off (the tested combination)', '#257de0', 'trades_switch_off.csv', ('h24', 'h26')),
          ('Default inputs', '#f47230', 'trades_default_inputs.csv', ('e24', 'e26'))]
WIN = [('2024', pd.Timestamp('2024-02-05'), pd.Timestamp('2024-12-31 23:59')), ('2026', pd.Timestamp('2026-02-05'), pd.Timestamp('2026-12-24 02:00'))]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'text.color': TEXT, 'axes.labelcolor': TEXT2, 'xtick.color': TEXT2, 'ytick.color': TEXT2})
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.3), dpi=200, sharey=True, facecolor=SURF)
ends = {}
for k, (year, t0, t1) in enumerate(WIN):
    ax = axes[k]; ax.set_facecolor(SURF)
    for name, col, fn, tags in SERIES:
        t = pd.read_csv(f'{runs}/{fn}', parse_dates=['exit_time']); t = t[t.run == tags[k]].sort_values('exit_time')
        net = t.profit + t.swap - t.lots * 100 * 0.07                       # tester result, swap, and the 0.07 USD/oz commission
        x = [t0] + list(t.exit_time) + [t1]; y = np.r_[0, net.cumsum().values, net.sum()] / 1_000_000 * 100
        ax.step(x, y, where='post', color=col, lw=1.5, solid_joinstyle='round', solid_capstyle='round', label=name, zorder=3)
        ax.plot([t1], [y[-1]], 'o', ms=5, color=col, mec=SURF, mew=1.2, zorder=4, clip_on=False)
        ends[(k, name)] = y[-1]
        ax.annotate(f'{y[-1]:+.2f} %'.replace('-', '\u2212'), (t1, y[-1]), xytext=(7, 0), textcoords='offset points', va='center', ha='left', color=TEXT, fontsize=9, fontweight='bold', annotation_clip=False)
    ax.axhline(0, color='#b3b3b3', lw=1, zorder=1)
    ax.grid(axis='y', color=GRID, lw=0.8, zorder=0); ax.set_axisbelow(True)
    for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color('#cccccc'); ax.tick_params(length=0)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(3, 5, 7, 9, 11))); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b'))
    ax.set_xlim(t0, t1); ax.set_title(f'{year}  (5 Feb to {"31" if k == 0 else "24"} Dec)', loc='left', fontsize=10, color=TEXT, pad=8)
axes[0].yaxis.set_major_formatter(lambda v, p: (f'{v:+.0f} %' if v else '0 %').replace('-', '\u2212')); axes[0].set_ylim(-4.5, 4.5); axes[0].set_yticks(range(-4, 5, 2))
fig.suptitle('Account during the MetaTrader test, gold 4h', x=0.055, y=0.975, ha='left', fontsize=13, fontweight='bold', color=TEXT)
fig.text(0.055, 0.895, 'Balance after each closed trade, as a change from the start. 0.5 % of the account risked per trade; spread, swap and commission included.', ha='left', fontsize=8.5, color=TEXT2)
h, l = axes[0].get_legend_handles_labels()
leg = fig.legend(h, l, loc='upper left', bbox_to_anchor=(0.048, 0.875), ncol=2, frameon=False, fontsize=9, handlelength=1.8, columnspacing=2.2)
for txt in leg.get_texts(): txt.set_color(TEXT)
fig.subplots_adjust(left=0.075, right=0.925, top=0.73, bottom=0.09, wspace=0.2)
fig.savefig(out, facecolor=SURF)
print({f'{WIN[k][0]} {n}': round(v, 3) for (k, n), v in ends.items()})
