import json
import re
from datetime import datetime, timedelta, timezone

from slopewatch import cli, config, history, madeup, measure, report
from tests_support import rec

UTC = timezone.utc
CFG = config.load()


def page(files, now, results=(), new=(), **kw):
    return report.page(CFG.corridor("bhotekoshi_trishuli"), files, CFG.watch, now, list(new), list(results), **kw)


def test_page_in_plain_words():
    f = [rec(when="2026-09-12T23:39", urgent=True, delay_h=8), rec(when="2026-09-24T23:39", urgent=True, delay_h=9), rec(when="2026-09-24T23:39")]
    assert "no urgent file yet" in page(f, datetime(2026, 10, 9, tzinfo=UTC))
    t = page(f, datetime(2026, 10, 11, tzinfo=UTC), new=[f[1].name])
    assert "OVERDUE" in t and "2026-10-06" in t and "1 new file" in t
    for need in ("look here", "face the wrong way", "wet snow", "12 days", "not a warning"):
        assert need in t.lower(), need
    assert not re.search(r"will (fall|collapse|fail)|about to|imminent", t.lower().replace("never means a slope will fall", ""))


def test_page_without_any_file():
    assert "no image" in page([], datetime(2026, 10, 9, tzinfo=UTC)).lower()


def measured(tmp_path, **kw):
    s = madeup.scene(3, noise=0.3, **kw)
    p = tmp_path / f"{kw.get('direction', 'A')}.h5"
    madeup.write(p, s)
    return measure.to_dict(measure.measure_file(p, config.Area("scar_2026", "x", s.outline), CFG.measure)) | dict(outline=CFG.corridor("bhotekoshi_trishuli").areas[0].outline)


def setup_check(tmp_path, monkeypatch, files):
    from slopewatch.sources import nisar
    monkeypatch.setattr(nisar, "list_files", lambda box, since: (files, []))
    return ["--data", str(tmp_path), "check", "--corridor", "bhotekoshi_trishuli"], tmp_path / "reports" / "bhotekoshi_trishuli.md"


