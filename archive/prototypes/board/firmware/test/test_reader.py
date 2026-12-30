#!/usr/bin/env python3
"""Round trip: the real recorder writes, tools/read_flash.py reads, every sample must agree."""
import csv
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../tools"))
import read_flash as R  # noqa: E402

done = failed = 0


def check(ok, text):
    global done, failed
    done += 1
    if not ok:
        failed += 1
        print("FAIL " + text)


def tool(*a):
    return subprocess.run([sys.executable, os.path.join(HERE, "../tools/read_flash.py"), *a], capture_output=True, text=True)


def main():
    writer = sys.argv[1]
    with tempfile.TemporaryDirectory() as d:
        img, truth = os.path.join(d, "flash.bin"), os.path.join(d, "truth.csv")
        size = 512  # pages in the ring; three starts go round its end
        with open(img, "wb") as f:
            f.write(b"\xff" * size * 256)
        at = 400
        for boot in (65534, 65535, 0):  # the start counter wraps too
            at = int(subprocess.run([writer, img, truth, str(at), str(boot), str(size)], check=True,
                                    capture_output=True, text=True).stdout)
        want = {}
        with open(truth, newline="") as f:
            for boot, ms, code in csv.reader(f):
                want[(int(boot), int(ms))] = int(code)
        r = tool(img, "--csv", os.path.join(d, "csv"), "--mseed", os.path.join(d, "ms"))
        print(r.stdout, end="")
        check(r.returncode == 0 and "6 recordings" in r.stdout and " 0 problems" in r.stdout, r.stdout + r.stderr)
        groups, bad = R.recordings(R.load(img)[0])
        check(not bad and [g[0].boot for g in groups] == [65534, 65534, 65535, 65535, 0, 0], "order of the starts")
        n, scale = 0, R.nm_per_code()
        shifts = set()
        for g in groups:
            truth_here = sorted((ms, c) for (b, ms), c in want.items() if b == g[0].boot)
            ms = [m for m, _ in truth_here]
            i = ms.index(g[0].ms)
            for p in g:
                shifts.add(p.shift)
                for c in p.codes:
                    raw = truth_here[i][1]
                    rounded = int(raw / (1 << p.shift)) * (1 << p.shift)
                    check(c == rounded, f"sample {i}: {c} is not {raw}") if c != rounded else None
                    n += 1
                    i += 1
            with open(os.path.join(d, "csv", R.name(g) + ".csv"), newline="") as f:
                rows = list(csv.DictReader(f))
            check(len(rows) == 120 * len(g), "number of rows")
            check(all(int(a["code"]) == b for a, b in zip(rows, (c for p in g for c in p.codes))), "codes in the CSV")
            check(all(abs(float(a["um_per_s"]) - int(a["code"]) * scale / 1000) < 1e-4 for a in rows), "um/s")
            check(max(abs(float(a["ms_since_start"]) - truth_here[j][0]) for a, j in zip(rows, range(ms.index(g[0].ms), 10**9))) < 2,
                  "sample times")
            check(abs(R.rate(g) - R.RATE) < 0.3, "rate %.3f" % R.rate(g))
        check(n > 10000, "samples compared")
        check(len(shifts) >= 2, f"several scales in the test: {shifts}")
        check(abs(scale - 1.457) < 0.001, "constant of the unit")
        print(f"{n} samples equal, scales 2^{sorted(shifts)}")

        # the same through the text of the service port
        pages, _ = R.load(img)
        dump = os.path.join(d, "dump.txt")
        with open(dump, "w") as f:
            f.write("river unit\r\n> dump 0 512\r\n")
            for k in sorted(pages):
                f.write(f"P {k:05x} {pages[k].hex()} {R.crc16(pages[k]):04x}\r\n")
            f.write("END\r\n")
        check(R.load(dump) == (pages, []), "dump gives the same pages")

        # damage must be noticed
        def spoiled(change, word):
            with open(img, "rb") as f:
                b = bytearray(f.read())
            change(b)
            bad_img = os.path.join(d, "bad.bin")
            with open(bad_img, "wb") as f:
                f.write(b)
            r = tool(bad_img)
            check(r.returncode == 1 and word in r.stderr, f"{word}: {r.stderr!r}")
        k = groups[2][5].number * 256
        spoiled(lambda b: b.__setitem__(slice(k, k + 256), b"\xff" * 256), "gap: page 4 is followed by 6")
        spoiled(lambda b: b.__setitem__(slice(k + 100, k + 256), b"\xff" * 156), "power failed")
        spoiled(lambda b: b.__setitem__(slice(k, k + 2), b"xx"), "neither empty nor a recording")
        j = groups[2][0].number * 256
        spoiled(lambda b: [b.__setitem__(slice(j + 256 * i + 4, j + 256 * i + 6), b"\x05\x00") for i in range(len(groups[2]))],
                "goes back")
        with open(dump) as f:
            text = f.read()
        i = text.index("P 00005") + 40
        with open(dump, "w") as f:
            f.write(text[:i] + ("0" if text[i] != "0" else "1") + text[i + 1:])
        check(len(R.load(dump)[1]) == 1, "changed digit in a dump")

        try:
            import obspy
        except ImportError:
            print("obspy is not installed: miniSEED not checked by a second program")
        else:
            for g in groups:
                st = obspy.read(os.path.join(d, "ms", R.name(g) + ".mseed"))
                codes = [c for p in g for c in p.codes]
                check(len(st) == 1 and list(st[0].data) == codes and abs(st[0].stats.sampling_rate - R.rate(g)) < 0.01,
                      f"miniSEED {st}")
            print("miniSEED read back by obspy")
    print(f"reader: {done} checks, {failed} failed")
    return failed != 0


sys.exit(main())
