#!/usr/bin/env python3
"""Thirty days of real noise through the whole firmware and through the Python reference.

    run_background.py INDEX [--safe]     one line of `stretches()`; writes results/background/INDEX.json
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from obspy import UTCDateTime as U

import data

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ref"))
from detector import Detector, Loudness  # noqa: E402

DAYS = 30


def stretches():
    out = []
    for b in json.loads((HERE / "plan.json").read_text())["background"]:
        for i in range(b["want"]):
            out.append((b, i))
    return out


def run(b, start, safe, tag):
    """Feed both programs. Returns None if less than 90 % of the data exist."""
    log = open(HERE.parent / "cache" / f"bg_{tag}.log", "w+")
    p = subprocess.Popen([HERE.parent / "firmware/build" / ("replay_safe" if safe else "replay")],
                         stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT)
    loudness, det = Loudness(), Detector()
    rng = np.random.default_rng(12)
    have = 0
    day = lambda d: data.waveform(b, U(start) + d * 86400 - 120, U(start) + (d + 1) * 86400 + 120)
    with ThreadPoolExecutor(2) as ex:
        coming = [ex.submit(day, d) for d in range(DAYS)]
        for d in range(DAYS):
            coming[d].result()
            codes, good = data.velocity_codes(b, U(start) + d * 86400, 86400, rng=rng)
            have += int(good.sum())
            if codes is None:
                codes = np.round(rng.normal(0, data.NOISE, 86400 * data.FS)).astype("<i4")
            if (d + 1) * 86400 - have > 0.1 * DAYS * 86400:
                for c in coming:
                    c.cancel()
                p.kill()
                p.wait()
                return None
            try:
                p.stdin.write(codes.tobytes())
            except BrokenPipeError:       # the C program has died: a failed month, not a missing one
                return dict(station=f"{b['net']}.{b['sta']}", start=start, days=DAYS, safe=safe, crashed=True, exit_code=p.wait(),
                            coverage=have / (DAYS * 86400), end=f"died on day {d + 1}")
            for r in loudness.push(codes):
                det.second(float(r))
            print(tag, start, "day", d + 1, "alarms", len(det.alarms), flush=True)
    p.stdin.close()
    code = p.wait()
    log.seek(0)
    text = log.read().splitlines()
    c_alarms = [int(x.split()[1]) for x in text if x.startswith("DET")]
    return dict(station=f"{b['net']}.{b['sta']}", channel=b["cha"], start=start, days=DAYS, coverage=have / (DAYS * 86400),
                exit_code=code, safe=safe, python_alarms=det.alarms, c_alarms=c_alarms,
                node_alarms=[float(x.split()[1]) for x in text if x.startswith("NODE")],
                shifted_alarms=[[int(x.split()[2]) for x in text if x.startswith(f"PHASE {j}")] for j in (1, 2, 3)],
                sent_ms=[int(x.split()[1]) for x in text if x.startswith("SENT")],
                end=next((x for x in text if x.startswith("END")), text[-5:]),
                episodes=len(det.episodes), background_um_s=det.history.median / 1000)


def main():
    k, safe = int(sys.argv[1]), "--safe" in sys.argv
    (HERE.parent / "cache").mkdir(exist_ok=True)
    out = HERE.parent / "results/background"
    out.mkdir(parents=True, exist_ok=True)
    b, i = stretches()[k]
    (out / f"{k:02d}.json").unlink(missing_ok=True)
    want = b["want"]
    tried = []
    # Each stretch takes its own start day, then every want-th reserve, so that no two share one.
    for start in b["start_days"][i::want]:
        r = run(b, start, safe, k)
        if r is None:
            tried.append(start)
            print(k, start, "has too many gaps", flush=True)
            continue
        r["skipped_for_gaps"] = tried
        (out / f"{k:02d}.json").write_text(json.dumps(r, indent=1) + "\n")
        print(k, "done", r["end"])
        return
    (out / f"{k:02d}.json").write_text(json.dumps(dict(station=f"{b['net']}.{b['sta']}", skipped_for_gaps=tried, failed=True)) + "\n")


if __name__ == "__main__":
    main()
