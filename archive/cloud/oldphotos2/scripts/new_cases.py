"""Puts the oldphotos2 cases into the first run's own dictionaries, so that its frozen freeze.py and measure.py run on them unchanged.
Two things differ from the first run, both asked for by TASK.md: the case list, and P2 = ten to twenty years before each failure."""
import sites,freeze,json,shapely,os
PKN=os.environ['OP_PACKET']; ALL=json.load(open(PKN+'/cases_all.json')); NEW={k:c for k,c in ALL.items() if not c['excluded']}
sites.GEOM.clear(); sites.FAIL.clear(); sites.VOL.clear()
for k,c in NEW.items(): sites.GEOM[k]=shapely.geometry.shape(c['geometry']); sites.FAIL[k]=c['failure_utc'].replace('-',''); sites.VOL[k]=c['volume_m3']
# like slopes must not sit on another listed failure (the frozen "keep clear" list, filled with the other outlines within 0.6 degrees)
for k in NEW: sites.RUN_OUT[k]=[shapely.geometry.shape(c['geometry']) for j,c in ALL.items() if j!=k and shapely.Point(c['centre']).distance(shapely.Point(NEW[k]['centre']))<.6]
def windows(s):
    end=freeze.day_before(sites.FAIL[s]); return {'W10':(['LE07','LC08','S2'],end-100000,end,6),'P2':(['LT05','LE07'],end-200000,end-100000,6)}
freeze.windows=windows
import numpy as np
ORDER=[sorted(k for k in NEW if not NEW[k]['earthquake'])[i] for i in np.random.default_rng(20261224).permutation(sum(not c['earthquake'] for c in NEW.values()))]+sorted(k for k in NEW if NEW[k]['earthquake'])
