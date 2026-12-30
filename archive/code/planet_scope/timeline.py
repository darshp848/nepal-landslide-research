import csv,datetime
from pathlib import Path
D=Path('data/planet')
rows=sorted((r for r in csv.DictReader(open(D/'pre_prior.csv')) if r['id']>='20260726'),key=lambda x:x['id'])
cov={r['scene']:int(r['clear']) for r in csv.DictReader(open(D/'month_clear.csv')) if r['status']=='complete'}
assert len(rows)==len(cov)==30 and sum(v==0 for v in cov.values())==27
h=['''<h2>The month before failure</h2>
<p>Thirty observations intersect the target between 26 July and 25 August. These thumbnails show why daily satellite passes do not guarantee a usable daily view. Planet classified 0% of the patch as clear in 27 of 30 observations. Only 12, 23 and 25 August had any reported clear fraction. The dates and times are UTC. Multiple frames from a pass can overlap.</p>
<style>.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(95px,1fr));gap:6px;margin:1em 0}.strip div{border:1px solid #364856;padding:4px;font-size:11px}.strip .high{border-color:#72fff8;color:#72fff8}.strip svg{margin:4px 0}.strip img{width:100%;display:block}</style>
<div class="strip">''']
for r in rows:
    i=r['id']
    t=datetime.datetime.strptime(i[:13],'%Y%m%d_%H%M')
    cl='high' if i[:8] in ('20260812','20260823','20260825') else 'other'
    h.append(f"""<div class="{cl}" title="{i}">{t:%d %b · %H:%M}<svg viewBox="65 167 100 89" aria-label="{i}"><image width="256" height="256" href="preview/{i}.png"/></svg>{cov[i]}% clear</div>""")
h.append("""</div><p>Using 15 August 2024 as the reference puts 25 August 2026 (0.94), 12 August (0.93) and 23 August (0.90) first again. The next best match in the full 2026 search is 0.55. This is a texture correlation, not a probability of failure. A zero can mean a featureless or incomplete image. <a href="pre_prior.csv">Reference check</a> · <a href="month_clear.csv">All 30 mask queries</a></p>""")
(D/'timeline.html').write_text(''.join(h),encoding='utf8')
