"""Movement of a listed area against its surroundings, with an error learnt from the same file.

Reading: middle value of the area minus middle value of a ring around it.
Error: the same outline is laid on many other places nearby. How far those readings stray from zero is what this file does by itself."""
import zlib
from dataclasses import asdict, dataclass, field
from datetime import date

import numpy as np

from . import goff


@dataclass
class Reading:
    value_cm: float      # range: positive = away from the satellite. along_track: along the flight line, sign not confirmed
    error_cm: float      # the true value should lie this near in about 95 of 100 cases, if the ground is like its surroundings
    moved: bool
    cells: int           # usable cells of the area
    area_cells: int      # all cells of the area
    scatter_cm: float
    places: int          # other places used to learn the error
    contradicted: bool = False  # the coarsest window size in the file says something else; then nothing is flagged


@dataclass
class View:
    share: float         # range change per unit of downhill motion
    blind: str | None    # why this direction cannot see the slope, or None


@dataclass
class Result:
    area: str
    granule: str
    track: int
    direction: str
    urgent: bool
    first: str
    second: str
    days: int
    outline: list = field(default_factory=list)
    refused: str | None = None
    components: dict = field(default_factory=dict)
    other_layers: dict = field(default_factory=dict)
    view: View | None = None


def view(los, incidence, downhill_azimuth, slope, min_sensitivity):
    if slope is None or downhill_azimuth is None:
        return None
    a, s = np.radians(downhill_azimuth), np.radians(slope)
    downhill = np.array([np.sin(a) * np.cos(s), np.cos(a) * np.cos(s), -np.sin(s)])
    share = float(-downhill @ los)
    toward = np.degrees(np.arctan(np.tan(s) * np.cos(a - np.arctan2(los[0], los[1]))))  # steepness towards the satellite
    why = None
    if toward >= incidence:
        why = "the slope leans towards the satellite so steeply that its echoes pile up (layover)"
    elif -toward >= 90 - incidence:
        why = "the slope lies in the radar shadow"
    elif abs(share) < min_sensitivity:
        why = "downhill motion here runs almost across the line of sight"
    return View(share, why)


