"""Simulated background and scenarios."""
import numpy as np
import pytest

from valleyalarm.config import load_network, load_places
from valleyalarm.features import FeatureConfig, StationFeatures
from valleyalarm.simulate import noise, scenario
from valleyalarm.simulate import sources as S

CFG = FeatureConfig(lp_band=(0.015, 0.06))


def test_noise_model_tables_agree_with_obspy():
    sp = pytest.importorskip("obspy.signal.spectral_estimation")
    for table, f in ((noise.NLNM, sp.get_nlnm), (noise.NHNM, sp.get_nhnm)):
        p, db = f()
        ok = (p > 0.11) & (p < 1000)
        np.testing.assert_allclose(noise.model_db(table, p[ok]), db[ok], atol=0.02)


def test_noise_hits_the_requested_level_in_both_bands():
    x = noise.station_noise(7200, 20.0, lp_nms=60, hf_nms=20, rng=np.random.default_rng(0),
                            weather=0, glitches_per_day=0, bursts_per_day=0)
    f = StationFeatures(20.0, CFG)
    f.push(0, x)
    assert np.median(f.col("lp_env")[600:]) * 1e9 == pytest.approx(60, rel=0.25)
    assert np.median(f.col("hf_env")[600:]) * 1e9 == pytest.approx(20, rel=0.25)


def test_noise_blocks_join_without_a_step():
    x = noise.station_noise(3 * noise.BLOCK_S, 2.0, lp_nms=60, hf_nms=20, rng=np.random.default_rng(0),
                            glitches_per_day=0, bursts_per_day=0)
    d = np.abs(np.diff(x))
    assert d.max() < 8 * d.std() + d.mean() * 8


def test_scenario_plants_the_event_at_the_right_time_and_place():
    net = load_network("hypothetical8")
    rng = np.random.default_rng(1)
    s = S.landslide(100e6, rng)
    ev = [scenario.Event(600.0, s, 28.29, 85.53)]
    clean = scenario.traces(net, 1200, 20.0, ev, rng, with_noise=False)
    near = min(net.stations, key=lambda q: scenario.dist_km(q.lat, q.lon, 28.29, 85.53))
    far = max(net.stations, key=lambda q: scenario.dist_km(q.lat, q.lon, 28.29, 85.53))
    assert np.abs(clean[near.code][:11980]).max() < 1e-12
    assert np.abs(clean[near.code]).max() > np.abs(clean[far.code]).max()


def test_flow_reaches_valley_sensor_at_table_time_times_factor():
    net, places = load_network("hypothetical8"), load_places()
    rng = np.random.default_rng(2)
    s = S.landslide(100e6, rng)
    v = next(q for q in net.valley_sensors if q.kind == "geophone" and q.zone == "TRISHULI")
    out, truth = scenario.valley(net, places, 4000, [scenario.Event(500.0, s, 28.29, 85.53, zone="TRISHULI", speed_factor=1.5)], rng)
    from valleyalarm.arrivals import table_minutes
    assert truth[v.code] == [pytest.approx(500 + 1.5 * 60 * table_minutes("TRISHULI", v.km, places))]
    x = out[v.code]
    t = int(truth[v.code][0])
    assert np.nanmedian(x[t + 60:t + 200]) > 5 * np.nanmedian(x[:400])
