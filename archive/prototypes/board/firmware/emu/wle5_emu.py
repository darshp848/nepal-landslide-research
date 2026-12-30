"""Runs the finished board program (build/board.elf) on an emulated Cortex-M4.

The instructions are executed by Unicorn (QEMU's processor core). Everything around the
core - interrupt controller, clocks, SPI, serial ports, timer, flash, watchdog, radio - is
modelled here from RM0461 rev 11, DS13105 rev 12 and the data sheets of ADS1220 and W25Q128.
The models are strict: anything the manuals forbid is noted in Board.violations, and the
tests want that list to be empty.

Time is approximate: a fixed time per instruction and per register access.
"""
import bisect
import heapq
import math
import random
import re
import struct
import subprocess

from unicorn import (UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB, UC_PROT_ALL, UC_PROT_EXEC,
                     UC_PROT_READ, Uc, UcError)
from unicorn import arm_const as A

US = 1000  # time is counted in ns
MS = 1000 * US
S = 1000 * MS
INSN_NS = 80      # 16 MHz, 1.3 clocks per instruction: a guess, not measured
MMIO_NS = 125
FLASH, FLASH_LEN, NVM = 0x08000000, 256 * 1024, 0x0803E000
RAM, RAM_LEN = 0x20000000, 64 * 1024
LSE_HZ = 32768
RETURN = 0xFFFFFFF8


class PowerCut(Exception):
    """The supply fails in the middle of something."""


class Elf:
    def __init__(self, path, prefix="arm-none-eabi-"):
        run = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True).stdout
        with open(re.sub(r"\.elf$", ".bin", path), "rb") as f:
            self.binary = f.read()
        self.sym = {}
        for line in run(prefix + "nm", path).splitlines():
            p = line.split()
            if len(p) == 3:
                self.sym[p[2]] = int(p[0], 16)
        self.wfi, self.dsb, self.unmask, self.in_it = set(), set(), set(), set()
        left, unmasked = 0, False
        for line in run(prefix + "objdump", "-d", "--no-show-raw-insn", path).splitlines():
            m = re.match(r"\s*([0-9a-f]+):\s+(\S+)", line)
            if not m:
                continue
            at, op = int(m[1], 16), m[2]
            if left:
                self.in_it.add(at)
                left -= 1
            if re.fullmatch(r"it[te]{0,3}", op):
                left = len(op) - 1
            if op == "wfi":
                self.wfi.add(at)
            if op == "dsb":
                self.dsb.add(at)
            if unmasked:
                self.unmask.add(at)
            unmasked = re.search(r"\t(msr\s+PRIMASK|cpsie\s+i)", line) is not None


# ---------------------------------------------------------------- chips on SPI1

class Ads1220:
    """SBAS501D. Conversions run on the converter's own clock: 173.1 a second."""
    PERIOD = int(23664 / 4.096e6 * S)

    def __init__(self, board, rate_error=0.0):
        self.b, self.reg, self.running, self.dead, self.frozen = board, [0] * 4, False, False, False
        self.period = int(self.PERIOD * (1 + rate_error))
        self.gen = self.code = self.count = 0
        self.unread = self.orphan = False
        self.missed = 0           # results overwritten before anybody read them
        self.ohm, self.jammed = 272.7, False
        self.x = self.v = 0.0     # geophone mass during the coil test
        self.hp = [0.0] * 4
        self.rng = random.Random(5)
        self.log = None           # list of (ns, code) when wanted
        self.frame = []

    def restart(self):
        self.gen += 1
        self.running = True
        gen = self.gen
        self.b.at(self.b.now + self.period, lambda: self.convert(gen))

    def volts(self):
        """Geophone SM-24 (28.8 V per m/s, 10 Hz, damping 0.69) with 1 kohm across it."""
        dt, load, w0, zeta = self.period / S, 1000 / 1375, 2 * math.pi * 10, 0.69
        w = w0 * dt / 2
        k = 1 / math.tan(w)
        a0 = k * k + 2 * zeta * k + 1
        x = self.b.world.ground(self.b.now / S)
        h = self.hp
        y = (k * k * (x - 2 * h[0] + h[1]) - 2 * (1 - k * k) * h[2] - (k * k - 2 * zeta * k + 1) * h[3]) / a0
        self.hp = [x, h[0], y, h[2]]
        out = 28.8 * load * y
        route, amps = self.reg[3] >> 5, [0, 10e-6, 50e-6, 1e-4, 2.5e-4, 5e-4, 1e-3, 1.5e-3][self.reg[2] & 7]
        i = amps if route in (1, 3) else 0.0
        for _ in range(20):
            d = dt / 20
            self.v += d * (28.8 * i * load / 0.011 - 2 * zeta * w0 * self.v - w0 * w0 * self.x)
            self.x += d * self.v
        out += 0 if self.jammed else 28.8 * load * self.v
        out += i * (self.ohm + (1000 if route == 1 else 0))
        return out + 1.82e-6 * self.rng.gauss(0, 1)

    def convert(self, gen):
        if gen != self.gen or not self.running or self.dead:
            return
        self.b.at(self.b.now + self.period, lambda: self.convert(gen))
        if (self.reg[1] >> 2) != 0x19:
            self.b.wrong("converter runs with register 1 = %02x" % self.reg[1])
        gain = 1 << ((self.reg[0] >> 1) & 7)
        code = round(self.volts() / (2.048 / gain) * 8388608)
        self.code = 0x1234 if self.frozen else max(-8388608, min(8388607, code))
        self.missed += self.unread and not self.orphan  # nobody can fetch while the processor starts
        self.unread = True
        self.count += 1
        if self.log is not None:
            self.log.append((self.b.now, self.code))
        self.b.gpio["A"].drive(0, 1)  # goes high for 2 modulator clocks, then low
        self.b.gpio["A"].drive(0, 0)

    def select(self, on):
        if on:
            self.frame = []
            self.out = self.code & 0xFFFFFF
        elif self.frame:
            c, n = self.frame[0], len(self.frame)
            if self.dead:
                return
            if c & 0xFE == 0x06:
                self.reg, self.running, self.reset_at = [0] * 4, False, self.b.now
                self.gen += 1
            elif c & 0xFE == 0x08:
                self.unread = self.orphan = False  # the old result is given up on purpose
                self.restart()
            elif c & 0xFE == 0x02:
                self.running = False
            elif c & 0xF0 == 0x40:
                if self.b.now - getattr(self, "reset_at", -MS) < 58 * US:
                    self.b.wrong("converter written less than 58 us after its reset")
                for i in range((c & 3) + 1):
                    self.reg[((c >> 2) & 3) + i] = self.frame[1 + i]
            elif c & 0xF0 == 0x20 or c == 0:
                pass
            else:
                self.b.wrong("converter command %02x" % c)

    def byte(self, tx):
        self.frame.append(tx)
        n, c = len(self.frame), self.frame[0]
        if self.dead:
            return 0xFF
        self.b.gpio["A"].drive(0, 1)
        if c & 0xF0 == 0x20 and n > 1:
            return self.reg[((c >> 2) & 3) + n - 2]
        if c == 0 and n <= 3:
            if n == 3:
                self.unread = False
            return (self.out >> (8 * (3 - n))) & 0xFF
        return 0


