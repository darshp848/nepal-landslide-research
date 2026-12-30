from datetime import datetime, timedelta, timezone

import pytest

from slopewatch import config, history, watch
from slopewatch.sources import get_source, nisar
from tests_support import rec

UTC = timezone.utc
PAIR = "NISAR_L2_UR_GOFF_030_098_A_016_031_4000_SH_20260912T233918_20260912T233952_20260924T233918_20260924T233952_P05023_F_F_J_001"
SINGLE = "NISAR_L1_PR_RSLC_031_048_D_074_2005_QPDH_A_20260921T125811_20260921T125846_P05023_N_F_J_001"
RAW = "NISAR_L0_UR_RRSD_031_098_A_238S_20260924T233710_20260924T234115_P05023_F_J_001"


def test_pair_file_counts_for_its_newest_image():
    p = nisar.parse_name(PAIR)
    assert (p["urgent"], p["level"], p["product"], p["track"], p["direction"], p["frame"]) == (True, 2, "GOFF", "098", "A", "016")
    assert p["image_start"] == datetime(2026, 9, 24, 23, 39, 18, tzinfo=UTC)
    assert p["image_end"] == datetime(2026, 9, 24, 23, 39, 52, tzinfo=UTC)
    assert p["older_image"] == datetime(2026, 9, 12, 23, 39, 18, tzinfo=UTC)


def test_single_image_and_raw_names():
    s, r = nisar.parse_name(SINGLE), nisar.parse_name(RAW)
    assert (s["urgent"], s["level"], s["product"], s["older_image"]) == (False, 1, "RSLC", None)
    assert (r["urgent"], r["level"], r["track"], r["frame"]) == (True, 0, "098", "")


def test_unknown_name_is_refused_not_guessed():
    assert nisar.parse_name("SOMETHING_ELSE_001") is None


def entry(name, insert):
    return {"umm": {"GranuleUR": name, "ProviderDates": [{"Type": "Insert", "Date": insert}, {"Type": "Update", "Date": "2027-01-01T00:00:00Z"}],
                    "RelatedUrls": [{"URL": "s3://x/a.h5", "Type": "GET DATA VIA DIRECT ACCESS"}, {"URL": "https://nisar.asf.earthdatacloud.nasa.gov/a.h5", "Type": "GET DATA"}]}}


def test_list_follows_pages_and_reports_unread_names():
    pages = [({"items": [entry(PAIR, "2026-09-25T21:11:33.5Z")]}, "next"), ({"items": [entry("ODD", "2026-09-25T21:11:33Z")]}, None)]
    asked = []

    def get(params, after):
        asked.append((params, after))
        return pages[len(asked) - 1]

    files, unread = nisar.list_files([84, 27.5, 86.5, 29], datetime(2025, 10, 1, tzinfo=UTC), get=get)
    assert [f.name for f in files] == [PAIR] and unread == ["ODD"]
    assert files[0].published == datetime(2026, 9, 25, 21, 11, 33, 500000, tzinfo=UTC)
    assert files[0].url == "https://nisar.asf.earthdatacloud.nasa.gov/a.h5"
    assert [a for _, a in asked] == [None, "next"]
    assert dict(asked[0][0])["bounding_box"] == "84,27.5,86.5,29"


def test_a_list_cut_short_is_an_error():
    with pytest.raises(ConnectionError, match="1 of 5"):
        nisar.list_files([84, 27.5, 86.5, 29], datetime(2025, 10, 1, tzinfo=UTC), get=lambda p, a: ({"hits": 5, "items": [entry(PAIR, "2026-09-25T21:11:33Z")]}, None))


def test_passes_join_kinds_and_keep_tracks_apart():
    files = [rec(), rec(urgent=True, delay_h=8), rec(track="048"), rec(when="2026-10-06T23:39"), rec(level=0, urgent=True, when="2026-10-18T23:39")]
    p = watch.passes(files)
    assert [(q.track, q.day, q.urgent, q.normal) for q in p] == [("048", "2026-09-24", False, True), ("098", "2026-09-24", True, True), ("098", "2026-10-06", False, True)]


