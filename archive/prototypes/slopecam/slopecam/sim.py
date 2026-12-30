"""Made-up pictures of a slope with a true, known movement. Sizes of all troubles: docs/PASS_MARKS.md."""
import cv2
import numpy as np
import scipy.fft as sf

W, H = 4056, 3040
PIX_RAD = 1.55e-6 / 0.050                     # 31 microradians a pixel
HOURS = np.arange(7, 18)                      # local sun time of the 11 daily pictures


def fractal(rng, h, w, slope, lo=0.0):
    """Smooth random field, amplitude falling as wavenumber**-slope, mean 0 and spread 1."""
    f = np.hypot(sf.fftfreq(h)[:, None], sf.rfftfreq(w)[None]).astype(np.float32)
    f[0, 0] = 1
    a = np.maximum(f, lo) ** -slope
    a[0, 0] = 0
    z = sf.irfft2(sf.rfft2(rng.standard_normal((h, w), dtype=np.float32), workers=1) * a, s=(h, w), workers=1)
    return (z / z.std()).astype(np.float32)


def small_field(rng, corr, step=64):
    """Coarse random field over the picture with a given correlation length in pixels, spread 1."""
    h, w = H // step + 3, W // step + 3
    z = rng.standard_normal((h * 2, w * 2)).astype(np.float32)
    z = cv2.GaussianBlur(z, (0, 0), max(corr / step / 2, 0.01))[h // 2:h // 2 + h, w // 2:w // 2 + w]
    return z / max(np.sqrt(1 / max(4 * np.pi * (corr / step / 2) ** 2, 1.0)), 1e-6)


def sun(hour, day, look_az, lat=28.0):
    """Direction to the sun as (right, up, towards camera). The camera looks towards look_az."""
    dec = np.radians(23.44 * np.sin(2 * np.pi * (day - 81) / 365))
    ha, la = np.radians(15 * (hour - 12)), np.radians(lat)
    e = -np.cos(dec) * np.sin(ha)
    n = np.cos(la) * np.sin(dec) - np.sin(la) * np.cos(dec) * np.cos(ha)
    u = np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)
    a = np.radians(look_az)
    return np.array([e * np.cos(a) - n * np.sin(a), u, -(e * np.sin(a) + n * np.cos(a))])


