#!/usr/bin/env python3
"""settings.json -> firmware/include/hs_settings.h.  --check only compares the two."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / "firmware/include/hs_settings.h"


def butterworth2(kind, f0, fs):
    """Second-order Butterworth, bilinear transform with pre-warping: b0 b1 b2 a1 a2."""
    k = math.tan(math.pi * f0 / fs)
    n = 1 / (1 + math.sqrt(2) * k + k * k)
    b = (n, -2 * n, n) if kind == "high" else (k * k * n, 2 * k * k * n, k * k * n)
    return (*b, 2 * (k * k - 1) * n, (1 - math.sqrt(2) * k + k * k) * n)


def load():
    return json.loads((ROOT / "settings.json").read_text())


def header(s):
    sen, sh, ep, du = s["sensor"], s["shape"], s["episode"], s["duration"]
    fs = sen["samples_per_second"]
    unit = sen["nm_s_per_code"] / sen["prescale"]  # nm/s in one internal step
    q29 = lambda kind, f: "{ " + ", ".join(str(round(v * 2**29)) for v in butterworth2(kind, f, fs)) + " }"
    x10 = lambda v: round(v * 10)
    d = [
        ("SPS", fs), ("PRESCALE", sen["prescale"]),
        ("HP_COEF", q29("high", s["band"]["low_hz"])), ("LP_COEF", q29("low", s["band"]["high_hz"])),
        ("NM_PER_STEP_Q20", round(unit * 2**20)),
        ("BG_DAYS", s["background"]["days"]), ("LEARN_MIN", s["background"]["learn_min"]),
        ("RECENT_MIN", s["background"]["recent_min"]),
        ("TIMES_BG_X10", x10(s["loud"]["times_background"])), ("TIMES_RECENT_X10", x10(s["loud"]["times_recent"])),
        ("FLOOR_STEPS", round(s["loud"]["at_least_um_s"] * 1000 / unit)),
        ("LOUD_S", du["loud_s"]), ("LOUD_OF_S", du["out_of_s"]),
        ("TOP_X10", x10(sh["top_fraction"])), ("TOP_NEED_S", sh["top_need_s"]), ("TOP_WINDOW_S", sh["top_window_s"]),
        ("SHARP_X10", x10(sh["sharp_jump"])), ("WAVE_X10", x10(sh["wave_jump"])),
        ("WAVE1_S", sh["first_wave_within_s"]), ("WAVE2_MIN_S", sh["second_wave_min_s"]),
        ("WAVE2_MAX_S", sh["second_wave_max_s"]), ("JUMP_PART_X10", x10(sh["jump_fraction"])),
        ("OVERRIDE_TOP_S", sh["override_top_s"]),
        ("START_LOUD", ep["start_loud"]), ("START_WINDOW", ep["start_window"]), ("END_QUIET_S", ep["end_quiet_s"]),
        ("EPISODE_MAX_S", ep["max_s"]), ("MERGE_S", ep["merge_s"]),
        ("PARTNER", s["pair"]["partner"]), ("PAIR_WINDOW_MS", s["pair"]["onset_window_s"] * 1000),
        ("PAIR_REMEMBER_MS", s["pair"]["remember_s"] * 1000), ("PAIR_SUSPECT", int(s["pair"]["accept_suspect"])),
    ]
    for k, v in s["radio"].items():
        d.append((k[:-2].upper() + "_MS", v * 1000) if k.endswith("_s") else (k.upper(), v))
    c = s["care"]
    d += [("COIL_TEST_MS", c["coil_test_s"] * 1000), ("COIL_OHM", c["coil_ohm"]), ("RING_MIN_DMV", c["ring_min_dmv"]),
          ("BG_MAX_NM", round(c["background_max_um_s"] * 1000)), ("BATT_LOW_MV", c["battery_low_mv"]),
          ("BATT_OFF_MV", c["battery_off_mv"]), ("BATT_ON_MV", c["battery_on_mv"]),
          ("LISTEN_ONLY", int(s["trial"]["listen_only"]))]
    assert du["out_of_s"] <= sh["top_window_s"] <= 60 and s["background"]["recent_min"] <= 9
    lines = ["/* Written by tools/make_settings.py from settings.json. Do not edit by hand. */",
             "#ifndef HS_SETTINGS_H", "#define HS_SETTINGS_H", ""]
    lines += [f"#define HS_{k} {v}{'' if str(v)[0] == '{' else 'u'}" for k, v in d]
    return "\n".join(lines + ["", "#endif", ""])


if __name__ == "__main__":
    text = header(load())
    if "--check" in sys.argv:
        same = HEADER.exists() and HEADER.read_text() == text
        print("settings.json and hs_settings.h", "agree" if same else "DIFFER: run tools/make_settings.py")
        sys.exit(0 if same else 1)
    HEADER.write_text(text)
