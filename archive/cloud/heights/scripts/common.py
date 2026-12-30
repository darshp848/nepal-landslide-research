"""Shared settings, readers and helpers for the heights task (open data only, no login)."""
import os, io, json, zipfile, glob, time, math, hashlib, sys
CA='/root/.ccr/ca-bundle.crt'
if os.path.exists(CA):
    for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE','SSL_CERT_FILE','REQUESTS_CA_BUNDLE']: os.environ[k]=CA
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',AWS_NO_SIGN_REQUEST='YES',GDAL_HTTP_MAX_RETRY='6',
    GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_CACHEMAX='256',GDAL_HTTP_MULTIPLEX='YES',GDAL_NUM_THREADS='2')
import numpy as np, requests, shapefile
import shapely, shapely.geometry as sg, shapely.ops as so
from pyproj import Transformer, CRS
WORK=os.environ.get('HEIGHTS_WORK','/root/claude-science-work/claude-042486f3/.cache/')
RES=os.environ.get('HEIGHTS_RES','./work/results/')
PKT='./work/packet/'
INV=WORK+'inv/'
STAC='https://stac.pgc.umn.edu/api/v1/search'; COLL='arcticdem-strips-s2s041-2m'
PS=3413  # ArcticDEM native grid
_t={}
def tf(a,b):
    if (a,b) not in _t: _t[(a,b)]=Transformer.from_crs(a,b,always_xy=True)
    return _t[(a,b)]
def reproj(g,a,b): return so.transform(tf(a,b).transform,g)
def shp(z,name=None,enc='utf-8'):
    zf=zipfile.ZipFile(z)
    n=[x for x in zf.namelist() if x.lower().endswith('.shp') and '__MACOSX' not in x and (name is None or name in x)][0][:-4]
    g=lambda e: io.BytesIO(zf.read(n+e))
    r=shapefile.Reader(shp=g('.shp'),dbf=g('.dbf'),shx=g('.shx'),encoding=enc,encodingErrors='replace')
    return r, CRS.from_wkt(zf.read(n+'.prj').decode()) 
def ps_scale(lat):
    """true metres per projected metre is 1/k; k = scale factor of EPSG:3413 at this latitude"""
    from pyproj import Proj
    return Proj(3413).get_factors(-45,lat).meridional_scale
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def parts(prefix):
    """join the shard files written by parallel runs"""
    d={}
    for p in sorted(glob.glob(WORK+prefix+'_part*.json')): d.update(json.load(open(p)))
    return d
