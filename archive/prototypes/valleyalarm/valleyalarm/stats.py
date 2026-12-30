"""Counting: shares and rates with their denominators and 95 % intervals."""
from __future__ import annotations

import numpy as np
from scipy.stats import chi2

from .geo import dist_km

MONTH_S = 365.25 / 12 * 86400


def share_interval(k, n, z=1.96):
    """Wilson interval for k out of n."""
    if n == 0:
        return 0.0, 1.0
    p, q = k / n, z * z / n
    mid, half = (p + q / 2) / (1 + q), z / (1 + q) * np.sqrt(p * (1 - p) / n + q / (4 * n))
    return float(0.0 if k == 0 else mid - half), float(1.0 if k == n else mid + half)


def rate_interval(k, exposure, a=0.05):
    """Exact Poisson interval for k events in `exposure` units."""
    lo = 0.0 if k == 0 else chi2.ppf(a / 2, 2 * k) / 2
    return float(lo / exposure), float(chi2.ppf(1 - a / 2, 2 * k + 2) / 2 / exposure)


def station_months(features):
    return sum(int(np.count_nonzero(f.col("ok"))) for f in features.values()) / MONTH_S


def sort_alarms(rows, known, within_s=300, within_km=250):
    """Split the level 1 lines of a record into those that go with a known event and false alarms."""
    hit, false = [], []
    for r in rows:
        if r["action"] == "LEVEL1":
            p = r["position"]
            ok = any(abs(r["t0"] - k["t"]) <= within_s and dist_km(p["lat"], p["lon"], k["lat"], k["lon"]) <= within_km for k in known)
            (hit if ok else false).append(r)
    return hit, false
