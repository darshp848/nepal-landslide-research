"""The whole chain on simulated signals. Each number here was chosen before the first run."""
import socket

import numpy as np
import pytest
from helpers import CALM, FS, NET8, QUIET, RULE, SITE, T0, actions, levels, packets, play, slide, valley_rows

from valleyalarm.config import load_places
from valleyalarm.geo import dist_km
from valleyalarm.simulate import scenario
from valleyalarm.simulate import sources as S


def tr(events, n=3600, seed=0, **kw):
    return scenario.traces(NET8, n, FS, events, np.random.default_rng(seed), levels=QUIET, **{**CALM, **kw})


@pytest.fixture(scope="module")
def big():
    return tr([slide()])


def test_big_collapse_raises_level_1_within_three_minutes(big):
    e = play(packets(big))
    a = levels(e)
    assert len(a) == 1
    assert 0 < a[0]["now"] - (T0 + 2400) <= 180
    p = a[0]["position"]
    assert dist_km(p["lat"], p["lon"], *SITE) < 50
    assert len(a[0]["stations"]) >= 3
    assert "TRISHULI" in [z["code"] for z in a[0]["zones"]]


def test_quiet_background_raises_nothing():
    e = play(packets(tr([])))
    assert actions(e) == []


def test_earthquake_of_the_same_long_period_size_raises_nothing():
    q = S.earthquake(4.6, 10.0, np.random.default_rng(3))
    e = play(packets(tr([scenario.Event(2400.0, q, *SITE)])))
    assert levels(e) == []


def test_distant_earthquake_raises_nothing():
    q = S.teleseism(7.0, 45, np.random.default_rng(4))
    e = play(packets(tr([scenario.Event(1500.0, q)], n=5400)))
    assert levels(e) == []


def test_glitch_or_traffic_on_one_station_raises_nothing():
    x = tr([])
    t = np.arange(len(x["XX.H3..BHZ"])) / FS
    x["XX.H3..BHZ"] += 3e-6 * np.exp(-((t - 2500) / 25) ** 2)
    x["XX.H3..BHZ"] += 2e-6 * np.random.default_rng(0).standard_normal(t.size) * (np.abs(t - 2500) < 40)
    e = play(packets(x))
    assert levels(e) == []


def test_one_station_can_never_alarm_even_if_the_rule_file_says_so(big):
    with pytest.raises(ValueError, match="at least 2"):
        play([], rule=RULE.with_(decide=dict(min_stations=1)))


def test_storm_that_grows_slowly_raises_nothing():
    x = tr([], n=7200)
    ramp = 1 + 9 * np.clip((np.arange(int(7200 * FS)) / FS - 1800) / 5400, 0, 1)
    e = play(packets({k: v * ramp for k, v in x.items()}))
    assert levels(e) == []


def test_result_does_not_depend_on_what_comes_later(big):
    pk = packets(big)
    whole = play(pk).recorder.rows
    for cut in (2450, 2500, 2560, 2700):
        e = play(pk, until=cut)
        e.advance(T0 + cut + 0.001)             # run the tick at the cut itself; nothing later has been handed over
        part = e.recorder.rows
        assert part == whole[:len(part)]
        assert all(r["now"] > T0 + cut for r in whole[len(part):])


def test_result_does_not_depend_on_packet_length(big):
    """Same alarm from 1 s and 5 s packets, apart from the waiting time that longer packets add."""
    a, b = levels(play(packets(big, size_s=1.0)))[0], levels(play(packets(big, size_s=5.0)))[0]
    assert abs(a["now"] - b["now"]) <= 8
    assert dist_km(a["position"]["lat"], a["position"]["lon"], b["position"]["lat"], b["position"]["lon"]) < 25


def test_losing_two_stations_still_alarms(big):
    e = play(packets(big, drop=("XX.H3..BHZ", "XX.H4..BHZ")))
    assert len(levels(e)) == 1


def test_below_the_minimum_number_of_stations_nothing_is_raised_and_it_says_so(big):
    e = play(packets(big, drop=[s.code for s in NET8.stations[2:]]))
    assert levels(e) == []
    assert any(r["action"] == "HEALTH" and "blind" in r["reason"] for r in e.recorder.rows)


def test_one_clock_wrong_by_a_minute_still_alarms_near_the_right_place(big):
    e = play(packets(big, clock={"XX.H2..BHZ": -60.0}))
    a = levels(e)
    assert len(a) == 1
    assert dist_km(a[0]["position"]["lat"], a[0]["position"]["lon"], *SITE) < 60


