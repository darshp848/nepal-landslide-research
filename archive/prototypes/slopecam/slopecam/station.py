"""One hour of work on the small computer: read the burst, measure, keep the memory, write one message, stop.

    python -m slopecam.station site.json --burst FOLDER --time 2026-12-24T04:00:00Z [--delete]

Made to be started by a clock chip that switches the computer on once an hour in daylight. Any failure ends in a message
that says CANNOT_SEE with a fault bit, never in silence and never in a guess. It does not take the pictures or send the message:
`outbox/` holds one .bin (28 bytes) and one .txt for each hour, and both are printed. site.json: see example_site.json.
Without a key the messages are signed with the public example key and fault bit 32 is set only if a key file was named but not found.
"""
import argparse, glob, json, os, sys
from datetime import datetime, timezone

import cv2
import numpy as np

from . import message
from .tracker import Files, Layout, Tracker

FAULT = dict(no_pictures=1, memory_lost=2, program=4, clock=8, restarted=16, no_key=32)
KEY = b"EXAMPLE-KEY-0000"


def blank(t):
    return dict(t=t, clear=0.0, state="CANNOT_SEE", pos_cm=None, move_cm=np.zeros((1, 2)), err_cm=np.array([np.nan]), n=0, zone=-1, moved=[],
                unseen=0, total_cm=np.zeros((1, 2)), notes=[])


def layout(c):
    xy, zone, dist = [], [], []
    n = c.get("patch_step_px", 110)
    for z, group in [(-1, c["still_rock"])] + [(i, [b]) for i, b in enumerate(c["zones"])]:
        for b in group:
            x0, y0, x1, y1 = b["box"]
            for y in np.arange(y0 + n / 2, y1, n):
                for x in np.arange(x0 + n / 2, x1, n):
                    xy.append((x, y)); zone.append(z); dist.append(b["distance_m"])
    return Layout(xy, zone, dist, c["pixel_um"] * 1e-3 / c["lens_mm"], c["size"])


def counters(path, when):
    """Start and message numbers, last time. A lost or damaged file starts a new count."""
    n = dict(boot=int(when.timestamp()) // 3600 & 0xFFFF, seq=0, last=0.0, odd=[])
    try:
        d = json.load(open(path))
        if not isinstance(d["odd"], list) or not all(type(x) in (float, int) and np.isfinite(float(x)) for x in d["odd"]):
            return n
        n.update({k: type(n[k])(d[k]) for k in n})
    except Exception:
        pass
    return n


def clock(n, now):
    """True if the time can be used. One odd time (backwards, or more than 60 days ahead) is refused; when three odd times
    in a row fit together, it was the old time that was wrong."""
    if n["last"] == 0 or n["last"] < now < n["last"] + 60 * 86400:
        n["odd"] = []
        return True, False
    n["odd"] = [x for x in n["odd"] if x < now < x + 5 * 86400][-2:] + [now]
    if len(n["odd"]) == 3:
        n["odd"] = []
        return True, True
    return False, False


def measure(c, home, burst, when, reset):
    """Tracker report and fault bits."""
    t, fault, memory = when.timestamp() / 3600, 0, os.path.join(home, "memory")
    tr = Tracker(layout(c), c.get("settings"))
    if os.path.exists(os.path.join(memory, "state.pkl")):
        try:
            tr.load(memory)
        except Exception:
            os.replace(os.path.join(memory, "state.pkl"), os.path.join(memory, "state.bad")); fault |= FAULT["memory_lost"]
            tr = Tracker(layout(c), c.get("settings"))
    if reset:
        tr.forget_after(t)
    pic = Files(sorted(glob.glob(os.path.join(burst, "*.jpg"))))
    pic.im = [i for i in pic.im if i.shape == (c["size"][1], c["size"][0])]
    pic.n = len(pic.im)
    if not pic.n:
        if reset:
            tr.save(memory)  # commit the rewind even without a usable burst
        return dict(blank(t), unseen=len(c["zones"])), fault | FAULT["no_pictures"]
    rep = tr.step(pic, t, int(round(when.hour + when.minute / 60 + c.get("sun_offset_h", 0))) % 24)
    fault |= (FAULT["restarted"] if "restarted" in rep["notes"] else 0) | (FAULT["memory_lost"] if "damaged" in rep["notes"] else 0)
    tr.save(memory)
    return rep, fault


def hour(c, home, burst, when, batt_mv=0):
    """One hour of work. A camera nobody can visit must always say something, so every step may fail without stopping the message."""
    def note(e):
        print("fault:", repr(e), file=sys.stderr)
    count, t = os.path.join(home, "count.json"), when.timestamp() / 3600
    n = counters(count, when)
    rep, fault = blank(t), 0
    fine, reset = clock(n, when.timestamp())
    if not fine:
        fault |= FAULT["clock"]
    else:
        try:
            rep, fault = measure(c, home, burst, when, reset)
        except Exception as e:
            note(e); rep, fault = blank(t), FAULT["program"]
        fault |= FAULT["clock"] if reset else 0
        n["last"] = when.timestamp()
    n["seq"] += 1
    try:
        with open(count + ".new", "w") as f:
            json.dump(n, f); f.flush(); os.fsync(f.fileno())
        os.replace(count + ".new", count)
    except OSError as e:
        note(e); fault |= FAULT["program"]
    key = KEY
    try:
        if c.get("key_file"):
            key = open(c["key_file"], "rb").read()[:16]
            if len(key) != 16:
                raise ValueError("key too short")
    except (OSError, ValueError) as e:
        note(e); key, fault = KEY, fault | FAULT["no_key"]
    f = message.fields(rep)
    b = message.encode(f, key, c["net"], c["unit"], n["boot"], n["seq"], batt_mv, fault)
    s = message.text(f, c["name"], when.strftime("%m%d%H"), fault)
    try:
        os.makedirs(os.path.join(home, "outbox"), exist_ok=True)
        p = os.path.join(home, "outbox", when.strftime("%Y%m%dT%H%M"))
        with open(p + ".bin", "wb") as h:
            h.write(b)
        with open(p + ".txt", "w") as h:
            h.write(s + "\n")
    except OSError as e:                                    # card full: the message is still returned and printed
        note(e)
        fault |= FAULT["program"]
        if rep["state"] != "MOVED":  # retain a measured movement in the fallback
            rep = blank(t)
        f = message.fields(rep)
        b = message.encode(f, key, c["net"], c["unit"], n["boot"], n["seq"], batt_mv, fault)
        s = message.text(f, c["name"], when.strftime("%m%d%H"), fault)
    return rep, b, s, fault


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("site"); a.add_argument("--burst", required=True); a.add_argument("--time", required=True)
    a.add_argument("--battery", type=int, default=0); a.add_argument("--delete", action="store_true", help="remove the burst afterwards")
    a = a.parse_args()
    cv2.setNumThreads(1)
    w = datetime.strptime(a.time, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    rep, b, s, fault = hour(json.load(open(a.site)), os.path.dirname(os.path.abspath(a.site)), a.burst, w, a.battery)
    print(s); print(b.hex(), "faults", fault)
    if a.delete:
        for f in glob.glob(os.path.join(a.burst, "*.jpg")):
            os.remove(f)
