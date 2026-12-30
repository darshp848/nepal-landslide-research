"""Obtain one 20 m Sentinel-2 classification chip for the cross-sensor spatial mask."""
import check
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
# Site, day and candidate tie break as in the cloud scan.
check.params['datetime']='2026-08-12T00:00:00Z/2026-08-12T23:59:59Z'
import s2_extract as a
check.params['datetime']='2026-08-12T00:00:00Z/2026-08-12T23:59:59Z'
items=[(c,i['id'],i) for _,d,c,i in check.catalog() if i['id'].split('_')[1]=='45RUM']
cloud,name,item=min(items);print(name,cloud)
orig=a.rasterio.io.MemoryFile
regions=a.measure(item)
print(regions)


