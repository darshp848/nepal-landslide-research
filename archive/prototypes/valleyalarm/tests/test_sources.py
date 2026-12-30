"""Simulated sources obey the physics they claim to."""
import numpy as np
import pytest

from valleyalarm.simulate import sources as S


def rng(k=0):
    return np.random.default_rng(k)


def test_force_impulse_matches_static_point_load():
    """Integral of the vertical response to a unit impulse = static uplift under a point force (Boussinesq)."""
    v = S.greens("near_Fz")[0]
    r = S.near_km()[0] * 1e3
    mu = 2720 * 3460 ** 2
    static = 1e12 * 0.75 / (2 * np.pi * mu * r)
    assert np.cumsum(v)[:350].sum() == pytest.approx(static, rel=0.25)


def test_landslide_force_has_zero_net_impulse_and_published_peak():
    s = S.landslide(50e6, rng())
    peak = np.hypot(s.f_up, s.f_h).max()
    assert peak == pytest.approx(50e6 * S.ROCK_DENSITY / 0.54, rel=0.1)
    assert abs(s.f_h.sum()) < 0.03 * np.abs(s.f_h).sum()


def test_bigger_slides_push_longer_and_harder():
    a = [S.landslide(5e6, rng(k)) for k in range(40)]
    b = [S.landslide(100e6, rng(k)) for k in range(40)]
    assert np.median([x.duration for x in b]) > 1.3 * np.median([x.duration for x in a])
    assert np.median([x.f_max for x in b]) > 10 * np.median([x.f_max for x in a])


def test_nothing_arrives_before_the_fastest_wave():
    s = S.landslide(100e6, rng())
    lp = S.landslide_lp(s, dist_km=200.0, az_deg=30.0, n=600)
    assert np.abs(lp[:20]).max() < 0.02 * np.abs(lp).max()      # P needs about 25-30 s for 200 km


def test_long_period_amplitude_falls_with_distance():
    s = S.landslide(100e6, rng())
    a = [np.abs(S.landslide_lp(s, d, 0.0, 700)).max() for d in (30, 100, 300)]
    assert a[0] > a[1] > a[2] > 0


def test_short_period_peak_follows_the_local_magnitude_scale():
    """Hutton & Boore 1987: ML 3 at 100 km is 1 mm on a Wood-Anderson seismograph of gain 2080."""
    v = S.pgv_from_ml(3.0, 100.0)
    assert v == pytest.approx(2 * np.pi * S.HF_CENTRE_HZ * 1e-3 / 2080, rel=1e-6)
    assert S.ml_from_pgv(v, 100.0) == pytest.approx(3.0)


def test_same_long_period_size_earthquake_is_far_richer_in_short_periods():
    """This is the whole basis of telling them apart, so the simulator must contain it and say so."""
    q = S.earthquake(4.3, 10.0, rng(1))
    s = S.landslide(100e6, rng(1))
    lq = np.abs(S.earthquake_lp(q, 100.0, 40.0, 600)).max()
    ls = np.abs(S.landslide_lp(s, 100.0, 40.0, 600)).max()
    assert 0.05 < ls / lq < 5
    assert S.earthquake_hf(q, 100.0, 600, 20.0, rng(2)).std() > 5 * S.landslide_hf(s, 100.0, 600, 20.0, rng(2)).std()


def test_teleseism_has_no_short_periods_and_reaches_all_stations():
    t = S.teleseism(6.5, 45, rng(3))
    a = S.teleseism_lp(t, 0.0, 0.0)
    b = S.teleseism_lp(t, 100.0, 0.0)
    assert len(a) == len(b) > 3000
    assert 0.5 < np.abs(a).max() / np.abs(b).max() < 2
