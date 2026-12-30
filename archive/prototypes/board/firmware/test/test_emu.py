#!/usr/bin/env python3
"""Scenarios for the finished board program in the emulator (emu/wle5_emu.py).

    test_emu.py build [name ...]

The unit's frames are judged by the unchanged code of sensornode/firmware: its gateway
library writes the signed lines and its tools/read_messages.py checks them.
"""
import ctypes
import multiprocessing
import os
import re
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../emu"), os.path.join(HERE, "../tools")]
import read_flash  # noqa: E402
from wle5_emu import MS, NVM, S, US, Board, Elf, World  # noqa: E402

BUILD = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else "build"
UNIT = os.path.join(HERE, "../../../sensornode/firmware")
KEY = b"EXAMPLE-KEY-0000"
HEALTH, VOTE, STATE, TEST, COMMAND = 1, 2, 3, 4, 5
SHAKE, STRONG, LONG, RISE = 1, 2, 4, 8
FIELDS = "type src flags evidence vote state reason onset passed ohm swing distance faults boot seq x".split()

peer = None


def setup():
    global peer
    peer = ctypes.CDLL(os.path.join(BUILD, "peer.so"))


def decode(frame, key=KEY):
    v = (ctypes.c_int * 16)()
    return dict(zip(FIELDS, v)) if peer.decode(bytes(frame), len(frame), key, v) else None


def make(fn, *a, key=KEY):
    out = ctypes.create_string_buffer(28)
    getattr(peer, "make_" + fn)(*a, key, out)
    return out.raw


class Check:
    def __init__(self):
        self.n, self.bad, self.notes = 0, [], []

    def __call__(self, ok, text):
        self.n += 1
        if not ok:
            self.bad.append(text)

    def note(self, text):
        self.notes.append(text)

    def clean(self, b, allow=()):
        v = [x for x in b.violations if not any(a in x[2] for a in allow)]
        self(not v, "the models object: %s%s" % (v[:4], " and more" if len(v) > 4 else ""))
        free, room = b.stack_free()
        self.note("stack used %d bytes" % (room - free))
        self(b.adc.missed == 0 or b.adc.dead, "%d conversions never fetched" % b.adc.missed)


def frames(b, kind=None):
    out = [(f, decode(f["data"])) for f in b.radio.sent]
    return [(f, m) for f, m in out if kind is None or (m and m["type"] == kind)]


def status(b):
    return b.ask("status", 1.0)


def number(text, pattern):
    m = re.search(pattern, text)
    return float(m[1]) if m else None


def gateway_lines(c, b):
    """Every frame through the unchanged gateway library, its lines through read_messages.py."""
    peer.gw_init(KEY)
    text = ctypes.create_string_buffer(1024)
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        n = 0
        for s in b.radio.sent:
            if peer.gw_receive(s["data"], len(s["data"]), int(s["end"] / MS), text, 1024) > 0:
                f.write(text.value.decode() + "\n")
                n += 1
    r = subprocess.run([sys.executable, os.path.join(UNIT, "tools/read_messages.py"), "--key", "EXAMPLE-LINE-KEY",
                        "--check", f.name], capture_output=True, text=True)
    os.unlink(f.name)
    c(r.returncode == 0 and n == len(b.radio.sent), "read_messages.py: %d of %d frames; %s" % (n, len(b.radio.sent), r.stdout + r.stderr))
    c.note(r.stdout.strip())


# ---------------------------------------------------------------- scenarios

