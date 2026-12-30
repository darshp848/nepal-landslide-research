"""Minimal Sentinel-1 IW burst tools: annotation parsing, orbit, range-Doppler, TOPS deramp (Miranda 2014, COPE-GSEG-EOPG-TN-14-0025)."""
import json
import pathlib
import re

import numpy as np
import rasterio
from scipy.interpolate import CubicHermiteSpline
from scipy.ndimage import map_coordinates

R = pathlib.Path(".")
D = R / "data/s1slc"
C = 299792458.0
BID = {19: "019_039570_IW1", 121: "121_258660_IW3", 85: "085_180590_IW2"}


def t2s(t, t0):
    return (np.datetime64(t) - np.datetime64(t0)) / np.timedelta64(1, "ns") * 1e-9


def parse(xml, sw, burst_time):
    """Keep only what the geometry and deramp need. burst_time picks the burst nearest that UTC time."""
    t = xml.read_text(encoding="utf8", errors="replace")
    cand = [m.start() for m in re.finditer("<product>|<content>", t)]
    blk = None
    for i, a in enumerate(cand):
        b = cand[i + 1] if i + 1 < len(cand) else len(t)
        s = t[a:b]
        if "<burstList" in s and f"<swath>{sw}</swath>" in s and "<polarisation>VV</polarisation>" in s:
            blk = s
            break
    if blk is None:
        raise RuntimeError("annotation block not found")

    def one(tag, s=blk):
        return re.search(rf"<{tag}(?: [^>]*)?>(.*?)</{tag}>", s, re.S).group(1)

    orb = []
    for o in re.findall(r"<orbit>(.*?)</orbit>", one("orbitList"), re.S):
        orb.append([one("time", o)] + [float(v) for v in re.findall(r"<[xyz]>(.*?)</[xyz]>", o)])
    t0 = orb[0][0]
    fm = []
    for q in re.findall(r"<azimuthFmRate>(.*?)</azimuthFmRate>", one("azimuthFmRateList"), re.S):
        c = re.search(r"<azimuthFmRatePolynomial[^>]*>(.*?)</", q)
        co = [float(v) for v in c.group(1).split()] if c else [float(one(k, q)) for k in ("c0", "c1", "c2")]
        fm.append([t2s(one("azimuthTime", q), t0), float(one("t0", q))] + co)
    dc = []
    for q in re.findall(r"<dcEstimate>(.*?)</dcEstimate>", one("dcEstimateList"), re.S):
        dc.append([t2s(one("azimuthTime", q), t0), float(one("t0", q))] + [float(v) for v in one("dataDcPolynomial", q).split()])
    bs = []
    for q in re.findall(r"<burst>(.*?)</burst>", one("burstList"), re.S):
        fv = [int(v) for v in one("firstValidSample", q).split()]
        lv = [int(v) for v in one("lastValidSample", q).split()]
        ok = [i for i, v in enumerate(fv) if v >= 0]
        bs.append(dict(t=t2s(one("azimuthTime", q), t0), l0=ok[0], l1=ok[-1], s0=max(fv), s1=max(lv)))
    k = int(np.argmin([abs(b["t"] - t2s(burst_time, t0)) for b in bs]))
    return dict(t0=t0, orbit=[[t2s(o[0], t0)] + o[1:] for o in orb], fm=fm, dc=dc, burst=bs[k], burst_no=k,
                fs=float(one("rangeSamplingRate")), f0=float(one("radarFrequency")), tau0=float(one("slantRangeTime")),
                dta=float(one("azimuthTimeInterval")), steer=float(one("azimuthSteeringRate")), lines=int(one("linesPerBurst")),
                samples=int(one("samplesPerBurst")))


class Geo:
    def __init__(s, m):
        s.m = m
        o = np.array(m["orbit"])
        s.f = CubicHermiteSpline(o[:, 0], o[:, 1:4], o[:, 4:7])
        s.df = s.f.derivative()
        s.lam = C / m["f0"]
        s.dr = C / (2 * m["fs"])
        s.r0 = C * m["tau0"] / 2

    def rdr(s, xyz, n=10):
        """ECEF points -> (line, sample, slant range) in the full burst image."""
        g = np.linspace(s.m["burst"]["t"] - 6, s.m["burst"]["t"] + 9, 1500)
        c = xyz.reshape(-1, 3).mean(0)
        tt = np.full(xyz.shape[:-1], g[np.argmin(((s.f(g) - c) ** 2).sum(1))])
        for _ in range(n):
            v = s.df(tt)
            dt = ((xyz - s.f(tt)) * v).sum(-1) / (v * v).sum(-1)
            tt = tt + dt
            if np.abs(dt).max() < 1e-8:
                break
        r = np.sqrt(((xyz - s.f(tt)) ** 2).sum(-1))
        return (tt - s.m["burst"]["t"]) / s.m["dta"], (r - s.r0) / s.dr, r

    def ramp(s, line, samp):
        """TOPS deramp+demodulation phase (rad); multiply the SLC by exp(1j*phase) to remove the ramp."""
        m = s.m
        tau = m["tau0"] + samp / m["fs"]
        tmid = m["burst"]["t"] + m["dta"] * m["lines"] / 2
        fm = min(m["fm"], key=lambda q: abs(q[0] - tmid))
        dc = min(m["dc"], key=lambda q: abs(q[0] - tmid))
        ka = sum(c * (tau - fm[1]) ** i for i, c in enumerate(fm[2:]))
        fdc = sum(c * (tau - dc[1]) ** i for i, c in enumerate(dc[2:]))
        v = np.linalg.norm(s.df(tmid))
        ks = 2 * v / C * m["f0"] * np.radians(m["steer"])
        kt = ka * ks / (ka - ks)
        eta = (line - m["lines"] / 2) * m["dta"]
        mid = m["samples"] / 2
        taum = m["tau0"] + mid / m["fs"]
        kam = sum(c * (taum - fm[1]) ** i for i, c in enumerate(fm[2:]))
        fdm = sum(c * (taum - dc[1]) ** i for i, c in enumerate(dc[2:]))
        ref = -fdc / ka + fdm / kam
        return -np.pi * kt * (eta - ref) ** 2 - 2 * np.pi * fdc * (eta - ref)


_dem = None


def height(x, y):
    global _dem
    if _dem is None:
        ds = rasterio.open(R / "data/radar/dem30.tif")
        _dem = (ds.read(1), ~ds.transform)
    c, r = _dem[1] * (np.asarray(x, "f8"), np.asarray(y, "f8"))
    return map_coordinates(_dem[0], [np.atleast_1d(r) - 0.5, np.atleast_1d(c) - 0.5], order=1, mode="nearest")


def bursts(track):
    want = BID[track]
    out = {}
    for f in json.load(open(D / "bursts.json")):
        p = f["properties"]
        if p["burst"]["fullBurstID"] == want:
            out[p["startTime"][:10].replace("-", "")] = dict(url=p["url"], xml=p["additionalUrls"][0], t=p["burst"]["azimuthTime"].rstrip("Z"),
                                                             sw=p["burst"]["subswath"], sat=p["platform"])
    return dict(sorted(out.items()))
