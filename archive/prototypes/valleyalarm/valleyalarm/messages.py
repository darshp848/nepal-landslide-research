"""Message text from templates. English ships with the package; Nepali stays empty until a person has reviewed it."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import data_text

NPT = timezone(timedelta(hours=5, minutes=45))
KINDS = ("level1", "level2", "level2_silence", "update", "cancel", "expire")


class NotReviewed(RuntimeError):
    pass


def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def local(t):
    return datetime.fromtimestamp(t, NPT).strftime("%H:%M")


def _zones(info):
    if not info["zones"]:
        return "No valley in the arrival table lies near this position, so no arrival times can be given."
    out = []
    if len(info["zones"]) > 1:
        out.append("The position is too rough to choose between these valleys.")
    for z in info["zones"]:
        rows = [f"{a['place']} {local(a['from'])}-{local(a['to'])}" for a in z["arrivals"] if a["to"] > info["now"]]
        gone = len(z["arrivals"]) - len(rows)
        s = f"{z['name']}: if a flow is coming, the front could arrive (Nepal time) at " + "; ".join(rows) + "." if rows \
            else f"{z['name']}: every arrival window in the table has passed or is empty."
        if rows and gone:
            s += f" {gone} place(s) further up may already have been reached."
        out.append(s)
    out.append("These ranges come from one past event per valley; a flow can be faster or slower.")
    return " ".join(out)


def _fields(info, reason):
    lo, hi = info["volume_mm3"]
    v = info.get("valley")
    return dict(incident=info["incident"], level=info["level"], t0=utc(info["t0"]), lat=info["lat"], lon=info["lon"],
                r90=info["r90_km"], size_class=info["size_class"], vol=f"roughly {lo:.0f} to {hi:.0f} million m3",
                n_stations=len(info["stations"]), zones=_zones(info), reason=reason,
                valley_name=v["zone_name"] if v else "", confirm=v["text"] if v else "")


def _fill(template, info, reason):
    f = _fields(info, reason)
    return {k: template[k].format(**f) for k in ("headline", "description", "instruction")}


def key(info):
    """What lifted this to level 2: "measured", "silence" or None."""
    return (info.get("valley") or {}).get("key")


def _template(kind, info):
    """Level 2 from a silent site has its own text: nobody has measured that flow."""
    return "level2_silence" if kind == "level2" and key(info) == "silence" else kind


def render(kind, info, reason=""):
    return _fill(json.loads(data_text("templates_en.json"))[_template(kind, info)], info, reason)


def nepali(kind, info, path=None, reason=""):
    """Nepali text, or None while the slot is empty. Refuses text that nobody has signed for."""
    t = json.loads(Path(path).read_text(encoding="utf-8") if path else data_text("templates_ne.json"))
    kind = _template(kind, info)
    if not t.get(kind):
        return None
    if not (t.get("reviewed_by") and t.get("reviewed_on")):
        raise NotReviewed("Nepali text present but reviewed_by / reviewed_on are empty")
    return _fill(t[kind], info, reason)