def start_and_rate(c, elf):
    """Start, settings of the chips, 173 samples a second for a minute, coil test, radar, sign of life."""
    b = Board(elf)
    b.run(2)
    t = b.text()
    c("start no. 1" in t and "last reset: power" in t, "banner: " + t[:200])
    c("PUBLIC EXAMPLE KEY" in t, "no notice about the example key")
    c(b.adc.reg == [6, 0x64, 0, 0], "converter registers %s" % b.adc.reg)
    n0, t0 = b.adc.count, b.now
    a = number(status(b), r"samples (\d+)")
    n1 = b.adc.count
    b.run(60)
    s = status(b)
    z = number(s, r"samples (\d+)")
    c(abs((z - a) - (b.adc.count - n1)) <= 200, "unit counted %d of %d samples" % (z - a, b.adc.count - n1))
    rate = (b.adc.count - n0) / ((b.now - t0) / S)
    c(abs(rate - 173.1) < 0.2 and b.adc.missed == 0, "rate %.2f, missed %d" % (rate, b.adc.missed))
    c("lost 0" in s, "samples lost in the queue")
    c.note("%.2f conversions/s over %.0f s, none missed, none lost" % (rate, (b.now - t0) / S))
    ohm, swing = number(s, r"coil (\d+) ohm"), number(s, r"swing ([\d.]+) mV")
    c(abs(ohm - 273) < 5 and abs(swing - 14.6) < 1.5, "coil test: %s ohm, %s mV" % (ohm, swing))
    c.note("coil test: %d ohm, %.1f mV (true 272.7 ohm)" % (ohm, swing))
    mm = number(s, r"distance (-?\d+) mm")
    c(abs(mm - 6000) < 30, "radar says %s mm" % mm)
    c.note("radar: %d mm (true 6000)" % mm)
    c("faults: none" in s and "battery 3300 mV, supply 3300 mV, processor 24 C" in s, "status: " + s)
    h = frames(b, HEALTH)
    c(len(h) == 1 and h[0][0]["preamble"] == 269 and h[0][1]["x"] == 3300 and h[0][1]["faults"] == 0, "sign of life %s" % h)
    f = h[0][0]
    c(abs(f["freq"] - 866e6) < 100 and f["pa"] == (2, 2) and f["power"] == 22, "radio settings %s" % f)
    b.run(6)  # the radar may be on just now
    c(b.gpio["B"].level(6) == 0 and b.gpio["B"].mode(6) == 1 and b.gpio["B"].pupdr >> 14 & 3 == 0, "RS-485 pins while the radar is off")
    gateway_lines(c, b)
    c.clean(b)


def quiet_minute(c, elf):
    """After the service port has gone to sleep: how much of the time does the processor stop?"""
    b = Board(elf)
    b.run(75)
    st, sl, t0, n0 = b.sleep_ns["stop"], b.sleep_ns["sleep"], b.now, len(b.radio.modes)
    r0, m0 = len(b.radar_power), b.adc.count
    b.run(60)
    d = b.now - t0
    stop, sleep = (b.sleep_ns["stop"] - st) / d, (b.sleep_ns["sleep"] - sl) / d
    c(stop > 0.85, "stopped only %.0f %% of the time" % (100 * stop))
    cads = [t for t, m in b.radio.modes[n0:] if m == "cad"]
    gaps = [(y - x) / S for x, y in zip(cads, cads[1:])]
    c(58 <= len(cads) <= 62 and max(gaps) < 1.05, "%d searches, longest pause %.3f s" % (len(cads), max(gaps)))
    c(b.adc.missed == 0, "missed %d" % b.adc.missed)
    on = [t for t, v in b.radar_power[r0:]]
    c(len(on) == 2 and 2.9 < (on[1] - on[0]) / S < 4, "radar on for %s" % [x / S for x in on])
    c.note("Stop 1 for %.1f %%, Sleep %.1f %% (radar on), awake %.1f %% (guessed instruction times); %d radio searches" %
           (100 * stop, 100 * sleep, 100 * (1 - stop - sleep), len(cads)))
    n = len(b.u2.out)
    b.u2.feed(b"x")          # lost or half read: it only wakes the port
    b.run(0.05)
    b.u2.feed(b"\bstatus\r")
    b.run(1)
    c("faults: none" in b.u2.out[n:].decode("latin1"), "service port does not wake")
    c.clean(b)


