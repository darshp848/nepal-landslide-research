"""Made-up GOFF files with the layout of the public specification. The numbers in them are invented; no real image is involved."""
from dataclasses import dataclass

import h5py
import numpy as np
from pyproj import Transformer

from .goff import CUBE, FIELDS, GRID, IDENT, PARAMS, in_polygon

EPSG, CELL, SIZE = 32645, 80.0, 300
WEST, NORTH = 343000.0, 3142000.0


@dataclass
class Scene:
    x: np.ndarray
    y: np.ndarray
    outline: list         # listed area, lon and lat
    layers: dict          # (layer, component) -> metres
    mask: np.ndarray
    direction: str
    urgent: bool
    stated_m: float       # window width of layer 2 that the file claims


def smooth(rng, shape, length_cells):
    """Random field that is alike over about length_cells, spread 1."""
    f = np.fft.fft2(rng.standard_normal(shape))
    ky, kx = np.fft.fftfreq(shape[0]), np.fft.fftfreq(shape[1])
    q = np.fft.ifft2(f * np.exp(-2 * (np.pi * length_cells / 2) ** 2 * (kx[None] ** 2 + ky[:, None] ** 2))).real
    return q / q.std()


def _smear(corners, x, y, width, fine=10.0):
    """Share of a square window around each cell centre that lies in the area. Counted on a 10 m grid, not with the tool's own shortcut."""
    out, h = np.zeros((len(y), len(x))), width / 2
    c = np.where((x > corners[:, 0].min() - h - CELL) & (x < corners[:, 0].max() + h + CELL))[0]
    r = np.where((y > corners[:, 1].min() - h - CELL) & (y < corners[:, 1].max() + h + CELL))[0]
    gx = np.arange(x[c[0]] - h, x[c[-1]] + h, fine) + fine / 2
    gy = np.arange(y[r[-1]] - h, y[r[0]] + h, fine) + fine / 2
    s = np.pad(in_polygon(*np.meshgrid(gx, gy), corners).astype(float).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    n = int(round(width / fine))
    i = np.round((x[c] - x[c[0]]) / fine).astype(int)
    j = np.round((y[r] - y[r[-1]]) / fine).astype(int)[:, None]
    out[r[0]:r[-1] + 1, c[0]:c[-1] + 1] = (s[j + n, i + n] - s[j, i + n] - s[j + n, i] + s[j, i]) / n ** 2
    return out


def scene(seed, noise=1.0, shift_range_cm=0.0, shift_along_cm=0.0, noise_inside=1.0, direction="Ascending", urgent=False, smear_m=240, stated_m=None, outline=None):
    """The shift is smeared over a square of smear_m in layer 2, half of it in layer 1, twice in layer 3. noise 1 means 12 cm per cell plus 8 cm that is alike over 500 m. noise_inside multiplies the noise of the area alone."""
    rng = np.random.default_rng(seed)
    x, y = WEST + CELL * np.arange(SIZE), NORTH - CELL * np.arange(SIZE)
    X, Y = np.meshgrid(x, y)
    km2, mid = rng.uniform(0.15, 1.0), SIZE // 2 + rng.integers(-15, 16, 2)
    ang = np.sort(rng.uniform(0, 2 * np.pi / 8, 8) + np.arange(8) * 2 * np.pi / 8)
    rad = rng.uniform(0.6, 1.4, 8)
    px, py = rad * np.cos(ang) * rng.uniform(1, 1.8), rad * np.sin(ang)
    k = np.sqrt(km2 * 1e6 / (0.5 * abs(px @ np.roll(py, -1) - py @ np.roll(px, -1))))
    corners = np.column_stack([x[mid[1]] + k * px, y[mid[0]] + k * py])
    if outline:
        corners = np.column_stack(Transformer.from_crs(4326, EPSG, always_xy=True).transform(*np.array(outline, float).T))
    lon, lat = Transformer.from_crs(EPSG, 4326, always_xy=True).transform(*corners.T)
    inside = in_polygon(X, Y, corners)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, SIZE), np.linspace(-0.5, 0.5, SIZE))
    empty = smooth(rng, X.shape, 6)
    empty = empty < np.quantile(empty, 0.10)
    grow = np.where(inside, noise_inside, 1.0) * noise
    layers = {}
    for comp, cm in (("range", shift_range_cm), ("along_track", shift_along_cm)):
        tilt = rng.uniform(-0.5, 0.5) * u + rng.uniform(-0.5, 0.5) * v + rng.uniform(-1, 1)
        patchy = smooth(rng, X.shape, 500 / CELL) * 0.08
        for la, f, k in (("layer1", 1.5, 0.5), ("layer2", 1.0, 1), ("layer3", 0.8, 2)):
            spread = _smear(corners, x, y, k * smear_m) if cm else 0
            q = tilt + grow * (patchy + f * 0.12 * rng.standard_normal(X.shape)) + spread * cm / 100
            wild = rng.random(X.shape) < 0.03
            q = np.where(wild, rng.uniform(-10, 10, X.shape), q)
            layers[la, comp] = np.where(empty, np.nan, q).astype("f4")
    return Scene(x, y, np.column_stack([lon, lat]).tolist(), layers, np.where(empty, 0, 11).astype("u1"), direction, urgent, stated_m or smear_m)


