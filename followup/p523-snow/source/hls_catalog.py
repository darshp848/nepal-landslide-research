from pathlib import Path
import requests,json
from urllib.parse import urlparse
D=Path(__file__).resolve().parent
r=requests.get("https://cmr.earthdata.nasa.gov/search/granules.umm_json",params=dict(short_name='HLSL30',version='2.0',point="85.06045,28.70111",page_size=500,temporal="2025-11-24T00:00:00Z,2026-12-29T23:59:59Z"),timeout=45)
print(r.status_code);r.raise_for_status()
z=r.json()['items'];print(len(z));out={}
for i in z:
 u=i['umm'];key=u['GranuleUR']
 if '45RUM' not in key:continue
 paths={j['URL'].split('.')[-2]:j['URL'] for j in u['RelatedUrls'] if j['URL'].startswith('https://') and j['URL'].endswith('.tif') and '?' not in j['URL']}
 out[key]=paths
print(len(out))
if out:
 key=next(iter(out));print(key,list(out[key].keys()),{urlparse(v).hostname for v in out[key].values()})
 (D/'hls_sources.json').write_text(json.dumps(out))

