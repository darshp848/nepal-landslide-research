"""Figures are drawn from the result tables, name their kind of evidence, and pool counts before dividing."""
import pytest

pytest.importorskip("matplotlib")
from valleyalarm import plots
from valleyalarm.simulate.campaign import write_csv


def curve(path, k, sm):
    write_csv(path, [dict(limit="force", value=v, level1=k, station_months=sm) for v in (10.0, 10.5)], "REAL")


def test_rates_of_several_months_are_pooled_by_counts(tmp_path):
    curve(tmp_path / "hiclimb2003_2003_07-08_curve.csv", 3, 10.0)
    curve(tmp_path / "hiclimb2003_2004_01_curve.csv", 0, 5.0)
    r = plots.pooled_rates(tmp_path, ["hiclimb2003"], "force")
    assert r[10.5]["level1"] == 3 and r[10.5]["station_months"] == 15.0
    assert r[10.5]["rate"] == pytest.approx(0.2) and r[10.5]["lo"] < 0.2 < r[10.5]["hi"]


def test_share_reached_by_time_counts_the_missed_ones_too():
    t = [dict(found="True", delay_s="50"), dict(found="True", delay_s="150"), dict(found="False", delay_s=""), dict(found="False", delay_s="")]
    assert plots.share_by_time(t, [40, 60, 200]) == [0.0, 0.25, 0.5]
