"""The web page: out/index.html with data.js and coast.js beside it. Opens from a folder, asks nothing of the internet."""
import json

from .model import FIELDS, REGISTRY, ROOT

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Collapses that have happened</title>
<style>
:root{--plane:#f9f9f9;--surface:#fff;--ink:#191919;--soft:#666;--line:#dedede;--land:#ececec;--rock:#257de0;--ice:#f47230;--mixed:#00b894;--other:#8a8a8a}
@media (prefers-color-scheme:dark){:root{--plane:#0b0b0b;--surface:#191919;--ink:#efefef;--soft:#9c9c9c;--line:#383838;--land:#2b2b2b;--rock:#338ced;--ice:#e76624;--mixed:#00a888;--other:#8a8a8a}}
*{box-sizing:border-box}body{margin:0;background:var(--plane);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
main{max-width:1200px;margin:auto;padding:20px}h1{font-size:24px;margin:0 0 4px}p{margin:4px 0 12px;max-width:80ch}.soft{color:var(--soft)}
form{display:flex;flex-wrap:wrap;gap:10px 14px;margin:14px 0;align-items:end}label{font-size:12px;color:var(--soft);display:grid;gap:3px}
select,input,button{font:inherit;font-size:14px;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:5px 7px;min-height:34px}
input[type=number]{width:5.6em}button{cursor:pointer}:focus-visible{outline:2px solid var(--rock);outline-offset:1px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px;margin-bottom:14px}
#map{width:100%;display:block;height:min(56vh,560px);touch-action:none;cursor:grab;border-radius:6px}
.bar{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;margin-bottom:8px}.key{display:inline-flex;align-items:center;gap:6px;font-size:13px}
#count{font-weight:600;margin-right:auto}#tip{position:fixed;pointer-events:none;background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:6px 9px;font-size:13px;max-width:300px;box-shadow:0 2px 8px #0003;display:none}
#tip b{display:block}.scroll{overflow:auto;max-height:480px}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:5px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{position:sticky;top:0;background:var(--surface);color:var(--soft);font-weight:500}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}tbody#rows tr{cursor:pointer}tbody#rows tr:hover,tbody#rows tr:focus{background:var(--land)}
#detail:empty{display:none}.none{color:var(--soft)}a{color:inherit}
</style></head><body><main>
<h1>Collapses that have happened</h1>
<p>Rock, ice and debris that fell, as told by open lists. <b>An empty area does not mean that nothing fell there</b>; mostly nobody looked. This is a record of the past,
not a hazard map, a forecast or a warning.</p>
<form id="f" onsubmit="return false">
<label>From year<input type="number" id="y0" min="1800" max="2100"></label><label>to year<input type="number" id="y1" min="1800" max="2100"></label>
<label>What fell<select id="kind"><option value="">all</option><option>rock</option><option>ice</option><option>mixed</option><option>earth</option><option value="?">not known</option></select></label>
<label>Harm<select id="harm"><option value="">all</option><option value="none">harmless</option><option>damage</option><option>injuries</option><option>deaths</option><option value="?">not known</option></select></label>
<label>Recorded by<select id="seen"><option value="">all</option><option value="seismometer">seismometer</option><option value="only">images only</option><option value="?">not known</option></select></label>
<label>Open station<select id="sta"><option value="">all</option><option value="20">within 20 km</option><option value="100">within 100 km</option><option value="0">none within 100 km</option></select></label>
<label>Place<select id="again"><option value="">all</option><option value="1">failed before</option></select></label>
<label>Warning<select id="warn"><option value="">all</option><option>given</option><option>partly</option><option>missed</option><option value="none">none given</option><option value="false">false warnings</option></select></label>
<label>Name or id<input id="q" type="search" size="14"></label><button type="button" id="clear">Clear</button></form>
<div class="card"><div class="bar"><span id="count" aria-live="polite"></span>
<span class="key"><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="var(--rock)"/></svg>rock</span>
<span class="key"><svg width="12" height="12"><path d="M6 1 11 10.5H1z" fill="var(--ice)"/></svg>ice</span>
<span class="key"><svg width="12" height="12"><path d="M1.5 1.5h9v9h-9z" fill="var(--mixed)"/></svg>mixed</span>
<span class="key"><svg width="12" height="12"><circle cx="6" cy="6" r="4" fill="none" stroke="var(--other)" stroke-width="2"/></svg>earth or not known</span>
<button type="button" id="in" aria-label="Zoom in">+</button><button type="button" id="out" aria-label="Zoom out">&minus;</button><button type="button" id="fit">Show all</button></div>
<canvas id="map" role="img" aria-label="Map of the selected collapses. The table below holds the same records."></canvas></div>
<div class="card" id="detail" tabindex="-1"></div>
<div class="card"><div class="scroll"><table><thead><tr><th>Date</th><th>Place</th><th>Fell</th><th class="n">Volume, m&sup3;</th><th>Harm</th><th>Recorded by</th><th class="n">Stations 20 / 100 km</th></tr></thead><tbody id="rows"></tbody></table></div>
<p class="soft" id="more"></p></div>
<p class="soft">Each value has its own source; choose a record to see them. &ldquo;Not known&rdquo; means nobody told us; &ldquo;none&rdquo; means somebody looked. Coastline: Natural Earth, public domain.</p>
<div id="tip"></div></main>
<script src="coast.js"></script><script src="data.js"></script>
<script>
const $=i=>document.getElementById(i),V=(r,n)=>r.fields[n].value,S=(r,n)=>r.fields[n].status;
const cv=$('map'),cx=cv.getContext('2d');let view={x:0,y:12,k:0},shown=[],chosen=null,W=0,H=0;
const year=r=>+V(r,'date_latest').slice(0,4);
for(const r of DATA){const a=V(r,'seen_by');r.images=!!a&&a.every(s=>s==='satellite_image'||s==='photo')}
function pass(r){const g=i=>$(i).value,st=(n,v)=>v==='?'?S(r,n)==='not_known':v==='none'?S(r,n)==='looked_none':V(r,n)===v;
 const f=V(r,'what')==='false_warning',w=g('warn');if(w==='false')return f;if(f)return false;
 if(g('y0')&&year(r)<+g('y0')||g('y1')&&year(r)>+g('y1'))return false;
 for(const n of['kind','harm'])if(g(n)&&!st(n,g(n)))return false;if(w&&!st('warning',w))return false;
 const s=g('seen');if(s==='?'&&V(r,'seen_by')||s==='only'&&!r.images||s==='seismometer'&&!(V(r,'seen_by')||[]).includes(s))return false;
 const t=g('sta');if(t==='20'&&!V(r,'stations_20km')||t==='100'&&!V(r,'stations_100km')||t==='0'&&S(r,'stations_100km')!=='looked_none')return false;
 if(g('again')&&!V(r,'earlier_here'))return false;const q=g('q').toLowerCase();return !q||(V(r,'name')+' '+r.id+' '+(V(r,'country')||'')).toLowerCase().includes(q)}
const PX=(lo,la)=>[W/2+(lo-view.x)*view.k,H/2-(la-view.y)*view.k*1.25];
function size(){const d=devicePixelRatio||1;W=cv.clientWidth;H=cv.clientHeight;cv.width=W*d;cv.height=H*d;cx.setTransform(d,0,0,d,0,0);if(!view.k)view.k=W/360;draw()}
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function mark(r,big){const[x,y]=PX(V(r,'lon'),V(r,'lat'));if(x<-9||y<-9||x>W+9||y>H+9)return;const k=V(r,'kind'),s=big?7:4.5;cx.beginPath();
 if(k==='ice'){cx.moveTo(x,y-s-.5);cx.lineTo(x+s+.5,y+s);cx.lineTo(x-s-.5,y+s);cx.closePath()}else if(k==='mixed')cx.rect(x-s,y-s,2*s,2*s);else cx.arc(x,y,s,0,7);
 const c=css(['rock','ice','mixed'].includes(k)?'--'+k:'--other');if(k&&k!=='earth'){cx.fillStyle=c;cx.fill();cx.strokeStyle=css('--surface');cx.lineWidth=1.5}else{cx.strokeStyle=c;cx.lineWidth=2}cx.stroke();if(big){cx.beginPath();cx.arc(x,y,12,0,7);cx.strokeStyle=css('--ink');cx.lineWidth=2;cx.stroke()}}
function draw(){cx.clearRect(0,0,W,H);cx.fillStyle=css('--land');cx.beginPath();for(const p of COAST){for(let i=0;i<p.length;i+=2){const[x,y]=PX(p[i],p[i+1]);i?cx.lineTo(x,y):cx.moveTo(x,y)}cx.closePath()}cx.fill('evenodd');for(const pass of[0,1])for(const r of shown)if(r!==chosen&&['rock','ice','mixed'].includes(V(r,'kind'))==pass)mark(r);if(chosen)mark(chosen,true)}
const fmt=v=>v==null?'?':v>=1e6?(v/1e6).toLocaleString('en',{maximumFractionDigits:2})+' million':v.toLocaleString('en');
const word=(r,n)=>S(r,n)==='looked_none'?'none':S(r,n)==='not_applicable'?'\\u2013':S(r,n)==='not_known'?'?':Array.isArray(V(r,n))?V(r,n).join(', ').replace(/_/g,' '):V(r,n);
const dates=r=>{const a=V(r,'date_earliest'),b=V(r,'date_latest');return a===b?b.replace('T',' '):(a?a:'?')+' to '+b};
function el(t,x,c){const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e}
function run(){shown=DATA.filter(pass);$('count').textContent=shown.length.toLocaleString('en')+' of '+DATA.length.toLocaleString('en')+' records';if(chosen&&!shown.includes(chosen))pick(null);
 const b=$('rows');b.textContent='';const list=[...shown].reverse();for(const r of list.slice(0,300)){const t=el('tr');t.tabIndex=0;t.append(el('td',dates(r)),el('td',V(r,'name')),el('td',word(r,'kind')),el('td',fmt(V(r,'volume_m3')),'n'),el('td',word(r,'harm')==='none'?'harmless':word(r,'harm')),el('td',word(r,'seen_by')),el('td',word(r,'stations_20km')+' / '+word(r,'stations_100km'),'n'));t.onclick=()=>pick(r,true);t.onkeydown=e=>{if(e.key==='Enter')pick(r,true)};b.append(t)}
 $('more').textContent=list.length>300?'The table shows the newest 300. Narrow the filters, or open collapses.csv for all.':'';draw()}
function pick(r,go){chosen=r;const d=$('detail');d.textContent='';if(r){d.append(el('h2',V(r,'name')));d.lastChild.style.cssText='font-size:18px;margin:0 0 6px';const s=el('div',null,'scroll'),t=el('table'),h=el('tr');h.append(el('th','Field'),el('th','Value'),el('th','Source'),el('th','Remark'));t.append(h);
 for(const n in MEANING){const f=r.fields[n];if(f.status==='not_known'&&!f.note)continue;for(const g of[f,...(f.others||[])]){const w=el('tr'),c=el('td');const a=REG[g.source];if(a){const l=el('a',a.title+(g.ref?' ('+g.ref+')':''));if(a.link.startsWith('http'))l.href=a.link;l.title=a.licence+'; '+a.credit;c.append(l)}
 const nm=el('td',g===f?n.replace(/_/g,' '):'  other value');nm.title=MEANING[n];w.append(nm,el('td',g===f?String(word(r,n)):Array.isArray(g.value)?g.value.join(', '):String(g.value)),c,el('td',g.note||'','none'));t.append(w)}}
 const gone=Object.keys(MEANING).filter(n=>S(r,n)==='not_known').map(n=>n.replace(/_/g,' '));s.append(t);d.append(s,el('p','Not known: '+(gone.join(', ')||'nothing')+'. Id: '+r.id,'soft'));if(go){view.x=V(r,'lon');view.y=V(r,'lat');view.k=Math.max(view.k,W/40);d.scrollIntoView({block:'nearest'})}}draw()}
function near(e){const b=cv.getBoundingClientRect(),mx=e.clientX-b.left,my=e.clientY-b.top;let m=null,q=196;for(const r of shown){const[x,y]=PX(V(r,'lon'),V(r,'lat')),d=(x-mx)**2+(y-my)**2;if(d<q){q=d;m=r}}return m}
let drag=null;const ptr=new Map();cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);ptr.set(e.pointerId,e);drag={x:e.clientX,y:e.clientY,vx:view.x,vy:view.y,moved:false}};
cv.onpointermove=e=>{const t=$('tip');if(ptr.size===2&&ptr.has(e.pointerId)){const o=[...ptr.values()],d0=Math.hypot(o[0].clientX-o[1].clientX,o[0].clientY-o[1].clientY);ptr.set(e.pointerId,e);const n=[...ptr.values()];zoom(Math.hypot(n[0].clientX-n[1].clientX,n[0].clientY-n[1].clientY)/(d0||1));drag.moved=true;return}
 if(drag){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.hypot(dx,dy)>4)drag.moved=true;if(drag.moved){view.x=drag.vx-dx/view.k;view.y=drag.vy+dy/view.k/1.25;draw()}ptr.set(e.pointerId,e);t.style.display='none';return}
 const r=near(e);if(!r){t.style.display='none';return}t.textContent='';t.append(el('b',dates(r)),el('span',V(r,'name')+', '+(word(r,'kind')==='?'?'kind not known':word(r,'kind'))+', '+(V(r,'volume_m3')?fmt(V(r,'volume_m3'))+' m\\u00b3':'volume not known')));t.style.display='block';t.style.left=Math.min(e.clientX+14,innerWidth-310)+'px';t.style.top=e.clientY+14+'px'};
cv.onpointerup=cv.onpointercancel=e=>{ptr.delete(e.pointerId);if(drag&&!drag.moved&&e.type==='pointerup')pick(near(e));if(!ptr.size)drag=null};cv.onpointerleave=()=>$('tip').style.display='none';
function zoom(f,e){const k=Math.min(Math.max(view.k*f,W/400),W/.05);if(e){const b=cv.getBoundingClientRect(),dx=e.clientX-b.left-W/2,dy=e.clientY-b.top-H/2;view.x+=dx/view.k-dx/k;view.y-=(dy/view.k-dy/k)/1.25}view.k=k;draw()}
cv.addEventListener('wheel',e=>{e.preventDefault();zoom(e.deltaY<0?1.25:.8,e)},{passive:false});$('in').onclick=()=>zoom(1.6);$('out').onclick=()=>zoom(.625);
$('fit').onclick=()=>{if(!shown.length)return;const a=shown.map(r=>V(r,'lon')),b=shown.map(r=>V(r,'lat')),x0=Math.min(...a),x1=Math.max(...a),y0=Math.min(...b),y1=Math.max(...b);view={x:(x0+x1)/2,y:(y0+y1)/2,k:Math.min(W/Math.max(x1-x0,.5)*.9,H/Math.max(y1-y0,.4)/1.25*.9)};draw()};
$('f').addEventListener('input',run);$('clear').onclick=()=>{$('f').reset();run()};addEventListener('resize',size);matchMedia('(prefers-color-scheme:dark)').addEventListener('change',draw);run();size();
</script></body></html>
"""


def write(recs, out):
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (out / "index.html").write_text(PAGE, encoding="utf-8")
    (out / "coast.js").write_text("const COAST=" + (ROOT / "sources" / "coastline.json").read_text() + ";\n")
    (out / "data.js").write_text("const REG=" + dump(REGISTRY) + ";\nconst MEANING=" + dump({n: f[2] for n, f in FIELDS.items()})
                                 + ";\nconst DATA=[\n" + ",\n".join(dump(r) for r in recs) + "\n];\n", encoding="utf-8")
