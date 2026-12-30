"""Turns hourly picture bursts into: how much each zone moved, how sure, how much could be seen."""
import json
import os
import pickle
import warnings

import cv2
import numpy as np

from .match import Spectral, ncc_match, optical_match

DEFAULTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "settings.json")))
HOUR = 1.0


class Layout:
    """Where to look. xy: patch centres in the start picture; zone: number of the watched zone, -1 for still rock;
    dist: rough distance of each patch in metres; cm: centimetres a pixel in each zone."""

    def __init__(self, xy, zone, dist, pix_rad, size):
        self.xy, self.zone, self.dist = np.asarray(xy, float), np.asarray(zone), np.asarray(dist, float)
        self.pix_rad, self.size = pix_rad, size
        self.nz = int(self.zone.max()) + 1
        self.cm = np.array([self.dist[self.zone == z].mean() * pix_rad * 100 for z in range(self.nz)])


def grid_layout(size=(4056, 3040), box=(1000, 700, 3000, 2200), nx=6, ny=5, per_zone=9, margin=150, n_ref=64,
                dist=lambda x, y: np.full(np.shape(x), 3000.0), pix_rad=3.1e-5):
    """Zones side by side in the watched box, still rock all around it."""
    W, H = size
    x0, y0, x1, y1 = box
    k = int(round(per_zone ** 0.5))
    gx = x0 + (np.arange(nx * k) + 0.5) * (x1 - x0) / (nx * k)
    gy = y0 + (np.arange(ny * k) + 0.5) * (y1 - y0) / (ny * k)
    X, Y = np.meshgrid(gx, gy)
    z = (Y - y0) // ((y1 - y0) / ny) * nx + (X - x0) // ((x1 - x0) / nx)
    xy, zone = [np.c_[X.ravel(), Y.ravel()]], [z.ravel().astype(int)]
    step = 100
    rx, ry = np.meshgrid(np.arange(100, W - 99, step), np.arange(100, H - 99, step))
    out = (rx < x0 - margin) | (rx > x1 + margin) | (ry < y0 - margin) | (ry > y1 + margin)
    r = np.c_[rx[out], ry[out]]
    r = r[np.random.default_rng(0).permutation(len(r))]
    # spread evenly: keep the point farthest from those already kept
    keep = [0]
    d = np.hypot(*(r - r[0]).T)
    while len(keep) < min(n_ref, len(r)):
        j = int(d.argmax()); keep.append(j); d = np.minimum(d, np.hypot(*(r - r[j]).T))
    xy.append(r[keep]); zone.append(np.full(len(keep), -1))
    xy = np.vstack(xy)
    return Layout(xy, np.concatenate(zone), dist(xy[:, 0], xy[:, 1]), pix_rad, size)


