"""List the Umbra post-event scenes: which contain the failed slope, their view geometry and predicted layover/shadow there."""
import json,re,urllib.request
B="https://umbra-open-data-catalog.s3.amazonaws.com/"
s=urllib.request.urlopen(B+"?list-type=2&max-keys=1000&prefix=sar-data/tasks/Nepal-Disaster-Coverage_September-2026/",timeout=60).read().decode()
for k in re.findall(r"<Key>(.*?)</Key>",s):
    if not k.endswith(".stac.v2.json"): continue
    j=json.loads(urllib.request.urlopen(B+k,timeout=60).read()); p=j["properties"]
    b=j["bbox"]; h=b[0]<85.525<b[2] and b[1]<28.288<b[3]
    print(k.split("/")[-2],"covers" if h else "no",[round(x,3) for x in b],{q:v for q,v in p.items() if re.search("incid|azim|grazing|squint|observ|orbit_state|resolution|look",q)})
