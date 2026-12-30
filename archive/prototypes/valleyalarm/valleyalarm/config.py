"""Settings from JSON files. A rule is frozen by its SHA-256, which goes into every record."""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from types import SimpleNamespace

from .features import FeatureConfig


def data_text(name: str) -> str:
    return resources.files("valleyalarm").joinpath("data", name).read_text(encoding="utf-8")


def _text(path, default):
    return data_text(default) if path is None else Path(path).read_text(encoding="utf-8")


@dataclass
class Rule:
    raw: dict
    sha256: str

    def __post_init__(self):
        for k, v in self.raw.items():
            if isinstance(v, dict):
                setattr(self, k, SimpleNamespace(**v))
        f = {k: tuple(v) if isinstance(v, list) else v for k, v in self.raw["features"].items()}
        self.features = FeatureConfig(**f)

    def with_(self, **sections):
        """Copy with some numbers changed, for tests and curves. The hash changes too."""
        raw = json.loads(json.dumps(self.raw))
        for sec, vals in sections.items():
            for k in vals:
                if k not in raw[sec]:
                    raise KeyError(f"{sec}.{k} is not a setting")
            raw[sec].update(vals)
        text = json.dumps(raw, sort_keys=True)
        return Rule(raw, hashlib.sha256(text.encode()).hexdigest())


def load_rule(path=None) -> Rule:
    raw = json.loads(_text(path, "rule.json"))
    return Rule(raw, hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest())


@dataclass
class Station:
    code: str                # NET.STA.LOC.CHA
    lat: float
    lon: float
    scale: float = 1.0       # counts per m/s
    latency_s: float = 5.0   # delay used in simulation and replay

    @property
    def name(self):
        return self.code.split(".")[1] if "." in self.code else self.code


@dataclass
class ValleySensor:
    code: str
    zone: str
    km: float                # along the channel from the source zone
    kind: str = "geophone"   # "geophone", "stage" (water level) or "heartbeat" (only says it is alive)
    interval_s: float = 1.0  # regular time between messages
    latency_s: float = 5.0


@dataclass
class Zone:
    code: str
    name: str
    lat: float
    lon: float


@dataclass
class Place:
    zone: str
    name: str
    km: float | None
    lo_min: float
    hi_min: float
    quality: str
    source: str


@dataclass
class Network:
    name: str
    real: bool               # True only if every station exists and its data are open
    centre: tuple
    region_km: float
    stations: list = field(default_factory=list)
    zones: list = field(default_factory=list)
    valley_sensors: list = field(default_factory=list)
    places: list = field(default_factory=list)
    note: str = ""
    min_stations: int | None = None     # overrides the rule for very small networks, never below 2


def rule_for(network, rule):
    """The rule as used on this network. Two stations cannot ask for as much agreement, nor locate as well."""
    n, D = network.min_stations, rule.decide
    if n is None:
        return rule
    return rule.with_(decide=dict(min_stations=n, min_lp_stations=min(D.min_lp_stations, n - 1), min_hf_stations=min(D.min_hf_stations, n - 1),
                                  max_r90_km=D.max_r90_km if n > 2 else D.max_r90_two_km))


def load_places(path=None) -> list:
    rows = csv.DictReader(line for line in _text(path, "places.csv").splitlines() if not line.startswith("#"))
    return [Place(r["zone"], r["place"], float(r["km"]) if r["km"] else None, float(r["lo_min"]), float(r["hi_min"]),
                  r["quality"], r["source"]) for r in rows]


def load_network(name_or_path) -> Network:
    p = Path(name_or_path)
    raw = json.loads(p.read_text(encoding="utf-8") if p.suffix == ".json" and p.exists() else data_text(f"network_{name_or_path}.json"))
    return Network(raw["name"], raw["real"], tuple(raw["centre"]), raw["region_km"],
                   [Station(**s) for s in raw["stations"]], [Zone(**z) for z in raw.get("zones", [])],
                   [ValleySensor(**v) for v in raw.get("valley_sensors", [])], load_places(), raw.get("note", ""), raw.get("min_stations"))