def shaking_and_recording(c, elf):
    """Shaking gives votes by radio and a recording in the flash; after a restart it goes on behind it."""
    w = World(3)
    b = Board(elf, w)
    b.xf.erase_ms = 400                                   # the worst chip
    b.image[: 200 * 256] = os.urandom(200 * 256)          # an old, unerased start of the memory
    b.xf.m[0:2] = b"xx"
    b.adc.log = []
    w.shake_ums, w.shake_from, w.shake_to = 400.0, 80.0, 125.0
    b.run(70)
    c(b.xf.erases >= 6 and not b.xf.programs, "only %d sectors erased ahead before the shaking" % b.xf.erases)
    b.run(100)
    v = frames(b, VOTE)
    c(len(v) >= 3, "%d votes" % len(v))
    first, m = v[0]
    c(m["evidence"] & SHAKE and m["vote"] >= 1 and first["preamble"] == 269, "first vote %s" % m)
    said = first["end"] / S - m["onset"] / 10
    c(abs(said - 80) < 2.5, "vote says the shaking began at %.1f s, true 80.0" % said)
    c.note("shaking at 80.0 s, first vote on air at %.1f s, says it began at %.1f s, %.1f um/s" % (first["start"] / S, said, m["x"] / 10))
    c(m["src"] == 1 and m["boot"] == 1, "sender")
    gateway_lines(c, b)
    c(b.xf.programs > 40, "%d pages written" % b.xf.programs)
    c.note("%d pages recorded, %d sectors erased (400 ms each)" % (b.xf.programs, b.xf.erases))

    def recorded(board):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(board.image)
        pages, bad = read_flash.load(f.name)
        os.unlink(f.name)
        g, more = read_flash.recordings(pages)
        problems = [x for x in more if "neither" not in x]
        before = None
        for r in g:
            problems += list(read_flash.check(r, before))
            before = r
        return g, bad + problems

    g, bad = recorded(b)
    c(len(g) == 1 and not bad, "recordings %d, %s" % (len(g), bad))
    truth = [x for _, x in b.adc.log]
    same = lambda codes, k, shift: all(int(truth[k + i] / (1 << shift)) * (1 << shift) == x for i, x in enumerate(codes))
    p = g[0][0]
    at = [k for k in range(len(truth) - 120) if same(p.codes[:20], k, p.shift) and same(p.codes, k, p.shift)]
    c(len(at) == 1, "first page found at %s" % at)
    ok = all(same(q.codes, at[0] + 120 * i, q.shift) for i, q in enumerate(g[0]))
    c(ok, "recorded samples differ from what the converter gave")
    late = [q.ms - g[0][0].ms - (b.adc.log[at[0] + 120 * i][0] - b.adc.log[at[0]][0]) / MS for i, q in enumerate(g[0])]
    c(max(late) - min(late) < 2.1, "page times wander by %.1f ms" % (max(late) - min(late)))
    t_first = b.adc.log[at[0]][0] / S
    c(t_first < 80, "recording begins at %.1f s, after the shaking" % t_first)
    c.note("%d recorded samples equal to the converter's, from %.1f s on; rate %.2f/s" % (120 * len(g[0]), t_first, read_flash.rate(g[0])))

    # dump through the service port, compared with the image
    last = g[0][-1].number
    text = b.ask("dump %d 5" % (last - 4), 1.5)
    lines = [x.removeprefix("> ") for x in text.splitlines() if x.removeprefix("> ").startswith("P ")]
    c([bytes.fromhex(x.split()[2]) for x in lines] == [bytes(b.image[k * 256:k * 256 + 256]) for k in range(last - 4, last + 1)],
      "dump differs from the memory: %d lines" % len(lines))
    c(all(int(x.split()[3], 16) == read_flash.crc16(bytes.fromhex(x.split()[2])) for x in lines), "check sums of the dump")

    # power off and on
    c.clean(b)
    w2 = World(4)
    w2.shake_ums, w2.shake_from, w2.shake_to = 400.0, 75.0, 95.0
    b2 = Board(elf, w2, image=b.image, nvm=b.nvm)
    b2.run(2)
    c("start no. 2" in b2.text(), "start counter: " + b2.text()[:120])
    s = status(b2)
    c(number(s, r"next page (\d+)") == last + 1, "goes on at page %s, newest was %d" % (number(s, r"next page (\d+)"), last))
    b2.run(125)
    g, bad = recorded(b2)
    c(len(g) == 2 and not bad and g[1][0].number == last + 1 and g[1][0].boot == 2, "after the restart: %d recordings, %s" % (len(g), bad))
    c.note("restart: start counter 2, second recording begins at page %d, right behind page %d" % (g[1][0].number, last))
    c.clean(b2)


