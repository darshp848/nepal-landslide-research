"""The experiments themselves: does the test bench measure what it says?"""
import numpy as np
import pytest

from valleyalarm.config import load_network, load_rule
from valleyalarm.replay import features_from_arrays
from valleyalarm.simulate import experiments as X

NET = load_network("hypothetical8")
RULE = load_rule()


def background(seed=0, level=3e-8):
    rng = np.random.default_rng(seed)
    return dict(t0=1.8e9, fs=20.0, t_event=2400.0, x={s.code: level * rng.standard_normal(3400 * 20) for s in NET.stations})


def test_planting_adds_the_event_and_leaves_the_background_alone():
    """A first version divided the background by the instrument scale twice, and every slide seemed easy to find."""
    b = background()
    y, truth = X.plant(b, NET, 100.0, np.random.default_rng(1))
    for c in b["x"]:
        k = int(b["t_event"] * b["fs"])
        np.testing.assert_array_equal(y[c][:k], b["x"][c][:k])
        assert np.abs(y[c][k:] - b["x"][c][k:]).max() > 0
    a, c = (features_from_arrays(q, 20.0, b["t0"], RULE)["XX.H3..BHZ"].col("hf_noise")[2300] for q in (b["x"], y))
    assert a == c > 1e-9


def test_loud_background_hides_a_slide_that_quiet_background_shows():
    quiet, loud = (X.trial(NET, RULE, 100.0, 5, background=background(level=v)) for v in (3e-8, 3e-5))
    assert quiet["found"] and not loud["found"]
    assert 0 < quiet["delay_s"] < 180 and quiet["error_km"] < 60


def test_trial_is_repeatable():
    a, b = (X.trial(NET, RULE, 30.0, 11) for _ in range(2))
    assert a == b


def test_offline_sweep_counts_the_same_alarms_as_the_engine():
    r = X.trial(NET, RULE, 100.0, 5, keep=True)
    rows = X.judgements(NET, RULE, r["features"], r["t0"], r["t0"] + 3300)
    n = len(X.alarms_from(rows, RULE))
    assert n == sum(q["action"] == "LEVEL1" for q in r["rows"]) == 1
    assert X.alarms_from(rows, RULE.with_(decide=dict(max_d=-3.9))) == []


def test_chance_agreement_grows_with_the_outage_rate_and_matches_the_formula():
    p = [X.silence_by_chance(NET, RULE, "TRISHULI", rate, 1500, seed=1) for rate in (0.0, 0.3, 3.0)]
    assert p[0]["agree"] == 0 and p[0]["agree"] < p[1]["agree"] < p[2]["agree"]
    assert p[1]["agree"] / 1500 == pytest.approx(p[1]["formula"], rel=0.35)


def test_flow_at_table_speed_is_confirmed_and_far_too_slow_flow_is_not():
    f = X.valley_cases(NET, RULE, 1)
    a = X.valley_trial(NET, RULE, f[0], 1.0, seed=1)
    b = X.valley_trial(NET, RULE, f[0], 5.0, seed=1)
    assert a["level2"] and a["window1"] == 1.0 and b["window1"] < 0.5


def test_day_without_a_collapse_has_the_right_length_and_is_never_silent():
    from dataclasses import replace
    x = X.quiet_day(replace(NET, stations=NET.stations[:2]), seed=3, n_s=7200)
    assert {v.size for v in x.values()} == {7200 * 20}
    assert all(np.abs(v.reshape(720, -1)).max(1).min() > 0 for v in x.values())


def test_summary_keeps_its_denominators():
    from valleyalarm.simulate.campaign import summarise
    r = [dict(v=1, found=True, in_time=True, delay_s=50.0, error_km=5.0, inside_r90=True, withdrawn=False)] * 3 + \
        [dict(v=1, found=False, in_time=False, delay_s=None, error_km=None, inside_r90=None, withdrawn=False)]
    s = summarise(r, ["v"])[0]
    assert (s["n"], s["found"], s["missed_share"], s["median_delay_s"]) == (4, 3, 0.25, 50.0)
    assert s["missed_lo"] < 0.25 < s["missed_hi"]


def test_one_alarm_never_counts_for_two_collapses():
    """Two slides 30 s apart raise one alarm. A first count called that "both found"."""
    a, b = dict(t=1000.0, lat=28.3, lon=85.5), dict(t=1030.0, lat=28.3, lon=84.9)
    row = lambda t0: dict(action="LEVEL1", t0=t0, now=t0 + 60)  # noqa: E731
    assert X.pair_outcome([row(1005.0)], a, b) == dict(alarms=1, separate=False)
    assert X.pair_outcome([row(1005.0), row(1028.0)], a, b) == dict(alarms=2, separate=True)
    assert X.pair_outcome([], a, b) == dict(alarms=0, separate=False)


def test_each_planted_collapse_is_also_scored_at_other_limits():
    r = X.trial(NET, RULE, 100.0, 5, sweep=True)
    assert r["sweep"]["index", RULE.decide.max_d] == r["found"] is True
    assert r["sweep"]["force", RULE.decide.min_log_force] is True
    v = [r["sweep"]["force", f] for f in X.SWEEP_FORCE]
    assert v == sorted(v, reverse=True)
