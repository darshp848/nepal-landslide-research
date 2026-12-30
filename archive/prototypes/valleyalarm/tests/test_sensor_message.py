import json

import pytest

from valleyalarm.sensor_message import MAX_BYTES, BadMessage, Reader, decode, encode, make

T = 1787712940.0
KEY = b"test key, not a secret"


def test_round_trip_with_signature():
    b = encode(make("VT1", 1, T, "FLOW", 18.2), KEY)
    m = decode(b, KEY)
    assert (m["site"], m["state"], m["level"], m["time"]) == ("VT1", "FLOW", 18.2, T)
    assert len(b) <= MAX_BYTES


def test_example_in_the_document_is_valid():
    from pathlib import Path
    text = (Path(__file__).parents[1] / "docs" / "sensor_message.md").read_text(encoding="utf-8")
    assert decode(text.split("```json\n")[1].split("\n```")[0].encode())["site"] == "VT1"


@pytest.mark.parametrize("change", [dict(v=2), dict(state="flow"), dict(site="a b"), dict(seq=-1), dict(level="high"),
                                    dict(interval=0), dict(t="yesterday"), dict(extra=1), dict(unit="ft"), dict(health=300), dict(level=float("nan"))])
def test_wrong_fields_are_refused(change):
    d = json.loads(encode(make("VT1", 1, T, "OK", 1.0)))
    d.update(change)
    with pytest.raises(BadMessage):
        decode(json.dumps(d).encode())


def test_missing_field_and_rubbish_are_refused():
    d = json.loads(encode(make("VT1", 1, T, "OK", 1.0)))
    del d["seq"]
    for b in (json.dumps(d).encode(), b"\xff\xfe", b"[]", b"", b"x" * 1000):
        with pytest.raises(BadMessage):
            decode(b)


def test_changed_or_unsigned_message_fails_when_the_site_has_a_key():
    b = encode(make("VT1", 1, T, "OK", 1.0), KEY)
    with pytest.raises(BadMessage, match="signature"):
        decode(b.replace(b'"OK"', b'"FLOW"'), KEY)
    with pytest.raises(BadMessage, match="signature"):
        decode(encode(make("VT1", 1, T, "OK", 1.0)), KEY)


def test_repeat_and_old_messages_are_refused_but_a_restart_is_not():
    r = Reader({})
    r.read(encode(make("VT1", 5, T, "OK", 1.0)), now=T)
    for seq in (5, 4):
        with pytest.raises(BadMessage, match="seq"):
            r.read(encode(make("VT1", seq, T + 60, "OK", 1.0)), now=T + 60)
    assert r.read(encode(make("VT1", 0, T + 60, "OK", 1.0, health=64)), now=T + 60)["seq"] == 0


def test_old_restart_message_cannot_be_replayed():
    r = Reader({})
    old = encode(make("VT1", 0, T, "FLOW", 9.0, health=64))
    r.read(old, now=T)
    r.read(encode(make("VT1", 1, T + 60, "OK", 1.0)), now=T + 60)
    with pytest.raises(BadMessage, match="older"):
        r.read(old, now=T + 61)


def test_time_in_the_future_is_refused():
    with pytest.raises(BadMessage, match="future"):
        Reader({}).read(encode(make("VT1", 5, T + 500, "FLOW", 9.0)), now=T)


def test_usable_flag():
    ok = decode(encode(make("VT1", 1, T, "FLOW", 9.0)))
    assert ok["usable"]
    for kw in (dict(state="FAULT"), dict(state="TEST"), dict(health=6), dict(health=8)):
        a = dict(state="FLOW", health=0)
        a.update(kw)
        assert not decode(encode(make("VT1", 1, T, a["state"], 9.0, health=a["health"])))["usable"]
