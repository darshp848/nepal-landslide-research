#!/usr/bin/env python3
"""Sizes of the finished program, and an estimate of the deepest stack use.

Fails if less than 20 % of the 256 KB flash or of the 64 KB RAM is free (pass mark P6).
Stack: gcc writes the need of every function (-fstack-usage); the calls are read from the
machine code. A call through a pointer (the table sn_hal_t) counts as the deepest function
of that table. Interrupts: the deepest ordinary one, the converter's on top of it, and one
NMI, each with 36 bytes that the processor saves.
"""
import glob
import re
import subprocess
import sys

FLASH, RAM, NVM = 256 * 1024, 64 * 1024, 8 * 1024
ISRS = ["console_wake_isr", "radar_uart_isr", "console_uart_isr", "sys_timer_isr", "radio_isr"]


def main():
    build, prefix = sys.argv[1], sys.argv[2]
    elf = build + "/board.elf"
    run = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True).stdout
    text, data, bss = (int(x) for x in run(prefix + "size", elf).splitlines()[1].split()[:3])

    own = {}
    for f in glob.glob(build + "/*.su"):
        for line in open(f):
            where, size, _ = line.rstrip().split("\t")
            name = re.sub(r"\..*", "", where.split(":")[-1])
            own[name] = max(own.get(name, 0), int(size))
    calls, here, unknown = {}, None, set()
    for line in run(prefix + "objdump", "-d", "--no-show-raw-insn", elf).splitlines():
        m = re.match(r"[0-9a-f]+ <([^>]+)>:", line)
        if m:
            here = re.sub(r"\..*", "", m[1])
            calls.setdefault(here, set())
            continue
        m = re.search(r"\t(bl|b|b\.w|b\.n|beq\.w|bne\.w)\t[0-9a-f]+ <([^>+]+)>", line)
        if m:
            calls[here].add(re.sub(r"\..*", "", m[2]))
        elif re.search(r"\t(blx|bx)\t(r\d+|ip)", line):
            calls[here].add("*")
    calls["*"] = {n for n in calls if n.startswith("hal_")}
    memo = {}

    def deep(n, path=()):
        if n in path:
            return 0, path  # no recursion in this program; would show as too small
        if n not in memo:
            if n not in own and n != "*":
                unknown.add(n)
            below = max((deep(c, path + (n,)) for c in calls.get(n, ()) if c != n), key=lambda x: x[0], default=(0, ()))
            memo[n] = own.get(n, 24 if n != "*" else 0) + below[0], (n,) + tuple(below[1])
        return memo[n]
    need, chain = deep("main")
    isr = max(deep(n)[0] for n in ISRS) + 36 + deep("adc_ready_isr")[0] + 36 + deep("nvm_nmi_isr")[0] + 36
    stack = need + isr + 32
    flash, ram = text + data + NVM, data + bss + stack
    print("flash %6d of %d bytes: program %d, store %d -> %.1f %% free" %
          (flash, FLASH, text + data, NVM, 100 * (1 - flash / FLASH)))
    print("RAM   %6d of %d bytes: variables %d, stack at most %d -> %.1f %% free" %
          (ram, RAM, data + bss, stack, 100 * (1 - ram / RAM)))
    print("deepest calls: " + " > ".join(x for x in chain if x != "*"))
    if unknown - {"memcpy", "memset", "memcmp", "memmove", "strcmp", "strlen"}:
        print("counted as 24 bytes: " + " ".join(sorted(unknown)))
    if flash > 0.8 * FLASH or ram > 0.8 * RAM:
        sys.exit("less than 20 % free")


main()
