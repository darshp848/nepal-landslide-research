"""Measure an authorized local GUNW file without storing any imagery in the repository.
Select the first published qualifying granule under protocol.txt before running this.
Requires h5py, numpy, pyproj and Shapely >=2.1. Run on a separate copy for replication.
"""
import datetime as dt
from pathlib import Path
import tempfile
import sys
import csv
import h5py
import numpy as np
from pyproj import Transformer
import monitor
import score


def chip(h, path):
    b = h['science/LSAR/GUNW/grids/frequencyA']
    w = b['wrappedInterferogram/HH']
    crs = int(w['projection'][()])
    x, y = w['xCoordinates'][:], w['yCoordinates'][:]
    cx, cy = Transformer.from_crs(32645, crs, always_xy=True).transform(310600, 3176360)
    cols, rows = np.flatnonzero(abs(x-cx) < 1000), np.flatnonzero(abs(y-cy) < 1000)
    if min(len(cols),len(rows)) < 99:
        raise ValueError('Incomplete area')
    roi = np.s_[rows.min():rows.max()+1,cols.min():cols.max()+1]
    np.savez(path, wl=299792458.0/float(b['centerFrequency'][()]), epsg=crs,
             x=x[cols], y=y[rows], z=w['wrappedInterferogram'][roi],
             cc=w['coherenceMagnitude'][roi])


def ingest(source):
    score.verify()
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    fields = source.stem.split('_')
    if source.suffix!='.h5' or len(fields)<17:
        raise ValueError('Use the original NASA product filename')
    key = (fields[5], *[dt.date.fromisoformat(fields[i][:8]).isoformat() for i in (11,13)])
    if key not in {score.key(v) for v in score.read('predictions.csv')} or key[-1] > today:
        raise ValueError('Outside the elapsed registered intervals')
    old = monitor.check_records(monitor.ROOT/'observations.csv',today)
    if key in old:
        raise ValueError('Already measured')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'data.npz'
        with h5py.File(source,'r') as h:
            chip(h,path)
        v = dict(track=key[0],start_utc=key[1],end_utc=key[2],granule=source.stem,**score.measure(path))
        ledger = Path(tmp)/'ledger.csv'
        with ledger.open('w',newline='') as fp:
            w=csv.DictWriter(fp,fieldnames=monitor.FIELDS)
            w.writeheader()
            w.writerows([*old.values(),v])
        monitor.update(ledger)


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('python ingest.py PATH_TO_GUNW.h5')
    ingest(Path(sys.argv[1]))

