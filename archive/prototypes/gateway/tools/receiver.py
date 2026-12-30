#!/usr/bin/env python3
"""The other end: takes what the gateway sends over any link, answers, and passes each line on once.

    receiver.py --port 5011 [--keep FILE] [--lose 0.3]   live, for port/gateway with base port 5000
    receiver.py --read LOG                               read a log of sim/judge and count

It shares no code with the gateway: a second reading of docs/link_messages.md.
Output: one JSON object a line. "line" holds the site line exactly as the alarm software wants it.
"""
import argparse
import hashlib
import hmac
import json
import os
import random
import select
import socket
import struct
import sys
import time

STATES = ("OK", "WATCH", "FLOW", "FAULT", "TEST")
CLASSES = {1: "alarm", 2: "watch", 3: "notice", 4: "update", 5: "life"}
WHY = ("no", "battery", "battery_low", "after_shaking", "sudden")
ITEMS, ITEMS_ACK, ACK, PART, PART_ACK = 1, 2, 3, 4, 5


class Refused(ValueError):
    pass


def open_packet(b, key):
    if len(b) < 16 or b[0] != 0x47 or b[1] >> 4 != 1:
        raise Refused("not a packet")
    if not hmac.compare_digest(hmac.new(key, b[:-8], hashlib.sha256).digest()[:8], b[-8:]):
        raise Refused("wrong signature")
    return b[1] & 15, *struct.unpack("<HI", b[2:8]), b[8:-8]


def make_packet(kind, gateway, journal, body, key):
    b = struct.pack("<BBHI", 0x47, 0x10 | kind, gateway, journal) + body
    return b + hmac.new(key, b, hashlib.sha256).digest()[:8]


def number(v, scale):
    return v // scale if v % scale == 0 else v / scale


