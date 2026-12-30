"""Calculations for the board. Writes docs/CALCULATIONS.md. Run: python3 calc/board_calc.py (needs ngspice for two of them)."""
import math, os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "../../sensornode/hardware/calc"))
import radar_supply, signal_noise as sn
from power import day, QUIET, BUSY, USABLE, V_LOGIC, V_CELL, EFF
out = []
p = lambda *a: out.append(" ".join(str(x) for x in a))
K = 1.380649e-23


def spice(text):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "a.cir"); open(f, "w").write(text)
        return subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, cwd=d).stdout


def val(s, name):
    m = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", s, re.M)
    return float(m.group(1))


p("# Calculations for the board\n\nWritten by `python3 board/calc/board_calc.py`. Do not edit by hand. **Calculated, not measured.** ESTIMATE marks a number without a source.\n")

# ------------------------------------------------------------------ noise
p("## 1. Noise at the geophone input\n")
BW = 87.0
Rsrc = 375 * 1000 / 1375; Rser = 2 * (1000 + 100)
th = lambda r: math.sqrt(4 * K * 293 * r * BW)
rows = [("Converter ADS1220, gain 8, 175 samples a second", 1.82e-6, "data sheet, noise table for AVDD 3.3 V, internal reference"),
        ("Heat noise of coil and damping resistor, 273 ohm", th(Rsrc), "4kTR over 87 Hz"),
        ("Heat noise of R23, R24, R27, R28, 2200 ohm (left out of the first calculation)", th(Rser), "4kTR over 87 Hz"),
        ("Common voltage: noise of U9 (130 uV RMS over 10 Hz to 100 kHz, half of it at VMID), 95 dB rejection", 130e-6 / 2 * 10 ** (-95 / 20), "U9 and U2 data sheets, worst rejection"),
        ("Ripple of U7 at light load, 20 mV RMS (ESTIMATE), through U9 (40 dB, ESTIMATE for the worst frequency) and the converter (80 dB, minimum)", 20e-3 * 10 ** (-120 / 20), "U2 data sheet for the last step"),
        ("Voltage along the ground copper while the radio sends: 100 mA x 1 mohm (ESTIMATE), 95 dB rejection", 100e-3 * 1e-3 * 10 ** (-95 / 20), "")]
S = sn.SENS_LOADED
p("| Source | Volts RMS at the input | As ground speed, nm/s RMS | From |\n|---|---|---|---|")
for n, v, s in rows:
    p(f"| {n} | {v * 1e9:.1f} nV | {v / S * 1e9:.2f} | {s} |")
tot = math.sqrt(sum(v * v for _, v, _ in rows)); um = tot / S * 1e6
p(f"| **Root of the sum of squares** | **{tot * 1e9:.0f} nV** | **{tot / S * 1e9:.0f}** | divided by {S:.2f} V/(m/s) |\n")
p(f"- River unit: trigger floor 20 um/s. Noise is {um:.3f} um/s, {20 / um:.0f} times less. Mark (2 um/s): **{'passed' if um < 2 else 'FAILED'}**.")
p(f"- Head station: 1 um/s taken as the smallest useful signal. Noise is {1 / um:.0f} times less. Mark (0.33 um/s): **{'passed' if um < 0.33 else 'FAILED'}**.")
p(f"- The converter makes nearly all of it. At gain 32 the data sheet gives 0.57 uV ({0.57e-6 / S * 1e6:.3f} um/s), at gain 128 0.26 uV ({0.26e-6 / S * 1e6:.3f} um/s), but clipping then starts at {2.048 / 32 / S * 1e3:.1f} and {2.048 / 128 / S * 1e3:.2f} mm/s. The board allows it, the firmware uses gain 8.")
p("- **Not in the sum:** hum and radio signals picked up by the geophone cable, and rectified radio signals in the diodes. Nobody can calculate them well: bring-up step 8 measures them.\n")

# ------------------------------------------------------------------ coil test
p("## 2. Coil test: where the 50 uA flow\n")


def coil(kelvin, rth=6000.0, vm=1.5, i=50e-6):
    """Voltages with the test current on. kelvin: return through R26, R44; otherwise through the measuring wire R24, R28."""
    rc = 375 * 1000 / 1375
    if kelvin:
        gn = vm + i * (rth + 100 + 1000); gp = gn + i * rc; a0, a1 = gp, gn; pin = gp + i * 1100
    else:
        a1 = vm + i * rth; gn = a1 + i * 1000; gp = gn + i * rc; a0 = gp; pin = gp + i * 1000
    return (a0 - a1) / i, (a0 + a1) / 2, pin


