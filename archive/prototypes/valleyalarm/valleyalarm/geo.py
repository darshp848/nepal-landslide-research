"""Distances and directions on a sphere. Good to about 0.5 %, far better than we locate."""
import numpy as np

R_KM = 6371.0


def dist_km(lat1, lon1, lat2, lon2):
    a, b, c, d = np.radians(lat1), np.radians(lon1), np.radians(lat2), np.radians(lon2)
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 2 * R_KM * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def azimuth_deg(lat1, lon1, lat2, lon2):
    """Direction from point 1 to point 2, clockwise from north."""
    a, b, c, d = np.radians(lat1), np.radians(lon1), np.radians(lat2), np.radians(lon2)
    y = np.sin(d - b) * np.cos(c)
    x = np.cos(a) * np.sin(c) - np.sin(a) * np.cos(c) * np.cos(d - b)
    return np.degrees(np.arctan2(y, x)) % 360