class W25q128:
    """W25Q128JV rev I. Refuses what the real chip ignores."""

    def __init__(self, board, image):
        self.b, self.m = board, image
        self.busy_until = 0
        self.wel = self.down = False
        self.frame, self.absent = [], False
        self.erase_ms = 45
        self.erases, self.programs = 0, 0
        self.worst_erase = 0

    def select(self, on):
        if on:
            self.frame = []
            return
        f = self.frame
        if not f or self.absent:
            return
        c, busy = f[0], self.b.now < self.busy_until
        if self.down and c != 0xAB:
            self.b.wrong("flash command %02x during power-down" % c)
            return
        if busy and c != 0x05:
            self.b.wrong("flash command %02x while busy" % c)
            return
        at = int.from_bytes(bytes(f[1:4]), "big") if len(f) >= 4 else 0
        if c == 0x06:
            self.wel = True
        elif c == 0x02:
            if not self.wel or at & 255 or len(f) != 260:
                self.b.wrong("flash program without write enable or not a whole page")
                return
            old = self.m[at:at + 256]
            if old != b"\xff" * 256:
                self.b.wrong("flash page %d programmed twice" % (at >> 8))
            self.m[at:at + 256] = bytes(a & b for a, b in zip(old, f[4:]))
            self.programs += 1
            self.busy(0.4)
        elif c == 0x20:
            if not self.wel:
                self.b.wrong("flash erase without write enable")
                return
            at &= ~4095
            self.m[at:at + 4096] = b"\xff" * 4096
            self.erases += 1
            self.busy(self.erase_ms)
        elif c == 0xC7 and self.wel:
            self.m[:] = b"\xff" * len(self.m)
            self.busy(40000)
        elif c == 0xB9:
            self.down = True
        elif c == 0xAB:
            self.down = False
            self.busy_until = self.b.now + 3 * US

    def busy(self, ms):
        self.busy_until = self.b.now + int(ms * MS)
        self.wel = False

    def byte(self, tx):
        self.frame.append(tx)
        n, c = len(self.frame), self.frame[0]
        if self.absent or self.down:
            return 0xFF
        if c == 0x05 and n > 1:
            return (self.b.now < self.busy_until) | self.wel << 1
        if c == 0x9F and 1 < n < 5:
            return (0xEF, 0x40, 0x18)[n - 2]
        if c == 0x03 and n > 4:
            at = int.from_bytes(bytes(self.frame[1:4]), "big") + n - 5
            return self.m[at % len(self.m)] if self.b.now >= self.busy_until else 0
        return 0xFF


# ---------------------------------------------------------------- the radio

def airtime(length, preamble):
    """Semtech SX1261/2 data sheet, 6.1.4: SF9, 125 kHz, 4/5, header, check sum. In ns."""
    sym = 512 / 125e3
    n = 8 + math.ceil(max(8 * length + 16 - 4 * 9 + 8 + 20, 0) / (4 * 9)) * 5
    return int((preamble + 4.25 + n) * sym * S)


