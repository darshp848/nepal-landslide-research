"""One page per corridor in plain words. It says "look here", never that a slope will fall."""
from datetime import timedelta

from . import watch

FLYING = {"A": "flying north", "D": "flying south", "Ascending": "flying north", "Descending": "flying south"}
SHOW_PAIRS = 3       # newest readings per area and viewing direction
SHOW_DAYS = 120      # how far back gaps are listed

HEAD = """This page says where to look. It is **not a warning**, and a quiet page is no proof of safety.
In our blind scan none of 5,574 movement alerts was followed by a known collapse. "Look here" never means a slope will fall."""

BLIND = """## What this tool cannot see
- **Slopes that face the wrong way.** Steep slopes that lean towards the satellite or lie in its shadow give no usable echo. Motion across the line of sight stays invisible.
- **Wet snow, fresh snow and changing ground.** They spoil the comparison of two images; the reading is then missing or wrong.
- **Anything between two images.** The same view returns every 12 days. A slope can start to move and fall in between.
- **Small or slow movement.** Less than about 20 cm between two images is never flagged. In our own checks a slope that later failed had read "still"."""


def _h(x):
    return "unknown" if x is None else f"{x:.0f} h"


def _day(t):
    return t.strftime("%Y-%m-%d %H:%M UTC")


def page(c, files, w, checked, new, results, unread=(), gone=(), failed=(), first=False):
    """checked: when the public list was last read, or None. Everything about lateness is as of then."""
    if checked is None:
        return "\n".join([f"# {c.name}", "", HEAD, "", "The public list has not been read yet for this corridor. Run `check`.", ""] + _movement(c, results, failed) + [BLIND, ""])
    now, st = checked, watch.track_status(files, w, checked)
    L = [f"# {c.name}", "", f"NASA's public file list was read on {_day(now)}. All states below are as of then.", "", HEAD, "", "## New images", ""]
    fresh = [f for f in files if f.name in set(new)]
    if not st:
        L += ["There is no image of this corridor in the public list.", ""]
    elif fresh:
        n = len(fresh)
        L.append(f"First check: {n} file{'s are' if n > 1 else ' is'} already public. The newest passes:" if first else
                 f"**{n} new file{'s' if n > 1 else ''} since the last check**. The newest passes:")
        for p in watch.passes(fresh)[-6:]:
            L.append(f"- {p.day}, track {p.track}, {FLYING[p.direction]}: {sum(f.urgent for f in p.files)} urgent, {sum(not f.urgent for f in p.files)} normal")
        L.append("")
    else:
        L += ["Nothing new since the last check.", ""]
    if st:
        L += ["## Passes", "", "| Track | Satellite | Last image | Urgent files after | Normal files after | Next image due | State |", "|---|---|---|---|---|---|---|"]
        for s in st.values():
            u, n = ([f for f in s.last.files if f.urgent is k and f.level == 2] for k in (True, False))
            state = f"**OVERDUE**: nothing public {(now - s.next_due).total_seconds() / 3600:.0f} h after the pass was due (limit {s.limit_h} h)" if s.state == "overdue" else "no urgent file yet, a normal one may still come" if s.state == "urgent file late" else s.state
            L.append(f"| {s.track} | {FLYING[s.direction]} | {_day(s.last.start)} | {_h(watch.median_delay_h(u)) if u else 'none'} | {_h(watch.median_delay_h(n)) if n else 'none yet'} "
                     f"| {_day(s.next_due)} | {state} |")
        L += ["", "Hours are the middle value from image to public file. Due dates are the last image plus 12 days, not NASA's own plan.", ""]
        old, gaps = (now - timedelta(days=SHOW_DAYS)).strftime("%Y-%m-%d"), []
        for s in st.values():
            if d := [x for x in s.skipped if x >= old]:
                gaps.append(f"- Track {s.track}: no image is public for {', '.join(d)}.")
            for day, m in sorted(s.missing.items()):
                if day >= old:
                    gaps.append(f"- Track {s.track}, {day}: normal files still not public: {', '.join(m)}.")
        L += [f"## Missing in the last {SHOW_DAYS} days", ""] + (gaps or ["Nothing."]) + ["", f"Limits: {w['normal_late_hours']} h, and {w['pair_late_hours']} h for files made from two images (GOFF, GUNW).", ""]
        pairs = sorted((f for f in files if f.product == "GOFF" and f.level == 2 and f.name not in gone), key=lambda f: f.image_start)[-3:]
        if pairs:
            L += ["Newest files for the movement step (download needs your own free NASA login):", ""] + [f"- `{f.name}`" for f in pairs] + [""]
    if unread:
        L += [f"{len(unread)} file name(s) in the list could not be read and are not counted.", ""]
    return "\n".join(L + _movement(c, results, failed) + [BLIND, ""])