p("| | Resistance the firmware sees | Limits in the firmware | Verdict | Middle voltage | Pin AIN2, limit 2.1 V |\n|---|---|---|---|---|---|")
for name, k, r in (("Plan of pull request 1: bias at AIN1, 2 x 15 kohm", False, 7500.0), ("This board: return through R26 and R44, 2 x 12 kohm", True, 6000.0)):
    o, cm, pin = coil(k, r)
    p(f"| {name} | {o:.0f} ohm | 137 to 546 ohm | {'**every good geophone reported as cable open**' if o > 546 else 'good'} | {cm:.2f} V | {pin:.2f} V |")
o, cm, pin = coil(True, 6000.0, 1.5 * 1.015, 53e-6)
p(f"\nWorst case (supply +1.5 %, current +6 %): AIN2 at {pin:.2f} V against {3.0 * 1.015 - 0.9:.2f} V allowed. With the supply 1.5 % low: {coil(True, 6000.0, 1.5 * 0.985, 53e-6)[2]:.2f} V against {3 * 0.985 - 0.9:.2f} V.")
p("The quiet middle voltage is 1.5 V, inside the 1.22 to 1.78 V that the converter needs at gain 8 and full signal.\n")

# ------------------------------------------------------------------ surge
p("## 3. Surges\n")
p(f"- **Geophone line.** GDT2 may let 550 V through before it fires (1000 V per microsecond). R23 then carries {550 / 1000 * 1000:.0f} mA for well under a microsecond, later about {10 / 1000 * 1000:.0f} mA while the tube burns at 10 V. The diode BAV199 stands 2 A for 1 us (maker's sheet, see parts.csv). Behind it R27 keeps the pin current near {(1.2 - 0.6) / 100 * 1000:.0f} mA (limit 10 mA).")
q = 10e-3 * 1e-3
p(f"- The clamped charge goes into the quiet 3.0 V: 10 mA for 1 ms into C9 and C16 (about 15 uF working) lifts it by {q / 15e-6:.1f} V; U2 stands 7 V.")
def main_side(diode):
    return spice(f"""surge into the main half, radar on, sun on, cells full and switched off by the charger
V1 s 0 PWL(0 0 1.2u 1000 50u 500 100u 250 200u 60 400u 0)
R1 s a 42
B1 a 0 I = V(a) > 6.7 ? (V(a)-6.7)/0.045 : 0
R10 a b 1
{'D14 c b DS' if diode else 'R14 c b 1m'}
.model DS D(IS=1e-6 RS=0.05 N=1.05 BV=40 CJO=200p)
C10 c d 180u IC=4.5
RE d 0 0.035
U4 c sys 0.1
C34 sys 0 30u IC=4.5
RL sys 0 100
.ic V(a)=4.5 V(b)=4.5 V(c)=4.5 V(sys)=4.5
.tran 0.1u 400u uic
.meas tran va MAX V(a)
.meas tran vc MAX V(c)
.meas tran vs MAX V(sys)
.end""".replace("U4 c sys", "RU4 c sys"))


r0, r = main_side(False), main_side(True)
p(f"- **RADAR_V at the main half.** 1 kV, 1.2/50 us behind 42 ohm: the clamp D3 lets {val(r, 'va'):.1f} V through. U4 conducts backwards for some milliseconds, so without D14 the supply line SYS would rise to {val(r0, 'vs'):.1f} V in the sun; U6 stands 5.5 V there. With D14: SYS {val(r, 'vs'):.1f} V, U4 {val(r, 'vc'):.1f} V. Simulated with ngspice, clamp as 6.7 V plus 45 mohm (from 9.2 V at 65 A less the breakdown voltage). The review of this board found this.")
r = spice("""surge2
V1 s 0 PWL(0 0 1.2u 1000 50u 500 100u 250 200u 60 400u 0)
R1 s a 42
B1 a 0 I = V(a) > 6.7 ? (V(a)-6.7)/0.045 : 0
R54 a e 1
C24 e c 3500u IC=4.4
RE c 0 0.025
C31 e d 180u IC=4.4
RF d 0 0.07
.ic V(a)=4.4 V(e)=4.4
.tran 0.1u 400u uic
.meas tran va MAX V(e)
.end""")
rc = spice("""surge3
V1 s 0 PWL(0 0 1.2u 1000 50u 500 100u 250 200u 60 400u 0)
R1 s a 42
B1 a 0 I = V(a) > 6.7 ? (V(a)-6.7)/0.045 : 0
R54 a e 1
C24 e c 2600u IC=4.4
RE c 0 0.2
C31 e d 150u IC=4.4
RF d 0 0.08
.ic V(a)=4.4 V(e)=4.4
.tran 0.1u 400u uic
.meas tran va MAX V(e)
.end""")
p(f"- **VCAB_R in the radar half.** The same surge: C24, C30 (25 mohm together, ESTIMATE) and C31 behind R54 hold it at {val(r, 'va'):.1f} V; U8 stands 6 V. **At -40 C** C24 and C30 may have 0.2 ohm together (ESTIMATE): then {val(rc, 'va'):.1f} V, {'still inside' if val(rc, 'va') < 6 else '**above the limit**'}. The radar half is the cheap one that may be lost.")
p("- **Data lines.** The tube fires near 90 V because R16 and R17 let the voltage rise: at 7 A they hold 70 V while D4 holds 15 to 20 V. U5 stands 70 V.")
p("- **None of this survives a direct strike.**\n")

