"""Filter coefficients of the geophone channel, and proof that the firmware holds the same numbers."""
import cmath
import math
import re
from pathlib import Path

FS = 175.0
SEIS = Path(__file__).parents[2] / "firmware/src/sn_seis.c"


def butterworth2(kind, f0):
    """Second-order Butterworth by the bilinear transform with pre-warping: b0 b1 b2 a1 a2."""
    k = math.tan(math.pi * f0 / FS)
    norm = 1 / (1 + math.sqrt(2) * k + k * k)
    b = (norm, -2 * norm, norm) if kind == "high" else (k * k * norm, 2 * k * k * norm, k * k * norm)
    return (*b, 2 * (k * k - 1) * norm, (1 - math.sqrt(2) * k + k * k) * norm)


def gain(c, f):
    z = cmath.exp(-2j * math.pi * f / FS)
    return abs((c[0] + c[1] * z + c[2] * z * z) / (1 + c[3] * z + c[4] * z * z))


HP, LP = butterworth2("high", 5), butterworth2("low", 40)


def band(f):
    """Gain of both filters together."""
    return gain(HP, f) * gain(LP, f)


def main():
    text = SEIS.read_text()
    print("| Filter | Coefficients in Q2.29 | Same as the firmware |\n|---|---|---|")
    for name, c in (("HP5", HP), ("LP40", LP)):
        q = [round(v * 2 ** 29) for v in c]
        there = [int(v) for v in re.search(name + r" = \{([^}]*)\}", text)[1].split(",")]
        assert max(abs(a - b) for a, b in zip(q, there)) <= 1, (name, q, there)
        print(f"| {name} | {', '.join(map(str, q))} | yes |")
    print("\n| Frequency, Hz | 1 | 5 | 10 | 20 | 40 | 60 | 80 |\n|---|---|---|---|---|---|---|---|")
    print("| Gain | " + " | ".join(f"{band(f):.2f}" for f in (1, 5, 10, 20, 40, 60, 80)) + " |")


if __name__ == "__main__":
    main()
