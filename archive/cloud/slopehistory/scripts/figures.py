"""The three figures. figures.py ROOT SHEETS_A SHEETS_K (folders with the picture sheets made by a2_sheets.py and b2_sheets.py)"""
import sys, os
try: exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())   # style helpers; the figures also draw without them
except (KeyError, OSError): apply_figure_style = set_frame = panel_letter = check_figure = lambda *a, **k: None
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
R, SA, SK = sys.argv[1:4]; T = lambda f: pd.read_csv(f'{R}/tables/{f}.csv'); BLUE, ORANGE, GREY = '#1F5A94', '#B5541C', '#6B6B6B'
apply_figure_style(sizes=(11, 10, 9))
def save(fig, n, w): fig.savefig(f'{R}/figures/{n}.png', dpi=200); check_figure(fig, f'{R}/figures/{n}.png', final_width_in=w, min_pt=8); plt.close(fig)

# --- figure 1: what the readers saw, and how often they were right
A, H, K = T('partA_score'), T('historytest_score'), T('himalayatest_score'); kk = pd.read_csv(R + '/key/himalayatest_key.csv'); s = kk[kk.name == 'Siachen'].iloc[0]; n = s.event_year - int(s.start[:4])
cut = lambda im, c, r, z, g: im.crop((c * (z + g), r * (z + g) + 26, c * (z + g) + z, r * (z + g) + z))
a, b = Image.open(SA + '/A761_1.png'), Image.open(f'{SK}/{s.code}_01.png')
pics = [(cut(a, 3, 0, 380, 8), 'Alaska, before'), (cut(a, 0, 1, 380, 8), 'Alaska, after'), (cut(b, n - 1, 0, 258, 6), 'Karakoram, year before'), (cut(b, n, 0, 258, 6), 'Karakoram, that year')]
fig = plt.figure(figsize=(8.6, 5.6)); g = fig.add_gridspec(2, 4, height_ratios=[1, 1.05], hspace=.3, wspace=.08)
for i, (im, l) in enumerate(pics):
    ax = fig.add_subplot(g[0, i]); ax.imshow(im); ax.set_xticks([]); ax.set_yticks([]); set_frame(ax, 'none'); ax.set_title(l, fontsize=10)
    if i in (0, 2): panel_letter(ax, 'ab'[i // 2], dx=-.03, dy=1.13)
ax = fig.add_subplot(g[1, :])
for i, (u, v) in enumerate(((A.iloc[0], A.iloc[2]), (H.iloc[0], H.iloc[2]), (K.iloc[1], K.iloc[4]))):
    for z, off, c, m, l in ((u, -.14, BLUE, 'o', 'listed collapses seen'), (v, .14, ORANGE, 's', 'empty slopes wrongly called a collapse')):
        ax.plot([100 * z.low95, 100 * z.high95], [i + off] * 2, color=c, lw=1.8); ax.plot(100 * z.share, i + off, m, color=c, ms=7, label=l if i == 0 else None); ax.text(100 * z.high95 + 1.2, i + off, f'{int(z["count"])} of {int(z.of)}', va='center', fontsize=10)
ax.set_yticks(range(3), ['Alaska, one interval\n(part A, the set test)', 'Alaska, 12 years at once\n(added test)', 'High Mountain Asia, 6 years\nat once (added after part B)']); ax.set_ylim(2.5, -.5); ax.set_xlim(-2, 105)
ax.set_xlabel('Share, % (bar = 95 % interval)'); ax.set_xticks(range(0, 101, 20)); ax.legend(loc='upper center', bbox_to_anchor=(.45, -.2), ncols=2); panel_letter(ax, 'c', dx=-.03, dy=1.03); save(fig, 'fig1_readers', 8.6)

# --- figure 2: part B, share with an earlier collapse and odds ratios
r = T('partB_result').set_index('result'); from statsmodels.stats.proportion import proportion_confint as ci
fig, (x, ax) = plt.subplots(1, 2, figsize=(8.6, 3.5), gridspec_kw=dict(width_ratios=[1, 1.5], wspace=.75)); m = r.iloc[0]
for i, (k, q, c, l) in enumerate(((m.cases_with_history, m.cases, BLUE, 'slopes that\ncollapsed'), (m.like_with_history, m.like, GREY, 'like slopes'))):
    lo, hi = ci(k, q, method='wilson'); x.plot([100 * lo, 100 * hi], [i, i], color=c, lw=1.8); x.plot(100 * k / q, i, 'os'[i], color=c, ms=8); x.text(100 * hi + .8, i, f'{int(k)} of {int(q)}', va='center', fontsize=10)
x.set_yticks([0, 1], ['slopes that\ncollapsed', 'like slopes']); x.set_ylim(1.6, -.6); x.set_xlim(0, 30); x.set_xlabel('Earlier collapse seen\nwithin 2 km, %'); panel_letter(x, 'a', dx=-.1, dy=1.04)
L = [('MAIN: within 2 km', 'both readers, 2 km (main)'), ('without debris-covered ice, 2 km', 'without debris-covered ice'), ('reader 1 alone, 2 km', 'reader 1 alone'), ('reader 2 alone, 2 km', 'reader 2 alone')]
for v, t in ((1, 'no difference'), (2, 'needed')): ax.axvline(v, color=GREY, lw=.9, ls='-' if v == 1 else '--', zorder=0)
for i, (k, l) in enumerate(L): q = r.loc[k]; ax.plot([q.low95, q.high95], [i, i], color=BLUE if i == 0 else GREY, lw=2.2 if i == 0 else 1.4); ax.plot(q.odds_ratio, i, 'o', color=BLUE if i == 0 else GREY, ms=8 if i == 0 else 6); ax.text(14, i, f'{q.odds_ratio:.1f} ({q.low95:.2f} to {q.high95:.1f})', va='center', fontsize=10)
ax.set_xscale('log'); ax.set_xlim(.1, 13); ax.set_xticks([.1, .2, .5, 1, 2, 5, 10], ['0.1', '0.2', '0.5', '1', '2', '5', '10']); ax.minorticks_off(); ax.set_yticks(range(4), [l for _, l in L]); ax.set_ylim(3.6, -.6)
ax.set_xlabel('Odds ratio (bar = 95 % interval)\nsolid line 1 = no difference, dashed line 2 = needed'); panel_letter(ax, 'b', dx=-.1, dy=1.04); save(fig, 'fig2_history', 8.6)

# --- figure 3: part C, year by year
y = T('partC_years'); sl = T('partC_slopes'); sl['h'] = sl.slope.str.contains('Chamar').astype(int); sl = sl.sort_values(['h', 'role'], kind='stable').reset_index(drop=True)
fig, ax = plt.subplots(figsize=(8.6, 3.7)); nm = []; cnt = {}
for i, q in sl.iterrows():
    base = 'Chamar' if q.h else 'Langtang Lirung'; cnt[base] = cnt.get(base, 0) + (q.role == 'like'); nm.append(base if q.role == 'case' else f'like slope {cnt[base]}'); u = y[y.code == q.code]
    n = u.reader1_judged.astype(int) + u.reader2_judged.astype(int)
    for v, c, hh in ((2, '#9DBAD5', None), (1, '#F3D9C6', '///'), (0, ORANGE, None)): z = u.year[n == v]; ax.bar(z, .78, .92, bottom=i - .39, color=c, hatch=hh, edgecolor=GREY if hh else c, lw=0, label={2: 'judged by both readers, no collapse seen', 1: 'one reader could not judge', 0: 'neither could judge'}[v] if i == 0 else None)
ax.set_yticks(range(len(nm)), nm); [t.set_fontweight('bold') for t, w in zip(ax.get_yticklabels(), sl.role) if w == 'case']; ax.set_ylim(7.6, -.6); ax.set_xlim(1987.2, 2025.8); ax.set_xticks(range(1990, 2026, 5)); ax.set_xlabel('Year')
ax.legend(*(lambda h, l: (h, l))(*ax.get_legend_handles_labels()), loc='upper center', bbox_to_anchor=(.45, -.17), ncols=3); save(fig, 'fig3_langtang_chamar', 8.6)
