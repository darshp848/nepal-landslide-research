"""Read only the needed rasters out of each finished HyP3 zip (HTTP range requests), reduce, and store:
  hyp/<pair>.npz : 80 m cells over the study box (mean phasor, mean unwrapped phase, coherence, component, valid share)
                   and a 20 m crop (wrapped phase, coherence) within 8 km of the source.
Nothing about the source is printed. Usage: 08_hyp3.py [max_pairs] [name filter]"""
import io
import json
import re
import sys
import time
import zipfile

import numpy as np
import rasterio
from rasterio.windows import from_bounds

import edl
from s1 import D

W, E, S, N, RES = 325000, 385000, 3112000, 3148000, 20
CROP = (347360, 363360, 3122000, 3138000)  # W E S N
OUT = D / "hyp"


class Http(io.RawIOBase):
    """Seekable read-only view of a remote file; one net_slot per range request."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        with edl.net_slot():
            r = edl._open(url, headers={"Range": "bytes=-262144"}, timeout=60)
        if r.status_code != 206:
            raise RuntimeError(f"{r.status_code} for range request")
        self.size = int(r.headers["Content-Range"].split("/")[1])
        self.tail0, self.tail = self.size - len(r.content), r.content

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, o, w=0):
        self.pos = o if w == 0 else self.pos + o if w == 1 else self.size + o
        return self.pos

    def grab(self, a, n):
        for k in range(5):
            try:
                with edl.net_slot():
                    r = edl._open(self.url, headers={"Range": f"bytes={a}-{a + n - 1}"}, timeout=90)
                if r.status_code == 206 and len(r.content) == n:
                    return r.content
            except edl.requests.RequestException:
                pass
        raise RuntimeError("range read failed")

    def read(self, n=-1):
        n = min(self.size - self.pos if n < 0 else n, self.size - self.pos)
        if n <= 0:
            return b""
        b = self.tail[self.pos - self.tail0:][:n] if self.pos >= self.tail0 else self.grab(self.pos, n)
        self.pos += n
        return b


def member(h, zi):
    """Fetch one zip member with a single range request."""
    head = h.grab(zi.header_offset, 30) if zi.header_offset + 30 < h.tail0 else h.tail[zi.header_offset - h.tail0:][:30]
    off = zi.header_offset + 30 + int.from_bytes(head[26:28], "little") + int.from_bytes(head[28:30], "little")
    raw = h.grab(off, zi.compress_size) if off < h.tail0 else h.tail[off - h.tail0:][:zi.compress_size]
    if zi.compress_type == zipfile.ZIP_STORED:
        return raw
    import zlib
    return zlib.decompress(raw, -15)


def raster(buf, fill=0.0):
    """Read a raster onto the study grid (integer-pixel shift only)."""
    with rasterio.MemoryFile(buf) as mf, mf.open() as ds:
        assert ds.crs.to_epsg() == 32645 and abs(ds.res[0] - RES) < 1e-6, (ds.crs, ds.res)
        w = from_bounds(W, S, E, N, ds.transform)
        a = ds.read(1, window=w.round_offsets().round_lengths(), boundless=True, fill_value=fill)
        return a, (w.col_off % 1, w.row_off % 1)


def cells(a, ok, k=4):
    s = (a.shape[0] // k, k, a.shape[1] // k, k)
    n = ok.reshape(s).sum((1, 3))
    return np.where(ok, a, 0).reshape(s).sum((1, 3)) / np.maximum(n, 1), n


def one(name, job, first):
    out = OUT / f"{name}.npz"
    if out.exists():
        return f"have {name}"
    h = Http(job["files"][0])
    z = zipfile.ZipFile(h)
    zi = {re.sub(r".*?_([a-z_]+)\.tif$", r"\1", i.filename.split("/")[-1]): i for i in z.infolist() if i.filename.endswith(".tif")}
    pick = {k: next(i for f, i in ((i.filename, i) for i in z.infolist()) if f.endswith(f"_{k}.tif")) for k in
            ("wrapped_phase", "unw_phase", "corr", "conncomp")}
    if first:
        print("members", [(i.filename.split("/")[-1], round(i.compress_size / 1e6, 1)) for i in z.infolist()], flush=True)
        t = next(i for i in z.infolist() if i.filename.endswith(".txt") and "README" not in i.filename)
        print(member(h, t).decode(errors="replace")[:1800], flush=True)
    wr, sh = raster(member(h, pick["wrapped_phase"]))
    un, _ = raster(member(h, pick["unw_phase"]))
    co, _ = raster(member(h, pick["corr"]))
    cc, _ = raster(member(h, pick["conncomp"]))
    ok = (wr != 0) & np.isfinite(wr) & (co > 0)
    e = np.exp(1j * wr)
    re_, n = cells(e.real, ok)
    im_, _ = cells(e.imag, ok)
    uok = ok & (un != 0) & np.isfinite(un)
    u, nu = cells(un, uok)
    c, _ = cells(co, ok)
    k, _ = cells((cc > 0).astype("f4"), ok)
    q = (slice((N - CROP[3]) // RES, (N - CROP[2]) // RES), slice((CROP[0] - W) // RES, (CROP[1] - W) // RES))
    d = dict(re=re_.astype("f2"), im=im_.astype("f2"), unw=u.astype("f4"), coh=c.astype("f2"), comp=k.astype("f2"),
             n=n.astype("u1"), nu=nu.astype("u1"), wr20=np.round(np.where(ok, wr, 0)[q] * 1e4).astype("i2"),
             coh20=np.round(np.where(ok, co, 0)[q] * 250).astype("u1"), shift=np.array(sh))
    tmp = out.with_suffix(".part.npz")
    np.savez_compressed(tmp, **d)
    tmp.replace(out)
    return f"{name} valid {ok.mean():.2f} pixel shift {np.round(sh, 3)} {out.stat().st_size / 1e6:.1f} MB"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    jobs = json.load(open(D / "jobs.json"))
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else 999
    flt = sys.argv[2] if len(sys.argv) > 2 else ""
    todo = [(k, v) for k, v in sorted(jobs.items(), key=lambda t: (t[0][5:9] != "2026", t[0])) if v["status"] == "SUCCEEDED" and flt in k
            and (flt or not k.startswith("T085")) and not (OUT / f"{k}.npz").exists()][:lim]
    print(len(todo), "to read")
    t0 = time.monotonic()
    for k, v in todo:  # one at a time: a MemoryError was seen with two threads while the laptop was busy
        if time.monotonic() - t0 > 100:
            print("time budget used")
            break
        try:
            print(one(k, v, first=lim <= 2), f"{time.monotonic() - t0:.0f} s", flush=True)
        except (MemoryError, RuntimeError, edl.requests.RequestException) as e:
            print("skipped for now:", k, type(e).__name__, str(e)[:100], flush=True)
            time.sleep(5)
