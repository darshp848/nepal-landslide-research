#!/usr/bin/env python3
"""Do the lines that come out at the far end satisfy the alarm software's own reader (pull request 2)?

    check_with_valleyalarm.py FOLDER_WITH_sensor_message.py PACKETS
PACKETS: one packet a line in hexadecimal, last column (test/with_units or sim/judge)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, sys.argv[1])
import receiver  # noqa: E402
import sensor_message as sm  # noqa: E402

KEY = b"EXAMPLE-LINE-KEY"


def main():
    r = receiver.Receiver(KEY, b"EXAMPLE-PACKET-KEY")
    keys = {f"n1-{u}": KEY for u in ("gw", *(f"u{i}" for i in range(1, 9)))}
    reader, good, late, bad, states = sm.Reader(keys), 0, 0, 0, {}
    for row in open(sys.argv[2], encoding="ascii"):
        for item in r.packet(bytes.fromhex(row.split()[-1]))[0]:
            if "line" not in item:
                continue
            line = item["line"].encode()
            try:
                d = reader.read(line, now=2e9)
                good += 1
                states[d["state"]] = states.get(d["state"], 0) + 1
            except sm.BadMessage as e:
                if "seq did not go up" in str(e) or "older" in str(e):
                    late += 1  # overtaken by newer news of the same site, or the same line as update and as alarm
                else:
                    bad += 1
                    print(e, json.loads(line))
    print(f"alarm software's own reader: {good} lines taken, {late} overtaken by newer ones, {bad} refused for another reason; {states}")
    return 1 if bad or not good else 0


if __name__ == "__main__":
    sys.exit(main())
