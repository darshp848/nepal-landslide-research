"""The command line: every subcommand works offline, writes to files only, and says that this is a research test."""
import json
import sys

import numpy as np
import pytest

from valleyalarm import cli
from valleyalarm.record import verify


def run(capsys, *argv):
    code = cli.main([str(a) for a in argv])
    return code, capsys.readouterr().out


def test_demo_goes_from_collapse_to_level_2_and_writes_a_record_that_verifies(tmp_path, capsys):
    code, out = run(capsys, "demo", "--out", tmp_path / "d")
    assert code == 0
    assert "SIMULATED" in out and "LEVEL1" in out and "LEVEL2" in out and "not a life-safety system" in out.lower()
    assert verify(tmp_path / "d" / "decisions.jsonl") > 3
    caps = sorted((tmp_path / "d" / "cap").glob("*.xml"))
    assert caps and all("<status>Test</status>" in c.read_text() for c in caps)
    code, out = run(capsys, "verify", tmp_path / "d" / "decisions.jsonl")
    assert code == 0 and "unchanged" in out


def test_demo_refuses_to_write_into_an_older_record(tmp_path, capsys):
    (tmp_path / "decisions.jsonl").write_text("something\n")
    with pytest.raises(SystemExit):
        run(capsys, "demo", "--out", tmp_path)
    assert (tmp_path / "decisions.jsonl").read_text() == "something\n"


def test_verify_finds_a_changed_line(tmp_path, capsys):
    from valleyalarm.record import Recorder
    r = Recorder(tmp_path / "r.jsonl")
    for k in range(3):
        r.write(dict(now=k, action="NOTE"))
    lines = (tmp_path / "r.jsonl").read_text().splitlines()
    d = json.loads(lines[1])
    d["now"] = 77
    lines[1] = json.dumps(d, sort_keys=True)
    (tmp_path / "r.jsonl").write_text("\n".join(lines) + "\n")
    code, out = run(capsys, "verify", tmp_path / "r.jsonl")
    assert code == 1 and "line 2" in out


def test_actions_table_shows_break_even_and_that_the_values_are_placeholders(capsys):
    code, out = run(capsys, "actions", "--caught1", 0.7, "--false1", 12, "--caught2", 0.5, "--false2", 0.1)
    assert code == 0 and "PLACEHOLDER" in out and "BANK" not in out and "Evacuate the river bank" in out
    assert "TOO MANY FALSE ALARMS" in out


def test_replay_of_an_archive_from_the_command_line(tmp_path, capsys):
    obspy = pytest.importorskip("obspy")
    from valleyalarm.config import load_network
    net, rng = load_network("nepal_open"), np.random.default_rng(0)
    t0 = obspy.UTCDateTime(2026, 5, 1)
    st = obspy.Stream()
    for s in net.stations:
        n, a, loc, c = s.code.split(".")
        st += obspy.Trace((50 * rng.standard_normal(20 * 1800)).astype("int32"), dict(network=n, station=a, location=loc, channel=c, sampling_rate=20.0, starttime=t0))
    (tmp_path / "a").mkdir()
    st.write(str(tmp_path / "a" / "x.mseed"), "MSEED")
    code, out = run(capsys, "replay", tmp_path / "a", "--network", "nepal_open", "--from", "2026-05-01T00:00:00", "--to", "2026-05-01T00:30:00", "--out", tmp_path / "o")
    assert code == 0 and "level 1: 0" in out and "REAL" in out
    assert verify(tmp_path / "o" / "decisions.jsonl") >= 1


def test_live_uses_the_chosen_source_and_stops_when_it_ends(tmp_path, capsys, monkeypatch):
    from valleyalarm.sources import fdsn
    seen = {}

    def poll(network, base, until, **kw):
        seen.update(base=base, network=network.name)
        yield None
    monkeypatch.setattr(fdsn, "poll", poll)
    code, _ = run(capsys, "live", "--source", "fdsn", "--server", "GEOFON", "--network", "nepal_open", "--minutes", 1, "--out", tmp_path)
    assert code == 0 and seen == dict(base="GEOFON", network="nepal_open")


def test_package_works_without_obspy_and_matplotlib(tmp_path):
    import subprocess
    code = "import sys; sys.modules['obspy']=None; sys.modules['matplotlib']=None; from valleyalarm import cli; sys.exit(cli.main(['actions']))"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True).returncode == 0
