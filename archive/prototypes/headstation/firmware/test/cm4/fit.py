"""Adds the deepest stack (from gcc's call graph) and the allowance for the missing hardware layer."""
import re
import sys
from pathlib import Path

FLASH, RAM = 256 * 1024, 64 * 1024
# GUESS: radio driver, SPI, serial flash, clock, sleep, start-up. No such code exists yet; ST's own
# SubGHz example programs were not built for comparison.
PORT_FLASH, PORT_RAM, PORT_STACK = 40 * 1024, 6 * 1024, 1024

build, size = sys.argv[1], sys.argv[2].split()
text, data, bss = map(int, size[:3])
own, calls = {}, {}
for f in Path(build, "cm4").glob("*.ci"):
    for title, label in re.findall(r'node: \{ title: "([^"]*)" label: "([^"]*)"', f.read_text()):
        m = re.search(r"(\d+) bytes \((\w+)", label)
        if m:
            own[title.split(":")[-1]] = int(m[1])
    for a, b in re.findall(r'edge: \{ sourcename: "([^"]*)" targetname: "([^"]*)"', f.read_text()):
        calls.setdefault(a.split(":")[-1], set()).add(b.split(":")[-1])
HAL = max(own[k] for k in ("spi", "send", "nw", "nr", "sr", "sw", "flash"))


def deepest(f, path=()):
    assert f not in path, f"recursion: {path} {f}"
    below = [deepest(g, path + (f,)) for g in calls.get(f, ()) if g in own]
    if "__indirect_call" in calls.get(f, ()):
        below.append(HAL)
    return own.get(f, 0) + max(below, default=0)


stack = deepest("main")
ram = data + bss + stack
print(f"program {text + data} bytes, fixed memory {data + bss}, deepest stack {stack}")
f, r = text + data + PORT_FLASH, ram + PORT_RAM + PORT_STACK
print(f"with the allowance for the hardware layer (guess): program {f} = {f / FLASH:.0%}, memory {r} = {r / RAM:.0%}; "
      f"free {1 - f / FLASH:.0%} and {1 - r / RAM:.0%}")
sys.exit(0 if f <= 0.8 * FLASH and r <= 0.8 * RAM else 1)
