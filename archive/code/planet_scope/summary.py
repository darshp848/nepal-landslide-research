from pathlib import Path
import csv,json
D=Path('data/planet')
def load(name):
    return list(csv.DictReader(open(D/(name+'.csv'),encoding='utf-8-sig'))) if (D/(name+'.csv')).exists() else []
obs=sorted(load('api_clear'),key=lambda r:r['scene'])
meta={f['id']:f['properties'] for key in ('2024','pre') for f in map(json.loads,open(D/(key+'.jsonl')))}
n=sum(len(json.load(open(D/(f.stem+'.json')))['products'][0]['item_ids']) for f in D.glob('*.verified'))
def date(d):return f'{d[6:8]} {dict(zip(["06","08"],["Jun","Aug"]))[d[4:6]]} {d[:4]}'
quality={r["date"]:r["clear"] for r in load("quality")}
h=['<h2>Clear ground inside the radar patch</h2><p>Planet’s UDM2 mask separates clear ground from snow or ice, cloud, shadow and haze. The API result and direct count from the downloaded mask cover the same irregular patch. The two differ by up to six percentage points. The tracking test uses the local mask on the delivered 3 m grid.</p><div class=scroll><table><tr><th>Observation</th><th>Quality</th><th>View angle</th><th>Whole scene cloud</th><th>API clear</th><th>Local clear</th></tr>']
for r in obs:
    i=r['scene']; q=meta[i]
    h.append(f"""<tr><td>{date(i)}</td><td>{q['quality_category']}</td><td>{q['view_angle']}°</td><td>{q['cloud_cover']:.0%}</td><td>{r['clear']}%</td><td><b>{quality.get(i[:8],'–')}%</b></td></tr>""")
h.append(f'</table></div><p><small>Three orders of 3 × 3 km clips · {n} clips verified by SHA-256 · <a href="api_clear.csv">Mask query results</a></small></p>')
rows=load('offsets')
if rows:
    h.append('''<h2>Can these images resolve the proposed movement?</h2>
    <p>Each row describes the later view relative to the earlier one, in metres on the map. The control column gives the 95th percentile of apparent displacement of individual background windows after subtracting their median shift. It is an empirical comparison, not a confidence interval for the target. A dash means too few windows passed.</p>
    <div class=scroll><table><tr><th>Pair</th><th>Clear in both</th><th>Target / control windows</th><th>East (m)</th><th>North (m)</th><th>Controls P95 (m)</th></tr>''')
    for r in rows:
        h.append(f"""<tr><td>{date(r['start'])[:6]} – {date(r['end'])}</td><td>{r['clear_pct']}%</td><td>{r['target']} / {r['controls']}</td><td>{r['east'] or '—'}</td><td>{r['north'] or '—'}</td><td>{r['spread'] or '—'}</td></tr>""")
    h.append("""</table></div><p>Compare the direction and size across pairs. The target lies on a steep face. Different viewing angles turn elevation errors into apparent horizontal motion. The background windows differ in steepness and altitude, and may also move. This test cannot isolate a sub-metre precursor.</p>
    <details><summary>Method and data</summary>
    <p>3 m orthorectified red band, UTM 45N. Non-overlapping 144 m squares with at least 30% of the square in the radar target, or at least 97% outside a 99 m scar buffer and a 21 m glacier buffer. Only pixels within each mask contribute. At least 75% of the masked pixels must be clear and unflagged on both nominal grids. The fixed mask is not warped with each lag.</p>
    <p>Band-pass texture, normalized cross-correlation within ±18 m, a parabolic peak fit and a 0.70 correlation cut. Boundary peaks are excluded. Report the target median minus the background median when at least three target and eight control windows remain. No correction for residual topographic parallax. This is exploratory and the windows share image errors.</p>
    <p><a href="quality.csv">Local quality masks</a> · <a href="offsets.csv">Pair results</a> · <a href="windows.csv">All measured windows</a></p></details>""")
(D/'results.html').write_text(''.join(h),encoding='utf8')