def _median(v):
    """Middle value of each row, leaving out nan. Same as numpy's nanmedian, several times faster on many rows."""
    v = np.sort(v, 1)
    n = np.isfinite(v).sum(1)
    i = np.arange(len(v))
    return np.where(n > 0, 0.5 * (v[i, np.maximum(n - 1, 0) // 2] + v[i, np.minimum(n // 2, v.shape[1] - 1)]), np.nan)


def _mad(v):
    return 1.4826 * _median(np.abs(v - _median(v)[:, None]))


def _share(inside, across, along):
    """Share of the area's shift that each cell shows, if a window this many cells wide smears it. NISAR's track runs within
    about 12 degrees of north here, so across the track is taken as east-west."""
    q = inside.astype(float)
    for axis, width in ((1, across), (0, along)):
        n = int(np.ceil(width / 2 + 0.5))
        k = np.arange(-n, n + 1)
        part = np.clip(np.minimum(k + 0.5, width / 2) - np.maximum(k - 0.5, -width / 2), 0, None)
        p = np.moveaxis(np.pad(q, [(n, n) if a == axis else (0, 0) for a in (0, 1)]), axis, 0)
        q = np.moveaxis(sum(f * p[i:i + q.shape[axis]] for i, f in enumerate(part / part.sum())), 0, axis)
    return q


def _core(use, share, wanted):
    """The half of the usable cells least touched by smearing, but at least `wanted` of them, and their middle share."""
    q = np.sort(share[use])[::-1]
    cut = min(0.99, q[min(max(wanted, len(q) // 2), len(q)) - 1])
    core = use & (share >= cut - 1e-9)
    return core, float(np.median(share[core]))


def _ring(inside, cell, inner, outer):
    """First cell of the area, and row and column steps from it to all cells between inner and outer metres from the area."""
    ar = np.argwhere(inside)
    k = int(np.ceil(outer / cell))
    lo, hi = ar.min(0) - k, ar.max(0) + k
    q = np.stack(np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1), indexing="ij"), -1).reshape(-1, 2)
    d2 = ((q[:, None] - ar[None]) ** 2).sum(-1).min(1)
    d = np.sqrt(d2) * cell
    return ar[0], q[(d >= inner) & (d <= outer)] - ar[0]


def _take(v, at, steps):
    """Values at every position in `at` plus steps; nan outside the window. Shape (positions, steps)."""
    q = at[:, None, :] + steps[None]
    ok = ((q >= 0) & (q < v.shape)).all(-1)
    q = np.where(ok[..., None], q, 0)
    return np.where(ok, v[q[..., 0], q[..., 1]], np.nan)


def _read_at(v, at, area, ring, s):
    """Reading and scatter for each position, in cm. nan where there is too little to go on."""
    a, r = _take(v, at, area) * 100, _take(v, at, ring) * 100
    n = np.isfinite(a).sum(1)
    ok = (n >= max(s["min_cells"], s["min_valid_fraction"] * len(area))) & (np.isfinite(r).sum(1) >= s["min_valid_fraction"] * len(ring))
    val, sc = np.full(len(at), np.nan), np.full(len(at), np.nan)
    if ok.any():
        val[ok] = _median(a[ok]) - _median(r[ok])
        sc[ok] = _mad(a[ok])
    return val, sc


def measure_file(path, area, s, all_areas=()):
    w = goff.read(path, area, [a for a in all_areas if a.id != area.id], s["control_radius_m"] + s["ring_outer_m"], s["max_abs_offset_m"])
    out = Result(area.id, w.granule, w.track, w.direction, w.urgent, w.first, w.second, (date.fromisoformat(w.second) - date.fromisoformat(w.first)).days, area.outline,
                 view=view(w.los, w.incidence, area.downhill_azimuth, area.slope, s["min_sensitivity"]))
    if w.inside.sum() < s["min_cells"]:
        out.refused = f"the area covers only {int(w.inside.sum())} cells of the file, too few to be usable (needs {s['min_cells']})"
        return out
    cell = abs(w.x[1] - w.x[0])
    total = int(w.inside.sum())
    at0, ring = _ring(w.inside, cell, s["ring_inner_m"], s["ring_outer_m"])
    # places for the error: fixed by the outline, so the same file always gives the same answer
    rng = np.random.default_rng(zlib.crc32(np.round(np.asarray(area.outline, float), 6).tobytes()))
    k = int(s["control_radius_m"] / cell)
    d = rng.integers(-k, k + 1, (4 * s["control_count"], 2))
    d = d[np.hypot(*d.T) * cell <= s["control_radius_m"]]
    refused, comps, others = [], {}, {}
    for (la, comp), v in w.offsets.items():
        use = w.inside & np.isfinite(v)
        if use.sum() < max(s["min_cells"], s["min_valid_fraction"] * total):
            if la == s["layer"]:
                refused.append(f"{comp}: only {int(use.sum())} of {total} cells of the area are usable")
            continue
        across, along = w.window.get(la, (s["smear_m"],) * 2)
        core, part_seen = _core(use, _share(w.inside, max(across, cell) / cell, max(along, cell) / cell), 2 * s["min_cells"])
        ar = np.argwhere(core) - at0
        val, sc = _read_at(np.where(w.listed & ~w.inside, np.nan, v), at0[None], ar, ring, s)
        if la != s["layer"]:
            others.setdefault(comp, {})[la] = None if np.isnan(val[0]) else round(float(val[0]) / part_seen, 1)
            continue
        if np.isnan(val[0]):
            refused.append(f"{comp}: the surroundings of the area are not usable")
            continue
        if sc[0] > s["max_cell_scatter_cm"]:
            refused.append(f"{comp}: the cells of the area disagree by {sc[0]:.0f} cm (limit {s['max_cell_scatter_cm']})")
            continue
        clean, c, csc = np.where(w.listed, np.nan, v), np.empty(0), np.empty(0)
        for part in np.array_split(d, max(1, len(d) // 100)):  # stop as soon as there are enough places
            q, qs = _read_at(clean, at0 + part, ar, ring, s)
            ok = np.isfinite(q) & (qs <= s["max_cell_scatter_cm"])
            c, csc = np.append(c, q[ok]), np.append(csc, qs[ok])
            if len(c) >= s["control_count"]:
                break
        c, csc = c[:s["control_count"]], csc[:s["control_count"]]
        if len(c) < s["min_controls"]:
            refused.append(f"{comp}: only {len(c)} usable places nearby to learn the error from (needs {s['min_controls']})")
            continue
        err = max(float(np.quantile(np.abs(c), 0.95)), 1.96 * float(_mad(c[None])[0]))
        err *= max(1.0, sc[0] / max(float(np.median(csc)), 1e-6))  # an area rougher than those places is read less well
        # undo the smearing at the edge; this supposes that the listed area moves as one piece
        shift, err = float(val[0]) / part_seen, float(err) / part_seen
        # the exact shape of the window is not known, so half of that correction counts as error
        err = max(s["error_floor_cm"], err + 0.5 * abs(shift) * (1 - part_seen))
        comps[comp] = Reading(shift, err, bool(abs(shift) > max(s["flag_floor_cm"], s["flag_times_error"] * err)), int(use.sum()), total, float(sc[0]), len(c))
    for comp, c in comps.items():
        o = others.get(comp, {}).get("layer3")
        if o is not None and abs(o - c.value_cm) > max(s["flag_floor_cm"], s["flag_times_error"] * c.error_cm):
            c.contradicted, c.moved = True, False
    if not any(la == s["layer"] for la, _ in w.offsets):
        refused.append(f"the file has no {s['layer']}")
    out.components, out.other_layers, out.refused = comps, others, "; ".join(refused) or None
    return out


def to_dict(r):
    return asdict(r)
