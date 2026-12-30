"""Second key: a site that stops reporting when the flow could have reached it. One silent site alone is never enough."""
import json

import numpy as np
import pytest
from helpers import FS, NET8, QUIET, CALM, SITE, T0, actions, levels, packets, play, slide, valley_rows

from valleyalarm.config import load_places
from valleyalarm.sensor_message import encode, make
from valleyalarm.simulate import scenario
from valleyalarm.simulate import sources as S

N = 4200


@pytest.fixture(scope="module")
def shaking():
    ev = slide()
    return packets(scenario.traces(NET8, N, FS, [ev], np.random.default_rng(0), levels=QUIET, **CALM))


def sites(stop=None, back=None):
    """Heartbeats only. stop / back: site -> second at which it falls silent / returns."""
    out = {}
    for v in NET8.valley_sensors:
        if v.kind == "heartbeat":
            x = np.full(N, np.nan)
            x[::60] = 0.0
            if v.code in (stop or {}):
                x[int(stop[v.code]):int((back or {}).get(v.code, N))] = np.nan
            out[v.code] = x
    return valley_rows(out)


def run(pk, vr):
    return play(sorted(pk + vr, key=lambda p: (p.t_avail, p.code)))


def test_collapse_and_then_silence_at_a_possible_time_reaches_level_2(shaking):
    e = run(shaking, sites(stop={"ST1": 2400 + 260}))       # 12 km in 260 s
    b = levels(e, "LEVEL2")
    assert len(b) == 1 and b[0]["valley"]["key"] == "silence"
    assert "stopped reporting" in b[0]["valley"]["text"] and "no sensor has measured" in b[0]["valley"]["text"].lower()


def test_silent_site_alone_raises_nothing():
    e = play(sites(stop={"ST1": 2660}))
    assert actions(e) == []


def test_all_sites_silent_without_shaking_raises_nothing():
    e = play(sites(stop={v.code: 2660 for v in NET8.valley_sensors}))
    assert actions(e) == []


def test_silence_too_early_for_a_flow_does_not_count(shaking):
    e = run(shaking, sites(stop={"ST2": 2400 + 65}))        # 22 km in one minute: power cut from shaking, not a flow
    assert len(levels(e)) == 1 and levels(e, "LEVEL2") == []


def test_site_that_was_already_silent_does_not_count(shaking):
    e = run(shaking, sites(stop={"ST1": 1000}))
    assert levels(e, "LEVEL2") == []


def test_sites_the_flow_cannot_have_reached_fell_silent_too_so_it_is_a_power_cut(shaking):
    e = run(shaking, sites(stop={"ST1": 2660, "SB1": 2660, "ST3": 2660}))
    assert levels(e, "LEVEL2") == []


def test_strong_earthquake_that_also_cuts_the_power_raises_nothing():
    q = S.earthquake(5.8, 10.0, np.random.default_rng(3))
    pk = packets(scenario.traces(NET8, N, FS, [scenario.Event(2400.0, q, *SITE)], np.random.default_rng(0), levels=QUIET, **CALM))
    e = run(pk, sites(stop={"ST1": 2660, "ST2": 2700}))
    assert levels(e) == [] and levels(e, "LEVEL2") == []


def test_level_is_lowered_again_when_the_silent_site_comes_back(shaking):
    e = run(shaking, sites(stop={"ST1": 2660}, back={"ST1": 3300}))
    assert [a for a, _ in actions(e) if a != "UPDATE"][:3] == ["LEVEL1", "LEVEL2", "LOWER"]


def test_flow_message_from_a_sensor_unit_confirms_level_1(shaking):
    """The unit decides by itself and sends format v1 (docs/sensor_message.md)."""
    e = play(shaking, until=2400 + 200)
    e.feed_message(encode(make("VT1", 1, T0 + 2540, "OK", 1.0)), now=T0 + 2601)
    e.feed_message(encode(make("VT1", 2, T0 + 2600, "FLOW", 20.0)), now=T0 + 2604)
    assert len(levels(e, "LEVEL2")) == 1


def test_unit_that_says_flow_only_because_the_collapse_shook_it_does_not_confirm(shaking):
    """It switched to FLOW with the shaking and keeps saying so while its level fades."""
    e = play(shaking, until=2400 + 130)
    for k in range(12):
        e.feed_message(encode(make("VT1", k, T0 + 2430 + 10 * k, "FLOW", 30.0 * 0.8 ** k)), now=T0 + 2531 + 10 * k)
    assert levels(e, "LEVEL2") == []
    e.feed_message(encode(make("VT1", 20, T0 + 2660, "FLOW", 25.0)), now=T0 + 2662)
    assert len(levels(e, "LEVEL2")) == 1


def test_test_and_fault_messages_never_confirm(shaking):
    e = play(shaking, until=2400 + 200)
    e.feed_message(encode(make("VT1", 1, T0 + 2600, "TEST", 20.0)), now=T0 + 2604)
    e.feed_message(encode(make("VT2", 1, T0 + 2600, "FLOW", 20.0, health=6)), now=T0 + 2605)
    e.feed_message(b"rubbish", now=T0 + 2606)
    d = json.loads(encode(make("NOPE", 1, T0 + 2600, "FLOW", 20.0)))
    e.feed_message(json.dumps(d).encode(), now=T0 + 2607)
    assert levels(e, "LEVEL2") == []
    assert sum(r["action"] == "REFUSED" for r in e.recorder.rows) == 2


def test_message_after_silence_does_not_claim_that_a_flow_was_seen(shaking, tmp_path):
    """No sensor measured anything, and after an earthquake a silent site is often chance (results/simulated)."""
    pk = sorted(shaking + sites(stop={"ST1": 2660}), key=lambda p: (p.t_avail, p.code))
    e = play(pk, out_dir=tmp_path)
    xml = (tmp_path / "cap" / (levels(e, "LEVEL2")[0]["cap_file"] + ".xml")).read_text()
    assert "<certainty>Likely</certainty>" in xml and "Observed" not in xml
    assert "flow confirmed" not in xml.lower() and "not measured" in xml.lower()
    assert "RESEARCH TEST" in xml and "not a life-safety system" in xml
