"""Rough position, its uncertainty, force, and the earthquake/collapse index."""
import numpy as np
import pytest

from valleyalarm.config import load_rule
from valleyalarm.geo import dist_km
from valleyalarm.locate import Grid, Obs, locate

RULE = load_rule()
STA = {"A": (27.8, 85.28), "B": (27.96, 86.81), "C": (28.2, 84.4), "D": (28.0, 84.9), "E": (27.6, 86.0), "F": (29.0, 85.0)}
SRC = (28.29, 85.53)


def obs(src, names, log_f=11.6, ml=2.7, t0=1000.0, rng=None, shift=None, lp=True, hf=True):
    L, out = RULE.laws, []
    rng = rng or np.random.default_rng(0)
    for n in names:
        d = dist_km(*src, *STA[n])
        s = (shift or {}).get(n, 0.0)
        if lp:
            out.append(Obs(n, *STA[n], "lp", t0 + d / L.lp_v + L.lp_delay + s + rng.normal(0, 3),
                           log_f + L.lp_g0 + L.lp_g1 * np.log10(d) + L.lp_g2 * d + rng.normal(0, .1)))
        if hf:
            from valleyalarm.simulate.sources import pgv_from_ml
            out.append(Obs(n, *STA[n], "hf", t0 + d / L.hf_v + L.hf_delay + s + rng.normal(0, 2),
                           float(np.log10(pgv_from_ml(ml, d) / L.hf_peak_factor) + rng.normal(0, .1))))
    return out


@pytest.fixture(scope="module")
def grid():
    return Grid(centre=(28.2, 85.5), region_km=250.0)


def test_six_stations_find_the_source(grid):
    p = locate(obs(SRC, "ABCDEF"), grid, RULE)
    assert dist_km(p.lat, p.lon, *SRC) < 20
    assert abs(p.t0 - 1000) < 12
    assert p.log_force == pytest.approx(11.6, abs=0.2)
    assert p.p_region > 0.9


def test_uncertainty_is_honest_with_few_stations(grid):
    two, six = locate(obs(SRC, "AB"), grid, RULE), locate(obs(SRC, "ABCDEF"), grid, RULE)
    assert two.r90_km > six.r90_km


def test_stated_uncertainty_covers_the_truth(grid):
    rng = np.random.default_rng(5)
    hit = 0
    for _ in range(60):
        src = (28.2 + rng.uniform(-.8, .8), 85.5 + rng.uniform(-.8, .8))
        p = locate(obs(src, "ABCDEF", rng=rng), grid, RULE)
        hit += dist_km(p.lat, p.lon, *src) <= p.r90_km
    assert hit >= 48       # pass mark written first: at least 80 % inside a circle that claims 90 %


def test_one_bad_clock_does_not_drag_the_position(grid):
    p = locate(obs(SRC, "ABCDEF", shift={"C": 60.0}), grid, RULE)
    assert dist_km(p.lat, p.lon, *SRC) < 35
    assert "C" not in p.inliers and len(p.inliers) == 5


def test_far_source_is_placed_outside_the_region(grid):
    far = (33.5, 85.5)
    p = locate(obs(far, "ABCDEF", log_f=12.5, ml=5.0), grid, RULE)
    assert p.p_region < 0.3


def test_index_separates_collapse_from_earthquake(grid):
    slide = locate(obs(SRC, "ABCDEF", log_f=11.6, ml=2.7), grid, RULE)
    quake = locate(obs(SRC, "ABCDEF", log_f=11.6, ml=4.5), grid, RULE)
    assert slide.d_index < -1.0 < 0 < quake.d_index + 0.4


def test_silent_healthy_station_next_door_argues_against(grid):
    """If the nearest working station should have seen it and did not, the misfit must rise."""
    o = obs(SRC, "BCF")
    quiet = [("A", *STA["A"], 1e-9)]
    p, q = locate(o, grid, RULE), locate(o, grid, RULE, silent=quiet, now=2000.0)
    assert q.log_like < p.log_like - 2


def test_empty_input_gives_none(grid):
    assert locate([], grid, RULE) is None


def test_signal_without_a_start_time_counts_for_strength_only(grid):
    """Shaking that was already there when the push began has a level but no usable start."""
    from dataclasses import replace
    timed = obs(SRC, "ABCDEF")
    p = locate([replace(o, t=np.nan) if o.kind == "hf" else o for o in timed], grid, RULE)
    assert dist_km(p.lat, p.lon, *SRC) < 40
    assert p.ml_hf == pytest.approx(2.7, abs=0.2) and p.n_hf_in == 6


def test_wave_that_reaches_all_stations_at_once_is_not_a_collapse(grid):
    """P wave of a large distant earthquake: same moment, same strength everywhere (seen in 2003, 2015 and 2026)."""
    rng = np.random.default_rng(1)
    o = [Obs(n, *STA[n], k, 1000 + 0.06 * 111 * (STA[n][0] - 28) + rng.normal(0, 3), a + rng.normal(0, .1))
         for n in "ABCDEF" for k, a in (("lp", -6.5), ("hf", -7.2))]
    assert locate(o, grid, RULE).p_region < 0.3
    assert locate(obs(SRC, "ABCDEF"), grid, RULE).p_region > 0.9