def neighbours_alarm(c, elf):
    """Votes of units 2 and 3 wake the sleeping receiver and switch the siren; a reset switches it off."""
    b = Board(elf)
    b.run(40.3)
    c(b.gpio["B"].level(2) == 0 and not b.siren, "siren before any alarm")
    b.radio.send_to_unit(make("vote", 2, 1, 2, SHAKE | RISE, 300, 20, 150), wake=True)
    b.run(4)
    s = status(b)
    c(number(s, r"received (\d+)") == 1, "vote of unit 2 not received: " + s)
    c("state 1" in s and "siren off" in s, "one unit alone: " + s[-300:])
    b.radio.send_to_unit(make("vote", 3, 1, 2, SHAKE | RISE, 100, 10, 160))
    b.run(3)
    c([v for _, v in b.siren] == [1], "siren after two units: %s" % b.siren)
    st = [m for _, m in frames(b, STATE) if m["state"] == 2]
    c(len(st) >= 1, "no ALARM frame sent")
    c.note("siren %.2f s after the second vote" % (b.siren[0][0] / S - 0 - b.radio.air[1]["end"] / S))
    c.note("frames relayed or sent: %d" % len(b.radio.sent))
    # Reset pin while the siren is on
    b.want_reset = (0, "reset pin")
    b.run(5)
    c(b.gpio["B"].level(2) == 0 and [v for _, v in b.siren] == [1, 0], "siren after a reset: %s" % b.siren)
    c("last reset: reset pin" in b.text() and "start no. 2" in b.text(), "banner after the reset")
    c.clean(b)


def alarm_frames(c, elf):
    """STATE frames that say ALARM, from two units; wrong key, damaged and old frames do nothing."""
    b = Board(elf)
    b.run(30.1)
    good2, good3 = make("state", 2, 5, 2, 5), make("state", 3, 9, 2, 5)
    b.radio.send_to_unit(make("state", 2, 6, 2, 5, key=b"some other key!!"), wake=True)
    b.run(4)
    b.radio.send_to_unit(good2[:12] + bytes([good2[12] ^ 1]) + good2[13:], wake=True)
    b.run(4)
    b.radio.send_to_unit(good2, wake=True, good=False)          # radio check sum wrong
    b.run(4)
    s = status(b)
    c(number(s, r"received (\d+)") == 2 and number(s, r"bad (\d+)") == 1, "frames so far: " + s)
    c(not b.siren, "a forged or damaged frame switched the siren")
    b.radio.send_to_unit(good2, wake=True)
    b.run(4)
    b.radio.send_to_unit(good3)
    b.run(3)
    c([v for _, v in b.siren] == [1], "siren after ALARM frames: %s" % b.siren)
    b.type("siren test")                                        # must not end a real alarm
    b.run(4)
    c(b.gpio["B"].level(2) == 1, "the test command switched off a real alarm")
    b.radio.send_to_unit(make("command", 1, 4, 0xFF))            # cancel
    b.run(3)
    c([v for _, v in b.siren] == [1, 0], "siren after CANCEL: %s" % b.siren)
    b.radio.send_to_unit(good2)                                 # a recorded frame, played again
    b.run(3)
    c([v for _, v in b.siren] == [1, 0], "an old frame switched the siren again")
    c.clean(b)


def self_test(c, elf):
    """By radio command and by button; the answer comes by radio and by lamp."""
    b = Board(elf)
    b.run(20.4)
    b.radio.send_to_unit(make("command", 1, 2, 1), wake=True)
    b.run(18)
    t = frames(b, TEST)
    c(len(t) == 2 and t[0][1]["passed"] == 1 and abs(t[0][1]["ohm"] - 273) < 5 and abs(t[0][1]["swing"] - 146) < 15,
      "answers %s" % [m for _, m in t])
    b.adc.jammed = True
    n = len(b.gpio["A"].history)
    b.gpio["B"].drive(12, 0)
    b.run(0.3)
    c(b.gpio["A"].level(10) == 0, "lamp is dark while the button is pressed")
    b.gpio["B"].drive(12, 1)
    b.run(18)
    t = frames(b, TEST)
    c(len(t) == 4 and t[3][1]["passed"] == 0 and t[3][1]["faults"] & 8, "jammed geophone: %s" % [m for _, m in t[2:]])
    lamp = [v for _, p, v in b.gpio["A"].history[n:] if p == 10]
    c(lamp.count(0) == 11, "lamp pattern %s" % lamp)
    c(b.gpio["A"].level(10) == 1, "lamp stays on")
    b.type("siren test")
    b.run(1)
    c([v for _, v in b.siren] == [1], "siren test")
    b.run(3)
    c([v for _, v in b.siren] == [1, 0] and 1.9 < (b.siren[1][0] - b.siren[0][0]) / S < 2.1, "siren test: %s" % b.siren)
    c.note("radio command: 273 ohm passed; button with a jammed geophone: failed, 10 quick blinks")
    c.clean(b)