# ------------------------------------------------------------------ radar supply
p("## 4. Radar supply through 20 m of cable, with the current limit\n")


def lowest(uF, limit=0.475, extra=1.0 + 1.0 + 0.135 + 0.14, battery=3.0):
    base, qb = radar_supply.burst(); ohm = 2 * 20 * 0.070 + extra
    amp = lambda i, v: i * radar_supply.V_RADAR / radar_supply.EFF / v
    battery -= 0.35  # D14
    v = battery - 0.05; dt = 5e-6; T = 0.16; long = qb / 1000 / (0.74 - base / 1000); low = 9
    for cyc in range(6):
        t = 0
        while t < T:
            i = min(limit, (battery - v) / ohm)
            v += (i - amp(0.74 if t < long else base / 1000, v)) / (uF * 1e-6) * dt; t += dt
            low = min(low, v)
            if v < 1.3:
                return None, None
    return low, v


p("| C24 and C30 | Lowest voltage at the converter | It needs | |\n|---|---|---|---|")
for uf, n in ((4400, "2 x 2200 uF, fitted"), (2640, "the same with 40 % lost to cold and age"), (2200, "one alone, new"), (1320, "one alone with 40 % lost")):
    lo, end = lowest(uf)
    p(f"| {n} | {'collapses' if lo is None else f'{lo:.2f} V'} | 1.3 V running | {'too small' if lo is None else 'works'} |")
t = 4400e-6 * 3.0 / 0.475
p(f"\nStart: filling them takes about {t * 1000:.0f} ms at the current limit (U4 reports a fault meanwhile, the firmware ignores it for the first 100 ms). Battery at 3.0 V, radar cycle 160 ms, six cycles.")
p(f"**Shorted cable:** 0.52 A at 3.2 V make {0.52 * 3.2:.1f} W in U4; it heats up, switches itself off and tries again. The cells and the 3.3 V stay up. With the plain switch of the first plan the current would have been limited only by the cable: at a short near the box more than the 3.1 A at which the charger chip cuts off the cells, and after a few tries it stays off until the sun shines.\n")

# ------------------------------------------------------------------ charger
p("## 5. Charger\n")
RT = {-10: 5.5, -5: 4.231, 0: 3.2657, 5: 2.539, 10: 1.99, 15: 1.571, 20: 1.249, 25: 1.0, 30: 0.8057, 35: 0.6531, 40: 0.5327, 45: 0.4369, 50: 0.3603, 55: 0.2986, 60: 0.2488, 65: 0.2083, 70: 0.1752}


def temp(r):
    ks = sorted(RT)
    for a, b in zip(ks, ks[1:]):
        if RT[a] >= r >= RT[b]:
            return a + (b - a) * math.log(RT[a] / r) / math.log(RT[a] / RT[b])