class Scene:
    def __init__(self, seed, dist, hetero=0.10, slow=0.7):
        r = np.random.default_rng([seed, 1])
        self.seed, self.dist, self.hetero, self.slow = seed, dist, hetero, slow
        self.cm = dist * PIX_RAD * 100                         # cm a pixel
        z = fractal(r, H, W, 1.75, 1 / 2000)
        gy, gx = np.gradient(z)
        z *= 0.55 / np.sqrt((gx ** 2 + gy ** 2).mean())        # roughness of the rock face
        v = np.arange(H, dtype=np.float32)[:, None]
        self.depth = z + v * r.uniform(0.6, 1.2)               # towards the camera, in pixels; lower parts are nearer
        gy, gx = np.gradient(self.depth)
        n = np.sqrt(1 + gx ** 2 + gy ** 2)
        self.nrm = (-gx / n, gy / n, 1 / n)                    # right, up, towards camera
        a = fractal(r, H, W, 1.0, 1 / 500)
        lay = np.sin(2 * np.pi * (v / r.uniform(25, 60) + 1.5 * cv2.GaussianBlur(a, (0, 0), 20)))
        self.albedo = 0.22 * np.exp(r.uniform(0.14, 0.30) * a + 0.08 * lay).astype(np.float32)
        self.snowline = fractal(r, H // 4, W // 4, 1.3, 1 / 200)
        self.look = r.uniform(-60, 60) if r.random() < 0.7 else r.uniform(120, 240)
        # distance to each point: mean depth plus a sideways lean, on the coarse grid
        vv, uu = np.mgrid[0:H // 64 + 3, 0:W // 64 + 3] * 64.0
        px = dist * PIX_RAD
        self.lean = r.uniform(-0.05, 0.05)
        self.range = (dist - (vv - H / 2) * 0.9 * px + self.lean * dist * (uu - W / 2) / (W / 2)).astype(np.float32)
        # moving block: an ellipse with soft edges, inside the watched area
        self.blk = dict(x=r.uniform(1500, 2500), y=r.uniform(1100, 1900), a=r.uniform(400, 700), b=r.uniform(300, 500))
        self.fixed_h = [small_field(np.random.default_rng([seed, 2, h]), 1000) for h in range(len(HOURS))]
        self.fixed_x = [small_field(np.random.default_rng([seed, 3, h]), 1000) for h in range(len(HOURS))]
        self.start = int(r.integers(160, 260))

    def mask(self, x, y):
        b = self.blk
        q = np.hypot((x - b["x"]) / b["a"], (y - b["y"]) / b["b"])
        return np.clip((1.05 - q) / 0.1, 0, 1)

    def light(self, s, sunny):
        """Light falling on each point: direct with cast shadows, plus sky light."""
        nx, ny, nz = self.nrm
        sky = (0.6 + 0.4 * ny).astype(np.float32)
        if not sunny or s[1] < 0.03:
            return 0.45 * sky
        d2 = cv2.resize(self.depth, (W // 2, H // 2), interpolation=cv2.INTER_AREA) / 2
        lit = np.ones_like(d2)
        for t in np.geomspace(1.0, 400, 18):
            m = np.float32([[1, 0, s[0] * t], [0, 1, -s[1] * t]])
            o = cv2.warpAffine(d2, m, (W // 2, H // 2), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            o -= d2
            o *= -1 / (0.01 * t + 0.6)
            np.minimum(lit, o + np.float32(0.5 + s[2] * t / (0.01 * t + 0.6)), out=lit)
        lit = cv2.resize(np.maximum(lit, 0), (W, H), interpolation=cv2.INTER_LINEAR)
        return np.maximum(nx * s[0] + ny * s[1] + nz * s[2], 0).astype(np.float32) * lit + 0.22 * sky


class Weather:
    """Hourly state of sky, snow and air for a run of days, made from its own seed."""

    P = {"clear": (.80, .16, .04), "patchy": (.22, .56, .22), "shut": (.05, .20, .75)}

    def __init__(self, seed, days, always_clear=False, blind=(0, 0), snow_days=(0, 0), knock_px=None):
        r = np.random.default_rng([seed, 5])
        self.rows, st, snow, g = [], "clear", -9.0, 0.0
        tr = r.uniform(0, 2 * np.pi)
        knock = r.integers(3, max(days, 4)) * 24 + 12.5
        walk, off = np.zeros(2), np.zeros(2)
        for d in range(days):
            for i, h in enumerate(HOURS):
                gap = 1 if i else 14
                for _ in range(min(gap, 4)):
                    st = str(r.choice(["clear", "patchy", "shut"], p=self.P[st]))
                if always_clear:
                    st = "clear"
                t = 24 * d + h
                g = g * 0.6 ** gap + r.normal(0, 0.02 * np.sqrt(1 - 0.36 ** gap))
                walk = walk + r.normal(0, 0.5 * np.sqrt(gap), 2)
                if t - gap < knock <= t:
                    off = r.normal(0, 18, 2)
                    if knock_px:
                        off = np.array(knock_px, float)
                if st == "shut" and r.random() < 0.010 and not always_clear:
                    snow = r.uniform(0.5, 2.0)
                snow -= (0.25 if st == "clear" else 0.08) * (1 if i else 1.5)
                temp = 8 * np.sin(np.pi * (h - 8) / 12) + r.normal(0, 1.5)
                if blind[0] <= d < blind[1]:
                    st = "shut"
                sn = 1.2 if snow_days[0] <= d < snow_days[1] else snow
                self.rows.append(dict(
                    t=float(t), day=d, slot=i, hour=int(h), state=st, sunny=bool(r.random() < {"clear": .85, "patchy": .5, "shut": 0}[st]),
                    cover=float({"clear": 0, "patchy": r.uniform(.1, .9), "shut": 1}[st]), tau=float(r.uniform(1.5, 5)),
                    haze=float(r.gamma(2, 0.08)), snow=float(sn), wet=bool(st == "shut" and r.random() < .5),
                    grad=0.03 * np.sin(np.pi * (h - 6) / 12) + g, temp=temp,
                    pan=(6 * np.array([np.sin(2 * np.pi * h / 24 + tr), np.cos(2 * np.pi * h / 24 + tr) * .6]) + walk + off).tolist(),
                    roll=float(r.normal(0, 1e-4)), cn2=float(1e-14 * max(np.sin(np.pi * (h - 6) / 12), .15) * (1.0 if st == "clear" else .4)),
                    seed=int(r.integers(1 << 31))))


class Picture:
    """One hourly burst. `crop` and `thumb` give what the camera would have stored."""

    def __init__(self, sc, wx, disp=(0.0, 0.0), frames=8, jpeg=92):
        """disp: true shift of the block in pixels (right, down)."""
        self.sc, self.wx, self.disp, self.n, self.jpeg = sc, wx, np.asarray(disp, float), frames, jpeg
        r = np.random.default_rng([wx["seed"], 7])
        s = sun(wx["hour"], sc.start + wx["day"], sc.look)
        im = sc.albedo * (0.75 if wx["wet"] else 1.0)
        li = sc.light(s, wx["sunny"])
        if wx["snow"] > -1.5:
            el = np.linspace(1.2, -1.2, H // 4, dtype=np.float32)[:, None]
            m = np.clip((sc.snowline * 0.8 + el + wx["snow"]) / 0.3, 0, 1)
            m = cv2.resize(m, (W, H)) * np.clip((sc.nrm[1] - 0.15) / 0.2, 0, 1)      # does not stick to steep faces
            im = im * (1 - m) + 0.8 * m
            self.snow_cover = float(m[700:2200, 1000:3000].mean())
        else:
            self.snow_cover = 0.0
        L = sc.dist
        r0 = (0.423 * (2 * np.pi / 550e-9) ** 2 * wx["cn2"] * L * 0.375) ** -0.6     # Fried length, spherical wave
        self.tilt = np.sqrt(0.18 * (12.5e-3 / r0) ** (-1 / 3)) * 550e-9 / r0 / PIX_RAD
        seeing = 0.42 * 550e-9 / r0 / PIX_RAD
        self.lit = cv2.GaussianBlur((im * li).astype(np.float32), (0, 0), float(np.hypot(0.9, seeing)))
        self.level = 0.35 / max(float(np.percentile(self.lit[::16, ::16], 90)), 1e-3)
        # cloud
        lo = fractal(r, H // 16 + 8, W // 16 + 8, 1.6, 1 / 150)
        tau = np.full_like(lo, wx["haze"] * L / 3000)
        if wx["cover"] > 0:
            q = np.quantile(lo, 1 - wx["cover"]) if wx["cover"] < 1 else -9
            tau = tau + wx["tau"] * (1 / (1 + np.exp(-(lo - q) / 0.12))) * np.exp(0.25 * fractal(r, *lo.shape, 1.2, 1 / 60))
        self.trans = np.exp(-tau).astype(np.float32)                                # coarse grid of 16
        self.veil = float(np.percentile(li[::16, ::16], 70)) * 0.32
        # bending of light, in pixels on the coarse grid of 64 (down is positive)
        k = 0.34 * wx["grad"] / 0.01 * sc.range / 3000
        amp = 0.34 * 0.035 / 0.01 * (L / 3000) * sc.hetero
        rr = np.random.default_rng([wx["seed"], 8])
        self.by = k + amp * (0.7 * sc.fixed_h[wx["slot"]] + 0.7 * small_field(rr, 1000))
        self.bx = amp * 0.35 * (0.7 * sc.fixed_x[wx["slot"]] + 0.7 * small_field(rr, 1000))
        # the same again, but lasting: one value a day, blended from noon to noon, so that a whole day can be off in one direction
        u = wx["day"] + (wx["hour"] - 12) / 24
        d0, q = int(np.floor(u)), u - np.floor(u)
        for j, (n, k2) in enumerate((("by", 1.0), ("bx", 0.35))):
            f0, f1 = (small_field(np.random.default_rng([sc.seed, 4 + 10 * j, d0 + e + 1]), 1000) for e in (0, 1))
            setattr(self, n, getattr(self, n) + amp * k2 * sc.slow * (f0 * (1 - q) + f1 * q) / np.hypot(q, 1 - q))
        self.fr, self.memo = [], {}
        for i in range(frames):
            q = np.random.default_rng([wx["seed"], 9, i])
            sh = [self.tilt * (0.7 * small_field(q, 400) + 0.7 * small_field(q, 100)) for _ in range(2)]
            self.fr.append(dict(pan=np.array(wx["pan"]) + q.normal(0, 0.3, 2), gain=q.uniform(.95, 1.05), fx=self.bx + sh[0], fy=self.by + sh[1]))
        self.scale = 1 + 15e-6 * wx["temp"]

    def _geo(self, x, y, f):
        """Scene point seen at picture point (x, y) in frame f, before the movement of the block."""
        cx, cy = (W - 1) / 2, (H - 1) / 2
        a, b = (x - (cx + float(f["pan"][0]))) / self.scale, (y - (cy + float(f["pan"][1]))) / self.scale
        c, s = np.cos(self.wx["roll"]), np.sin(self.wx["roll"])
        X, Y = float(c) * a + float(s) * b + cx, -float(s) * a + float(c) * b + cy
        gx, gy = (X / 64).astype(np.float32), (Y / 64).astype(np.float32)
        X = X - cv2.remap(f["fx"], gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        Y = Y - cv2.remap(f["fy"], gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return X, Y

    def _expose(self, X, Y, f, noise):
        if self.disp.any():
            m = self.sc.mask(X - self.disp[0], Y - self.disp[1])
            Xs, Ys = X - m * self.disp[0], Y - m * self.disp[1]
        else:
            Xs, Ys = X, Y
        v = cv2.remap(self.lit, Xs.astype(np.float32), Ys.astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        t = cv2.remap(self.trans, (X / 16).astype(np.float32), (Y / 16).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        e = np.maximum((v * t + self.veil * (1 - t)) * self.level * f["gain"] * 6000 / 1.0, 0)    # electrons, full well about 8000
        e = e + noise.standard_normal(e.shape, dtype=np.float32) * np.sqrt(e + np.float32(9))
        return np.clip(np.sqrt(np.clip(e / 8000, 0, 1)) * 255 + 0.5, 0, 255).astype(np.uint8)     # square-root tone curve

    def crop(self, i, x0, y0, n):
        """Square of n pixels of frame i. Cut on the 8-pixel grid so that the JPEG blocks are those of a whole picture."""
        b = self.sc.blk                                     # pieces far from the moving block are the same with and without it
        far = abs(x0 + n / 2 - b["x"]) > b["a"] * 1.05 + n + 150 or abs(y0 + n / 2 - b["y"]) > b["b"] * 1.05 + n + 150
        key = (i, x0, y0, n) + ((0.0, 0.0) if far else (float(self.disp[0]), float(self.disp[1])))
        if key in self.memo:
            return self.memo[key]
        ax, ay = x0 // 8 * 8, y0 // 8 * 8
        w, h = (x0 + n - ax + 7) // 8 * 8, (y0 + n - ay + 7) // 8 * 8
        yy, xx = np.mgrid[ay:ay + h, ax:ax + w].astype(np.float32)
        f = self.fr[i]
        p = self._expose(*self._geo(xx, yy, f), f, np.random.default_rng([self.wx["seed"], 10, i, ax & 0xffff, ay & 0xffff]))
        if self.jpeg:
            p = cv2.imdecode(cv2.imencode(".jpg", p, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg])[1], 0)
        self.memo[key] = p = p[y0 - ay:y0 - ay + n, x0 - ax:x0 - ax + n]
        return p

    def thumb(self):
        """Whole first picture at one eighth."""
        yy, xx = np.mgrid[0:H // 8, 0:W // 8] * 8.0 + 3.5
        lit = self.lit
        if not hasattr(self, "_s8"):
            self._s8 = cv2.blur(self.lit, (8, 8))
        self.lit = self._s8
        p = self._expose(*self._geo(xx, yy, self.fr[0]), self.fr[0], np.random.default_rng(self.wx["seed"]))
        self.lit = lit
        return p

    def whole(self, i=0):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
        return self._expose(*self._geo(xx, yy, self.fr[i]), self.fr[i], np.random.default_rng([self.wx["seed"], 10, i]))

    def hidden(self, box=(1000, 700, 3000, 2200)):
        """True share of the watched area through which less than 30 % of the light contrast comes."""
        x0, y0, x1, y1 = [b // 16 for b in box]
        return float((self.trans[y0:y1, x0:x1] < 0.3).mean())