def write(path, s):
    asc = s.direction == "Ascending"
    with h5py.File(path, "w") as h:
        track, frame, t = (98, 16, "T23:39:18.000000000") if asc else (48, 74, "T12:58:11.000000000")
        for k, v in dict(productType="GOFF", missionId="NISAR", orbitPassDirection=s.direction, lookDirection="Left", isUrgentObservation=str(s.urgent),
                         referenceZeroDopplerStartTime="2026-09-09" + t, secondaryZeroDopplerStartTime="2026-09-21" + t, granuleId="MADE_UP_FILE_NOT_REAL").items():
            h[f"{IDENT}/{k}"] = np.bytes_(v)
        h[f"{IDENT}/trackNumber"], h[f"{IDENT}/frameNumber"] = np.uint32(track), np.uint16(frame)
        h[f"{GRID}/listOfPolarizations"] = np.array([b"HH"])
        h[f"{GRID}/listOfLayers"] = np.array([b"layer1", b"layer2", b"layer3"])
        P = h.create_group(f"{GRID}/pixelOffsets")
        P["mask"] = s.mask
        P["mask"].attrs["_FillValue"] = np.uint8(255)
        for g in [P] + [P.create_group(f"HH/{la}") for la in ("layer1", "layer2", "layer3")]:
            g["xCoordinates"], g["yCoordinates"], g["projection"] = s.x, s.y, np.uint32(EPSG)
            g["xCoordinateSpacing"], g["yCoordinateSpacing"] = CELL, -CELL
        for (la, comp), v in s.layers.items():
            d = P[f"HH/{la}"].create_dataset(FIELDS[comp], data=v, chunks=(100, 100))
            d.attrs["units"], d.attrs["_FillValue"] = np.bytes_("meters"), np.float32(np.nan)
        C = h.create_group(CUBE)
        C["xCoordinates"] = np.arange(s.x[0] - 3000, s.x[-1] + 3001, 1000.0)
        C["yCoordinates"] = np.arange(s.y[0] + 3000, s.y[-1] - 3001, -3000.0)
        C["heightAboveEllipsoid"] = np.arange(-1500.0, 9001, 1500)
        C["projection"] = np.uint32(EPSG)
        shape = (len(C["heightAboveEllipsoid"]), len(C["yCoordinates"]), len(C["xCoordinates"]))
        inc, az = 40.0, np.radians(78 if asc else 282)  # invented, roughly a satellite that looks left
        for k, v in dict(groundTrackVelocity=6800.0, incidenceAngle=inc, losUnitVectorX=np.sin(np.radians(inc)) * np.sin(az), losUnitVectorY=np.sin(np.radians(inc)) * np.cos(az)).items():
            C[k] = np.full(shape, v, "f4")
        R, w = h.create_group(f"{PARAMS}/reference/frequencyA"), f"{PARAMS}/pixelOffsets/frequencyA"
        R["slantRangeSpacing"], R["zeroDopplerTimeSpacing"] = s.stated_m * np.sin(np.radians(inc)) / 64, s.stated_m / 64 / 6800.0
        for la, n in (("layer1", 32), ("layer2", 64), ("layer3", 128)):  # pixels as in table 2-2-6 of the specification
            h[f"{w}/{la}/slantRangeWindowSize"], h[f"{w}/{la}/alongTrackWindowSize"] = np.uint32(n), np.uint32(n)
