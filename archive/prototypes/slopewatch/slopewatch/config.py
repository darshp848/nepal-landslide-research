"""Reads settings.toml."""
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "settings.toml"


@dataclass
class Area:
    id: str
    name: str
    outline: list                       # [[lon, lat], ...]
    downhill_azimuth: float | None = None  # compass direction the slope faces, degrees
    slope: float | None = None          # steepness, degrees


@dataclass
class Corridor:
    id: str
    name: str
    box: list                           # west, south, east, north
    areas: list = field(default_factory=list)


@dataclass
class Config:
    watch: dict
    measure: dict
    corridors: list

    def corridor(self, cid):
        for c in self.corridors:
            if c.id == cid:
                return c
        raise KeyError(f"no corridor '{cid}' in the settings; there are: {', '.join(c.id for c in self.corridors)}")


def load(path=DEFAULT):
    with open(path, "rb") as f:
        d = tomllib.load(f)
    cs = []
    for c in d.get("corridor", []):
        w, s, e, n = c["box"]
        if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
            raise ValueError(f"corridor {c['id']}: box must be west, south, east, north")
        areas = [Area(**a) for a in c.get("area", [])]
        for a in areas:
            if len(a.outline) < 3:
                raise ValueError(f"area {a.id}: an outline needs at least three corners")
            if (a.slope is None) != (a.downhill_azimuth is None):
                raise ValueError(f"area {a.id}: give both slope and downhill_azimuth, or neither")
        cs.append(Corridor(c["id"], c["name"], c["box"], areas))
    for what, ids in (("corridor", [c.id for c in cs]), ("area", [a.id for c in cs for a in c.areas])):
        if len(set(ids)) != len(ids):
            raise ValueError(f"two entries share one {what} id")
        if any(not i.replace("_", "").replace("-", "").isalnum() for i in ids):
            raise ValueError(f"a {what} id may hold letters, digits, - and _ only")
    return Config(d["watch"], d["measure"], cs)
