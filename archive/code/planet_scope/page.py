"""Generate a local research viewer. Keep all Planet assets outside version control."""
from pathlib import Path
import json, csv, math, datetime
from shapely.geometry import shape
D=Path('data/planet')
def path(k):
    geom=shape(json.load(open(D/(k+'.geojson')))).simplify(.000029)
    def xy(x,y):
        return '%.2f %.2f'%(((x+180)*32768/360-24168)*256,((1-math.asinh(math.tan(math.radians(y)))/math.pi)*16384-13697)*256)
    return ''.join('M'+'L'.join(xy(*p) for p in g.exterior.coords)+'Z' for g in getattr(geom,'geoms',[geom]))
ids=sorted(set(f.name[:-16] for f in (D/'detail').glob('*.png')))
meta={j['id']:j['properties'] for year in ['2024','2025','pre','post'] for j in map(json.loads,open(D/(year+'.jsonl')))}
scenes=[]
for i in ids:
    m=meta[i]
    date=datetime.datetime.strptime(i[:8],'%Y%m%d')
    scenes.append([i,date.strftime('%d %b %Y'),m['acquired'][11:19],m['quality_category'],round(100*m['cloud_cover']),m['view_angle'],m['satellite_azimuth']])
print(len(ids),ids)
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Langtang Lirung | PlanetScope image review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101820;color:#e9eff3;font:16px/1.52 system-ui}main{width:min(1100px,94vw);margin:3em auto}h1,h2,p{margin:.45em 0}h1{font-size:clamp(28px,4vw,45px);line-height:1.12;letter-spacing:-.04em}h2{font-size:23px;margin-top:1.25em}p{max-width:88ch;color:#c5d0d8}b,strong{color:#fff}small,.meta{color:#aebdca;font-size:13px}header{color:#73dfd4;letter-spacing:2px;font-size:12px;font-weight:700}section{display:grid;grid-template-columns:1fr 1fr;gap:14px}article{min-width:0}button,select{font:inherit;font-size:14px;color:white;background:#223340;border:1px solid #496270;border-radius:5px;padding:.55em .8em;cursor:pointer}button:hover,button:focus{background:#2e5261}select{width:100%;margin:6px 0}nav{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:1.35em 0 .45em}svg{width:100%;display:block;background:#263544}label{font-size:14px}aside{margin-top:1em;padding:12px 16px;background:#192932;border-left:3px solid #6cd9cf}table{font-size:14px;border-collapse:collapse;text-align:right;width:100%}td,th{padding:9px 6px;border-bottom:1px solid #304250}th:first-child,td:first-child{text-align:left}a{color:#7ee6d4}.scroll{overflow:auto}footer{border-top:1px solid #3b5059;margin-top:2em;padding-top:1em;font-size:13px;color:#c2d3dd}.meta{overflow-wrap:anywhere} @media(max-width:660px){section{grid-template-columns:1fr}main{margin:1.4em auto}}
</style>
<main><header>NEPAL &nbsp; / &nbsp; 28.28724° N &nbsp; 85.52784° E &nbsp; / &nbsp; RESEARCH ONLY</header>
<h1>Langtang Lirung before the collapse</h1>
<p><strong>The apparent shift changes direction with the alignment method.</strong> PlanetScope caught the slope on <strong>25 August 2026 at 05:00 UTC</strong>, about 21 hours 52 minutes before the recorded collapse. The 23 August scene also shows the slope despite 82% cloud across the full scene.</p>
<p><a href="regional/index.html">Follow-up · Terrain tests and the 195-slope gallery →</a></p><nav><button onclick="pair(6,8)">12 vs 25 Aug</button><button onclick="pair(7,8)">Final two views</button><button onclick="pair(8,9)">Before and after</button><button onclick="pair(0,1)">2024 comparison</button>
<label style="color:#72fff8"><input type=checkbox id=patch checked> Radar patch</label><label style="color:#ffd783"><input type=checkbox id=scar checked> Failure outline</label><label><input type=checkbox id=zoom> Enlarge patch</label></nav>
<section><article id=a></article><article id=b></article></section>
<script>
const scenes=SCENES, layers=['PATCH','SCAR'];
function render(id,k){
let box=document.getElementById(id),[item,date,time,q,c,v,az]=scenes[k];
let imgs=[0,1,2,3].map(j=>`<image x="${256*(j%2)}" y="${256*Math.floor(j/2)}" width="256" height="256" href="detail/${item}_${24168+j%2}_${13697+Math.floor(j/2)}.png"/>`).join('');
let lines=layers.map((d,j)=>document.getElementById(j?'scar':'patch').checked?`<path d="${d}" fill="none" stroke="${j?'#ffd783':'#72fff8'}" stroke-width="1.8" vector-effect="non-scaling-stroke"/>`:'').join('');
box.innerHTML=`<select aria-label="Observation ${id}" onchange="render('${id}',Number(this.value))">${scenes.map((r,j)=>'<option value="'+j+'" '+(j===k?'selected':'')+'>'+r[1]+' · '+r[2]+' UTC</option>').join('')}</select><svg role="img" aria-label="PlanetScope on ${date}, north up" viewBox="${document.getElementById('zoom').checked?'115 64 245 245':'27 6 405 405'}">${imgs+lines}</svg><div class=meta>${q.toUpperCase()} · ${c}% scene cloud · ${v}° view · ${az}° azimuth<br>${item}</div>`;
}
function pair(a,b){render('a',a);render('b',b)}
document.querySelectorAll('input').forEach(e=>e.onchange=()=>pair(...[...document.querySelectorAll('select')].map(s=>+s.value)));
pair(6,8);
</script>
<small>North up · Same map coordinates in both panels · Display tiles only · Imagery © Planet Labs PBC 2024–2026</small>
<aside>The cyan outline follows the original 0.083 km² NISAR patch. The gold outline was drawn after the collapse. Differences in view angle, shadows, snow and terrain correction can move features in these previews. Use the panels to inspect coverage and surface changes only.</aside>
RESULTS
<h2>What the archive adds</h2>
<p>Of 116 PlanetScope scenes on 84 dates from 1 May through 25 August 2026, 107 cover the full radar patch. Only 43 of the 116 carry standard quality. Local texture on 12 and 23 August most closely matches 25 August. Both 23 and 25 August carry Planet’s test label. The 7 August view has partial cloud and the June view has extensive snow.</p>
<p>The radar comparison ran from 26 July to 19 August. The images cannot rule out movement before 12 August. Acquisition time alone does not establish warning time. A change in radar range also includes vertical movement, while optical tracking sees map-plane changes.</p>
<h2>How the views were selected</h2>
<p>One map tile per scene was sampled over the radar footprint. The ranking compares fine texture against 25 August while allowing a one-pixel offset in each direction. It screens for visibility and depends on the chosen reference image. Another 75 scenes from 5 August through 5 September in 2024 and 2025 supplied seasonal comparisons. Seven low-cloud, standard-quality scenes after the event were checked for context.</p>
<p><a href="pre_rank.csv">2026 scene scores</a> · <a href="2024_rank.csv">2024</a> · <a href="2025_rank.csv">2025</a> · <a href="patch.geojson">Radar footprint</a> · <a href="clip.geojson">Clip area</a></p>
<footer>Local, noncommercial research use. Keep the imagery private. Source data supplied by Planet Labs PBC. Acquisition times come from Planet metadata. The project places the collapse at 02:52:10 UTC on 26 August 2026. Radar target from the Nepal EWS project. No operational warning or hazard assessment.</footer></main></html>"""
assert [i[:8] for i in ids]==['20240815','20240831','20250815','20260616','20260704','20260807','20260812','20260823','20260825','20260929']
extra=D/'results.html'
(D/'index.html').write_text(page.replace('SCENES',json.dumps(scenes)).replace('PATCH',path('patch')).replace('SCAR',path('scar')).replace('<h2>How the views', (D/'timeline.html').read_text(encoding='utf8')+'<h2>How the views').replace('RESULTS',(D/'evidence.html').read_text(encoding='utf8')+extra.read_text(encoding='utf-8-sig')),encoding='utf-8')


