# Landsat scenes a year (30 m sensors) over each surveyed area, May-September, from the open USGS STAC catalogue.
# "usable" = land cloud cover <= 50 %. Counted as scene x date records whose footprint meets the area.
import urllib.request, json, time, os, collections, csv
AREA = dict(STE=[-141.42, 59.87, -139.27, 60.35], GLBA=[-137.96, 58.21, -136.03, 59.06],
            CHU=[-148.62, 60.78, -146.48, 61.52], HMA=[71.5, 33.7, 79.5, 39.8])
OUT = './work/packet/grids/landsat_counts.csv'
def post(d):
    for k in range(6):
        try:
            q = urllib.request.Request('https://landsatlook.usgs.gov/stac-server/search', data=json.dumps(d).encode(), headers={'Content-Type': 'application/json'})
            return json.loads(urllib.request.urlopen(q, timeout=90).read())
        except Exception as e: err = e; time.sleep(4*(k+1))
    raise err
rows = []
F = {'include': ['id', 'properties.datetime', 'properties.eo:cloud_cover', 'properties.landsat:cloud_cover_land'], 'exclude': ['links', 'assets', 'geometry', 'stac_extensions']}
def scenes(b, y):
    out = {}
    for m0, m1 in (('05-01', '06-15'), ('06-16', '07-31'), ('08-01', '09-15'), ('09-16', '09-30')):
        d = post(dict(collections=['landsat-c2l1'], bbox=b, datetime=f'{y}-{m0}T00:00:00Z/{y}-{m1}T23:59:59Z', limit=1000, fields=F))
        if d['numberReturned'] < d['numberMatched']: raise RuntimeError(f"{y} {d['numberMatched']}")
        for f in d['features']:
            if f['id'][:4] in ('LT04', 'LT05', 'LE07', 'LC08', 'LC09', 'LO08'):
                c = f['properties'].get('landsat:cloud_cover_land'); c = f['properties'].get('eo:cloud_cover') if c is None or c < 0 else c
                out['_'.join(f['id'].split('_')[i] for i in (0, 2, 3))] = c
    return list(out.values())
for r, b in AREA.items():
    for y in range(1984, 2025):
        c = scenes(b, y); rows.append([r, y, len(c), sum(x is not None and x <= 50 for x in c), sum(x is not None and x <= 20 for x in c)])
    print(r, [x[3] for x in rows if x[0] == r], flush=True)
    csv.writer(open(OUT, 'w', newline='')).writerows([['region', 'year', 'all', 'usable', 'clear']]+rows)