p("Thermistor TDK B57861S0103F040 (table 8016, B = 3988 K) on the TS pin. with R55 = 560 ohm in series. The cells may be charged from 0 to 60 C.\n\n| Border | Typical | Worst case of the chip |\n|---|---|---|")
I = (38e-6, 36.5e-6, 39.5e-6)
c = [temp((v / i - 560) / 1e4) for v, i in ((1.0075, I[0]), (1.0575, I[1]), (0.9575, I[2]))]
h = [temp((v / i - 560) / 1e4) for v, i in ((0.115, I[0]), (0.105, I[2]), (0.125, I[1]))]
e = [temp((v / i - 560) / 1e4) for v, i in ((0.82, I[0]), (0.86, I[1]), (0.7775, I[2]))]
p(f"| Too cold, stops | {c[0]:.1f} C | {c[1]:.1f} to {c[2]:.1f} C |\n| Warm enough again | {e[0]:.1f} C | {e[1]:.1f} to {e[2]:.1f} C |\n| Too hot, stops | {h[0]:.0f} C | {h[2]:.0f} to {h[1]:.0f} C |")
p(f"\nThe chip takes less than 90 mV on this pin for 10 s, with the sun on, as the order to switch everything off when the sun goes. That happens at {temp((0.09 / I[0] - 560) / 1e4):.0f} C at the cells (without R55 at {temp(0.09 / I[0] / 1e4):.0f} C), or with a shorted sensor wire.")
old = lambda r, B: 1 / (1 / 298.15 + math.log(r / 1e4) / B) - 273.15
p(f"\nThe type planned before (NCP15XH103, B = 3380 K) would in the worst case have allowed charging down to {old(1.0575 / 36.5e-6, 3380):.1f} C.")
p(f"- Heat: the panel at 7.3 V and 330 mA into a 3.3 V cell puts {(7.3 - 0.4 - 3.3) * 0.33:.1f} W into U6; at 68 C/W (maker's test board) that is {(7.3 - 0.4 - 3.3) * 0.33 * 68.3:.0f} C above the air in the box. Above about {100 - (7.3 - 0.4 - 3.3) * 0.33 * 68.3:.0f} C air the chip slows down by itself. The firmware also stops charging above 50 C.")
p(f"- Panel reversed: D2 blocks, D1 conducts the 0.33 A. Panel at its highest, open and at -40 C: 8.51 V x 1.2 = {8.51 * 1.2:.1f} V, D1 starts at 15.6 V and holds 23.2 V, U6 stands 25 V.")
r = spice("""reversed cells while the charger pushes
VB bn 0 DC 0 PWL(0 3.3 1m 3.3 1.001m -3.3 20m -3.3)
RB bn bf 0.06
M1 bf g vb vb PM W=1 L=1u
.model PM PMOS(VTO=-0.9 KP=40u LEVEL=1 RD=0.02)
D1 bf vb DB
.model DB D(IS=1e-12 RS=0.03)
R3 g 0 10k
C2 vb 0 8u IC=3.2
ICH 0 vb DC 7m
.tran 1u 20m uic
.meas tran vmin MIN V(vb) FROM=1.0m TO=20m
.meas tran ipk MIN I(VB)
.meas tran vend FIND V(vb) AT=19m
.end""")
p(f"- **Cells reversed**, even with the sun out: when the cells are swapped, C2 discharges through Q1 until Q1 closes; the lowest voltage at U6 is {val(r, 'vmin'):.2f} V (limit -0.3 V), and it settles at {val(r, 'vend'):.2f} V with the 7 mA that the charger gives an empty cell. Simulated with ngspice and a simple transistor model.\n")

# ------------------------------------------------------------------ antenna
p("## 6. Antenna line\n")


def z0(w, h, t, er):
    """Microstrip, Hammerstad and Jensen, thickness by Wheeler's correction"""
    we = w + t / math.pi * (1 + math.log(4 * math.e / math.sqrt((t / h) ** 2 + (1 / math.pi / (w / t + 1.1)) ** 2))) * (1 + 1 / er) / 2
    u = we / h
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    fu = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    return 60 / math.sqrt(ee) * math.log(fu / u + math.sqrt(1 + (2 / u) ** 2)), ee


z, ee = z0(0.35, 0.2104, 0.035, 4.4)
p(f"Track 0.35 mm wide, 0.2104 mm above the ground layer (a common 4-layer build with 7628 cloth, Er 4.4, to be confirmed with the maker of the boards), copper 0.5 mm away at the sides: {z:.0f} ohm, about 12 mm long, a small part of the wavelength ({3e11 / 866e6 / math.sqrt(ee):.0f} mm).")
xl = 2 * math.pi * 866e6 * 82e-9; xc = 1 / (2 * math.pi * 866e6 * 47e-12)
zl = 1 / (1 / 50 + 1 / (1j * xl)) - 1j * xc; g = abs((zl - 50) / (zl + 50))
p(f"L2 (82 nH, {xl:.0f} ohm at 866 MHz) and C23 (47 pF, {xc:.1f} ohm): return loss {-20 * math.log10(g):.0f} dB, loss {-10 * math.log10(1 - g * g):.2f} dB with perfect parts.\n")

# ------------------------------------------------------------------ power
p("## 7. What the changes cost in battery\n")
logic = V_LOGIC / V_CELL / EFF
q0 = sum(day(QUIET).values()); extra = (0.125 - 0.1) * 24 * logic + 0.0016 * 24 + 0.001 * 24 + 0.12 * QUIET["radar"] / 3600
p(f"Middle voltage 2 x 12 instead of 2 x 15 kohm, battery divider 1.6 uA, U4 asleep 1 uA and 0.12 mA while the radar is on: {extra:.1f} mAh a day on top of {q0:.0f}. "
  f"Quiet days without sun: {USABLE / (q0 + extra):.0f} instead of {USABLE / q0:.0f}. As a head station without radar: {USABLE / (q0 + extra - day(QUIET)['Radar and its cable']):.0f} (same radio traffic, -20 C, from the power model of pull request 1).\n")
open(os.path.join(here, "../docs/CALCULATIONS.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
