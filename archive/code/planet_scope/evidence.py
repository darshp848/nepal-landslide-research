from pathlib import Path
import csv,html
D=Path('data/planet')
read=lambda key:list(csv.DictReader(open(D/(key+'.csv'),encoding='utf-8-sig')))
refs=read('references')[:3]
assert [i['method'] for i in refs]==['all','nearest12','plane']
assert [round(float(r['east']),2) for r in refs]==[-.64,-.59,.35]
cells=read('windows')
h=['''<h2>Why the direction changes</h2>
<p><b>These images do not independently resolve the NISAR signal.</b> Across the four usable target windows on 12–25 August, the median apparent shift before correction was 1.70 m west and 3.07 m south. Nearby terrain also appears to shift. The result depends on how that background is removed.</p>
<section><article>
<svg viewBox="0 0 440 350" aria-label="East-west offset by location before correction, north up">
<rect width="440" height="350" fill="#182733"/><g style="font:12px system-ui" fill="#d4e0e9">
<text x="18" y="24">Raw east–west offsets · 12–25 Aug</text><text x="393" y="25">N ↑</text>
<rect x="70" y="36" width="270" height="270" stroke="#52626c" fill="#13202c"/>''']
for r in cells:
    if (r['start'],r['end'])!=('20260812','20260825') or float(r['ncc'])<.70:continue
    x=70+270*(float(r['x'])-354060)/2880
    y=36+270*(3131541-float(r['y']))/2880
    v=float(r['east'])
    col='#f5af62' if v<0 else '#79e7d8'
    if r['kind']=='target':h.append(f'<rect x="{x-6.4}" y="{y-6.4}" width="12.8" height="12.8" fill="none" stroke="white"/>')
    h.append(f'<circle cx="{x}" cy="{y}" r="{min(5.5,1.6+1.6*abs(v))}" fill="{col}"><title>{r["kind"]} · {v:+.2f} m east</title></circle>')
h.append('''<text x="22" y="330" fill="#f5af62">● West</text><text x="90" y="330" fill="#79e7d8">● East</text><text x="151" y="330">□ Target</text><text x="242" y="330">Larger dot = larger shift</text></g></svg>
</article><article>
<svg viewBox="0 0 440 350" aria-label="Target offset compared with absolute background offsets">
<rect width="440" height="350" fill="#182733"/><g style="font:12px system-ui" fill="#d4e0e9"><text x="18" y="24">After correction · west ← metres → east</text>
<path d="M220 41 V280" stroke="#748995" stroke-dasharray="4 3"/>''')
for j,r in enumerate(refs):
    y=90+76*j
    x=220+float(r['east'])*85
    w=float(r['p95_abs_east'])*85
    label=['All 46 references','Nearest 12 references','Spatial trend'][j]
    h.append(f'<text x="18" y="{y-24}">{label}</text><text x="420" y="{y-24}" text-anchor="end">{float(r["east"]):+.2f} m</text><path d="M{220-w} {y} H{220+w}" stroke="#506e83" stroke-width="9" stroke-linecap="round"/><circle cx="{x}" cy="{y}" r="7" fill="#fbe6aa"/>')
for k in range(-2,3):h.append(f'<text x="{220+85*k}" y="294" text-anchor="middle">{k}</text>')
h.append('''<text x="18" y="330" fill="#fbe6aa">● Target</text><text x="103" y="330">━ ±95th percentile of absolute control offsets</text></g></svg></article></section>
<p>The missing background to the southeast makes a spatial correction uncertain. A single median leaves a 64 cm westward residual. The nearest 12 controls give 59 cm west. Subtracting a fitted spatial trend gives 35 cm east. The sign change shows sensitivity to method. None of these is a reliable measurement of true movement.</p>
<p>To compare like-sized groups, each background window was grouped with its three nearest neighbors, then those four were held out of the correction. Of 39 distinct groups, 15 appeared to move at least as far west as the target with the single median correction. Groups overlap and have different terrain, so this count is descriptive. The spatial model fits east and north offsets to map coordinates separately using a robust linear fit. <a href="references.csv">Reference checks</a></p>
<p><b>23 August is visually useful but lacks a reliable reference.</b> Neither pair using that date retained any background windows under the same filters. A three-date movement history cannot be recovered here.</p>''')
(D/'evidence.html').write_text(''.join(h),encoding='utf8')
