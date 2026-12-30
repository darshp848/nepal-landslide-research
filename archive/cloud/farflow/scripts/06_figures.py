"""Three figures from the score tables. usage: 06_figures.py tables_dir figures_dir"""
import sys, os
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
try:  # Claude Science's figure helpers, if present
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = set_frame = panel_letter = goodness_arrow = check_figure = render_check = panel_crops = lambda *a, **k: {}
T, F = sys.argv[1:3]; os.makedirs(F, exist_ok=True); apply_figure_style(sizes=(11, 10, 9))
D = pd.read_csv(T+'/cases_with_measures.csv'); E = D[(D.reaches_river == True) & D.outcome.isin(['yes', 'no'])]; SV = E['list'].isin(['StElias', 'Chugach', 'GlacierBay'])
LONG, SHORT, GREY = '#B5400A', '#2B5F8A', '#8A8A8A'
# ---------- Figure 1
# Shows: Checked cases by mountain region: two bar panels, long flows and short runs outside the Alaskan surveys. Most long cases are in western Canada and the USA, the Andes and the Himalaya; Alaska's surveys add 339 short ones.
# Methods:
# 1. Cases from the frozen table whose predicted path reaches a river.
# 2. Long and short were set from publications and mapped traces before any path measure.
# 3. Two long cases with weak distance evidence are hatched.
reg = ['Himalaya', 'SE Tibet-Hengduan', 'Karakoram-Pamir-Tien Shan', 'Caucasus', 'Alps', 'Andes', 'W Canada-W USA', 'Alaska-Yukon', 'Taiwan', 'New Zealand']; y = np.arange(len(reg))[::-1]
lo = [((E.outcome == 'yes') & (E.region == r) & ~E.case_id.isin(['L07', 'L09'])).sum() for r in reg]; we = [((E.region == r) & E.case_id.isin(['L07', 'L09'])).sum() for r in reg]
sh = [((E.outcome == 'no') & (E.region == r) & ~SV).sum() for r in reg]
fig, ax = plt.subplots(1, 2, figsize=(7.6, 4.2), sharey=True, layout='constrained')
ax[0].barh(y, lo, color=LONG, height=.62); ax[0].barh(y, we, left=lo, color='white', edgecolor=LONG, hatch='////', height=.62)
ax[1].barh(y, sh, color=SHORT, height=.62)
for i in range(len(reg)):
    ax[0].text(lo[i]+we[i]+.12, y[i], lo[i]+we[i], va='center'); ax[1].text(sh[i]+.4, y[i], f'{sh[i]} (+{int((SV & (E.outcome == "no")).sum())} in surveys)' if reg[i] == 'Alaska-Yukon' else sh[i], va='center')
ax[0].set_yticks(y, [r.replace('-', '–') for r in reg]); ax[0].set_xlim(0, 6.5); ax[1].set_xlim(0, 34); ax[0].set_xlabel('Long flows (cases)'); ax[1].set_xlabel('Short runs outside surveys (cases)')
ax[0].set_title('16 long, 2 of them weak (hatched)'); ax[1].set_title('392 short, 339 from Alaskan surveys')
fig.savefig(F+'/fig1_cases.png'); check_figure(fig, F+'/fig1_cases.png', final_width_in=7.6, min_pt=8); plt.close(fig)
# ---------- Figure 2
# Shows: Long flows caught at 40 % false alarms on unseen regions: points with 95 % intervals for path model, size and fall height, and list name, with all cases and without Alaskan surveys. The path model catches 88 % with the surveys and 33 % without them.
# Methods:
# 1. Each mountain region is left out in turn and scored by a model fitted on the others.
# 2. All methods are compared where 40 % of short cases are called long.
# 3. Bars are 95 % intervals from resampling places, not events.
A = pd.read_csv(T+'/model_scores.csv'); nm = {'model': 'Path model', 'base1': 'Size and fall height', 'base2': 'Name of the list'}
fig, ax = plt.subplots(figsize=(7.2, 3.9), layout='constrained'); ax.axvspan(85, 104, color='#E9E9E9', lw=0); ax.text(94.5, -.45, 'pass mark:\n85 % or more', ha='center', va='center', color='#4a4a4a', fontsize=9)
for run, c, m, d, lab in (('main', LONG, 'o', .14, 'all 408 cases'), ('without Alaskan surveys', SHORT, 's', -.14, 'without the Alaskan surveys (69 cases)')):
    for i, k in enumerate(nm):
        q = A[(A.run == run) & (A.what == k)].iloc[0]; yy = 2-i+d
        ax.plot([100*q.catch_lo, 100*q.catch_hi], [yy, yy], color=c, lw=1.8); ax.plot(100*q.catch_at_40, yy, m, color=c, ms=7, label=lab if i == 0 else None); ax.text(100*q.catch_at_40, yy+.09, f'{100*q.catch_at_40:.0f}', ha='center', va='bottom', color=c)
