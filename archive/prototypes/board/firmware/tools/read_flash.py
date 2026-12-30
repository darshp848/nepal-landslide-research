#!/usr/bin/env python3
"""Reads the recordings of a river unit out of its flash memory.

    read_flash.py FILE                 list the recordings and check them
    read_flash.py FILE --csv DIR       also write one CSV file for each
    read_flash.py FILE --mseed DIR     also write one miniSEED file for each

FILE is a raw image of the memory chip (up to 16 MB), or text saved from the service port
after the command `dump <first page> <count>`; other lines in it do no harm.

The unit does not know the time of day: times are ms since its start. The converter runs on
its own clock (about 173 samples a second, not 175), so the true rate is worked out from the
times stored with the pages. Exit code 1 if anything is damaged, missing or out of order.
"""
import argparse
import csv
import os
import re
import struct
import sys

PAGE, SAMPLES, MAGIC = 256, 120, 0x5253
RATE = 4.096e6 / 23664  # sn_ads1220.h
SEIS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../sensornode/firmware/src/sn_seis.c")


def nm_per_code():
    """The constant of the unit itself, so that both always agree."""
    with open(SEIS, encoding="utf-8") as f:
        return int(re.search(r"NM_PER_CODE_Q16\s+(\d+)u", f.read())[1]) / 65536


def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return c


