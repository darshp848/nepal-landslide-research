"""Rates with honest denominators."""
import numpy as np
import pytest

from valleyalarm import stats


def test_share_interval_matches_known_values():
    # Wilson 95 %: 8 of 10 -> 0.490 .. 0.943 (Brown, Cai & DasGupta 2001 style check by hand)
    lo, hi = stats.share_interval(8, 10)
    assert lo == pytest.approx(0.490, abs=0.002) and hi == pytest.approx(0.943, abs=0.002)
    assert stats.share_interval(0, 0) == (0.0, 1.0)
    assert stats.share_interval(0, 20)[0] == 0.0


def test_rate_interval_matches_known_values():
    # exact Poisson 95 %: 0 events -> 0 .. 3.689, 3 events -> 0.619 .. 8.767
    assert stats.rate_interval(0, 1.0) == (0.0, pytest.approx(3.689, abs=0.001))
    lo, hi = stats.rate_interval(3, 2.0)
    assert lo == pytest.approx(0.619 / 2, abs=0.001) and hi == pytest.approx(8.767 / 2, abs=0.001)


def test_station_months_count_only_hours_with_usable_data():
    from types import SimpleNamespace as N
    ok = np.r_[np.ones(86400 * 15, bool), np.zeros(86400 * 15, bool)]
    f = N(col=lambda c: ok)
    assert stats.station_months({"A": f, "B": f}) == pytest.approx(30 * 86400 / stats.MONTH_S)


def test_alarm_near_a_known_event_is_not_a_false_alarm():
    rows = [dict(action="LEVEL1", now=1100.0, t0=1000.0, position=dict(lat=28.3, lon=85.5)),
            dict(action="LEVEL1", now=9100.0, t0=9000.0, position=dict(lat=28.3, lon=85.5))]
    hit, false = stats.sort_alarms(rows, [dict(t=1010.0, lat=28.29, lon=85.53)])
    assert [r["t0"] for r in hit] == [1000.0] and [r["t0"] for r in false] == [9000.0]