def test_station_with_a_clock_in_the_future_is_shut_out(big):
    e = play(packets(big, clock={"XX.H2..BHZ": 60.0}))
    assert any(r["action"] == "HEALTH" and "clock" in r["reason"] and "H2" in r["reason"] for r in e.recorder.rows)
    assert all("XX.H2..BHZ" not in r["stations"] for r in levels(e))


def test_gap_in_the_nearest_station_does_not_fake_or_hide_the_event(big):
    e = play(packets(big, gaps=[("XX.H3..BHZ", 2380, 2420)]))
    assert len(levels(e)) == 1


# ---- level 2 ---------------------------------------------------------------------------------------------------
def with_valley(flow=True, factor=1.0, seed=0, n=3600, drop=(), net=NET8):
    ev = slide(zone="TRISHULI" if flow else None, speed_factor=factor)
    vx, truth = scenario.valley(net, load_places(), n, [ev], np.random.default_rng(seed), bursts_per_day=0, p_destroyed=0)
    vx = {k: v for k, v in vx.items() if k not in drop}
    pk = packets(tr([ev], n=n)) + valley_rows(vx)
    return sorted(pk, key=lambda p: (p.t_avail, p.code)), truth


def test_valley_sensor_confirms_the_flow_soon_after_it_arrives():
    pk, truth = with_valley()
    e = play(pk)
    b = levels(e, "LEVEL2")
    assert len(b) == 1
    assert 0 < b[0]["now"] - (T0 + truth["VT1"][0]) <= 60
    assert b[0]["valley"]["sensor"] == "VT1"


def test_shaking_from_the_collapse_does_not_count_as_a_flow():
    pk, _ = with_valley(flow=False)
    e = play(pk)
    assert len(levels(e)) == 1 and levels(e, "LEVEL2") == []


@pytest.mark.parametrize("factor", [0.6, 1.8])
def test_measured_speed_corrects_later_arrivals(factor):
    pk, truth = with_valley(factor=factor)
    e = play(pk)
    b = levels(e, "LEVEL2")[0]
    arr = {a["place"]: a for z in b["zones"] for a in z["arrivals"] if z["code"] == "TRISHULI"}
    true = T0 + 2400 + factor * 60 * 47.8
    assert arr["Betrawati"]["from"] <= true <= arr["Betrawati"]["to"]


def test_level_1_without_a_flow_expires_and_is_not_an_all_clear():
    pk, _ = with_valley(flow=False, n=6000)
    e = play(pk)
    x = levels(e, "EXPIRE")
    assert len(x) == 1 and "no flow" in x[0]["reason"].lower()


def test_dead_valley_sensors_are_not_read_as_no_flow():
    pk, _ = with_valley(flow=False, n=4000, drop=("VT1", "VT2", "VT3", "VB1", "VB2"))
    e = play(pk)
    e.advance(T0 + 40000)
    x = levels(e, "EXPIRE")
    assert len(x) == 1 and "no working valley sensor" in x[0]["reason"].lower()


def test_two_valley_sensors_in_downstream_order_can_confirm_without_level_1():
    ev = slide(zone="TRISHULI")
    vx, truth = scenario.valley(NET8, load_places(), 3600, [ev], np.random.default_rng(0), bursts_per_day=0, p_destroyed=0)
    e = play(valley_rows(vx))
    b = levels(e, "LEVEL2")
    assert len(b) == 1 and len(b[0]["valley"]["sensors"]) == 2


def test_one_valley_sensor_alone_raises_nothing():
    ev = slide(zone="TRISHULI")
    vx, _ = scenario.valley(NET8, load_places(), 3600, [ev], np.random.default_rng(0), bursts_per_day=0, p_destroyed=0)
    e = play(valley_rows({"VT1": vx["VT1"]}))
    assert actions(e) == []


# ---- cancel, two events, isolation -------------------------------------------------------------------------------
def test_operator_can_cancel_and_the_record_names_them(big):
    e = play(packets(big), until=2700)
    i = levels(e)[0]["incident"]
    e.cancel(i, who="duty officer", reason="camera shows nothing", now=T0 + 2705)
    c = levels(e, "CANCEL")
    assert c[0]["who"] == "duty officer" and c[0]["incident"] == i
    with pytest.raises(KeyError):
        e.cancel(i, who="x", reason="again", now=T0 + 2706)


