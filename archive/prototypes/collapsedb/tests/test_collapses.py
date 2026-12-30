"""python3 -m pytest tests   (about 10 seconds; needs only pytest)"""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import ask, build, doubles, extract, files, model  # noqa: E402
from core.model import known, none, val  # noqa: E402

LIST = files.read(model.ROOT / "data" / "records.jsonl")


def good():
    f = {"what": "collapse", "name": "Somewhere", "country": "Nowhere", "lat": 28.0, "lon": 85.0, "date_earliest": "2020-05-01", "date_latest": "2020-05-03",
         "kind": "rock", "volume_m3": 50000}
    return model.record("test-1", {k: known(v, "comcat") for k, v in f.items()})


def test_whole_list_passes_and_every_value_has_a_source():
    assert model.check_all(LIST) == {}
    for r in LIST:
        for f in r["fields"].values():
            for g in ([f] if f["status"] in ("known", "looked_none") else []) + f.get("others", []):
                assert g["source"] in model.REGISTRY


def change(field, **kw):
    def do(r):
        r["fields"][field] = {**r["fields"][field], **kw}
    return do


BROKEN = [
    (lambda r: r["fields"].pop("harm"), "missing"),
    (lambda r: r["fields"].update(colour=known("red", "comcat")), "not a field"),
    (change("kind", value="mud"), "Choose one of"),
    (change("kind", status="maybe"), "status"),
    (change("volume_m3", value="50,000"), "plain number"),
    (change("volume_m3", value=0.05), "millions of cubic metres"),
    (change("volume_m3", value=float("nan")), "plain number"),
    (change("volume_m3", source=""), "has no source"),
    (change("volume_m3", source="my-friend"), "not in sources/registry.json"),
    (change("lat", status="not_known"), "either it is known"),
    (change("lat", value=128.0), "outside the possible range"),
    (change("date_latest", value="03.05.2020"), "must look like"),
    (change("date_latest", value="2999-01-01"), "in the future"),
    (change("date_earliest", value="2020-06-01"), "later than the latest"),
    (lambda r: r["fields"].update(date_latest=model.blank()), "must be known"),
    (lambda r: r["fields"].update(harm={"status": "looked_none"}), "nobody was harmed"),
    (lambda r: r["fields"].update(deaths=known(3, "comcat")), "deaths but the harm"),
    (lambda r: r["fields"].update(volume_low_m3=known(90000, "comcat")), "not in order"),
    (change("name", note="see C:\\Users\\me\\file"), "private file path"),
    (change("name", note="this slope is about to fall"), "going to fall"),
    (lambda r: r["fields"].update(image_before=known("2021-01-01", "comcat")), "later than its latest date"),
    (lambda r: (change("lat", value=0)(r), change("lon", value=0)(r)), "both 0"),
    (lambda r: r["fields"].update(seen_by=known([[1], 2], "comcat")), "Give one or more of"),
    (lambda r: r.update(id="Bad Id"), "needs an id"),
]


def test_a_good_record_passes():
    assert model.check(good()) == []


@pytest.mark.parametrize("breaker,words", BROKEN)
def test_broken_records_are_refused_for_the_right_reason(breaker, words):
    r = good()
    breaker(r)
    assert any(words.lower() in t.lower() for t in model.check(r)), model.check(r)


def test_same_id_twice():
    assert "used twice" in str(model.check_all([good(), good()]))


def test_closed_licence_is_refused(monkeypatch):
    monkeypatch.setitem(model.REGISTRY, "closed", {"licence": "CC-BY-NC-4.0", "open": True})
    r = good()
    r["fields"]["kind"]["source"] = "closed"
    assert any("licence" in t for t in model.check(r))


def test_out_and_in_again_changes_nothing():
    raw = (model.ROOT / "data" / "records.jsonl").read_text(encoding="utf-8")
    assert files.dumps(LIST) == raw
    assert files.dumps(files.from_csv(files.to_csv(LIST))) == raw
    assert files.dumps(files.from_geojson(files.to_geojson(LIST))) == raw


def test_awkward_text_survives():
    r = good()
    r["fields"]["name"] = known('A "quoted", name; with\ttab, 冰川 and = sign', "comcat", "12", "007")
    r["fields"]["seen_by"] = known(["photo", "people"], "comcat")
    r["fields"]["harm"] = none("comcat", "", "looked")
    r["fields"]["kind"]["others"] = [{"value": "ice", "source": "chugach", "ref": "1"}]
    t = files.dumps([r])
    assert files.dumps(files.from_csv(files.to_csv([r]))) == t
    assert files.dumps(files.from_geojson(files.to_geojson([r]))) == t


def test_building_twice_gives_the_same_file():
    before = (model.ROOT / "data" / "records.jsonl").read_bytes()
    assert build.build()["refused"] == {}
    assert (model.ROOT / "data" / "records.jsonl").read_bytes() == before


