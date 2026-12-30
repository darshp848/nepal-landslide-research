"""What people would read: arrival ranges, message text, CAP files, and the decision record."""
import json
from pathlib import Path

import pytest

from valleyalarm import cap, messages
from valleyalarm.arrivals import arrivals, table_minutes
from valleyalarm.config import load_places
from valleyalarm.record import Recorder, verify

PLACES = load_places()
T0 = 1787712730.0     # 2026-08-26T02:52:10Z


def info(level=1, **kw):
    d = dict(incident="VA-20260826T025210-1", level=level, now=T0 + 90, t0=T0, lat=28.3, lon=85.5, r90_km=25.0,
             size_class="L", volume_mm3=(40, 250), zones=[dict(code="TRISHULI", name="Bhote Koshi - Trishuli", share=0.8,
             arrivals=arrivals("TRISHULI", T0, PLACES))], stations=["KKN", "EVN"], valley=None, expires=T0 + 7200,
             rule="abc", simulated=True)
    d.update(kw)
    return d


# ---- arrival ranges ------------------------------------------------------------------------------------------
def test_ranges_come_from_the_table():
    a = {x["place"]: x for x in arrivals("TRISHULI", T0, PLACES)}
    assert a["Syabrubesi"]["from"] == pytest.approx(T0 + 12.8 * 60)
    assert a["Syabrubesi"]["to"] == pytest.approx(T0 + 22.8 * 60)


def test_measured_speed_rescales_places_further_down_and_widens_them():
    a = {x["place"]: x for x in arrivals("TRISHULI", T0, PLACES, factor=2.0, spread=(0.8, 1.25))}
    assert a["Betrawati"]["from"] == pytest.approx(T0 + 42.8 * 60 * 2 * 0.8)
    assert a["Betrawati"]["to"] == pytest.approx(T0 + 52.8 * 60 * 2 * 1.25)


def test_table_time_rises_with_distance():
    m = [table_minutes("TRISHULI", km, PLACES) for km in (5, 10, 22, 35, 69)]
    assert m == sorted(m) and 6 < m[2] < 9.5


def test_unknown_valley_has_no_arrivals():
    assert arrivals("NOWHERE", T0, PLACES) == []


# ---- text ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kind", ["level1", "level2", "level2_silence", "update", "cancel", "expire"])
def test_every_template_says_it_is_research_and_not_life_safety(kind):
    m = messages.render(kind, info(2 if kind == "level2" else 1), reason="test")
    for part in (m["headline"], m["description"]):
        assert "RESEARCH TEST" in part
    assert "not a life-safety system" in m["description"]


def test_level1_does_not_claim_a_flow():
    m = messages.render("level1", info())
    assert "not confirmed" in m["description"].lower()
    assert "Syabrubesi" in m["description"] and "check" in m["headline"].lower()


def test_expiry_is_not_an_all_clear():
    assert "not an all-clear" in messages.render("expire", info(), reason="x")["description"].lower()


def test_nepali_slot_stays_empty_until_a_named_native_speaker_has_reviewed_it(tmp_path):
    assert messages.nepali("level1", info()) is None
    t = json.loads(messages.data_text("templates_ne.json"))
    t["level1"] = {"headline": "X {incident}", "description": "Y", "instruction": "Z"}
    f = tmp_path / "ne.json"
    f.write_text(json.dumps(t))
    with pytest.raises(messages.NotReviewed):
        messages.nepali("level1", info(), f)
    t["reviewed_by"], t["reviewed_on"] = "A. Reviewer", "2026-12-24"
    f.write_text(json.dumps(t))
    assert messages.nepali("level1", info(), f)["headline"].startswith("X VA-")


# ---- CAP 1.2 -------------------------------------------------------------------------------------------------
def schema():
    etree = pytest.importorskip("lxml.etree")
    return etree, etree.XMLSchema(etree.parse(str(Path(__file__).with_name("CAP-v1.2.xsd"))))


@pytest.mark.parametrize("kind,msg_type", [("level1", "Alert"), ("level2", "Update"), ("update", "Update"), ("cancel", "Cancel"), ("expire", "Update")])
def test_cap_files_validate_against_the_oasis_schema(kind, msg_type):
    etree, xsd = schema()
    refs = [] if msg_type == "Alert" else [("VA-1", T0)]
    x = cap.build(kind, info(2 if kind == "level2" else 1), seq=3, references=refs, reason="r")
    doc = etree.fromstring(x.encode())
    xsd.assertValid(doc)
    ns = {"c": "urn:oasis:names:tc:emergency:cap:1.2"}
    assert doc.findtext("c:msgType", namespaces=ns) == msg_type
    assert doc.findtext("c:status", namespaces=ns) == "Test"
    assert doc.findtext("c:scope", namespaces=ns) == "Restricted"


def test_cap_refuses_to_be_a_real_alert():
    for bad in ("Actual", "actual", "System"):
        with pytest.raises(ValueError):
            cap.build("level1", info(), seq=1, status=bad)


def test_cap_escapes_text():
    etree, xsd = schema()
    i = info()
    i["zones"][0]["name"] = "A <b> & c"
    xsd.assertValid(etree.fromstring(cap.build("level1", i, seq=1).encode()))


# ---- record --------------------------------------------------------------------------------------------------
def test_record_is_chained_and_tampering_shows(tmp_path):
    f = tmp_path / "r.jsonl"
    r = Recorder(f)
    for k in range(4):
        r.write(dict(now=T0 + k, action="WATCH", n=k))
    assert verify(f) == 4
    lines = f.read_text().splitlines()
    lines[1] = lines[1].replace('"n": 1', '"n": 9')
    f.write_text("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="line 2"):
        verify(f)


def test_record_continues_after_restart(tmp_path):
    f = tmp_path / "r.jsonl"
    Recorder(f).write(dict(now=1.0, action="A"))
    Recorder(f).write(dict(now=2.0, action="B"))
    assert verify(f) == 2


def test_note_on_real_input_is_true_for_live_data_as_well():
    from valleyalarm import cap
    info = dict(incident="VA-1", level=1, now=1.8e9, t0=1.8e9 - 50, lat=28.3, lon=85.5, r90_km=30.0, size_class="L", volume_mm3=(30, 200), zones=[], stations=["A", "B"],
                valley=None, expires=1.8e9 + 3600, rule="ab" * 32, simulated=False)
    x = cap.build("level1", info, 1)
    assert "Input was real data" in x and "replay" not in x


def test_rule_is_the_one_frozen_before_the_held_out_runs():
    from pathlib import Path

    from valleyalarm.config import load_rule
    text = (Path(__file__).parents[1] / "PREREGISTRATION.md").read_text(encoding="utf-8")
    assert load_rule().sha256 in text