def site_line(d, key):
    """The short form back to JSON. The signature was made over the JSON, so a mistake here shows."""
    net, unit, seq, t, state, level, interval, batt, health = struct.unpack("<BBIIBIHHB", d[:20])
    if state >= len(STATES):
        raise Refused("unknown state")
    m = {"batt": number(batt, 1000) if batt else None, "health": health, "interval": interval,
         "level": None if level == 0xFFFFFFFF else number(level, 10), "seq": seq,
         "site": f"n{net}-" + (f"u{unit}" if unit else "gw"), "state": STATES[state],
         "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), "unit": "ratio", "v": 1}
    body = json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
    if not hmac.compare_digest(hmac.new(key, body, hashlib.sha256).digest()[:16], d[20:36]):
        raise Refused("site line with a wrong signature")
    m["sig"] = d[20:36].hex()
    return json.dumps(m, separators=(",", ":"))


def frame_words(f):
    """What a group alarm says about direction and speed; docs/message.md of the river unit."""
    if f[0] & 15 != 3:
        return {}
    ago, speed, rise = struct.unpack("<HHH", f[14:20])
    return {"group": ("normal", "watch", "alarm")[f[9] >> 4], "direction": ("unknown", "down", "up", "together")[f[13] & 3],
            "speed_m_s": None if speed == 0xFFFF else speed / 10, "rise_m": rise / 100, "began_s_ago": None if ago == 0xFFFF else ago / 10}


class Receiver:
    def __init__(self, line_key, packet_key, keep=None):
        self.line_key, self.packet_key = line_key, packet_key
        self.seen, self.parts, self.doubles, self.refused = set(), {}, 0, 0
        self.keep, self.left = None, []  # left: kept by an earlier run that ended before it could pass them on
        if keep:  # what was acknowledged must be on disk first, or a crash here would lose it
            waiting = {}
            if os.path.exists(keep):
                with open(keep, "rb+") as f:
                    whole = f.read()
                    f.truncate(whole.rfind(b"\n") + 1)  # a crash may have left half a row
                for row in whole[:whole.rfind(b"\n") + 1].splitlines():
                    try:
                        d = json.loads(row)
                    except ValueError:
                        continue
                    if "passed" in d:
                        waiting.pop(tuple(d["passed"]), None)
                    else:
                        self.seen.add(tuple(d["id"]))
                        waiting[tuple(d["id"])] = d
            self.left = list(waiting.values())
            self.keep = open(keep, "a", encoding="ascii")

    def passed(self, item):
        """Call when an item is safely with the next program. Until then a restart hands it out again."""
        if self.keep and item["id"][2]:
            self.keep.write(json.dumps({"passed": item["id"]}) + "\n")
            self.keep.flush()

    def packet(self, b):
        """Returns (news, answer): a list of dicts, and bytes to send back or None."""
        try:
            kind, gateway, journal, body = open_packet(b, self.packet_key)
        except Refused:
            self.refused += 1
            return [], None
        if kind == PART:
            return self.part(gateway, journal, body)
        if kind not in (ITEMS, ITEMS_ACK):
            return [], None
        news, numbers = [], []
        while len(body) >= 6:
            number_, what, n = struct.unpack("<IBB", body[:6])
            data, body = body[6:6 + n], body[6 + n:]
            if len(data) < n:
                break
            name = (gateway, journal, number_)
            if number_ and name in self.seen:
                numbers.append(number_)
                self.doubles += 1
                continue
            item = {"id": list(name), "class": CLASSES.get(what & 15, "other")}
            try:
                coding = what >> 4
                if coding in (1, 2):
                    item["line"] = site_line(data, self.line_key)
                    if coding == 2:
                        item.update(frame_words(data[36:60]))
                elif coding == 3:
                    net, unit, silent, why, for_s, t = struct.unpack("<BBBBII", data)
                    item.update(unit=f"n{net}-u{unit}", silent=bool(silent), why=WHY[why] if why < 5 else "?", silent_s=for_s, utc=t)
                elif coding == 4:
                    mv, temp, health, hours, waiting, on, works, old, starts, lost = struct.unpack("<HbBHHBBHHH", data)
                    item.update(box=dict(battery_mv=mv, temp_c=temp, health=health, hours=hours, waiting=waiting, links_on=on,
                                         links_working=works, refused_old_start=old, starts=starts, given_up=lost))
                else:
                    item["unknown"] = data.hex()
            except (Refused, struct.error) as e:
                self.refused += 1
                item["problem"] = str(e)  # not acknowledged: the box keeps it until somebody mends this end
            if number_ and "problem" not in item:
                numbers.append(number_)
                self.seen.add(name)
                if self.keep:
                    self.keep.write(json.dumps(item) + "\n")
            news.append(item)
        if self.keep:
            self.keep.flush()
            os.fsync(self.keep.fileno())
        # Older first: the alarm software wants the numbers of one site to go up.
        news.sort(key=lambda i: json.loads(i["line"])["seq"] if "line" in i else -1)
        answer = make_packet(ACK, gateway, journal, b"".join(struct.pack("<I", i) for i in numbers), self.packet_key)
        return news, answer if kind == ITEMS_ACK else None

    def part(self, gateway, journal, body):
        name, size, off = struct.unpack("<III", body[:12])
        have = self.parts.setdefault((gateway, journal, name), bytearray())
        if off == len(have) and len(have) + len(body) - 12 <= size:
            have += body[12:]
        done = [{"id": [gateway, journal, 0], "class": "recording", "name": name, "bytes": size}] if len(have) == size and off < size else []
        return done, make_packet(PART_ACK, gateway, journal, struct.pack("<II", name, len(have)), self.packet_key)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=5011, help="of link 1; links 2 to 4 follow")
    p.add_argument("--keep", help="file that remembers what has arrived")
    p.add_argument("--lose", type=float, default=0.0, help="share of messages to lose, each way, for tests")
    p.add_argument("--line-key", default="EXAMPLE-LINE-KEY")
    p.add_argument("--packet-key", default="EXAMPLE-PACKET-KEY")
    p.add_argument("--read", help="log written by sim/judge")
    a = p.parse_args()
    r = Receiver(a.line_key.encode(), a.packet_key.encode(), a.keep)
    if a.read:
        count, bad, last, flow = {}, 0, {}, 0
        with open(a.read, encoding="ascii") as f:
            for row in f:
                for item in r.packet(bytes.fromhex(row.split()[2]))[0]:
                    count[item["class"]] = count.get(item["class"], 0) + 1
                    bad += "problem" in item
                    if item["id"][2] and "line" in item:
                        m = json.loads(item["line"])
                        flow += item["class"] == "alarm"
                        same = last.setdefault((m["site"], m["seq"]), item["id"])
                        bad += same != item["id"]
        print(f"stored items {len(r.seen)}, doubles {r.doubles}, refused {r.refused}, wrong {bad}, by class {dict(sorted(count.items()))}")
        return 1 if bad or r.refused else 0
    socks = []
    for i in range(4):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", a.port + i))
        socks.append(s)
    for item in r.left:
        print(json.dumps(dict(item, late=True)), flush=True)
        r.passed(item)
    while True:
        for s in select.select(socks, [], [])[0]:
            b, _ = s.recvfrom(4096)
            if random.random() < a.lose:
                continue
            news, answer = r.packet(b)
            for item in news:
                print(json.dumps(dict(item, link=socks.index(s) + 1, at=round(time.time(), 2))), flush=True)
                r.passed(item)
            if answer and random.random() >= a.lose:
                s.sendto(answer, ("127.0.0.1", a.port - 10 + socks.index(s)))


if __name__ == "__main__":
    sys.exit(main())