def converter_dead(c, elf):
    """Converter silent from the start, and one that dies later."""
    b = Board(elf)
    b.adc.dead = True
    b.run(6)
    c("faults: converter" in status(b), "not noticed: " + status(b))
    b.run(24)
    h = frames(b, HEALTH)
    c(h and h[0][1]["faults"] & 1, "not reported %s" % h)
    c(not b.violations, str(b.violations[:3]))
    b2 = Board(elf)
    b2.run(30)
    n = len(frames(b2, HEALTH))
    b2.adc.dead = True
    t0 = b2.now
    b2.run(6)
    h = frames(b2, HEALTH)[n:]
    c(h and h[-1][1]["faults"] & 1, "death not reported %s" % h)
    if h:
        c.note("a converter that dies is reported by radio after %.1f s" % ((h[0][0]["start"] - t0) / S))
    b2.adc.dead = False
    b2.run(70)
    h = frames(b2, HEALTH)
    c(h[-1][1]["faults"] == 0, "recovery not reported %s" % h[-1][1])
    b3 = Board(elf)
    b3.xf.absent = True
    b3.run(30)
    c("flash: MISSING" in status(b3) and frames(b3, HEALTH)[0][1]["faults"] & 0x80, "missing flash memory not reported")
    c.clean(b3)


def watchdog(c, elf):
    """The main loop hangs while the siren is on and interrupts go on."""
    b = Board(elf)
    b.run(20.2)
    b.radio.send_to_unit(make("state", 2, 5, 2, 5), wake=True)
    b.run(4)
    c([v for _, v in b.siren] == [1], "siren should be on")
    b.uc.mem_write(elf.sym["sn_node_poll"] & ~1, b"\xfe\xe7")  # "branch to itself"
    b.uc.ctl_remove_cache(elf.sym["sn_node_poll"] & ~1, (elf.sym["sn_node_poll"] & ~1) + 4)
    t0, n0 = b.now, b.adc.count
    b.run(30, until=lambda: b.resets)
    c(len(b.resets) == 1 and b.resets[0][1] == "watchdog", "resets: %s" % b.resets)
    took = (b.resets[0][0] - t0) / S if b.resets else -1
    c(7 < took < 9, "watchdog took %.1f s" % took)
    b.run(5)
    c([v for _, v in b.siren] == [1, 0] and b.gpio["B"].level(2) == 0, "siren after the watchdog: %s" % b.siren)
    c("last reset: watchdog" in b.text(), "reason not shown")
    b.run(5)
    c("faults: none" in status(b), "does not work again")
    c.note("reset %.1f s after the hang; siren off; works again" % took)
    c.clean(b)
    # an endless wait inside an interrupt-free piece
    b = Board(elf)
    b.run(3)
    b.uc.mem_write(elf.sym["sn_node_poll"] & ~1, bytes.fromhex("72b6fee7"))  # cpsid i; b .
    b.uc.ctl_remove_cache(elf.sym["sn_node_poll"] & ~1, (elf.sym["sn_node_poll"] & ~1) + 4)
    b.run(20, until=lambda: b.resets)
    c(len(b.resets) == 1 and b.resets[0][1] == "watchdog", "hang with interrupts off: %s" % b.resets)


def crash_note(c, elf):
    """A processor fault restarts the unit and leaves a note."""
    b = Board(elf)
    b.run(3)
    at = elf.sym["sn_node_poll"] & ~1
    b.uc.mem_write(at, bytes.fromhex("0020006800bf00bf"))  # read address 0
    b.uc.ctl_remove_cache(at, at + 8)
    b.run(3)
    c(b.resets and b.resets[0][1] == "software", "resets %s" % b.resets)
    c("last reset: software, processor fault at %08x" % (at + 2) in b.text(), "note missing: " + b.text()[-400:])


def no_crystal(c, elf):
    """Without the 32 kHz crystal the unit still works, and says so."""
    b = Board(elf, lse_ms=None)
    b.run(12)
    t = b.text()
    c("crystal does not run" in t, "no notice: " + t)
    s = status(b)
    c("faults: none" in s and number(s, r"samples (\d+)") > 900, "status: " + s)
    up = number(s, r"up (\d+) s")
    c(5 <= up <= 8, "clock: up %s s" % up)
    c.clean(b)


