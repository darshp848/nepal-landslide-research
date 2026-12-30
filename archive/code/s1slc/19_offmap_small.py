"""EXPLORATORY (written 23 Dec 2026 after the frozen offset result was seen): same offset maps with a quarter-size chip
(24 lines x 96 samples, about 335 x 190 m on the ground) to test whether rock points in the source are pulled by moving ice next to them.
Usage: 19_offmap_small.py track A:B [A:B ...]   Output small/offmap/"""
import importlib
import sys

from s1 import D

m = importlib.import_module("13_offmap")
m.NL, m.NS = 24, 96
m.D = D / "small"
(D / "small").mkdir(exist_ok=True)
for p in sys.argv[2:]:
    m.main(int(sys.argv[1]), p)
