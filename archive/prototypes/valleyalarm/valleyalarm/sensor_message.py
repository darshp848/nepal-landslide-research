"""Valley sensor message, version 1. Format: docs/sensor_message.md."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import re
from datetime import datetime, timezone

VERSION, MAX_BYTES, FUTURE_S = 1, 240, 120
STATES = ("OK", "WATCH", "FLOW", "FAULT", "TEST")
FIELDS = {"v", "site", "seq", "t", "state", "level", "unit", "interval", "batt", "health", "sig"}
NO_CLOCK, RESTARTED = 8, 64


class BadMessage(ValueError):
    pass


def make(site, seq, t, state, level, unit="ratio", interval=60, batt=None, health=0):
    return dict(v=VERSION, site=site, seq=seq, t=datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                state=state, level=level, unit=unit, interval=interval, batt=batt, health=health)


def _sign(d, key):
    body = json.dumps({k: v for k, v in d.items() if k != "sig"}, sort_keys=True, separators=(",", ":"))
    return hmac.new(key, body.encode(), hashlib.sha256).hexdigest()[:32]


def encode(d: dict, key: bytes | None = None) -> bytes:
    d = dict(d, sig=_sign(d, key) if key else "")
    b = json.dumps(d, separators=(",", ":")).encode()
    if len(b) > MAX_BYTES:
        raise BadMessage(f"{len(b)} bytes, limit {MAX_BYTES}")
    return b


def _is_int(x, lo, hi):
    return isinstance(x, int) and not isinstance(x, bool) and lo <= x <= hi


def _is_num(x):
    return x is None or (isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x))


def decode(b: bytes, key: bytes | None = None) -> dict:
    """Checked message with two extra fields: time (epoch s) and usable (its level and state may be believed)."""
    if len(b) > MAX_BYTES:
        raise BadMessage("too long")
    try:
        d = json.loads(b.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise BadMessage(f"not JSON: {e}") from None
    if not isinstance(d, dict) or set(d) != FIELDS:
        raise BadMessage("wrong set of fields")
    if d["v"] != VERSION or isinstance(d["v"], bool):
        raise BadMessage(f"unknown version {d['v']!r}")
    checks = dict(site=isinstance(d["site"], str) and re.fullmatch(r"[A-Za-z0-9_-]{1,16}", d["site"]) is not None,
                  seq=_is_int(d["seq"], 0, 2 ** 32 - 1), state=d["state"] in STATES, level=_is_num(d["level"]),
                  unit=d["unit"] in ("ratio", "m"), interval=_is_int(d["interval"], 1, 3600), batt=_is_num(d["batt"]),
                  health=_is_int(d["health"], 0, 255), sig=isinstance(d["sig"], str))
    for k, good in checks.items():
        if not good:
            raise BadMessage(f"bad {k}")
    try:
        d["time"] = datetime.strptime(d["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        raise BadMessage("bad t") from None
    if key is not None:
        plain = {k: d[k] for k in FIELDS}
        if not hmac.compare_digest(_sign(plain, key).encode(), d["sig"].encode()):
            raise BadMessage("signature missing or wrong")
    h = d["health"]
    d["usable"] = d["state"] in ("OK", "WATCH", "FLOW") and not (h & 6 == 6 or h & NO_CLOCK)
    return d


class Reader:
    """Decode plus the checks that need memory: order of messages and the clock."""

    def __init__(self, keys: dict):
        self.keys, self.last = keys, {}

    def read(self, b: bytes, now: float) -> dict:
        try:
            site = json.loads(b.decode("utf-8")).get("site")
        except (UnicodeDecodeError, ValueError, AttributeError):
            site = None
        d = decode(b, self.keys.get(site) if isinstance(site, str) else None)
        if d["time"] > now + FUTURE_S:
            raise BadMessage("time in the future")
        seq, time = self.last.get(d["site"], (-1, -math.inf))
        if d["seq"] <= seq:
            if not d["health"] & RESTARTED:
                raise BadMessage("seq did not go up")
            if d["time"] <= time and not d["health"] & NO_CLOCK:     # without a clock the message is not usable anyway
                raise BadMessage("restart message is older than the last one")
        self.last[d["site"]] = (d["seq"], d["time"])
        return d