def test_not_known_and_looked_none_stay_apart():
    st = {r["fields"]["harm"]["status"] for r in LIST}
    assert {"not_known", "looked_none", "known"} <= st
    a, b = good(), good()
    b["fields"]["harm"] = none("comcat")
    a["fields"]["warning"] = none("comcat")
    build.merge_into(a, b, False)
    assert a["fields"]["harm"]["status"] == "looked_none" and a["fields"]["warning"]["status"] == "looked_none"


def test_joining_keeps_both_values():
    a, b = good(), good()
    b["fields"]["volume_m3"] = known(70000, "chugach")
    build.merge_sets(a, b)
    f = a["fields"]["volume_m3"]
    assert f["value"] == 50000 and f["others"][0]["value"] == 70000 and f["others"][0]["source"] == "chugach"


def test_no_two_entries_of_one_list_were_joined():
    seen = set()
    for r in LIST:
        for g in [r["fields"]["name"]] + r["fields"]["name"].get("others", []):
            k = (g["source"], g.get("ref"))
            if g["source"] in build.ORDER and g.get("ref") and "table" not in g["ref"] and "section" not in g["ref"]:
                assert k not in seen
                seen.add(k)


def test_finder_keeps_different_clock_times_apart():
    def at(t):
        r = good()
        r["fields"]["date_earliest"] = r["fields"]["date_latest"] = known(t, "comcat")
        return doubles.key(r)
    assert doubles.compare(at("2020-05-01T10:00:00"), at("2020-05-01T10:01:00")) is not None
    assert doubles.compare(at("2020-05-01T10:00:00"), at("2020-05-01T12:00:00")) is None


def test_glacier_dates():
    import datetime as dt
    row = lambda **k: {**dict(day=None, month=None, year=None, date_min=None, date_max=None), **k}
    assert extract.gf_dates(row(month="July", year=2019, date_min=dt.datetime(2019, 9, 7), date_max="20/07/2019"))[:2] == ("2019-07-09", "2019-07-20")
    assert extract.gf_dates(row(date_min=dt.datetime(1905, 6, 17), date_max=dt.datetime(1905, 6, 18)))[:2] == ("1995-01-01", "1996-12-31")
    assert extract.gf_dates(row(month="May", year=1975, day=3))[:2] == ("1975-05-03", "1975-05-03")


def test_questions_agree_with_a_plain_count():
    quiet = lambda *_: None
    c = [r for r in LIST if val(r, "what") == "collapse"]
    assert ask.again(LIST, quiet)["repeats"] == sum(bool(val(r, "earlier_here")) for r in c)
    s = ask.station(LIST, quiet)
    assert len(s["yes"]) + s["none"] + s["not_known"] == len(c)
    i = ask.images(LIST, quiet)
    assert all("seismometer" not in val(r, "seen_by") for r in c if r["id"] in set(i["only"]))


def test_no_standing_slopes():
    assert all(val(r, "date_latest") for r in LIST)


def test_example_file_is_fine():
    raw = files.from_csv((model.ROOT / "examples" / "one_collapse.csv").read_text(encoding="utf-8"))
    assert model.check(model.record(raw[0]["id"], copy.deepcopy(raw[0]["fields"]))) == []


HEAD = "record,field,status,value,source,ref,note,place_in_list\n"


@pytest.mark.parametrize("text,words", [
    ("", "empty"), ("a,b\n1,2\n", "Missing: record"), (HEAD, "no values"), (HEAD + "x-1,name,known,A,comcat,,,abc\n", "place_in_list"),
    (HEAD + "x-1,name,known,A,comcat,,,1\n", "has to come first"), (HEAD + "x-1,name,known,A\n", "columns"),
    (HEAD + "x-1,name,known,A,comcat,,,\nx-1,name,known,B,comcat,,,\n", "second time"), (HEAD + ",name,known,A,comcat,,,\n", "no record")])
def test_unreadable_files_are_explained(text, words):
    with pytest.raises(files.Unreadable, match=words):
        files.from_csv(text)


def test_semicolon_file_from_a_spreadsheet():
    r = files.from_csv("record;field;status;value;source\nx-1;lat;known;46.5;comcat\n")
    assert r[0]["fields"]["lat"]["value"] == 46.5


def test_adding_asks_about_a_near_double_even_when_the_size_differs():
    b = next(r for r in LIST if r["id"] == "usgs-349")
    c = copy.deepcopy(b)
    c["fields"]["volume_m3"] = known(400000, "comcat")
    c["fields"]["lat"]["value"] += 0.08
    assert doubles.compare(doubles.key(b), doubles.key(c), doubles.SETTINGS["add"]) is not None


def test_no_pointer_to_standing_slopes():
    text = files.dumps(LIST)
    import csv
    for r in csv.DictReader(open(build.REPO / "data/forecast/catalogue.csv", encoding="utf-8")):
        if r["label_failed"] != "1":
            assert r["id"] not in text and r["name"] not in text
