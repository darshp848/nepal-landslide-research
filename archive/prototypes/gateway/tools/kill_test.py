#!/usr/bin/env python3
"""Mark 9: the program itself is killed with SIGKILL at random moments while alarms come in.

    kill_test.py GATEWAY_PROGRAM [ROUNDS] [BASE_PORT]
Radio frames are made here from docs/message.md of the river unit, not with the gateway's code."""
import json
import os
import random
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "sensornode", "firmware", "tools"))
from read_messages import siphash24  # noqa: E402

KEY = b"EXAMPLE-KEY-0000"


def vote(unit, seq, flow, lasts):
    body = struct.pack("<BHHHhHHH", (2 if flow else 0) << 6 | (1 if flow else 0), 50, 1234, 31, 0, 600, lasts, 0xFFFF)
    f = struct.pack("<BBBBHHB", 0x12, 1, unit, 0x01, 3, seq, 0x06) + body
    return f + struct.pack("<I", siphash24(KEY, f) & 0xFFFFFFFF)


def main():
    program, rounds = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
    base = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
    random.seed(1)
    conf = open(os.path.join(HERE, "..", "port", "gateway.conf"), encoding="ascii").read().replace("two_stations\n", "one_station\n")
    conf = "\n".join(c for c in conf.splitlines() if not c.startswith("unit")) + "\n"
    with tempfile.TemporaryDirectory() as d:
        # One site can raise only one new alarm in ten minutes. So each round is another unit in another box.
        got_all, kills, delays = 0, 0, []
        for k in range(rounds):
            unit = k % 8 + 1
            path = os.path.join(d, "conf")
            with open(path, "w", encoding="ascii") as f:
                f.write(conf + f"unit{unit} = station\n")
            flash, keep, out = (os.path.join(d, f"{n}{k}") for n in ("flash", "keep", "out"))
            receiver = None
            radio = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

            def start():
                return subprocess.Popen([program, path, flash, str(base)], stdout=subprocess.DEVNULL)

            box = start()
            time.sleep(0.15)
            # The first vote reaches the box; then the box is killed 0 to 300 ms later, up to three times.
            # The receiver is not there yet, so nothing can have been acknowledged.
            t0 = time.time()
            radio.sendto(vote(unit, 100, True, 5), ("127.0.0.1", base))
            time.sleep(0.03 + 0.3 * random.random())
            for _ in range(random.randint(1, 3)):
                box.send_signal(signal.SIGKILL)
                box.wait()
                kills += 1
                box = start()
                time.sleep(0.3 * random.random())
            with open(out, "w", encoding="ascii") as f:
                receiver = subprocess.Popen([sys.executable, os.path.join(HERE, "receiver.py"), "--port", str(base + 11), "--keep", keep,
                                             "--lose", "0.3"], stdout=f)
            found = False
            while not found and time.time() - t0 < 60:
                time.sleep(0.1)
                for row in open(out, encoding="ascii"):
                    if row.endswith("\n"):
                        i = json.loads(row)
                        found = found or (i["class"] == "alarm" and json.loads(i["line"])["site"] == f"n1-u{unit}")
            delays.append(time.time() - t0)
            got_all += found
            box.kill()
            receiver.kill()
            box.wait()
            receiver.wait()
            radio.close()
    print(f"{got_all} of {rounds} alarms arrived, {kills} kills, slowest {max(delays):.1f} s")
    return 0 if got_all == rounds else 1


if __name__ == "__main__":
    sys.exit(main())
