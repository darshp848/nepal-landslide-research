import json,time,csv
from pathlib import Path
import planet
D=Path('data/planet')
a=planet.Planet()
geom=json.load(open(D/'patch.geojson'))
out=D/'month_clear.csv'
rows={r['scene']:r for r in csv.DictReader(open(out if out.exists() else D/'api_clear.csv')) if r['scene']>='20260726'}
ids=[i['id'] for i in map(json.loads,open(D/'pre.jsonl')) if i['id']>='20260726']
for attempt in range(16):
    for i in ids:
        if rows.get(i,{}).get('status')=='complete':continue
        try:
            r=a.data.get_item_coverage('PSScene',i,geom,mode='UDM2',band='clear')
        except planet.exceptions.APIError as e:
            print(i,type(e).__name__)
            if rows.get(i,{}).get('status')=='error':raise SystemExit('Repeated API error')
            r={'status':'error'}
        rows[i]=dict(scene=i,clear=r.get('clear_percent',''),status=r.get('status'))
        time.sleep(.25)
    with open(out,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['scene','clear','status']);w.writeheader();w.writerows(rows[i] for i in ids)
    n=sum(rows[i]['status']=='complete' for i in ids)
    print(n,'of',len(ids),flush=True)
    if n==len(ids):break
    time.sleep(15)
