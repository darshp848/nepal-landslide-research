#!/usr/bin/env python3
"""Replay the collapses and earthquakes of plan.json through C and Python. Writes results/events.json.

    run_events.py            everything
    run_events.py 3 7        only the entries with these numbers, printed and not saved
"""
import io
import json
import math
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import obspy
from obspy import UTCDateTime as U

import data

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ref"))
from detector import Detector, Loudness  # noqa: E402

BEFORE, AFTER = 86400, 1800
CATCH = (-60, 600)          # an alarm counts for the event from 60 s before to 600 s after the listed time


def km(a, b):
    p = math.pi / 180
    x = math.sin((b["lat"] - a["lat"]) * p / 2) ** 2 + math.cos(a["lat"] * p) * math.cos(b["lat"] * p) * math.sin((b["lon"] - a["lon"]) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(x))


def usable(good):
    return good[:BEFORE].mean() >= 0.9 and good[BEFORE - 60:BEFORE + 300].all()


def flat_top(s, a):
    """Share of the raw samples in the loudest 10 s that sit within 5 % of the largest: about 20 % or more is a
    recorder at its limit (or a pure tone), noise-like shaking has 1 % or less."""
    st = obspy.read(io.BytesIO(data.waveform(s, a - 120, a + BEFORE + AFTER + 120)))
    st.trim(U(a) + BEFORE - 60, U(a) + BEFORE + 600)
    best, share = 0, None
    for t in st:
        x = np.abs(t.data - np.median(t.data)).astype(float)
        n = int(10 * t.stats.sampling_rate)
        if len(x) >= n and x.max() > best:
            best = x.max()
            k = max(0, min(len(x) - n, int(np.argmax(x)) - n // 2))
            share = float((x[k:k + n] >= 0.95 * best).mean())
    return share


def networks(s):
    """Some temporary stations are listed under the network of today, but archived under the old one."""
    return [s] + ([dict(s, net="XZ")] if s["net"] == "AK" else [])


def replay(s, t0):
    """One recording through both programs, or the reason why not."""
    a = U(t0) - BEFORE
    try:
        for s in networks(s):
            codes, good = data.velocity_codes(s, a, BEFORE + AFTER)
            if codes is not None:
                break
    except Exception as e:
        return dict(sta=s["sta"], cha=s["cha"], km=s.get("km"), usable=False, why=f"{type(e).__name__}: {str(e)[:80]}")
    head = dict(sta=f"{s['net']}.{s['sta']}", cha=s["cha"], km=s.get("km"))
    if codes is None or not usable(good):
        return dict(head, usable=False, why="no data" if codes is None else f"gaps: {good[:BEFORE].mean():.0%} of the day before, {good[BEFORE - 60:BEFORE + 300].mean():.0%} of the event")
    p = subprocess.run([HERE.parent / "firmware/build/replay"], input=codes.tobytes(), capture_output=True)
    text = p.stdout.decode().splitlines()
    det = Detector()
    for r in Loudness().push(codes):
        det.second(float(r))
    c = [int(x.split()[1]) for x in text if x.startswith("DET")]
    py = [x["t"] for x in det.alarms]
    same = len(c) == len(py) and all(abs(x - y) <= 1 for x, y in zip(c, py))
    # Any second in the window in which the rule is met counts, also when an alarm just before the window means that
    # it is not a new alarm. The decision falls at the end of a second, so 1 s is added to its number.
    met = [t for t in det.met if CATCH[0] <= t + 1 - BEFORE <= CATCH[1]]
    hit = [x for x in det.alarms if met and x["t"] == met[0]]
    near = [e for e in det.episodes + ([det.episode] if det.episode else []) if CATCH[0] - 60 <= e["onset"] - BEFORE <= CATCH[1]]
    r = np.array(det.r)
    out = dict(head, usable=True, exit_code=p.returncode, c_alarms=c, python_alarms=py, same=same,
               alarm_s=met[0] + 1 - BEFORE if met else None, new_alarm=bool(hit),
               decision_after_onset_s=hit[0]["t"] + 1 - hit[0]["onset"] if hit else None,
               by_override=hit[0]["by_override"] if hit else None,
               other_alarms=len(py) - len(hit),
               peak_um_s=float(r[BEFORE - 60:BEFORE + 600].max() / 1000), background_um_s=float(np.median(r[:BEFORE]) / 1000),
               clipped=bool(np.abs(codes[(BEFORE - 60) * 175:(BEFORE + 600) * 175]).max() >= 8388606),
               flat_top=flat_top(s, a),
               node_alarms=[float(x.split()[1]) for x in text if x.startswith("NODE")],
               shifted_alarm_s=[next((int(x.split()[2]) - BEFORE for x in text if x.startswith(f"PHASE {j}") and CATCH[0] <= int(x.split()[2]) - BEFORE <= CATCH[1]), None) for j in (1, 2, 3)],
               sent_ms=[int(x.split()[1]) for x in text if x.startswith("SENT")])
    if near:
        e = max(near, key=lambda e: e["peak"])
        out["episode"] = dict(onset_s=e["onset"] - BEFORE, loud_best=e["loud_best"], top_best=e["top_best"], quake_shaped=e["quake"],
                              peak_um_s=e["peak"] / 1000, limit_um_s=e["limit"] / 1000)
    return out


def pair(a, b, t0):
    """Both records through two linked stations: seconds of the first alarm and of the agreement."""
    with tempfile.TemporaryDirectory() as d:
        for i, s in enumerate((a, b)):
            for v in networks(s):
                codes, _ = data.velocity_codes(v, U(t0) - BEFORE, BEFORE + AFTER, rng=np.random.default_rng(i + 1))
                if codes is not None:
                    break
            codes.tofile(f"{d}/{i}")
        p = subprocess.run([HERE.parent / "firmware/build/replay_pair", f"{d}/0", f"{d}/1", str(BEFORE + CATCH[0]), str(BEFORE + CATCH[1])],
                           capture_output=True, text=True, check=True)
    v = p.stdout.split()
    return dict(first_s=int(v[2]) - BEFORE if int(v[2]) >= 0 else None, agreed_s=int(v[4]) - BEFORE if int(v[4]) >= 0 else None)


def job(k):
    kind, e = JOBS[k]
    t0 = e["t"]
    head = dict(kind=kind, t=t0, **({f: e[f] for f in ("case", "place", "volume_Mm3", "type")} if kind == "collapse" else
                                   {f: e[f] for f in ("id", "mag", "depth", "km")}))
    first, second, tried = None, None, []
    for s in e["stations"]:
        if first and (second or kind != "collapse" or not 1 <= km(first[0], s) <= 10):
            continue
        r = replay(s, t0)
        if not r["usable"]:
            tried.append(r)
        elif not first:
            first = (s, r)
        else:
            second = (s, dict(r, km_from_first=round(km(first[0], s), 1)))
    linked = pair(first[0], second[0], t0) if second else None
    return dict(head, pair=linked, first=first and first[1], second=second and second[1], unusable=tried)


PLAN = json.loads((HERE / "plan.json").read_text())
JOBS = [("collapse", c) for c in PLAN["collapses"]] + [("earthquake", e) for e in PLAN["earthquakes"]]


def fetch(k):
    """Only fill the cache, first choice first."""
    try:
        s, t = JOBS[k][1]["stations"][0], U(JOBS[k][1]["t"])
        data.waveform(s, t - BEFORE - 120, t + AFTER + 120)
    except Exception as e:
        print(k, "fetch:", e)


def main():
    pick = [int(a) for a in sys.argv[1:]] or list(range(len(JOBS)))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(fetch, pick))
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, pick))
    for k, r in zip(pick, res):
        f, g = r["first"], r["second"]
        print(k, r["kind"], r.get("place") or f"M{r['mag']} {r['km']} km", f and (f["sta"], f["km"], "alarm", f["alarm_s"], "same", f["same"], "others", f["other_alarms"],
              "peak", round(f["peak_um_s"], 2), "bg", round(f["background_um_s"], 3), f.get("episode")), g and (g["sta"], "alarm", g["alarm_s"], "same", g["same"], r["pair"]), len(r["unusable"]))
    if len(sys.argv) == 1:
        (HERE.parent / "results").mkdir(exist_ok=True)
        (HERE.parent / "results/events.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