class Files:
    """A burst of picture files, or arrays, with the same calls as sim.Picture."""

    def __init__(self, frames):
        self.im = [cv2.imread(f, cv2.IMREAD_GRAYSCALE) if isinstance(f, str) else f for f in frames]
        self.im = [i for i in self.im if i is not None]
        self.n = len(self.im)

    def crop(self, i, x0, y0, n):
        return self.im[i][y0:y0 + n, x0:x0 + n]

    def thumb(self):
        a = self.im[0]
        return cv2.resize(a[:a.shape[0] // 8 * 8, :a.shape[1] // 8 * 8], None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA)


def camera_model(xy, dist, d, w, size, scale_px):
    """Robust fit of what camera and air do to still points: shift, turn, zoom, and up-down bending that grows with distance.
    Returns a function giving that shift anywhere, the leftover of each point, and the weights."""
    c, L0 = np.array(size) / 2, np.median(dist)

    def design(p, L):
        x, y = ((p - c) / (size[0] / 2)).T
        o, z = np.ones(len(x)), np.zeros(len(x))
        q = (L - L0) / L0
        return np.stack([np.c_[o, z, x, -y, z], np.c_[z, o, y, x, q]], 1)       # m, 2, 5

    A = design(xy, dist)
    # what is plausible, in px: turn and zoom 1 at the edge, bending 1.5 for a doubled distance; one patch is good to about 0.1
    ridge = np.diag([0, 0, .1 ** 2, .1 ** 2, (.1 / 1.5) ** 2])
    ww = w.copy()
    for _ in range(12):
        N = np.einsum("m,mai,maj->ij", ww, A, A) + ridge
        b = np.linalg.solve(N + 1e-9 * np.eye(5), np.einsum("m,mai,ma->i", ww, A, d))
        e = np.hypot(*(d - A @ b).T)
        s = max(1.5 * np.median(e[w > 0]), scale_px)
        ww = w / (1 + (e / s) ** 2) ** 2
    return (lambda p, L: design(p, L) @ b), d - A @ b, ww


def noise(T, x):
    """Scatter of a series (pictures, 2) without being fooled by steady movement: the smaller of the scatter around a straight
    line and twice the scatter from one picture to the next."""
    if len(T) < 4:
        return np.nan
    u = (T - T.mean()) / 24
    A = np.c_[np.ones(len(u)), u]
    e = x - A @ np.linalg.lstsq(A, x, rcond=None)[0]
    line = 1.48 * np.median(np.abs(e - np.median(e, 0)), 0).max()
    step = 1.48 * np.median(np.abs(np.diff(x, axis=0)), 0).max() / 2 ** 0.5
    return min(line, 2 * step)


def decide(T, X, s, anchor=None):
    """T: hours, X: (pictures, zones, 2) in cm, the last row is now. Two questions for each zone:
    1. Is the middle of the last few pictures (within window_h) away from the last base_pictures before them, however old those are?
    2. Has it crept more than creep_cm away from the anchor, a position from longer ago?"""
    nz, t = X.shape[1], T[-1]
    new = np.flatnonzero(T > t - s["window_h"])[-s["last_pictures"]:]
    out = dict(state="LEARNING", n=int((T > t - s["window_h"]).sum()), zone=-1, moved=[], move_cm=np.zeros((nz, 2)),
               err_cm=np.full(nz, np.nan), cur=np.full((nz, 2), np.nan), base=np.full((nz, 2), np.nan), crept=[], unseen=nz)
    ok = np.zeros(nz, bool)
    young = T[0] > t - 24 * s["learn_days"]
    for z in range(nz):
        g = np.isfinite(X[:, z, 0])
        i = new[g[new]]
        o = np.flatnonzero(g & (T <= t - s["base_gap_h"]))[-s["base_pictures"]:]
        if not g[-1] or len(i) < s["min_pictures_24h"]:
            continue
        out["cur"][z] = np.median(X[i, z], 0)
        if young or len(o) < s["min_base"]:
            continue
        ok[z] = True
        out["base"][z] = np.median(X[o, z], 0)
        # hours close together share the same air, so only half of the pictures count as independent
        sc = max(np.nan_to_num(noise(T[o], X[o, z]), nan=9.0), s["floor_cm"])
        out["err_cm"][z] = np.hypot(1.25 * sc / max(len(i) / 2, 1) ** 0.5, s["floor_cm"] / 2)
    out["unseen"] = int((~np.isfinite(out["cur"][:, 0])).sum())
    if not ok.any():
        return out
    err = np.nan_to_num(out["err_cm"], nan=99.0)
    mv = np.where(ok[:, None], np.nan_to_num(out["cur"] - out["base"]), 0)
    size = np.hypot(*mv.T)
    hit = ok & (size > s["move_cm"]) & (size > s["move_sigmas"] * err)
    if anchor is not None:
        far = np.nan_to_num(np.hypot(*(out["cur"] - anchor).T))
        c = ok & (far > s["creep_cm"]) & (far > s["move_sigmas"] * err)
        out["crept"] = np.flatnonzero(c).tolist()
        hit = hit | c
    out.update(state="MOVED" if hit.any() else "STILL", move_cm=mv, moved=np.flatnonzero(hit).tolist(),
               zone=int(np.argmax(np.where(hit, size, -1) if hit.any() else np.where(ok, size, -1))))
    return out


class Ref(dict):
    """A reference picture whose patches are read from the card only when they are needed."""

    def __init__(self, d, path):
        super().__init__(d)
        self.path = path

    def __missing__(self, k):
        if k not in ("P", "T"):
            raise KeyError(k)
        with np.load(self.path) as z:
            self["P"], self["T"] = z["P"], z["T"]
        return self[k]


class Tracker:
    def __init__(self, layout, settings=None):
        self.L, self.s = layout, dict(DEFAULTS, **(settings or {}))
        n = self.s["patch_px"]
        self.sp = Spectral(n, self.s.get("lowpass", 0.9), self.s["method"] == "orientation")
        self.bank = []          # reference pictures: time, slot, patches, offsets, contrast
        self.pos = []           # one row for each usable picture: time, positions (zones, 2) in px, their scatter, clear share
        self.log = []
        nz = layout.nz
        self.first = None                                  # time of the first measurement
        self.known = np.zeros((nz, 2))                     # last known position of each zone in px
        self.shift = np.zeros((nz, 2))                     # where to cut: the same, or a trial value when a zone is searched for
        self.seen = np.full(nz, -np.inf)                   # when each zone was last measured
        self.start = np.full((nz, 2), np.nan)              # first position in cm, for the total
        self.anchor = np.full((nz, 2), np.nan)             # position in cm against which creep is judged
        self.creep_t = np.full(nz, np.nan)                 # since when creep is being reported
        self.recent = []                                   # contrast of the last 60 pictures
        self.strange = 0                                   # clear pictures in a row that match no reference
        self.notes = []                                    # restarted, damaged
        self.tn = min(layout.size) // 8 // 16 * 16
        self.spt = Spectral(self.tn, 0.7)
        self.last_cam = np.zeros(2)

    # --- reading the picture -------------------------------------------------------------------------------------
    def _thumb(self, pic):
        t = pic.thumb()
        n = self.tn
        y, x = (t.shape[0] - n) // 2, (t.shape[1] - n) // 2
        return t[y:y + n, x:x + n]

    def _coarse(self, T, ref):
        """Turning of the camera to a few pixels, from the small picture; the last known value if that is unclear."""
        a, b = self.spt.spectra(np.stack([ref["T"], T]))
        d, v = self.spt.peak((np.conj(a) * b)[None], min(self.s["coarse_search"], self.tn // 2 - 2))
        return ref["cam"] + 8 * d[0] if v[0] > self.s.get("coarse_min", 0.04) else self.last_cam

    def _fine(self, pic, cam, ref):
        """Camera shift to about a pixel, from still rock in the first picture of the burst only."""
        some = np.flatnonzero((self.L.zone < 0) & ref["use"])[::2]
        n = self.s["patch_px"]
        for _ in range(3):
            P, off, ok = self._patches(pic, cam, some, 1)
            if ok[some].sum() < 6:
                break
            k = some[ok[some]]
            d, v = self.sp.peak((np.conj(self.sp.spectra(ref["P"][k])) * self.sp.spectra(P[k])).mean(0, keepdims=True), n // 2 - 4)
            if not v[0] > 0.05:
                break
            step = d[0]
            cam = cam + step
            if np.abs(step).max() < 1.5:
                break
        return cam

    def _patches(self, pic, cam, some=None, frames=None):
        n = self.s["patch_px"]
        W, H = self.L.size
        go = np.where(self.L.zone[:, None] >= 0, self.shift[self.L.zone], 0)
        o = np.round(self.L.xy + cam + go - n / 2).astype(int)
        frames = frames or pic.n
        ok = (o[:, 0] >= 0) & (o[:, 1] >= 0) & (o[:, 0] + n <= W) & (o[:, 1] + n <= H)
        p = np.zeros((len(o), n, n), np.float32)
        for j in (np.flatnonzero(ok) if some is None else some[ok[some]]):
            for i in range(frames):
                p[j] += pic.crop(i, int(o[j, 0]), int(o[j, 1]), n)
        return p / frames, o, ok

    @staticmethod
    def contrast(p):
        """Fine detail compared with brightness: falls when cloud is in front."""
        gx, gy = p[:, :, 4:] - p[:, :, :-4], p[:, 4:] - p[:, :-4]
        return np.sqrt(np.maximum((gx ** 2).mean((1, 2)) + (gy ** 2).mean((1, 2)), 0)) / np.maximum(p.mean((1, 2)), 4)

    # --- one pair of pictures --------------------------------------------------------------------------------------
    def _pair(self, F, P, off, use, ref):
        """Shift of every patch against one reference picture, camera and air taken out, and how good each match is.
        None if too little still rock is in view."""
        L, s = self.L, self.s
        S = s["search_px"]
        do = (off - ref["off"]).astype(float)              # whole-pixel part already taken out by cutting
        good = use & ref["use"]
        if s["method"] in ("orientation", "intensity"):
            d, v = self.sp.peak(np.conj(self.sp.spectra(ref["P"])) * F, S)
        elif s["method"] == "ncc":
            q = np.array([ncc_match(a.astype(np.float32), b, S) if g else (np.nan, np.nan, 0) for a, b, g in zip(ref["P"], P, good)])
            d, v = q[:, :2], q[:, 2]
        elif s["method"] == "optical":
            n = P.shape[1]
            d, v = np.full((len(P), 2), np.nan), np.zeros(len(P))
            pts = np.float32([[x, y] for x in (n * .35, n * .5, n * .65) for y in (n * .35, n * .5, n * .65)])[:, None]
            for j in np.flatnonzero(good):
                e, k = optical_match(ref["P"][j], P[j].astype(np.uint8), pts)
                if k.sum() >= 4:
                    d[j], v[j] = np.median(e[k] - pts[k, 0], 0), k.mean()
        v = np.where(good & np.isfinite(d[:, 0]), v, 0)
        w = np.where(v >= s["min_peak"], v, 0)
        r = (L.zone < 0) & (w > 0)
        if r.sum() < s.get("min_refs", 12):
            return None
        full = np.where(np.isfinite(d), d, 0) + do
        fit, left, ww = camera_model(L.xy[r], L.dist[r], full[r], w[r], L.size, s.get("robust_px", 0.15))
        return np.where((w > 0)[:, None], full - fit(L.xy, L.dist), np.nan), v

    def _zones(self, q, v):
        """q: (references, patches, 2) positions of patches. Middle value of each zone, but only where its patches agree:
        rock moves together, new snow, melting edges and shadows do not."""
        L, s = self.L, self.s
        w = np.nanmean(v[:, L.zone >= 0], 1)[:, None] ** 2 * np.isfinite(q[:, :, 0])
        sw = w.sum(0)
        p = (np.nan_to_num(q) * w[:, :, None]).sum(0) / np.maximum(sw, 1e-12)[:, None]
        pos = np.full((L.nz, 2), np.nan)
        for z in range(L.nz):
            a = p[(L.zone == z) & (sw > 0)]
            if len(a) < s["min_patches_zone"]:
                continue
            c = np.median(a, 0)
            if 1.25 * 1.48 * np.median(np.abs(a - c), 0).max() / np.sqrt(len(a)) <= s["max_zone_error_px"]:
                pos[z] = c
        return pos

    # --- one hour ----------------------------------------------------------------------------------------------------
    def step(self, pic, t, slot):
        """t in hours. Returns the report of this hour as a dict."""
        s, L = self.s, self.L
        self.notes = []
        zone, area = L.zone, L.zone >= 0
        T = self._thumb(pic)
        refs = self._choose(t, slot)
        cam = self._fine(pic, self._coarse(T, refs[0]), refs[0]) if refs else self._coarse(T, self.bank[-1]) if self.bank else self.last_cam
        P, off, ok = self._patches(pic, cam)
        con = self.contrast(P)
        self.recent = self.recent[-59:] + [np.float32(con)]
        good = ok & (con > np.maximum(s["contrast_floor"], s["min_contrast"] * self._usual(con)))
        plain = float(good[area].mean())                   # free of cloud, whether or not it can be recognised
        if not refs:                                       # first pictures: learn
            if plain > s["ref_min_clear"]:
                self._remember(t, slot, P, off, good, con, T, cam)
            return self._report(t, plain, None, plain >= s["cannot_see_below"])

        def measure(P, off, good):
            F = self.sp.spectra(P)
            got = [(a, self._pair(F, P, off, good, a)) for a in refs]
            got = [(a, o) for a, o in got if o is not None]
            if not got:
                return None
            e, v = np.stack([o[0] for _, o in got]), np.stack([o[1] for _, o in got])
            at = np.stack([self._where(a["t"]) for a, _ in got])
            pos = self._zones(e + np.where(area[None, :, None], at[:, zone], 0), v)
            since = np.maximum(self.seen, t if self.first is None else self.first)
            dark = np.isnan(pos[:, 0]) & (t - since > s["dark_h"])
            if dark.any():                                 # looks different for days: go on from the last known position
                at = np.where(np.isnan(at) & dark[None, :, None], self.known[None], at)
                p2 = self._zones(e + np.where(area[None, :, None], at[:, zone], 0), v)
                again = dark & np.isfinite(p2[:, 0])
                if again.any():
                    pos[again] = p2[again]; self.notes.append("restarted")
            return pos, v.max(0), F

        m = measure(P, off, good)
        if m is not None:
            lost = [z for z in range(L.nz) if np.isnan(m[0][z, 0]) and good[zone == z].mean() > 0.6]
            if lost and self.bank:    # clear but not recognised where it should be: look farther away
                old, P2 = self.shift.copy(), None
                R = self.sp.spectra(refs[0]["P"])
                for z in lost:
                    k = np.flatnonzero((zone == z) & good & refs[0]["use"])
                    if len(k) >= s["min_patches_zone"]:
                        d, v = self.sp.peak((np.conj(R[k]) * m[2][k]).mean(0, keepdims=True), s["patch_px"] // 2 - 4)
                        if v[0] > s["far_peak"] and np.hypot(*d[0]) > 1.5:
                            self.shift[z] += d[0]; P2 = True
                if P2:
                    P2, off2, ok2 = self._patches(pic, cam)
                    con2 = self.contrast(P2)
                    good2 = ok2 & (con2 > np.maximum(s["contrast_floor"], s["min_contrast"] * self._usual(con2)))
                    m2 = measure(P2, off2, good2)
                    if m2 is not None and np.isfinite(m2[0][lost, 0]).any():
                        P, off, con, good, m = P2, off2, con2, good2, m2
                    else:
                        self.shift = old
        share = float((good & (m[1] >= s["min_peak"]))[area].mean()) if m is not None else 0.0
        if share < s["measure_above"]:
            self.strange = self.strange + 1 if plain > s["ref_min_clear"] else self.strange
            if self.strange >= s["restart_after"]:         # clear for many pictures, yet nothing is recognised: new references
                self._remember(t, slot, P, off, good, con, T, cam); self.notes.append("restarted")
            return self._report(t, share, None)
        self.strange = 0
        pos = m[0]
        now = np.isfinite(pos[:, 0])
        self.shift[now], self.known[now], self.seen[now] = pos[now], pos[now], t
        if self.first is None:
            self.first = t
        keep = min([t - 24 * s["keep_days"]] + [b["t"] - 24 for b in self.bank])
        self.pos = [p for p in self.pos if p[0] >= keep]
        self.pos.append((t, pos, share))                   # the clear zones count, even if the picture as a whole does not
        rep = self._report(t, share, pos, hide=share < s["cannot_see_below"])
        if plain > s["ref_min_clear"]:                     # also when part of the view looks new: that is how it is learned
            self.last_cam = cam
            self._remember(t, slot, P, off, good, con, T, cam)
        return rep

    def _usual(self, con):
        """Contrast of each patch in clear air: that of the references, or less if the surface has lately shown less (snow gone)."""
        if not self.bank:
            return np.median(con)
        u = np.median(np.stack([b["con"] for b in self.bank[-24:]]), 0)
        return np.minimum(u, np.percentile(np.stack(self.recent), 80, axis=0)) if len(self.recent) >= 10 else u

    def _choose(self, t, slot):
        s = self.s
        if s.get("fixed_ref"):
            return self.bank[:1]
        old = [b for b in self.bank if t - b["t"] >= s["ref_min_age_h"]]
        near = [b for b in old if abs(b["slot"] - slot) <= s.get("slot_reach", 1)]
        near.sort(key=lambda b: (abs(b["slot"] - slot), t - b["t"]))
        out = []
        for b in near:
            try:
                b["P"], b["T"]
                out.append(b)
            except Exception:                              # damaged file: forget this reference
                self.bank = [x for x in self.bank if x is not b]; self.notes.append("damaged")
            if len(out) == s["refs_per_slot"]:
                break
        return out

    def _remember(self, t, slot, P, off, use, con, T, cam):
        if self.s.get("fixed_ref") and self.bank:
            return
        self.bank.append(dict(t=t, slot=slot, P=np.round(P).astype(np.uint8), off=off, use=use, con=con, T=T, cam=np.array(cam, float)))
        same = [b for b in self.bank if b["slot"] == slot]
        if len(same) > self.s["refs_per_slot"] + 2:
            # let go of the one whose position is unknown in most zones, else of the oldest
            drop = max(same[:-1], key=lambda b: (int(np.isnan(self._where(b["t"])).sum()), -b["t"]))
            self.bank = [b for b in self.bank if b is not drop]

    def _where(self, t):
        """Where each zone was when the reference picture of time t was taken: the mean of what was measured within ref_smooth_h
        of it, before and after. Not known (nan) if nothing was measured then: guessing 'not moved' would hide a movement."""
        if self.first is None or t < self.first - 0.1:
            return np.zeros((self.L.nz, 2))
        x = [p for (u, p, _) in self.pos if abs(u - t) <= self.s["ref_smooth_h"]]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return np.nanmean(np.stack(x), 0) if x else np.full((self.L.nz, 2), np.nan)

    # --- the decision ------------------------------------------------------------------------------------------------
    def _report(self, t, share, pos, learning=False, hide=False):
        """hide: too much cloud to speak about the picture as a whole, though some zones were measured and are kept."""
        s, L = self.s, self.L
        r = dict(t=t, clear=share, state="CANNOT_SEE" if not learning else "LEARNING", pos_cm=None if pos is None else pos * L.cm[:, None],
                 move_cm=np.zeros((L.nz, 2)), err_cm=np.full(L.nz, np.nan), n=0, zone=-1, moved=[], unseen=L.nz, total_cm=np.zeros((L.nz, 2)),
                 notes=sorted(set(self.notes)))
        if pos is not None:
            T = np.array([p[0] for p in self.pos])
            X = np.stack([p[1] for p in self.pos]) * L.cm[:, None]
            q = decide(T, X, s, self.anchor)
            fresh = np.isnan(self.anchor[:, 0]) & np.isfinite(q["base"][:, 0])
            self.anchor[fresh] = self.start[fresh] = q["base"][fresh]
            for z in range(L.nz):                          # creep is reported for creep_hold_h, then counted afresh from there
                if z in q["crept"] and np.isnan(self.creep_t[z]):
                    self.creep_t[z] = t
                elif np.isfinite(self.creep_t[z]) and t - self.creep_t[z] > s["creep_hold_h"]:
                    if np.isfinite(q["cur"][z, 0]):
                        self.anchor[z], self.creep_t[z] = q["cur"][z], np.nan
            if not np.isfinite(pos[:, 0]).any() or (q["state"] == "STILL" and q["unseen"] > L.nz / 2):
                q["state"] = "CANNOT_SEE"                  # clear, but most zones cannot be recognised
            if not hide:
                r.update({k: q[k] for k in ("state", "n", "zone", "moved", "move_cm", "err_cm", "unseen")})
                r["total_cm"] = np.nan_to_num(q["cur"] - self.start)
        self.log.append(r)
        return r

    def forget_after(self, t):
        """Takes out everything with a later time, after the clock was wrong."""
        self.pos = [p for p in self.pos if p[0] < t]
        self.bank = [b for b in self.bank if b["t"] < t]
        self.seen = np.minimum(self.seen, t)
        if self.first is not None and self.first > t:
            self.first = None

    KEEP = ("last_cam", "first", "known", "shift", "seen", "start", "anchor", "creep_t", "strange", "recent")

    # --- keeping the memory over a power cut ---------------------------------------------------------------------------
    def save(self, folder):
        """One file for each reference picture, written once, and one small file replaced in a single step."""
        os.makedirs(folder, exist_ok=True)
        names = []
        for b in self.bank:
            n = f"ref_{b['t'] * 60:.0f}.npz"
            names.append(n)
            if not os.path.exists(os.path.join(folder, n)):
                with open(os.path.join(folder, "new.tmp"), "wb") as f:
                    np.savez(f, P=b["P"], T=b["T"]); f.flush(); os.fsync(f.fileno())
                os.replace(os.path.join(folder, "new.tmp"), os.path.join(folder, n))
        small = [{k: v for k, v in b.items() if k not in "PT"} for b in self.bank]
        with open(os.path.join(folder, "state.tmp"), "wb") as f:
            pickle.dump(dict(bank=small, names=names, pos=self.pos, **{k: getattr(self, k) for k in self.KEEP}), f, protocol=5); f.flush(); os.fsync(f.fileno())
        os.replace(os.path.join(folder, "state.tmp"), os.path.join(folder, "state.pkl"))
        for n in os.listdir(folder):
            if n.startswith("ref_") and n not in names:
                os.remove(os.path.join(folder, n))

    def load(self, folder):
        with open(os.path.join(folder, "state.pkl"), "rb") as f:
            d = pickle.load(f)
        self.bank = [Ref(b, os.path.join(folder, n)) for b, n in zip(d["bank"], d["names"])]
        self.pos = d["pos"]
        for k in self.KEEP:
            setattr(self, k, d[k])