def test_frames_of_one_flight_across_midnight_are_one_pass():
    assert len(watch.passes([rec(when="2026-09-24T23:59"), rec(when="2026-09-25T00:01")])) == 1


def test_median_delay():
    assert watch.median_delay_h([rec(delay_h=h) for h in (5, 9, 30)]) == 9
    assert watch.median_delay_h([]) is None


W = dict(repeat_days=12, normal_late_hours=96, pair_late_hours=240, urgent_late_hours=24, urgent_expected_after=2)


def test_next_pass_due_waiting_and_overdue():
    f = [rec(when="2026-09-12T23:39"), rec(when="2026-09-24T23:39")]
    due = datetime(2026, 10, 6, 23, 39, tzinfo=UTC)
    states = [watch.track_status(f, W, due + timedelta(hours=h))["098"].state for h in (-1, 50, 97)]
    assert states == ["not yet due", "waiting", "overdue"]
    assert watch.track_status(f, W, due)["098"].next_due == due


def test_missing_urgent_file_is_not_called_overdue_while_a_normal_one_may_come():
    f = [rec(when=w, urgent=True, delay_h=8) for w in ("2026-09-12T23:39", "2026-09-24T23:39")]
    due = datetime(2026, 10, 6, 23, 39, tzinfo=UTC)
    states = [watch.track_status(f, W, due + timedelta(hours=h))["098"].state for h in (20, 30, 97)]
    assert states == ["waiting", "urgent file late", "overdue"]


def test_a_pass_with_level_1_only_does_not_reset_the_clock():
    f = [rec(when="2026-09-24T23:39"), rec(when="2026-10-06T23:39", level=1, product="RSLC")]
    assert watch.track_status(f, W, datetime(2026, 10, 11, 23, 39, tzinfo=UTC))["098"].state == "overdue"


def test_pair_files_get_a_longer_limit_and_frames_are_compared():
    f = [rec(when=w, product=p, frame=fr) for w in ("2026-09-12T23:39", "2026-09-24T23:39") for p in ("GSLC", "GOFF") for fr in ("016", "017")
         if not (w.startswith("2026-09-24") and (fr == "017" or p == "GOFF"))]
    at = lambda d: watch.track_status(f, W, datetime(2026, 9, d, tzinfo=UTC))["098"].missing  # noqa: E731
    assert at(29) == {"2026-09-24": ["GSLC (frame 017)"]}
    late = watch.track_status(f, W, datetime(2026, 10, 6, tzinfo=UTC))["098"].missing
    assert late == {"2026-09-24": ["GSLC (frame 017)", "GOFF (frame 016)", "GOFF (frame 017)"]}


def test_skipped_repeats_are_listed():
    f = [rec(when="2026-07-26T23:39"), rec(when="2026-08-19T23:39")]
    assert watch.track_status(f, W, datetime(2026, 8, 25, tzinfo=UTC))["098"].skipped == ["2026-08-07"]


def test_history_names_new_and_vanished_files(tmp_path):
    h = history.History(tmp_path / "h.csv")
    a, b = rec(), rec(urgent=True, delay_h=8)
    t1, t2 = datetime(2026, 9, 27, tzinfo=UTC), datetime(2026, 11, 1, tzinfo=UTC)
    assert h.update([a, b], t1).new == [a.name, b.name]
    assert history.History(tmp_path / "h.csv").files() == []  # nothing counts as told before it is saved
    h.save()
    again = history.History(tmp_path / "h.csv")
    d = again.update([a], t2)
    assert d.new == [] and d.gone == [b.name] and again.gone() == {b.name}
    again.save()
    # a file that left the public list is still counted, because urgent files are only kept 30 days
    third = history.History(tmp_path / "h.csv")
    assert [f.name for f in third.files()] == [a.name, b.name]
    assert third.files()[1].published == b.published
    assert third.update([a], t2).gone == []


def test_config_and_second_satellite_place():
    c = config.load(config.DEFAULT)
    assert c.corridor("bhotekoshi_trishuli").areas[0].id == "scar_2026"
    with pytest.raises(KeyError):
        c.corridor("nowhere")
    assert get_source("nisar") is nisar
    with pytest.raises(NotImplementedError, match="not built"):
        get_source("sentinel1")
