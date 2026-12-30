"""The two figures. usage: 15_figures.py tablesdir outdir"""
import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T, O = sys.argv[1:3]; D = pd.read_csv(T+'/cases_scored.csv'); S = pd.read_csv(T+'/scores_new.csv'); S = S[S.cases == 'all new cases'].set_index('rule'); P = pd.read_csv(T+'/pooled.csv'); P1 = P[P.cases.str.startswith('first run alone')].set_index('rule')
plt.rcParams.update({'font.size': 10, 'axes.titlesize': 11, 'axes.labelsize': 11, 'axes.titlelocation': 'left', 'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 300}); RED, GR = '#B5402A', '#5B6B7A'
order = ['W Canada-W USA', 'Alaska-Yukon', 'New Zealand', 'Japan', 'Taiwan', 'SE Tibet-Hengduan', 'Philippines-Indonesia-New Guinea', 'Alps', 'Andes', 'Himalaya', 'Central America', 'Iceland'][::-1]
names = {'SE Tibet-Hengduan': 'Sichuan (China)', 'Philippines-Indonesia-New Guinea': 'Philippines, Indonesia,\nNew Guinea', 'W Canada-W USA': 'W Canada, W USA', 'Alaska-Yukon': 'Yukon'}
fig, ax = plt.subplots(figsize=(7, 5.2), layout='constrained')
for i, r in enumerate(order):
    g = D[(D.region == r) & (D.outcome == 'no')].sort_values('width_m'); n = len(g); y = i+(np.array([((k % 5)-2)*.13 for k in range(n)]) if n > 1 else np.zeros(n))
    ax.scatter(g.width_m, y, s=26, facecolor='white', edgecolor=GR, lw=1.2, zorder=3, label='short flow (41)' if r == 'W Canada-W USA' else None)
    g = D[(D.region == r) & (D.outcome == 'yes')]; ax.scatter(g.width_m, [i]*len(g), s=75, marker='D', color=RED, zorder=4, label='long flow (5)' if r == 'Iceland' else None)
    for q in g.itertuples():
        up = r in ('Alps', 'Andes'); lf = q.width_m > 3000
        ax.annotate(q.name.replace(' (Innstihaus)', ''), (q.width_m, i), xytext=(0, 14 if r == 'Alps' else -14) if up else (-9 if lf else 9, 0), textcoords='offset points', ha='center' if up else 'right' if lf else 'left', va='center', color='#8E2F1D')
ax.axvline(1005, color='k', lw=1, ls='--', zorder=1); ax.set_xscale('log'); ax.set_xlim(330, 7200); ax.set_ylim(-.6, 11.6); ax.set_xticks([400, 600, 1000, 2000, 4000, 6000], ['400', '600', '1000', '2000', '4000', '6000']); ax.minorticks_off()
ax.set_yticks(range(12), [names.get(r, r) for r in order]); ax.set_xlabel('Valley width below the first river (m)'); ax.set_title('Four of the five new long flows ran in wide valleys')
ax.text(970, -.42, 'rule says "long"', ha='right', fontsize=9); ax.text(1040, -.42, 'rule says "short"', fontsize=9); fig.legend(loc='outside lower center', ncols=2); fig.savefig(O+'/fig1_widths.png'); plt.close(fig)
fig, ax = plt.subplots(figsize=(7, 3.6), layout='constrained'); lab = {'N': 'Valley width alone', 'M': 'Width, size and ice', 'B': 'Size and fall height'}
for i, r in enumerate('BMN'):
    for c, col, mk, dy, l in (('catch', RED, 'D', .17, 'long flows called long (5 cases)'), ('false', GR, 'o', -.17, 'short flows called long (41 cases)')):
        q = S.loc[r]; ax.plot([100*q[c+'_exact_lo'], 100*q[c+'_exact_hi']], [i+dy]*2, color=col, lw=2, zorder=2); ax.scatter(100*q[c], i+dy, s=60, marker=mk, facecolor=col if mk == 'D' else 'white', edgecolor=col, lw=1.5, zorder=3, label=l if i == 0 else None)
        ax.scatter(100*P1.loc[r, c], i+dy*2.2, s=30, marker=mk, facecolor='white' if mk == 'o' else '#8A8A8A', edgecolor='#8A8A8A', zorder=3, label='first run: '+l.split(' (')[0] if i == 0 else None)
ax.set_yticks(range(3), [lab[r] for r in 'BMN']); ax.set_xlim(-3, 103); ax.set_ylim(-.6, 2.6); ax.set_xticks(range(0, 101, 20)); ax.set_xlabel('Share called "long" (%), with 95 % interval'); ax.grid(axis='x', color='#E4E4E4', lw=.8); ax.set_axisbelow(True)
ax.set_title('On the new cases no rule clearly told long from short'); fig.legend(loc='outside lower center', ncols=2); fig.savefig(O+'/fig2_rules.png'); plt.close(fig)
