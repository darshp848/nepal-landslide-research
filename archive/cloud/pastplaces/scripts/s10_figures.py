# Step 10: three figures from the saved tables.
import os, numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.lines import Line2D
try:
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = set_frame = panel_letter = goodness_arrow = check_figure = render_check = panel_crops = lambda *a, **k: {}
T = './work/results/pastplaces/tables/'; O = './work/results/pastplaces/'
apply_figure_style(sizes=(11, 10, 9))
NM = dict(STE='Saint Elias', GLBA='Glacier Bay', CHU='Chugach', HMA='High Mountain Asia'); COL = dict(i='#8A8A8A', ii='#B8860B', iii='#1F5FA8'); MK = dict(i='s', ii='^', iii='o')
LAB = dict(i='steepness and height', ii='all terrain', iii='terrain + climate and ice')

# ---- figure 1
A = pd.read_csv(T+'partA_scores.csv'); D = pd.read_parquet(T+'partA_redraws.parquet'); W = pd.read_csv(T+'watching.csv')
fig, ax = plt.subplots(1, 2, figsize=(9, 5.0), sharey=True); rows = [(r, k) for r in ('STE', 'GLBA', 'CHU') for k in ('logistic', 'forest')]
for i, (r, k) in enumerate(rows):
    for j, m in enumerate(('i', 'ii', 'iii')):
        y = i+(j-1)*.23+(i//2)*.35; q = A[(A.test == 'main') & (A.unseen == r) & (A.kind == k) & (A.model == m)].iloc[0]; d = D[(D.test == 'main') & (D.unseen == r) & (D.kind == k)][f'auc_{m}']
        ax[0].plot(d.quantile([.025, .975]), [y, y], color=COL[m], lw=1.6); ax[0].plot(q.auc, y, MK[m], color=COL[m], ms=6)
        ax[1].plot([0, 100*q.cap5], [y, y], color=COL[m], lw=1.6); ax[1].plot(100*q.cap5, y, MK[m], color=COL[m], ms=6, clip_on=False)
ax[0].set_yticks([i+(i//2)*.35 for i in range(6)], [f'{NM[r]}, {"logistic" if k == "logistic" else "tree model"}' for r, k in rows]); ax[0].invert_yaxis()
ax[0].axvline(.5, color='#6B6B6B', lw=1, ls=':'); ax[0].set_xlim(.3, 1); ax[0].set_xlabel('AUC in the unseen region'); ax[0].set_title('Ranking slopes in an unseen region')
ax[1].axvline(30, color='#B22222', lw=1.4, ls='--'); ax[1].axvline(5, color='#6B6B6B', lw=1, ls=':'); ax[1].set_xlim(-1.2, 36); ax[1].set_xlabel('collapses in the top 5 % of ground (%)'); ax[1].set_title('No model reaches the 30 % mark')
h = [Line2D([], [], color=COL[m], marker=MK[m], lw=1.6, ms=6, label=LAB[m]) for m in COL]+[Line2D([], [], color='#B22222', ls='--', lw=1.4, label='pass mark, 30 %'), Line2D([], [], color='#6B6B6B', ls=':', lw=1, label='chance')]
fig.subplots_adjust(left=.24, right=.98, top=.92, bottom=.27, wspace=.12); fig.legend(handles=h, loc='lower center', ncols=3, bbox_to_anchor=(.55, 0))
for a, l in zip(ax, 'ab'): panel_letter(a, l, dx=-.075, dy=1.025)
# Shows: fig1_places.png: Tests in unseen regions: dot plots, three regions by two model types; left AUC with 95 % intervals, right share of collapses in the top 5 % of steep ground. No model reaches the 30 % mark.
# Methods: fig1_places.png
# 1. Each model was trained on two surveyed Alaskan regions and tested on the third.
# 2. AUC compares each collapse with random steep ground near ice in the same region.
# 3. Lines are 95 % intervals from redrawing 10 km blocks; the logistic model was refitted each time, the tree model was not.
# 4. The right panel ranks all searched steep ground on one map and counts collapses in the top 5 %.
fig.savefig(O+'fig1_places.png'); check_figure(fig, O+'fig1_places.png', final_width_in=9, min_pt=8); plt.close(fig)

# ---- figure 2
Y = pd.read_csv(T+'partB_years.csv'); Q = pd.read_csv(T+'partB_rise.csv'); P = pd.read_csv(T+'partB_temperature.csv')
fig, ax = plt.subplots(4, 2, figsize=(9.4, 8.8), gridspec_kw=dict(width_ratios=[1.75, 1], hspace=.6, wspace=.62))
for i, r in enumerate(('STE', 'GLBA', 'CHU', 'HMA')):
    d = Y[Y.region == r]; a = ax[i, 0]; a.bar(d.year, d.n, color='#9DB4CC', width=.8); a.set_xlim(1983, 2025); a.set_ylabel('events'); b = a.twinx(); b.plot(d.year, d.img, color='#B8860B', lw=1.5); b.spines['right'].set_visible(True); b.tick_params(axis='y', colors='#7A5900'); b.set_ylim(0); b.set_ylabel('images', color='#7A5900')
    a.set_title(f'{NM[r]}: {d.n.sum()} events'); a.margins(y=.08)
g = fig.add_axes([.69, .60, .29, .285]); k = fig.add_axes([.69, .11, .29, .33])
for x in ax[:, 1]: x.remove()
q = Q[Q.images == 'img'].set_index('region')
for i, r in enumerate(NM):
    for c, col, mk, dy in (('raw', '#8A8A8A', 's', -.14), ('image_corrected', '#1F5FA8', 'o', .14)):
        g.plot([q.loc[r, c+'_lo'], q.loc[r, c+'_hi']], [i+dy]*2, color=col, lw=1.6); g.plot(q.loc[r, c+'_pct_per_decade'], i+dy, mk, color=col, ms=6)
g.set_yticks(range(4), [NM[r].replace('High Mountain ', 'High Mtn ') for r in NM]); g.invert_yaxis(); g.axvline(0, color='#6B6B6B', lw=1, ls=':'); g.set_xlim(-40, 245); g.set_xticks([0, 50, 100, 150, 200]); g.set_xlabel('change per decade (%)'); g.set_title('Rise over time')
g.legend(handles=[Line2D([], [], color='#8A8A8A', marker='s', lw=1.6, label='raw'), Line2D([], [], color='#1F5FA8', marker='o', lw=1.6, label='images allowed for')], loc='upper center', bbox_to_anchor=(.45, -.2), fontsize=9, ncols=2, columnspacing=1)
p = P[(P.images == 'img') & (P.dating == 'first visible') & (~P.trend_removed)]; wn = ['T0', 'T1', 'T3', 'T5']; mk = dict(STE='o', GLBA='s', CHU='^', HMA='D'); cl = dict(STE='#1F5FA8', GLBA='#6B6B6B', CHU='#B22222', HMA='#B8860B')
for i, r in enumerate(NM): v = p[p.region == r].set_index('window').p_shuffle[wn]; k.plot(np.arange(4)+(i-1.5)*.1, v, mk[r], color=cl[r], ms=6, label=NM[r])
k.axhline(.01, color='#444444', lw=1.2, ls='--'); k.set_yscale('log'); k.set_yticks([1, .1, .01, .001, .0001], ['1', '0.1', '0.01', '0.001', '0.0001']); k.set_ylim(3e-5, 1.6); k.set_xlim(-.4, 3.4); k.set_xticks(range(4), ['same\nyear', '1 y\nbefore', '3 y\nbefore', '5 y\nbefore']); k.set_ylabel('p value (pass mark: dashed line)'); k.set_title('Summer warmth and counts')
k.legend(loc='lower right', fontsize=9, bbox_to_anchor=(1.03, .02))
panel_letter(ax[0, 0], 'a', dx=-.1, dy=1.05); panel_letter(g, 'b', dx=-.12); panel_letter(k, 'c', dx=-.12); fig.subplots_adjust(left=.07, right=.98, top=.95, bottom=.06)
# Shows: fig2_times.png: Yearly events and usable images in four surveys; change per decade raw and after allowing for images; p values for summer temperature in four windows. No region passes for the 3 years before.
# Methods: fig2_times.png
# 1. Events are counted in the year of the first image that shows them.
# 2. Images: the authors' own yearly lists for Saint Elias and Chugach, open Landsat scenes with 50 % land cloud or less for the other two.
# 3. Change per decade comes from a count model, with and without the logarithm of images; lines are 95 % intervals.
# 4. p values come from 20,000 shuffles of temperature in 5-year blocks, images allowed for, trend not removed.
fig.savefig(O+'fig2_times.png'); check_figure(fig, O+'fig2_times.png', final_width_in=9.4, min_pt=8); plt.close(fig)

# ---- figure 3
S = pd.read_csv(T+'partC_by_size.csv'); S = S[(S.trend == 'removed') & (S.days == 30)]; Z = ['under 1,000 m3', '1,000 to 100,000', '100,000 to 1 million', 'above 1 million']; st = {'Italian Alps': ('#1F5FA8', 'o', -.2), 'Yosemite': ('#8A8A8A', 's', 0), 'Large collapses': ('#B22222', '^', .2)}
fig, a = plt.subplots(figsize=(7.2, 4.2))
for l, (c, mk_, dx) in st.items():
    for i, z in enumerate(Z):
        d = S[(S.list == l) & (S['size'] == z)]
        if not len(d) or d.n.iloc[0] < 1: continue
        d = d.iloc[0]; few = d.n < 10
        if not few: a.plot([i+dx]*2, [d.lo, d.hi], color=c, lw=1.6)
        a.plot(i+dx, d.mean_u, mk_, color=c, mfc='white' if few else c, ms=7); a.text(i+dx, 1.0, f'{int(d.n)}', ha='center', va='center', fontsize=9, color=c if c != '#8A8A8A' else '#6B6B6B')
a.axhline(.5, color='#6B6B6B', lw=1, ls=':'); a.set_ylim(0, 1.06); a.set_xlim(-.6, 3.6); a.set_xticks(range(4), ['under\n1,000', '1,000 to\n100,000', '100,000 to\n1 million', 'above\n1 million']); a.set_xlabel('volume of the fall (m³)'); a.set_ylabel('how warm the 30 days before were\n(0 = coolest, 0.5 = usual, 1 = warmest)')
a.set_title('No size class follows unusually warm months; numbers of events on top')
fig.subplots_adjust(bottom=.32, left=.14, right=.98, top=.92); fig.legend(handles=[Line2D([], [], color=c, marker=m_, lw=1.6, label=l+(' (worldwide, project list)' if l[0] == 'L' else ' (no permafrost)' if l[0] == 'Y' else '')) for l, (c, m_, _) in st.items()]+[Line2D([], [], color='#444444', marker='o', mfc='white', lw=0, label='fewer than 10 events')], loc='lower center', ncols=2)
# Shows: fig3_size.png: Rank of the 30 days before a fall by volume class for three event lists, mean with 95 % interval. No class with ten or more events lies clearly above 0.5.
# Methods: fig3_size.png
# 1. Daily temperature at each event comes from NASA POWER (MERRA-2).
# 2. The 30 days before are ranked against the same days in up to 20 other years, after removing a straight-line trend.
# 3. Lines are 95 % intervals from redrawing whole calendar years; classes with fewer than ten events have none.
fig.savefig(O+'fig3_size.png'); check_figure(fig, O+'fig3_size.png', final_width_in=7.2, min_pt=8); plt.close(fig)
