"""Local magnitude from short-period shaking, after Hutton & Boore 1987 (southern California).

The scale is used as a common yardstick, not as a calibrated Himalayan magnitude.
"""
import numpy as np

HF_CENTRE_HZ = 2.5      # turns displacement into velocity. With it, 27 Alaskan test earthquakes measured at 3-8 Hz come out
                        # 0.4 below their catalogue magnitude; only differences between events matter here


def pgv_from_ml(ml, r_km):
    """Peak ground velocity (m/s) from the ML scale of Hutton & Boore 1987 (southern California)."""
    r = np.maximum(r_km, 5.0)
    log_a_mm = ml - 1.110 * np.log10(r / 100) - 0.00189 * (r - 100) - 3.0
    return 2 * np.pi * HF_CENTRE_HZ * 10 ** log_a_mm * 1e-3 / 2080


def ml_from_pgv(v, r_km):
    r = np.maximum(r_km, 5.0)
    return np.log10(v * 1e3 * 2080 / (2 * np.pi * HF_CENTRE_HZ)) + 1.110 * np.log10(r / 100) + 0.00189 * (r - 100) + 3.0