ax.axvline(40, color=GREY, ls='--', lw=1); ax.text(40, -.62, 'pure chance', ha='center', va='center', color='#5a5a5a', fontsize=9, bbox=dict(fc='white', ec='none', pad=1.5))
ax.set_yticks([2, 1, 0], nm.values()); ax.set_ylim(-.8, 2.9); ax.set_xlim(-2, 104); ax.set_xticks([0, 20, 40, 60, 80, 100]); ax.set_xlabel('Long flows caught in unseen regions (%), with 40 % false alarms')
fig.suptitle('The path model looks good only while Alaska is in the data', x=.01, ha='left', fontsize=11); fig.legend(loc='outside lower center', ncols=2)
fig.savefig(F+'/fig2_scores.png'); check_figure(fig, F+'/fig2_scores.png', final_width_in=7.2, min_pt=8); plt.close(fig)
# ---------- Figure 3
# Shows: Entry angle against channel slope for each checked case: scatter with long flows, short runs elsewhere, Alaskan survey cases and the two 2026 events. No long flow used here lies in the published flow corner, below 60 and above 10 degrees.
# Methods:
# 1. Both measures are taken on the predicted path (steepest descent from the source).
# 2. Entry is the first point with 10 square km upstream; angle over 500 m each side.
# 3. Slope is the drop over the first 5 km below the entry.
# 4. Lines are the published limits of 60 and 10 degrees, not fitted.
Z = pd.read_csv(T+'/events_2026.csv'); fig, ax = plt.subplots(figsize=(7.2, 4.6), layout='constrained')
s = E[SV]; ax.scatter(s.angle500, s.slope5, s=11, color='#BDBDBD', lw=0, label='Short, Alaskan surveys', zorder=1)
s = E[~SV & (E.outcome == 'no')]; ax.scatter(s.angle500, s.slope5, s=34, marker='s', facecolor='white', edgecolor=SHORT, lw=1.3, label='Short, elsewhere', zorder=2)
s = E[E.outcome == 'yes']; ax.scatter(s.angle500, s.slope5, s=50, color=LONG, label='Long flow', zorder=3)
ax.scatter(Z.angle500, Z.slope5, s=75, marker='^', color='black', label='2026 events, not used', zorder=4)
for i, t in enumerate(('Langtang Lirung', 'Chamar')): ax.annotate(t, (Z.angle500[i], Z.slope5[i]), xytext=((9, 5) if i else (8, 12)), textcoords='offset points', fontsize=9)
ax.axvline(60, color='black', lw=1, ls='--'); ax.axhline(10, color='black', lw=1, ls='--'); top = max(16.5, E.slope5.max()+1)
ax.text(57, top-.6, 'published rule: flow', ha='right', va='top'); ax.text(171, 9.6, 'published rule: dam', ha='right', va='top')
ax.set_xlim(-4, 175); ax.set_ylim(-.6, top); ax.set_xticks(range(0, 180, 30)); ax.set_xlabel('Angle at which the path enters the valley (degrees)'); ax.set_ylabel('Channel slope over 5 km\nbelow the entry (degrees)')
fig.suptitle('None of the 16 long flows lies in the published "flow" corner', x=.01, ha='left', fontsize=11); fig.legend(loc='outside lower center', ncols=4, columnspacing=1.2, handletextpad=.3)
fig.savefig(F+'/fig3_thresholds.png'); check_figure(fig, F+'/fig3_thresholds.png', final_width_in=7.2, min_pt=8); plt.close(fig)