def _movement(c, results, failed=()):
    L = ["## Movement in the listed areas", ""]
    if not c.areas:
        return L + ["No area is listed for this corridor.", ""]
    for a in c.areas:
        L += [f"### {a.name}", ""]
        every = [r for r in results if r["area"] == a.id]
        mine = [r for r in every if r["outline"] == a.outline]
        if len(mine) < len(every):
            L += [f"{len(every) - len(mine)} reading(s) belong to an earlier outline of this area and are not shown.", ""]
        bad = [f for f in failed if f["area"] == a.id]
        L += [f"- `{f['file']}` could not be used: {f['why']}. This does not mean that the ground is still." for f in bad] + [""] * bool(bad)
        if not mine and not bad:
            L += ["Not measured: no displacement file has been read for it yet.", ""]
        for d in ("Ascending", "Descending"):
            rs = sorted((r for r in mine if r["direction"] == d), key=lambda r: r["second"])[-SHOW_PAIRS:]
            if rs:
                L += [f"**Seen by the satellite {FLYING[d]}**", ""] + [x for r in rs for x in _reading(r)] + [""]
    return L


def _reading(r):
    made = "MADE-UP FILE, not a real image. " if r["granule"].startswith("MADE_UP") else ""
    L = [f"- {made}{r['first']} to {r['second']} ({r['days']} days, track {r['track']:03d}, {'urgent file, less exact orbit' if r['urgent'] else 'normal file'}):"]
    v = r["view"]
    if v and v["blind"]:
        L.append(f"  - This direction sees the slope badly: {v['blind']}. Do not rely on the numbers below.")
    elif v is None:
        L.append("  - The slope's facing is not in the settings, so the tool cannot say how well this direction sees it.")
    rng, along = r["components"].get("range"), r["components"].get("along_track")
    if rng:
        way = "away from the satellite" if rng["value_cm"] > 0 else "towards the satellite"
        what = f"{abs(rng['value_cm']):.0f} cm {way}, give or take {rng['error_cm']:.0f} cm"
        L.append(f"  - {'**LOOK HERE.** ' if rng['moved'] else 'No clear movement. '}Reading: {what}, from {rng['cells']} of {rng['area_cells']} cells.")
        if rng["moved"] and v and not v["blind"]:
            L.append("  - This fits downhill motion." if rng["value_cm"] * v["share"] > 0 else "  - This is the opposite of downhill motion, so an error is more likely.")
        if rng["contradicted"]:
            L.append("  - **Unclear.** The window sizes in the file contradict each other. Do not rely on this reading.")
    if along:
        L.append(f"  - {'**LOOK HERE.** ' if along['moved'] else 'No clear movement '}along the flight line: {abs(along['value_cm']):.0f} cm, give or take {along['error_cm']:.0f} cm.{' **Unclear:** the window sizes contradict each other.' if along['contradicted'] else ''}")
    if o := [f"{x:+.0f} cm" for x in r["other_layers"].get("range", {}).values() if x is not None]:
        L.append(f"  - The two other window sizes in the file read {' and '.join(o)} (plus means away).")
    if r["refused"]:
        L.append(f"  - No reading for part or all of it: {r['refused']}. This does not mean that it is still.")
    return L
