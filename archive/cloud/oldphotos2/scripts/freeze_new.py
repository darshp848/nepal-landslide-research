"""Freeze step for oldphotos2: images, like slopes and stable patches of every case. No motion here. usage: freeze_new.py 0 1 SITE, with OP_CACHE a folder of the site's own (the frozen lib.py names its cloud-mask files by scene only, so two sites in one scene must not share a cache)"""
import sys,time,shutil,glob,os,traceback
from new_cases import *
from lib import CACHE
a,b=int(sys.argv[1]),int(sys.argv[2])
for s in (sys.argv[3:] or ORDER[a::b]):
    t=time.time()
    try:
        o=freeze.build(s); print(s,'path/row',o['path'],o['row'],'S2',o['s2_tile_orbit'],'doy',o['season_centre_doy'],{k:(len(v[0]),len(v[1])) for k,v in o['windows'].items()},'like',len(o['like']),'tol',o['like_tolerance'],'stable',len(o['stable']),{k:round(v,2) for k,v in o['stats'].items()},'s %.0f'%(time.time()-t),flush=True)
    except Exception as e: print(s,'FAILED',repr(e)[:300],flush=True); traceback.print_exc()
    shutil.rmtree(CACHE+'/bqa',ignore_errors=True)
    if shutil.disk_usage(CACHE).free<18e9: shutil.rmtree(f'{CACHE}/img/{s}',ignore_errors=True)
