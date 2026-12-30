"""Common Alerting Protocol 1.2 files. Written to disk only. Status is always Test or Exercise, never Actual."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from . import messages

SENDER = "valleyalarm-research-software@example.invalid"      # .invalid can never be a real address (RFC 2606)
ALLOWED_STATUS = ("Test", "Exercise")
_TYPE = {"level1": "Alert", "level2": "Update", "update": "Update", "cancel": "Cancel", "expire": "Update"}


def _iso(t):
    return datetime.fromtimestamp(int(t), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def _info_block(lang, text, kind, info, sizes):
    level2 = info["level"] == 2 and kind in ("level2", "update")
    seen = level2 and messages.key(info) == "measured"
    urgency, severity, certainty, response = (
        ("Immediate", "Extreme", "Observed" if seen else "Likely", "Evacuate") if level2 else
        ("Past", "Unknown", "Unknown", "Monitor") if kind in ("cancel", "expire") else
        ("Immediate", "Severe", "Possible", "Assess"))
    e = [("language", lang), ("category", "Geo"), ("event", "Slope collapse and valley flow (research test)"),
         ("responseType", response), ("urgency", urgency), ("severity", severity), ("certainty", certainty),
         ("effective", _iso(info["now"])), ("onset", _iso(info["t0"])), ("expires", _iso(max(info["expires"], info["now"] + 60))),
         ("senderName", "valleyalarm research software, not an authority"),
         ("headline", text["headline"]), ("description", text["description"]), ("instruction", text["instruction"])]
    x = "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in e)
    x += "".join(f"<parameter><valueName>{k}</valueName><value>{escape(str(v))}</value></parameter>" for k, v in sizes)
    x += (f"<area><areaDesc>{escape('; '.join(z['name'] for z in info['zones']) or 'No valley in table')}</areaDesc>"
          f"<circle>{info['lat']:.3f},{info['lon']:.3f} {info['r90_km']:.1f}</circle></area>")
    return f"<info>{x}</info>"


def identifier(incident, seq):
    return f"{incident}-{seq:03d}"


def build(kind, info, seq, references=(), reason="", status="Test", nepali_path=None) -> str:
    if status not in ALLOWED_STATUS:
        raise ValueError(f"status {status!r} refused: this software may only write {ALLOWED_STATUS}")
    head = [("identifier", identifier(info["incident"], seq)), ("sender", SENDER), ("sent", _iso(info["now"])),
            ("status", status), ("msgType", _TYPE[kind]), ("source", "valleyalarm rule " + str(info["rule"])[:16]),
            ("scope", "Restricted"), ("restriction", "Research use only. Do not distribute as a warning."),
            ("note", "RESEARCH TEST. Not a life-safety system. " + ("Input was SIMULATED." if info["simulated"] else "Input was real data."))]
    refs = " ".join(f"{SENDER},{i},{_iso(t)}" for i, t in references)
    if _TYPE[kind] != "Alert" and refs:
        head.append(("references", refs))
    head.append(("incidents", info["incident"]))
    sizes = [("level", info["level"]), ("sizeClass", info["size_class"]), ("simulatedInput", str(info["simulated"]).lower()),
             ("stations", " ".join(info["stations"])), ("ruleSha256", info["rule"])]
    body = _info_block("en", messages.render(kind, info, reason), kind, info, sizes)
    ne = messages.nepali(kind, info, nepali_path, reason)
    if ne:
        body += _info_block("ne", ne, kind, info, sizes)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">'
            + "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in head) + body + "</alert>\n")


def write(folder, xml: str, name: str) -> Path:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"{name}.xml"
    if p.exists():
        raise FileExistsError(f"{p} exists; a CAP file is never overwritten")
    p.write_text(xml, encoding="utf-8")
    return p