class Radio:
    """The radio on SUBGHZSPI, at the level of its commands (RM0461, section 4)."""
    SYM = int(512 / 125e3 * S)
    LEN = {0x02: 3, 0x07: 2, 0x08: 9, 0x80: 2, 0x82: 4, 0x83: 4, 0x84: 2, 0x86: 5, 0x88: 8, 0x89: 2, 0x8A: 2,
           0x8B: 5, 0x8C: 7, 0x8E: 3, 0x8F: 3, 0x95: 5, 0x96: 2, 0x97: 5, 0x98: 3, 0xC5: 1}

    def __init__(self, board):
        self.b = board
        self.air = []          # what others send: dict(start, end, preamble_end, data, good)
        self.sent = []         # what this unit sent
        self.modes = []        # (ns, mode)
        self.stuck = False
        self.power_up()

    def power_up(self):
        self.mode, self.busy_until, self.selected, self.frame = "sleep", 0, False, []
        self.cfg, self.buf, self.reg = {}, bytearray(256), {0x740: 0x14, 0x741: 0x24, 0x8AC: 0x94, 0x736: 0x0D}
        self.irq = self.mask = self.line = 0
        self.errors, self.gen, self.rx_at, self.rx_len = 0x20, 0, 0, 0
        self.pkt = (0, 0, 0)
        self.slept = -S

    def set_mode(self, m):
        self.gen += 1
        if m != self.mode:
            self.mode = m
            self.modes.append((self.b.now, m))

    def busy(self):
        return self.stuck or self.b.now < self.busy_until or (self.mode == "sleep" and not self.selected)

    def select(self, on):
        if on == self.selected:
            return
        self.selected = on
        if on:
            if self.mode == "sleep":
                if self.b.now - self.slept < 500 * US:
                    self.b.wrong("radio woken less than 0.5 ms after it was sent to sleep")
                self.set_mode("standby")
                self.busy_until = self.b.now + 350 * US
                self.waking = True
            elif self.busy():
                self.b.wrong("radio selected while busy (%s)" % self.mode)
            self.frame = []
        else:
            if self.frame:
                self.command(self.frame)
            self.waking = False

    def byte(self, tx):
        if not self.selected:
            self.b.wrong("radio byte without select")
        self.frame.append(tx)
        f, n = self.frame, len(self.frame)
        c = f[0]
        status = 0x22
        if n == 1:
            return status
        if c == 0x1D and n > 4:
            return self.reg.get((f[1] << 8 | f[2]) + n - 5, 0)
        if c == 0x1E and n > 3:
            return self.buf[(f[1] + n - 4) & 255]
        ans = {0x12: [self.irq >> 8, self.irq & 255], 0x13: [self.rx_len, self.rx_at], 0x14: [190, 20, 190],
               0x17: [self.errors >> 8, self.errors & 255]}.get(c)
        if ans and 2 < n <= 2 + len(ans):
            return ans[n - 3]
        return status

    def raise_irq(self, bits):
        self.irq |= bits & self.mask

    def irq_line(self):
        return bool(self.irq & self.line)

    def ready(self, what):
        """Is everything set for sending or receiving?"""
        c = self.cfg
        if c.get(0x8A) != [1] or c.get(0x8B) != [9, 4, 1, 0]:
            self.b.wrong(what + " without LoRa SF9 125 kHz 4/5")
        if 0x86 not in c:
            self.b.wrong(what + " without frequency")
        if c.get(0x97, [0])[0] != 6 or not self.b.rcc.get(0, 0) & 1 << 21:
            self.b.wrong(what + " without a 3.0 V oscillator supply")
            self.errors |= 0x20
        if not self.reg.get(0x736, 0) & 4 or [self.reg[0x740], self.reg[0x741]] != [0x14, 0x24]:
            self.b.wrong(what + " with wrong polarity or sync word")
        # The next one and the clamp are from Semtech's data sheet, chapter 15; both were found in
        # the SX126x emulator of Zephyr (Apache-2.0), written by other people.
        if what == "sending" and (not self.reg.get(0x889, 0) & 4 or self.reg.get(0x8D8, 0) & 0x1E != 0x1E):
            self.b.wrong("sending without the settings of chapter 15")
        rx, tx = self.b.gpio["B"].level(8), self.b.gpio["C"].level(13)
        if (rx, tx) != ((0, 1) if what == "sending" else (1, 0)):
            self.b.wrong("%s with antenna switch PB8=%d PC13=%d" % (what, rx, tx))

    def freq(self):
        return int.from_bytes(bytes(self.cfg[0x86]), "big") * 32e6 / (1 << 25)

    def command(self, f):
        c, p = f[0], f[1:]
        if c in self.LEN and len(f) != self.LEN[c]:
            self.b.wrong("radio command %02x with %d bytes" % (c, len(f)))
        took = 5 * US
        if c == 0x02:
            self.irq &= ~(p[0] << 8 | p[1])
        elif c == 0x07:
            self.errors = 0
        elif c == 0x08:
            self.mask, self.line = p[0] << 8 | p[1], p[2] << 8 | p[3]
        elif c == 0x0D:
            if p[0] == 0x09 and p[1] in (0x11, 0x12) and self.cfg.get(0x80) != [1]:
                self.b.wrong("oscillator trim written while the oscillator is off")
            for i, v in enumerate(p[2:]):
                self.reg[(p[0] << 8 | p[1]) + i] = v
        elif c == 0x0E:
            for i, v in enumerate(p[1:]):
                self.buf[(p[0] + i) & 255] = v
        elif c == 0x80:
            self.set_mode("standby")
        elif c == 0x84:
            if self.mode != "standby":
                self.b.wrong("radio put to sleep from " + self.mode)
            if not p[0] & 4:
                self.b.wrong("radio sleep loses its settings")
            self.reg.update({0x8AC: 0x94, 0x889: 0x01, 0x736: 0x09})  # not kept, or not promised
            self.slept = self.b.now
            self.set_mode("sleep")
        elif c == 0x89:
            if self.cfg.get(0x97) is None:
                self.errors |= 0x20
            took = 3500 * US
        elif c == 0x98:
            took = 1000 * US
        elif c == 0x8C:
            self.pkt = (p[0] << 8 | p[1], p[2], p[3])
            if p[4] != 1 or p[5] != 0:
                self.b.wrong("radio packet without check sum or with inverted IQ")
        elif c == 0x95:
            if p[2] != 0 or p[3] != 1 or tuple(p[:2]) not in {(2, 2), (2, 3), (3, 5), (4, 7)}:
                self.b.wrong("power stage settings %s" % p)
        elif c == 0x83:
            took = self.transmit()
        elif c == 0x82:
            took = self.receive(int.from_bytes(bytes(p), "big"))
        elif c == 0xC5:
            took = self.cad()
        elif c == 0x94:
            self.b.wrong("Set_RxDutyCycle cannot hear a preamble longer than its cycle")
        elif c not in (0x12, 0x13, 0x14, 0x17, 0x1D, 0x1E, 0x86, 0x88, 0x8A, 0x8B, 0x8E, 0x8F, 0x96, 0x97, 0xC0):
            self.b.wrong("unknown radio command %02x" % c)
        if c in self.LEN:
            self.cfg[c] = p
        if c == 0x96 and p == [1] and not self.reg.get(0x916, 0) & 0x40:
            self.b.wrong("DC-DC converter on without clock detection")
        self.busy_until = max(self.busy_until, self.b.now + took)

    START = 2 * MS  # oscillator module, PLL

    def transmit(self):
        self.ready("sending")
        self.set_mode("tx")
        gen, pre, n = self.gen, self.pkt[0], self.pkt[2]
        begin = self.b.now + self.START
        data = bytes(self.buf[(self.cfg[0x8F][0] + i) & 255] for i in range(n))
        end = begin + airtime(n, pre)
        self.sent.append(dict(start=begin, end=end, preamble=pre, data=data, freq=self.freq(),
                              pa=tuple(self.cfg[0x95][:2]), power=self.cfg[0x8E][0]))

        def done():
            if gen == self.gen:
                self.set_mode("standby")
                self.raise_irq(1)
                if self.b.on_sent:
                    self.b.on_sent(self.sent[-1])
        self.b.at(end, done)
        return self.START

    def send_to_unit(self, data, wake=False, start=None, good=True):
        """Somebody else transmits."""
        start = self.b.now if start is None else start
        pre = 269 if wake else 8
        a = dict(start=start, preamble_end=start + int((pre + 4.25) * self.SYM), end=start + airtime(len(data), pre),
                 data=bytes(data), good=good)
        self.air.append(a)
        self.b.at(start + 5 * self.SYM, lambda: self.hear(a))
        return a

    def on_air(self, t0, t1):
        return [a for a in self.air if a["start"] < t1 and a["end"] > t0]

    def hear(self, a):
        """The receiver may lock on this frame now."""
        if self.mode not in ("rx", "rx1") or self.b.now > a["preamble_end"] - 5 * self.SYM:
            return
        if any(o is not a for o in self.on_air(a["start"], a["end"])):
            return  # two at once: nothing readable
        gen = self.gen
        self.raise_irq(4)
        self.b.at(a["preamble_end"] + 8 * self.SYM, lambda: self.header(gen, a))

    def header(self, gen, a):
        if gen != self.gen:
            return
        self.timeout_off = True
        self.raise_irq(0x10)
        self.b.at(a["end"], lambda: self.got(gen, a))

    def got(self, gen, a):
        if gen != self.gen:
            return
        self.rx_at, self.rx_len = self.cfg[0x8F][1], len(a["data"])
        for i, v in enumerate(a["data"]):
            self.buf[(self.rx_at + i) & 255] = v
        if self.mode == "rx1":
            self.set_mode("standby")
        self.raise_irq(2 if a["good"] else 2 | 0x40)

    def receive(self, ticks):
        self.ready("receiving")
        self.set_mode("rx" if ticks == 0xFFFFFF else "rx1")
        self.timeout_off = False
        self.start_rx(ticks)
        return self.START

    def start_rx(self, ticks):
        gen = self.gen
        for a in self.on_air(self.b.now, self.b.now + 1):
            self.b.at(self.b.now + self.START + 5 * self.SYM, lambda a=a: self.hear(a) if gen == self.gen else None)
        if 0 < ticks < 0xFFFFFF:
            def over():
                if gen == self.gen and not self.timeout_off:
                    self.set_mode("standby")
                    self.raise_irq(0x200)
            self.b.at(self.b.now + ticks * 15625, over)

    def cad(self):
        self.ready("searching")
        p = self.cfg.get(0x88)
        if not p or p[:3] != [2, 23, 10]:
            self.b.wrong("search settings %s" % p)
        self.set_mode("cad")
        gen, t0 = self.gen, self.b.now + self.START
        t1 = t0 + 4 * self.SYM

        def done():
            if gen != self.gen:
                return
            hit = any(min(a["end"], t1) - max(a["start"], t0) > 2 * self.SYM for a in self.air)
            if hit and p[3] == 1:
                self.set_mode("rx1")
                self.timeout_off = False
                self.start_rx(int.from_bytes(bytes(p[4:7]), "big"))
            else:
                self.set_mode("standby")
            self.raise_irq(0x80 | (0x100 if hit else 0))
        self.b.at(t1 + self.SYM // 2, done)
        return self.START


# ---------------------------------------------------------------- pins and serial ports

class Port:
    def __init__(self, board, name):
        self.b, self.name = board, name
        self.moder = {"A": 0xABFFFFFF, "B": 0xFFFFFEBF}.get(name, 0xFFFFFFFF)
        self.pupdr = {"A": 0x64000000, "B": 0x100}.get(name, 0)
        self.odr, self.afr = 0, [0, 0]
        self.ext = {}   # pin: level driven from outside
        self.other = {}
        self.history = []

    def mode(self, pin):
        return self.moder >> (2 * pin) & 3

    def level(self, pin):
        if self.mode(pin) == 1:
            return self.odr >> pin & 1
        if pin in self.ext:
            return self.ext[pin]
        return 1 if (self.pupdr >> (2 * pin) & 3) == 1 else 0

    def drive(self, pin, v):
        old = self.level(pin)
        self.ext[pin] = v
        self.b.edge(self.name, pin, old, self.level(pin))

    def read(self, off):
        if off == 0:
            return self.moder
        if off == 0xC:
            return self.pupdr
        if off == 0x10:
            return sum(self.level(i) << i for i in range(16) if self.mode(i) != 3)
        if off == 0x14:
            return self.odr
        if off in (0x20, 0x24):
            return self.afr[(off - 0x20) // 4]
        return self.other.get(off, 0)

    def write(self, off, v):
        before = [self.level(i) for i in range(16)]
        if off == 0:
            self.moder = v
        elif off == 0xC:
            self.pupdr = v
        elif off == 0x18:
            self.odr = (self.odr & ~(v >> 16)) | (v & 0xFFFF)
        elif off in (0x20, 0x24):
            self.afr[(off - 0x20) // 4] = v
        else:
            self.other[off] = v
        for i in range(16):
            now = self.level(i)
            if now != before[i]:
                self.history.append((self.b.now, i, now))
                self.b.pin_changed(self.name, i, now)


class Usart:
    BYTE = int(10 / 115200 * S)

    def __init__(self, board, name, irq, clock, tx, rx):
        self.b, self.name, self.irq, self.clock = board, name, irq, clock
        self.tx_pin, self.rx_pin = tx, rx
        self.cr1 = self.brr = 0
        self.rdr, self.rxne, self.ore = 0, False, False
        self.txe = self.tc = True
        self.out = bytearray()
        self.lost = 0

    def on(self):
        return bool(self.cr1 & 1)

    def level(self):
        return self.on() and ((self.cr1 & 0x20 and (self.rxne or self.ore)) or (self.cr1 & 0x80 and self.txe))

    def feed(self, data, start=None):
        t = max(self.b.now, start or 0)
        for i, v in enumerate(data):
            self.b.at(t + (i + 1) * self.BYTE, lambda v=v: self.arrive(v))
            if self.name == "USART2":  # the start bit is an edge that can wake the processor
                self.b.at(t + i * self.BYTE, lambda: self.b.edge("A", 3, 1, 0))

    def arrive(self, v):
        port, pin = self.rx_pin
        hears = self.on() and self.cr1 & 4 and self.b.gpio[port].mode(pin) == 2 and not self.b.stopped
        if hears and not self.good_baud():
            v ^= 0x55
        if not hears:
            self.lost += 1
        elif self.rxne:
            self.ore = True
            self.lost += 1
        else:
            self.rdr, self.rxne = v, True

    def good_baud(self):
        return self.brr and abs(self.b.core_hz / self.brr / 115200 - 1) < 0.03

    def read(self, off):
        if off == 0:
            return self.cr1
        if off == 0xC:
            return self.brr
        if off == 0x1C:
            return self.ore << 3 | self.rxne << 5 | self.tc << 6 | self.txe << 7
        if off == 0x24:
            self.rxne = False
            return self.rdr
        return 0

    def write(self, off, v):
        if off == 0:
            self.cr1 = v
            if not v & 1:
                self.rxne = self.ore = False
        elif off == 0xC:
            if self.on():
                self.b.wrong(self.name + " speed changed while running")
            self.brr = v
        elif off == 0x20:
            if v & 8:
                self.ore = False
        elif off == 0x28:
            if not self.txe:
                self.b.wrong(self.name + " byte written while the last one still waits")
            port, pin = self.tx_pin
            if self.b.gpio[port].mode(pin) != 2 or not self.good_baud():
                self.b.wrong(self.name + " sends with a wrong pin or speed")
            self.tc = self.txe = False
            free = max(self.b.now, getattr(self, "free", 0))
            self.free = free + self.BYTE
            self.b.at(free + 1 * US, self.moved)
            self.b.at(self.free, lambda v=v: self.gone(v))

    def moved(self):
        self.txe = True

    def gone(self, v):
        self.out.append(v & 0xFF)
        if self.name == "USART1":
            self.b.radar_asked(v & 0xFF)
        if self.txe and self.b.now >= self.free:
            self.tc = True


# ---------------------------------------------------------------- what is outside

class World:
    """Ground motion, water, battery. Tests change the fields."""

    def __init__(self, seed=1):
        self.rng = random.Random(seed)
        self.river_ums, self.shake_ums = 3.0, 0.0
        self.shake_from = self.shake_to = 1e18
        self.water_mm = 6000.0
        self.battery_mv, self.supply_mv, self.chip_c = 3300.0, 3300.0, 24.0
        self.cable_short = False
        self.radar_alive, self.radar_kind, self.asked = True, "ld2413", bytearray()
        self.phases = [(f, self.rng.random() * 6.28) for f in (9.1, 11.3, 12.9, 14.7, 17.1, 21.3)]

    def ground(self, t):
        """m/s. Six tones that never fall into step: a steady rumble of known strength."""
        a = self.river_ums + (self.shake_ums if self.shake_from <= t < self.shake_to else 0.0)
        s = sum(math.sin(6.283185 * f * t + p) for f, p in self.phases)
        return a * 1e-6 * s / math.sqrt(len(self.phases) / 2)


# ---------------------------------------------------------------- the processor

class Board:
    def __init__(self, elf, world=None, image=None, nvm=None, reset_flags=0x0C000000, lse_ms=300):
        self.elf, self.world = elf, world or World()
        self.image = image if image is not None else bytearray(b"\xff" * (16 << 20))
        self.nvm = nvm if nvm is not None else bytearray(b"\xff" * 8192)
        self.nvm_bad = set()          # double words with a double bit error
        self.cut_after = None         # power fails at this internal flash write
        self.violations, self.resets = [], []
        self.on_sent = None
        self.now, self.events, self.n_event = 0, [], 0
        self.lse_ms, self.core_hz = lse_ms, 16_000_000
        self.uart_log = bytearray()
        self.sleep_ns = {"stop": 0, "sleep": 0}
        self.adc = Ads1220(self)
        self.xf = W25q128(self, self.image)
        self.radio = Radio(self)
        self.reset_flags = reset_flags
        self.bdcr, self.lse_ready = 0, None
        self.siren = []
        self.radar_power = []
        self.lptim_missed = 0
        self.reset()

    # ---- events ----
    def at(self, t, f):
        self.n_event += 1
        heapq.heappush(self.events, (t, self.n_event, f))

    def tick(self, ns):
        self.advance(self.now + ns)

    def advance(self, t):
        while self.events and self.events[0][0] <= t:
            when, _, f = heapq.heappop(self.events)
            self.now = max(self.now, when)
            f()
        self.now = max(self.now, t)

    def wrong(self, text):
        self.violations.append((self.now / S, hex(self.uc.reg_read(A.UC_ARM_REG_PC)), text))

    # ---- reset ----
    def reset(self):
        self.gen = getattr(self, "gen", 0) + 1
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_M4)
        uc.mem_map(FLASH, NVM - FLASH, UC_PROT_READ | UC_PROT_EXEC)
        uc.mem_write(FLASH, self.elf.binary)
        uc.mmio_map(NVM, 0x2000, self.nvm_read, None, self.nvm_write, None)
        ram = getattr(self, "ram", None)
        uc.mem_map(RAM, RAM_LEN, UC_PROT_ALL)
        if ram is not None:
            uc.mem_write(RAM, ram)
        uc.mem_map(0x1FFF7000, 0x1000, UC_PROT_READ)
        cal = {0x5A8: 1000, 0x5C8: 1330, 0x5AA: 1504}
        for off, v in cal.items():
            uc.mem_write(0x1FFF7000 + off, struct.pack("<H", v))
        self.cal = cal
        for base, size in ((0x40000000, 0x14000), (0x48000000, 0x2000), (0x58000000, 0x11000), (0xE000E000, 0x1000)):
            uc.mmio_map(base, size, self.read, base, self.write, base)
        for a in self.elf.wfi:
            uc.hook_add(UC_HOOK_CODE, self.on_wfi, None, a, a)
        for a in self.elf.dsb:
            uc.hook_add(UC_HOOK_CODE, self.on_dsb, None, a, a)
        for a in self.elf.unmask:
            uc.hook_add(UC_HOOK_CODE, self.on_unmask, None, a, a)
        self.rcc = {0x00: 0x61, 0x08: 0x70000}
        self.pwr, self.acr, self.fcr, self.fsr, self.eccr, self.keys = {0: 0x200}, 0x600, 1 << 31, 0, 0, 0
        self.half = None
        self.gpio = {n: Port(self, n) for n in "ABC"}
        self.exti = {k: 0 for k in (0, 4, 0xC, 0x20, 0x24, 0x2C, 0x80, 0x90)}
        self.spi = {b: dict(cr1=0, cr2=0x700, rx=[], busy=0) for b in (0x40013000, 0x58010000)}
        self.u1 = Usart(self, "USART1", 36, (0x60, 14), ("B", 6), ("B", 7))
        old = getattr(self, "u2", None)
        self.u2 = Usart(self, "USART2", 37, (0x58, 17), ("A", 2), ("A", 3))
        if old:
            self.u2.out = old.out
        self.lp = dict(isr=0, ier=0, cfgr=0, cr=0, cmp=0, arr=1, start=None)
        self.adcr = dict(isr=0, cr=0, cfgr2=0, smpr=0, chsel=0, dr=0, ccr=0)
        self.iwdg = dict(on=False, open=False, pr=0, rlr=0xFFF, fed=0)
        self.scr = self.vtor = self.cfsr = 0
        self.syst = dict(csr=0, rvr=0, base=self.now)
        self.stopped_ns, self.stopped, self.wfi, self.want_reset = 0, False, False, None
        self.enabled, self.pend, self.prio, self.active = set(), set(), [0] * 62, []
        # chips keep their state over a reset of the processor, but the world drives these pins
        self.gpio["A"].ext.update({0: 1, 3: 1, 15: 1})
        self.gpio["B"].ext.update({12: 1, 5: 1, 7: 1, 2: 0, 4: 0})
        self.gpio["A"].ext.update({9: 0, 8: 0, 1: 1, 4: 1})
        self.radar_gen = 0
        if self.siren and self.siren[-1][1]:
            self.siren.append((self.now, 0))  # R45 pulls the output down
        self.xf.frame = self.adc.frame = []
        self.uc.reg_write(A.UC_ARM_REG_SP, struct.unpack("<I", self.elf.binary[:4])[0])
        self.pc = struct.unpack("<I", self.elf.binary[4:8])[0] & ~1

    def do_reset(self, flag, why):
        self.resets.append((self.now, why))
        self.adc.orphan = True
        self.reset_flags |= flag | 1 << 26
        self.ram = bytes(self.uc.mem_read(RAM, RAM_LEN))
        self.reset()

    # ---- interrupts ----
    def edge(self, port, pin, old, new):
        if port != "A" or old == new:  # SYSCFG_EXTICR is never written: port A
            return
        if self.exti[4 if new == 0 else 0] >> pin & 1:
            self.exti[0xC] |= 1 << pin
            self.exti_check()

    def exti_check(self):
        on = self.exti[0xC] & self.exti[0x80]
        for pin, irq in ((0, 6), (1, 7), (2, 8), (3, 9), (4, 10)):
            if on >> pin & 1:
                self.pend.add(irq)

    def raised(self, irq):
        """Level of a peripheral's interrupt line."""
        if irq == 36:
            return self.u1.level()
        if irq == 37:
            return self.u2.level()
        if irq == 39:
            return bool(self.lp["isr"] & self.lp["ier"])
        if irq == 50:
            return self.radio.irq_line() and self.exti[0x90] >> 12 & 1
        return False

    WAKES = {6: None, 7: None, 8: None, 9: None, 10: None, 39: (0x80, 29), 50: (0x90, 12), 36: (0x80, 26), 37: (0x80, 27)}

    def next_irq(self):
        best = None
        for irq in self.enabled:
            if irq in self.pend or self.raised(irq):
                if self.stopped:
                    w = self.WAKES.get(irq, 0)
                    if w == 0 or irq in (36, 37) or (w and not self.exti[w[0]] >> w[1] & 1):
                        continue
                if best is None or (self.prio[irq], irq) < (self.prio[best], best):
                    best = irq
        return best

    def enter(self, irq, vector=None):
        uc = self.uc
        r = [uc.reg_read(x) for x in (A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3,
                                      A.UC_ARM_REG_R12, A.UC_ARM_REG_LR)]
        sp = uc.reg_read(A.UC_ARM_REG_SP)
        psr = (uc.reg_read(A.UC_ARM_REG_XPSR) & 0xF80F0000) | 1 << 24 | (1 << 9 if sp & 4 else 0)
        sp = (sp & ~7) - 32
        uc.mem_write(sp, struct.pack("<8I", *r, self.pc, psr))
        uc.reg_write(A.UC_ARM_REG_SP, sp)
        uc.reg_write(A.UC_ARM_REG_LR, 0xFFFFFFF9)
        self.pend.discard(irq)
        self.active.append((irq, self.prio[irq] if irq is not None and irq >= 0 else -2))
        n = vector if vector is not None else 16 + irq
        self.pc = struct.unpack("<I", self.elf.binary[4 * n:4 * n + 4])[0] & ~1
        self.tick(12 * 62)

    def leave(self):
        uc = self.uc
        sp = uc.reg_read(A.UC_ARM_REG_SP)
        f = struct.unpack("<8I", uc.mem_read(sp, 32))
        for x, v in zip((A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3, A.UC_ARM_REG_R12,
                         A.UC_ARM_REG_LR), f):
            uc.reg_write(x, v)
        uc.reg_write(A.UC_ARM_REG_SP, sp + 32 + (4 if f[7] >> 9 & 1 else 0))
        uc.reg_write(A.UC_ARM_REG_XPSR, f[7] & 0xF80F0000 | 1 << 24)
        self.pc = f[6] & ~1
        self.active.pop()
        self.tick(10 * 62)

    # ---- run ----
    def on_wfi(self, uc, at, size, _):
        self.wfi = True
        uc.emu_stop()

    def on_dsb(self, uc, at, size, _):
        """Whatever the program did before a DSB has taken effect: an NMI comes now at the latest.
        (Unicorn cannot stop inside a register access: it would repeat the instruction.)"""
        if self.nmi:
            self.stopping = True
            uc.emu_stop()

    def on_unmask(self, uc, at, size, _):
        """The first instruction after an interrupt-free piece: a waiting interrupt comes here."""
        irq = self.next_irq()
        if (irq is not None and (not self.active or self.prio[irq] < self.active[-1][1])
                and not uc.reg_read(A.UC_ARM_REG_PRIMASK) & 1 and at not in self.elf.in_it):
            self.stopping = True
            uc.emu_stop()

    def step(self, n=250):
        uc = self.uc
        if self.careful:       # interrupts come only between slices, so no slice may take long
            self.careful -= 1
            n = min(n, 30)
        if self.events:
            n = max(1, min(n, (self.events[0][0] - self.now) // INSN_NS + 1))
        before = self.now
        self.wfi = False
        try:
            uc.emu_start(self.pc | 1, RETURN, count=int(n))
            self.pc = uc.reg_read(A.UC_ARM_REG_PC)
        except UcError as e:
            self.pc = uc.reg_read(A.UC_ARM_REG_PC)
            if self.pc < 0xFFFFFFF0:
                self.fault(e)
                return
        if self.pc >= 0xFFFFFFF0:
            self.leave()
        elif not self.wfi and not self.stopping:
            self.advance(max(self.now, before + n * INSN_NS))
        self.stopping = False
        if self.now - before > 22 * US:
            self.careful = 40

    careful = 0
    stopping = False
    dead = False      # the supply has failed for good

    def fault(self, e):
        self.violations.append((self.now / S, hex(self.pc), "fault: %s" % e))
        self.cfsr = 0x100
        self.enter(-1, 3)

    def run(self, seconds=None, until=None, step_check=None):
        end = self.now + int(seconds * S) if seconds is not None else 1 << 62
        while self.now < end:
            if self.want_reset:
                flag, why = self.want_reset
                self.want_reset = None
                self.do_reset(flag, why)
            if self.dead or until and until():
                return True
            masked = self.uc.reg_read(A.UC_ARM_REG_PRIMASK) & 1
            irq = self.next_irq()
            if self.pc not in self.elf.in_it:
                if self.nmi:
                    self.nmi = False
                    self.enter(-14, 2)
                elif irq is not None and not masked and (not self.active or self.prio[irq] < self.active[-1][1]):
                    self.enter(irq)
                self.step()
            else:
                self.step(1)
            if self.wfi:
                self.sleep(end)
        return False

    nmi = False

    def sleep(self, end):
        """At a WFI: go on when an interrupt is pending, even if masked."""
        self.wfi = False
        self.tick(1 * US)
        deep = bool(self.scr & 4)
        if deep:
            if self.u1.on() or not self.u2.tc or not self.radio_spi_idle():
                self.wrong("Stop mode while a serial port or SPI works")
            if self.pwr.get(0, 0) & 7 != 1:
                self.wrong("not Stop 1 but mode %d" % (self.pwr.get(0, 0) & 7))
            if self.exti[0xC] & self.exti[0x80]:
                self.wrong("Stop mode entered with a pending line") if not self.pend else None
        t0 = self.now
        self.stopped = deep
        while self.next_irq() is None and self.now < end and not self.want_reset and not self.dead:
            if not self.events:
                raise RuntimeError("asleep for ever")
            self.advance(self.events[0][0])
        if deep:
            self.sleep_ns["stop"] += self.now - t0
            self.stopped_ns += self.now - t0
            self.stopped = False
            self.tick(5 * US)
        else:
            self.sleep_ns["sleep"] += self.now - t0
        if self.next_irq() is not None:
            self.pc += 2

    def radio_spi_idle(self):
        return not self.radio.selected

    # ---- registers ----
    CLOCK = {0x40013000: (0x60, 12), 0x58010000: (0x64, 0), 0x40013800: (0x60, 14), 0x40004400: (0x58, 17),
             0x40007C00: (0x58, 31), 0x40012400: (0x60, 9), 0x48000000: (0x4C, 0), 0x48000400: (0x4C, 1),
             0x48000800: (0x4C, 2)}

    def read(self, uc, off, size, base):
        self.tick(MMIO_NS)
        return self.access(base + off, size, None) & ((1 << 8 * size) - 1)

    def write(self, uc, off, size, value, base):
        self.tick(MMIO_NS)
        self.access(base + off, size, value)

    def access(self, a, size, v):
        block, off = a & ~0x3FF, a & 0x3FF
        gate = self.CLOCK.get(block)
        if gate and not self.rcc.get(gate[0], 0) >> gate[1] & 1:
            self.wrong("%08x used without its clock" % a)
            return 0
        if block in self.spi:
            return self.spi_reg(block, off, size, v)
        if size != 4 and not (0xE000E400 <= a < 0xE000E500):
            self.wrong("%08x accessed with %d bytes" % (a, size))
        if block == 0x40013800 or block == 0x40004400:
            u = self.u1 if block == 0x40013800 else self.u2
            return u.read(off) if v is None else u.write(off, v) or 0
        if 0x48000000 <= block <= 0x48000800:
            p = self.gpio["ABC"[(block - 0x48000000) >> 10]]
            return p.read(off) if v is None else p.write(off, v) or 0
        h = {0x58000000: self.r_rcc, 0x58000400: self.r_pwr, 0x58000800: self.r_exti, 0x58004000: self.r_flash,
             0x40007C00: self.r_lptim, 0x40012400: self.r_adc, 0x40003000: self.r_iwdg}.get(block)
        if h:
            return h(off, v) or 0
        if a >= 0xE000E000:
            return self.r_core(a, size, v) or 0
        self.wrong("register %08x is not modelled" % a)
        return 0

    def r_rcc(self, off, v):
        if off == 0x90:
            if v is None:
                r = self.bdcr
                if r & 1 and self.lse_ready is not None and self.now >= self.lse_ready:
                    r |= 2
                    if r & 0x80:
                        r |= 1 << 11
                return r
            if not self.pwr.get(0, 0) & 0x100:
                self.wrong("backup domain written while locked")
                return 0
            if v & 1 and not self.bdcr & 1:
                self.lse_ready = None if self.lse_ms is None else self.now + self.lse_ms * MS
            self.bdcr = v & 0xFF
            return 0
        if off == 0x94:
            if v is None:
                r = self.rcc.get(off, 0) & 0x8001
                return r | (r & 1) << 1 | (r >> 1 & 0x4000) | self.reset_flags
            if v & 1 << 23:
                self.reset_flags = 0
            if v & 0x8000:
                self.radio.power_up()
            self.rcc[off] = v
            return 0
        if v is None:
            r = self.rcc.get(off, 0)
            if off == 0 and r & 0x100:
                r |= 0x400
            if off == 8:
                r = r & ~0xC | (r & 3) << 2
            return r
        if off == 8 and v & 3 == 1 and not self.rcc[0] & 0x100:
            self.wrong("switched to a clock that is off")
        self.rcc[off] = v
        return 0

    def r_pwr(self, off, v):
        if off == 0x14 and v is None:
            busy = self.radio.busy()
            return busy << 1 | busy << 2
        if off == 0x90 and v is not None:
            self.radio.select(not v & 0x8000)
        if v is not None:
            self.pwr[off] = v
        return self.pwr.get(off, 0)

    def r_exti(self, off, v):
        if off not in self.exti:
            self.wrong("EXTI register %x" % off)
            return 0
        if v is None:
            return self.exti[off]
        if off in (0xC, 0x2C):
            self.exti[off] &= ~v
        else:
            self.exti[off] = v
            self.exti_check()

    def r_flash(self, off, v):
        if off == 0:
            if v is not None:
                self.acr = v
            return self.acr
        if off == 8 and v is not None:
            want = (0x45670123, 0xCDEF89AB)
            if self.fcr >> 31 and v == want[self.keys]:
                self.keys += 1
                if self.keys == 2:
                    self.keys = 0
                    self.fcr = 0
            else:
                self.wrong("wrong flash key")
        if off == 0x10:
            if v is None:
                return self.fsr
            self.fsr &= ~v
        if off == 0x14:
            if v is None:
                return self.fcr
            if self.fcr >> 31:
                self.wrong("flash control written while locked")
                return 0
            self.fcr = v
            if v & 1 << 16:
                page = v >> 3 & 127
                if not v & 2 or not 124 <= page < 128:
                    self.wrong("internal erase of page %d" % page)
                else:
                    self.power()
                    k = (page - 124) * 2048
                    self.nvm[k:k + 2048] = b"\xff" * 2048
                    self.nvm_bad -= set(range(k, k + 2048, 8))
                    self.tick(22 * MS)  # the processor stands still
                self.fcr &= ~(1 << 16)
        if off == 0x18:
            if v is None:
                return self.eccr
            if v >> 31:
                self.eccr = 0
        return 0

    def power(self):
        if self.cut_after is not None:
            self.cut_after -= 1
            if self.cut_after < 0:
                raise PowerCut()

    def nvm_read(self, uc, off, size, _):
        self.tick(62)
        if off & ~7 in self.nvm_bad and not self.eccr >> 31:
            self.eccr = 1 << 31 | (NVM - FLASH + (off & ~7)) & 0x1FFFF
            self.nmi = True
        return int.from_bytes(self.nvm[off:off + size], "little")

    def nvm_write(self, uc, off, size, v, _):
        if size != 4 or not self.fcr & 1:
            self.wrong("internal flash written without permission")
            return
        if off & 4 == 0:
            self.half = (off, v)
            return
        if not self.half or self.half[0] != off - 4:
            self.wrong("half a double word")
            return
        at, d = off - 4, struct.pack("<II", self.half[1], v)
        self.half = None
        if self.nvm[at:at + 8] != b"\xff" * 8 or at in self.nvm_bad:
            self.fsr |= 8
            self.wrong("internal flash written twice at %x" % at)
            return
        if self.cut_after is not None and self.cut_after <= 0:
            self.nvm[at:at + 8] = bytes(a | 0x5A for a in d)
            self.nvm_bad.add(at)
        try:
            self.power()
        except PowerCut:
            self.dead = True
            return
        self.nvm[at:at + 8] = d
        self.fsr |= 1
        self.tick(82 * US)

    # ---- LPTIM1 ----
    def r_lptim(self, off, v):
        lp = self.lp
        if v is None:
            if off == 0x1C:
                return self.lp_count()
            return {0: lp["isr"], 8: lp["ier"], 0xC: lp["cfgr"], 0x10: lp["cr"], 0x14: lp["cmp"], 0x18: lp["arr"]}[off]
        if off == 4:
            lp["isr"] &= ~v
        elif off in (8, 0xC):
            if lp["cr"] & 1:
                self.wrong("LPTIM settings changed while on")
            lp["ier" if off == 8 else "cfgr"] = v
        elif off == 0x10:
            lp["cr"] = v
            if v & 4 and lp["start"] is None:
                sel = self.rcc.get(0x88, 0) >> 18 & 3
                if sel == 3 and not (self.r_rcc(0x90, None) & 1 << 11):
                    self.wrong("timer without crystal clock")
                lp["hz"] = LSE_HZ if sel == 3 else 32000 * 1.02
                lp["start"] = self.now
                self.lp_arm()
        elif off in (0x14, 0x18):
            if not lp["cr"] & 1:
                self.wrong("LPTIM compare written while off")
            if lp.get("writing%x" % off):
                self.wrong("LPTIM register written again before OK")
            lp["writing%x" % off] = True

            def ok():
                lp["cmp" if off == 0x14 else "arr"] = v
                lp["writing%x" % off] = False
                lp["isr"] |= 8 if off == 0x14 else 0x10
                self.lp_arm()
            self.at(self.now + 90 * US, ok)

    def lp_count(self):
        lp = self.lp
        return int((self.now - lp["start"]) * lp["hz"] / S) & 0xFFFF if lp["start"] is not None else 0

    def lp_arm(self):
        lp = self.lp
        if lp["start"] is None:
            return
        lp["gen"] = lp.get("gen", 0) + 1
        gen, board_gen = lp["gen"], self.gen
        n = (self.now - lp["start"]) * lp["hz"] / S
        ahead = (lp["cmp"] - int(n)) & 0xFFFF or 0x10000

        def match():
            if board_gen == self.gen and lp["gen"] == gen:
                lp["isr"] |= 1
                self.lp_arm()
        self.at(lp["start"] + int((int(n) + ahead) * S / lp["hz"]) + 1, match)

    # ---- analog ----
    def r_adc(self, off, v):
        a, w = self.adcr, self.world
        name = {0: "isr", 8: "cr", 0x10: "cfgr2", 0x14: "smpr", 0x28: "chsel", 0x40: "dr", 0x308: "ccr"}[off]
        if v is None:
            if name == "dr":
                a["isr"] &= ~4
            return a[name]
        if name == "isr":
            a["isr"] &= ~v
        elif name == "chsel":
            a["chsel"] = v
            a["isr"] |= 1 << 13
        elif name == "cr":
            new = v & ~a["cr"]
            a["cr"] |= v & 0x80000007
            a["cr"] = a["cr"] & ~(1 << 28) | v & 1 << 28
            if new & 1 << 28:
                a["reg_on"] = self.now
            if new & 0x80000001 and self.now - a.get("reg_on", -1) < 20 * US:
                self.wrong("converter regulator not ready")
            if new & 1 << 31:
                a["cr"] &= ~(1 << 31)
            if v & 1 and a["cr"] & 1:
                a["isr"] |= 1
            if v & 2:
                a["cr"] &= ~3
                a["isr"] &= ~1
            if v & 4:
                a["cr"] &= ~4
                volt = {2: w.battery_mv / 2, 13: self.cal[0x5AA] * 3300 / 4096,
                        12: (self.cal[0x5A8] + (w.chip_c - 30) * 3.3) * 3300 / 4096}
                ch = a["chsel"].bit_length() - 1
                if ch not in volt or not a["cr"] & 1:
                    self.wrong("conversion of channel %d" % ch)
                a["dr"] = min(4095, round(volt.get(ch, 0) / w.supply_mv * 4096))
                self.at(self.now + 11 * US, lambda: a.update(isr=a["isr"] | 4))
        else:
            a[name] = v

    # ---- watchdog ----
    def r_iwdg(self, off, v):
        d = self.iwdg
        if v is None:
            return 0
        if off == 0:
            if v == 0xCCCC:
                d["on"] = True
            elif v == 0x5555:
                d["open"] = True
            elif v == 0xAAAA:
                d["open"] = False
            if v in (0xCCCC, 0xAAAA) and d["on"]:
                self.feed()
        elif not d["open"]:
            self.wrong("watchdog settings while locked")
        else:
            d["pr" if off == 4 else "rlr"] = v

    def feed(self):
        d = self.iwdg
        d["fed"] = d.get("fed", 0) + 1
        if d.get("armed"):
            d["last"] = self.now
            return
        d["armed"], d["last"], gen = True, self.now, self.gen

        def look():
            if gen != self.gen:
                return
            limit = d["last"] + int((d["rlr"] + 1) * (4 << d["pr"]) * S / 32000)
            if self.now >= limit:
                self.want_reset = (1 << 29, "watchdog")
            else:
                self.at(limit, look)
        self.at(self.now + 100 * MS, look)

    # ---- SPI ----
    def spi_reg(self, base, off, size, v):
        s = self.spi[base]
        if off == 0:
            if v is not None:
                if s["cr1"] & 0x40 and v & 0x40 and (v ^ s["cr1"]) & 0x3F:
                    self.wrong("SPI mode changed while on")
                s["cr1"] = v
            return s["cr1"]
        if off == 4:
            if v is not None:
                s["cr2"] = v
            return s["cr2"]
        if off == 8:
            return 2 | (1 if s["rx"] else 0)
        if off != 0xC:
            return 0
        if size != 1:
            self.wrong("SPI data register accessed with %d bytes" % size)
        if v is None:
            return s["rx"].pop(0) if s["rx"] else self.wrong("SPI read of nothing") or 0
        if not s["cr1"] & 0x40 or s["cr1"] & 0x304 != 0x304 or s["cr2"] & 0x1F00 != 0x1700:
            self.wrong("SPI used with settings %x %x" % (s["cr1"], s["cr2"]))
        hz = self.core_hz / (2 << (s["cr1"] >> 3 & 7))
        self.tick(int(8 * S / hz))
        if base == 0x58010000:
            s["rx"].append(self.radio.byte(v))
            return 0
        a = self.gpio["A"]
        for pin in (5, 6, 7):
            if a.mode(pin) != 2 or a.afr[0] >> 4 * pin & 15 != 5:
                self.wrong("SPI pin PA%d is not an SPI pin" % pin)
        adc, xf = not a.level(4), not a.level(1)
        mode = s["cr1"] & 3
        if adc == xf:
            self.wrong("SPI byte with %s chip selected" % ("both" if adc else "no"))
            s["rx"].append(0)
        elif adc:
            if mode != 1 or hz > 6.6e6:
                self.wrong("converter needs mode 1 and 6.6 MHz at most")
            s["rx"].append(self.adc.byte(v))
        else:
            if mode not in (0, 3):
                self.wrong("flash needs mode 0 or 3")
            s["rx"].append(self.xf.byte(v))
        return 0

    # ---- pins that do something outside ----
    def pin_changed(self, port, pin, level):
        if port == "A" and pin == 4:
            self.adc.select(not level)
        elif port == "A" and pin == 1:
            self.xf.select(not level)
        elif port == "B" and pin == 2:
            self.siren.append((self.now, level))
        elif port == "A" and pin == 9:
            self.radar_power.append((self.now, level))
            self.radar_gen += 1
            if level:
                # U4 limits the current while it fills 4400 uF, and says so
                self.gpio["A"].drive(15, 0)
                gen = self.radar_gen
                self.at(self.now + 30 * MS, lambda: self.gpio["A"].drive(15, 0 if self.world.cable_short else 1)
                        if gen == self.radar_gen else None)
                self.radar_talk(self.radar_gen, self.now + 300 * MS)
                return
            self.gpio["A"].drive(15, 1)
            if self.gpio["B"].mode(6) == 2 or self.gpio["B"].level(6):
                self.wrong("PB6 feeds the RS-485 chip that has just lost its supply")

    def radar_talk(self, gen, when):
        def talk():
            if gen != self.radar_gen:
                return
            w = self.world
            if w.radar_alive and w.radar_kind == "ld2413":
                mm = w.water_mm + w.rng.gauss(0, 15)
                if self.gpio["A"].level(8):
                    self.wrong("RS-485 driver on while the radar talks")
                self.u1.feed(bytes.fromhex("f4f3f2f10400") + struct.pack("<f", mm) + bytes.fromhex("f8f7f6f5"))
            self.radar_talk(gen, self.now + 160 * MS)
        self.at(when, talk)

    def radar_asked(self, v):
        """SEN0676: Modbus, answers register 1. The request is the one printed in its maker's wiki."""
        w = self.world
        if not self.gpio["A"].level(8):
            self.wrong("byte sent to the radar with the RS-485 driver off")
        w.asked.append(v)
        if w.radar_kind != "sen0676" or bytes(w.asked[-8:]) != bytes.fromhex("010300010001d5ca"):
            return
        gen = self.radar_gen

        def answer():
            if gen != self.radar_gen or not self.gpio["A"].level(9):
                return
            if self.gpio["A"].level(8):
                self.wrong("RS-485 driver still on while the radar answers")
            d = bytes((1, 3, 2)) + struct.pack(">H", int(w.water_mm))
            c = 0xFFFF
            for x in d:
                c ^= x
                for _ in range(8):
                    c = c >> 1 ^ 0xA001 if c & 1 else c >> 1
            self.u1.feed(d + struct.pack("<H", c))
        self.at(self.now + 10 * MS, answer)

    # ---- core registers ----
    def r_core(self, a, size, v):
        off = a - 0xE000E000
        if off == 0x10:
            if v is not None:
                self.syst.update(csr=v)
            return self.syst["csr"]
        if off == 0x14:
            if v is not None:
                self.syst["rvr"] = v
            return self.syst["rvr"]
        if off == 0x18:
            if v is not None:
                self.syst["base"] = self.now
                self.stopped_ns = 0
                return 0
            n = (self.now - self.syst["base"] - self.stopped_ns) * self.core_hz // S
            return -n % (self.syst["rvr"] + 1)
        if 0x100 <= off < 0x108 or 0x180 <= off < 0x188 or 0x280 <= off < 0x288:
            if v is None:
                return 0
            for i in range(32):
                if v >> i & 1:
                    n = i + 8 * (off & 0x7F)
                    if off < 0x180:
                        self.enabled.add(n)
                    elif off < 0x200:
                        self.enabled.discard(n)
                    else:
                        self.pend.discard(n)
            return 0
        if 0x400 <= off < 0x43E and size == 1:
            if v is not None:
                self.prio[off - 0x400] = v >> 4
            return 0
        if off == 0xD08:
            self.vtor = v if v is not None else self.vtor
            return self.vtor
        if off == 0xD0C and v == 0x05FA0004:
            self.want_reset = (1 << 28, "software")
            return 0
        if off == 0xD10:
            self.scr = v if v is not None else self.scr
            return self.scr
        if off == 0xD28:
            return self.cfsr
        self.wrong("core register %08x" % a)

    # ---- helpers for tests ----
    def text(self):
        return self.u2.out.decode("latin1")

    def type(self, line):
        """Types a line, waking the port first like a person would."""
        self.u2.feed(b"\r")
        self.run(0.05)
        self.u2.feed(line.encode() + b"\r")

    def ask(self, line, seconds=1.0):
        n = len(self.u2.out)
        self.type(line)
        self.run(seconds)
        return self.u2.out[n:].decode("latin1")

    def u32(self, name, off=0):
        return struct.unpack("<I", self.uc.mem_read(self.elf.sym[name] + off, 4))[0]

    def stack_free(self):
        lo = self.elf.sym["_end"]
        m = bytes(self.uc.mem_read(lo, RAM + RAM_LEN - lo))
        n = 0
        while m[n:n + 4] == b"\xa5\xa5\xa5\xa5":
            n += 4
        return n, len(m)