def settings_and_power_cut(c, elf):
    """Settings from the service port; the power fails at every write while they are stored."""
    b = Board(elf)
    b.run(2)
    for bad in ("unit 9", "freq 870000000", "power 30", "key 1234", "pos 0 500 400"):
        c("bad value" in b.ask(bad, 0.2), "accepted: " + bad)
    key = bytes(range(16, 32))
    for good in ("unit 2", "net 1", "key " + key.hex(), "freq 867100000", "power 10", "pos 0 700 1500 2100"):
        c("ok" in b.ask(good, 0.2), "refused: " + good)
    n = len(b.u2.out)
    b.type("save")
    b.run(4)
    t = b.u2.out[n:].decode("latin1")
    c("unit 2, start no. 2" in t and "EXAMPLE" not in t and "last reset: software, by command" in t, "after saving: " + t)
    s = b.ask("show", 0.3)
    c("unit 2" in s and "freq 867100000 power 10 units 4 pos 0 700 1500 2100 key own" in s, "show: " + s)
    c(key.hex() not in b.text().split("save")[-1], "key shown")
    b.type("counter 500")
    b.run(4)
    c("start no. 500" in b.text() and "network 1, unit 2, start no. 500" in b.text(), "start number not set")
    b.run(26)
    f = b.radio.sent[-1]
    c(decode(f["data"]) is None and decode(f["data"], key) and decode(f["data"], key)["src"] == 2, "frame not signed with the new key")
    c(abs(f["freq"] - 867.1e6) < 100 and f["power"] == 18, "frequency or power: %s" % f)
    c.clean(b)
    # power cuts: start counter and settings, at each of the 8 writes of a record and of the next one
    # the start number must be the old or the new one, the settings the old ones
    for cut in range(16):
        b2 = Board(elf, nvm=bytearray(b.nvm))
        b2.nvm_bad = set(b.nvm_bad)
        b2.cut_after = cut
        b2.run(2)
        if not b2.dead:  # the start needs only 8 writes; the rest hits the settings
            for x in ("unit 3", "save"):
                b2.type(x)
                b2.run(1)
        c(b2.dead, "cut %d did not happen" % cut)
        b3 = Board(elf, nvm=b2.nvm)
        b3.nvm_bad = b2.nvm_bad
        b3.run(1.5)
        m = re.search(r"unit (\d), start no. (\d+)", b3.text())
        ok = m and m[1] == "2" and int(m[2]) in (501, 502) and "EXAMPLE" not in b3.text()
        c(ok, "after a cut at write %d: %s" % (cut, b3.text()[:200]))
        c(not b3.violations, "cut %d: %s" % (cut, b3.violations[:2]))
    c.note("16 power cuts while storing: settings always whole; ECC errors met: the unit starts normally")


def radio_trouble(c, elf):
    """Waits while others talk; a radio that hangs is started again."""
    b = Board(elf)
    b.run(23.0)
    # the sign of life is due at about 23.4 s: keep the channel busy with long frames
    a1 = b.radio.send_to_unit(make("vote", 2, 1, 0, 0, 0xFFFF, 0xFFFF, 0), wake=True)
    a2 = b.radio.send_to_unit(make("vote", 3, 1, 0, 0, 0xFFFF, 0xFFFF, 0), wake=True, start=a1["end"] + 15 * MS)
    b.run(12)
    clash = [f for f in b.radio.sent for a in (a1, a2) if f["start"] < a["end"] and f["end"] > a["start"] + 25 * MS]
    c(not clash, "talked into others' frames: %s" % clash)
    c(len(frames(b, HEALTH)) == 1, "sign of life never sent")
    s = status(b)
    c(number(s, r"received (\d+)") == 2, "both frames heard: " + s)
    c.note("listen before talk: two long frames heard, own ones sent after them")
    b.radio.stuck = True
    b.run(3)
    b.radio.stuck = False
    b.run(66)
    s = status(b)
    c(number(s, r"restarts (\d+)") >= 1, "radio not restarted: " + s)
    n = len(b.radio.sent)
    b.radio.send_to_unit(make("command", 1, 1, 1), wake=True)   # ping
    b.run(5)
    c(len(b.radio.sent) > n, "no answer after the radio was started again")
    c.clean(b, allow=("radio selected while busy",))


