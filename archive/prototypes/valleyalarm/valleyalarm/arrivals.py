"""Arrival-time ranges for places downstream, from a table of past events. No flow model."""
from __future__ import annotations

import numpy as np


def _curve(zone, places):
    pts = sorted((p.km, 0.5 * (p.lo_min + p.hi_min)) for p in places if p.zone == zone and p.km)
    return np.array([(0.0, 0.0)] + pts)


def table_minutes(zone, km, places, default_speed=40.0):
    """Minutes the table flow needs to reach a point km down the channel (default speed in m/s if no table)."""
    c = _curve(zone, places)
    if len(c) == 1:
        return km * 1000 / default_speed / 60
    if km > c[-1, 0]:
        return float(c[-1, 1] * km / c[-1, 0])
    return float(np.interp(km, c[:, 0], c[:, 1]))


def arrivals(zone, t0, places, factor=1.0, spread=(1.0, 1.0)):
    """Time window per place. factor = measured time / table time once a valley sensor has seen the flow."""
    return [dict(place=p.name, km=p.km, quality=p.quality,
                 **{"from": t0 + p.lo_min * 60 * factor * spread[0], "to": t0 + p.hi_min * 60 * factor * spread[1]})
            for p in places if p.zone == zone]