def load(path):
    """Returns {page number: 256 bytes} and a list of complaints."""
    with open(path, "rb") as f:
        raw = f.read()
    bad = []
    if re.search(rb"^P [0-9a-f]{5} [0-9a-f]", raw, re.M):
        pages = {}
        for n, line in enumerate(raw.decode("latin1").splitlines(), 1):
            m = re.fullmatch(r"(?:> )?P ([0-9a-f]{5}) ([0-9a-f]*) ([0-9a-f]{4})\s*", line)
            if m is None:
                if line.lstrip("> ").startswith("P "):
                    bad.append(f"line {n} of the dump is damaged")
                continue
            data = bytes.fromhex(m[2]) if len(m[2]) == 512 else b""
            if len(data) != PAGE or crc16(data) != int(m[3], 16):
                bad.append(f"line {n} of the dump is damaged (page {int(m[1], 16)})")
                continue
            pages[int(m[1], 16)] = data
        return pages, bad
    if len(raw) % PAGE:
        bad.append("the image does not end with a whole page")
    return {i // PAGE: raw[i:i + PAGE] for i in range(0, len(raw) - PAGE + 1, PAGE)}, bad


class Page:
    def __init__(self, number, data):
        self.number = number
        (self.magic, self.unit, self.shift, self.boot, self.event, self.ms, self.index) = struct.unpack("<HBBHHII", data[:16])
        self.v = struct.unpack("<120h", data[16:])
        self.codes = [x * (1 << self.shift) for x in self.v] if self.shift < 24 else []

    def torn(self):
        """A page has no check sum. Programming that broke off leaves FF, read as -1, at the end."""
        return self.shift > 8 or all(x == -1 for x in self.v[-12:])


def recordings(pages):
    """Groups of pages in the order in which they were written, and complaints."""
    used, bad = {}, []
    for n, data in pages.items():
        if data == b"\xff" * PAGE:
            continue
        p = Page(n, data)
        if p.magic != MAGIC:
            bad.append(f"page {n}: neither empty nor a recording")
        elif p.torn():
            bad.append(f"page {n}: looks as if the power failed while it was written")
        else:
            used[n] = p
    if not used:
        return [], bad
    # The memory is a ring: begin after the gap that lies in front of the oldest page.
    order = sorted(used)
    size = max(pages) + 1
    start = max(range(len(order)), key=lambda i: (order[i] - order[i - 1]) % size or size)
    order = order[start:] + order[:start]
    out = []
    for n in order:
        p = used[n]
        if not out or (out[-1][-1].boot, out[-1][-1].event) != (p.boot, p.event):
            out.append([])
        out[-1].append(p)
    return out, bad


def signed16(x):
    return (x + 0x8000 & 0xFFFF) - 0x8000


def check(group, before):
    """Complaints about one recording."""
    a = group[0]
    if a.index:
        yield f"its first {a.index} pages are missing"
    for p, q in zip(group, group[1:]):
        if q.index != p.index + 1:
            yield f"gap: page {p.index} is followed by {q.index}"
        else:
            ms = (q.ms - p.ms) & 0xFFFFFFFF
            if not 0.95 < ms / (SAMPLES / RATE * 1000) < 1.05:
                yield f"gap in time: page {q.index} starts {ms} ms after the one before"
    if len({p.unit for p in group}) > 1:
        yield "pages of different units"
    if before:
        z = before[-1]
        step = signed16(a.boot - z.boot)
        if step < 0:
            yield f"start counter goes back from {z.boot} to {a.boot}"
        elif step == 0 and (signed16(a.event - z.event) != 1 or signed32(a.ms - z.ms) < 0):
            yield "not the next recording of this start"


def signed32(x):
    return (x + 0x80000000 & 0xFFFFFFFF) - 0x80000000


def rate(group):
    """Samples a second, by the unit's crystal: straight line through the page times."""
    n = len(group)
    if n < 4:
        return RATE
    t = [((p.ms - group[0].ms) & 0xFFFFFFFF) / 1000 for p in group]
    k = [(p.index - group[0].index) * SAMPLES for p in group]
    mt, mk = sum(t) / n, sum(k) / n
    return sum((x - mk) ** 2 for x in k) / sum((x - mk) * (y - mt) for x, y in zip(k, t))


def times(group, fs):
    """(ms since the unit started, code) of every sample, each page from its own stored time."""
    for p in group:
        for i, c in enumerate(p.codes):
            yield p.ms + 1000 * i / fs, c


def name(group):
    a = group[0]
    return f"u{a.unit}_start{a.boot:05d}_rec{a.event:05d}"


def write_csv(group, fs, scale, path):
    with open(path, "w", newline="", encoding="ascii") as f:
        w = csv.writer(f)
        w.writerow(["ms_since_start", "code", "um_per_s"])
        for ms, c in times(group, fs):
            w.writerow([f"{ms:.1f}", c, f"{c * scale / 1000:.4f}"])


def write_mseed(group, fs, path):
    """miniSEED 2.4: records of 512 bytes, whole numbers (converter codes), big endian.
    The time of day is unknown, so the unit's start is written as 1 January 1970, 0 h."""
    a = group[0]
    seq = 0
    with open(path, "wb") as f:
        for run in runs(group):
            codes = [c for p in run for c in p.codes]
            t0 = run[0].ms / 1000
            for i in range(0, len(codes), 112):
                part = codes[i:i + 112]
                t = t0 + i / fs
                day, sec = 1 + int(t // 86400), t % 86400
                btime = struct.pack(">HHBBBBH", 1970, day, int(sec // 3600), int(sec // 60 % 60), int(sec % 60), 0,
                                    int(sec % 1 * 10000))
                seq = seq % 999999 + 1
                head = (f"{seq:06d}D ".encode() + f"U{a.unit:<4d}".encode() + b"  " + b"EHZ" + b"XX" + btime
                        + struct.pack(">HhhBBBBiHH", len(part), 0, 1, 0, 0, 0, 2, 0, 64, 48)
                        + struct.pack(">HHBBBB", 1000, 56, 3, 1, 9, 0)      # INT32, big endian, 2^9 bytes
                        + struct.pack(">HHfBBBB", 100, 0, fs, 0, 0, 0, 0))  # exact rate
                f.write((head.ljust(64, b"\0")[:64] + struct.pack(f">{len(part)}i", *part)).ljust(512, b"\0"))


def runs(group):
    out = [[group[0]]]
    for p in group[1:]:
        if p.index == out[-1][-1].index + 1:
            out[-1].append(p)
        else:
            out.append([p])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--csv", metavar="DIR")
    ap.add_argument("--mseed", metavar="DIR")
    a = ap.parse_args()
    scale = nm_per_code()
    pages, bad = load(a.file)
    groups, more = recordings(pages)
    bad += more
    before = None
    for d in (a.csv, a.mseed):
        if d:
            os.makedirs(d, exist_ok=True)
    for g in groups:
        fs = rate(g)
        codes = [c for p in g for c in p.codes]
        mean = sum(codes) / len(codes)
        peak = max(abs(c - mean) for c in codes) * scale / 1000
        print(f"{name(g)}: pages {g[0].number}-{g[-1].number}, starts {g[0].ms / 1000:.1f} s after the unit, "
              f"{len(codes) / fs:.1f} s, {fs:.2f} samples/s, peak {peak:.1f} um/s")
        for c in check(g, before):
            bad.append(f"{name(g)}: {c}")
        before = g
        if a.csv:
            write_csv(g, fs, scale, os.path.join(a.csv, name(g) + ".csv"))
        if a.mseed:
            write_mseed(g, fs, os.path.join(a.mseed, name(g) + ".mseed"))
    print(f"{len(groups)} recordings, {sum(len(g) for g in groups)} pages, {len(bad)} problems")
    for b in bad:
        print("PROBLEM " + b, file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