def long_preamble(c, elf):
    """A sleeping unit must hear a waking frame wherever it falls between its searches."""
    b = Board(elf)
    b.run(30)
    heard = 0
    tries = 25
    for k in range(tries):
        b.run(2.0 + 0.04 * k)
        n = number(status(b), r"received (\d+)")
        b.radio.send_to_unit(make("command", k + 1, 4, 3), wake=True)  # "cancel" for unit 3: only relayed
        b.run(3.5)
        heard += number(status(b), r"received (\d+)") == n + 1
    c(heard == tries, "heard %d of %d" % (heard, tries))
    c.note("%d of %d waking frames heard, 40 ms steps between the searches" % (heard, tries))
    c.clean(b)


def charger(c, elf):
    """STAT1 low: CHG_OFF for 10 ms every 7 s. Above 50 C: off until 45 C, without pulses."""
    b = Board(elf)
    b.run(5)
    pulses = lambda t0=0: [(t / S, v) for t, p, v in b.gpio["B"].history if p == 4 and t >= t0]
    c(b.gpio["B"].level(4) == 0 and not [p for p in pulses(3 * S) if p[1]], "charger off at the start")
    t0 = b.now
    b.gpio["B"].drive(5, 0)
    b.run(120)
    p = pulses(t0)
    ups, downs = [t for t, v in p if v], [t for t, v in p if not v]
    wide = [y - x for x, y in zip(ups, downs)]
    gaps = [y - x for x, y in zip([t0 / S] + ups, ups + [b.now / S])]
    c(len(ups) == len(downs) >= 15 and 0.009 < min(wide) <= max(wide) < 0.02, "pulse widths %s" % wide)
    c(max(gaps) < 9.5, "%.1f s without a pulse: the chip would switch the unit off after 10 s" % max(gaps))
    c.note("charger fault for 120 s: %d pulses of %.0f ms, never more than %.1f s apart" % (len(ups), 1000 * max(wide), max(gaps)))
    b.world.chip_c = 52
    b.run(3)
    t1 = b.now
    b.run(20)
    c(b.gpio["B"].level(4) == 1 and not pulses(t1), "too hot: %s" % pulses(t1))
    b.gpio["B"].drive(5, 1)
    b.world.chip_c = 47
    b.run(3)
    c(b.gpio["B"].level(4) == 1, "charges again at 47 C already")
    b.world.chip_c = 44
    b.run(3)
    t2 = b.now
    b.run(20)
    c(b.gpio["B"].level(4) == 0 and not pulses(t2), "does not charge at 44 C, or pulses without a fault")
    c.clean(b)


def other_radar(c, elf):
    """The SEN0676 must be asked over the same two wires; and a radar that is silent is reported."""
    w = World(6)
    w.radar_kind, w.water_mm = "sen0676", 14320.0
    b = Board(elf, w)
    b.run(2)
    b.ask("radar sen0676", 0.2)
    b.type("save")
    b.run(12)
    mm = number(status(b), r"distance (-?\d+) mm")
    c(mm == 14320, "distance %s" % mm)
    c(len(w.asked) >= 8 and len(w.asked) % 8 == 0, "%d request bytes" % len(w.asked))
    c.note("SEN0676: %s mm (true 14320), beyond the 10.5 m of the other radar" % mm)
    w.radar_alive, w.radar_kind = False, "none"
    b.run(330)
    s = status(b)
    c("radar-silent" in s and frames(b, HEALTH)[-1][1]["faults"] & 0x20, "silent radar: " + s)
    c("OVERLOAD" not in s, "the filling of the capacitors is reported as an overload")
    w.cable_short = True
    b.run(70)
    b.run(10, until=lambda: not b.gpio["A"].level(9))
    c("SUPPLY OVERLOAD" in status(b), "overload of the radar supply not shown")
    w.cable_short = False
    b.run(70)
    c("OVERLOAD" not in status(b), "overload still shown after the repair")
    c.clean(b)