def test_two_collapses_in_different_valleys_ten_minutes_apart_give_two_incidents():
    x = tr([slide(), slide(seed=7, t=3000.0, lat=28.53, lon=84.94)], n=4200)
    e = play(packets(x))
    assert len(levels(e)) == 2
    assert len({r["incident"] for r in levels(e)}) == 2


def test_whole_chain_opens_no_network_connection(big, tmp_path, monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    e = play(packets(big), out_dir=tmp_path)
    files = sorted(tmp_path.glob("cap/*.xml"))
    assert len(files) == len([r for r in e.recorder.rows if r.get("cap_file")]) >= 1
    assert (tmp_path / "decisions.jsonl").exists()
    assert "Actual" not in files[0].read_text()


def test_small_earthquake_two_minutes_earlier_does_not_hide_a_collapse():
    """Seen at Taan Fiord, 2015: strong short-period shaking of something else came 115 s before the slide."""
    q = S.earthquake(3.3, 10.0, np.random.default_rng(3))
    e = play(packets(tr([scenario.Event(2400.0 - 130, q, *SITE), slide()])))
    a = levels(e)
    assert len(a) == 1 and 0 < a[0]["now"] - (T0 + 2400) <= 180


def test_glitch_on_one_station_during_a_small_earthquake_raises_nothing():
    """Seen in Alaska, 2014: a small aftershock on six stations while one station had a long-period glitch."""
    q = S.earthquake(2.6, 10.0, np.random.default_rng(3))
    x = tr([scenario.Event(2400.0, q, *SITE)])
    t = np.arange(len(x["XX.H3..BHZ"])) / FS
    x["XX.H3..BHZ"] += 2e-6 * np.where(t > 2412, np.exp(-(t - 2412) / 20) * np.sin((t - 2412) / 6), 0)
    assert levels(play(packets(x))) == []


def test_push_larger_than_any_known_landslide_is_an_earthquake():
    e = play([])
    assert "largest" in e.judge(_pos(log_force=13.2), 1100.0)[0]


def test_two_station_network_needs_the_push_on_one_station_only():
    from valleyalarm.config import load_network, rule_for
    two, many = rule_for(load_network("nepal_open"), RULE).decide, rule_for(NET8, RULE).decide
    assert (two.min_lp_stations, two.min_hf_stations) == (1, 1)
    assert (many.min_lp_stations, many.min_hf_stations) == (RULE.decide.min_lp_stations, RULE.decide.min_hf_stations) == (3, 2)


def _pos(**kw):
    from types import SimpleNamespace as N
    return N(**{**dict(inliers=tuple("ABCD"), n_lp_in=4, n_hf_in=4, p_region=1.0, d_index=-2.5, log_force=11.5, r90_km=40.0, t0=1000.0), **kw})


@pytest.mark.parametrize("bad, word", [(dict(n_hf_in=1), "short-period"), (dict(r90_km=400.0), "position"), (dict(t0=700.0), "slowly")])
def test_what_distant_earthquakes_did_to_a_real_network_is_refused(bad, word):
    """NAMASTE, July 2015: long waves of a far earthquake on all stations plus a local tremor at one of them."""
    e = play([])
    assert e.judge(_pos(), 1100.0) == []
    assert word in " ".join(e.judge(_pos(**bad), 1100.0))


def test_start_time_does_not_depend_on_how_quiet_the_station_is():
    from valleyalarm.engine import _pick
    t = np.arange(600.0)
    env = 100 * np.exp(-((t - 400) / 40) ** 2)
    starts = [_pick(np.hypot(env, n), np.full(600, n), np.ones(600, bool), 4, 2, 0.4, 200)[0] for n in (0.01, 1.0, 10.0)]
    assert max(starts) - min(starts) <= 2


def test_second_larger_pulse_does_not_withdraw_a_true_alarm():
    """Bingham Canyon, 2013: the alarm was right at +14 s and was withdrawn at +84 s when a larger pulse came."""
    first, second = slide(v=60e6, seed=1), slide(v=250e6, seed=1, t=2400.0 + 45)
    e = play(packets(tr([first, second])))
    a = actions(e)
    assert a[0][0] == "LEVEL1" and a[0][1] < 2400 + 120
    assert not [x for x in a if x[0] == "CANCEL"]