def recent(days=3, **kw):
    return rec(when=(datetime.now(UTC) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M"), **kw)


def test_page_without_a_check_does_not_claim_to_have_looked(tmp_path, capsys):
    madeup.write(tmp_path / "a.h5", madeup.scene(1, noise=0.3))
    cli.main(["--data", str(tmp_path), "measure", "--corridor", "bhotekoshi_trishuli", str(tmp_path / "a.h5")])
    t = (tmp_path / "reports" / "bhotekoshi_trishuli.md").read_text()
    assert "has not been read yet" in t and "no image" not in t.lower()


def test_old_check_is_dated_as_old(tmp_path, monkeypatch, capsys):
    args, out = setup_check(tmp_path, monkeypatch, [recent(40)])
    cli.main(args)
    st = tmp_path / "history" / "bhotekoshi_trishuli.state.json"
    d = json.loads(st.read_text())
    old = datetime.now(UTC) - timedelta(days=30)
    st.write_text(json.dumps(d | dict(checked_at=old.isoformat())))
    madeup.write(tmp_path / "a.h5", madeup.scene(1, noise=0.3))
    cli.main(["--data", str(tmp_path), "measure", "--corridor", "bhotekoshi_trishuli", str(tmp_path / "a.h5")])
    t = out.read_text()
    assert f"read on {old:%Y-%m-%d}" in t and "OVERDUE" not in t


def test_redrawn_area_and_box_drop_what_belonged_to_the_old_ones(tmp_path, monkeypatch, capsys):
    args, out = setup_check(tmp_path, monkeypatch, [recent(track="170")])
    cli.main(args)
    madeup.write(tmp_path / "a.h5", madeup.scene(3, noise=0.3, shift_range_cm=50, outline=CFG.corridor("bhotekoshi_trishuli").areas[0].outline))
    cli.main(["--data", str(tmp_path), "measure", "--corridor", "bhotekoshi_trishuli", str(tmp_path / "a.h5")])
    assert "LOOK HERE.**" in out.read_text()
    text = config.DEFAULT.read_text().replace("85.5201", "85.4201").replace("[85.25, 28.10", "[85.26, 28.10")
    (tmp_path / "s.toml").write_text(text)
    setup_check(tmp_path, monkeypatch, [recent(track="098")])
    cli.main(["--settings", str(tmp_path / "s.toml"), *args])
    t = out.read_text()
    assert "LOOK HERE.**" not in t and "| 170 |" not in t and "| 098 |" in t and "earlier outline" in t


def test_failed_file_is_named_on_the_page_and_good_ones_are_kept(tmp_path, capsys):
    madeup.write(tmp_path / "a.h5", madeup.scene(1, noise=0.3))
    (tmp_path / "b.h5").write_text("x")
    cli.main(["--data", str(tmp_path), "measure", "--corridor", "bhotekoshi_trishuli", str(tmp_path / "b.h5"), str(tmp_path / "a.h5")])
    t = (tmp_path / "reports" / "bhotekoshi_trishuli.md").read_text()
    assert "b.h5" in t and "not an HDF5" in t and "MADE-UP" in t


def test_vanished_file_is_not_offered(tmp_path):
    f = recent()
    now = datetime.now(UTC)
    assert f.name in page([f], now) and f.name not in page([f], now, gone={f.name})


def test_news_survive_a_failed_report(tmp_path, monkeypatch, capsys):
    args, out = setup_check(tmp_path, monkeypatch, [recent()])
    real = report.page
    monkeypatch.setattr(report, "page", lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    assert cli.main(args) == 3
    monkeypatch.setattr(report, "page", real)
    cli.main(args)
    assert "First check: 1 file" in out.read_text()


def test_contradiction_is_said(tmp_path):
    r = measured(tmp_path, shift_range_cm=50)
    r["components"]["range"] |= dict(contradicted=True, moved=False)
    t = page([], datetime(2026, 10, 9, tzinfo=UTC), [r])
    assert "contradict" in t and "LOOK HERE.**" not in t


def test_two_viewing_directions_stay_apart(tmp_path):
    r = [measured(tmp_path, shift_range_cm=50), measured(tmp_path, direction="Descending")]
    t = page([], datetime(2026, 10, 9, tzinfo=UTC), r)
    up, down = t.index("flying north"), t.index("flying south")
    assert "LOOK HERE.**" in t[up:down] and "LOOK HERE.**" not in t[down:]
    assert "away from the satellite" in t[up:down] and "cm, give or take" in t


def test_blind_view_and_refusal_are_said(tmp_path):
    r = measured(tmp_path)
    r["view"] = dict(share=0.1, blind="downhill motion here runs almost across the line of sight")
    r["refused"], r["components"] = "range: too few", {}
    t = page([], datetime(2026, 10, 9, tzinfo=UTC), [r])
    assert "almost across" in t and "No reading" in t and "does not mean that it is still" in t


def test_check_command_end_to_end(tmp_path, monkeypatch, capsys):
    now = datetime.now(UTC)
    f = rec(when=(now - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"))
    from slopewatch.sources import nisar
    monkeypatch.setattr(nisar, "list_files", lambda box, since: ([f], []))
    assert cli.main(["--data", str(tmp_path), "check", "--corridor", "bhotekoshi_trishuli"]) == 0
    assert "First check: 1 file is already public" in (tmp_path / "reports" / "bhotekoshi_trishuli.md").read_text()
    assert cli.main(["--data", str(tmp_path), "check", "--corridor", "bhotekoshi_trishuli"]) == 0
    assert "Nothing new" in (tmp_path / "reports" / "bhotekoshi_trishuli.md").read_text()
    assert len(history.History(tmp_path / "history" / "bhotekoshi_trishuli.csv").files()) == 1


def test_measure_command_keeps_results_and_survives_a_bad_file(tmp_path, capsys):
    a = CFG.corridor("bhotekoshi_trishuli").areas[0]
    s = madeup.scene(1, noise=0.3)
    madeup.write(tmp_path / "a.h5", s)
    (tmp_path / "b.h5").write_text("x")
    code = cli.main(["--data", str(tmp_path), "measure", "--corridor", "bhotekoshi_trishuli", str(tmp_path / "a.h5"), str(tmp_path / "b.h5")])
    out = capsys.readouterr().out
    assert code == 1 and "not an HDF5" in out and a.id in (tmp_path / "measured" / "bhotekoshi_trishuli.json").read_text()


def test_unknown_corridor_is_a_plain_message(capsys):
    assert cli.main(["check", "--corridor", "nope"]) == 2
    assert "no corridor 'nope'" in capsys.readouterr().err


def test_measuring_does_not_wipe_the_news_of_the_last_check(tmp_path, monkeypatch, capsys):
    now = datetime.now(UTC)
    f = rec(when=(now - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"))
    from slopewatch.sources import nisar
    monkeypatch.setattr(nisar, "list_files", lambda box, since: ([f], []))
    madeup.write(tmp_path / "a.h5", madeup.scene(1, noise=0.3))
    base = ["--data", str(tmp_path)]
    cli.main([*base, "check", "--corridor", "bhotekoshi_trishuli"])
    cli.main([*base, "measure", "--corridor", "bhotekoshi_trishuli", str(tmp_path / "a.h5")])
    t = (tmp_path / "reports" / "bhotekoshi_trishuli.md").read_text()
    assert "First check: 1 file" in t and "MADE-UP" in t