def erase_all(c, elf):
    """Deleting every recording takes 40 s and more; the unit goes on measuring meanwhile."""
    page = struct.pack("<HBBHHII120h", 0x5253, 1, 0, 1, 0, 1000, 0, *range(120))
    image = bytearray(b"\xff" * (16 << 20))
    for k in range(64, 71):
        image[k * 256:k * 256 + 256] = page[:12] + struct.pack("<I", k - 64) + page[16:]
    w = World(7)
    b = Board(elf, w, image=image)
    b.run(2)
    c(number(status(b), r"next page (\d+)") == 71, "start behind page 70")
    c("to delete" in b.ask("erase", 0.3) and image[70 * 256] == 0x53, "erased without the full command")
    b.type("erase all-recordings")
    b.run(3)
    c("erasing" in status(b), "not erasing")
    b.run(45)
    s = status(b)
    c("erasing" not in s and "faults: none" in s and "lost 0" in s, "afterwards: " + s)
    c(image.count(0xFF) == len(image), "memory not empty")
    w.shake_ums, w.shake_from, w.shake_to = 400.0, b.now / S + 20, b.now / S + 40
    b.run(80)
    n = b.xf.programs
    c(n > 40 and image[0] == 0x53 and image[n * 256] == 0xFF, "does not begin again at page 0")
    c.clean(b)
    b2 = Board(elf, image=image, nvm=b.nvm)
    b2.run(2)
    c(number(status(b2), r"next page (\d+)") == n, "after a restart: page %s, not %d" % (number(status(b2), r"next page (\d+)"), n))
    c.clean(b2)


def battery_empty(c, elf):
    """Goodbye below 3.10 V, sleep, back above 3.25 V; recordings are not written over."""
    w = World(5)
    w.shake_ums, w.shake_from, w.shake_to = 400.0, 75.0, 100.0
    b = Board(elf, w)
    b.run(130)
    pages = b.xf.programs
    w.battery_mv = 3050
    b.run(1400, until=lambda: b.radio.modes[-1][1] == "sleep" and not b.adc.running)  # still alert for 10 min after the shaking
    bye = [m for _, m in frames(b, HEALTH) if m["flags"] & 0x40]
    c(len(bye) == 3, "%d goodbyes" % len(bye))
    c(not b.adc.running, "converter still on after %.0f s" % (b.now / S))
    c.note("off at %.0f s, after three goodbyes" % (b.now / S))
    n, t0, st = len(b.radio.modes), b.now, b.sleep_ns["stop"]
    b.run(100)
    c(len(b.radio.modes) == n, "radio works while off")
    c(b.gpio["A"].level(9) == 0 and b.gpio["B"].level(2) == 0, "radar or siren on while off")
    c.note("off: stopped %.1f %% of the time" % (100 * (b.sleep_ns["stop"] - st) / (b.now - t0)))
    w.battery_mv = 3400
    w.shake_from, w.shake_to = b.now / S + 700, b.now / S + 725
    b.run(780)
    c(b.adc.running, "does not come back")
    c("start 2" in status(b), "start counter: " + status(b)[:80])
    c(b.xf.programs > pages + 30, "no second recording")
    c.clean(b)  # includes "page programmed twice"


ALL = [start_and_rate, quiet_minute, shaking_and_recording, neighbours_alarm, alarm_frames, self_test, converter_dead,
       watchdog, crash_note, no_crystal, settings_and_power_cut, radio_trouble, long_preamble, charger, other_radar, erase_all, battery_empty]


def one(name):
    setup()
    c, t = Check(), time.time()
    fn = next(f for f in ALL if f.__name__ == name)
    try:
        fn(c, Elf(os.path.join(BUILD, "board.elf")))
    except Exception:
        c.bad.append("broke off: " + traceback.format_exc())
    return name, fn.__doc__.strip(), c.n, c.bad, c.notes, time.time() - t


def main():
    names = sys.argv[2:] or [f.__name__ for f in ALL]
    total = failed = 0
    with multiprocessing.Pool(min(4, os.cpu_count() or 1)) as pool:
        for name, doc, n, bad, notes, wall in pool.imap(one, names, 1):
            print("%s %s: %d checks, %d failed (%.0f s)\n    %s" % ("FAIL" if bad else "ok  ", name, n, len(bad), wall, doc))
            for x in dict.fromkeys(notes):
                print("    - " + x)
            for x in bad:
                print("    FAILED " + x)
            total += n
            failed += len(bad)
            sys.stdout.flush()
    print("emulator: %d scenarios, %d checks, %d failed" % (len(names), total, failed))
    return failed != 0


if __name__ == "__main__":
    sys.exit(main())
