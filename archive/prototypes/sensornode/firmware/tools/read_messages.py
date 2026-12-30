#!/usr/bin/env python3
"""Reads the lines the gateway writes, checks their signatures and prints what matters.

    read_messages.py --key KEY file.jsonl     print the story
    read_messages.py --key KEY --check file   check every line and field, print a count
    read_messages.py --key KEY --sites file   check lines in the short format of the alarm software
    read_messages.py --self-test              decode a known radio frame

It shares no code with the firmware: it is a second reading of docs/message.md.
"""
import argparse
import hashlib
import hmac
import json
import struct
import sys

COMMON = {"v": int, "site": str, "time": str, "time_ok": bool, "line": int, "state": str,
          "signal_um_s": (int, float, type(None)), "battery_mv": (int, type(None)), "health": str,
          "type": str, "test": bool, "net": int, "unit": int, "sig": str}
WORDS = {"state": {"normal", "watch", "alarm"}, "health": {"ok", "degraded", "failed", "silent", "none"},
         "type": {"health", "vote", "state", "test", "command", "link"},
         "direction": {"unknown", "downstream", "upstream", "together"},
         "why": {"no", "battery", "battery_low", "after_shaking", "sudden"}}


def read_line(text, key):
    """Return the message, or raise ValueError if it is damaged or not signed with this key."""
    body, mark, rest = text.rstrip("\n").rpartition(',"sig":"')
    if not mark or not rest.endswith('"}'):
        raise ValueError("no signature")
    want = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(want, rest[:-2]):
        raise ValueError("wrong signature")
    return json.loads(text)


def problems(m):
    for name, kind in COMMON.items():
        if name not in m:
            yield f"{name} is missing"
        elif not isinstance(m[name], kind) or (kind is int and isinstance(m[name], bool)):
            yield f"{name} has the wrong type"
    for name, words in WORDS.items():
        if name in m and m[name] not in words:
            yield f"{name} is {m[name]!r}"


SITE_FIELDS = {"v", "site", "seq", "t", "state", "level", "unit", "interval", "batt", "health", "sig"}


def site_problems(text, key, last):
    """The rules of valleyalarm/docs/sensor_message.md, version 1, read independently of its own reader."""
    m = json.loads(text)
    if set(m) != SITE_FIELDS:
        yield "wrong set of fields"
        return
    signed = json.dumps({k: v for k, v in m.items() if k != "sig"}, sort_keys=True, separators=(",", ":"))
    if not hmac.compare_digest(hmac.new(key, signed.encode(), hashlib.sha256).hexdigest()[:32], m["sig"]):
        yield "wrong signature"
    if len(text.encode()) > 240:
        yield "longer than 240 bytes"
    if m["v"] != 1 or m["unit"] not in ("ratio", "m") or m["state"] not in ("OK", "WATCH", "FLOW", "FAULT", "TEST"):
        yield "unknown word or version"
    if not 1 <= m["interval"] <= 3600 or not 0 <= m["health"] <= 255:
        yield "number out of range"
    if m["seq"] <= last.get(m["site"], -1) and not m["health"] & 64:
        yield "seq did not go up"
    last[m["site"]] = m["seq"]


def siphash24(key, data):
    mask = (1 << 64) - 1

    def rotl(x, n):
        return ((x << n) | (x >> (64 - n))) & mask

    def rounds(v, n):
        for _ in range(n):
            v[0] = (v[0] + v[1]) & mask
            v[1] = rotl(v[1], 13) ^ v[0]
            v[0] = rotl(v[0], 32)
            v[2] = (v[2] + v[3]) & mask
            v[3] = rotl(v[3], 16) ^ v[2]
            v[0] = (v[0] + v[3]) & mask
            v[3] = rotl(v[3], 21) ^ v[0]
            v[2] = (v[2] + v[1]) & mask
            v[1] = rotl(v[1], 17) ^ v[2]
            v[2] = rotl(v[2], 32)

    k0, k1 = struct.unpack("<QQ", key)
    v = [k0 ^ 0x736F6D6570736575, k1 ^ 0x646F72616E646F6D, k0 ^ 0x6C7967656E657261, k1 ^ 0x7465646279746573]
    data = data + bytes(-(len(data) + 1) % 8) + bytes([len(data) & 255])
    for (word,) in struct.iter_unpack("<Q", data):
        v[3] ^= word
        rounds(v, 2)
        v[0] ^= word
    v[2] ^= 0xFF
    rounds(v, 4)
    return v[0] ^ v[1] ^ v[2] ^ v[3]


def self_test():
    """The frame printed in docs/message.md, also checked by test_units.c."""
    frame = bytes.fromhex("120102020700 2c010641b900d2041f00f9ff5f021200ffff".replace(" ", ""))
    tag = siphash24(b"EXAMPLE-KEY-0000", frame) & 0xFFFFFFFF
    paper = siphash24(bytes(range(16)), bytes(range(15)))
    ok = paper == 0xA129CA6149BE45E5
    print(f"radio frame: {frame.hex()} tag {tag.to_bytes(4, 'little').hex()}; SipHash "
          f"{'agrees with' if ok else 'DIFFERS from'} the published value")
    return ok


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file", nargs="?")
    p.add_argument("--key", default="")
    p.add_argument("--check", action="store_true")
    p.add_argument("--sites", action="store_true")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        return 0 if self_test() else 1
    key, bad, count = a.key.encode(), 0, 0
    if a.sites:
        last, states = {}, {}
        with open(a.file, encoding="ascii") as f:
            for number, text in enumerate(f, 1):
                wrong = list(site_problems(text.rstrip("\n"), key, last))
                count += 1
                bad += bool(wrong)
                state = json.loads(text)["state"]
                states[state] = states.get(state, 0) + 1
                if wrong:
                    print(f"line {number}: {'; '.join(wrong)}", file=sys.stderr)
        print(f"site lines: {count} read by an independent program, {bad} wrong; "
              + ", ".join(f"{k} {v}" for k, v in sorted(states.items())))
        return 1 if bad or not count else 0
    with open(a.file, encoding="ascii") as f:
        for number, text in enumerate(f, 1):
            count += 1
            try:
                m = read_line(text, key)
                wrong = list(problems(m))
            except ValueError as e:
                m, wrong = None, [str(e)]
            if wrong:
                bad += 1
                print(f"line {number}: {'; '.join(wrong)}", file=sys.stderr)
            elif not a.check and (m["type"] in ("state", "link") or m["test"]):
                extra = m.get("reason") or m.get("why") or ""
                speed = m.get("front_speed_m_s")
                print(m["time"][11:19], m["site"], "DRILL" if m["test"] else m["state"].upper(), m["type"], extra,
                      m.get("direction", ""), f"{speed} m/s" if speed else "", f"battery {m['battery_mv']} mV")
    if a.check:
        # a changed character must be noticed
        with open(a.file, encoding="ascii") as f:
            text = f.readline()
        try:
            read_line(text.replace('"line":1,', '"line":2,'), key)
            bad += 1
            print("a changed line was accepted", file=sys.stderr)
        except ValueError:
            pass
        print(f"gateway lines: {count} read by an independent program, {bad} wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
